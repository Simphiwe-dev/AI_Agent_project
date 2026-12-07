"""Tests for JSON persistence."""

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from assistant_app.storage import JsonStore, StorageError


class JsonStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        data_dir = Path(self.temporary_directory.name)
        self.users_file = data_dir / "users.json"
        self.conversations_file = data_dir / "conversations.json"
        self.exports_dir = data_dir / "exports"
        self.store = JsonStore(
            self.users_file,
            self.conversations_file,
            self.exports_dir,
        )
        self.store.initialize()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_exchange_is_saved_and_can_be_loaded(self) -> None:
        self.store.append_exchange("test_user", "Hello", "Hi there!")

        self.assertEqual(
            [message["content"] for message in self.store.load_history("test_user")],
            ["Hello", "Hi there!"],
        )
        history = self.store.load_history("test_user")
        self.assertTrue(
            all(message["timestamp"] == history[0]["timestamp"] for message in history)
        )
        datetime.fromisoformat(history[0]["timestamp"])

    def test_conversations_group_legacy_and_tagged_messages(self) -> None:
        self.store.append_exchange("test_user", "Old question", "Old answer")
        self.store.append_exchange(
            "test_user",
            "New question",
            "New answer",
            conversation_id="thread-2",
        )

        conversations = self.store.load_conversations("test_user")

        self.assertEqual(
            [conversation["id"] for conversation in conversations],
            ["legacy", "thread-2"],
        )
        self.assertEqual(
            [
                message["content"]
                for message in conversations[1]["messages"]
            ],
            ["New question", "New answer"],
        )

    def test_title_uses_first_user_message_and_stays_short(self) -> None:
        self.store.append_exchange(
            "test_user",
            "Create a concise title from this first question and ignore later messages",
            "First answer",
            conversation_id="auto-title",
        )
        self.store.append_exchange(
            "test_user",
            "A different follow-up question",
            "Second answer",
            conversation_id="auto-title",
        )

        conversation = self.store.load_conversations("test_user")[0]

        self.assertEqual(conversation["title"], "Create a concise title from this...")
        self.assertLessEqual(len(conversation["title"]), 40)

        self.store.create_conversation("test_user", "custom-title")
        self.store.rename_conversation(
            "test_user",
            "custom-title",
            "A custom session name",
        )
        self.store.append_exchange(
            "test_user",
            "Do not replace my custom title",
            "Answer",
            conversation_id="custom-title",
        )
        custom_conversation = next(
            session
            for session in self.store.load_conversations("test_user")
            if session["id"] == "custom-title"
        )
        self.assertEqual(custom_conversation["title"], "A custom session name")

    def test_sessions_can_be_created_renamed_deleted_and_persisted(self) -> None:
        self.store.append_exchange(
            "test_user",
            "Keep this question",
            "Keep this answer",
            conversation_id="keep",
        )
        self.store.create_conversation("test_user", "empty")
        self.store.rename_conversation("test_user", "keep", "Project notes")

        reopened_store = JsonStore(self.users_file, self.conversations_file)
        sessions = reopened_store.load_conversations("test_user")
        self.assertEqual(
            [(session["id"], session["title"]) for session in sessions],
            [("keep", "Project notes"), ("empty", "New chat")],
        )

        reopened_store.delete_conversation("test_user", "keep")

        self.assertEqual(
            [(session["id"], session["title"]) for session in reopened_store.load_conversations("test_user")],
            [("empty", "New chat")],
        )
        self.assertEqual(reopened_store.load_history("test_user"), [])

    def test_export_creates_text_file_with_timestamps_and_legacy_fallback(self) -> None:
        self.conversations_file.write_text(
            json.dumps(
                {
                    "test_user": [
                        {"role": "user", "content": "Old question"},
                        {"role": "assistant", "content": "Old answer"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.store.append_exchange("test_user", "New question", "New answer")

        export_path = self.store.export_history("test_user")
        exported_text = export_path.read_text(encoding="utf-8")

        self.assertEqual(export_path, self.exports_dir / "test_user_history.txt")
        self.assertTrue(self.exports_dir.is_dir())
        self.assertIn("Exported at:", exported_text)
        self.assertIn("[Timestamp unavailable] You:", exported_text)
        self.assertIn("[Timestamp unavailable] Assistant:", exported_text)
        self.assertIn("New question", exported_text)
        self.assertIn("New answer", exported_text)
        new_timestamp = self.store.load_history("test_user")[-2]["timestamp"]
        self.assertIn(f"[{new_timestamp}] You:", exported_text)
        datetime.fromisoformat(new_timestamp)

    def test_export_conversation_includes_only_the_selected_session(self) -> None:
        self.store.append_exchange(
            "test_user",
            "First session question",
            "First session answer",
            conversation_id="first",
        )
        self.store.append_exchange(
            "test_user",
            "Second session question",
            "Second session answer",
            conversation_id="second",
        )

        export_path = self.store.export_conversation("test_user", "first")
        exported_text = export_path.read_text(encoding="utf-8")

        self.assertTrue(export_path.is_file())
        self.assertIn("Conversation: First session question", exported_text)
        self.assertIn("First session answer", exported_text)
        self.assertNotIn("Second session", exported_text)

    def test_history_persists_after_creating_a_new_store(self) -> None:
        self.store.append_exchange("test_user", "Hello", "Hi there!")
        reopened_store = JsonStore(self.users_file, self.conversations_file)
        reopened_store.initialize()

        self.assertEqual(
            [
                message["content"]
                for message in reopened_store.load_history("test_user")
            ],
            ["Hello", "Hi there!"],
        )

    def test_append_rejects_invalid_existing_history_without_overwriting_it(self) -> None:
        self.conversations_file.write_text(
            json.dumps(
                {
                    "test_user": [
                        {"role": [], "content": "Unexpected message"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        original_data = self.conversations_file.read_text(encoding="utf-8")

        with self.assertRaises(StorageError):
            self.store.append_exchange("test_user", "Hello", "Hi there!")

        self.assertEqual(
            self.conversations_file.read_text(encoding="utf-8"),
            original_data,
        )

    def test_clear_history_only_deletes_the_selected_user(self) -> None:
        self.store.append_exchange("test_user", "Hello", "Hi there!")
        self.store.append_exchange("another_user", "Hey", "Hello!")

        self.store.clear_history("test_user")

        self.assertEqual(self.store.load_history("test_user"), [])
        self.assertEqual(
            [
                message["content"]
                for message in self.store.load_history("another_user")
            ],
            ["Hey", "Hello!"],
        )

    def test_theme_preferences_default_to_dark_and_persist_per_user(self) -> None:
        self.assertEqual(self.store.load_theme_preference("test_user"), "dark")

        self.store.save_theme_preference("test_user", "light")
        self.store.save_theme_preference("another_user", "dark")
        reopened_store = JsonStore(self.users_file, self.conversations_file)
        reopened_store.initialize()

        self.assertEqual(reopened_store.load_theme_preference("test_user"), "light")
        self.assertEqual(reopened_store.load_theme_preference("another_user"), "dark")

    def test_invalid_theme_preference_is_rejected_without_overwriting_data(self) -> None:
        self.store.save_theme_preference("test_user", "dark")
        original_data = self.store.preferences_file.read_text(encoding="utf-8")

        with self.assertRaises(StorageError):
            self.store.save_theme_preference("test_user", "sepia")

        self.assertEqual(
            self.store.preferences_file.read_text(encoding="utf-8"),
            original_data,
        )

    def test_corrupt_json_is_reported_instead_of_overwritten(self) -> None:
        self.users_file.write_text("{not valid json", encoding="utf-8")

        with self.assertRaises(StorageError):
            self.store.load_users()

        self.assertEqual(self.users_file.read_text(encoding="utf-8"), "{not valid json")


if __name__ == "__main__":
    unittest.main()
