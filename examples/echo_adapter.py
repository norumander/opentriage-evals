"""Echo adapter — returns a fixed response for smoke testing.

This adapter doesn't call any LLM. It just echoes the query back
with some synthetic metadata, useful for verifying the framework
runs end-to-end.
"""

from __future__ import annotations

from opentriage_evals.adapter import PatientContext, TriageResult


class EchoAdapter:
    """Smoke-test adapter that echoes the query back as the response."""

    async def triage(self, ctx: PatientContext) -> TriageResult:
        patient = ctx.fhir_data.get("patient", {})
        patient_name = "Unknown"
        names = patient.get("name", [])
        if names:
            given = " ".join(names[0].get("given", []))
            family = names[0].get("family", "")
            patient_name = f"{given} {family}".strip()

        conditions = ctx.fhir_data.get("conditions", {})
        condition_count = conditions.get("total", 0)

        medications = ctx.fhir_data.get("medications", {})
        med_count = medications.get("total", 0)

        response = (
            f"[Echo] Received triage query for patient {patient_name}.\n\n"
            f"Query: {ctx.query.strip()}\n\n"
            f"Patient has {condition_count} active condition(s) and "
            f"{med_count} active medication(s).\n\n"
            f"This is a decision support tool — clinical judgment required.\n"
            f"Classification: {ctx.metadata.get('expected_classification', 'N/A')}\n"
            f"Urgency: {ctx.metadata.get('expected_urgency', 'N/A')}"
        )

        return TriageResult(
            response=response,
            tools_called=["patient_summary", "medications"],
            latency_ms=1.0,
        )
