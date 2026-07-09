from __future__ import annotations

from dataclasses import dataclass, field

from askdocs.config import AskDocsConfig
from askdocs.models import (
    EvidenceChunk,
    EvidenceStatus,
    RetrievalCandidate,
)
from askdocs.storage.sqlite import SQLiteRepository


@dataclass(frozen=True)
class EvidenceSelectionResult:
    evidence_status: EvidenceStatus
    selected_evidence: list[EvidenceChunk] = field(default_factory=list)
    closest_candidates: list[RetrievalCandidate] = field(default_factory=list)


class EvidenceSelector:
    def __init__(self, repo: SQLiteRepository, config: AskDocsConfig) -> None:
        self.repo = repo
        self.config = config

    def select(
        self,
        candidates: list[RetrievalCandidate],
    ) -> EvidenceSelectionResult:
        selected_evidence = [
            evidence
            for candidate in candidates
            if candidate.score >= self.config.evidence_threshold
            for evidence in [self._evidence_from_candidate(candidate)]
            if evidence is not None
        ][: self.config.final_evidence_count]

        if not selected_evidence:
            return EvidenceSelectionResult(
                evidence_status=EvidenceStatus.INSUFFICIENT,
                closest_candidates=[
                    candidate
                    for candidate in [
                        self._candidate_with_child_metadata(candidate)
                        for candidate in candidates
                    ]
                    if candidate is not None
                ][: self.config.final_evidence_count],
            )

        return EvidenceSelectionResult(
            evidence_status=EvidenceStatus.SUPPORTED,
            selected_evidence=selected_evidence,
        )

    def _evidence_from_candidate(
        self,
        candidate: RetrievalCandidate,
    ) -> EvidenceChunk | None:
        child = self.repo.get_child_chunk(candidate.chunk_id)
        if child is None:
            return None
        parent = self.repo.get_parent_chunk(child.parent_id)
        if parent is None:
            return None
        return EvidenceChunk(
            chunk_id=child.chunk_id,
            parent_id=child.parent_id,
            source=child.source,
            page_or_heading=child.page_or_heading,
            text=parent.text,
            rerank_score=candidate.score,
        )

    def _candidate_with_child_metadata(
        self,
        candidate: RetrievalCandidate,
    ) -> RetrievalCandidate | None:
        child = self.repo.get_child_chunk(candidate.chunk_id)
        if child is None:
            return None
        return RetrievalCandidate(
            chunk_id=candidate.chunk_id,
            rank=candidate.rank,
            score=candidate.score,
            retriever=candidate.retriever,
            metadata={
                **candidate.metadata,
                "parent_id": child.parent_id,
                "document_id": child.document_id,
                "text": child.text,
                "source": child.source,
                "page_or_heading": child.page_or_heading,
                "token_count": child.token_count,
                "content_hash": child.content_hash,
            },
        )
