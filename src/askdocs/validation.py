from __future__ import annotations

from askdocs.models import AnswerResponse, EvidenceStatus


class CitationValidator:
    def validate(self, response: AnswerResponse) -> AnswerResponse:
        diagnostics = dict(response.diagnostics or {})
        errors = _validation_errors(response)
        diagnostics["validation"] = {"valid": not errors, "errors": errors}
        if errors:
            return AnswerResponse(
                answer="I don't know based on the provided documents.",
                citations=[],
                evidence_status=EvidenceStatus.INSUFFICIENT,
                used_chunks=[],
                diagnostics=diagnostics,
            )

        return AnswerResponse(
            answer=response.answer,
            citations=response.citations,
            evidence_status=response.evidence_status,
            used_chunks=response.used_chunks,
            diagnostics=diagnostics,
        )


def _validation_errors(response: AnswerResponse) -> list[dict[str, object]]:
    errors: list[dict[str, object]] = []
    diagnostics = response.diagnostics or {}
    claims = diagnostics.get("claims", [])
    known_chunk_ids = {chunk.chunk_id for chunk in response.used_chunks}
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            continue
        claim_text = str(claim.get("text", ""))
        citation_ids = list(claim.get("citation_ids", []))
        if not citation_ids:
            errors.append(
                {
                    "code": "missing_citation",
                    "claim_index": index,
                    "claim_text": claim_text,
                }
            )
            continue
        for citation_id in citation_ids:
            if citation_id not in known_chunk_ids:
                errors.append(
                    {
                        "code": "unknown_citation",
                        "claim_index": index,
                        "claim_text": claim_text,
                        "citation_id": citation_id,
                    }
                )
    return errors
