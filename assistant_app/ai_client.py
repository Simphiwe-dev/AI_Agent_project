"""Connect the CLI to an Azure OpenAI chat-completions API."""

import logging
from collections.abc import AsyncIterator
from typing import NoReturn

from openai import APIStatusError, AsyncAzureOpenAI, AzureOpenAI, OpenAIError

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

        self._validate_configuration()
        messages = self._build_messages(prompt, history)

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
            self._raise_provider_error(error)

        if not response.choices:
            raise AIServiceError("The AI provider returned no response choices.")
        answer = response.choices[0].message.content
        if not answer or not answer.strip():
            raise AIServiceError("The AI provider returned an empty response.")
        return answer.strip()

    async def stream(
        self,
        prompt: str,
        history: list[dict[str, str]],
    ) -> AsyncIterator[str]:
        """Yield assistant text as Azure OpenAI sends streamed content chunks."""

        self._validate_configuration()
        messages = self._build_messages(prompt, history)
        response_parts: list[str] = []

        try:
            async with AsyncAzureOpenAI(
                azure_endpoint=self.settings.azure_openai_endpoint,
                api_key=self.settings.azure_openai_api_key,
                api_version=self.settings.azure_openai_api_version,
                azure_deployment=self.settings.azure_openai_deployment,
                max_retries=2,
            ) as client:
                response_stream = await client.chat.completions.create(
                    model=self.settings.azure_openai_deployment,
                    messages=messages,
                    stream=True,
                )
                async for chunk in response_stream:
                    if not chunk.choices:
                        continue
                    content = chunk.choices[0].delta.content
                    if isinstance(content, str) and content:
                        response_parts.append(content)
                        yield content
        except (OpenAIError, ValueError) as error:
            self._raise_provider_error(error)

        if not "".join(response_parts).strip():
            raise AIServiceError("The AI provider returned an empty response.")

    def _validate_configuration(self) -> None:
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

    def _build_messages(
        self,
        prompt: str,
        history: list[dict[str, str]],
    ) -> list[dict[str, str]]:
        return [
            {"role": "system", "content": self.settings.system_prompt},
            *[
                {"role": message["role"], "content": message["content"]}
                for message in history[-20:]
            ],
            {"role": "user", "content": prompt},
        ]

    @staticmethod
    def _raise_provider_error(error: OpenAIError | ValueError) -> NoReturn:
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
