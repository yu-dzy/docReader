from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from askdocs.models import DocumentSegment


@dataclass(frozen=True)
class ExtractionResult:
    segments: list[DocumentSegment] = field(default_factory=list)
    warnings: list[ExtractionWarning] = field(default_factory=list)


@dataclass(frozen=True)
class ExtractionWarning:
    source_path: str
    message: str


def extract_document(path: Path) -> ExtractionResult:
    if path.suffix.lower() == ".txt":
        return _extract_text(path)
    if path.suffix.lower() == ".md":
        return _extract_markdown(path)
    return ExtractionResult(
        warnings=[
            ExtractionWarning(
                source_path=str(path),
                message=f"Unsupported file type: {path.suffix}",
            )
        ]
    )


def _extract_text(path: Path) -> ExtractionResult:
    text = path.read_text(encoding="utf-8").strip()
    segment = DocumentSegment(
        text=text,
        source_path=str(path),
        source_type="text",
        citation_label=path.name,
        title=path.name,
    )
    return ExtractionResult(segments=[segment])


def _extract_markdown(path: Path) -> ExtractionResult:
    title: str | None = None
    current_heading: str | None = None
    current_lines: list[str] = []
    segments: list[DocumentSegment] = []

    def flush_section() -> None:
        if current_heading is None:
            return
        text = "\n".join(line for line in current_lines).strip()
        if not text:
            return
        segments.append(
            DocumentSegment(
                text=text,
                source_path=str(path),
                source_type="markdown",
                citation_label=f"{path.name}, {current_heading}",
                title=title or path.name,
                heading=current_heading,
            )
        )

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("#"):
            marker, _, heading = stripped.partition(" ")
            if marker and set(marker) == {"#"} and heading.strip():
                flush_section()
                current_heading = heading.strip()
                current_lines = []
                if title is None and len(marker) == 1:
                    title = current_heading
                continue
        current_lines.append(raw_line)

    flush_section()
    return ExtractionResult(segments=segments)
