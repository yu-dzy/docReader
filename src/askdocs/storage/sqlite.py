from __future__ import annotations

import sqlite3
from pathlib import Path

from askdocs.models import (
    ChildChunk,
    DocumentRecord,
    IngestionWarningRecord,
    ParentChunk,
)


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    source_path TEXT NOT NULL,
    source_type TEXT NOT NULL,
    content_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parent_chunks (
    parent_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    text TEXT NOT NULL,
    source TEXT NOT NULL,
    page_or_heading TEXT NOT NULL,
    token_count INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS child_chunks (
    chunk_id TEXT PRIMARY KEY,
    parent_id TEXT NOT NULL,
    document_id TEXT NOT NULL,
    text TEXT NOT NULL,
    source TEXT NOT NULL,
    page_or_heading TEXT NOT NULL,
    token_count INTEGER NOT NULL,
    content_hash TEXT NOT NULL,
    FOREIGN KEY (parent_id) REFERENCES parent_chunks(parent_id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE VIRTUAL TABLE IF NOT EXISTS child_chunk_fts USING fts5(
    chunk_id UNINDEXED,
    text
);

CREATE TABLE IF NOT EXISTS citations (
    citation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    chunk_id TEXT NOT NULL,
    source TEXT NOT NULL,
    page_or_heading TEXT NOT NULL,
    evidence_text TEXT NOT NULL,
    FOREIGN KEY (chunk_id) REFERENCES child_chunks(chunk_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS ingestion_warnings (
    warning_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id TEXT,
    source_path TEXT NOT NULL,
    warning TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS index_bookkeeping (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def connect_sqlite(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


class SQLiteRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize_schema(self) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.executescript(SCHEMA_SQL)

    def insert_document(self, document: DocumentRecord) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    document_id,
                    source_path,
                    source_type,
                    content_hash
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    document.document_id,
                    document.source_path,
                    document.source_type,
                    document.content_hash,
                ),
            )

    def insert_parent_chunk(self, chunk: ParentChunk) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO parent_chunks (
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.parent_id,
                    chunk.document_id,
                    chunk.text,
                    chunk.source,
                    chunk.page_or_heading,
                    chunk.token_count,
                    chunk.content_hash,
                ),
            )

    def insert_child_chunk(self, chunk: ChildChunk) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO child_chunks (
                    chunk_id,
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.chunk_id,
                    chunk.parent_id,
                    chunk.document_id,
                    chunk.text,
                    chunk.source,
                    chunk.page_or_heading,
                    chunk.token_count,
                    chunk.content_hash,
                ),
            )
            connection.execute(
                """
                INSERT INTO child_chunk_fts (chunk_id, text)
                VALUES (?, ?)
                """,
                (chunk.chunk_id, chunk.text),
            )

    def list_documents(self) -> list[DocumentRecord]:
        with connect_sqlite(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT document_id, source_path, source_type, content_hash
                FROM documents
                ORDER BY document_id
                """
            ).fetchall()
        return [self._document_from_row(row) for row in rows]

    def get_document_by_source_path(self, source_path: str) -> DocumentRecord | None:
        with connect_sqlite(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT document_id, source_path, source_type, content_hash
                FROM documents
                WHERE source_path = ?
                """,
                (source_path,),
            ).fetchone()
        if row is None:
            return None
        return self._document_from_row(row)

    def get_parent_chunk(self, parent_id: str) -> ParentChunk | None:
        with connect_sqlite(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                FROM parent_chunks
                WHERE parent_id = ?
                """,
                (parent_id,),
            ).fetchone()
        if row is None:
            return None
        return self._parent_chunk_from_row(row)

    def get_child_chunk(self, chunk_id: str) -> ChildChunk | None:
        with connect_sqlite(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    chunk_id,
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                FROM child_chunks
                WHERE chunk_id = ?
                """,
                (chunk_id,),
            ).fetchone()
        if row is None:
            return None
        return self._child_chunk_from_row(row)

    def list_parent_chunks(self, document_id: str) -> list[ParentChunk]:
        with connect_sqlite(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                FROM parent_chunks
                WHERE document_id = ?
                ORDER BY parent_id
                """,
                (document_id,),
            ).fetchall()
        return [self._parent_chunk_from_row(row) for row in rows]

    def list_child_chunks(self, document_id: str) -> list[ChildChunk]:
        with connect_sqlite(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    chunk_id,
                    parent_id,
                    document_id,
                    text,
                    source,
                    page_or_heading,
                    token_count,
                    content_hash
                FROM child_chunks
                WHERE document_id = ?
                ORDER BY chunk_id
                """,
                (document_id,),
            ).fetchall()
        return [self._child_chunk_from_row(row) for row in rows]

    def insert_ingestion_warning(self, warning: IngestionWarningRecord) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO ingestion_warnings (
                    document_id,
                    source_path,
                    warning
                )
                VALUES (?, ?, ?)
                """,
                (
                    warning.document_id,
                    warning.source_path,
                    warning.message,
                ),
            )

    def list_ingestion_warnings(self) -> list[IngestionWarningRecord]:
        with connect_sqlite(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT document_id, source_path, warning
                FROM ingestion_warnings
                ORDER BY warning_id
                """
            ).fetchall()
        return [self._ingestion_warning_from_row(row) for row in rows]

    def delete_document(self, document_id: str) -> None:
        with connect_sqlite(self.db_path) as connection:
            connection.execute(
                """
                DELETE FROM child_chunk_fts
                WHERE chunk_id IN (
                    SELECT chunk_id
                    FROM child_chunks
                    WHERE document_id = ?
                )
                """,
                (document_id,),
            )
            connection.execute(
                "DELETE FROM documents WHERE document_id = ?",
                (document_id,),
            )

    def reset(self) -> None:
        self.initialize_schema()
        with connect_sqlite(self.db_path) as connection:
            connection.execute("DELETE FROM child_chunk_fts")
            connection.execute("DELETE FROM documents")
            connection.execute("DELETE FROM ingestion_warnings")
            connection.execute("DELETE FROM index_bookkeeping")

    @staticmethod
    def _document_from_row(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            source_path=row["source_path"],
            source_type=row["source_type"],
            content_hash=row["content_hash"],
        )

    @staticmethod
    def _parent_chunk_from_row(row: sqlite3.Row) -> ParentChunk:
        return ParentChunk(
            parent_id=row["parent_id"],
            document_id=row["document_id"],
            text=row["text"],
            source=row["source"],
            page_or_heading=row["page_or_heading"],
            token_count=row["token_count"],
            content_hash=row["content_hash"],
        )

    @staticmethod
    def _child_chunk_from_row(row: sqlite3.Row) -> ChildChunk:
        return ChildChunk(
            chunk_id=row["chunk_id"],
            parent_id=row["parent_id"],
            document_id=row["document_id"],
            text=row["text"],
            source=row["source"],
            page_or_heading=row["page_or_heading"],
            token_count=row["token_count"],
            content_hash=row["content_hash"],
        )

    @staticmethod
    def _ingestion_warning_from_row(row: sqlite3.Row) -> IngestionWarningRecord:
        return IngestionWarningRecord(
            document_id=row["document_id"],
            source_path=row["source_path"],
            message=row["warning"],
        )
