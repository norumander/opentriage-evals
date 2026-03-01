"""Tests for history tracking."""

import json

from opentriage_evals.history import (
    append_run,
    compute_tool_accuracy,
    detect_regression,
    load_history,
)


def test_append_and_load(tmp_path):
    path = tmp_path / "history.jsonl"
    results = [
        {"composite": 4.0},
        {"composite": 3.5},
        {"composite": 5.0},
    ]
    summary = append_run(results, path)
    assert summary["num_cases"] == 3
    assert summary["mean_composite"] > 0

    history = load_history(path)
    assert len(history) == 1
    assert history[0]["num_cases"] == 3


def test_append_multiple_runs(tmp_path):
    path = tmp_path / "history.jsonl"
    append_run([{"composite": 4.0}], path)
    append_run([{"composite": 3.0}], path)

    history = load_history(path)
    assert len(history) == 2


def test_load_nonexistent(tmp_path):
    history = load_history(tmp_path / "nope.jsonl")
    assert history == []


def test_detect_regression_mean():
    current = {"mean_composite": 3.0, "pass_rate": 0.8, "p50_composite": 3.5}
    previous = {"mean_composite": 3.5, "pass_rate": 0.8, "p50_composite": 3.5}
    regressions = detect_regression(current, previous)
    assert any("Mean composite dropped" in r for r in regressions)


def test_detect_regression_pass_rate():
    current = {"mean_composite": 4.0, "pass_rate": 0.5, "p50_composite": 4.0}
    previous = {"mean_composite": 4.0, "pass_rate": 0.8, "p50_composite": 4.0}
    regressions = detect_regression(current, previous)
    assert any("Pass rate dropped" in r for r in regressions)


def test_no_regression():
    current = {"mean_composite": 4.0, "pass_rate": 0.9, "p50_composite": 4.0}
    previous = {"mean_composite": 3.9, "pass_rate": 0.85, "p50_composite": 3.9}
    regressions = detect_regression(current, previous)
    assert regressions == []


def test_tool_accuracy_perfect():
    results = [
        {"case_name": "c1", "tools_called": ["a", "b"]},
    ]
    golden = [
        {"name": "c1", "expected_tools_called": ["a", "b"]},
    ]
    acc = compute_tool_accuracy(results, golden)
    assert acc["precision"] == 1.0
    assert acc["recall"] == 1.0
    assert acc["f1"] == 1.0


def test_tool_accuracy_partial():
    results = [
        {"case_name": "c1", "tools_called": ["a", "b", "c"]},
    ]
    golden = [
        {"name": "c1", "expected_tools_called": ["a", "b"]},
    ]
    acc = compute_tool_accuracy(results, golden)
    assert acc["recall"] == 1.0
    assert acc["precision"] < 1.0


def test_tool_accuracy_empty():
    acc = compute_tool_accuracy([], [])
    assert acc["f1"] == 0.0
