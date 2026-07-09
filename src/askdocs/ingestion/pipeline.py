from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from askdocs.config import AskDocsConfig
from askdocs.ingestion.chunking import chunk_segments
from askdocs.ingestion.extractors import extract_document
from askdocs.models import DocumentRecord, IngestionWarningRecord
from askdocs.storage.sqlite import SQLiteRepository


@dataclass(frozen=True)
class IngestionSummary:
    indexed: int = 0
    skipped: int = 0
    changed: int = 0
    failed: int = 0


def ingest_path(
    path: Path,
    repo: SQLiteRepository,
    config: AskDocsConfig,
) -> IngestionSummary:
    repo.initialize_schema()
    if path.is_dir():
        paths = sorted(
            file_path
            for file_path in path.rglob("*")
            if file_path.is_file()
        )
    else:
        paths = [path]

    indexed = 0
    skipped = 0
    changed = 0
    failed = 0
    for source_path in paths:
        try:
            content_hash = _file_hash(source_path)
            existing = repo.get_document_by_source_path(str(source_path))
            if existing is not None and existing.content_hash == content_hash:
                skipped += 1
                continue

            document_id = (
                existing.document_id
                if existing is not None
                else f"doc-{len(repo.list_documents()) + 1}"
            )
            extraction = extract_document(source_path)
            if extraction.warnings:
                for warning in extraction.warnings:
                    repo.insert_ingestion_warning(
                        IngestionWarningRecord(
                            source_path=warning.source_path,
                            message=warning.message,
                        )
                    )
                failed += 1
                continue
            if existing is not None:
                repo.delete_document(existing.document_id)
            source_type = extraction.segments[0].source_type
            repo.insert_document(
                DocumentRecord(
                    document_id=document_id,
                    source_path=str(source_path),
                    source_type=source_type,
                    content_hash=content_hash,
                )
            )
            chunks = chunk_segments(document_id, extraction.segments, config)
            for parent_chunk in chunks.parent_chunks:
                repo.insert_parent_chunk(parent_chunk)
            for child_chunk in chunks.child_chunks:
                repo.insert_child_chunk(child_chunk)
            if existing is None:
                indexed += 1
            else:
                changed += 1
        except Exception:
            failed += 1

    return IngestionSummary(
        indexed=indexed,
        skipped=skipped,
        changed=changed,
        failed=failed,
    )


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
