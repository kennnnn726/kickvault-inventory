import reflex as rx


def _dot_pill(label: str, dot_color: str, text_color: str, bg_color: str, border_color: str) -> rx.Component:
    return rx.hstack(
        rx.box(
            width="6px",
            height="6px",
            border_radius="999px",
            background=dot_color,
            flex_shrink="0",
        ),
        rx.text(label, size="1", weight="medium", color=text_color),
        spacing="2",
        align="center",
        padding="0.2rem 0.6rem",
        border_radius="999px",
        background=bg_color,
        border=f"1px solid {border_color}",
        width="fit-content",
    )


def stock_status_badge(status: str) -> rx.Component:
    return rx.match(
        status,
        (
            "Out of Stock",
            _dot_pill("Out of Stock", "var(--red-9)", "var(--red-11)", "var(--red-a2)", "var(--red-a5)"),
        ),
        (
            "Low Stock",
            _dot_pill("Low Stock", "var(--amber-9)", "var(--amber-11)", "var(--amber-a2)", "var(--amber-a5)"),
        ),
        (
            "Overstock",
            _dot_pill("Overstock", "var(--violet-9)", "var(--violet-11)", "var(--violet-a2)", "var(--violet-a5)"),
        ),
        _dot_pill("In Stock", "var(--green-9)", "var(--green-11)", "var(--green-a2)", "var(--green-a5)"),
    )
