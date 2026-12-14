import pytest

from backend.services import gno_registry


@pytest.mark.asyncio
async def test_registry_count_parses_qeval(monkeypatch):
    async def fake_query(expression):
        assert expression.endswith(".Count()")
        return "height: 0\ndata: (1 int)"
    monkeypatch.setattr(gno_registry, "_query", fake_query)
    result = await gno_registry.registry_count()
    assert result["count"] == 1


@pytest.mark.asyncio
async def test_registry_exists_uses_gno_escaped_string_literal(monkeypatch):
    async def fake_query(expression):
        assert chr(92) + '"' in expression
        assert "TAS-TEST" in expression
        return "height: 0\ndata: (true bool)"
    monkeypatch.setattr(gno_registry, "_query", fake_query)
    result = await gno_registry.registry_evidence("TAS-TEST")
    assert result["exists_on_chain"] is True


@pytest.mark.asyncio
async def test_registry_fingerprint_verification(monkeypatch):
    async def fake_query(expression):
        assert "VerifyFingerprint" in expression
        assert chr(92) + '"' in expression
        assert "a" * 64 in expression
        return "height: 0\ndata: (true bool)"
    monkeypatch.setattr(gno_registry, "_query", fake_query)
    result = await gno_registry.registry_verify("TAS-TEST", "a" * 64)
    assert result["fingerprint_matches_on_chain"] is True


@pytest.mark.asyncio
async def test_registry_rejects_bad_fingerprint():
    with pytest.raises(ValueError):
        await gno_registry.registry_verify("TAS-TEST", "bad")


@pytest.mark.asyncio
async def test_registry_rejects_oversized_evidence_id():
    with pytest.raises(ValueError):
        await gno_registry.registry_evidence("x" * 129)
