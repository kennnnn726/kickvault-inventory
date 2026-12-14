import reflex as rx
from inventory_app.state.auth_state import AuthState


def login_page() -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.link(
                rx.hstack(
                    rx.icon("arrow-left", size=15),
                    rx.text("Back to KICKVAULT", size="2", weight="medium"),
                    spacing="2",
                    align="center",
                ),
                href="/",
                color="var(--gray-11)",
                underline="none",
            ),
            rx.spacer(),
            rx.color_mode.button(size="2", variant="ghost", color_scheme="gray", cursor="pointer"),
            width="100%",
            padding="1.25rem 1.75rem",
            position="absolute",
            top="0",
            left="0",
            align="center",
        ),
        rx.center(
            rx.box(
                rx.vstack(
                    rx.vstack(
                        rx.center(
                            rx.image(
                                src="/kickvault_logo.jpg",
                                height="88px",
                                width="88px",
                                object_fit="contain",
                                filter=rx.color_mode_cond(light="none", dark="invert(1)"),
                                style={
                                    "mixBlendMode": rx.color_mode_cond(light="multiply", dark="screen"),
                                },
                            ),
                            width="100%",
                            margin_bottom="0.25rem",
                        ),
                        rx.heading(
                            rx.cond(
                                AuthState.auth_mode == "register",
                                "Join KICKVAULT",
                                "Sign in to KICKVAULT",
                            ),
                            size="6",
                            weight="bold",
                            letter_spacing="-0.03em",
                        ),
                        rx.text(
                            rx.cond(
                                AuthState.auth_mode == "register",
                                "Create a free member account to checkout and track orders.",
                                "Enter your credentials to checkout or access the Admin panel.",
                            ),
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
                    rx.form(
                        rx.vstack(
                            rx.vstack(
                                rx.text("Username", size="1", weight="medium", color="var(--gray-11)"),
                                rx.input(
                                    placeholder="Enter username",
                                    name="username",
                                    auto_complete="username",
                                    max_length=100,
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
                                    name="password",
                                    auto_complete=rx.cond(AuthState.auth_mode == "register", "new-password", "current-password"),
                                    max_length=256,
                                    size="3",
                                    width="100%",
                                ),
                                spacing="1",
                                width="100%",
                            ),
                            rx.cond(
                                AuthState.auth_mode == "register",
                                rx.button(
                                    "Create Account",
                                    rx.icon("arrow-right", size=15),
                                    type="submit",
                                    background="#111214",
                                    color="#FFFFFF",
                                    radius="full",
                                    width="100%",
                                    size="3",
                                    margin_top="0.5rem",
                                    cursor="pointer",
                                ),
                                rx.button(
                                    "Sign In",
                                    rx.icon("arrow-right", size=15),
                                    type="submit",
                                    background="#111214",
                                    color="#FFFFFF",
                                    radius="full",
                                    width="100%",
                                    size="3",
                                    margin_top="0.5rem",
                                    cursor="pointer",
                                ),
                            ),
                            spacing="3",
                            width="100%",
                        ),
                        on_submit=AuthState.submit_credentials,
                        width="100%",
                    ),
                    rx.hstack(
                        rx.text(
                            rx.cond(
                                AuthState.auth_mode == "register",
                                "Already a member?",
                                "Not a member?",
                            ),
                            size="2",
                            color="var(--gray-10)",
                        ),
                        rx.cond(
                            AuthState.auth_mode == "register",
                            rx.text(
                                "Sign In",
                                size="2",
                                weight="bold",
                                text_decoration="underline",
                                cursor="pointer",
                                on_click=AuthState.switch_to_login,
                            ),
                            rx.text(
                                "Join Us",
                                size="2",
                                weight="bold",
                                text_decoration="underline",
                                cursor="pointer",
                                on_click=AuthState.switch_to_register,
                            ),
                        ),
                        spacing="2",
                        justify="center",
                        width="100%",
                    ),
                    spacing="5",
                    width="100%",
                ),
                width="100%",
                max_width="400px",
                padding="2.25rem",
                border_radius="16px",
                background=rx.color_mode_cond(light="#FFFFFF", dark="#141518"),
                border="1px solid var(--gray-a4)",
            ),
            min_height="100vh",
            padding="1.5rem",
        ),
        width="100%",
        min_height="100vh",
        background=rx.color_mode_cond(light="#F3F4F6", dark="#0B0C0E"),
        position="relative",
    )
