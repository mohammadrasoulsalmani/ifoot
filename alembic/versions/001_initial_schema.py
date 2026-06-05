"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-06-05
"""

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("telegram_id", sa.BigInteger(), unique=True, nullable=True),
        sa.Column("bale_id", sa.String(128), unique=True, nullable=True),
        sa.Column("username", sa.String(128), nullable=True),
        sa.Column("full_name", sa.String(256), nullable=True),
        sa.Column("referral_code", sa.String(16), unique=True),
        sa.Column("referred_by", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"])
    op.create_index("ix_users_bale_id", "users", ["bale_id"])
    op.create_index("ix_users_referral_code", "users", ["referral_code"])

    op.create_table(
        "tournaments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("slug", sa.String(128), unique=True, nullable=False),
        sa.Column("league", sa.String(128), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_tournaments_slug", "tournaments", ["slug"])

    op.create_table(
        "stages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("tournament_id", sa.String(36), sa.ForeignKey("tournaments.id"), nullable=True),
        sa.Column("entry_fee", sa.Numeric(12, 2), nullable=False),
        sa.Column("prize_pool", sa.Numeric(12, 2), nullable=True),
        sa.Column("total_collected", sa.Numeric(12, 2), nullable=True),
        sa.Column("is_private", sa.Boolean(), nullable=True),
        sa.Column("invite_code", sa.String(16), unique=True, nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_stages_invite_code", "stages", ["invite_code"])

    op.create_table(
        "matches",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("stages.id"), nullable=False),
        sa.Column("team_a", sa.String(128), nullable=False),
        sa.Column("team_b", sa.String(128), nullable=False),
        sa.Column("match_time", sa.DateTime(), nullable=False),
        sa.Column("result_team_a", sa.Integer(), nullable=True),
        sa.Column("result_team_b", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "predictions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("match_id", sa.String(36), sa.ForeignKey("matches.id"), nullable=False),
        sa.Column("predicted_team_a", sa.Integer(), nullable=False),
        sa.Column("predicted_team_b", sa.Integer(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "payments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("stages.id"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(50), nullable=False),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("gateway", sa.String(50), nullable=True),
        sa.Column("transaction_id", sa.String(128), unique=True, nullable=True),
        sa.Column("gateway_url", sa.String(512), nullable=True),
        sa.Column("receipt_note", sa.String(256), nullable=True),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_payments_transaction_id", "payments", ["transaction_id"])

    op.create_table(
        "stage_participants",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("stages.id"), nullable=False),
        sa.Column("paid", sa.Boolean(), nullable=True),
        sa.Column("total_points", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "referrals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("referrer_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("referred_user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("commission_amount", sa.Numeric(12, 2), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )

    op.create_table(
        "payouts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("stages.id"), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("payouts")
    op.drop_table("referrals")
    op.drop_table("stage_participants")
    op.drop_table("payments")
    op.drop_table("predictions")
    op.drop_table("matches")
    op.drop_table("stages")
    op.drop_table("tournaments")
    op.drop_table("users")
