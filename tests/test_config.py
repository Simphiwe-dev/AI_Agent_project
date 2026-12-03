"""Tests for application settings loading."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from assistant_app import config


class SettingsTests(unittest.TestCase):
    def test_load_settings_reads_endpoint_from_project_env_file(self) -> None:
        expected_endpoint = "https://example.openai.azure.com/"
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            (project_root / ".env").write_text(
                f"AZURE_OPENAI_ENDPOINT={expected_endpoint}\n",
                encoding="utf-8",
            )

            with (
                patch.object(config, "PROJECT_ROOT", project_root),
                patch.dict(os.environ, {}, clear=True),
            ):
                settings = config.load_settings()

        self.assertEqual(settings.azure_openai_endpoint, expected_endpoint)

    def test_load_settings_removes_openai_v1_path_from_azure_endpoint(self) -> None:
        expected_endpoint = "https://example.openai.azure.com/"
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            (project_root / ".env").write_text(
                "AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com/openai/v1/\n",
                encoding="utf-8",
            )

            with (
                patch.object(config, "PROJECT_ROOT", project_root),
                patch.dict(os.environ, {}, clear=True),
            ):
                settings = config.load_settings()

        self.assertEqual(settings.azure_openai_endpoint, expected_endpoint)


if __name__ == "__main__":
    unittest.main()
