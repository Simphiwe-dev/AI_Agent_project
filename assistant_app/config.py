"""Load application settings from environment variables and an optional .env file."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _azure_openai_endpoint_from_environment() -> str:
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT", "").strip()
    parsed_endpoint = urlsplit(endpoint)
    if parsed_endpoint.path.rstrip("/") == "/openai/v1":
        return urlunsplit(parsed_endpoint._replace(path="/"))
    return endpoint


@dataclass(frozen=True)
class Settings:
    """Settings used to connect to an Azure OpenAI deployment."""

    azure_openai_endpoint: str = field(
        default_factory=_azure_openai_endpoint_from_environment
    )
    azure_openai_api_key: str = field(
        default_factory=lambda: os.getenv("AZURE_OPENAI_API_KEY", "").strip()
    )
    azure_openai_deployment: str = field(
        default_factory=lambda: os.getenv("AZURE_OPENAI_DEPLOYMENT", "").strip()
    )
    azure_openai_api_version: str = field(
        default_factory=lambda: os.getenv(
            "AZURE_OPENAI_API_VERSION",
            "2024-10-21",
        ).strip()
    )
    system_prompt: str = field(
        default_factory=lambda: os.getenv(
            "AI_SYSTEM_PROMPT",
            "You are a helpful, clear, and friendly AI assistant.",
        ).strip()
    )


def load_settings() -> Settings:
    """Return settings after the optional .env file has been loaded."""

    load_dotenv(PROJECT_ROOT / ".env")
    return Settings()
