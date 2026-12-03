"""Small JSON storage helpers for accounts and chat history."""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from assistant_app.config import PROJECT_ROOT


class StorageError(Exception):
    """Raised when application data cannot safely be read or written."""


class JsonStore:
    """Read and write the assistant's local JSON data files."""

    def __init__(
        self,
        users_file: Path | None = None,
        conversations_file: Path | None = None,
        exports_dir: Path | None = None,
        preferences_file: Path | None = None,
    ) -> None:
        data_dir = PROJECT_ROOT / "data"
        self.users_file = users_file or data_dir / "users.json"
        self.conversations_file = conversations_file or data_dir / "conversations.json"
        self.exports_dir = exports_dir or PROJECT_ROOT / "exports"
        preferences_dir = users_file.parent if users_file else data_dir
        self.preferences_file = preferences_file or preferences_dir / "preferences.json"

    def initialize(self) -> None:
        """Create empty data files the first time the app is run."""

        self._ensure_file(self.users_file, [])
        self._ensure_file(self.conversations_file, {})
        self._ensure_file(self.preferences_file, {})

    def load_users(self) -> list[dict[str, Any]]:
        """Return saved accounts, checking that the top-level JSON is a list."""

        data = self._read_json(self.users_file)
        if not isinstance(data, list) or not all(
            isinstance(user, dict)
            and isinstance(user.get("username"), str)
            and isinstance(user.get("salt"), str)
            and isinstance(user.get("pin_hash"), str)
            for user in data
        ):
            raise StorageError(f"Account data in {self.users_file} is invalid.")
        return data

    def save_users(self, users: list[dict[str, Any]]) -> None:
        """Save the complete account list."""

        self._write_json(self.users_file, users)

    def load_theme_preference(self, username: str) -> str:
        """Return a user's saved theme preference, defaulting to light mode."""

        preferences = self._validate_theme_preferences(
            self._read_json(self.preferences_file)
        )
        return preferences.get(username, "light")

    def save_theme_preference(self, username: str, theme: str) -> None:
        """Persist a user's light or dark theme preference."""

        if not isinstance(theme, str) or theme not in {"light", "dark"}:
            raise StorageError(f"Unsupported theme preference: {theme!r}.")

        preferences = self._validate_theme_preferences(
            self._read_json(self.preferences_file)
        )
        preferences[username] = theme
        self._write_json(self.preferences_file, preferences)

    def load_history(self, username: str) -> list[dict[str, str]]:
        """Return the messages saved for one account."""

        conversations = self._read_json(self.conversations_file)
        if not isinstance(conversations, dict):
            raise StorageError(f"Expected an object in {self.conversations_file}.")

        return self._validate_history(username, conversations.get(username, []))

    def append_exchange(self, username: str, prompt: str, reply: str) -> None:
        """Save one successful user-and-assistant exchange."""

        if not isinstance(prompt, str) or not isinstance(reply, str):
            raise StorageError("Chat prompts and replies must be text.")

        conversations = self._read_json(self.conversations_file)
        if not isinstance(conversations, dict):
            raise StorageError(f"Expected an object in {self.conversations_file}.")

        history = self._validate_history(username, conversations.get(username, []))

        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        history.extend(
            [
                {"role": "user", "content": prompt, "timestamp": timestamp},
                {"role": "assistant", "content": reply, "timestamp": timestamp},
            ]
        )
        conversations[username] = history
        self._write_json(self.conversations_file, conversations)

    def export_history(self, username: str) -> Path:
        """Export one account's conversation history as a timestamped text file."""

        if "/" in username or "\\" in username:
            raise StorageError("Account username cannot be used in an export filename.")

        history = self.load_history(username)
        exported_at = datetime.now(timezone.utc)
        export_path = self.exports_dir / f"{username}_history.txt"
        lines = [
            f"Chat history for {username}",
            f"Exported at: {exported_at.isoformat(timespec='seconds')}",
            "",
        ]
        for message in history:
            speaker = "You" if message["role"] == "user" else "Assistant"
            timestamp = message.get("timestamp", "Timestamp unavailable")
            lines.extend(
                [
                    f"[{timestamp}] {speaker}:",
                    message["content"],
                    "",
                ]
            )

        try:
            self.exports_dir.mkdir(parents=True, exist_ok=True)
            export_path.write_text("\n".join(lines), encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise StorageError(
                f"Could not export chat history to {export_path}: {error}"
            ) from error
        return export_path

    def clear_history(self, username: str) -> None:
        """Delete one account's history without changing any other account's data."""

        conversations = self._read_json(self.conversations_file)
        if not isinstance(conversations, dict):
            raise StorageError(f"Expected an object in {self.conversations_file}.")

        if username not in conversations:
            return

        self._validate_history(username, conversations[username])
        del conversations[username]
        self._write_json(self.conversations_file, conversations)

    @staticmethod
    def _validate_history(username: str, history: Any) -> list[dict[str, str]]:
        """Check that saved messages have roles and text supported by this app."""

        valid_roles = {"user", "assistant"}
        if not isinstance(history, list) or not all(
            isinstance(message, dict)
            and isinstance(message.get("role"), str)
            and message["role"] in valid_roles
            and isinstance(message.get("content"), str)
            and (
                "timestamp" not in message
                or isinstance(message["timestamp"], str)
            )
            for message in history
        ):
            raise StorageError(f"Chat history for '{username}' is invalid.")
        return history

    @staticmethod
    def _validate_theme_preferences(data: Any) -> dict[str, str]:
        """Validate the local username-to-theme preference mapping."""

        if not isinstance(data, dict) or not all(
            isinstance(username, str)
            and isinstance(theme, str)
            and theme in {"light", "dark"}
            for username, theme in data.items()
        ):
            raise StorageError("Local theme preferences are invalid.")
        return data

    def _ensure_file(self, path: Path, default: Any) -> None:
        """Create a JSON file only when it does not already exist."""

        if not path.exists():
            self._write_json(path, default)

    def _read_json(self, path: Path) -> Any:
        """Read JSON and raise a clear error instead of hiding damaged data."""

        try:
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError) as error:
            raise StorageError(f"Could not read {path}: {error}") from error

    def _write_json(self, path: Path, data: Any) -> None:
        """Write JSON atomically so an interrupted save does not truncate data."""

        temporary_path: Path | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Save to a nearby temporary file, then replace the old file in one step.
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(data, file, indent=2, ensure_ascii=False)
                file.write("\n")
            os.replace(temporary_path, path)
        except (OSError, TypeError, ValueError) as error:
            raise StorageError(f"Could not save {path}: {error}") from error
        finally:
            if temporary_path is not None and temporary_path.exists():
                try:
                    temporary_path.unlink()
                except OSError:
                    pass
