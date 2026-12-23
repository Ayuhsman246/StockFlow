"""Add roles and token revocation to users."""
from alembic import op
import sqlalchemy as sa

revision = "0003_user_roles"
down_revision = "0002_report_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("role", sa.String(10), nullable=False, server_default="staff"))
    op.add_column("users", sa.Column("token_version", sa.Integer(), nullable=False, server_default=sa.text("0")))
    op.create_check_constraint("ck_users_role", "users", "role IN ('admin', 'staff')")
    op.create_check_constraint("ck_users_token_version", "users", "token_version >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_users_token_version", "users", type_="check")
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.drop_column("users", "token_version")
    op.drop_column("users", "role")
