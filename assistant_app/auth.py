"""PIN-based account registration and login."""

import hashlib
import hmac
import re
import secrets

from assistant_app.storage import JsonStore


_PIN_ITERATIONS = 310_000
_USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


class AuthError(ValueError):
    """Raised when account registration input is invalid."""


class AuthService:
    """Create accounts and verify PINs without storing PINs in plain text."""

    def __init__(self, store: JsonStore) -> None:
        self.store = store

    def usernames(self) -> list[str]:
        """Return the usernames currently registered on this device."""

        return [user["username"] for user in self.store.load_users()]

    def register(self, username: str, pin: str) -> None:
        """Validate and save a new account with a salted PIN hash."""

        username = username.strip().lower()
        if not _USERNAME_PATTERN.fullmatch(username):
            raise AuthError(
                "Username must be 3-32 characters and use letters, numbers, '.', '_' or '-'."
            )
        if not pin.isdigit() or not 4 <= len(pin) <= 12:
            raise AuthError("PIN must contain 4-12 digits.")

        users = self.store.load_users()
        if any(user.get("username") == username for user in users):
            raise AuthError("That username already exists.")

        salt = secrets.token_bytes(16)
        pin_hash = self._hash_pin(pin, salt)
        users.append(
            {
                "username": username,
                "salt": salt.hex(),
                "pin_hash": pin_hash.hex(),
            }
        )
        self.store.save_users(users)

    def authenticate(self, username: str, pin: str) -> bool:
        """Return True only when the username and PIN match a saved account."""

        username = username.strip().lower()
        for user in self.store.load_users():
            if user.get("username") == username:
                try:
                    salt = bytes.fromhex(user["salt"])
                    expected_hash = bytes.fromhex(user["pin_hash"])
                except (KeyError, TypeError, ValueError):
                    return False
                actual_hash = self._hash_pin(pin, salt)
                return hmac.compare_digest(actual_hash, expected_hash)
        return False

    @staticmethod
    def _hash_pin(pin: str, salt: bytes) -> bytes:
        """Derive a slow cryptographic hash to make PIN guessing harder."""

        # Repeating the hash operation makes large-scale PIN guessing slower.
        return hashlib.pbkdf2_hmac(
            "sha256",
            pin.encode("utf-8"),
            salt,
            _PIN_ITERATIONS,
        )
