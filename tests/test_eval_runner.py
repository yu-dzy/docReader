from askdocs.evaluation import EvalCase, ExpectedCitation, run_eval_suite
from askdocs.models import EvidenceStatus


def test_eval_runner_reports_supported_and_unanswerable_cases(tmp_path) -> None:
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "guide.md").write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )

    result = run_eval_suite(
        corpus_path=corpus,
        cases=[
            EvalCase(
                case_id="supported-retrieval",
                question="How does hybrid retrieval work?",
                expected_status=EvidenceStatus.SUPPORTED,
                expected_citations=[
                    ExpectedCitation(
                        source_suffix="guide.md",
                        page_or_heading="Retrieval",
                    )
                ],
            ),
            EvalCase(
                case_id="unanswerable-zanzibar",
                question="What is the zanzibar deployment policy?",
                expected_status=EvidenceStatus.INSUFFICIENT,
            ),
        ],
    )

    assert result.passed is True
    assert [case.case_id for case in result.case_results] == [
        "supported-retrieval",
        "unanswerable-zanzibar",
    ]

    supported = result.case_results[0]
    assert supported.passed is True
    assert supported.status_match is True
    assert supported.retrieval_hit is True
    assert supported.citation_coverage is True
    assert supported.unsupported_answer_failure is False

    unanswerable = result.case_results[1]
    assert unanswerable.passed is True
    assert unanswerable.actual_status is EvidenceStatus.INSUFFICIENT
    assert unanswerable.status_match is True
    assert unanswerable.unsupported_answer_failure is False


def test_eval_runner_reports_failed_expected_status_and_citation_checks(tmp_path) -> None:
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "guide.md").write_text(
        "# Guide\n\n"
        "## Retrieval\n"
        "Hybrid retrieval uses child chunks for precise search.\n",
        encoding="utf-8",
    )

    result = run_eval_suite(
        corpus_path=corpus,
        cases=[
            EvalCase(
                case_id="wrong-expectation",
                question="How does hybrid retrieval work?",
                expected_status=EvidenceStatus.INSUFFICIENT,
                expected_citations=[
                    ExpectedCitation(
                        source_suffix="missing.md",
                        page_or_heading="Missing",
                    )
                ],
            )
        ],
    )

    failed = result.case_results[0]
    assert result.passed is False
    assert failed.passed is False
    assert failed.status_match is False
    assert failed.retrieval_hit is False
    assert failed.citation_coverage is False
    assert failed.unsupported_answer_failure is True
