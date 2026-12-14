import reflex as rx

from inventory_app.state.live_state import LiveState


def live_status() -> rx.Component:
    return rx.cond(
        LiveState.loading,
        rx.hstack(rx.spinner(size="1"), rx.text("Loading data…", size="2"), role="status"),
        rx.cond(
            LiveState.sync_error != "",
            rx.callout(LiveState.sync_error, icon="triangle-alert", color_scheme="amber", role="status"),
        ),
    )


def session_check() -> rx.Component:
    return rx.center(
        rx.hstack(rx.spinner(size="1"), rx.text("Checking session…", size="2"), role="status"),
        min_height="100dvh",
    )
