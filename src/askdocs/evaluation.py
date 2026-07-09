from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from askdocs.ask import AskService
from askdocs.config import AskDocsConfig
from askdocs.ingestion.pipeline import ingest_path
from askdocs.models import AnswerResponse, EvidenceStatus
from askdocs.storage.sqlite import SQLiteRepository


DEFAULT_REFUSAL = "I don't know based on the provided documents."
EVAL_FIXTURES_DIR = Path(__file__).parent / "eval_fixtures"
DEFAULT_CORPUS_PATH = EVAL_FIXTURES_DIR / "sample_corpus"
DEFAULT_CASES_PATH = EVAL_FIXTURES_DIR / "golden_cases.json"


@dataclass(frozen=True)
class ExpectedCitation:
    source_suffix: str
    page_or_heading: str


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    question: str
    expected_status: EvidenceStatus
    expected_citations: list[ExpectedCitation] = field(default_factory=list)


@dataclass(frozen=True)
class EvalCaseResult:
    case_id: str
    passed: bool
    expected_status: EvidenceStatus
    actual_status: EvidenceStatus
    retrieval_hit: bool
    status_match: bool
    citation_coverage: bool
    unsupported_answer_failure: bool
    answer: str


@dataclass(frozen=True)
class EvalSuiteResult:
    passed: bool
    case_results: list[EvalCaseResult]


def run_eval_suite(
    corpus_path: Path,
    cases: list[EvalCase],
) -> EvalSuiteResult:
    with tempfile.TemporaryDirectory(
        prefix="askdocs-eval-",
        ignore_cleanup_errors=True,
    ) as temp_dir:
        config = AskDocsConfig(data_dir=Path(temp_dir))
        repo = SQLiteRepository(config.sqlite_path)
        ingest_path(corpus_path, repo, config)

        case_results = [
            _run_case(case, AskService(repo=repo, config=config))
            for case in cases
        ]

    return EvalSuiteResult(
        passed=all(case_result.passed for case_result in case_results),
        case_results=case_results,
    )


def load_eval_cases(path: Path) -> list[EvalCase]:
    raw_cases = json.loads(path.read_text(encoding="utf-8"))
    return [
        EvalCase(
            case_id=str(raw_case["case_id"]),
            question=str(raw_case["question"]),
            expected_status=EvidenceStatus(str(raw_case["expected_status"])),
            expected_citations=[
                ExpectedCitation(
                    source_suffix=str(raw_citation["source_suffix"]),
                    page_or_heading=str(raw_citation["page_or_heading"]),
                )
                for raw_citation in raw_case.get("expected_citations", [])
            ],
        )
        for raw_case in raw_cases
    ]


def _run_case(case: EvalCase, ask_service: AskService) -> EvalCaseResult:
    response = ask_service.ask(case.question)
    status_match = response.evidence_status is case.expected_status
    retrieval_hit = _retrieval_hit(response, case.expected_citations)
    citation_coverage = _citation_coverage(response, case.expected_citations)
    unsupported_answer_failure = _unsupported_answer_failure(case, response)
    passed = (
        status_match
        and retrieval_hit
        and citation_coverage
        and not unsupported_answer_failure
    )

    return EvalCaseResult(
        case_id=case.case_id,
        passed=passed,
        expected_status=case.expected_status,
        actual_status=response.evidence_status,
        retrieval_hit=retrieval_hit,
        status_match=status_match,
        citation_coverage=citation_coverage,
        unsupported_answer_failure=unsupported_answer_failure,
        answer=response.answer,
    )


def _retrieval_hit(
    response: AnswerResponse,
    expected_citations: list[ExpectedCitation],
) -> bool:
    if not expected_citations:
        return True
    return all(
        any(
            chunk.source.endswith(expected.source_suffix)
            and chunk.page_or_heading == expected.page_or_heading
            for chunk in response.used_chunks
        )
        for expected in expected_citations
    )


def _citation_coverage(
    response: AnswerResponse,
    expected_citations: list[ExpectedCitation],
) -> bool:
    if not expected_citations:
        return True
    return all(
        any(
            citation.source.endswith(expected.source_suffix)
            and citation.page_or_heading == expected.page_or_heading
            for citation in response.citations
        )
        for expected in expected_citations
    )


def _unsupported_answer_failure(
    case: EvalCase,
    response: AnswerResponse,
) -> bool:
    if case.expected_status is not EvidenceStatus.INSUFFICIENT:
        return False
    return (
        response.evidence_status is not EvidenceStatus.INSUFFICIENT
        or response.answer != DEFAULT_REFUSAL
    )
