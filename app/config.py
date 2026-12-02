from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Required: no default, so the app fails fast at startup if it's missing.
    openai_api_key: SecretStr

    # Optional: defaults match .env.example.
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    db_path: str = "data/disputedesk.db"
    chroma_dir: str = "data/chroma"

    # Hard cap on agent iterations: bounds cost and latency, and stops runaway loops.
    max_agent_iters: int = Field(default=5, ge=1, le=5)

    # Optional: Langfuse tracing and API key protection (both off when unset).
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"
    app_api_key: SecretStr | None = None

    # Max triage calls per client (each call costs OpenAI money). Format: "10/minute".
    triage_rate_limit: str = "10/minute"


def get_settings() -> Settings:
    return Settings()
