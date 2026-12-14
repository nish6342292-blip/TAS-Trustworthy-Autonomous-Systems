import pytest

from backend.services.gno_client import GnoClient, GnoClientError


def test_valid_evidence_id():
    assert GnoClient._validate_evidence_id("TAS-TEST-001") == "TAS-TEST-001"


@pytest.mark.parametrize("value", ["", " bad id", "a" * 101, "../unsafe"])
def test_invalid_evidence_id(value):
    with pytest.raises(ValueError):
        GnoClient._validate_evidence_id(value)


def test_valid_fingerprint():
    fingerprint = "a" * 64
    assert GnoClient._validate_fingerprint(fingerprint) == fingerprint


@pytest.mark.parametrize("value", ["", "abc", "g" * 64, "a" * 63])
def test_invalid_fingerprint(value):
    with pytest.raises(ValueError):
        GnoClient._validate_fingerprint(value)


def test_is_registered_reads_boolean(monkeypatch):
    client = GnoClient()
    expressions = []

    def fake_typed_value(expression):
        expressions.append(expression)
        return True

    monkeypatch.setattr(client, "_typed_value", fake_typed_value)

    assert client.is_registered("TAS-TEST-001") is True
    assert len(expressions) == 1
    assert '.Exists("TAS-TEST-001")' in expressions[0]


def test_verify_fingerprint_reads_boolean(monkeypatch):
    client = GnoClient()
    fingerprint = "b" * 64

    monkeypatch.setattr(client, "_typed_value", lambda expression: True)

    assert client.verify_fingerprint("TAS-TEST-002", fingerprint) is True


def test_is_registered_rejects_unexpected_result(monkeypatch):
    client = GnoClient()
    monkeypatch.setattr(client, "_typed_value", lambda expression: "yes")

    with pytest.raises(GnoClientError):
        client.is_registered("TAS-TEST-003")
