import pytest

from askdocs.models import RetrievalCandidate
from askdocs.retrieval.fusion import reciprocal_rank_fusion


def test_rrf_preserves_provenance_for_lexical_only_candidate() -> None:
    results = reciprocal_rank_fusion(
        lexical_candidates=[
            _candidate("chunk-lexical", rank=1, score=8.0, retriever="fts5")
        ],
        vector_candidates=[],
        k=10,
    )

    assert len(results) == 1
    fused = results[0]
    assert fused.chunk_id == "chunk-lexical"
    assert fused.rank == 1
    assert fused.score == pytest.approx(1 / 11)
    assert fused.retriever == "rrf"
    assert fused.metadata == {
        "lexical_rank": 1,
        "vector_rank": None,
        "fused_score": pytest.approx(1 / 11),
        "matched_retrievers": ["fts5"],
    }


def test_rrf_preserves_provenance_for_vector_only_candidate() -> None:
    results = reciprocal_rank_fusion(
        lexical_candidates=[],
        vector_candidates=[
            _candidate("chunk-vector", rank=2, score=0.75, retriever="fake_vector")
        ],
        k=10,
    )

    assert len(results) == 1
    fused = results[0]
    assert fused.chunk_id == "chunk-vector"
    assert fused.rank == 1
    assert fused.score == pytest.approx(1 / 12)
    assert fused.retriever == "rrf"
    assert fused.metadata == {
        "lexical_rank": None,
        "vector_rank": 2,
        "fused_score": pytest.approx(1 / 12),
        "matched_retrievers": ["fake_vector"],
    }


def test_rrf_deduplicates_and_boosts_candidate_seen_by_both_retrievers() -> None:
    results = reciprocal_rank_fusion(
        lexical_candidates=[
            _candidate("chunk-shared", rank=3, score=6.0, retriever="fts5"),
            _candidate("chunk-lexical", rank=1, score=10.0, retriever="fts5"),
        ],
        vector_candidates=[
            _candidate("chunk-shared", rank=2, score=0.9, retriever="fake_vector"),
        ],
        k=10,
    )

    assert [result.chunk_id for result in results] == ["chunk-shared", "chunk-lexical"]
    shared = results[0]
    assert shared.rank == 1
    assert shared.score == pytest.approx((1 / 13) + (1 / 12))
    assert shared.metadata == {
        "lexical_rank": 3,
        "vector_rank": 2,
        "fused_score": pytest.approx((1 / 13) + (1 / 12)),
        "matched_retrievers": ["fts5", "fake_vector"],
    }


def test_rrf_uses_stable_ordering_for_tied_fused_scores() -> None:
    results = reciprocal_rank_fusion(
        lexical_candidates=[
            _candidate("chunk-first", rank=1, score=10.0, retriever="fts5"),
            _candidate("chunk-second", rank=1, score=9.0, retriever="fts5"),
        ],
        vector_candidates=[],
        k=10,
    )

    assert [result.chunk_id for result in results] == ["chunk-first", "chunk-second"]
    assert [result.rank for result in results] == [1, 2]


def _candidate(
    chunk_id: str,
    rank: int,
    score: float,
    retriever: str,
) -> RetrievalCandidate:
    return RetrievalCandidate(
        chunk_id=chunk_id,
        rank=rank,
        score=score,
        retriever=retriever,
    )
