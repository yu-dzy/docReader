from askdocs.models import (
    AnswerResponse,
    Citation,
    DocumentSegment,
    EvidenceChunk,
    EvidenceStatus,
    RetrievalCandidate,
)


def test_answer_response_serializes_to_public_contract() -> None:
    response = AnswerResponse(
        answer="SQLite FTS5 provides lexical search.",
        citations=[
            Citation(
                source="architecture.md",
                page_or_heading="Retrieval",
                chunk_id="chunk-1",
                evidence_text="SQLite FTS5 provides lexical search over child chunks.",
            )
        ],
        evidence_status=EvidenceStatus.SUPPORTED,
        used_chunks=[
            EvidenceChunk(
                chunk_id="chunk-1",
                parent_id="parent-1",
                source="architecture.md",
                page_or_heading="Retrieval",
                text="SQLite FTS5 provides lexical search over child chunks.",
                rerank_score=0.82,
            )
        ],
        diagnostics={"validation": {"valid": True}},
    )

    assert response.to_dict() == {
        "answer": "SQLite FTS5 provides lexical search.",
        "citations": [
            {
                "source": "architecture.md",
                "page_or_heading": "Retrieval",
                "chunk_id": "chunk-1",
                "evidence_text": "SQLite FTS5 provides lexical search over child chunks.",
            }
        ],
        "evidence_status": "supported",
        "used_chunks": [
            {
                "chunk_id": "chunk-1",
                "parent_id": "parent-1",
                "source": "architecture.md",
                "page_or_heading": "Retrieval",
                "text": "SQLite FTS5 provides lexical search over child chunks.",
                "rerank_score": 0.82,
            }
        ],
        "diagnostics": {"validation": {"valid": True}},
    }


def test_domain_records_round_trip_through_dictionaries() -> None:
    segment = DocumentSegment(
        text="Hybrid search combines lexical and semantic retrieval.",
        source_path="architecture.md",
        source_type="markdown",
        citation_label="architecture.md, Retrieval",
        title="Architecture",
        heading="Retrieval",
    )
    candidate = RetrievalCandidate(
        chunk_id="chunk-1",
        rank=1,
        score=0.91,
        retriever="fts5",
        metadata={"source": "architecture.md"},
    )

    assert DocumentSegment.from_dict(segment.to_dict()) == segment
    assert RetrievalCandidate.from_dict(candidate.to_dict()) == candidate
