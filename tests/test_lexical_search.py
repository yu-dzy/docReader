from askdocs.models import ChildChunk, DocumentRecord, ParentChunk
from askdocs.retrieval.lexical import SQLiteFTS5LexicalSearch
from askdocs.storage.sqlite import SQLiteRepository


def test_lexical_search_finds_child_chunks_by_term(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document_with_child_chunks(
        repo,
        [
            ("chunk-1", "Hybrid retrieval combines lexical and semantic search."),
            ("chunk-2", "Citation validation checks generated claims."),
        ],
    )

    results = SQLiteFTS5LexicalSearch(repo).search("lexical", limit=5)

    assert len(results) == 1
    assert results[0].chunk_id == "chunk-1"
    assert results[0].rank == 1
    assert results[0].retriever == "fts5"


def test_lexical_search_returns_empty_list_for_empty_index(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()

    assert SQLiteFTS5LexicalSearch(repo).search("missing", limit=5) == []


def test_lexical_search_returns_ranked_results(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document_with_child_chunks(
        repo,
        [
            ("chunk-1", "retrieval retrieval retrieval citation"),
            ("chunk-2", "retrieval citation"),
        ],
    )

    results = SQLiteFTS5LexicalSearch(repo).search("retrieval", limit=5)

    assert [result.chunk_id for result in results] == ["chunk-1", "chunk-2"]
    assert [result.rank for result in results] == [1, 2]
    assert results[0].score >= results[1].score


def test_lexical_search_does_not_return_deleted_document_chunks(tmp_path) -> None:
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    repo.initialize_schema()
    _insert_document_with_child_chunks(
        repo,
        [("chunk-1", "obsolete retrieval content")],
    )

    repo.delete_document("doc-1")

    assert SQLiteFTS5LexicalSearch(repo).search("obsolete", limit=5) == []


def _insert_document_with_child_chunks(
    repo: SQLiteRepository,
    chunks: list[tuple[str, str]],
) -> None:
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
            text="Parent context.",
            source="architecture.md",
            page_or_heading="Retrieval",
            token_count=2,
            content_hash="parent-hash",
        )
    )
    for chunk_id, text in chunks:
        repo.insert_child_chunk(
            ChildChunk(
                chunk_id=chunk_id,
                parent_id="parent-1",
                document_id="doc-1",
                text=text,
                source="architecture.md",
                page_or_heading="Retrieval",
                token_count=len(text.split()),
                content_hash=f"{chunk_id}-hash",
            )
        )
