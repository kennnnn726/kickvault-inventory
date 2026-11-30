import os
from dotenv import load_dotenv
import reflex as rx
from reflex.plugins.sitemap import SitemapPlugin

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/reflex_inventory",
)

config = rx.Config(
    app_name="inventory_app",
    db_url=DATABASE_URL,
    disable_plugins=[SitemapPlugin],
)
