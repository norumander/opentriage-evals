"""Adapter protocol for plugging any triage agent into the eval framework.

Users implement the ``TriageAdapter`` protocol — a single ``triage()`` method
that accepts a ``PatientContext`` and returns a ``TriageResult``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class PatientContext:
    """Input context for a single triage evaluation case.

    Attributes:
        case_name: Identifier for this test case (e.g. ``chest_pain_triage``).
        query: The clinical triage query text.
        patient_id: FHIR patient UUID.
        fhir_data: Complete FHIR R4 resources (patient, conditions, medications, etc.).
        metadata: Additional case metadata (expected_classification, expected_urgency, etc.).
    """

    case_name: str
    query: str
    patient_id: str
    fhir_data: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TriageResult:
    """Output from a triage adapter for one evaluation case.

    Attributes:
        response: The agent's triage response text.
        tools_called: List of tool names the agent invoked (for tool accuracy metrics).
        latency_ms: Wall-clock time in milliseconds.
        cost_usd: Estimated cost in USD (if available).
        metadata: Any additional data the adapter wants to report.
    """

    response: str
    tools_called: list[str] = field(default_factory=list)
    latency_ms: float | None = None
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class TriageAdapter(Protocol):
    """Protocol that any triage agent must implement for evaluation.

    Example::

        class MyAdapter:
            async def triage(self, ctx: PatientContext) -> TriageResult:
                response = await my_agent.run(ctx.query, ctx.fhir_data)
                return TriageResult(response=response)
    """

    async def triage(self, ctx: PatientContext) -> TriageResult: ...
