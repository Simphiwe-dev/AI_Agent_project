"""Tests for PIN account registration and login."""

import tempfile
import unittest
from pathlib import Path

from assistant_app.auth import AuthError, AuthService
from assistant_app.storage import JsonStore


class AuthServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        data_dir = Path(self.temporary_directory.name)
        self.store = JsonStore(data_dir / "users.json", data_dir / "chats.json")
        self.store.initialize()
        self.auth = AuthService(self.store)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_registration_hashes_pin_and_authentication_succeeds(self) -> None:
        self.auth.register("Test_User", "1234")

        saved_user = self.store.load_users()[0]
        self.assertNotIn("1234", str(saved_user))
        self.assertTrue(self.auth.authenticate("test_user", "1234"))
        self.assertFalse(self.auth.authenticate("test_user", "9999"))

    def test_registration_rejects_short_pin(self) -> None:
        with self.assertRaises(AuthError):
            self.auth.register("test_user", "123")


if __name__ == "__main__":
    unittest.main()
