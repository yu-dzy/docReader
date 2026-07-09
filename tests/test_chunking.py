from askdocs.config import AskDocsConfig
from askdocs.ingestion.chunking import chunk_segments
from askdocs.models import DocumentSegment


def test_short_segment_produces_parent_and_child_chunk() -> None:
    segment = DocumentSegment(
        text="Hybrid retrieval uses precise child chunks.",
        source_path="architecture.md",
        source_type="markdown",
        citation_label="architecture.md, Retrieval",
        title="Architecture",
        heading="Retrieval",
    )

    result = chunk_segments(
        document_id="doc-1",
        segments=[segment],
        config=AskDocsConfig(),
    )

    assert len(result.parent_chunks) == 1
    assert len(result.child_chunks) == 1

    parent = result.parent_chunks[0]
    child = result.child_chunks[0]

    assert parent.document_id == "doc-1"
    assert parent.text == "Hybrid retrieval uses precise child chunks."
    assert parent.source == "architecture.md"
    assert parent.page_or_heading == "Retrieval"
    assert parent.token_count == 6

    assert child.parent_id == parent.parent_id
    assert child.document_id == "doc-1"
    assert child.text == "Hybrid retrieval uses precise child chunks."
    assert child.source == "architecture.md"
    assert child.page_or_heading == "Retrieval"
    assert child.token_count == 6


def test_long_segment_splits_child_chunks_with_overlap() -> None:
    segment = DocumentSegment(
        text="one two three four five six seven",
        source_path="architecture.md",
        source_type="markdown",
        citation_label="architecture.md, Retrieval",
        title="Architecture",
        heading="Retrieval",
    )

    result = chunk_segments(
        document_id="doc-1",
        segments=[segment],
        config=AskDocsConfig(
            child_chunk_tokens=4,
            child_chunk_overlap_tokens=1,
            parent_chunk_tokens=20,
        ),
    )

    assert len(result.parent_chunks) == 1
    assert [chunk.text for chunk in result.child_chunks] == [
        "one two three four",
        "four five six seven",
    ]
    assert [chunk.parent_id for chunk in result.child_chunks] == [
        result.parent_chunks[0].parent_id,
        result.parent_chunks[0].parent_id,
    ]


def test_chunk_ids_and_hashes_are_stable_for_unchanged_content() -> None:
    segment = DocumentSegment(
        text="Stable content should keep stable identifiers.",
        source_path="architecture.md",
        source_type="markdown",
        citation_label="architecture.md, Retrieval",
        title="Architecture",
        heading="Retrieval",
    )

    first = chunk_segments("doc-1", [segment], AskDocsConfig())
    second = chunk_segments("doc-1", [segment], AskDocsConfig())
    changed = chunk_segments(
        "doc-1",
        [
            DocumentSegment(
                text="Changed content should change identifiers.",
                source_path="architecture.md",
                source_type="markdown",
                citation_label="architecture.md, Retrieval",
                title="Architecture",
                heading="Retrieval",
            )
        ],
        AskDocsConfig(),
    )

    assert first.parent_chunks[0].parent_id == second.parent_chunks[0].parent_id
    assert first.parent_chunks[0].content_hash == second.parent_chunks[0].content_hash
    assert first.child_chunks[0].chunk_id == second.child_chunks[0].chunk_id
    assert first.child_chunks[0].content_hash == second.child_chunks[0].content_hash

    assert first.parent_chunks[0].content_hash != changed.parent_chunks[0].content_hash
    assert first.child_chunks[0].content_hash != changed.child_chunks[0].content_hash
