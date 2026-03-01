"""HTTP adapter — calls any HTTP triage endpoint.

Point this at your own triage API by setting the TRIAGE_ENDPOINT
environment variable. The endpoint should accept POST with JSON body
and return a JSON response.

Expected request body:
    {"query": "...", "patient_id": "...", "fhir_data": {...}}

Expected response body:
    {"response": "...", "tools_called": [...]}
"""

from __future__ import annotations

import json
import os
import time

import httpx

from opentriage_evals.adapter import PatientContext, TriageResult


class HttpAdapter:
    """Adapter that calls an HTTP triage endpoint."""

    def __init__(
        self,
        endpoint: str | None = None,
        timeout: float = 60.0,
        headers: dict[str, str] | None = None,
    ):
        self.endpoint = endpoint or os.environ.get(
            "TRIAGE_ENDPOINT", "http://localhost:8080/api/triage"
        )
        self.timeout = timeout
        self.headers = headers or {}

    async def triage(self, ctx: PatientContext) -> TriageResult:
        payload = {
            "query": ctx.query,
            "patient_id": ctx.patient_id,
            "fhir_data": ctx.fhir_data,
        }

        start = time.monotonic()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                self.endpoint,
                json=payload,
                headers={"Content-Type": "application/json", **self.headers},
            )
            resp.raise_for_status()
        elapsed_ms = (time.monotonic() - start) * 1000

        data = resp.json()
        response_text = data.get("response", json.dumps(data))
        tools_called = data.get("tools_called", [])
        cost = data.get("cost_usd")

        return TriageResult(
            response=response_text,
            tools_called=tools_called,
            latency_ms=elapsed_ms,
            cost_usd=cost,
        )
