from typer.testing import CliRunner

from askdocs.cli import app


runner = CliRunner()


def test_cli_ingests_markdown_and_lists_index(tmp_path, monkeypatch) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    ingest_result = runner.invoke(app, ["ingest", "guide.md"])
    list_result = runner.invoke(app, ["index", "list"])

    assert ingest_result.exit_code == 0
    assert "Indexed 1 document" in ingest_result.output
    assert list_result.exit_code == 0
    assert "guide.md" in list_result.output


def test_cli_asks_supported_question_after_ingest(tmp_path, monkeypatch) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    runner.invoke(app, ["ingest", "guide.md"])
    ask_result = runner.invoke(
        app,
        ["ask", "How does hybrid retrieval work?"],
    )

    assert ask_result.exit_code == 0
    assert "Hybrid retrieval uses child chunks for precise search." in ask_result.output
    assert "Evidence: supported" in ask_result.output
    assert "Citations:" in ask_result.output
    assert "Diagnostics:" not in ask_result.output


def test_cli_shows_insufficient_evidence_for_unknown_question(
    tmp_path,
    monkeypatch,
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    runner.invoke(app, ["ingest", "guide.md"])
    ask_result = runner.invoke(
        app,
        ["ask", "What is the zanzibar deployment policy?"],
    )

    assert ask_result.exit_code == 0
    assert "Evidence: insufficient" in ask_result.output
    assert "I don't know based on the provided documents." in ask_result.output
    assert "Citations:" not in ask_result.output


def test_cli_debug_output_includes_retrieval_diagnostics(
    tmp_path,
    monkeypatch,
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    runner.invoke(app, ["ingest", "guide.md"])
    ask_result = runner.invoke(
        app,
        ["ask", "How does hybrid retrieval work?", "--debug"],
    )

    assert ask_result.exit_code == 0
    assert "Diagnostics:" in ask_result.output
    assert '"retrieval"' in ask_result.output
    assert '"reranked"' in ask_result.output
    assert '"validation"' in ask_result.output


def test_cli_reset_clears_local_index(tmp_path, monkeypatch) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    runner.invoke(app, ["ingest", "guide.md"])
    before_reset = runner.invoke(app, ["index", "list"])
    reset_result = runner.invoke(app, ["index", "reset"])
    after_reset = runner.invoke(app, ["index", "list"])

    assert "guide.md" in before_reset.output
    assert reset_result.exit_code == 0
    assert "Index reset." in reset_result.output
    assert after_reset.exit_code == 0
    assert "No documents indexed." in after_reset.output


def test_cli_eval_run_executes_starter_cases() -> None:
    result = runner.invoke(app, ["eval", "run"])

    assert result.exit_code == 0
    assert "PASS supported-retrieval" in result.output
    assert "PASS unanswerable-zanzibar" in result.output
    assert "retrieval_hit=True" in result.output
    assert "citation_coverage=True" in result.output
    assert "passed" in result.output
