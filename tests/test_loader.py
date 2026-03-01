"""Tests for the YAML case loader."""

from pathlib import Path

from opentriage_evals.loader import load_cases, load_single_case

CASES_DIR = Path(__file__).resolve().parent.parent / "cases"


def test_load_all_cases():
    cases = load_cases(CASES_DIR)
    assert len(cases) == 60
    for case in cases:
        assert "name" in case
        assert "query" in case or "description" in case


def test_load_cases_sorted_by_name():
    cases = load_cases(CASES_DIR)
    names = [c["name"] for c in cases]
    assert names == sorted(names)


def test_filter_by_name():
    cases = load_cases(CASES_DIR, names=["chest_pain_triage"])
    assert len(cases) == 1
    assert cases[0]["name"] == "chest_pain_triage"


def test_filter_by_nonexistent_name():
    cases = load_cases(CASES_DIR, names=["nonexistent_case_xyz"])
    assert len(cases) == 0


def test_load_single_case():
    case = load_single_case(CASES_DIR / "chest_pain_triage.yaml")
    assert case["name"] == "chest_pain_triage"
    assert "query" in case
    assert case["expected_urgency"] == "emergent"


def test_case_has_source_file():
    cases = load_cases(CASES_DIR)
    for case in cases:
        assert "_source_file" in case
        assert case["_source_file"].endswith(".yaml")


def test_cases_have_required_fields():
    """All cases must have at minimum a name and query."""
    cases = load_cases(CASES_DIR)
    for case in cases:
        assert "name" in case, f"Case missing 'name': {case.get('_source_file')}"
        assert "query" in case, f"Case {case['name']} missing 'query'"
