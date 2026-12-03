"""Application entry point."""

from assistant_app.ai_client import AssistantClient
from assistant_app.auth import AuthService
from assistant_app.cli import run_cli
from assistant_app.config import load_settings
from assistant_app.storage import JsonStore, StorageError


def main() -> None:
    """Prepare local storage and start the terminal application."""

    store = JsonStore()
    try:
        store.initialize()
        run_cli(store, AuthService(store), AssistantClient(load_settings()))
    except StorageError as error:
        print(f"Application data error: {error}")
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
