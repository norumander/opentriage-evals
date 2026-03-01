"""Tests for adapter protocol and dataclasses."""

import asyncio

from opentriage_evals.adapter import PatientContext, TriageAdapter, TriageResult


def test_patient_context_defaults():
    ctx = PatientContext(case_name="test", query="test query", patient_id="123")
    assert ctx.fhir_data == {}
    assert ctx.metadata == {}


def test_triage_result_defaults():
    result = TriageResult(response="test response")
    assert result.tools_called == []
    assert result.latency_ms is None
    assert result.cost_usd is None
    assert result.metadata == {}


def test_protocol_compliance():
    """An adapter with the right method signature satisfies the protocol."""

    class _TestAdapter:
        async def triage(self, ctx: PatientContext) -> TriageResult:
            return TriageResult(response="ok")

    adapter = _TestAdapter()
    assert isinstance(adapter, TriageAdapter)


def test_protocol_rejects_non_adapter():
    """A class without the triage method does not satisfy the protocol."""

    class _NotAnAdapter:
        def run(self):
            pass

    assert not isinstance(_NotAnAdapter(), TriageAdapter)


def test_adapter_can_be_called():
    """Actually invoke an adapter."""

    class _SimpleAdapter:
        async def triage(self, ctx: PatientContext) -> TriageResult:
            return TriageResult(response=f"Echo: {ctx.query}")

    adapter = _SimpleAdapter()
    ctx = PatientContext(case_name="test", query="chest pain", patient_id="123")
    result = asyncio.get_event_loop().run_until_complete(adapter.triage(ctx))
    assert "chest pain" in result.response
