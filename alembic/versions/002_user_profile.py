"""Add user profile fields

Revision ID: 002
Revises: 001
"""

from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(128), nullable=True))
    op.add_column("users", sa.Column("phone", sa.String(20), nullable=True))
    op.add_column("users", sa.Column("profile_completed", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "profile_completed")
    op.drop_column("users", "phone")
    op.drop_column("users", "display_name")
