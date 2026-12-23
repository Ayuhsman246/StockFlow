"""Add indexes for date and movement type reporting."""
from alembic import op

revision = "0002_report_indexes"
down_revision = "0001_stockflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_transactions_created_at", "inventory_transactions", ["created_at"])
    op.create_index("ix_transactions_type_created_at", "inventory_transactions",
                    ["transaction_type", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_transactions_type_created_at", table_name="inventory_transactions")
    op.drop_index("ix_transactions_created_at", table_name="inventory_transactions")
