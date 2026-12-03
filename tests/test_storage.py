"""Tests for JSON persistence."""

import json
import tempfile
import unittest
from pathlib import Path

from assistant_app.storage import JsonStore, StorageError


class JsonStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        data_dir = Path(self.temporary_directory.name)
        self.users_file = data_dir / "users.json"
        self.conversations_file = data_dir / "conversations.json"
        self.store = JsonStore(self.users_file, self.conversations_file)
        self.store.initialize()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_exchange_is_saved_and_can_be_loaded(self) -> None:
        self.store.append_exchange("test_user", "Hello", "Hi there!")

        self.assertEqual(
            self.store.load_history("test_user"),
            [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ],
        )

    def test_history_persists_after_creating_a_new_store(self) -> None:
        self.store.append_exchange("test_user", "Hello", "Hi there!")
        reopened_store = JsonStore(self.users_file, self.conversations_file)
        reopened_store.initialize()

        self.assertEqual(
            reopened_store.load_history("test_user"),
            [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ],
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
            self.store.load_history("another_user"),
            [
                {"role": "user", "content": "Hey"},
                {"role": "assistant", "content": "Hello!"},
            ],
        )

    def test_corrupt_json_is_reported_instead_of_overwritten(self) -> None:
        self.users_file.write_text("{not valid json", encoding="utf-8")

        with self.assertRaises(StorageError):
            self.store.load_users()

        self.assertEqual(self.users_file.read_text(encoding="utf-8"), "{not valid json")


if __name__ == "__main__":
    unittest.main()
