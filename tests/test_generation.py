from askdocs.models import EvidenceChunk, EvidenceStatus
from askdocs.generation import FakeGenerator
from askdocs.retrieval.evidence import EvidenceSelectionResult


def test_fake_generator_returns_supported_answer_from_one_evidence_chunk() -> None:
    evidence = EvidenceChunk(
        chunk_id="chunk-1",
        parent_id="parent-1",
        source="architecture.md",
        page_or_heading="Retrieval",
        text="Hybrid retrieval uses child chunks for precise search.",
        rerank_score=0.86,
    )
    evidence_result = EvidenceSelectionResult(
        evidence_status=EvidenceStatus.SUPPORTED,
        selected_evidence=[evidence],
    )

    response = FakeGenerator().generate("How does retrieval work?", evidence_result)

    assert response.evidence_status is EvidenceStatus.SUPPORTED
    assert response.answer == (
        "Hybrid retrieval uses child chunks for precise search. [chunk-1]"
    )
    assert response.used_chunks == [evidence]
    assert [citation.chunk_id for citation in response.citations] == ["chunk-1"]
    assert response.citations[0].evidence_text == evidence.text
    assert response.diagnostics == {
        "claims": [
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": ["chunk-1"],
            }
        ]
    }


def test_fake_generator_returns_default_refusal_for_insufficient_evidence() -> None:
    evidence_result = EvidenceSelectionResult(
        evidence_status=EvidenceStatus.INSUFFICIENT,
        selected_evidence=[],
    )

    response = FakeGenerator().generate("What is the deployment policy?", evidence_result)

    assert response.evidence_status is EvidenceStatus.INSUFFICIENT
    assert response.answer == "I don't know based on the provided documents."
    assert response.citations == []
    assert response.used_chunks == []
    assert response.diagnostics == {"claims": []}


def test_fake_generator_returns_conflicting_draft_for_opposing_evidence() -> None:
    allowed = EvidenceChunk(
        chunk_id="chunk-allow",
        parent_id="parent-1",
        source="policy.md",
        page_or_heading="Remote Work",
        text="Remote work is allowed.",
        rerank_score=0.91,
    )
    denied = EvidenceChunk(
        chunk_id="chunk-deny",
        parent_id="parent-2",
        source="policy.md",
        page_or_heading="Exceptions",
        text="Remote work is not allowed.",
        rerank_score=0.89,
    )
    evidence_result = EvidenceSelectionResult(
        evidence_status=EvidenceStatus.SUPPORTED,
        selected_evidence=[allowed, denied],
    )

    response = FakeGenerator().generate("Is remote work allowed?", evidence_result)

    assert response.evidence_status is EvidenceStatus.CONFLICTING
    assert response.answer == (
        "The provided documents conflict: Remote work is allowed. [chunk-allow] "
        "Remote work is not allowed. [chunk-deny]"
    )
    assert response.used_chunks == [allowed, denied]
    assert [citation.chunk_id for citation in response.citations] == [
        "chunk-allow",
        "chunk-deny",
    ]
    assert response.diagnostics == {
        "claims": [
            {
                "text": "Remote work is allowed.",
                "citation_ids": ["chunk-allow"],
            },
            {
                "text": "Remote work is not allowed.",
                "citation_ids": ["chunk-deny"],
            },
        ]
    }
