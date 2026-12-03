"""Tests for AI provider configuration and response handling."""

import unittest
from unittest.mock import Mock, patch

import httpx
from openai import RateLimitError

from assistant_app.ai_client import (
    AIConfigurationError,
    AIServiceError,
    AssistantClient,
)
from assistant_app.config import Settings


class AssistantClientTests(unittest.TestCase):
    def test_missing_azure_settings_are_reported_without_requesting_provider(self) -> None:
        settings_without_required_values = [
            (
                Settings(
                    azure_openai_endpoint="",
                    azure_openai_api_key="test-key",
                    azure_openai_deployment="assistant-deployment",
                ),
                "AZURE_OPENAI_ENDPOINT",
            ),
            (
                Settings(
                    azure_openai_endpoint="https://example.openai.azure.com/",
                    azure_openai_api_key="",
                    azure_openai_deployment="assistant-deployment",
                ),
                "AZURE_OPENAI_API_KEY",
            ),
            (
                Settings(
                    azure_openai_endpoint="https://example.openai.azure.com/",
                    azure_openai_api_key="test-key",
                    azure_openai_deployment="",
                ),
                "AZURE_OPENAI_DEPLOYMENT",
            ),
        ]

        for settings, missing_setting in settings_without_required_values:
            with self.subTest(missing_setting=missing_setting):
                client = AssistantClient(settings)
                with self.assertRaisesRegex(AIConfigurationError, missing_setting):
                    client.ask("Hello", [])

    @patch("assistant_app.ai_client.AzureOpenAI")
    def test_azure_deployment_and_chat_context_are_sent(
        self,
        azure_openai_mock: Mock,
    ) -> None:
        completion = azure_openai_mock.return_value.chat.completions.create
        completion.return_value.choices = [Mock(message=Mock(content=" Hello there! "))]
        client = AssistantClient(
            Settings(
                azure_openai_endpoint="https://example.openai.azure.com/",
                azure_openai_api_key="test-key",
                azure_openai_deployment="assistant-deployment",
                azure_openai_api_version="2024-10-21",
            )
        )
        history = [
            {
                "role": "user",
                "content": "Earlier question",
                "timestamp": "2026-12-03T11:00:00+00:00",
            }
        ]

        answer = client.ask("Follow-up", history)

        self.assertEqual(answer, "Hello there!")
        azure_openai_mock.assert_called_once_with(
            azure_endpoint="https://example.openai.azure.com/",
            api_key="test-key",
            api_version="2024-10-21",
            azure_deployment="assistant-deployment",
            max_retries=2,
        )
        self.assertEqual(
            completion.call_args.kwargs["messages"],
            [
                {
                    "role": "system",
                    "content": "You are a helpful, clear, and friendly AI assistant.",
                },
                {"role": "user", "content": "Earlier question"},
                {"role": "user", "content": "Follow-up"},
            ],
        )
        self.assertEqual(
            completion.call_args.kwargs["model"],
            "assistant-deployment",
        )

    @patch("assistant_app.ai_client.AzureOpenAI")
    def test_empty_provider_response_is_reported(self, azure_openai_mock: Mock) -> None:
        completion = azure_openai_mock.return_value.chat.completions.create
        completion.return_value.choices = []
        client = AssistantClient(
            Settings(
                azure_openai_endpoint="https://example.openai.azure.com/",
                azure_openai_api_key="test-key",
                azure_openai_deployment="assistant-deployment",
            )
        )

        with self.assertRaises(AIServiceError):
            client.ask("Hello", [])

    @patch("assistant_app.ai_client.AzureOpenAI")
    def test_rate_limit_logs_response_details_and_retry_headers(
        self,
        azure_openai_mock: Mock,
    ) -> None:
        body = {"error": {"code": "RateLimitExceeded", "message": "Too many requests"}}
        response = httpx.Response(
            429,
            headers={
                "retry-after": "5",
                "retry-after-ms": "5000",
                "x-request-id": "request-123",
            },
            json=body,
            request=httpx.Request("POST", "https://example.openai.azure.com/"),
        )
        azure_openai_mock.return_value.chat.completions.create.side_effect = (
            RateLimitError("Too many requests", response=response, body=body)
        )
        client = AssistantClient(
            Settings(
                azure_openai_endpoint="https://example.openai.azure.com/",
                azure_openai_api_key="test-key",
                azure_openai_deployment="assistant-deployment",
                azure_openai_api_version="2024-10-21",
            )
        )

        with self.assertLogs("assistant_app.ai_client", level="ERROR") as captured:
            with self.assertRaises(AIServiceError):
                client.ask("Hello", [])

        log_output = "\n".join(captured.output)
        self.assertIn("request-123", log_output)
        self.assertIn("'retry-after': '5'", log_output)
        self.assertIn("'retry-after-ms': '5000'", log_output)
        self.assertIn("RateLimitExceeded", log_output)


if __name__ == "__main__":
    unittest.main()
