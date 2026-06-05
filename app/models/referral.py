import uuid
from datetime import datetime
from sqlalchemy import Column, String, Numeric, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base


class Referral(Base):
    __tablename__ = "referrals"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    referrer_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    referred_user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    commission_amount = Column(Numeric(12, 2), default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    referrer = relationship("User", back_populates="referrals", foreign_keys=[referrer_id])
    referred_user = relationship("User", foreign_keys=[referred_user_id])
