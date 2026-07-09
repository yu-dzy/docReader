from __future__ import annotations

import re
from typing import Protocol

from askdocs.models import RetrievalCandidate


_TOKEN_RE = re.compile(r"[a-z0-9]+")


class Reranker(Protocol):
    def rerank(
        self,
        query: str,
        candidates: list[RetrievalCandidate],
    ) -> list[RetrievalCandidate]:
        ...


class FakeReranker:
    def rerank(
        self,
        query: str,
        candidates: list[RetrievalCandidate],
    ) -> list[RetrievalCandidate]:
        query_terms = set(_tokenize(query))
        scored_candidates = [
            (candidate, _score_candidate(query_terms, candidate))
            for candidate in candidates
        ]
        ranked_candidates = sorted(
            scored_candidates,
            key=lambda item: (-item[1], item[0].rank, item[0].chunk_id),
        )

        return [
            RetrievalCandidate(
                chunk_id=candidate.chunk_id,
                rank=index + 1,
                score=rerank_score,
                retriever="fake_reranker",
                metadata={
                    **candidate.metadata,
                    "rrf_score": candidate.score,
                    "rerank_score": rerank_score,
                },
            )
            for index, (candidate, rerank_score) in enumerate(ranked_candidates)
        ]


def _score_candidate(
    query_terms: set[str],
    candidate: RetrievalCandidate,
) -> float:
    text_terms = set(_tokenize(str(candidate.metadata.get("text", ""))))
    overlap_score = float(len(query_terms & text_terms))
    return overlap_score + (candidate.score / 1000)


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())
