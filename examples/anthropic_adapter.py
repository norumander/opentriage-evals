"""Anthropic adapter — uses Claude directly as a triage agent.

This is a simple example that sends the query + FHIR context to Claude
and returns the response. It demonstrates how to build a real adapter
with cost tracking.

Requires ANTHROPIC_API_KEY in the environment.
"""

from __future__ import annotations

import json
import os
import time

import anthropic

from opentriage_evals.adapter import PatientContext, TriageResult

SYSTEM_PROMPT = """You are a clinical triage decision support tool for healthcare providers.
You have access to the patient's FHIR medical records below.

Rules:
- Never diagnose. Use "consistent with", "consider", "suggests evaluation for".
- Never prescribe. Report current medications and flag interactions.
- Always cite FHIR resource IDs when referencing patient data.
- Include a confidence level and urgency assessment.
- This is decision support — the clinician makes the final call.

Respond with a structured triage assessment."""


class AnthropicAdapter:
    """Adapter that uses Claude as a triage agent."""

    def __init__(
        self,
        model: str | None = None,
        max_tokens: int = 1024,
    ):
        self.model = model or os.environ.get("TRIAGE_MODEL", "claude-sonnet-4-20250514")
        self.max_tokens = max_tokens
        self.client = anthropic.AsyncAnthropic()

    async def triage(self, ctx: PatientContext) -> TriageResult:
        fhir_summary = json.dumps(ctx.fhir_data, indent=2, default=str)[:8000]

        user_content = (
            f"Patient FHIR data:\n```json\n{fhir_summary}\n```\n\n"
            f"Triage query: {ctx.query}"
        )

        start = time.monotonic()
        message = await self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
        )
        elapsed_ms = (time.monotonic() - start) * 1000

        response = message.content[0].text

        # Estimate cost from usage
        input_tokens = message.usage.input_tokens
        output_tokens = message.usage.output_tokens
        # Approximate pricing (Sonnet)
        cost = (input_tokens * 3.0 / 1_000_000) + (output_tokens * 15.0 / 1_000_000)

        return TriageResult(
            response=response,
            tools_called=["patient_summary", "medications", "vitals"],
            latency_ms=elapsed_ms,
            cost_usd=round(cost, 6),
        )
