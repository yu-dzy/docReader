from askdocs.ask import AskService
from askdocs.config import AskDocsConfig
from askdocs.ingestion.pipeline import ingest_path
from askdocs.models import EvidenceStatus
from askdocs.storage.sqlite import SQLiteRepository


def test_ask_service_returns_supported_answer_for_known_question(tmp_path) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(evidence_threshold=0.5)
    ingest_path(source, repo, config)

    response = AskService(repo=repo, config=config).ask(
        "How does hybrid retrieval work?"
    )

    assert response.evidence_status is EvidenceStatus.SUPPORTED
    assert response.answer == (
        "Hybrid retrieval uses child chunks for precise search. "
        f"[{response.used_chunks[0].chunk_id}]"
    )
    assert [citation.chunk_id for citation in response.citations] == [
        response.used_chunks[0].chunk_id
    ]
    assert response.used_chunks[0].source == str(source)
    assert response.used_chunks[0].page_or_heading == "Retrieval"
    assert response.diagnostics is None


def test_ask_service_returns_insufficient_for_unanswerable_question(tmp_path) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(evidence_threshold=0.5)
    ingest_path(source, repo, config)

    response = AskService(repo=repo, config=config).ask(
        "What is the zanzibar deployment policy?"
    )

    assert response.evidence_status is EvidenceStatus.INSUFFICIENT
    assert response.answer == "I don't know based on the provided documents."
    assert response.citations == []
    assert response.used_chunks == []
    assert response.diagnostics is None


def test_ask_service_debug_includes_retrieval_and_validation_diagnostics(
    tmp_path,
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(evidence_threshold=0.5)
    ingest_path(source, repo, config)

    response = AskService(repo=repo, config=config).ask(
        "How does hybrid retrieval work?",
        debug=True,
    )

    assert response.evidence_status is EvidenceStatus.SUPPORTED
    assert response.diagnostics is not None
    assert set(response.diagnostics) == {
        "retrieval",
        "evidence",
        "generation",
        "validation",
    }
    assert set(response.diagnostics["retrieval"]) == {
        "lexical",
        "vector",
        "fused",
        "reranked",
    }
    assert response.diagnostics["retrieval"]["reranked"]
    assert response.diagnostics["evidence"]["evidence_status"] == "supported"
    assert response.diagnostics["generation"]["claims"]
    assert response.diagnostics["validation"] == {"valid": True, "errors": []}


def test_ask_service_can_return_conflicting_answer_for_conflicting_fixture(
    tmp_path,
) -> None:
    source = tmp_path / "policy.md"
    source.write_text(
        "# Policy\n\n"
        "## Remote Work\n"
        "Remote work is allowed.\n\n"
        "## Exceptions\n"
        "Remote work is not allowed.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(evidence_threshold=0.5, final_evidence_count=4)
    ingest_path(source, repo, config)

    response = AskService(repo=repo, config=config).ask(
        "Is remote work allowed?"
    )

    assert response.evidence_status is EvidenceStatus.CONFLICTING
    assert "The provided documents conflict:" in response.answer
    assert len(response.used_chunks) == 2
    assert {citation.evidence_text for citation in response.citations} == {
        "Remote work is allowed.",
        "Remote work is not allowed.",
    }
    assert response.diagnostics is None


def test_ask_service_does_not_use_prior_assistant_answers_as_evidence(
    tmp_path,
) -> None:
    source = tmp_path / "guide.md"
    source.write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )
    repo = SQLiteRepository(tmp_path / "askdocs.sqlite3")
    config = AskDocsConfig(evidence_threshold=0.5)
    ingest_path(source, repo, config)

    response = AskService(repo=repo, config=config).ask(
        "What is the zanzibar deployment policy?",
        prior_assistant_answers=[
            "The zanzibar deployment policy is approved for production."
        ],
    )

    assert response.evidence_status is EvidenceStatus.INSUFFICIENT
    assert response.answer == "I don't know based on the provided documents."
    assert response.citations == []
    assert response.used_chunks == []
