from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "TAS Intelligence Network"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Gno blockchain configuration
    GNO_ENABLED: bool = False
    GNO_RPC: str = "https://rpc.onyx.testnets.gno.land:443"
    GNO_CHAIN_ID: str = "onyx-1"
    GNO_PACKAGE_PATH: str = (
        "gno.land/r/g13qnpystxks5h9tgr9807l5wjrfy2zsgkjgkn03/evidence"
    )
    GNO_WALLET_NAME: str = "tas-local-test"
    GNO_GAS_WANTED: int = 10000000
    GNO_GAS_FEE: str = "1000000ugnot"
    GNO_BINARY: str = "gnokey"
    GNO_TIMEOUT_SECONDS: int = 45

    # Optional OpenAI-compatible Featherless analysis adapter
    AI_PROVIDER: str = "none"
    FEATHERLESS_BASE_URL: str = "https://api.featherless.ai/v1"
    FEATHERLESS_API_KEY: str = ""
    FEATHERLESS_MODEL: str = ""
    AI_TIMEOUT_SECONDS: int = 35

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
