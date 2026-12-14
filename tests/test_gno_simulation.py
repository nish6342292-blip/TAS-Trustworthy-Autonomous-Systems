import pytest

from scripts.simulate_gno_registration import validate_inputs


def test_valid_simulation_inputs():
    validate_inputs("TAS-TEST-001", "a" * 64)


@pytest.mark.parametrize(
    "evidence_id",
    ["", "bad id", "../unsafe", "a" * 101],
)
def test_invalid_simulation_evidence_id(evidence_id):
    with pytest.raises(ValueError, match="Invalid evidence ID"):
        validate_inputs(evidence_id, "a" * 64)


@pytest.mark.parametrize(
    "fingerprint",
    ["", "abc", "g" * 64, "a" * 63],
)
def test_invalid_simulation_fingerprint(fingerprint):
    with pytest.raises(ValueError, match="64-character SHA-256"):
        validate_inputs("TAS-TEST-001", fingerprint)
