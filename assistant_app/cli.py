"""Terminal menus and interaction for the AI assistant."""

from getpass import getpass

from assistant_app.ai_client import (
    AIConfigurationError,
    AIServiceError,
    AssistantClient,
)
from assistant_app.auth import AuthError, AuthService
from assistant_app.storage import JsonStore, StorageError


_MAX_LOGIN_ATTEMPTS = 3


def run_cli(store: JsonStore, auth: AuthService, assistant: AssistantClient) -> None:
    """Run account selection and authenticated sessions until the user quits."""

    while True:
        try:
            usernames = auth.usernames()
        except StorageError as error:
            print(f"Could not load account data: {error}")
            return

        print("\n=== Python AI Assistant ===")
        if usernames:
            print("Accounts:", ", ".join(usernames))
            print("[L]og in  [C]reate account  [Q]uit")
        else:
            print("No accounts yet. Create one to get started.")
            print("[C]reate account  [Q]uit")

        choice = input("Choose an option: ").strip().lower()
        if choice in {"q", "quit"}:
            print("Goodbye!")
            return
        if choice in {"c", "create"}:
            _create_account(auth)
            continue
        if choice in {"l", "login"} and usernames:
            username = _login(auth)
            if username is not None:
                print(f"Welcome, {username}!")
                should_quit = _session_menu(username, store, assistant)
                if should_quit:
                    print("Goodbye!")
                    return
            continue

        print("Please choose one of the displayed options.")


def _login(auth: AuthService) -> str | None:
    """Ask for credentials, allowing a few PIN retries without revealing which was wrong."""

    username = input("Username: ").strip().lower()
    for attempt in range(_MAX_LOGIN_ATTEMPTS):
        pin = getpass("PIN: ")
        try:
            if auth.authenticate(username, pin):
                return username
        except StorageError as error:
            print(f"Could not read account data: {error}")
            return None

        attempts_left = _MAX_LOGIN_ATTEMPTS - attempt - 1
        if attempts_left:
            print(
                "Login failed. Check your username and PIN. "
                f"{attempts_left} attempt(s) remaining."
            )
        else:
            print("Login failed. Maximum attempts reached; returning to the main menu.")
    return None


def _create_account(auth: AuthService) -> None:
    """Prompt for account details and report validation errors clearly."""

    username = input("Choose a username: ").strip()
    pin = getpass("Choose a 4-12 digit PIN: ")
    confirmation = getpass("Enter the PIN again: ")
    if pin != confirmation:
        print("The PIN entries did not match.")
        return

    try:
        auth.register(username, pin)
    except (AuthError, StorageError) as error:
        print(f"Could not create account: {error}")
        return
    print(f"Account '{username.strip().lower()}' created.")


def _session_menu(username: str, store: JsonStore, assistant: AssistantClient) -> bool:
    """Show actions available after login; return True when asked to quit."""

    while True:
        print(
            "\n[A]sk the assistant  [H]istory  [E] Export History  "
            "[D]elete history  [L]ogout  [Q]uit"
        )
        choice = input("Choose an option: ").strip().lower()
        if choice in {"a", "ask"}:
            _chat(username, store, assistant)
        elif choice in {"h", "history"}:
            _show_history(username, store)
        elif choice in {"e", "export history"}:
            _export_history(username, store)
        elif choice in {"d", "delete history"}:
            _clear_history(username, store)
        elif choice in {"l", "logout"}:
            print("Logged out.")
            return False
        elif choice in {"q", "quit"}:
            return True
        else:
            print("Please choose one of the displayed options.")


def _export_history(username: str, store: JsonStore) -> None:
    """Export the logged-in account's chat history and report its location."""

    try:
        export_path = store.export_history(username)
    except StorageError as error:
        print(f"Could not export chat history: {error}")
        return
    print(f"Chat history exported to: {export_path}")


def _clear_history(username: str, store: JsonStore) -> None:
    """Ask before permanently removing the logged-in account's chat history."""

    confirmation = input(
        "Delete all your saved chat history? This cannot be undone. (y/N): "
    ).strip().lower()
    if confirmation != "y":
        print("History was not deleted.")
        return

    try:
        store.clear_history(username)
    except StorageError as error:
        print(f"Could not delete chat history: {error}")
        return
    print("Chat history deleted.")


def _chat(username: str, store: JsonStore, assistant: AssistantClient) -> None:
    """Continue chatting until the user enters /back."""

    print("Chat started. Type /help to see commands.")
    while True:
        prompt = input("\nYou: ").strip()
        command = prompt.lower()
        if command == "/back":
            return
        if command == "/help":
            print("Chat commands: /help, /history, /clear, /back")
            continue
        if command == "/history":
            _show_history(username, store)
            continue
        if command == "/clear":
            _clear_history(username, store)
            continue
        if not prompt:
            continue

        try:
            history = store.load_history(username)
            reply = assistant.ask(prompt, history)
            store.append_exchange(username, prompt, reply)
        except (AIConfigurationError, AIServiceError, StorageError) as error:
            print(f"Could not complete the request: {error}")
            continue
        print(f"\nAssistant: {reply}")


def _show_history(username: str, store: JsonStore) -> None:
    """Print saved messages for the logged-in account."""

    try:
        history = store.load_history(username)
    except StorageError as error:
        print(f"Could not load chat history: {error}")
        return

    if not history:
        print("There is no saved chat history yet.")
        return
    print("\n=== Recent chat history ===")
    for message in history[-40:]:
        speaker = "You" if message["role"] == "user" else "Assistant"
        print(f"{speaker}: {message['content']}")
