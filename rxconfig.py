import os

import reflex as rx
from dotenv import load_dotenv
from reflex.plugins import RadixThemesPlugin
from reflex.plugins.sitemap import SitemapPlugin

load_dotenv()

config = rx.Config(
    app_name="inventory_app",
    db_url=os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres@localhost:5432/kickvault"),
    plugins=[
        RadixThemesPlugin(theme=rx.theme(appearance="light", accent_color="gray", gray_color="slate", radius="medium")),
    ],
    disable_plugins=[SitemapPlugin],
)
