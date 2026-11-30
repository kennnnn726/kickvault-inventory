import reflex as rx
from inventory_app.state.auth_state import AuthState


def navbar(title: str) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.hstack(
                rx.center(
                    rx.icon("box", size=16, color="var(--gray-1)"),
                    width="32px",
                    height="32px",
                    border_radius="8px",
                    background="var(--gray-12)",
                ),
                rx.text(title, size="3", weight="bold", letter_spacing="-0.02em"),
                rx.box(
                    rx.text(
                        AuthState.current_role,
                        size="1",
                        weight="medium",
                        text_transform="uppercase",
                        letter_spacing="0.06em",
                        color="var(--gray-11)",
                    ),
                    padding="0.1rem 0.5rem",
                    border_radius="6px",
                    border="1px solid var(--gray-a4)",
                    background="var(--gray-a2)",
                ),
                spacing="3",
                align="center",
            ),
            rx.hstack(
                rx.text(
                    AuthState.current_username,
                    size="2",
                    color="var(--gray-10)",
                    weight="medium",
                ),
                rx.box(width="1px", height="16px", background="var(--gray-a4)"),
                rx.color_mode.button(size="1", variant="ghost", color_scheme="gray", cursor="pointer"),
                rx.button(
                    rx.icon("log-out", size=14),
                    "Sign out",
                    on_click=AuthState.logout,
                    variant="ghost",
                    color_scheme="gray",
                    size="1",
                    cursor="pointer",
                ),
                spacing="3",
                align="center",
            ),
            justify="between",
            align="center",
            width="100%",
            max_width="1240px",
            margin="0 auto",
        ),
        width="100%",
        padding="0.8rem 1.5rem",
        position="sticky",
        top="0",
        z_index="50",
        border_bottom="1px solid var(--gray-a4)",
        background=rx.color_mode_cond(
            light="rgba(244, 245, 248, 0.85)",
            dark="var(--color-panel-translucent)",
        ),
        backdrop_filter="blur(12px)",
    )
