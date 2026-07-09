from askdocs.models import RetrievalCandidate
from askdocs.retrieval.reranking import FakeReranker


def test_fake_reranker_deterministically_orders_candidates_by_query_overlap() -> None:
    reranker = FakeReranker()
    candidates = [
        _candidate(
            "chunk-hybrid",
            rank=1,
            score=0.90,
            text="Hybrid retrieval combines lexical and vector search.",
        ),
        _candidate(
            "chunk-citation",
            rank=2,
            score=0.80,
            text="Citation enforcement rejects unsupported answers.",
        ),
    ]

    first = reranker.rerank("citation enforcement", candidates)
    second = reranker.rerank("citation enforcement", candidates)

    assert first == second
    assert [candidate.chunk_id for candidate in first] == [
        "chunk-citation",
        "chunk-hybrid",
    ]
    assert [candidate.rank for candidate in first] == [1, 2]
    assert first[0].retriever == "fake_reranker"
    assert first[0].score > first[1].score
    assert first[0].metadata["rrf_score"] == 0.80
    assert first[0].metadata["rerank_score"] == first[0].score


def _candidate(
    chunk_id: str,
    rank: int,
    score: float,
    text: str,
) -> RetrievalCandidate:
    return RetrievalCandidate(
        chunk_id=chunk_id,
        rank=rank,
        score=score,
        retriever="rrf",
        metadata={"text": text},
    )
