"""Small JSON storage helpers for accounts and chat history."""

import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypedDict

from assistant_app.config import PROJECT_ROOT


class StorageError(Exception):
    """Raised when application data cannot safely be read or written."""


class Conversation(TypedDict):
    """A chat thread grouped from the account's saved messages."""

    id: str
    title: str
    title_is_custom: bool
    messages: list[dict[str, str]]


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
        return preferences.get(username, "dark")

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

        data = self._read_conversation_data()
        user_data = data.get(username, [])
        if isinstance(user_data, list):
            return self._validate_history(username, user_data)
        sessions = self._validate_sessions(username, user_data)
        return [
            message
            for session in sessions
            for message in session["messages"]
        ]

    def load_conversations(self, username: str) -> list[Conversation]:
        """Return saved sessions, including sessions that do not have messages yet."""

        data = self._read_conversation_data()
        return self._sessions_for_user(username, data.get(username, []))

    def create_conversation(
        self,
        username: str,
        conversation_id: str,
        title: str = "New chat",
    ) -> None:
        """Create and persist an empty conversation session."""

        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise StorageError("Conversation IDs must be non-empty text.")
        conversation_id = conversation_id.strip()
        clean_title = self._validate_conversation_title(title)

        data = self._read_conversation_data()
        sessions = self._sessions_for_user(username, data.get(username, []))
        if any(session["id"] == conversation_id for session in sessions):
            raise StorageError(f"Conversation '{conversation_id}' already exists.")

        sessions.append(
            {
                "id": conversation_id,
                "title": clean_title,
                "title_is_custom": clean_title != "New chat",
                "messages": [],
            }
        )
        data[username] = {"sessions": sessions}
        self._write_json(self.conversations_file, data)

    def rename_conversation(
        self,
        username: str,
        conversation_id: str,
        title: str,
    ) -> None:
        """Rename an existing conversation without changing its messages."""

        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise StorageError("Conversation IDs must be non-empty text.")
        conversation_id = conversation_id.strip()
        clean_title = self._validate_conversation_title(title)
        data = self._read_conversation_data()
        sessions = self._sessions_for_user(username, data.get(username, []))
        session = next(
            (item for item in sessions if item["id"] == conversation_id),
            None,
        )
        if session is None:
            raise StorageError(f"Conversation '{conversation_id}' does not exist.")

        session["title"] = clean_title
        session["title_is_custom"] = True
        data[username] = {"sessions": sessions}
        self._write_json(self.conversations_file, data)

    def delete_conversation(self, username: str, conversation_id: str) -> None:
        """Delete one conversation and all of its messages."""

        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise StorageError("Conversation IDs must be non-empty text.")
        conversation_id = conversation_id.strip()
        data = self._read_conversation_data()
        sessions = self._sessions_for_user(username, data.get(username, []))
        if not any(session["id"] == conversation_id for session in sessions):
            raise StorageError(f"Conversation '{conversation_id}' does not exist.")

        remaining = [
            session for session in sessions if session["id"] != conversation_id
        ]
        data[username] = {"sessions": remaining}
        self._write_json(self.conversations_file, data)

    def append_exchange(
        self,
        username: str,
        prompt: str,
        reply: str,
        conversation_id: str | None = None,
    ) -> None:
        """Save one successful user-and-assistant exchange."""

        if not isinstance(prompt, str) or not isinstance(reply, str):
            raise StorageError("Chat prompts and replies must be text.")
        if conversation_id is not None and (
            not isinstance(conversation_id, str) or not conversation_id.strip()
        ):
            raise StorageError("Conversation IDs must be non-empty text.")

        conversations = self._read_conversation_data()
        sessions = self._sessions_for_user(username, conversations.get(username, []))
        session_id = conversation_id.strip() if conversation_id else "legacy"
        session = next(
            (item for item in sessions if item["id"] == session_id),
            None,
        )
        if session is None:
            session = {
                "id": session_id,
                "title": "New chat",
                "title_is_custom": False,
                "messages": [],
            }
            sessions.append(session)

        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        exchange = [
            {
                "role": "user",
                "content": prompt,
                "timestamp": timestamp,
                "conversation_id": session_id,
            },
            {
                "role": "assistant",
                "content": reply,
                "timestamp": timestamp,
                "conversation_id": session_id,
            },
        ]
        session["messages"].extend(exchange)
        if not session["title_is_custom"]:
            session["title"] = self._conversation_title(session["messages"])
        conversations[username] = {"sessions": sessions}
        self._write_json(self.conversations_file, conversations)

    def export_history(self, username: str) -> Path:
        """Export one account's conversation history as a timestamped text file."""

        self._validate_export_username(username)
        export_path = self.exports_dir / f"{username}_history.txt"
        return self._write_history_export(
            self.load_history(username),
            export_path,
            f"Chat history for {username}",
        )

    def export_conversation(self, username: str, conversation_id: str) -> Path:
        """Export one conversation without including the user's other sessions."""

        self._validate_export_username(username)
        conversation = next(
            (
                session
                for session in self.load_conversations(username)
                if session["id"] == conversation_id
            ),
            None,
        )
        if conversation is None:
            raise StorageError(f"Conversation '{conversation_id}' does not exist.")

        safe_title = re.sub(r"[^A-Za-z0-9_-]+", "_", conversation["title"]).strip("_")
        safe_title = safe_title[:40] or "conversation"
        session_hash = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()[:12]
        export_path = self.exports_dir / (
            f"{username}_{safe_title}_{session_hash}.txt"
        )
        return self._write_history_export(
            conversation["messages"],
            export_path,
            f"Conversation: {conversation['title']}",
        )

    @staticmethod
    def _validate_export_username(username: str) -> None:
        if "/" in username or "\\" in username:
            raise StorageError("Account username cannot be used in an export filename.")

    def _write_history_export(
        self,
        history: list[dict[str, str]],
        export_path: Path,
        heading: str,
    ) -> Path:
        exported_at = datetime.now(timezone.utc)
        lines = [
            heading,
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
                f"Could not export conversation history to {export_path}: {error}"
            ) from error
        return export_path

    def clear_history(self, username: str) -> None:
        """Delete one account's history without changing any other account's data."""

        conversations = self._read_conversation_data()

        if username not in conversations:
            return

        self._sessions_for_user(username, conversations[username])
        del conversations[username]
        self._write_json(self.conversations_file, conversations)

    def _read_conversation_data(self) -> dict[str, Any]:
        data = self._read_json(self.conversations_file)
        if not isinstance(data, dict):
            raise StorageError(f"Expected an object in {self.conversations_file}.")
        return data

    def _sessions_for_user(self, username: str, user_data: Any) -> list[Conversation]:
        if isinstance(user_data, list):
            history = self._validate_history(username, user_data)
            grouped: dict[str, list[dict[str, str]]] = {}
            for message in history:
                session_id = message.get("conversation_id", "legacy")
                grouped.setdefault(session_id, []).append(
                    {**message, "conversation_id": session_id}
                )
            return [
                {
                    "id": session_id,
                    "title": self._conversation_title(messages),
                    "title_is_custom": False,
                    "messages": messages,
                }
                for session_id, messages in grouped.items()
            ]
        return self._validate_sessions(username, user_data)

    @staticmethod
    def _validate_conversation_title(title: str) -> str:
        if not isinstance(title, str) or not title.strip():
            raise StorageError("Conversation titles must be non-empty text.")
        return title.strip()

    @classmethod
    def _validate_sessions(cls, username: str, data: Any) -> list[Conversation]:
        if (
            not isinstance(data, dict)
            or set(data) != {"sessions"}
            or not isinstance(data["sessions"], list)
        ):
            raise StorageError(f"Conversation data for '{username}' is invalid.")

        sessions: list[Conversation] = []
        seen_ids: set[str] = set()
        for item in data["sessions"]:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str)
                or not item["id"]
                or item["id"] in seen_ids
                or not isinstance(item.get("title"), str)
                or not item["title"].strip()
                or not isinstance(item.get("title_is_custom"), bool)
                or "messages" not in item
            ):
                raise StorageError(f"Conversation data for '{username}' is invalid.")
            seen_ids.add(item["id"])
            sessions.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "title_is_custom": item["title_is_custom"],
                    "messages": cls._validate_history(username, item["messages"]),
                }
            )
        return sessions

    @staticmethod
    def _conversation_title(messages: list[dict[str, str]]) -> str:
        first_user_message = next(
            (message["content"] for message in messages if message["role"] == "user"),
            "",
        )
        title = " ".join(first_user_message.split())
        if not title:
            return "New chat"
        if len(title) <= 40:
            return title

        short_title = title[:37].rstrip()
        if " " in short_title:
            short_title = short_title.rsplit(" ", 1)[0]
        return f"{short_title}..."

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
            and (
                "conversation_id" not in message
                or (
                    isinstance(message["conversation_id"], str)
                    and bool(message["conversation_id"])
                )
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
