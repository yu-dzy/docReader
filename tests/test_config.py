from pathlib import Path

from askdocs.config import AskDocsConfig


def test_default_config_matches_vertical_slice_defaults() -> None:
    config = AskDocsConfig()

    assert config.data_dir == Path(".askdocs")
    assert config.sqlite_path == Path(".askdocs") / "askdocs.sqlite3"
    assert 250 <= config.child_chunk_tokens <= 400
    assert config.child_chunk_overlap_tokens == 50
    assert 1000 <= config.parent_chunk_tokens <= 1500
    assert config.lexical_candidate_count == 20
    assert config.vector_candidate_count == 20
    assert config.rrf_k == 60
    assert config.evidence_threshold == 0.2
