"""FHIR mock data for clinical triage evaluation.

Provides bundled patient profiles and FHIR R4 resources so evaluations
can run without a live FHIR server.
"""

from __future__ import annotations

from typing import Any

from opentriage_evals.fhir.profiles import PROFILES, PatientProfile, get_mock_profile


def get_patient_context(patient_id: str) -> dict[str, Any]:
    """Return a complete patient context dict for the given patient ID.

    The returned dict contains keys: patient, conditions, allergies,
    medications, vitals, encounters, practitioners, appointments.
    Each value is a FHIR R4 resource or Bundle.

    Falls back to the default Jane TestPatient profile if the ID is unknown.
    """
    return get_mock_profile(patient_id)


def list_patients() -> dict[str, str]:
    """Return a mapping of patient_id -> display name for all profiles."""
    result: dict[str, str] = {}
    for pid, profile in PROFILES.items():
        patient = profile.get("patient", {})
        names = patient.get("name", [{}])
        if names:
            given = " ".join(names[0].get("given", []))
            family = names[0].get("family", "")
            result[pid] = f"{given} {family}".strip()
        else:
            result[pid] = pid
    return result


__all__ = [
    "PatientProfile",
    "get_mock_profile",
    "get_patient_context",
    "list_patients",
]
