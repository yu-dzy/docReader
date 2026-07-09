import math

import pytest

from askdocs.models import ChildChunk
from askdocs.retrieval.vector import FakeEmbeddingModel
from askdocs.retrieval.vector import InMemoryVectorIndex


def test_fake_embedding_output_is_deterministic_for_known_text() -> None:
    embedding_model = FakeEmbeddingModel(dimensions=4)

    first = embedding_model.embed_text("alpha alpha beta")
    second = embedding_model.embed_text("alpha alpha beta")

    assert first == second
    assert first == pytest.approx((2 / math.sqrt(5), 1 / math.sqrt(5), 0.0, 0.0))


def test_vector_search_returns_ranked_candidates_for_added_child_chunks() -> None:
    index = InMemoryVectorIndex(embedding_model=FakeEmbeddingModel(dimensions=4))
    index.add_child_chunks(
        [
            _child_chunk("chunk-alpha", "alpha alpha beta"),
            _child_chunk("chunk-beta", "beta beta"),
            _child_chunk("chunk-gamma", "gamma gamma"),
        ]
    )

    results = index.search("beta", limit=5)

    assert [result.chunk_id for result in results] == ["chunk-beta", "chunk-alpha"]
    assert [result.rank for result in results] == [1, 2]
    assert [result.retriever for result in results] == ["fake_vector", "fake_vector"]
    assert results[0].score > results[1].score


def test_vector_search_returns_empty_list_for_empty_index() -> None:
    index = InMemoryVectorIndex(embedding_model=FakeEmbeddingModel(dimensions=4))

    assert index.search("alpha", limit=5) == []


def _child_chunk(chunk_id: str, text: str) -> ChildChunk:
    return ChildChunk(
        chunk_id=chunk_id,
        parent_id="parent-1",
        document_id="doc-1",
        text=text,
        source="architecture.md",
        page_or_heading="Retrieval",
        token_count=len(text.split()),
        content_hash=f"{chunk_id}-hash",
    )
