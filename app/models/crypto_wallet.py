import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.models.base import Base


class CryptoWallet(Base):
    __tablename__ = "crypto_wallets"
    __table_args__ = (UniqueConstraint("user_id", "chain", name="uq_user_chain"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    chain = Column(String(20), default="solana")
    pubkey = Column(String(64), nullable=False, index=True)
    verified = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="crypto_wallets")


class CryptoEntry(Base):
    """On-chain stage entry recorded from Solana transaction."""

    __tablename__ = "crypto_entries"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    stage_id = Column(String(36), ForeignKey("stages.id"), nullable=False)
    tx_signature = Column(String(128), unique=True, nullable=False, index=True)
    amount_lamports = Column(String(32), nullable=False)
    platform_fee_lamports = Column(String(32), nullable=False)
    pool_lamports = Column(String(32), nullable=False)
    status = Column(String(20), default="confirmed")
    created_at = Column(DateTime, default=datetime.utcnow)
