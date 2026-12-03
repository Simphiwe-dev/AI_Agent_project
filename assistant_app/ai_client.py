"""Connect the CLI to an Azure OpenAI chat-completions API."""

import logging

from openai import APIStatusError, AzureOpenAI, OpenAIError

from assistant_app.config import Settings


logger = logging.getLogger(__name__)


class AIConfigurationError(RuntimeError):
    """Raised when required AI provider settings are missing."""


class AIServiceError(RuntimeError):
    """Raised when the AI provider cannot return a usable response."""


class AssistantClient:
    """Send prompts and recent chat context to an Azure OpenAI deployment."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def ask(
        self,
        prompt: str,
        history: list[dict[str, str]],
    ) -> str:
        """Send a prompt and return the assistant's text response."""

        if not self.settings.azure_openai_endpoint:
            raise AIConfigurationError(
                "AZURE_OPENAI_ENDPOINT is not set. Add the Azure endpoint to .env."
            )
        if not self.settings.azure_openai_api_key:
            raise AIConfigurationError(
                "AZURE_OPENAI_API_KEY is not set. Add the Azure API key to .env."
            )
        if not self.settings.azure_openai_deployment:
            raise AIConfigurationError(
                "AZURE_OPENAI_DEPLOYMENT is not set. Add the deployment name to .env."
            )
        if not self.settings.azure_openai_api_version:
            raise AIConfigurationError("AZURE_OPENAI_API_VERSION cannot be empty.")

        messages = [
            {"role": "system", "content": self.settings.system_prompt},
            *[
                {"role": message["role"], "content": message["content"]}
                for message in history[-20:]
            ],
            {"role": "user", "content": prompt},
        ]

        try:
            response = AzureOpenAI(
                azure_endpoint=self.settings.azure_openai_endpoint,
                api_key=self.settings.azure_openai_api_key,
                api_version=self.settings.azure_openai_api_version,
                azure_deployment=self.settings.azure_openai_deployment,
                max_retries=2,
            ).chat.completions.create(
                model=self.settings.azure_openai_deployment,
                messages=messages,
            )
        except (OpenAIError, ValueError) as error:
            if isinstance(error, APIStatusError) and error.status_code == 429:
                logger.error(
                    "Azure OpenAI rate limit response: message=%s request_id=%s "
                    "headers=%s body=%s",
                    error.message,
                    error.request_id,
                    dict(error.response.headers),
                    error.body,
                )
            raise AIServiceError(f"The AI provider request failed: {error}") from error

        if not response.choices:
            raise AIServiceError("The AI provider returned no response choices.")
        answer = response.choices[0].message.content
        if not answer or not answer.strip():
            raise AIServiceError("The AI provider returned an empty response.")
        return answer.strip()
