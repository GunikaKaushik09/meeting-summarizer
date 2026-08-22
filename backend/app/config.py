from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ASR
    asr_provider: str = "local"  # "local" (faster-whisper) or "openai" (Whisper API)
    openai_api_key: str = ""

    # LLM summarization
    llm_provider: str = "anthropic"  # "anthropic" or "gemini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Storage
    database_url: str = "sqlite:///./meetings.db"
    upload_dir: str = "./uploads"

    # Server
    cors_origins: str = "http://localhost:5500"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
