"""Tests for FHIR mock profiles."""

from opentriage_evals.fhir import get_patient_context, list_patients
from opentriage_evals.fhir.profiles import (
    PROFILES,
    PROFILE_JANE,
    get_mock_profile,
)


def test_profiles_count():
    assert len(PROFILES) == 6


def test_default_profile_is_jane():
    profile = get_mock_profile("nonexistent-id")
    assert profile is PROFILE_JANE


def test_all_profiles_have_required_keys():
    required_keys = {
        "patient", "conditions", "allergies", "medications",
        "vitals", "encounters", "practitioners", "appointments",
    }
    for pid, profile in PROFILES.items():
        assert required_keys.issubset(profile.keys()), f"Profile {pid} missing keys"


def test_patient_resources_have_id():
    for pid, profile in PROFILES.items():
        patient = profile["patient"]
        assert "id" in patient, f"Profile {pid} patient missing 'id'"
        assert patient["resourceType"] == "Patient"


def test_bundles_have_entries():
    for pid, profile in PROFILES.items():
        for key in ["conditions", "medications", "vitals"]:
            bundle = profile[key]
            assert bundle["resourceType"] == "Bundle"
            assert "total" in bundle
            assert "entry" in bundle


def test_get_patient_context():
    ctx = get_patient_context("946da617-1234-5678-9abc-def012345678")
    assert "patient" in ctx
    assert ctx["patient"]["resourceType"] == "Patient"


def test_list_patients():
    patients = list_patients()
    assert len(patients) == 6
    # Jane should be in the list
    jane_id = "946da617-1234-5678-9abc-def012345678"
    assert jane_id in patients
    assert "Jane" in patients[jane_id]
