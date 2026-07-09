from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AskDocsConfig:
    data_dir: Path = Path(".askdocs")
    sqlite_path: Path | None = None
    child_chunk_tokens: int = 350
    child_chunk_overlap_tokens: int = 50
    parent_chunk_tokens: int = 1200
    lexical_candidate_count: int = 20
    vector_candidate_count: int = 20
    rrf_k: int = 60
    evidence_threshold: float = 0.2
    final_evidence_count: int = 4

    def __post_init__(self) -> None:
        if self.sqlite_path is None:
            object.__setattr__(
                self,
                "sqlite_path",
                self.data_dir / "askdocs.sqlite3",
            )
