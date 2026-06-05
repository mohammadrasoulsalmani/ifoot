"""Dual-region architecture: IR (internal) vs GLOBAL (Solana)."""

Revision ID: 003
Revises: 002
"""

from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("region", sa.String(10), server_default="IR"))
    op.add_column("users", sa.Column("locale", sa.String(5), server_default="fa"))
    op.create_index("ix_users_region", "users", ["region"])

    op.add_column("tournaments", sa.Column("region", sa.String(10), server_default="IR"))
    op.add_column("tournaments", sa.Column("name_en", sa.String(256), nullable=True))
    op.create_index("ix_tournaments_region", "tournaments", ["region"])

    op.add_column("stages", sa.Column("region", sa.String(10), server_default="IR"))
    op.add_column("stages", sa.Column("name_en", sa.String(128), nullable=True))
    op.add_column("stages", sa.Column("entry_fee_lamports", sa.String(32), nullable=True))
    op.add_column("stages", sa.Column("solana_stage_seed", sa.String(32), nullable=True))
    op.add_column("stages", sa.Column("pool_vault_pubkey", sa.String(64), nullable=True))
    op.add_column("stages", sa.Column("platform_vault_pubkey", sa.String(64), nullable=True))
    op.add_column("stages", sa.Column("on_chain_status", sa.String(20), nullable=True))
    op.add_column("stages", sa.Column("ends_at", sa.DateTime(), nullable=True))
    op.add_column("stages", sa.Column("finalized_tx", sa.String(128), nullable=True))
    op.create_index("ix_stages_region", "stages", ["region"])

    op.create_table(
        "crypto_wallets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("chain", sa.String(20), nullable=True),
        sa.Column("pubkey", sa.String(64), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=True),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("user_id", "chain", name="uq_user_chain"),
    )
    op.create_index("ix_crypto_wallets_user_id", "crypto_wallets", ["user_id"])
    op.create_index("ix_crypto_wallets_pubkey", "crypto_wallets", ["pubkey"])

    op.create_table(
        "crypto_entries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("stages.id"), nullable=False),
        sa.Column("tx_signature", sa.String(128), unique=True, nullable=False),
        sa.Column("amount_lamports", sa.String(32), nullable=False),
        sa.Column("platform_fee_lamports", sa.String(32), nullable=False),
        sa.Column("pool_lamports", sa.String(32), nullable=False),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_crypto_entries_tx", "crypto_entries", ["tx_signature"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("actor_id", sa.String(64), nullable=False),
        sa.Column("actor_type", sa.String(20), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(32), nullable=True),
        sa.Column("resource_id", sa.String(64), nullable=True),
        sa.Column("region", sa.String(10), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("crypto_entries")
    op.drop_table("crypto_wallets")
    for col in ["finalized_tx", "ends_at", "on_chain_status", "platform_vault_pubkey",
                "pool_vault_pubkey", "solana_stage_seed", "entry_fee_lamports", "name_en", "region"]:
        op.drop_column("stages", col)
    op.drop_column("tournaments", "name_en")
    op.drop_column("tournaments", "region")
    op.drop_column("users", "locale")
    op.drop_column("users", "region")
