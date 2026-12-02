import reflex as rx
from inventory_app.seed import init_db
from inventory_app.state.auth_state import AuthState
from inventory_app.state.inventory_state import InventoryState
from inventory_app.state.cart_state import CartState
from inventory_app.pages import admin_page, login_page, storefront_page

init_db()

app = rx.App(
    theme=rx.theme(
        appearance="light",
        accent_color="gray",
        gray_color="slate",
        radius="medium",
    ),
    stylesheets=[
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap",
    ],
    style={
        "font_family": "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
        "letter_spacing": "-0.011em",
    },
)

app.add_page(
    storefront_page,
    route="/",
    title="KICKVAULT · Official Sneaker Store",
    on_load=CartState.load_storefront,
)
app.add_page(
    login_page,
    route="/login",
    title="Sign In · KICKVAULT",
    on_load=AuthState.redirect_if_authenticated,
)
app.add_page(
    admin_page,
    route="/admin",
    title="Admin · KICKVAULT",
    on_load=InventoryState.load_admin_dashboard,
)
