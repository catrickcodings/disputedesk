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

    # Safety limit from CLAUDE.md: the agent loop may run at most 5 times.
    max_agent_iters: int = Field(default=5, ge=1, le=5)

    # Used later (Step 11 Langfuse, Step 13 API protection). Optional for now.
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"
    app_api_key: SecretStr | None = None

    # Max triage calls per client (each call costs OpenAI money). Format: "10/minute".
    triage_rate_limit: str = "10/minute"


def get_settings() -> Settings:
    return Settings()
