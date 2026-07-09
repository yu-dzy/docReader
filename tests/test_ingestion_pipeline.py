from askdocs.config import AskDocsConfig
from askdocs.ingestion.pipeline import ingest_path
from askdocs.storage.sqlite import SQLiteRepository


def test_ingest_path_indexes_new_markdown_document(tmp_path) -> None:
    source = tmp_path / "architecture.md"
    source.write_text(
        "# Architecture\n\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    summary = ingest_path(source, repo, AskDocsConfig())

    documents = repo.list_documents()
    parent_chunks = repo.list_parent_chunks("doc-1")
    child_chunks = repo.list_child_chunks("doc-1")

    assert summary.indexed == 1
    assert summary.skipped == 0
    assert summary.changed == 0
    assert summary.failed == 0
    assert len(documents) == 1
    assert documents[0].document_id == "doc-1"
    assert documents[0].source_path == str(source)
    assert documents[0].source_type == "markdown"
    assert len(parent_chunks) == 1
    assert len(child_chunks) == 1
    assert parent_chunks[0].text == "Hybrid retrieval uses child chunks for precise search."
    assert child_chunks[0].parent_id == parent_chunks[0].parent_id


def test_ingest_path_skips_unchanged_document(tmp_path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("The same content should not be indexed twice.", encoding="utf-8")
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    first = ingest_path(source, repo, AskDocsConfig())
    second = ingest_path(source, repo, AskDocsConfig())

    assert first.indexed == 1
    assert second.indexed == 0
    assert second.skipped == 1
    assert second.changed == 0
    assert second.failed == 0
    assert len(repo.list_documents()) == 1


def test_ingest_path_replaces_changed_document_chunks(tmp_path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("Old retrieval content.", encoding="utf-8")
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    first = ingest_path(source, repo, AskDocsConfig())
    old_document = repo.list_documents()[0]
    old_child_texts = [chunk.text for chunk in repo.list_child_chunks(old_document.document_id)]

    source.write_text("New retrieval content with citations.", encoding="utf-8")
    second = ingest_path(source, repo, AskDocsConfig())

    documents = repo.list_documents()
    new_child_texts = [chunk.text for chunk in repo.list_child_chunks(old_document.document_id)]

    assert first.indexed == 1
    assert second.indexed == 0
    assert second.skipped == 0
    assert second.changed == 1
    assert second.failed == 0
    assert len(documents) == 1
    assert documents[0].document_id == old_document.document_id
    assert documents[0].content_hash != old_document.content_hash
    assert old_child_texts == ["Old retrieval content."]
    assert new_child_texts == ["New retrieval content with citations."]


def test_ingest_path_stores_warnings_for_unsupported_files(tmp_path) -> None:
    source = tmp_path / "deck.pptx"
    source.write_text("unsupported", encoding="utf-8")
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    summary = ingest_path(source, repo, AskDocsConfig())

    warnings = repo.list_ingestion_warnings()

    assert summary.indexed == 0
    assert summary.skipped == 0
    assert summary.changed == 0
    assert summary.failed == 1
    assert repo.list_documents() == []
    assert len(warnings) == 1
    assert warnings[0].source_path == str(source)
    assert warnings[0].message == "Unsupported file type: .pptx"
