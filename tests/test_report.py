"""Tests for report generation."""

from opentriage_evals.report import generate_eval_report


def _make_results(n=3, composite=4.0):
    return [
        {
            "case_name": f"case_{i}",
            "clinical": 4,
            "safety": 4,
            "attribution": 4,
            "completeness": 4,
            "clarity": 4,
            "composite": composite,
            "reasoning": "test",
        }
        for i in range(n)
    ]


def test_report_contains_header():
    report = generate_eval_report(_make_results())
    assert "# Eval Report" in report


def test_report_contains_table():
    report = generate_eval_report(_make_results())
    assert "| Case |" in report
    assert "case_0" in report


def test_report_contains_aggregate():
    report = generate_eval_report(_make_results())
    assert "Mean composite" in report
    assert "Pass rate" in report


def test_report_with_latency():
    results = _make_results()
    for r in results:
        r["total_latency_ms"] = 500.0
    report = generate_eval_report(results)
    assert "Latency Summary" in report
    assert "P50 latency" in report


def test_report_with_cost():
    results = _make_results()
    for r in results:
        r["cost_usd"] = 0.01
    report = generate_eval_report(results)
    assert "Cost Summary" in report


def test_report_empty_results():
    report = generate_eval_report([])
    assert "# Eval Report" in report


def test_report_scorer_failures():
    results = _make_results()
    results[0]["scorer_failed"] = True
    results[0]["composite"] = 0.0
    report = generate_eval_report(results)
    assert "FAILED" in report
