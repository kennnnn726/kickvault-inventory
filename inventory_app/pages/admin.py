import reflex as rx
from inventory_app.components import product_modal, stock_status_badge
from inventory_app.state.auth_state import AuthState
from inventory_app.components.live_status import live_status, session_check
from inventory_app.state.inventory_state import CategoryStatDTO, InventoryState, StatusTabDTO
from inventory_app.state.schemas import (
    OrderLogDTO,
    ProductDTO,
    SHOE_CATEGORIES,
    SizeOptionDTO,
)


def _surface_bg():
    return rx.color_mode_cond(light="#F8F9FB", dark="#141518")


def _canvas_bg():
    return rx.color_mode_cond(light="#ECEEF2", dark="#0B0C0E")


def _order_status_badge(status: str) -> rx.Component:
    return rx.match(
        status,
        ("Completed", rx.badge("Completed", color_scheme="green", variant="soft", radius="full", size="1")),
        ("Shipped", rx.badge("Shipped", color_scheme="blue", variant="soft", radius="full", size="1")),
        ("Processing", rx.badge("Processing", color_scheme="amber", variant="soft", radius="full", size="1")),
        ("Cancelled", rx.badge("Cancelled", color_scheme="red", variant="soft", radius="full", size="1")),
        rx.badge("Pending", color_scheme="gray", variant="soft", radius="full", size="1"),
    )


def _sidebar_item(icon_name: str, label: str, nav_key: str) -> rx.Component:
    is_active = InventoryState.active_nav == nav_key
    return rx.button(
        rx.icon(
            icon_name,
            size=16,
            color=rx.cond(is_active, "#C8EE44", "#8E9299"),
        ),
        rx.text(
            label,
            size="2",
            weight=rx.cond(is_active, "medium", "regular"),
            color=rx.cond(is_active, "#FFFFFF", "#A1A5AD"),
        ),
        variant="ghost",
        color_scheme="gray",
        aria_pressed=is_active,
        justify_content="flex-start",
        gap="0.75rem",
        width="100%",
        min_height="40px",
        padding="0.6rem 0.85rem",
        border_radius="8px",
        background=rx.cond(is_active, "#232529", "transparent"),
        cursor="pointer",
        _hover={"background": "#1C1E22"},
        on_click=lambda: InventoryState.set_active_nav(nav_key),
    )


def _sidebar() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.image(
                    src="/kickvault_logo.jpg",
                    height="42px",
                    width="42px",
                    object_fit="contain",
                    filter="invert(1)",
                    style={"mixBlendMode": "screen"},
                ),
                rx.text("KICKVAULT", size="4", weight="bold", color="#FFFFFF", letter_spacing="0.06em"),
                spacing="2",
                align="center",
                padding="0.5rem 0.5rem 1.25rem 0.25rem",
            ),
            rx.vstack(
                rx.text("DISCOVER", size="1", weight="medium", color="#5F6368", letter_spacing="0.08em", padding_left="0.75rem"),
                _sidebar_item("layout-dashboard", "Dashboard", "dashboard"),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.text("INVENTORY", size="1", weight="medium", color="#5F6368", letter_spacing="0.08em", padding_left="0.75rem", margin_top="0.75rem"),
                _sidebar_item("package", "Sneakers", "products"),
                _sidebar_item("shopping-bag", "Orders", "orders"),
                spacing="1",
                width="100%",
            ),
            rx.spacer(),
            rx.vstack(
                rx.box(width="100%", height="1px", background="#232529", margin_bottom="0.5rem"),
                rx.hstack(
                    rx.icon("log-out", size=16, color="#8E9299"),
                    rx.text("Logout", size="2", color="#A1A5AD"),
                    spacing="3",
                    align="center",
                    width="100%",
                    padding="0.6rem 0.85rem",
                    border_radius="8px",
                    cursor="pointer",
                    _hover={"background": "#1C1E22", "color": "#FFFFFF"},
                    on_click=AuthState.logout,
                ),
                width="100%",
            ),
            height="100%",
            width="100%",
            spacing="2",
        ),
        width="230px",
        min_width="230px",
        height="100vh",
        position="sticky",
        top="0",
        background="#111214",
        padding="1.25rem 1rem",
        display=rx.breakpoints(initial="none", md="block"),
    )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 1: DASHBOARD (Executive Overview + Alerts Only)
# ─────────────────────────────────────────────────────────────────────────────

def _kpi_card(title: str, value, tag_text: str, tag_color: str, tag_bg: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(title, size="2", color="var(--gray-10)", weight="medium"),
            rx.flex(
                rx.heading(
                    value,
                    size=rx.breakpoints(initial="5", sm="7"),
                    weight="bold",
                    letter_spacing="-0.03em",
                    font_family="'JetBrains Mono', monospace",
                    font_variant_numeric="tabular-nums",
                    class_name="kv-kpi-value",
                ),
                rx.box(
                    rx.text(tag_text, size="1", weight="medium", color=tag_color),
                    padding="0.15rem 0.5rem",
                    border_radius="999px",
                    background=tag_bg,
                ),
                direction=rx.breakpoints(initial="column", sm="row"),
                justify="between",
                align=rx.breakpoints(initial="start", sm="center"),
                gap="0.45rem",
                width="100%",
            ),
            spacing=rx.breakpoints(initial="2", sm="3"),
            justify="between",
            width="100%",
            height="100%",
        ),
        padding=rx.breakpoints(initial="0.75rem", sm="1.15rem 1.25rem"),
        border_radius="14px",
        background=_surface_bg(),
        border="1px solid var(--gray-a4)",
        width="100%",
    )


def _category_legend_row(stat: CategoryStatDTO) -> rx.Component:
    return rx.hstack(
        rx.hstack(
            rx.box(width="8px", height="8px", border_radius="999px", background=stat.color, flex_shrink="0"),
            rx.text(stat.name, size="1", color="var(--gray-11)", weight="medium"),
            rx.text(f"({stat.percent}%)", size="1", color="var(--gray-9)"),
            spacing="2",
            align="center",
        ),
        rx.text(stat.value_display, size="1", weight="medium", font_family="'JetBrains Mono', monospace"),
        justify="between",
        align="center",
        width="100%",
    )


def _restock_alert_row(product: ProductDTO) -> rx.Component:
    return rx.hstack(
        rx.hstack(
            rx.center(
                rx.icon("footprints", size=14, color="var(--gray-11)"),
                width="32px",
                height="32px",
                border_radius="8px",
                background="var(--gray-a3)",
                flex_shrink="0",
            ),
            rx.vstack(
                rx.text(product.name, size="2", weight="medium"),
                rx.text(f"{product.brand} · {product.category}", size="1", color="var(--gray-9)"),
                spacing="0",
            ),
            spacing="3",
            align="center",
        ),
        rx.hstack(
            rx.text(
                f"{product.stock_quantity} left",
                size="1",
                weight="bold",
                color=rx.cond(product.stock_quantity <= 0, "var(--red-11)", "var(--amber-11)"),
                font_family="'JetBrains Mono', monospace",
            ),
            rx.button(
                "Restock",
                size="1",
                variant="outline",
                color_scheme="gray",
                cursor="pointer",
                on_click=lambda: InventoryState.open_edit_modal(product.id),
            ),
            spacing="3",
            align="center",
        ),
        justify="between",
        align="center",
        width="100%",
        padding_y="0.6rem",
        border_bottom="1px solid var(--gray-a3)",
    )


def _recent_order_feed_row(order: OrderLogDTO) -> rx.Component:
    return rx.hstack(
        rx.hstack(
            rx.center(
                rx.icon("shopping-bag", size=14, color="#111111"),
                width="32px",
                height="32px",
                border_radius="999px",
                background=rx.cond(order.status == "Cancelled", "#FECACA", "#E2F88E"),
                flex_shrink="0",
            ),
            rx.vstack(
                rx.text(f"#{order.id} · {order.username}", size="2", weight="medium"),
                rx.text(order.summary, size="1", color="var(--gray-9)"),
                spacing="0",
            ),
            spacing="3",
            align="center",
        ),
        rx.vstack(
            rx.text(
                order.total_display,
                size="2",
                weight="bold",
                font_family="'JetBrains Mono', monospace",
                text_decoration=rx.cond(order.status == "Cancelled", "line-through", "none"),
            ),
            _order_status_badge(order.status),
            spacing="1",
            align="end",
        ),
        justify="between",
        align="center",
        width="100%",
        padding_y="0.6rem",
        border_bottom="1px solid var(--gray-a3)",
    )


def _dashboard_view() -> rx.Component:
    return rx.vstack(
        # 4 Executive KPI Cards
        rx.grid(
            _kpi_card("Total Revenue", InventoryState.total_revenue_display, "Net Sales", "#3F6212", "#ECFCCB"),
            _kpi_card("Active Models", InventoryState.total_active_skus, "Sneakers", "#1E40AF", "#DBEAFE"),
            _kpi_card("Pairs in Stock", InventoryState.available_stock_total, "Available", "#0F766E", "#CCFBF1"),
            _kpi_card("Pending Orders", InventoryState.pending_orders_count, "To Fulfill", "#92400E", "#FEF3C7"),
            columns=rx.breakpoints(initial="2", lg="4"),
            spacing=rx.breakpoints(initial="2", sm="4"),
            width="100%",
            class_name="kv-dashboard-kpis",
        ),
        # Analytics Charts Row
        rx.grid(
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.text("Inventory Value by Category", size="3", weight="bold"),
                        rx.text(
                            InventoryState.total_inventory_value_display,
                            size="3",
                            weight="bold",
                            font_family="'JetBrains Mono', monospace",
                            white_space="nowrap",
                        ),
                        justify="between",
                        align="center",
                        flex_wrap="wrap",
                        width="100%",
                    ),
                    rx.cond(
                        InventoryState.category_stats.length() == 0,
                        rx.center(
                            rx.text("Add sneakers to view category distribution.", size="2", color="var(--gray-9)"),
                            height="160px",
                            width="100%",
                        ),
                        rx.flex(
                            rx.box(
                                rx.recharts.pie_chart(
                                    rx.recharts.pie(
                                        data=InventoryState.category_chart_data,
                                        data_key="value",
                                        name_key="name",
                                        inner_radius=40,
                                        outer_radius=65,
                                        padding_angle=2,
                                        stroke="none",
                                    ),
                                    rx.recharts.tooltip(),
                                    width=150,
                                    height=150,
                                ),
                                flex_shrink="0",
                            ),
                            rx.vstack(
                                rx.foreach(InventoryState.category_stats, _category_legend_row),
                                spacing="2",
                                width="100%",
                            ),
                            gap="1rem",
                            direction=rx.breakpoints(initial="column", sm="row"),
                            align="center",
                            width="100%",
                        ),
                    ),
                    spacing="3",
                    width="100%",
                ),
                padding="1.35rem",
                border_radius="14px",
                background=_surface_bg(),
                border="1px solid var(--gray-a4)",
                width="100%",
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.text("Order Revenue Trend", size="3", weight="bold"),
                        rx.hstack(
                            rx.box(width="6px", height="6px", border_radius="999px", background="#84CC16"),
                            rx.text(rx.cond(InventoryState.sync_error == "", "Live", "Reconnecting"), size="1", color="var(--gray-10"),
                            spacing="2",
                            align="center",
                            padding="0.15rem 0.55rem",
                            border_radius="999px",
                            border="1px solid var(--gray-a4)",
                        ),
                        justify="between",
                        align="center",
                        width="100%",
                    ),
                    rx.cond(
                        InventoryState.order_chart_data.length() == 0,
                        rx.center(
                            rx.text("Completed customer orders will plot here.", size="2", color="var(--gray-9)"),
                            height="160px",
                            width="100%",
                        ),
                        rx.recharts.area_chart(
                            rx.recharts.area(
                                data_key="amount",
                                stroke="#84CC16",
                                fill="#C8EE44",
                                fill_opacity=0.35,
                                type_="monotone",
                            ),
                            rx.recharts.x_axis(data_key="name", hide=True),
                            rx.recharts.y_axis(hide=True),
                            rx.recharts.tooltip(),
                            data=InventoryState.order_chart_data,
                            width="100%",
                            height=160,
                        ),
                    ),
                    spacing="3",
                    width="100%",
                ),
                padding="1.35rem",
                border_radius="14px",
                background=_surface_bg(),
                border="1px solid var(--gray-a4)",
                width="100%",
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        # Actionable Alerts Row (Restock Needed + Latest 5 Orders)
        rx.grid(
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.text("Restock Needed", size="3", weight="bold"),
                        rx.text(f"{InventoryState.restock_needed_products.length()} alerts", size="1", color="var(--gray-9)"),
                        justify="between",
                        align="center",
                        width="100%",
                    ),
                    rx.cond(
                        InventoryState.restock_needed_products.length() == 0,
                        rx.center(
                            rx.text("All active sneakers are sufficiently stocked.", size="2", color="var(--gray-9)"),
                            padding="2.5rem 1rem",
                            width="100%",
                        ),
                        rx.vstack(
                            rx.foreach(InventoryState.restock_needed_products, _restock_alert_row),
                            spacing="0",
                            width="100%",
                        ),
                    ),
                    spacing="3",
                    width="100%",
                ),
                padding="1.35rem",
                border_radius="14px",
                background=_surface_bg(),
                border="1px solid var(--gray-a4)",
                width="100%",
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.text("Recent Orders", size="3", weight="bold"),
                        rx.button(
                            "View all",
                            rx.icon("arrow-right", size=13),
                            size="1",
                            variant="ghost",
                            color_scheme="gray",
                            cursor="pointer",
                            on_click=lambda: InventoryState.set_active_nav("orders"),
                        ),
                        justify="between",
                        align="center",
                        width="100%",
                    ),
                    rx.cond(
                        InventoryState.recent_five_orders.length() == 0,
                        rx.center(
                            rx.text("No customer orders yet.", size="2", color="var(--gray-9)"),
                            padding="2.5rem 1rem",
                            width="100%",
                        ),
                        rx.vstack(
                            rx.foreach(InventoryState.recent_five_orders, _recent_order_feed_row),
                            spacing="0",
                            width="100%",
                        ),
                    ),
                    spacing="3",
                    width="100%",
                ),
                padding="1.35rem",
                border_radius="14px",
                background=_surface_bg(),
                border="1px solid var(--gray-a4)",
                width="100%",
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2: SNEAKERS (Full-Width Catalog & Per-Size Matrix)
# ─────────────────────────────────────────────────────────────────────────────

def _size_stock_chip(opt: SizeOptionDTO) -> rx.Component:
    return rx.box(
        rx.text(
            f"{opt.size.replace('US ', '')}: {opt.qty}",
            size="1",
            weight="medium",
            font_family="'JetBrains Mono', monospace",
            color=rx.cond(opt.available, "var(--gray-12)", "var(--red-10)"),
        ),
        padding="0.1rem 0.45rem",
        border_radius="6px",
        background=rx.cond(opt.available, "var(--gray-a3)", "var(--red-a2)"),
        border=rx.cond(opt.available, "1px solid var(--gray-a4)", "1px solid var(--red-a4)"),
    )


def _table_value(label: str, child: rx.Component, *, full_width: bool = False) -> rx.Component:
    return rx.table.cell(
        child,
        role="cell",
        class_name="kv-table-full" if full_width else "",
        custom_attrs={"data-label": label},
    )


def _sneaker_table_row(product: ProductDTO) -> rx.Component:
    return rx.table.row(
        _table_value(
            "",
            rx.hstack(
                rx.cond(
                    product.image_url != "",
                    rx.image(
                        src=product.image_url,
                        width="42px",
                        height="42px",
                        object_fit="cover",
                        border_radius="8px",
                    ),
                    rx.center(
                        rx.icon("footprints", size=16, color="var(--gray-9)"),
                        width="42px",
                        height="42px",
                        border_radius="8px",
                        background="var(--gray-a3)",
                        flex_shrink="0",
                    ),
                ),
                rx.vstack(
                    rx.hstack(
                        rx.text(product.name, weight="medium", size="2"),
                        rx.cond(
                            product.is_archived,
                            rx.badge("Archived", color_scheme="gray", variant="outline", size="1"),
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.text(f"{product.brand} · {product.category}", size="1", color="var(--gray-9)"),
                    spacing="0",
                ),
                spacing="3",
                align="center",
            ),
            full_width=True,
        ),
        _table_value("Price", rx.text(product.price_display, size="2", weight="medium", font_family="'JetBrains Mono', monospace")),
        _table_value(
            "US size stock",
            rx.flex(
                rx.foreach(product.sizes, _size_stock_chip),
                wrap="wrap",
                gap="4px",
                max_width="260px",
            ),
            full_width=True,
        ),
        _table_value("Status", stock_status_badge(product.effective_status)),
        _table_value(
            "Stock tag",
            rx.select(
                ["auto", "normal", "low_stock", "overstock"],
                value=product.stock_tag,
                on_change=lambda val: InventoryState.update_stock_tag(product.id, val),
                size="1",
                custom_attrs={"aria-label": "Stock tag"},
            ),
        ),
        _table_value(
            "",
            rx.hstack(
                rx.button(
                    "Edit",
                    size="1",
                    variant="outline",
                    color_scheme="gray",
                    cursor="pointer",
                    on_click=lambda: InventoryState.open_edit_modal(product.id),
                ),
                rx.button(
                    rx.cond(product.is_archived, "Restore", "Archive"),
                    size="1",
                    variant="ghost",
                    cursor="pointer",
                    color_scheme=rx.cond(product.is_archived, "green", "red"),
                    on_click=lambda: InventoryState.set_product_archived(product.id, ~product.is_archived),
                ),
                spacing="2",
                wrap="wrap",
            ),
            full_width=True,
        ),
        role="row",
        align="center",
    )


def _sneakers_view() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.flex(
                # Category Filter Pills
                rx.hstack(
                    rx.foreach(
                        SHOE_CATEGORIES,
                        lambda cat: rx.button(
                            cat,
                            size="1",
                            radius="full",
                            cursor="pointer",
                            variant=rx.cond(InventoryState.selected_category_filter == cat, "solid", "outline"),
                            background=rx.cond(InventoryState.selected_category_filter == cat, "#111214", "transparent"),
                            color=rx.cond(InventoryState.selected_category_filter == cat, "#FFFFFF", "var(--gray-11)"),
                            on_click=lambda: InventoryState.set_selected_category_filter(cat),
                        ),
                    ),
                    spacing="2",
                    wrap="wrap",
                ),
                # Right Actions
                rx.hstack(
                    rx.hstack(
                        rx.switch(
                            checked=InventoryState.show_archived,
                            on_change=InventoryState.toggle_show_archived,
                            size="1",
                        ),
                        rx.text("Show Archived", size="1", color="var(--gray-10)"),
                        align="center",
                        spacing="2",
                    ),
                    rx.button(
                        rx.icon("refresh-cw", size=13),
                        "Sync",
                        variant="outline",
                        color_scheme="gray",
                        size="1",
                        cursor="pointer",
                        on_click=InventoryState.manual_refresh,
                    ),
                    rx.button(
                        rx.icon("plus", size=13),
                        "Add Sneaker",
                        background="#111214",
                        color="#FFFFFF",
                        size="1",
                        cursor="pointer",
                        _hover={"background": "#2A2D32"},
                        on_click=InventoryState.open_add_modal,
                    ),
                    spacing="3",
                    align="center",
                    wrap="wrap",
                ),
                justify="between",
                align="center",
                direction=rx.breakpoints(initial="column", lg="row"),
                gap="0.75rem",
                width="100%",
            ),
            rx.cond(
                InventoryState.visible_products.length() == 0,
                rx.center(
                    rx.vstack(
                        rx.icon("footprints", size=28, color="var(--gray-8)"),
                        rx.text("No sneakers match this filter.", size="2", color="var(--gray-9)"),
                        align="center",
                        spacing="2",
                    ),
                    padding="3.5rem 1rem",
                    width="100%",
                    border="1px dashed var(--gray-a5)",
                    border_radius="10px",
                ),
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Sneaker"),
                            rx.table.column_header_cell("Price"),
                            rx.table.column_header_cell("US Size Matrix (7–12)"),
                            rx.table.column_header_cell("Status"),
                            rx.table.column_header_cell("Tag Mode"),
                            rx.table.column_header_cell("Actions"),
                        )
                    ),
                    rx.table.body(
                        rx.foreach(InventoryState.visible_products, _sneaker_table_row)
                    ),
                    variant="ghost",
                    width="100%",
                    class_name="scroll-table kv-mobile-table",
                    tab_index=0,
                    aria_label="Inventory table",
                ),
            ),
            spacing="4",
            width="100%",
        ),
        padding=rx.breakpoints(initial="0.75rem", sm="1.35rem"),
        border_radius="14px",
        background=_surface_bg(),
        border="1px solid var(--gray-a4)",
        width="100%",
    )


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3: ORDERS (Full-Width Fulfillment Workspace + CSV Export)
# ─────────────────────────────────────────────────────────────────────────────

def _order_status_tab(tab: StatusTabDTO) -> rx.Component:
    is_active = InventoryState.selected_order_status == tab.label
    return rx.button(
        rx.hstack(
            rx.text(tab.label, size="1", weight="medium"),
            rx.text(f"({tab.count})", size="1", opacity="0.75", font_family="'JetBrains Mono', monospace"),
            spacing="1",
            align="center",
        ),
        size="1",
        radius="full",
        cursor="pointer",
        variant=rx.cond(is_active, "solid", "outline"),
        background=rx.cond(is_active, "#111214", "transparent"),
        color=rx.cond(is_active, "#FFFFFF", "var(--gray-11)"),
        on_click=lambda: InventoryState.set_selected_order_status(tab.label),
    )


def _order_table_row(order: OrderLogDTO) -> rx.Component:
    return rx.table.row(
        _table_value("Order", rx.text(f"#{order.id}", size="2", weight="medium", font_family="'JetBrains Mono', monospace")),
        _table_value("Customer", rx.text(order.username, size="2", weight="medium")),
        _table_value("Sneakers & sizes", rx.text(order.summary, size="2", color="var(--gray-11)"), full_width=True),
        _table_value(
            "Total",
            rx.text(
                order.total_display,
                size="2",
                weight="bold",
                text_decoration=rx.cond(order.status == "Cancelled", "line-through", "none"),
                color=rx.cond(order.status == "Cancelled", "var(--gray-9)", "var(--gray-12)"),
                font_family="'JetBrains Mono', monospace",
            )
        ),
        _table_value("Payment", rx.badge(order.payment_method, variant="outline", color_scheme="gray", size="1")),
        _table_value("Status", _order_status_badge(order.status)),
        _table_value(
            "Update status",
            rx.select(
                ["Pending", "Processing", "Shipped", "Completed", "Cancelled"],
                value=order.status,
                on_change=lambda val: InventoryState.update_order_status(order.id, val),
                size="1",
                custom_attrs={"aria-label": "Update order status"},
            ),
        ),
        _table_value("Placed", rx.text(order.created_at, size="1", color="var(--gray-9)", font_family="'JetBrains Mono', monospace"), full_width=True),
        role="row",
        align="center",
    )


def _orders_view() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.flex(
                rx.hstack(
                    rx.foreach(InventoryState.order_status_tabs, _order_status_tab),
                    spacing="2",
                    wrap="wrap",
                ),
                rx.hstack(
                    rx.button(
                        rx.icon("download", size=13),
                        "Export CSV",
                        variant="outline",
                        color_scheme="gray",
                        size="1",
                        cursor="pointer",
                        on_click=InventoryState.export_orders_csv,
                    ),
                    spacing="2",
                ),
                justify="between",
                align="center",
                direction=rx.breakpoints(initial="column", lg="row"),
                gap="0.75rem",
                width="100%",
            ),
            rx.cond(
                InventoryState.filtered_orders.length() == 0,
                rx.center(
                    rx.vstack(
                        rx.icon("receipt", size=28, color="var(--gray-8)"),
                        rx.text("No orders in this status.", size="2", color="var(--gray-9)"),
                        align="center",
                        spacing="2",
                    ),
                    padding="3.5rem 1rem",
                    width="100%",
                    border="1px dashed var(--gray-a5)",
                    border_radius="10px",
                ),
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Order"),
                            rx.table.column_header_cell("Customer"),
                            rx.table.column_header_cell("Sneakers & US Sizes"),
                            rx.table.column_header_cell("Total"),
                            rx.table.column_header_cell("Payment"),
                            rx.table.column_header_cell("Status"),
                            rx.table.column_header_cell("Update Status"),
                            rx.table.column_header_cell("Timestamp"),
                        )
                    ),
                    rx.table.body(
                        rx.foreach(InventoryState.filtered_orders, _order_table_row)
                    ),
                    variant="ghost",
                    width="100%",
                    class_name="scroll-table kv-mobile-table",
                    tab_index=0,
                    aria_label="Orders table",
                ),
            ),
            spacing="4",
            width="100%",
        ),
        padding=rx.breakpoints(initial="0.75rem", sm="1.35rem"),
        border_radius="14px",
        background=_surface_bg(),
        border="1px solid var(--gray-a4)",
        width="100%",
    )


def _admin_workspace() -> rx.Component:
    return rx.hstack(
        _sidebar(),
        product_modal(),
        rx.box(
            rx.vstack(
                rx.grid(
                    _sidebar_item("layout-dashboard", "Dashboard", "dashboard"),
                    _sidebar_item("package", "Sneakers", "products"),
                    _sidebar_item("shopping-bag", "Orders", "orders"),
                    rx.icon_button(rx.icon("log-out", size=16), on_click=AuthState.logout, aria_label="Sign out"),
                    display=rx.breakpoints(initial="grid", md="none"),
                    grid_template_columns="repeat(3, minmax(0, 1fr)) auto",
                    gap="0.25rem",
                    align="center",
                    background="#111214",
                    border_radius="10px",
                    padding="0.5rem",
                    width="100%",
                    class_name="mobile-admin-nav",
                ),
                live_status(),
                # Shared Top Header
                rx.flex(
                    rx.heading(
                        rx.match(
                            InventoryState.active_nav,
                            ("products", "Sneakers"),
                            ("orders", "Orders"),
                            "Dashboard",
                        ),
                        size="6",
                        weight="bold",
                        letter_spacing="-0.03em",
                    ),
                    rx.hstack(
                        rx.input(
                            rx.input.slot(rx.icon("search", size=14, color="var(--gray-9)")),
                            placeholder="Search...",
                            value=InventoryState.admin_search,
                            on_change=InventoryState.set_admin_search,
                            debounce_timeout=250,
                            size="2",
                            radius="full",
                            width=rx.breakpoints(initial="100%", sm="250px"),
                            min_width="0",
                            class_name="kv-admin-search",
                        ),
                        rx.color_mode.button(size="2", variant="ghost", color_scheme="gray", cursor="pointer"),
                        rx.hstack(
                            rx.avatar(fallback="KM", size="2", radius="full", background="#C8EE44", color="#111111"),
                            rx.vstack(
                                rx.text("Kent Marquez", size="2", weight="bold", line_height="1.2"),
                                rx.text("Admin", size="1", color="var(--gray-9)", line_height="1.2"),
                                spacing="0",
                                display=rx.breakpoints(initial="none", md="flex"),
                            ),
                            spacing="2",
                            align="center",
                            flex_shrink="0",
                        ),
                        spacing="2",
                        align="center",
                        width=rx.breakpoints(initial="100%", sm="auto"),
                    ),
                    justify="between",
                    align=rx.breakpoints(initial="start", lg="center"),
                    direction=rx.breakpoints(initial="column", lg="row"),
                    gap=rx.breakpoints(initial="0.5rem", sm="1rem"),
                    width="100%",
                ),
                # Tab-Specific Content (Zero Redundancy)
                rx.match(
                    InventoryState.active_nav,
                    ("products", _sneakers_view()),
                    ("orders", _orders_view()),
                    _dashboard_view(),
                ),
                spacing="5",
                width="100%",
            ),
            flex="1",
            min_height="100vh",
            background=_canvas_bg(),
            padding=rx.breakpoints(initial="0.75rem", sm="1.5rem"),
            min_width="0",
        ),
        width="100%",
        spacing="0",
        align="start",
        class_name="admin-workspace",
    )


def admin_page() -> rx.Component:
    return rx.cond(AuthState.current_role == "admin", _admin_workspace(), session_check())
