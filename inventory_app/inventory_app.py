import reflex as rx
from reflex.config import get_config
from starlette.applications import Starlette
from starlette.routing import Route

from inventory_app.operations import configure_logging, readiness
from inventory_app.services.changes import changes
from inventory_app.state.auth_state import AuthState
from inventory_app.state.inventory_state import InventoryState
from inventory_app.state.cart_state import CartState
from inventory_app.pages import admin_page, login_page, storefront_page

configure_logging()
health_path = get_config().prepend_backend_path("/ready")

app = rx.App(
    api_transformer=Starlette(routes=[Route(health_path, readiness)]),
    stylesheets=[
        "/kickvault.css",
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap",
    ],
    style={
        "font_family": "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
        "letter_spacing": "-0.011em",
    },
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
app.add_page(
    storefront_page,
    route="/",
    title="KICKVAULT · Sneaker Store",
    on_load=CartState.load_storefront,
)

app.add_page(storefront_page, route="/store", on_load=rx.redirect("/"))

app.register_lifespan_task(changes.listen)
