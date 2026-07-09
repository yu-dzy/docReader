from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Iterable, Protocol

from askdocs.models import ChildChunk, RetrievalCandidate


_TOKEN_RE = re.compile(r"[a-z0-9]+")


class EmbeddingModel(Protocol):
    def embed_text(self, text: str) -> tuple[float, ...]:
        ...


class VectorIndex(Protocol):
    def add_child_chunks(self, chunks: Iterable[ChildChunk]) -> None:
        ...

    def search(self, query: str, limit: int) -> list[RetrievalCandidate]:
        ...


@dataclass(frozen=True)
class FakeEmbeddingModel:
    dimensions: int = 26

    def embed_text(self, text: str) -> tuple[float, ...]:
        if self.dimensions <= 0:
            raise ValueError("dimensions must be positive")

        vector = [0.0 for _ in range(self.dimensions)]
        for token in _tokenize(text):
            vector[_bucket_token(token, self.dimensions)] += 1.0

        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude == 0.0:
            return tuple(vector)

        return tuple(value / magnitude for value in vector)


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _bucket_token(token: str, dimensions: int) -> int:
    first = token[0]
    if first.isalpha():
        return (ord(first) - ord("a")) % dimensions
    return int(first) % dimensions


class InMemoryVectorIndex:
    def __init__(self, embedding_model: EmbeddingModel | None = None) -> None:
        self.embedding_model = embedding_model or FakeEmbeddingModel()
        self._entries: dict[str, tuple[ChildChunk, tuple[float, ...]]] = {}

    def add_child_chunks(self, chunks: Iterable[ChildChunk]) -> None:
        for chunk in chunks:
            self._entries[chunk.chunk_id] = (
                chunk,
                self.embedding_model.embed_text(chunk.text),
            )

    def search(self, query: str, limit: int) -> list[RetrievalCandidate]:
        if not query.strip() or limit <= 0:
            return []

        query_embedding = self.embedding_model.embed_text(query)
        if _is_zero_vector(query_embedding):
            return []

        scored_chunks = [
            (chunk, _dot_product(query_embedding, embedding))
            for chunk, embedding in self._entries.values()
        ]
        ranked_chunks = sorted(
            (
                (chunk, score)
                for chunk, score in scored_chunks
                if score > 0.0
            ),
            key=lambda item: (-item[1], item[0].chunk_id),
        )

        return [
            RetrievalCandidate(
                chunk_id=chunk.chunk_id,
                rank=index + 1,
                score=score,
                retriever="fake_vector",
            )
            for index, (chunk, score) in enumerate(ranked_chunks[:limit])
        ]


def _is_zero_vector(vector: tuple[float, ...]) -> bool:
    return all(value == 0.0 for value in vector)


def _dot_product(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    return sum(left_value * right_value for left_value, right_value in zip(left, right))
