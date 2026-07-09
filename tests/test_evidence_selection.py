from askdocs.config import AskDocsConfig
from askdocs.models import (
    ChildChunk,
    DocumentRecord,
    EvidenceStatus,
    ParentChunk,
    RetrievalCandidate,
)
from askdocs.retrieval.evidence import EvidenceSelector
from askdocs.storage.sqlite import SQLiteRepository


def test_evidence_selector_selects_strong_candidate_with_parent_context(
    tmp_path,
) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document(repo)
    _insert_chunk_pair(repo)
    candidate = RetrievalCandidate(
        chunk_id="chunk-1",
        rank=1,
        score=0.75,
        retriever="fake_reranker",
    )

    result = EvidenceSelector(
        repo=repo,
        config=AskDocsConfig(evidence_threshold=0.5, final_evidence_count=1),
    ).select([candidate])

    assert result.evidence_status is EvidenceStatus.SUPPORTED
    assert result.closest_candidates == []
    assert len(result.selected_evidence) == 1

    evidence = result.selected_evidence[0]
    assert evidence.chunk_id == "chunk-1"
    assert evidence.parent_id == "parent-1"
    assert evidence.source == "architecture.md"
    assert evidence.page_or_heading == "Retrieval"
    assert evidence.text == "Parent context gives richer retrieval detail."
    assert evidence.rerank_score == 0.75


def test_evidence_selector_retains_closest_sources_when_score_is_too_weak(
    tmp_path,
) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document(repo)
    _insert_chunk_pair(repo)
    candidate = RetrievalCandidate(
        chunk_id="chunk-1",
        rank=1,
        score=0.25,
        retriever="fake_reranker",
    )

    result = EvidenceSelector(
        repo=repo,
        config=AskDocsConfig(evidence_threshold=0.5, final_evidence_count=1),
    ).select([candidate])

    assert result.evidence_status is EvidenceStatus.INSUFFICIENT
    assert result.selected_evidence == []
    assert len(result.closest_candidates) == 1
    closest = result.closest_candidates[0]
    assert closest.chunk_id == "chunk-1"
    assert closest.metadata["source"] == "architecture.md"
    assert closest.metadata["page_or_heading"] == "Retrieval"
    assert closest.metadata["text"] == "retrieval detail"


def test_evidence_selector_returns_insufficient_when_no_candidates(
    tmp_path,
) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    result = EvidenceSelector(
        repo=repo,
        config=AskDocsConfig(evidence_threshold=0.5, final_evidence_count=1),
    ).select([])

    assert result.evidence_status is EvidenceStatus.INSUFFICIENT
    assert result.selected_evidence == []
    assert result.closest_candidates == []


def test_evidence_selector_limits_selected_evidence_count(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document(repo)
    _insert_chunk_pair(repo)
    _insert_chunk_pair(
        repo,
        parent_id="parent-2",
        chunk_id="chunk-2",
        parent_text="Second parent context should be left out by the limit.",
        child_text="second retrieval detail",
    )

    result = EvidenceSelector(
        repo=repo,
        config=AskDocsConfig(evidence_threshold=0.5, final_evidence_count=1),
    ).select(
        [
            RetrievalCandidate(
                chunk_id="chunk-1",
                rank=1,
                score=0.80,
                retriever="fake_reranker",
            ),
            RetrievalCandidate(
                chunk_id="chunk-2",
                rank=2,
                score=0.75,
                retriever="fake_reranker",
            ),
        ]
    )

    assert result.evidence_status is EvidenceStatus.SUPPORTED
    assert [evidence.chunk_id for evidence in result.selected_evidence] == ["chunk-1"]


def _insert_document(repo: SQLiteRepository) -> None:
    repo.insert_document(
        DocumentRecord(
            document_id="doc-1",
            source_path="architecture.md",
            source_type="markdown",
            content_hash="doc-hash",
        )
    )


def _insert_chunk_pair(
    repo: SQLiteRepository,
    parent_id: str = "parent-1",
    chunk_id: str = "chunk-1",
    parent_text: str = "Parent context gives richer retrieval detail.",
    child_text: str = "retrieval detail",
) -> None:
    repo.insert_parent_chunk(
        ParentChunk(
            parent_id=parent_id,
            document_id="doc-1",
            text=parent_text,
            source="architecture.md",
            page_or_heading="Retrieval",
            token_count=len(parent_text.split()),
            content_hash=f"{parent_id}-hash",
        )
    )
    repo.insert_child_chunk(
        ChildChunk(
            chunk_id=chunk_id,
            parent_id=parent_id,
            document_id="doc-1",
            text=child_text,
            source="architecture.md",
            page_or_heading="Retrieval",
            token_count=len(child_text.split()),
            content_hash=f"{chunk_id}-hash",
        )
    )
