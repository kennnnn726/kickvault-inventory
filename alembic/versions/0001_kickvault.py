"""Adopt the original KickVault schema and enable committed change notifications."""
from alembic import op
from sqlmodel import SQLModel

from inventory_app import models  # noqa: F401 - registers table metadata

revision = "0001_kickvault"
down_revision = None
branch_labels = None
depends_on = None

TABLES = ("products", "orders", "order_items", "users")


def upgrade() -> None:
    # Existing installations created their original tables through SQLModel at import.
    SQLModel.metadata.create_all(bind=op.get_bind())
    op.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS checkout_key VARCHAR")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_orders_checkout_key ON orders (checkout_key)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_orders_user_created ON orders (user_id, created_at)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_order_items_order_id ON order_items (order_id)")
    op.execute("""
        CREATE FUNCTION kickvault_notify_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            PERFORM pg_notify('kickvault_changes', '');
            RETURN NULL;
        END;
        $$;
    """)
    for table in TABLES:
        op.execute(f"""
            CREATE TRIGGER kickvault_change AFTER INSERT OR UPDATE OR DELETE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION kickvault_notify_change()
        """)


def downgrade() -> None:
    # Leave the original data and tables intact.
    for table in TABLES:
        op.execute(f"DROP TRIGGER kickvault_change ON {table}")
    op.execute("DROP FUNCTION kickvault_notify_change()")
    op.execute("DROP INDEX ix_order_items_order_id")
    op.execute("DROP INDEX ix_orders_user_created")
    op.execute("DROP INDEX ix_orders_checkout_key")
    op.execute("ALTER TABLE orders DROP COLUMN checkout_key")
    op.drop_table("login_limits")
