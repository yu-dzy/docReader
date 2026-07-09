from __future__ import annotations

import re

from askdocs.models import RetrievalCandidate
from askdocs.storage.sqlite import SQLiteRepository, connect_sqlite


_TOKEN_RE = re.compile(r"[a-z0-9]+")


class SQLiteFTS5LexicalSearch:
    def __init__(self, repo: SQLiteRepository) -> None:
        self.repo = repo

    def search(self, query: str, limit: int) -> list[RetrievalCandidate]:
        if not query.strip() or limit <= 0:
            return []
        fts_query = _fts_query(query)
        if not fts_query:
            return []

        with connect_sqlite(self.repo.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    chunk_id,
                    bm25(child_chunk_fts) AS score
                FROM child_chunk_fts
                WHERE child_chunk_fts MATCH ?
                ORDER BY score
                LIMIT ?
                """,
                (fts_query, limit),
            ).fetchall()

        return [
            RetrievalCandidate(
                chunk_id=row["chunk_id"],
                rank=index + 1,
                score=-float(row["score"]),
                retriever="fts5",
            )
            for index, row in enumerate(rows)
        ]


def _fts_query(query: str) -> str:
    return " OR ".join(_TOKEN_RE.findall(query.lower()))
