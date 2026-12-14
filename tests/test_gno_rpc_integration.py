import pytest

from backend.services.gno_rpc import inspect_gno_transaction


@pytest.mark.asyncio
async def test_gno_transaction_hash_validation():
    with pytest.raises(ValueError):
        await inspect_gno_transaction("not-a-real-hash")


@pytest.mark.asyncio
async def test_gno_transaction_hash_accepts_64_hex(monkeypatch):
    from backend.config import settings

    monkeypatch.setattr(settings, "GNO_RPC", "")
    result = await inspect_gno_transaction("a" * 64)
    assert result["found"] is False
    assert result["confirmed"] is False
