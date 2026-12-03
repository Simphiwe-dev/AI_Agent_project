"""Flet desktop interface for the AI assistant."""

import asyncio

import flet as ft

from assistant_app.ai_client import (
    AIConfigurationError,
    AIServiceError,
    AssistantClient,
)
from assistant_app.auth import AuthError, AuthService
from assistant_app.config import load_settings
from assistant_app.storage import JsonStore, StorageError


_NAVY = "#17233B"
_BLUE = "#356AE6"
_PAGE_BG = "#F3F6FB"
_TEXT = "#202A3A"
_MUTED = "#718096"
_ERROR = "#B42318"


def _theme_colors(dark_mode: bool) -> dict[str, str]:
    if dark_mode:
        return {
            "page": "#101827",
            "surface": "#1A2638",
            "input": "#111B2E",
            "text": "#E7EDF6",
            "muted": "#A0AEC0",
            "user_bubble": "#203B61",
            "assistant_bubble": "#263449",
        }
    return {
        "page": _PAGE_BG,
        "surface": "#FFFFFF",
        "input": "#F8FAFC",
        "text": _TEXT,
        "muted": _MUTED,
        "user_bubble": "#E9F0FF",
        "assistant_bubble": "#EEF2F7",
    }


def _message_bubble(message: dict[str, str], dark_mode: bool = False) -> ft.Row:
    is_user = message["role"] == "user"
    speaker = "You" if is_user else "Assistant"
    timestamp = message.get("timestamp", "")
    colors = _theme_colors(dark_mode)
    bubble = ft.Container(
        max_width=680,
        padding=16,
        bgcolor=colors["user_bubble"] if is_user else colors["assistant_bubble"],
        border_radius=16,
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(
                            speaker,
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=colors["text"],
                        ),
                        ft.Text(timestamp, size=11, color=colors["muted"]),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Text(
                    message["content"],
                    size=14,
                    color=colors["text"],
                    selectable=True,
                ),
            ],
            spacing=8,
            tight=True,
        ),
    )
    return ft.Row(
        controls=[bubble],
        alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START,
    )


def build_gui(
    page: ft.Page,
    store: JsonStore,
    auth: AuthService,
    assistant: AssistantClient,
) -> None:
    """Build the GUI using the existing authentication, storage, and AI services."""

    page.title = "Simphiwe AI Assistant"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = _PAGE_BG
    page.padding = 0

    def show_login() -> None:
        page.theme_mode = ft.ThemeMode.LIGHT
        page.bgcolor = _PAGE_BG
        registration_mode = False
        username_field = ft.TextField(
            label="Username",
            prefix_icon=ft.Icons.PERSON_OUTLINE,
            border_radius=10,
            filled=True,
            bgcolor="#F8FAFC",
            autofocus=True,
        )
        pin_field = ft.TextField(
            label="PIN",
            prefix_icon=ft.Icons.LOCK_OUTLINE,
            password=True,
            can_reveal_password=True,
            border_radius=10,
            filled=True,
            bgcolor="#F8FAFC",
            on_submit=lambda _: submit(),
        )
        confirm_pin_field = ft.TextField(
            label="Confirm PIN",
            prefix_icon=ft.Icons.LOCK_RESET,
            password=True,
            can_reveal_password=True,
            border_radius=10,
            filled=True,
            bgcolor="#F8FAFC",
            visible=False,
            on_submit=lambda _: submit(),
        )
        message = ft.Text("", size=13, color=_ERROR)

        def toggle_registration(_: object) -> None:
            nonlocal registration_mode
            registration_mode = not registration_mode
            confirm_pin_field.visible = registration_mode
            primary_button.content = "Create account" if registration_mode else "Sign in"
            mode_button.content = "Back to sign in" if registration_mode else "Create account"
            message.value = ""
            page.update()

        def submit(_: object | None = None) -> None:
            nonlocal registration_mode
            username = (username_field.value or "").strip().lower()
            pin = pin_field.value or ""
            if not username or not pin:
                message.value = "Enter your username and PIN."
                page.update()
                return

            if registration_mode:
                if pin != (confirm_pin_field.value or ""):
                    message.value = "The PIN entries do not match."
                    page.update()
                    return
                try:
                    auth.register(username, pin)
                except (AuthError, StorageError) as error:
                    message.value = str(error)
                    page.update()
                    return

                registration_mode = False
                confirm_pin_field.visible = False
                pin_field.value = ""
                confirm_pin_field.value = ""
                primary_button.content = "Sign in"
                mode_button.content = "Create account"
                message.color = _BLUE
                message.value = "Account created. Sign in with your credentials."
                page.update()
                return

            try:
                authenticated = auth.authenticate(username, pin)
            except StorageError as error:
                message.value = f"Could not load account data: {error}"
                page.update()
                return
            if not authenticated:
                message.value = "Username or PIN is incorrect."
                page.update()
                return
            show_workspace(username)

        primary_button = ft.Button(
            content="Sign in",
            icon=ft.Icons.LOGIN,
            bgcolor=_BLUE,
            color="#FFFFFF",
            width=360,
            on_click=submit,
        )
        mode_button = ft.TextButton(
            content="Create account",
            on_click=toggle_registration,
        )
        login_form = ft.Container(
            width=460,
            padding=36,
            bgcolor="#FFFFFF",
            border_radius=22,
            content=ft.Column(
                controls=[
                    ft.Container(
                        width=54,
                        height=54,
                        alignment=ft.Alignment.CENTER,
                        bgcolor="#E9F0FF",
                        border_radius=16,
                        content=ft.Icon(ft.Icons.AUTO_AWESOME, color=_BLUE, size=26),
                    ),
                    ft.Text("Welcome back", size=28, weight=ft.FontWeight.BOLD, color=_TEXT),
                    ft.Text(
                        "Sign in to continue your conversations.",
                        size=14,
                        color=_MUTED,
                    ),
                    ft.Container(height=8),
                    username_field,
                    pin_field,
                    confirm_pin_field,
                    message,
                    primary_button,
                    ft.Row(
                        controls=[mode_button],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=14,
                tight=True,
            ),
        )
        brand_panel = ft.Container(
            expand=1,
            padding=56,
            bgcolor=_NAVY,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.AUTO_AWESOME, color="#91B4FF", size=42),
                    ft.Text("Simphiwe AI Assistant", size=34, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                    ft.Text(
                        "A calm space for thoughtful conversations.",
                        size=16,
                        color="#C4CEE0",
                    ),
                ],
                spacing=18,
            ),
        )
        page.clean()
        page.add(
            ft.Row(
                expand=True,
                controls=[
                    brand_panel,
                    ft.Container(
                        expand=1,
                        alignment=ft.Alignment.CENTER,
                        padding=32,
                        content=login_form,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
        page.update()

    def show_workspace(username: str, selected: str = "chat") -> None:
        try:
            theme_preference = store.load_theme_preference(username)
            theme_error = ""
        except StorageError as error:
            theme_preference = "light"
            theme_error = f"Could not load theme preference: {error}"

        dark_mode = theme_preference == "dark"
        colors = _theme_colors(dark_mode)
        page.theme_mode = ft.ThemeMode.DARK if dark_mode else ft.ThemeMode.LIGHT
        page.bgcolor = colors["page"]
        sending = False
        status = ft.Text(
            theme_error,
            size=12,
            color=_ERROR if theme_error else "#AAB6C8",
            selectable=True,
        )

        def set_status(value: str, is_error: bool = False) -> None:
            status.value = value
            status.color = _ERROR if is_error else "#AAB6C8"
            page.update()

        def export_history(_: object) -> None:
            try:
                path = store.export_history(username)
            except StorageError as error:
                set_status(f"Export failed: {error}", is_error=True)
                return
            set_status(f"Export saved: {path}")

        def logout(_: object) -> None:
            show_login()

        def toggle_theme(_: object) -> None:
            if sending:
                set_status("Wait for the current response before changing themes.")
                return

            next_theme = "light" if dark_mode else "dark"
            try:
                store.save_theme_preference(username, next_theme)
            except StorageError as error:
                set_status(f"Could not save theme preference: {error}", is_error=True)
                return
            show_workspace(username, selected)

        def nav_button(
            label: str,
            icon: ft.IconData,
            view: str,
        ) -> ft.Button:
            return ft.Button(
                content=label,
                icon=icon,
                width=220,
                bgcolor="#263653" if selected == view else _NAVY,
                color="#FFFFFF",
                on_click=lambda _: show_workspace(username, view),
            )

        sidebar = ft.Container(
            width=260,
            padding=22,
            bgcolor=_NAVY,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.AUTO_AWESOME, color="#91B4FF", size=24),
                            ft.Text(
                                "Simphiwe AI Assistant",
                                size=17,
                                weight=ft.FontWeight.BOLD,
                                color="#FFFFFF",
                            ),
                        ],
                        spacing=10,
                    ),
                    ft.Container(height=20),
                    ft.Text("WORKSPACE", size=10, color="#91A0B8", weight=ft.FontWeight.BOLD),
                    nav_button("Chat", ft.Icons.CHAT_BUBBLE_OUTLINE, "chat"),
                    nav_button("History", ft.Icons.HISTORY, "history"),
                    ft.Button(
                        content="Export history",
                        icon=ft.Icons.DOWNLOAD_OUTLINED,
                        width=220,
                        bgcolor="#263653",
                        color="#FFFFFF",
                        on_click=export_history,
                    ),
                    ft.Button(
                        content="Light mode" if dark_mode else "Dark mode",
                        icon=ft.Icons.LIGHT_MODE if dark_mode else ft.Icons.DARK_MODE,
                        width=220,
                        bgcolor="#263653",
                        color="#FFFFFF",
                        on_click=toggle_theme,
                    ),
                    ft.Container(expand=True),
                    status,
                    ft.Divider(color="#34435E"),
                    ft.Text(username, size=13, color="#D4DCEC"),
                    ft.Button(
                        content="Log out",
                        icon=ft.Icons.LOGOUT,
                        width=220,
                        bgcolor="#263653",
                        color="#FFFFFF",
                        on_click=logout,
                    ),
                ],
                expand=True,
                spacing=12,
            ),
        )

        if selected == "history":
            try:
                history = store.load_history(username)
                history_controls = (
                    [_message_bubble(message, dark_mode) for message in history]
                    if history
                    else [
                        ft.Text(
                            "No conversations yet. Start a chat to see it here.",
                            color=colors["muted"],
                        )
                    ]
                )
            except StorageError as error:
                history_controls = [ft.Text(f"Could not load history: {error}", color=_ERROR)]
            content = ft.Column(
                expand=True,
                controls=[
                    ft.Text(
                        "Conversation history",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=colors["text"],
                    ),
                    ft.Text(
                        "Your saved messages, newest at the bottom.",
                        color=colors["muted"],
                    ),
                    ft.Container(height=8),
                    ft.Container(
                        expand=True,
                        padding=18,
                        bgcolor=colors["surface"],
                        border_radius=18,
                        content=ft.ListView(
                            expand=True,
                            spacing=12,
                            controls=history_controls,
                        ),
                    ),
                ],
                spacing=10,
            )
        else:
            try:
                initial_history = store.load_history(username)
                message_controls = [
                    _message_bubble(message, dark_mode) for message in initial_history
                ]
            except StorageError as error:
                message_controls = []
                set_status(f"Could not load history: {error}", is_error=True)
            if not message_controls:
                message_controls = [
                    ft.Container(
                        padding=28,
                        content=ft.Column(
                            controls=[
                                ft.Icon(ft.Icons.AUTO_AWESOME, color=_BLUE, size=30),
                                ft.Text(
                                    f"👋 Welcome {username}",
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                    color=colors["text"],
                                ),
                                ft.Text(
                                    "Start a new conversation with your AI assistant.",
                                    color=colors["muted"],
                                ),
                                ft.Text(
                                    "Ask coding, learning, or productivity questions.",
                                    color=colors["muted"],
                                ),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=10,
                        ),
                    )
                ]

            chat_list = ft.ListView(
                expand=True,
                spacing=12,
                padding=18,
                auto_scroll=False,
                controls=message_controls,
            )
            chat_input = ft.TextField(
                label="Write a message",
                hint_text="Ask anything...",
                multiline=True,
                min_lines=1,
                max_lines=4,
                shift_enter=True,
                expand=True,
                border_radius=12,
                filled=True,
                bgcolor=colors["input"],
            )
            send_button = ft.Button(
                content="Send",
                icon=ft.Icons.SEND_ROUNDED,
                bgcolor=_BLUE,
                color="#FFFFFF",
            )
            async def scroll_chat_to_latest() -> None:
                await chat_list.scroll_to(offset=-1, duration=250)

            async def send_message(_: object | None = None) -> None:
                nonlocal sending
                prompt = (chat_input.value or "").strip()
                if not prompt or sending:
                    return

                sending = True
                chat_input.value = ""
                chat_input.disabled = True
                send_button.disabled = True
                chat_list.controls.append(
                    _message_bubble(
                        {"role": "user", "content": prompt},
                        dark_mode,
                    )
                )
                set_status("Thinking...")
                await scroll_chat_to_latest()
                try:
                    history = store.load_history(username)
                    reply = await asyncio.to_thread(assistant.ask, prompt, history)
                    store.append_exchange(username, prompt, reply)
                    saved_exchange = store.load_history(username)[-2:]
                except (
                    AIConfigurationError,
                    AIServiceError,
                    StorageError,
                ) as error:
                    set_status(f"Could not complete the request: {error}", is_error=True)
                else:
                    chat_list.controls[-1] = _message_bubble(
                        saved_exchange[0],
                        dark_mode,
                    )
                    chat_list.controls.append(
                        _message_bubble(saved_exchange[1], dark_mode)
                    )
                    set_status("Response received.")
                    await scroll_chat_to_latest()
                finally:
                    sending = False
                    chat_input.disabled = False
                    send_button.disabled = False
                    page.update()

            send_button.on_click = send_message
            chat_input.on_submit = send_message
            content = ft.Column(
                expand=True,
                controls=[
                    ft.Text(
                        "Your assistant",
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=colors["text"],
                    ),
                    ft.Text(
                        "A helpful, clear, and friendly AI assistant.",
                        color=colors["muted"],
                    ),
                    ft.Container(height=8),
                    ft.Container(
                        expand=True,
                        bgcolor=colors["surface"],
                        border_radius=18,
                        content=chat_list,
                    ),
                    ft.Row(
                        controls=[chat_input, send_button],
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                ],
                spacing=10,
            )

        page.clean()
        page.add(
            ft.Row(
                expand=True,
                controls=[
                    sidebar,
                    ft.Container(
                        expand=True,
                        padding=28,
                        bgcolor=colors["page"],
                        content=content,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        )
        page.update()

    show_login()


def main(page: ft.Page) -> None:
    """Initialize shared services and launch the desktop interface."""

    store = JsonStore()
    try:
        store.initialize()
    except StorageError as error:
        page.add(ft.Text(f"Application data error: {error}", color=_ERROR))
        return
    build_gui(page, store, AuthService(store), AssistantClient(load_settings()))


if __name__ == "__main__":
    ft.run(main)
