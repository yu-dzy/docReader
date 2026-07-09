from askdocs.config import AskDocsConfig
from askdocs.ingestion.pipeline import ingest_path
from askdocs.retrieval.service import RetrievalService
from askdocs.storage.sqlite import SQLiteRepository


def test_retrieval_service_returns_reranked_candidates_with_diagnostics(
    tmp_path,
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval combines lexical and vector search.\n\n"
        "## Citations\n"
        "Citation enforcement rejects unsupported answers and requires sources.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(
        lexical_candidate_count=5,
        vector_candidate_count=5,
        rrf_k=10,
    )
    ingest_path(source, repo, config)

    result = RetrievalService(repo=repo, config=config).search(
        "citation enforcement"
    )

    assert [candidate.metadata["text"] for candidate in result.candidates][:1] == [
        "Citation enforcement rejects unsupported answers and requires sources."
    ]
    top_candidate = result.candidates[0]
    assert top_candidate.rank == 1
    assert top_candidate.retriever == "fake_reranker"
    assert top_candidate.metadata["source"] == str(source)
    assert top_candidate.metadata["page_or_heading"] == "Citations"
    assert top_candidate.metadata["parent_id"]
    assert set(result.diagnostics) == {"lexical", "vector", "fused", "reranked"}
    assert result.diagnostics["lexical"]
    assert result.diagnostics["vector"]
    assert result.diagnostics["fused"]
    assert result.diagnostics["reranked"][0]["chunk_id"] == top_candidate.chunk_id


def test_retrieval_service_handles_no_result_queries_gracefully(tmp_path) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval combines lexical and vector search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(
        lexical_candidate_count=5,
        vector_candidate_count=5,
        rrf_k=10,
    )
    ingest_path(source, repo, config)

    result = RetrievalService(repo=repo, config=config).search("zanzibar")

    assert result.candidates == []
    assert result.diagnostics == {
        "lexical": [],
        "vector": [],
        "fused": [],
        "reranked": [],
    }
