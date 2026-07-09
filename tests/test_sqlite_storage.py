import sqlite3

from askdocs.models import ChildChunk, DocumentRecord, ParentChunk
from askdocs.storage.sqlite import SQLiteRepository


def test_repository_initializes_required_tables(tmp_path) -> None:
    db_path = tmp_path / "askdocs.sqlite3"

    SQLiteRepository(db_path).initialize_schema()

    with sqlite3.connect(db_path) as connection:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()

    assert {
        "documents",
        "parent_chunks",
        "child_chunks",
        "citations",
        "ingestion_warnings",
        "index_bookkeeping",
    }.issubset({row[0] for row in rows})


def test_repository_inserts_fetches_and_lists_documents_and_chunks(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    document = DocumentRecord(
        document_id="doc-1",
        source_path="architecture.md",
        source_type="markdown",
        content_hash="doc-hash",
    )
    parent = ParentChunk(
        parent_id="parent-1",
        document_id="doc-1",
        text="The retrieval architecture uses parent chunks for context.",
        source="architecture.md",
        page_or_heading="Retrieval",
        token_count=8,
        content_hash="parent-hash",
    )
    child = ChildChunk(
        chunk_id="chunk-1",
        parent_id="parent-1",
        document_id="doc-1",
        text="Child chunks are used for precise retrieval.",
        source="architecture.md",
        page_or_heading="Retrieval",
        token_count=7,
        content_hash="child-hash",
    )

    repo.insert_document(document)
    repo.insert_parent_chunk(parent)
    repo.insert_child_chunk(child)

    assert repo.list_documents() == [document]
    assert repo.get_parent_chunk("parent-1") == parent
    assert repo.get_child_chunk("chunk-1") == child


def test_repository_deletes_document_and_associated_chunks(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    repo.insert_document(
        DocumentRecord(
            document_id="doc-1",
            source_path="architecture.md",
            source_type="markdown",
            content_hash="doc-hash",
        )
    )
    repo.insert_parent_chunk(
        ParentChunk(
            parent_id="parent-1",
            document_id="doc-1",
            text="Parent chunk text.",
            source="architecture.md",
            page_or_heading="Retrieval",
            token_count=3,
            content_hash="parent-hash",
        )
    )
    repo.insert_child_chunk(
        ChildChunk(
            chunk_id="chunk-1",
            parent_id="parent-1",
            document_id="doc-1",
            text="Child chunk text.",
            source="architecture.md",
            page_or_heading="Retrieval",
            token_count=3,
            content_hash="child-hash",
        )
    )

    repo.delete_document("doc-1")

    assert repo.list_documents() == []
    assert repo.get_parent_chunk("parent-1") is None
    assert repo.get_child_chunk("chunk-1") is None
