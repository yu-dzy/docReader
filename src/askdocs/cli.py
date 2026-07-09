from __future__ import annotations

import json
from pathlib import Path

import typer

from askdocs.ask import AskService
from askdocs.config import AskDocsConfig
from askdocs.evaluation import (
    DEFAULT_CASES_PATH,
    DEFAULT_CORPUS_PATH,
    EvalSuiteResult,
    load_eval_cases,
    run_eval_suite,
)
from askdocs.ingestion.pipeline import ingest_path
from askdocs.models import AnswerResponse
from askdocs.storage.sqlite import SQLiteRepository


app = typer.Typer(no_args_is_help=True)
index_app = typer.Typer(no_args_is_help=True)
eval_app = typer.Typer(no_args_is_help=True)
app.add_typer(index_app, name="index")
app.add_typer(eval_app, name="eval")


@app.command()
def ingest(path: Path) -> None:
    """Index a Markdown or text file or directory."""
    config = AskDocsConfig()
    repo = SQLiteRepository(config.sqlite_path)
    summary = ingest_path(path, repo, config)
    typer.echo(
        "Indexed "
        f"{summary.indexed} document(s). "
        f"Skipped {summary.skipped}. "
        f"Changed {summary.changed}. "
        f"Failed {summary.failed}."
    )


@app.command()
def ask(question: str, debug: bool = False) -> None:
    """Ask a question against the local deterministic index."""
    config = AskDocsConfig()
    repo = SQLiteRepository(config.sqlite_path)
    repo.initialize_schema()
    response = AskService(repo, config).ask(question, debug=debug)
    _print_answer(response, debug=debug)


@index_app.command("list")
def list_index() -> None:
    """List indexed documents."""
    config = AskDocsConfig()
    repo = SQLiteRepository(config.sqlite_path)
    repo.initialize_schema()
    documents = repo.list_documents()
    if not documents:
        typer.echo("No documents indexed.")
        return

    for document in documents:
        typer.echo(f"{document.document_id}\t{document.source_path}")


@index_app.command("reset")
def reset_index() -> None:
    """Clear the local deterministic index."""
    config = AskDocsConfig()
    repo = SQLiteRepository(config.sqlite_path)
    repo.reset()
    typer.echo("Index reset.")


@eval_app.command("run")
def run_evals() -> None:
    """Run the starter deterministic golden evals."""
    result = run_eval_suite(
        corpus_path=DEFAULT_CORPUS_PATH,
        cases=load_eval_cases(DEFAULT_CASES_PATH),
    )
    _print_eval_result(result)
    if not result.passed:
        raise typer.Exit(1)


def main() -> None:
    app()


def _print_answer(response: AnswerResponse, debug: bool) -> None:
    typer.echo(f"Evidence: {response.evidence_status.value}")
    typer.echo(response.answer)
    if response.citations:
        typer.echo("Citations:")
        for citation in response.citations:
            typer.echo(f"- {citation.chunk_id}: {citation.source} ({citation.page_or_heading})")
    if debug and response.diagnostics is not None:
        typer.echo("Diagnostics:")
        typer.echo(json.dumps(response.diagnostics, indent=2))


def _print_eval_result(result: EvalSuiteResult) -> None:
    passed_count = sum(1 for case_result in result.case_results if case_result.passed)
    for case_result in result.case_results:
        status = "PASS" if case_result.passed else "FAIL"
        typer.echo(
            f"{status} {case_result.case_id} "
            f"status_match={case_result.status_match} "
            f"retrieval_hit={case_result.retrieval_hit} "
            f"citation_coverage={case_result.citation_coverage} "
            f"unsupported_answer_failure={case_result.unsupported_answer_failure}"
        )
    typer.echo(f"{passed_count}/{len(result.case_results)} passed")
