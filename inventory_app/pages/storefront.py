import reflex as rx
from inventory_app.state.auth_state import AuthState
from inventory_app.state.cart_state import CartState
from inventory_app.state.schemas import (
    CartItemDTO,
    OrderLogDTO,
    ProductDTO,
    SHOE_CATEGORIES,
    SizeOptionDTO,
)


def _page_bg():
    return rx.color_mode_cond(light="#F3F4F6", dark="#0B0C0E")


def _tile_bg():
    return rx.color_mode_cond(light="#E5E7EB", dark="#1A1C20")


def _card_bg():
    return rx.color_mode_cond(light="#FFFFFF", dark="#141518")


def _order_status_badge(status: str) -> rx.Component:
    return rx.match(
        status,
        ("Completed", rx.badge("Completed", color_scheme="green", variant="soft", radius="full", size="1")),
        ("Shipped", rx.badge("Shipped", color_scheme="blue", variant="soft", radius="full", size="1")),
        ("Processing", rx.badge("Processing", color_scheme="amber", variant="soft", radius="full", size="1")),
        ("Cancelled", rx.badge("Cancelled", color_scheme="red", variant="soft", radius="full", size="1")),
        rx.badge("Pending", color_scheme="gray", variant="soft", radius="full", size="1"),
    )


def _store_navbar() -> rx.Component:
    return rx.box(
        rx.hstack(
            # Brand
            rx.hstack(
                rx.center(
                    rx.icon("footprints", size=18, color="#111111"),
                    width="34px",
                    height="34px",
                    border_radius="999px",
                    background="#C8EE44",
                ),
                rx.text(
                    "KICKVAULT",
                    size="4",
                    weight="bold",
                    letter_spacing="0.08em",
                ),
                spacing="2",
                align="center",
                cursor="pointer",
                on_click=lambda: CartState.set_selected_category("All"),
            ),
            # Category Links (Desktop)
            rx.hstack(
                rx.foreach(
                    SHOE_CATEGORIES,
                    lambda cat: rx.text(
                        cat,
                        size="2",
                        weight=rx.cond(CartState.selected_category == cat, "bold", "medium"),
                        color=rx.cond(CartState.selected_category == cat, "var(--gray-12)", "var(--gray-10)"),
                        border_bottom=rx.cond(
                            CartState.selected_category == cat,
                            "2px solid var(--gray-12)",
                            "2px solid transparent",
                        ),
                        padding_y="0.35rem",
                        cursor="pointer",
                        on_click=lambda: CartState.set_selected_category(cat),
                    ),
                ),
                spacing="5",
                align="center",
                display=rx.breakpoints(initial="none", md="flex"),
            ),
            # Right Controls
            rx.hstack(
                rx.input(
                    rx.input.slot(rx.icon("search", size=14, color="var(--gray-9)")),
                    placeholder="Search sneakers...",
                    value=CartState.search_query,
                    on_change=CartState.set_search_query,
                    size="2",
                    radius="full",
                    width=rx.breakpoints(initial="130px", sm="200px"),
                ),
                rx.button(
                    rx.icon("package", size=15),
                    "Orders",
                    variant="ghost",
                    color_scheme="gray",
                    size="2",
                    cursor="pointer",
                    on_click=lambda: CartState.set_orders_open(True),
                ),
                rx.button(
                    rx.icon("shopping-bag", size=15),
                    rx.cond(
                        CartState.cart_item_count > 0,
                        rx.text(CartState.cart_item_count, size="1", weight="bold"),
                    ),
                    background="#111214",
                    color="#FFFFFF",
                    radius="full",
                    size="2",
                    cursor="pointer",
                    on_click=lambda: CartState.set_bag_open(True),
                ),
                rx.color_mode.button(size="1", variant="ghost", color_scheme="gray", cursor="pointer"),
                rx.icon_button(
                    rx.icon("log-out", size=15),
                    variant="ghost",
                    color_scheme="gray",
                    size="2",
                    cursor="pointer",
                    on_click=AuthState.logout,
                ),
                spacing="2",
                align="center",
            ),
            justify="between",
            align="center",
            width="100%",
            
            
        ),
        width="100%",
        padding="0.85rem 1.5rem",
        position="sticky",
        top="0",
        z_index="50",
        background=rx.color_mode_cond(light="rgba(255,255,255,0.92)", dark="rgba(11,12,14,0.9)"),
        border_bottom="1px solid var(--gray-a4)",
        backdrop_filter="blur(12px)",
    )


def _sneaker_card(product: ProductDTO) -> rx.Component:
    return rx.box(
        rx.vstack(
            # Studio Image Tile
            rx.box(
                rx.cond(
                    product.image_url != "",
                    rx.image(
                        src=product.image_url,
                        width="100%",
                        height="240px",
                        object_fit="cover",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("footprints", size=44, color="var(--gray-8)"),
                            rx.text(product.brand, size="1", weight="bold", letter_spacing="0.1em", color="var(--gray-9)", text_transform="uppercase"),
                            align="center",
                            spacing="1",
                        ),
                        width="100%",
                        height="240px",
                    ),
                ),
                # Subtle top-left status tag
                rx.cond(
                    product.stock_quantity <= 0,
                    rx.box(
                        rx.text("SOLD OUT", size="1", weight="bold", color="#FFFFFF", letter_spacing="0.06em"),
                        position="absolute",
                        top="12px",
                        left="12px",
                        padding="0.2rem 0.6rem",
                        border_radius="999px",
                        background="#111214",
                    ),
                    rx.cond(
                        product.effective_status == "Low Stock",
                        rx.box(
                            rx.text("LOW STOCK", size="1", weight="bold", color="#92400E", letter_spacing="0.06em"),
                            position="absolute",
                            top="12px",
                            left="12px",
                            padding="0.2rem 0.6rem",
                            border_radius="999px",
                            background="#FEF3C7",
                        ),
                    ),
                ),
                position="relative",
                width="100%",
                border_radius="12px",
                background=_tile_bg(),
                overflow="hidden",
            ),
            # Sneaker Metadata
            rx.vstack(
                rx.hstack(
                    rx.text(product.brand, size="1", weight="bold", color="var(--gray-10)", text_transform="uppercase", letter_spacing="0.06em"),
                    rx.text(product.category, size="1", color="var(--gray-9)"),
                    justify="between",
                    width="100%",
                ),
                rx.text(product.name, size="3", weight="bold", letter_spacing="-0.01em"),
                rx.cond(
                    product.colorway != "",
                    rx.text(product.colorway, size="2", color="var(--gray-10)"),
                ),
                rx.hstack(
                    rx.text(
                        product.price_display,
                        size="3",
                        weight="bold",
                        font_family="'JetBrains Mono', monospace",
                    ),
                    rx.text(f"{product.stock_quantity} pairs left", size="1", color="var(--gray-9)"),
                    justify="between",
                    align="baseline",
                    width="100%",
                    margin_top="0.25rem",
                ),
                spacing="1",
                width="100%",
                padding="0.25rem 0.15rem",
            ),
            spacing="2",
            width="100%",
        ),
        cursor="pointer",
        on_click=lambda: CartState.open_product_detail(product.id),
        _hover={"opacity": "0.92", "transition": "opacity 0.15s ease"},
    )


def _size_button(opt: SizeOptionDTO) -> rx.Component:
    is_selected = CartState.selected_size == opt.size
    return rx.button(
        rx.vstack(
            rx.text(opt.size, size="2", weight="bold"),
            rx.text(
                rx.cond(opt.available, f"{opt.qty} left", "Sold out"),
                size="1",
                opacity="0.75",
            ),
            spacing="0",
            align="center",
        ),
        disabled=~opt.available,
        on_click=lambda: CartState.select_size(opt.size),
        width="100%",
        height="52px",
        cursor=rx.cond(opt.available, "pointer", "not-allowed"),
        background=rx.cond(is_selected, "#111214", "transparent"),
        color=rx.cond(is_selected, "#FFFFFF", "var(--gray-12)"),
        border=rx.cond(is_selected, "2px solid #111214", "1px solid var(--gray-a5)"),
        border_radius="8px",
        opacity=rx.cond(opt.available, "1", "0.4"),
    )


def _product_detail_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.cond(
                CartState.selected_product,
                rx.vstack(
                    rx.box(
                        rx.cond(
                            CartState.selected_product.image_url != "",
                            rx.image(
                                src=CartState.selected_product.image_url,
                                width="100%",
                                height="250px",
                                object_fit="cover",
                                border_radius="10px",
                            ),
                            rx.center(
                                rx.icon("footprints", size=54, color="var(--gray-8)"),
                                width="100%",
                                height="220px",
                                border_radius="10px",
                                background=_tile_bg(),
                            ),
                        ),
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text(
                            f"{CartState.selected_product.brand} · {CartState.selected_product.category}",
                            size="1",
                            weight="bold",
                            text_transform="uppercase",
                            letter_spacing="0.08em",
                            color="var(--gray-10)",
                        ),
                        rx.heading(CartState.selected_product.name, size="6", weight="bold", letter_spacing="-0.02em"),
                        rx.cond(
                            CartState.selected_product.colorway != "",
                            rx.text(CartState.selected_product.colorway, size="2", color="var(--gray-10)"),
                        ),
                        rx.text(
                            CartState.selected_product.price_display,
                            size="5",
                            weight="bold",
                            font_family="'JetBrains Mono', monospace",
                            margin_top="0.25rem",
                        ),
                        rx.cond(
                            CartState.selected_product.description != "",
                            rx.text(CartState.selected_product.description, size="2", color="var(--gray-10)", margin_top="0.25rem"),
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.hstack(
                            rx.text("Select Size (US)", size="2", weight="bold"),
                            rx.text(
                                rx.cond(CartState.selected_size != "", f"Selected: {CartState.selected_size}", "Choose a size"),
                                size="1",
                                color="var(--gray-10)",
                            ),
                            justify="between",
                            width="100%",
                        ),
                        rx.grid(
                            rx.foreach(CartState.selected_product.sizes, _size_button),
                            columns="3",
                            spacing="2",
                            width="100%",
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    rx.button(
                        "Add to Bag",
                        on_click=CartState.add_selected_to_bag,
                        disabled=CartState.selected_product.stock_quantity <= 0,
                        background="#111214",
                        color="#FFFFFF",
                        radius="full",
                        size="3",
                        width="100%",
                        cursor="pointer",
                        _hover={"background": "#2A2D32"},
                    ),
                    spacing="4",
                    width="100%",
                ),
            ),
            max_width="460px",
            padding="1.5rem",
        ),
        open=CartState.detail_open,
        on_open_change=CartState.set_detail_open,
    )


def _bag_item_row(item: CartItemDTO) -> rx.Component:
    return rx.hstack(
        rx.vstack(
            rx.text(item.name, size="2", weight="bold"),
            rx.text(f"{item.brand} · Size {item.size}", size="1", color="var(--gray-10)"),
            rx.text(item.subtotal_display, size="2", weight="bold", font_family="'JetBrains Mono', monospace"),
            spacing="0",
        ),
        rx.hstack(
            rx.icon_button(
                rx.icon("minus", size=12),
                size="1",
                variant="outline",
                color_scheme="gray",
                cursor="pointer",
                on_click=lambda: CartState.decrement_bag_item(item.cart_key),
            ),
            rx.text(item.quantity, size="2", weight="bold", min_width="1.5rem", text_align="center", font_family="'JetBrains Mono', monospace"),
            rx.icon_button(
                rx.icon("plus", size=12),
                size="1",
                variant="outline",
                color_scheme="gray",
                cursor="pointer",
                disabled=item.quantity >= item.available_stock,
                on_click=lambda: CartState.increment_bag_item(item.cart_key),
            ),
            rx.icon_button(
                rx.icon("trash-2", size=12),
                size="1",
                variant="ghost",
                color_scheme="red",
                cursor="pointer",
                on_click=lambda: CartState.remove_bag_item(item.cart_key),
            ),
            spacing="1",
            align="center",
        ),
        justify="between",
        align="center",
        width="100%",
        padding_y="0.75rem",
        border_bottom="1px solid var(--gray-a4)",
    )


def _bag_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Your Bag"),
            rx.vstack(
                rx.cond(
                    CartState.cart_item_count == 0,
                    rx.center(
                        rx.vstack(
                            rx.icon("shopping-bag", size=28, color="var(--gray-8)"),
                            rx.text("Your bag is empty.", size="2", color="var(--gray-10)"),
                            align="center",
                            spacing="2",
                        ),
                        padding="2.5rem 1rem",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.foreach(CartState.cart_items, _bag_item_row),
                        width="100%",
                        spacing="0",
                    ),
                ),
                rx.hstack(
                    rx.text("Total", size="3", weight="bold"),
                    rx.text(CartState.cart_total_display, size="5", weight="bold", font_family="'JetBrains Mono', monospace"),
                    justify="between",
                    align="center",
                    width="100%",
                    padding_top="0.5rem",
                ),
                rx.button(
                    "Checkout",
                    rx.icon("arrow-right", size=15),
                    on_click=CartState.checkout,
                    disabled=CartState.cart_item_count == 0,
                    background="#111214",
                    color="#FFFFFF",
                    radius="full",
                    size="3",
                    width="100%",
                    cursor="pointer",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="460px",
            padding="1.5rem",
        ),
        open=CartState.bag_open,
        on_open_change=CartState.set_bag_open,
    )


def _orders_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.hstack(
                rx.dialog.title("My Orders"),
                rx.hstack(
                    rx.box(width="6px", height="6px", border_radius="999px", background="var(--green-9)"),
                    rx.text("Live · 2.5s", size="1", color="var(--gray-10)"),
                    spacing="2",
                    align="center",
                ),
                justify="between",
                align="center",
                width="100%",
            ),
            rx.cond(
                CartState.customer_orders.length() == 0,
                rx.center(
                    rx.text("No orders placed yet.", size="2", color="var(--gray-9)"),
                    padding="2.5rem 1rem",
                    width="100%",
                ),
                rx.vstack(
                    rx.foreach(
                        CartState.customer_orders,
                        lambda o: rx.box(
                            rx.vstack(
                                rx.hstack(
                                    rx.text(f"Order #{o.id}", size="2", weight="bold", font_family="'JetBrains Mono', monospace"),
                                    _order_status_badge(o.status),
                                    justify="between",
                                    align="center",
                                    width="100%",
                                ),
                                rx.text(o.summary, size="2", color="var(--gray-11)"),
                                rx.hstack(
                                    rx.text(o.created_at, size="1", color="var(--gray-9)", font_family="'JetBrains Mono', monospace"),
                                    rx.text(
                                        o.total_display,
                                        size="2",
                                        weight="bold",
                                        text_decoration=rx.cond(o.status == "Cancelled", "line-through", "none"),
                                        font_family="'JetBrains Mono', monospace",
                                    ),
                                    justify="between",
                                    width="100%",
                                ),
                                spacing="1",
                                width="100%",
                            ),
                            padding="0.85rem",
                            border_radius="10px",
                            border="1px solid var(--gray-a4)",
                            width="100%",
                        ),
                    ),
                    spacing="2",
                    width="100%",
                    margin_top="0.5rem",
                ),
            ),
            max_width="520px",
            padding="1.5rem",
        ),
        open=CartState.orders_open,
        on_open_change=CartState.set_orders_open,
    )


def storefront_page() -> rx.Component:
    return rx.vstack(
        _store_navbar(),
        _product_detail_modal(),
        _bag_modal(),
        _orders_modal(),
        rx.box(
            rx.vstack(
                rx.cond(
                    CartState.last_order_confirmation != "",
                    rx.callout(
                        CartState.last_order_confirmation,
                        icon="circle-check",
                        color_scheme="green",
                        variant="surface",
                        width="100%",
                    ),
                ),
                # Minimalist Hero Strip
                rx.flex(
                    rx.vstack(
                        rx.text("OFFICIAL SNEAKER VAULT", size="1", weight="bold", letter_spacing="0.12em", color="var(--gray-10)"),
                        rx.heading(
                            rx.cond(CartState.selected_category == "All", "NEW RELEASES", CartState.selected_category.upper()),
                            size="8",
                            weight="bold",
                            letter_spacing="-0.03em",
                        ),
                        spacing="0",
                    ),
                    rx.text(
                        f"{CartState.filtered_products.length()} Styles",
                        size="2",
                        color="var(--gray-10)",
                        font_family="'JetBrains Mono', monospace",
                    ),
                    justify="between",
                    align="end",
                    width="100%",
                ),
                # 3-Column Nike-Style Sneaker Grid
                rx.cond(
                    CartState.filtered_products.length() == 0,
                    rx.center(
                        rx.vstack(
                            rx.icon("footprints", size=34, color="var(--gray-8)"),
                            rx.text("No sneakers available yet.", size="3", weight="medium"),
                            rx.text("New drops added by Admin will appear here automatically.", size="2", color="var(--gray-9)"),
                            align="center",
                            spacing="1",
                        ),
                        padding="4.5rem 1.5rem",
                        width="100%",
                        border="1px dashed var(--gray-a5)",
                        border_radius="14px",
                        background=_card_bg(),
                    ),
                    rx.grid(
                        rx.foreach(CartState.filtered_products, _sneaker_card),
                        columns=rx.breakpoints(initial="1", sm="2", lg="3", xl="4"),
                        spacing="5",
                        width="100%",
                    ),
                ),
                spacing="5",
                width="100%",
            ),
            width="100%",
            
            
            padding="2rem 1.5rem",
        ),
        width="100%",
        min_height="100vh",
        background=_page_bg(),
        spacing="0",
    )

