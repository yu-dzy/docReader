from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from askdocs.config import AskDocsConfig
from askdocs.models import ChildChunk, RetrievalCandidate
from askdocs.retrieval.fusion import reciprocal_rank_fusion
from askdocs.retrieval.lexical import SQLiteFTS5LexicalSearch
from askdocs.retrieval.reranking import FakeReranker, Reranker
from askdocs.retrieval.vector import InMemoryVectorIndex, VectorIndex
from askdocs.storage.sqlite import SQLiteRepository


@dataclass(frozen=True)
class RetrievalResult:
    candidates: list[RetrievalCandidate]
    diagnostics: dict[str, list[dict[str, Any]]]


class RetrievalService:
    def __init__(
        self,
        repo: SQLiteRepository,
        config: AskDocsConfig,
        lexical_search: SQLiteFTS5LexicalSearch | None = None,
        vector_index: VectorIndex | None = None,
        reranker: Reranker | None = None,
    ) -> None:
        self.repo = repo
        self.config = config
        self.lexical_search = lexical_search or SQLiteFTS5LexicalSearch(repo)
        self.vector_index = vector_index
        self.reranker = reranker or FakeReranker()

    def search(self, query: str) -> RetrievalResult:
        if not query.strip():
            return _retrieval_result([], [], [], [])

        lexical_candidates = self.lexical_search.search(
            query,
            limit=self.config.lexical_candidate_count,
        )
        vector_candidates = self._build_vector_index().search(
            query,
            limit=self.config.vector_candidate_count,
        )
        fused_candidates = reciprocal_rank_fusion(
            lexical_candidates=lexical_candidates,
            vector_candidates=vector_candidates,
            k=self.config.rrf_k,
        )
        hydrated_candidates = self._hydrate_candidates(fused_candidates)
        reranked_candidates = self.reranker.rerank(query, hydrated_candidates)

        return _retrieval_result(
            lexical_candidates,
            vector_candidates,
            fused_candidates,
            reranked_candidates,
        )

    def _build_vector_index(self) -> VectorIndex:
        if self.vector_index is not None:
            return self.vector_index

        vector_index = InMemoryVectorIndex()
        vector_index.add_child_chunks(self._list_all_child_chunks())
        return vector_index

    def _list_all_child_chunks(self) -> list[ChildChunk]:
        chunks: list[ChildChunk] = []
        for document in self.repo.list_documents():
            chunks.extend(self.repo.list_child_chunks(document.document_id))
        return chunks

    def _hydrate_candidates(
        self,
        candidates: list[RetrievalCandidate],
    ) -> list[RetrievalCandidate]:
        hydrated_candidates: list[RetrievalCandidate] = []
        for candidate in candidates:
            chunk = self.repo.get_child_chunk(candidate.chunk_id)
            if chunk is None:
                continue
            hydrated_candidates.append(_with_chunk_metadata(candidate, chunk))
        return hydrated_candidates


def _with_chunk_metadata(
    candidate: RetrievalCandidate,
    chunk: ChildChunk,
) -> RetrievalCandidate:
    return RetrievalCandidate(
        chunk_id=candidate.chunk_id,
        rank=candidate.rank,
        score=candidate.score,
        retriever=candidate.retriever,
        metadata={
            **candidate.metadata,
            "parent_id": chunk.parent_id,
            "document_id": chunk.document_id,
            "text": chunk.text,
            "source": chunk.source,
            "page_or_heading": chunk.page_or_heading,
            "token_count": chunk.token_count,
            "content_hash": chunk.content_hash,
        },
    )


def _retrieval_result(
    lexical_candidates: list[RetrievalCandidate],
    vector_candidates: list[RetrievalCandidate],
    fused_candidates: list[RetrievalCandidate],
    reranked_candidates: list[RetrievalCandidate],
) -> RetrievalResult:
    return RetrievalResult(
        candidates=reranked_candidates,
        diagnostics={
            "lexical": _to_diagnostics(lexical_candidates),
            "vector": _to_diagnostics(vector_candidates),
            "fused": _to_diagnostics(fused_candidates),
            "reranked": _to_diagnostics(reranked_candidates),
        },
    )


def _to_diagnostics(
    candidates: list[RetrievalCandidate],
) -> list[dict[str, Any]]:
    return [candidate.to_dict() for candidate in candidates]
