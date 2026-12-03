"""Tests for the Flet desktop interface."""

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import flet as ft

from assistant_app.ai_client import AssistantClient
from assistant_app.auth import AuthService
from assistant_app.gui import build_gui
from assistant_app.storage import JsonStore


class FakePage:
    """Minimal page surface for exercising GUI callbacks without a window."""

    def __init__(self) -> None:
        self.controls: list[ft.Control] = []
        self.title = ""
        self.theme_mode = ft.ThemeMode.SYSTEM
        self.bgcolor = ""
        self.padding = 0

    def add(self, *controls: ft.Control) -> None:
        self.controls.extend(controls)

    def clean(self) -> None:
        self.controls.clear()

    def update(self) -> None:
        pass


def _walk_controls(controls: list[ft.Control]) -> list[ft.Control]:
    result: list[ft.Control] = []
    for control in controls:
        result.append(control)
        children = getattr(control, "controls", [])
        if isinstance(children, list):
            result.extend(_walk_controls(children))
        content = getattr(control, "content", None)
        if isinstance(content, ft.Control):
            result.extend(_walk_controls([content]))
    return result


class GuiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        root = Path(self.temporary_directory.name)
        self.store = JsonStore(
            root / "users.json",
            root / "conversations.json",
            root / "exports",
        )
        self.store.initialize()
        self.auth = AuthService(self.store)
        self.auth.register("test_user", "1234")
        self.store.append_exchange("test_user", "Earlier question", "Earlier answer")
        self.assistant = Mock(spec=AssistantClient)
        self.page = FakePage()
        build_gui(self.page, self.store, self.auth, self.assistant)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _controls(self) -> list[ft.Control]:
        return _walk_controls(self.page.controls)

    def _button(self, label: str) -> ft.Button | ft.TextButton:
        return next(
            control
            for control in self._controls()
            if isinstance(control, (ft.Button, ft.TextButton))
            and control.content == label
        )

    def _sign_in(self) -> None:
        fields = [
            control
            for control in self._controls()
            if isinstance(control, ft.TextField)
        ]
        next(field for field in fields if field.label == "Username").value = "test_user"
        next(field for field in fields if field.label == "PIN").value = "1234"
        self._button("Sign in").on_click(None)

    def test_sign_in_displays_chat_history_and_export_navigation(self) -> None:
        self._sign_in()

        buttons = [
            control.content
            for control in self._controls()
            if isinstance(control, ft.Button)
        ]
        self.assertIn("Chat", buttons)
        self.assertIn("History", buttons)
        self.assertIn("Export history", buttons)

        self._button("History").on_click(None)
        labels = [
            control.value
            for control in self._controls()
            if isinstance(control, ft.Text)
        ]
        self.assertIn("Conversation history", labels)
        self.assertIn("Earlier question", labels)

    def test_create_account_mode_registers_using_existing_auth_service(self) -> None:
        self._button("Create account").on_click(None)
        fields = [
            control
            for control in self._controls()
            if isinstance(control, ft.TextField)
        ]
        next(field for field in fields if field.label == "Username").value = "new_user"
        next(field for field in fields if field.label == "PIN").value = "5678"
        next(field for field in fields if field.label == "Confirm PIN").value = "5678"

        self._button("Create account").on_click(None)

        self.assertTrue(self.auth.authenticate("new_user", "5678"))
        self.assertIn(
            "Account created. Sign in with your credentials.",
            [control.value for control in self._controls() if isinstance(control, ft.Text)],
        )

    def test_chat_send_uses_shared_assistant_and_persists_response(self) -> None:
        self.assistant.ask.return_value = "A fresh answer"
        self._sign_in()

        chat_input = next(
            control
            for control in self._controls()
            if isinstance(control, ft.TextField) and control.label == "Write a message"
        )
        chat_input.value = "A new question"
        asyncio.run(self._button("Send").on_click(None))

        self.assistant.ask.assert_called_once()
        self.assertEqual(self.assistant.ask.call_args.args[0], "A new question")
        self.assertEqual(
            [message["content"] for message in self.store.load_history("test_user")],
            [
                "Earlier question",
                "Earlier answer",
                "A new question",
                "A fresh answer",
            ],
        )

    def test_export_button_writes_the_existing_history_export(self) -> None:
        self._sign_in()

        self._button("Export history").on_click(None)

        exported = self.store.exports_dir / "test_user_history.txt"
        self.assertTrue(exported.is_file())
        self.assertIn("Earlier question", exported.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
