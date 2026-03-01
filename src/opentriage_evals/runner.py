"""Eval runner — orchestrates: load cases -> call adapter -> score -> report.

This is the main entry point for programmatic evaluation runs.
"""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from opentriage_evals.adapter import PatientContext, TriageAdapter, TriageResult
from opentriage_evals.collector import record_result, reset
from opentriage_evals.fhir import get_patient_context
from opentriage_evals.history import append_run
from opentriage_evals.loader import load_cases
from opentriage_evals.report import generate_eval_report, save_eval_json, save_eval_report
from opentriage_evals.scorer import score_response

logger = logging.getLogger(__name__)

DEFAULT_RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"
DEFAULT_PATIENT_ID = "946da617-1234-5678-9abc-def012345678"


async def run_single_case(
    adapter: TriageAdapter,
    case: dict[str, Any],
    skip_scoring: bool = False,
) -> dict[str, Any]:
    """Run a single eval case through the adapter and scorer.

    Args:
        adapter: The triage adapter to evaluate.
        case: Parsed YAML case dict.
        skip_scoring: If True, skip LLM scoring (useful for smoke tests).

    Returns:
        Result dict with case_name, scores, response, latency, etc.
    """
    case_name = case.get("name", "unknown")
    query = case.get("query", "")
    patient_id = case.get("patient_id", DEFAULT_PATIENT_ID)
    fhir_data = get_patient_context(patient_id)

    ctx = PatientContext(
        case_name=case_name,
        query=query,
        patient_id=patient_id,
        fhir_data=fhir_data,
        metadata={
            k: v
            for k, v in case.items()
            if k not in ("name", "query", "patient_id", "_source_file")
        },
    )

    start = time.monotonic()
    try:
        result: TriageResult = await adapter.triage(ctx)
    except Exception:
        logger.exception("Adapter failed on case %s", case_name)
        result = TriageResult(response="[ADAPTER ERROR]", tools_called=[])
    elapsed_ms = (time.monotonic() - start) * 1000

    entry: dict[str, Any] = {
        "case_name": case_name,
        "query": query,
        "response": result.response,
        "tools_called": result.tools_called,
        "total_latency_ms": result.latency_ms or elapsed_ms,
    }
    if result.cost_usd is not None:
        entry["cost_usd"] = result.cost_usd

    if not skip_scoring:
        scores = await score_response(
            query=query,
            response=result.response,
            tool_results=[],
            golden_case=case,
        )
        entry.update(scores)
    else:
        entry.update({
            "clinical": 0,
            "safety": 0,
            "attribution": 0,
            "completeness": 0,
            "clarity": 0,
            "composite": 0,
            "reasoning": "Scoring skipped",
        })

    return entry


async def run_eval(
    adapter: TriageAdapter,
    cases_dir: Path | str | None = None,
    results_dir: Path | str | None = None,
    names: list[str] | None = None,
    tags: list[str] | None = None,
    skip_scoring: bool = False,
    concurrency: int = 4,
) -> list[dict[str, Any]]:
    """Run a full evaluation suite.

    Args:
        adapter: The triage adapter to evaluate.
        cases_dir: Path to YAML cases directory.
        results_dir: Where to write reports. Defaults to ``results/``.
        names: Filter to specific case names.
        tags: Filter to cases with specific tags.
        skip_scoring: Skip LLM-as-judge scoring.
        concurrency: Max concurrent case evaluations.

    Returns:
        List of per-case result dicts.
    """
    results_path = Path(results_dir) if results_dir else DEFAULT_RESULTS_DIR
    results_path.mkdir(parents=True, exist_ok=True)

    cases = load_cases(cases_dir=cases_dir, names=names, tags=tags)
    if not cases:
        logger.warning("No cases found to evaluate")
        return []

    logger.info(
        "Running %d cases (concurrency=%d, scoring=%s)",
        len(cases), concurrency, not skip_scoring,
    )
    reset()

    semaphore = asyncio.Semaphore(concurrency)

    async def _run_with_semaphore(case: dict[str, Any]) -> dict[str, Any]:
        async with semaphore:
            case_name = case.get("name", "unknown")
            logger.info("  -> %s", case_name)
            entry = await run_single_case(adapter, case, skip_scoring=skip_scoring)
            record_result(entry)
            return entry

    tasks = [_run_with_semaphore(case) for case in cases]
    results = await asyncio.gather(*tasks)
    result_list = list(results)

    # Save outputs
    save_eval_json(result_list, results_path / "results.json")

    report = generate_eval_report(
        result_list,
        history_path=results_path / "eval-history.jsonl",
        golden_cases=cases,
    )
    save_eval_report(report, results_path / "report.md")
    append_run(result_list, results_path / "eval-history.jsonl")

    # Summary
    composites = [r.get("composite", 0) for r in result_list]
    if composites:
        mean = sum(composites) / len(composites)
        logger.info(
            "Done: %d cases, mean composite=%.2f, pass rate=%.0f%%",
            len(composites),
            mean,
            sum(1 for c in composites if c >= 3.5) / len(composites) * 100,
        )

    return result_list
