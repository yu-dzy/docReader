from __future__ import annotations

from typing import Protocol

from askdocs.models import AnswerResponse, Citation, EvidenceChunk, EvidenceStatus
from askdocs.retrieval.evidence import EvidenceSelectionResult


class Generator(Protocol):
    def generate(
        self,
        query: str,
        evidence_result: EvidenceSelectionResult,
    ) -> AnswerResponse:
        ...


class FakeGenerator:
    def generate(
        self,
        query: str,
        evidence_result: EvidenceSelectionResult,
    ) -> AnswerResponse:
        if (
            evidence_result.evidence_status is EvidenceStatus.INSUFFICIENT
            or not evidence_result.selected_evidence
        ):
            return AnswerResponse(
                answer="I don't know based on the provided documents.",
                citations=[],
                evidence_status=EvidenceStatus.INSUFFICIENT,
                used_chunks=[],
                diagnostics={"claims": []},
            )

        if _has_simple_conflict(evidence_result.selected_evidence, query):
            claims = [
                _claim_for_evidence(evidence)
                for evidence in evidence_result.selected_evidence
            ]
            return AnswerResponse(
                answer="The provided documents conflict: "
                + " ".join(
                    f"{claim['text']} [{claim['citation_ids'][0]}]"
                    for claim in claims
                ),
                citations=[
                    _citation_for_evidence(evidence)
                    for evidence in evidence_result.selected_evidence
                ],
                evidence_status=EvidenceStatus.CONFLICTING,
                used_chunks=evidence_result.selected_evidence,
                diagnostics={"claims": claims},
            )

        evidence = evidence_result.selected_evidence[0]
        claim = _claim_for_evidence(evidence)
        return AnswerResponse(
            answer=f"{claim['text']} [{evidence.chunk_id}]",
            citations=[_citation_for_evidence(evidence)],
            evidence_status=EvidenceStatus.SUPPORTED,
            used_chunks=[evidence],
            diagnostics={
                "claims": [claim]
            },
        )


def _claim_for_evidence(evidence: EvidenceChunk) -> dict[str, list[str] | str]:
    return {
        "text": _first_sentence(evidence.text),
        "citation_ids": [evidence.chunk_id],
    }


def _citation_for_evidence(evidence: EvidenceChunk) -> Citation:
    return Citation(
        source=evidence.source,
        page_or_heading=evidence.page_or_heading,
        chunk_id=evidence.chunk_id,
        evidence_text=evidence.text,
    )


def _has_simple_conflict(evidence_chunks: list[EvidenceChunk], query: str) -> bool:
    if "allowed" not in query.lower():
        return False
    has_positive = any(_is_positive_allowed(evidence.text) for evidence in evidence_chunks)
    has_negative = any(_is_negative_allowed(evidence.text) for evidence in evidence_chunks)
    return has_positive and has_negative


def _is_positive_allowed(text: str) -> bool:
    normalized = text.lower()
    return " allowed" in normalized and "not allowed" not in normalized


def _is_negative_allowed(text: str) -> bool:
    return "not allowed" in text.lower()


def _first_sentence(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return ""
    sentence, separator, _ = stripped.partition(".")
    if separator:
        return f"{sentence}."
    return stripped
