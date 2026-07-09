from askdocs.ingestion.extractors import extract_document


def test_extract_document_returns_plain_text_segment(tmp_path) -> None:
    source = tmp_path / "notes.txt"
    source.write_text("Hybrid retrieval combines lexical and semantic search.", encoding="utf-8")

    result = extract_document(source)

    assert result.warnings == []
    assert len(result.segments) == 1
    assert result.segments[0].text == "Hybrid retrieval combines lexical and semantic search."
    assert result.segments[0].source_path == str(source)
    assert result.segments[0].source_type == "text"
    assert result.segments[0].citation_label == "notes.txt"
    assert result.segments[0].title == "notes.txt"
    assert result.segments[0].heading is None


def test_extract_document_preserves_markdown_heading_segments(tmp_path) -> None:
    source = tmp_path / "architecture.md"
    source.write_text(
        "# Architecture\n\n"
        "Overview of the system.\n\n"
        "## Retrieval\n\n"
        "Hybrid search combines FTS5 and vector retrieval.\n\n"
        "## Citations\n\n"
        "Every factual claim needs a citation.\n",
        encoding="utf-8",
    )

    result = extract_document(source)

    assert result.warnings == []
    assert [segment.heading for segment in result.segments] == [
        "Architecture",
        "Retrieval",
        "Citations",
    ]
    assert [segment.text for segment in result.segments] == [
        "Overview of the system.",
        "Hybrid search combines FTS5 and vector retrieval.",
        "Every factual claim needs a citation.",
    ]
    assert result.segments[1].source_path == str(source)
    assert result.segments[1].source_type == "markdown"
    assert result.segments[1].title == "Architecture"
    assert result.segments[1].citation_label == "architecture.md, Retrieval"


def test_extract_document_skips_unsupported_files_with_warning(tmp_path) -> None:
    source = tmp_path / "deck.pptx"
    source.write_text("not supported in v1", encoding="utf-8")

    result = extract_document(source)

    assert result.segments == []
    assert len(result.warnings) == 1
    assert result.warnings[0].source_path == str(source)
    assert result.warnings[0].message == "Unsupported file type: .pptx"
