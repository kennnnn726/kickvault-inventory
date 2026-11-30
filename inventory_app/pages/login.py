import reflex as rx
from inventory_app.state.auth_state import AuthState


def login_page() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.spacer(),
            rx.color_mode.button(size="2", variant="ghost", color_scheme="gray", cursor="pointer"),
            width="100%",
            padding="1.25rem 1.5rem",
            position="absolute",
            top="0",
            left="0",
        ),
        rx.center(
            rx.box(
                rx.vstack(
                    rx.vstack(
                        rx.center(
                            rx.icon("box", size=20, color="var(--gray-1)"),
                            width="40px",
                            height="40px",
                            border_radius="10px",
                            background="var(--gray-12)",
                            margin_bottom="0.5rem",
                        ),
                        rx.heading(
                            "Sign in",
                            size="6",
                            weight="bold",
                            letter_spacing="-0.03em",
                        ),
                        rx.text(
                            "Enter your credentials to access your workspace.",
                            size="2",
                            color="var(--gray-10)",
                        ),
                        spacing="1",
                        align="start",
                        width="100%",
                    ),
                    rx.cond(
                        AuthState.auth_error != "",
                        rx.callout(
                            AuthState.auth_error,
                            icon="triangle-alert",
                            color_scheme="red",
                            variant="surface",
                            size="1",
                            width="100%",
                        ),
                    ),
                    rx.vstack(
                        rx.vstack(
                            rx.text("Username", size="1", weight="medium", color="var(--gray-11)"),
                            rx.input(
                                placeholder="Enter username",
                                value=AuthState.login_username,
                                on_change=AuthState.set_login_username,
                                size="3",
                                width="100%",
                            ),
                            spacing="1",
                            width="100%",
                        ),
                        rx.vstack(
                            rx.text("Password", size="1", weight="medium", color="var(--gray-11)"),
                            rx.input(
                                type="password",
                                placeholder="••••••••",
                                value=AuthState.login_password,
                                on_change=AuthState.set_login_password,
                                size="3",
                                width="100%",
                            ),
                            spacing="1",
                            width="100%",
                        ),
                        rx.button(
                            "Continue",
                            rx.icon("arrow-right", size=15),
                            on_click=AuthState.login,
                            color_scheme="gray",
                            high_contrast=True,
                            width="100%",
                            size="3",
                            margin_top="0.5rem",
                            cursor="pointer",
                        ),
                        spacing="3",
                        width="100%",
                    ),
                    spacing="5",
                    width="100%",
                ),
                width="100%",
                max_width="380px",
                padding="2rem",
                border_radius="14px",
                background=rx.color_mode_cond(light="#F7F8FA", dark="var(--color-panel-solid)"),
                border="1px solid var(--gray-a4)",
            ),
            min_height="100vh",
            padding="1.5rem",
        ),
        width="100%",
        min_height="100vh",
        background=rx.color_mode_cond(light="#ECEEF2", dark="var(--gray-1)"),
        position="relative",
    )
