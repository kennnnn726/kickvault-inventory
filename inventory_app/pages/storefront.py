import reflex as rx
from inventory_app.components.live_status import live_status
from inventory_app.state.auth_state import AuthState
from inventory_app.state.cart_state import CartState
from inventory_app.state.schemas import (
    CartItemDTO,
    PAYMENT_METHODS,
    ProductDTO,
    SHOE_CATEGORIES,
    SizeOptionDTO,
    US_SIZES,
)

SIZE_FILTERS = ["All", *US_SIZES]


def _page_bg():
    return rx.color_mode_cond(light="#FFFFFF", dark="#0B0C0E")


def _utility_bg():
    return rx.color_mode_cond(light="#F5F5F5", dark="#141518")


def _tile_bg():
    return rx.color_mode_cond(light="#F5F5F5", dark="#1A1C20")


def _order_status_badge(status: str) -> rx.Component:
    return rx.match(
        status,
        ("Completed", rx.badge("Completed", color_scheme="green", variant="soft", radius="full", size="1")),
        ("Shipped", rx.badge("Shipped", color_scheme="blue", variant="soft", radius="full", size="1")),
        ("Processing", rx.badge("Processing", color_scheme="amber", variant="soft", radius="full", size="1")),
        ("Cancelled", rx.badge("Cancelled", color_scheme="red", variant="soft", radius="full", size="1")),
        rx.badge("Pending", color_scheme="gray", variant="soft", radius="full", size="1"),
    )


def _nike_header() -> rx.Component:
    return rx.vstack(
        rx.box(
            rx.hstack(
                rx.hstack(
                    rx.icon("footprints", size=14, color="var(--gray-11)"),
                    rx.text("KICKVAULT PH", size="1", weight="bold", letter_spacing="0.06em", color="var(--gray-11)"),
                    spacing="2",
                    align="center",
                ),
                rx.cond(
                    AuthState.is_authenticated,
                    rx.hstack(
                        rx.cond(
                            AuthState.current_role == "admin",
                            rx.hstack(
                                rx.link("Admin Dashboard", href="/admin", size="1", weight="bold", color="var(--gray-12)", underline="none"),
                                rx.text("|", size="1", color="var(--gray-8)"),
                                spacing="2",
                                align="center",
                            ),
                        ),
                        rx.hstack(
                            rx.text(f"Hi, {AuthState.current_username}", size="1", weight="medium", color="var(--gray-12)"),
                            rx.text("|", size="1", color="var(--gray-8)"),
                            spacing="2",
                            display=rx.breakpoints(initial="none", sm="flex"),
                        ),
                        rx.text(
                            "Orders",
                            size="1",
                            weight="medium",
                            color="var(--gray-11)",
                            cursor="pointer",
                            _hover={"color": "var(--gray-12)"},
                            on_click=CartState.open_orders_modal,
                        ),
                        rx.text("|", size="1", color="var(--gray-8)"),
                        rx.text(
                            "Sign Out",
                            size="1",
                            weight="medium",
                            color="var(--gray-11)",
                            cursor="pointer",
                            _hover={"color": "var(--gray-12)"},
                            on_click=AuthState.logout,
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.hstack(
                        rx.text(
                            "Orders",
                            size="1",
                            weight="medium",
                            color="var(--gray-11)",
                            cursor="pointer",
                            _hover={"color": "var(--gray-12)"},
                            on_click=CartState.open_orders_modal,
                        ),
                        rx.text("|", size="1", color="var(--gray-8)"),
                        rx.text(
                            "Join Us",
                            size="1",
                            weight="medium",
                            color="var(--gray-11)",
                            cursor="pointer",
                            _hover={"color": "var(--gray-12)"},
                            on_click=AuthState.go_to_register,
                        ),
                        rx.text("|", size="1", color="var(--gray-8)"),
                        rx.text(
                            "Sign In",
                            size="1",
                            weight="bold",
                            color="var(--gray-12)",
                            cursor="pointer",
                            _hover={"opacity": "0.75"},
                            on_click=AuthState.go_to_login,
                        ),
                        spacing="2",
                        align="center",
                    ),
                ),
                justify="between",
                align="center",
                width="100%",
            ),
            width="100%",
            padding=rx.breakpoints(initial="0.45rem 0.75rem", sm="0.4rem 2rem"),
            background=_utility_bg(),
        ),
        rx.box(
            rx.grid(
                rx.hstack(
                    rx.image(
                        src="/kickvault_logo.jpg",
                        height=rx.breakpoints(initial="34px", sm="44px"),
                        width=rx.breakpoints(initial="34px", sm="44px"),
                        object_fit="contain",
                        filter=rx.color_mode_cond(light="none", dark="invert(1)"),
                        style={
                            "mixBlendMode": rx.color_mode_cond(light="multiply", dark="screen"),
                        },
                    ),
                    rx.text(
                        "KICKVAULT",
                        size=rx.breakpoints(initial="3", sm="4"),
                        weight="bold",
                        letter_spacing="0.08em",
                        white_space="nowrap",
                    ),
                    spacing="2",
                    align="center",
                    cursor="pointer",
                    on_click=lambda: CartState.set_selected_category("All"),
                    grid_area="brand",
                ),
                rx.hstack(
                    rx.foreach(
                        SHOE_CATEGORIES,
                        lambda category: rx.el.button(
                            rx.cond(category == "All", "New & Featured", category),
                            type="button",
                            class_name="kv-category-button",
                            aria_pressed=CartState.selected_category == category,
                            on_click=lambda: CartState.set_selected_category(category),
                        ),
                    ),
                    role="group",
                    aria_label="Sneaker categories",
                    gap=rx.breakpoints(initial="0 0.55rem", lg="1.5rem"),
                    wrap=rx.breakpoints(initial="wrap", lg="nowrap"),
                    justify=rx.breakpoints(initial="start", lg="center"),
                    align="center",
                    grid_area="categories",
                    class_name="kv-store-categories",
                ),
                rx.input(
                    rx.input.slot(rx.icon("search", size=15, color="var(--gray-10)")),
                    placeholder="Search",
                    aria_label="Search sneakers",
                    value=CartState.search_query,
                    on_change=CartState.set_search_query,
                    debounce_timeout=250,
                    size="2",
                    radius="full",
                    variant="soft",
                    color_scheme="gray",
                    width="100%",
                    min_width="0",
                    grid_area="search",
                    class_name="kv-store-search",
                ),
                rx.hstack(
                    rx.icon_button(
                        rx.icon("package", size=18),
                        variant="ghost",
                        color_scheme="gray",
                        radius="full",
                        size="2",
                        cursor="pointer",
                        on_click=CartState.open_orders_modal,
                        aria_label="My Orders",
                    ),
                    rx.button(
                        rx.icon("shopping-bag", size=17),
                        rx.cond(
                            CartState.cart_item_count > 0,
                            rx.text(CartState.cart_item_count, size="1", weight="bold"),
                        ),
                        variant="ghost",
                        color_scheme="gray",
                        radius="full",
                        size="2",
                        cursor="pointer",
                        on_click=lambda: CartState.set_bag_open(True),
                        aria_label="Open bag",
                    ),
                    rx.color_mode.button(size="1", variant="ghost", color_scheme="gray", cursor="pointer"),
                    spacing="1",
                    align="center",
                    justify="end",
                    grid_area="tools",
                    class_name="kv-store-tools",
                ),
                align="center",
                gap=rx.breakpoints(initial="0.35rem 0.5rem", lg="0.5rem 1rem"),
                width="100%",
                class_name="kv-store-nav",
            ),
            width="100%",
            padding=rx.breakpoints(initial="0.65rem 0.75rem", sm="0.85rem 2rem"),
            background=rx.color_mode_cond(light="#FFFFFF", dark="#0B0C0E"),
            border_bottom="1px solid var(--gray-a3)",
        ),
        rx.center(
            rx.text(
                "Authentic Sneakers · Real-Time US Size Inventory · Nationwide Delivery",
                size="1",
                weight="medium",
                color="var(--gray-11)",
            ),
            width="100%",
            padding="0.5rem 1rem",
            background=_utility_bg(),
            border_bottom="1px solid var(--gray-a3)",
            display=rx.breakpoints(initial="none", sm="flex"),
        ),
        width="100%",
        spacing="0",
        position=rx.breakpoints(initial="static", sm="sticky"),
        top="0",
        z_index="50",
    )


def _sneaker_card(product: ProductDTO) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.box(
                rx.cond(
                    product.image_url != "",
                    rx.image(
                        src=product.image_url,
                        alt=product.name,
                        class_name="kv-card-photo",
                        position="absolute",
                        inset="0",
                        width="100%",
                        height="100%",
                        object_fit="contain",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("footprints", size=46, color="var(--gray-8)"),
                            rx.text(
                                product.brand,
                                size="1",
                                weight="bold",
                                letter_spacing="0.1em",
                                color="var(--gray-9)",
                                text_transform="uppercase",
                            ),
                            align="center",
                            spacing="1",
                        ),
                        position="absolute",
                        inset="0",
                        width="100%",
                        height="100%",
                    ),
                ),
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
                height="clamp(10rem, 22vw, 14rem)",
                class_name="kv-card-media",
                background=_tile_bg(),
                overflow="hidden",
            ),
            rx.vstack(
                rx.el.button(
                    product.name,
                    type="button",
                    class_name="kv-card-action",
                    on_click=lambda: CartState.open_product_detail(product.id),
                ),
                rx.text(f"{product.brand} · {product.category}", size="2", color="var(--gray-10)"),
                rx.cond(
                    product.colorway != "",
                    rx.text(product.colorway, size="1", color="var(--gray-9)"),
                ),
                rx.text(
                    product.price_display,
                    size="3",
                    weight="bold",
                    margin_top="0.35rem",
                ),
                spacing="1",
                width="100%",
                padding="0.85rem 1rem 1rem",
                class_name="kv-card-copy",
            ),
            spacing="0",
            width="100%",
        ),
        class_name="kv-product-card",
    )


def _nike_size_tile(opt: SizeOptionDTO) -> rx.Component:
    is_selected = CartState.selected_sizes.contains(opt.size)
    return rx.button(
        rx.text(
            opt.size,
            size="2",
            weight=rx.cond(is_selected, "bold", "medium"),
            text_decoration=rx.cond(opt.available, "none", "line-through"),
        ),
        disabled=~opt.available,
        aria_pressed=is_selected,
        class_name="kv-pressable",
        on_click=lambda: CartState.select_size(opt.size),
        width="100%",
        height="48px",
        cursor=rx.cond(opt.available, "pointer", "not-allowed"),
        background=rx.cond(
            opt.available,
            rx.cond(is_selected, "#111214", rx.color_mode_cond(light="#FFFFFF", dark="#141518")),
            rx.color_mode_cond(light="#F5F5F5", dark="#1A1C20"),
        ),
        color=rx.cond(
            opt.available,
            rx.cond(is_selected, "#FFFFFF", "var(--gray-12)"),
            "var(--gray-8)",
        ),
        border=rx.cond(
            is_selected,
            "2px solid #111214",
            "1px solid var(--gray-a5)",
        ),
        border_radius="6px",
    )


def _nike_product_detail_view() -> rx.Component:
    return rx.vstack(
        rx.button(
            rx.icon("arrow-left", size=15),
            "Back to Sneakers",
            variant="ghost",
            color_scheme="gray",
            size="2",
            cursor="pointer",
            on_click=CartState.close_product_detail,
        ),
        rx.flex(
            rx.box(
                rx.cond(
                    CartState.selected_product.image_url != "",
                    rx.image(
                        src=CartState.selected_product.image_url,
                        alt=CartState.selected_product.name,
                        width="100%",
                        height="clamp(12rem, 30vw, 22rem)",
                        object_fit="contain",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("footprints", size=72, color="var(--gray-8)"),
                            rx.text(
                                CartState.selected_product.brand,
                                size="2",
                                weight="bold",
                                letter_spacing="0.14em",
                                color="var(--gray-9)",
                                text_transform="uppercase",
                            ),
                            align="center",
                            spacing="2",
                        ),
                        width="100%",
                        height="clamp(12rem, 30vw, 22rem)",
                    ),
                ),
                width=rx.breakpoints(initial="100%", lg="60%"),
                border_radius="10px",
                background=_tile_bg(),
                padding=rx.breakpoints(initial="0.75rem", sm="1.25rem"),
                overflow="hidden",
            ),
            rx.vstack(
                rx.vstack(
                    rx.heading(
                        CartState.selected_product.name,
                        size="7",
                        weight="bold",
                        letter_spacing="-0.02em",
                    ),
                    rx.text(
                        f"{CartState.selected_product.brand} · {CartState.selected_product.category} Shoes",
                        size="3",
                        color="var(--gray-10)",
                    ),
                    rx.text(
                        CartState.selected_product.price_display,
                        size="5",
                        weight="bold",
                        margin_top="0.5rem",
                    ),
                    rx.cond(
                        CartState.selected_product.colorway != "",
                        rx.text(
                            f"Colorway: {CartState.selected_product.colorway}",
                            size="2",
                            color="var(--gray-10)",
                            margin_top="0.25rem",
                        ),
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.vstack(
                    rx.hstack(
                        rx.text("Select Size", size="3", weight="bold"),
                        rx.text(
                            rx.cond(
                                CartState.selected_sizes.length() > 0,
                                f"Selected ({CartState.selected_sizes.length()})",
                                f"{CartState.selected_product.stock_quantity} pairs in stock",
                            ),
                            size="2",
                            color="var(--gray-10)",
                        ),
                        justify="between",
                        align="center",
                        width="100%",
                    ),
                    rx.grid(
                        rx.foreach(CartState.selected_product.sizes, _nike_size_tile),
                        columns="3",
                        spacing="2",
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                    margin_top="1rem",
                ),
                rx.button(
                    rx.cond(
                        CartState.selected_product.stock_quantity > 0,
                        "Add to Bag",
                        "Sold Out",
                    ),
                    on_click=CartState.add_selected_to_bag,
                    disabled=CartState.selected_product.stock_quantity <= 0,
                    class_name="kv-pressable",
                    background="#111214",
                    color="#FFFFFF",
                    radius="full",
                    size="4",
                    width="100%",
                    height="54px",
                    margin_top="0.75rem",
                    cursor="pointer",
                    _hover={"background": "#2A2D32"},
                ),
                rx.cond(
                    CartState.selected_product.description != "",
                    rx.box(
                        rx.text(
                            CartState.selected_product.description,
                            size="2",
                            color="var(--gray-11)",
                            line_height="1.6",
                        ),
                        padding_top="1.25rem",
                        border_top="1px solid var(--gray-a4)",
                        width="100%",
                        margin_top="0.75rem",
                    ),
                ),
                width=rx.breakpoints(initial="100%", lg="40%"),
                padding_left=rx.breakpoints(initial="0", lg="2rem"),
                spacing="4",
            ),
            direction=rx.breakpoints(initial="column", lg="row"),
            align="start",
            gap=rx.breakpoints(initial="1rem", lg="2rem"),
            width="100%",
        ),
        spacing=rx.breakpoints(initial="3", sm="4"),
        width="100%",
        max_width="1280px",
        margin="0 auto",
        class_name="kv-detail-view",
    )


def _bag_item_row(item: CartItemDTO) -> rx.Component:
    return rx.hstack(
        rx.vstack(
            rx.text(item.name, size="2", weight="bold"),
            rx.text(f"{item.brand} · Size {item.size}", size="1", color="var(--gray-10)"),
            rx.text(item.subtotal_display, size="2", weight="bold", font_family="'JetBrains Mono', monospace"),
            spacing="0",
            min_width="0",
            flex="1 1 7rem",
        ),
        rx.hstack(
            rx.icon_button(
                rx.icon("minus", size=12),
                size="1",
                variant="outline",
                color_scheme="gray",
                cursor="pointer",
                on_click=lambda: CartState.decrement_bag_item(item.cart_key),
                aria_label="Decrease quantity",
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
                aria_label="Increase quantity",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=12),
                size="1",
                variant="ghost",
                color_scheme="red",
                cursor="pointer",
                on_click=lambda: CartState.remove_bag_item(item.cart_key),
                aria_label="Remove item",
            ),
            spacing="1",
            align="center",
            flex_shrink="0",
            class_name="kv-bag-quantity",
        ),
        justify="between",
        align="center",
        wrap="wrap",
        gap="0.5rem",
        width="100%",
        padding_y="0.75rem",
        border_bottom="1px solid var(--gray-a4)",
    )


def _bag_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.hstack(
                rx.dialog.title("Bag", margin="0"),
                rx.button(
                    rx.icon("arrow-left", size=14),
                    "Back",
                    variant="ghost",
                    color_scheme="gray",
                    size="1",
                    cursor="pointer",
                    on_click=lambda: CartState.set_bag_open(False),
                ),
                justify="between",
                align="center",
                width="100%",
                margin_bottom="0.75rem",
                class_name="kv-dialog-toolbar",
            ),
            rx.vstack(
                rx.cond(
                    CartState.cart_item_count == 0,
                    rx.center(
                        rx.vstack(
                            rx.icon("shopping-bag", size=28, color="var(--gray-8)"),
                            rx.text("There are no items in your bag.", size="2", color="var(--gray-10)"),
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
                rx.cond(
                    CartState.cart_item_count > 0,
                    rx.box(
                        rx.vstack(
                            rx.hstack(
                                rx.text("Choose Payment Method", size="2", weight="bold"),
                                rx.badge("Required · Demo", color_scheme="amber", variant="soft", size="1"),
                                justify="between",
                                align="center",
                                width="100%",
                                wrap="wrap",
                            ),
                            rx.grid(
                                rx.foreach(
                                    PAYMENT_METHODS,
                                    lambda method: rx.button(
                                        method,
                                        size="2",
                                        width="100%",
                                        cursor="pointer",
                                        variant=rx.cond(
                                            CartState.selected_payment_method == method,
                                            "solid",
                                            "outline",
                                        ),
                                        background=rx.cond(
                                            CartState.selected_payment_method == method,
                                            "#111214",
                                            "transparent",
                                        ),
                                        color=rx.cond(
                                            CartState.selected_payment_method == method,
                                            "#FFFFFF",
                                            "var(--gray-12)",
                                        ),
                                        on_click=lambda: CartState.set_selected_payment_method(method),
                                    ),
                                ),
                                columns="2",
                                spacing="2",
                                width="100%",
                                class_name="kv-payment-grid",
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
                ),
                rx.hstack(
                    rx.text("Total", size="3", weight="bold"),
                    rx.text(CartState.cart_total_display, size="5", weight="bold", font_family="'JetBrains Mono', monospace"),
                    justify="between",
                    align="center",
                    width="100%",
                    padding_top="0.25rem",
                ),
                rx.button(
                    CartState.checkout_button_label,
                    rx.icon("arrow-right", size=15),
                    on_click=CartState.checkout,
                    disabled=CartState.cannot_checkout,
                    class_name="kv-bag-checkout",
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
            class_name="kv-bag-dialog kv-phone-dialog",
        ),
        open=CartState.bag_open,
        on_open_change=CartState.set_bag_open,
    )


def _orders_modal() -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.hstack(
                rx.dialog.title("My Orders", margin="0"),
                rx.hstack(
                    rx.box(width="6px", height="6px", border_radius="999px", background="var(--green-9)"),
                    rx.text(rx.cond(CartState.sync_error == "", "Live", "Reconnecting"), size="1", color="var(--gray-10"),
                    spacing="2",
                    align="center",
                ),
                rx.icon_button(
                    rx.icon("x", size=18),
                    aria_label="Close orders",
                    variant="ghost",
                    color_scheme="gray",
                    on_click=lambda: CartState.set_orders_open(False),
                ),
                justify="between",
                align="center",
                width="100%",
                class_name="kv-dialog-toolbar",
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
                                    rx.text(f"{o.created_at} · {o.payment_method}", size="1", color="var(--gray-9)", font_family="'JetBrains Mono', monospace"),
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
            class_name="kv-phone-dialog",
        ),
        open=CartState.orders_open,
        on_open_change=CartState.set_orders_open,
    )


def _catalog_grid_view() -> rx.Component:
    return rx.vstack(
        rx.flex(
            rx.vstack(
                rx.heading(
                    rx.cond(CartState.selected_category == "All", "New & Featured", CartState.selected_category),
                    size=rx.breakpoints(initial="6", sm="7"),
                    weight="bold",
                    letter_spacing="-0.03em",
                ),
                spacing="0",
            ),
            rx.text(
                rx.cond(
                    CartState.filtered_products.length() == 1,
                    "1 sneaker",
                    f"{CartState.filtered_products.length()} sneakers",
                ),
                size="2",
                color="var(--gray-11)",
                padding="0.35rem 0.65rem",
                border_radius="999px",
                background="var(--gray-a3)",
            ),
            justify="between",
            align="center",
            wrap="wrap",
            gap="0.5rem",
            width="100%",
        ),
        rx.hstack(
            rx.text("Shop by Size:", size="2", weight="medium", color="var(--gray-10)"),
            rx.foreach(
                SIZE_FILTERS,
                lambda sz: rx.button(
                    sz,
                    size="1",
                    radius="full",
                    cursor="pointer",
                    variant=rx.cond(CartState.selected_size_filter == sz, "solid", "outline"),
                    background=rx.cond(CartState.selected_size_filter == sz, "#111214", "transparent"),
                    color=rx.cond(CartState.selected_size_filter == sz, "#FFFFFF", "var(--gray-11)"),
                    on_click=lambda: CartState.set_selected_size_filter(sz),
                ),
            ),
            spacing="2",
            align="center",
            wrap=rx.breakpoints(initial="nowrap", sm="wrap"),
            width="100%",
            class_name="kv-size-filters",
        ),
        rx.cond(
            CartState.filtered_products.length() == 0,
            rx.center(
                rx.vstack(
                    rx.icon("footprints", size=34, color="var(--gray-8)"),
                    rx.text("No sneakers match this filter.", size="3", weight="medium"),
                    rx.text("Try selecting another size or category.", size="2", color="var(--gray-9)"),
                    align="center",
                    spacing="1",
                ),
                padding="4.5rem 1.5rem",
                width="100%",
                border="1px dashed var(--gray-a5)",
                border_radius="12px",
            ),
            rx.grid(
                rx.foreach(CartState.filtered_products, _sneaker_card),
                columns=rx.breakpoints(initial="1", sm="2", lg="3", xl="4"),
                spacing=rx.breakpoints(initial="2", sm="5"),
                width="100%",
                class_name="kv-catalog-grid",
            ),
        ),
        spacing=rx.breakpoints(initial="3", sm="5"),
        width="100%",
    )


def storefront_page() -> rx.Component:
    return rx.vstack(
        _nike_header(),
        _bag_modal(),
        _orders_modal(),
        rx.box(
            rx.vstack(
                live_status(),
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
                rx.cond(
                    CartState.selected_product,
                    _nike_product_detail_view(),
                    _catalog_grid_view(),
                ),
                spacing="4",
                width="100%",
            ),
            width="100%",
            padding=rx.breakpoints(initial="1rem 0.75rem", sm="2rem"),
        ),
        width="100%",
        min_height="100vh",
        overflow_wrap="anywhere",
        background=_page_bg(),
        spacing="0",
    )
