from __future__ import annotations

from dataclasses import dataclass, field, fields
from enum import Enum
from typing import Any, TypeVar


T = TypeVar("T", bound="DictModel")


class DictModel:
    def to_dict(self) -> dict[str, Any]:
        return {
            model_field.name: getattr(self, model_field.name)
            for model_field in fields(self)
        }

    @classmethod
    def from_dict(cls: type[T], data: dict[str, Any]) -> T:
        return cls(**data)


class EvidenceStatus(str, Enum):
    SUPPORTED = "supported"
    INSUFFICIENT = "insufficient"
    CONFLICTING = "conflicting"


@dataclass(frozen=True)
class DocumentSegment(DictModel):
    text: str
    source_path: str
    source_type: str
    citation_label: str
    title: str | None = None
    heading: str | None = None
    page_number: int | None = None


@dataclass(frozen=True)
class DocumentRecord(DictModel):
    document_id: str
    source_path: str
    source_type: str
    content_hash: str


@dataclass(frozen=True)
class IngestionWarningRecord(DictModel):
    source_path: str
    message: str
    document_id: str | None = None


@dataclass(frozen=True)
class ParentChunk(DictModel):
    parent_id: str
    document_id: str
    text: str
    source: str
    page_or_heading: str
    token_count: int
    content_hash: str


@dataclass(frozen=True)
class ChildChunk(DictModel):
    chunk_id: str
    parent_id: str
    document_id: str
    text: str
    source: str
    page_or_heading: str
    token_count: int
    content_hash: str


@dataclass(frozen=True)
class Citation:
    source: str
    page_or_heading: str
    chunk_id: str
    evidence_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "page_or_heading": self.page_or_heading,
            "chunk_id": self.chunk_id,
            "evidence_text": self.evidence_text,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Citation:
        return cls(
            source=str(data["source"]),
            page_or_heading=str(data["page_or_heading"]),
            chunk_id=str(data["chunk_id"]),
            evidence_text=str(data["evidence_text"]),
        )


@dataclass(frozen=True)
class RetrievalCandidate(DictModel):
    chunk_id: str
    rank: int
    score: float
    retriever: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class EvidenceChunk:
    chunk_id: str
    parent_id: str
    source: str
    page_or_heading: str
    text: str
    rerank_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "parent_id": self.parent_id,
            "source": self.source,
            "page_or_heading": self.page_or_heading,
            "text": self.text,
            "rerank_score": self.rerank_score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceChunk:
        return cls(
            chunk_id=str(data["chunk_id"]),
            parent_id=str(data["parent_id"]),
            source=str(data["source"]),
            page_or_heading=str(data["page_or_heading"]),
            text=str(data["text"]),
            rerank_score=float(data["rerank_score"]),
        )


@dataclass(frozen=True)
class AnswerResponse:
    answer: str
    citations: list[Citation]
    evidence_status: EvidenceStatus
    used_chunks: list[EvidenceChunk]
    diagnostics: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "answer": self.answer,
            "citations": [citation.to_dict() for citation in self.citations],
            "evidence_status": self.evidence_status.value,
            "used_chunks": [chunk.to_dict() for chunk in self.used_chunks],
        }
        if self.diagnostics is not None:
            data["diagnostics"] = self.diagnostics
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AnswerResponse:
        return cls(
            answer=str(data["answer"]),
            citations=[
                Citation.from_dict(citation)
                for citation in data.get("citations", [])
            ],
            evidence_status=EvidenceStatus(str(data["evidence_status"])),
            used_chunks=[
                EvidenceChunk.from_dict(chunk)
                for chunk in data.get("used_chunks", [])
            ],
            diagnostics=data.get("diagnostics"),
        )
