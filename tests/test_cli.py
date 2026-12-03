"""Tests for authenticated CLI actions."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from assistant_app.ai_client import AssistantClient
from assistant_app.auth import AuthService
from assistant_app.cli import _chat, _clear_history, run_cli
from assistant_app.storage import JsonStore


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        data_dir = Path(self.temporary_directory.name)
        self.exports_dir = data_dir / "exports"
        self.store = JsonStore(
            data_dir / "users.json",
            data_dir / "chats.json",
            self.exports_dir,
        )
        self.store.initialize()
        self.auth = AuthService(self.store)
        self.auth.register("test_user", "1234")
        self.store.append_exchange("test_user", "My question", "An answer")
        self.store.append_exchange("another_user", "Their question", "Their answer")

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    @patch("assistant_app.cli.getpass", return_value="1234")
    @patch(
        "builtins.input",
        side_effect=["l", "test_user", "d", "y", "l", "q"],
    )
    def test_history_can_be_cleared_then_user_can_log_out(
        self,
        input_mock: Mock,
        getpass_mock: Mock,
    ) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            run_cli(
                self.store,
                self.auth,
                assistant=Mock(spec=AssistantClient),
            )

        self.assertEqual(input_mock.call_count, 6)
        getpass_mock.assert_called_once()
        self.assertEqual(self.store.load_history("test_user"), [])
        self.assertEqual(
            [
                message["content"]
                for message in self.store.load_history("another_user")
            ],
            ["Their question", "Their answer"],
        )
        self.assertIn("Chat history deleted.", output.getvalue())
        self.assertIn("Logged out.", output.getvalue())

    @patch("builtins.input", return_value="n")
    def test_cancelled_history_clear_leaves_data_unchanged(self, input_mock: Mock) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            _clear_history("test_user", self.store)

        input_mock.assert_called_once()
        self.assertEqual(
            [
                message["content"]
                for message in self.store.load_history("test_user")
            ],
            ["My question", "An answer"],
        )
        self.assertIn("History was not deleted.", output.getvalue())

    @patch("assistant_app.cli.getpass", side_effect=["9999", "1234"])
    @patch("builtins.input", side_effect=["l", "TEST_USER", "l", "q"])
    def test_login_succeeds_after_one_incorrect_pin(
        self,
        input_mock: Mock,
        getpass_mock: Mock,
    ) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            run_cli(self.store, self.auth, assistant=Mock(spec=AssistantClient))

        self.assertEqual(input_mock.call_count, 4)
        self.assertEqual(getpass_mock.call_count, 2)
        self.assertIn("2 attempt(s) remaining.", output.getvalue())
        self.assertIn("Welcome, test_user!", output.getvalue())
        self.assertIn("Logged out.", output.getvalue())

    @patch("assistant_app.cli.getpass", side_effect=["9999", "8888", "7777"])
    @patch("builtins.input", side_effect=["l", "test_user", "q"])
    def test_login_returns_to_menu_after_three_incorrect_pins(
        self,
        input_mock: Mock,
        getpass_mock: Mock,
    ) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            run_cli(self.store, self.auth, assistant=Mock(spec=AssistantClient))

        self.assertEqual(input_mock.call_count, 3)
        self.assertEqual(getpass_mock.call_count, 3)
        self.assertIn("Maximum attempts reached", output.getvalue())
        self.assertNotIn("Welcome, test_user!", output.getvalue())

    @patch(
        "builtins.input",
        side_effect=[
            "l",
            "test_user",
            "a",
            "/help",
            "What is 2 + 2?",
            "/history",
            "/back",
            "l",
            "q",
        ],
    )
    @patch("assistant_app.cli.getpass", return_value="1234")
    def test_chat_commands_and_ai_response(
        self,
        getpass_mock: Mock,
        input_mock: Mock,
    ) -> None:
        assistant = Mock(spec=AssistantClient)
        assistant.ask.return_value = "4"
        output = io.StringIO()

        with redirect_stdout(output):
            run_cli(self.store, self.auth, assistant)

        self.assertEqual(input_mock.call_count, 9)
        getpass_mock.assert_called_once()
        assistant.ask.assert_called_once()
        self.assertEqual(
            [
                message["content"]
                for message in assistant.ask.call_args.args[1]
            ],
            ["My question", "An answer"],
        )
        self.assertEqual(
            [
                message["content"]
                for message in self.store.load_history("test_user")[-2:]
            ],
            ["What is 2 + 2?", "4"],
        )
        self.assertIn("Chat commands: /help, /history, /clear, /back", output.getvalue())
        self.assertIn("Assistant: 4", output.getvalue())
        self.assertIn("What is 2 + 2?", output.getvalue())

    @patch(
        "builtins.input",
        side_effect=["l", "test_user", "e", "l", "q"],
    )
    @patch("assistant_app.cli.getpass", return_value="1234")
    def test_export_history_menu_writes_file_and_reports_path(
        self,
        getpass_mock: Mock,
        input_mock: Mock,
    ) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            run_cli(self.store, self.auth, assistant=Mock(spec=AssistantClient))

        export_path = self.exports_dir / "test_user_history.txt"
        self.assertTrue(export_path.is_file())
        self.assertIn("My question", export_path.read_text(encoding="utf-8"))
        self.assertIn(str(export_path), output.getvalue())
        self.assertIn("[E] Export History", output.getvalue())
        getpass_mock.assert_called_once()
        self.assertEqual(input_mock.call_count, 5)

    @patch("builtins.input", side_effect=["/clear", "y", "/back"])
    def test_clear_chat_command_confirms_before_deleting_history(
        self,
        input_mock: Mock,
    ) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            _chat("test_user", self.store, Mock(spec=AssistantClient))

        input_mock.assert_any_call(
            "Delete all your saved chat history? This cannot be undone. (y/N): "
        )
        self.assertEqual(self.store.load_history("test_user"), [])
        self.assertIn("Chat history deleted.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
