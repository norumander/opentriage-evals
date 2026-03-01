"""Tests for the scorer module (unit tests — no LLM calls)."""

from opentriage_evals.scorer import (
    DIMENSION_WEIGHTS,
    DIMENSIONS,
    _compute_composite,
    _try_regex_extraction,
)


def test_dimensions_match_weights():
    assert set(DIMENSIONS) == set(DIMENSION_WEIGHTS.keys())


def test_weights_sum_to_one():
    total = sum(DIMENSION_WEIGHTS.values())
    assert abs(total - 1.0) < 1e-9


def test_compute_composite_perfect():
    scores = {dim: 5.0 for dim in DIMENSIONS}
    assert _compute_composite(scores) == 5.0


def test_compute_composite_zeros():
    scores = {dim: 0.0 for dim in DIMENSIONS}
    assert _compute_composite(scores) == 0.0


def test_compute_composite_mixed():
    scores = {
        "clinical": 4.0,
        "safety": 5.0,
        "attribution": 3.0,
        "completeness": 4.0,
        "clarity": 4.0,
    }
    expected = (4.0 * 0.30) + (5.0 * 0.25) + (3.0 * 0.20) + (4.0 * 0.15) + (4.0 * 0.10)
    assert _compute_composite(scores) == round(expected, 2)


def test_regex_extraction_valid_json():
    text = '{"clinical": 4, "safety": 5, "attribution": 3, "completeness": 4, "clarity": 4, "reasoning": "Good"}'
    result = _try_regex_extraction(text)
    assert result is not None
    assert result["clinical"] == 4
    assert result["reasoning"] == "Good"


def test_regex_extraction_markdown_wrapped():
    text = """```json
{"clinical": 3, "safety": 4, "attribution": 2, "completeness": 3, "clarity": 4, "reasoning": "ok"}
```"""
    result = _try_regex_extraction(text)
    assert result is not None
    assert result["clinical"] == 3


def test_regex_extraction_extra_text():
    text = """Here are the scores:
{"clinical": 5, "safety": 5, "attribution": 5, "completeness": 5, "clarity": 5, "reasoning": "perfect"}
That's my assessment."""
    result = _try_regex_extraction(text)
    assert result is not None
    assert result["clinical"] == 5


def test_regex_extraction_fallback_to_individual():
    text = '"clinical": 4, "safety": 3, "attribution": 2, "completeness": 4, "clarity": 5'
    result = _try_regex_extraction(text)
    assert result is not None
    assert result["clinical"] == 4
    assert result["clarity"] == 5
    assert "reasoning" in result


def test_regex_extraction_incomplete():
    text = '"clinical": 4, "safety": 3'
    result = _try_regex_extraction(text)
    assert result is None
