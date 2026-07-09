from __future__ import annotations

from askdocs.config import AskDocsConfig
from askdocs.generation import FakeGenerator, Generator
from askdocs.models import AnswerResponse
from askdocs.retrieval.evidence import EvidenceSelectionResult, EvidenceSelector
from askdocs.retrieval.service import RetrievalResult, RetrievalService
from askdocs.storage.sqlite import SQLiteRepository
from askdocs.validation import CitationValidator


class AskService:
    def __init__(
        self,
        repo: SQLiteRepository,
        config: AskDocsConfig,
        retrieval_service: RetrievalService | None = None,
        evidence_selector: EvidenceSelector | None = None,
        generator: Generator | None = None,
        citation_validator: CitationValidator | None = None,
    ) -> None:
        self.repo = repo
        self.config = config
        self.retrieval_service = retrieval_service or RetrievalService(repo, config)
        self.evidence_selector = evidence_selector or EvidenceSelector(repo, config)
        self.generator = generator or FakeGenerator()
        self.citation_validator = citation_validator or CitationValidator()

    def ask(
        self,
        question: str,
        debug: bool = False,
        prior_assistant_answers: list[str] | None = None,
    ) -> AnswerResponse:
        retrieval_result = self.retrieval_service.search(question)
        evidence_result = self.evidence_selector.select(retrieval_result.candidates)
        generated_response = self.generator.generate(question, evidence_result)
        validated_response = self.citation_validator.validate(generated_response)

        if debug:
            return _with_debug_diagnostics(
                response=validated_response,
                retrieval_result=retrieval_result,
                evidence_result=evidence_result,
                generated_response=generated_response,
            )
        return _without_diagnostics(validated_response)


def _without_diagnostics(response: AnswerResponse) -> AnswerResponse:
    return AnswerResponse(
        answer=response.answer,
        citations=response.citations,
        evidence_status=response.evidence_status,
        used_chunks=response.used_chunks,
        diagnostics=None,
    )


def _with_debug_diagnostics(
    response: AnswerResponse,
    retrieval_result: RetrievalResult,
    evidence_result: EvidenceSelectionResult,
    generated_response: AnswerResponse,
) -> AnswerResponse:
    validation = {}
    if response.diagnostics is not None:
        validation = response.diagnostics.get("validation", {})
    return AnswerResponse(
        answer=response.answer,
        citations=response.citations,
        evidence_status=response.evidence_status,
        used_chunks=response.used_chunks,
        diagnostics={
            "retrieval": retrieval_result.diagnostics,
            "evidence": {
                "evidence_status": evidence_result.evidence_status.value,
                "selected_evidence": [
                    evidence.to_dict()
                    for evidence in evidence_result.selected_evidence
                ],
                "closest_candidates": [
                    candidate.to_dict()
                    for candidate in evidence_result.closest_candidates
                ],
            },
            "generation": generated_response.diagnostics or {},
            "validation": validation,
        },
    )
