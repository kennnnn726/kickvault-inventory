import reflex as rx
from inventory_app.state.inventory_state import InventoryState


def _size_input(label: str, value, on_change) -> rx.Component:
    return rx.vstack(
        rx.text(label, size="1", weight="bold", color="var(--gray-11)"),
        rx.input(
            type="number",
            min="0",
            value=value,
            on_change=on_change,
            size="2",
            width="100%",
        ),
        spacing="1",
        width="100%",
    )


def product_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.hstack(
                rx.button(
                    rx.icon("arrow-left", size=16),
                    "Back",
                    variant="ghost",
                    color_scheme="gray",
                    size="2",
                    flex_shrink="0",
                    on_click=InventoryState.close_modal,
                ),
                rx.dialog.title(
                    rx.cond(
                        InventoryState.is_editing,
                        "Edit Sneaker",
                        "Add Sneaker to KICKVAULT",
                    ),
                    margin="0",
                    letter_spacing="-0.02em",
                ),
                align="center",
                spacing="3",
                margin_bottom="0.5rem",
                class_name="kv-dialog-toolbar",
            ),
            rx.dialog.description(
                "Upload a sneaker photo and set pair quantities per US size.",
                size="2",
                color="var(--gray-10)",
                margin_bottom="1rem",
            ),
            rx.vstack(
                # Direct Image Upload Zone
                rx.vstack(
                    rx.text("Sneaker Photo", size="1", weight="medium", color="var(--gray-11)"),
                    rx.cond(
                        InventoryState.form_image_url != "",
                        rx.hstack(
                            rx.image(
                                src=InventoryState.form_image_url,
                                alt="Uploaded sneaker photo",
                                width="64px",
                                height="64px",
                                flex_shrink="0",
                                object_fit="contain",
                                border_radius="10px",
                                border="1px solid var(--gray-a4)",
                            ),
                            rx.vstack(
                                rx.text("Photo ready", size="2", weight="medium"),
                                rx.button(
                                    rx.icon("trash-2", size=12),
                                    "Remove photo",
                                    size="1",
                                    variant="soft",
                                    color_scheme="red",
                                    cursor="pointer",
                                    on_click=InventoryState.clear_form_image,
                                ),
                                spacing="1",
                                align="start",
                            ),
                            spacing="3",
                            align="center",
                            padding="0.65rem",
                            border_radius="10px",
                            background="var(--gray-a2)",
                            border="1px solid var(--gray-a4)",
                            width="100%",
                        ),
                        rx.upload(
                            rx.center(
                                rx.vstack(
                                    rx.icon("upload", size=20, color="var(--gray-9)"),
                                    rx.text("Click or drop sneaker image here", size="2", weight="medium"),
                                    rx.text("PNG, JPG, or WEBP", size="1", color="var(--gray-9)"),
                                    align="center",
                                    spacing="1",
                                ),
                                padding="1.25rem",
                                width="100%",
                            ),
                            id="sneaker_image_upload",
                            accept={
                                "image/png": [".png"],
                                "image/jpeg": [".jpg", ".jpeg"],
                                "image/webp": [".webp"],
                            },
                            max_files=1,
                            on_drop=InventoryState.handle_image_upload(
                                rx.upload_files(upload_id="sneaker_image_upload")
                            ),
                            border="1px dashed var(--gray-a6)",
                            border_radius="10px",
                            background="var(--gray-a2)",
                            width="100%",
                            cursor="pointer",
                        ),
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Brand", size="1", weight="medium", color="var(--gray-11)"),
                        rx.input(
                            placeholder="Nike, Jordan, Adidas...",
                            value=InventoryState.form_brand,
                            on_change=InventoryState.set_form_brand,
                            width="100%",
                        ),
                        spacing="1",
                        width="45%",
                    ),
                    rx.vstack(
                        rx.text("Category", size="1", weight="medium", color="var(--gray-11)"),
                        rx.select(
                            ["Basketball", "Running", "Lifestyle", "Classics"],
                            value=InventoryState.form_category,
                            on_change=InventoryState.set_form_category,
                            width="100%",
                        ),
                        spacing="1",
                        width="55%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Sneaker Name", size="1", weight="medium", color="var(--gray-11)"),
                    rx.input(
                        placeholder="e.g., Air Jordan 1 Retro High OG",
                        value=InventoryState.form_name,
                        on_change=InventoryState.set_form_name,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.hstack(
                    rx.vstack(
                        rx.text("Colorway", size="1", weight="medium", color="var(--gray-11)"),
                        rx.input(
                            placeholder="e.g., Chicago / Varsity Red",
                            value=InventoryState.form_colorway,
                            on_change=InventoryState.set_form_colorway,
                            width="100%",
                        ),
                        spacing="1",
                        width="55%",
                    ),
                    rx.vstack(
                        rx.text("Price (₱)", size="1", weight="medium", color="var(--gray-11)"),
                        rx.input(
                            type="number",
                            step="0.01",
                            placeholder="8995.00",
                            value=InventoryState.form_price,
                            on_change=InventoryState.set_form_price,
                            width="100%",
                        ),
                        spacing="1",
                        width="45%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Description", size="1", weight="medium", color="var(--gray-11)"),
                    rx.text_area(
                        placeholder="Short sneaker description...",
                        value=InventoryState.form_description,
                        on_change=InventoryState.set_form_description,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.box(
                    rx.vstack(
                        rx.text("Stock per US Size (Pairs)", size="1", weight="bold", color="var(--gray-11)"),
                        rx.grid(
                            _size_input("US 7", InventoryState.form_us7, InventoryState.set_form_us7),
                            _size_input("US 8", InventoryState.form_us8, InventoryState.set_form_us8),
                            _size_input("US 9", InventoryState.form_us9, InventoryState.set_form_us9),
                            _size_input("US 10", InventoryState.form_us10, InventoryState.set_form_us10),
                            _size_input("US 11", InventoryState.form_us11, InventoryState.set_form_us11),
                            _size_input("US 12", InventoryState.form_us12, InventoryState.set_form_us12),
                            columns="3",
                            spacing="2",
                            width="100%",
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    padding="0.85rem",
                    border_radius="10px",
                    background="var(--gray-a2)",
                    border="1px solid var(--gray-a4)",
                    width="100%",
                ),
                rx.vstack(
                    rx.text("Stock Tag Mode", size="1", weight="medium", color="var(--gray-11)"),
                    rx.select(
                        ["auto", "normal", "low_stock", "overstock"],
                        value=InventoryState.form_stock_tag,
                        on_change=InventoryState.set_form_stock_tag,
                        width="100%",
                    ),
                    spacing="1",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            rx.hstack(
                rx.button(
                    "Cancel",
                    variant="outline",
                    color_scheme="gray",
                    cursor="pointer",
                    on_click=InventoryState.close_modal,
                ),
                rx.button(
                    "Save Sneaker",
                    background="#111214",
                    color="#FFFFFF",
                    cursor="pointer",
                    on_click=InventoryState.save_product,
                ),
                justify="end",
                spacing="2",
                margin_top="1.25rem",
            ),
            max_width="480px",
            padding="1.5rem",
            class_name="kv-phone-dialog",
            border="1px solid var(--gray-a4)",
        ),
        open=InventoryState.modal_open,
        on_open_change=InventoryState.set_modal_open,
    )
