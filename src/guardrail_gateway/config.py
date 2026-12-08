from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    classifier_base_url: str = "http://127.0.0.1:8001/v1"
    classifier_api_key: str = "local-dev-key"
    classifier_model: str = "meta-llama/Meta-Llama-3.1-8B-Instruct"
    classifier_timeout_seconds: float = Field(default=2.5, gt=0, le=30)

    main_llm_base_url: str = "http://127.0.0.1:8000/v1"
    main_llm_api_key: str = "local-dev-key"
    main_llm_model: str = "meta-llama/Meta-Llama-3.1-70B-Instruct"
    main_timeout_seconds: float = Field(default=30.0, gt=0, le=300)

    guardrail_fail_closed: bool = True
    guardrail_enable_nemo: bool = True
    guardrail_max_input_chars: int = Field(default=12_000, ge=1, le=100_000)
    guardrail_max_concurrent_checks: int = Field(default=32, ge=1, le=1024)
    nemo_config_path: str = str(Path(__file__).resolve().parent / "guardrails")


@lru_cache
def get_settings() -> Settings:
    return Settings()

