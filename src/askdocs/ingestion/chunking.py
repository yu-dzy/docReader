from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from askdocs.config import AskDocsConfig
from askdocs.models import ChildChunk, DocumentSegment, ParentChunk


@dataclass(frozen=True)
class ChunkingResult:
    parent_chunks: list[ParentChunk] = field(default_factory=list)
    child_chunks: list[ChildChunk] = field(default_factory=list)


def chunk_segments(
    document_id: str,
    segments: list[DocumentSegment],
    config: AskDocsConfig,
) -> ChunkingResult:
    parent_chunks: list[ParentChunk] = []
    child_chunks: list[ChildChunk] = []

    for index, segment in enumerate(segments):
        page_or_heading = _page_or_heading(segment)
        source = segment.source_path
        parent_id = _stable_id("parent", document_id, str(index), segment.text)
        parent = ParentChunk(
            parent_id=parent_id,
            document_id=document_id,
            text=segment.text,
            source=source,
            page_or_heading=page_or_heading,
            token_count=_token_count(segment.text),
            content_hash=_content_hash(segment.text),
        )
        parent_chunks.append(parent)
        for child_index, child_text in enumerate(_split_child_text(segment.text, config)):
            child_chunks.append(
                ChildChunk(
                    chunk_id=_stable_id(
                        "child",
                        document_id,
                        parent_id,
                        str(child_index),
                        child_text,
                    ),
                    parent_id=parent_id,
                    document_id=document_id,
                    text=child_text,
                    source=source,
                    page_or_heading=page_or_heading,
                    token_count=_token_count(child_text),
                    content_hash=_content_hash(child_text),
                )
            )

    return ChunkingResult(parent_chunks=parent_chunks, child_chunks=child_chunks)


def _page_or_heading(segment: DocumentSegment) -> str:
    if segment.heading:
        return segment.heading
    if segment.page_number is not None:
        return f"page {segment.page_number}"
    return segment.citation_label


def _token_count(text: str) -> int:
    return len(text.split())


def _split_child_text(text: str, config: AskDocsConfig) -> list[str]:
    tokens = text.split()
    if len(tokens) <= config.child_chunk_tokens:
        return [text]

    overlap = min(config.child_chunk_overlap_tokens, config.child_chunk_tokens - 1)
    step = config.child_chunk_tokens - overlap
    chunks: list[str] = []
    start = 0
    while start < len(tokens):
        chunk_tokens = tokens[start : start + config.child_chunk_tokens]
        chunks.append(" ".join(chunk_tokens))
        if start + config.child_chunk_tokens >= len(tokens):
            break
        start += step
    return chunks


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _stable_id(*parts: str) -> str:
    digest = hashlib.sha256("::".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"{parts[0]}-{digest}"
