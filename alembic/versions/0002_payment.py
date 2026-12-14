"""Retain storefront payment preferences on each order."""
from alembic import op

revision = "0002_payment"
down_revision = "0001_kickvault"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE orders ADD COLUMN IF NOT EXISTS payment_method VARCHAR
        NOT NULL DEFAULT 'Cash on Delivery'
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN payment_method")
