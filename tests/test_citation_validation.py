from askdocs.generation import FakeGenerator
from askdocs.models import AnswerResponse, Citation, EvidenceChunk, EvidenceStatus
from askdocs.retrieval.evidence import EvidenceSelectionResult
from askdocs.validation import CitationValidator


def test_citation_validator_passes_valid_supported_answer_with_diagnostics() -> None:
    response = _answer_response(
        claims=[
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": ["chunk-1"],
            }
        ]
    )

    validated = CitationValidator().validate(response)

    assert validated.answer == response.answer
    assert validated.evidence_status is EvidenceStatus.SUPPORTED
    assert validated.citations == response.citations
    assert validated.used_chunks == response.used_chunks
    assert validated.diagnostics == {
        "claims": [
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": ["chunk-1"],
            }
        ],
        "validation": {"valid": True, "errors": []},
    }


def test_citation_validator_converts_missing_claim_citation_to_insufficient() -> None:
    response = _answer_response(
        claims=[
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": [],
            }
        ]
    )

    validated = CitationValidator().validate(response)

    assert validated.answer == "I don't know based on the provided documents."
    assert validated.evidence_status is EvidenceStatus.INSUFFICIENT
    assert validated.citations == []
    assert validated.used_chunks == []
    assert validated.diagnostics == {
        "claims": [
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": [],
            }
        ],
        "validation": {
            "valid": False,
            "errors": [
                {
                    "code": "missing_citation",
                    "claim_index": 0,
                    "claim_text": "Hybrid retrieval uses child chunks for precise search.",
                }
            ],
        },
    }


def test_citation_validator_converts_unknown_claim_citation_to_insufficient() -> None:
    response = _answer_response(
        claims=[
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": ["chunk-missing"],
            }
        ]
    )

    validated = CitationValidator().validate(response)

    assert validated.answer == "I don't know based on the provided documents."
    assert validated.evidence_status is EvidenceStatus.INSUFFICIENT
    assert validated.citations == []
    assert validated.used_chunks == []
    assert validated.diagnostics == {
        "claims": [
            {
                "text": "Hybrid retrieval uses child chunks for precise search.",
                "citation_ids": ["chunk-missing"],
            }
        ],
        "validation": {
            "valid": False,
            "errors": [
                {
                    "code": "unknown_citation",
                    "claim_index": 0,
                    "claim_text": "Hybrid retrieval uses child chunks for precise search.",
                    "citation_id": "chunk-missing",
                }
            ],
        },
    }


def test_citation_validator_passes_conflicting_answer_with_both_sides_cited() -> None:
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
    generated = FakeGenerator().generate(
        "Is remote work allowed?",
        EvidenceSelectionResult(
            evidence_status=EvidenceStatus.SUPPORTED,
            selected_evidence=[allowed, denied],
        ),
    )

    validated = CitationValidator().validate(generated)

    assert validated.evidence_status is EvidenceStatus.CONFLICTING
    assert [citation.chunk_id for citation in validated.citations] == [
        "chunk-allow",
        "chunk-deny",
    ]
    assert validated.diagnostics == {
        "claims": [
            {
                "text": "Remote work is allowed.",
                "citation_ids": ["chunk-allow"],
            },
            {
                "text": "Remote work is not allowed.",
                "citation_ids": ["chunk-deny"],
            },
        ],
        "validation": {"valid": True, "errors": []},
    }


def _answer_response(
    claims: list[dict[str, object]],
) -> AnswerResponse:
    evidence = EvidenceChunk(
        chunk_id="chunk-1",
        parent_id="parent-1",
        source="architecture.md",
        page_or_heading="Retrieval",
        text="Hybrid retrieval uses child chunks for precise search.",
        rerank_score=0.86,
    )
    return AnswerResponse(
        answer="Hybrid retrieval uses child chunks for precise search. [chunk-1]",
        citations=[
            Citation(
                source=evidence.source,
                page_or_heading=evidence.page_or_heading,
                chunk_id=evidence.chunk_id,
                evidence_text=evidence.text,
            )
        ],
        evidence_status=EvidenceStatus.SUPPORTED,
        used_chunks=[evidence],
        diagnostics={"claims": claims},
    )
