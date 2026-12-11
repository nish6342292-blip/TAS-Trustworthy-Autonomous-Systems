"""TAS configuration — environment-driven, no hardcoded secrets."""
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    app_name: str = "TAS — Autonomous AI Intelligence & On-chain Verification"
    app_version: str = "0.1.0"
    debug: bool = False

    # Database
    database_url: str = Field(default="sqlite:///./tas.db", alias="DATABASE_URL")

    # OpenAI-compatible API (optional)
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")

    # Gno.land
    gno_rpc: str = Field(default="https://rpc.onyx.testnets.gno.land:443", alias="GNO_RPC")
    gno_chain_id: str = Field(default="onyx-1", alias="GNO_CHAIN_ID")
    gno_realm_path: str = Field(default="gno.land/r/demo/tas", alias="GNO_REALM_PATH")
    gno_mainnet_rpc: str = Field(default="https://rpc.gno.land:443", alias="GNO_MAINNET_RPC")
    gno_mainnet_chain_id: str = Field(default="gnoland-1", alias="GNO_MAINNET_CHAIN_ID")

    # Security
    rate_limit_per_minute: int = 60
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
