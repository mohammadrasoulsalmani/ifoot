import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Numeric, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base
import enum


class StageStatus(str, enum.Enum):
    OPEN = "open"
    RUNNING = "running"
    CLOSED = "closed"
    FINISHED = "finished"


class Stage(Base):
    __tablename__ = "stages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(128), nullable=False)
    entry_fee = Column(Numeric(12, 2), nullable=False)
    prize_pool = Column(Numeric(12, 2), default=0)
    total_collected = Column(Numeric(12, 2), default=0)
    tournament_id = Column(String(36), ForeignKey("tournaments.id"), nullable=True)
    is_private = Column(Boolean, default=False)
    invite_code = Column(String(16), unique=True, nullable=True, index=True)
    region = Column(String(10), default="IR", index=True)
    name_en = Column(String(128), nullable=True)
    entry_fee_lamports = Column(String(32), nullable=True)
    solana_stage_seed = Column(String(32), nullable=True)
    pool_vault_pubkey = Column(String(64), nullable=True)
    platform_vault_pubkey = Column(String(64), nullable=True)
    on_chain_status = Column(String(20), nullable=True)
    ends_at = Column(DateTime, nullable=True)
    finalized_tx = Column(String(128), nullable=True)
    status = Column(String(20), default=StageStatus.OPEN)
    created_at = Column(DateTime, default=datetime.utcnow)

    tournament = relationship("Tournament", back_populates="stages")
    matches = relationship("Match", back_populates="stage")
    participants = relationship("StageParticipant", back_populates="stage")
    payouts = relationship("Payout", back_populates="stage")
