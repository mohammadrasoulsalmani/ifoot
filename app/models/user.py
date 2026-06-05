import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, BigInteger, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    telegram_id = Column(BigInteger, unique=True, nullable=True, index=True)
    bale_id = Column(String(128), unique=True, nullable=True, index=True)
    username = Column(String(128), nullable=True)
    full_name = Column(String(256), nullable=True)
    display_name = Column(String(128), nullable=True)
    phone = Column(String(20), nullable=True)
    profile_completed = Column(Boolean, default=False)
    region = Column(String(10), default="IR", index=True)
    locale = Column(String(5), default="fa")
    referral_code = Column(String(16), unique=True, index=True)
    referred_by = Column(String(36), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    referrals = relationship("Referral", back_populates="referrer", foreign_keys="Referral.referrer_id")
    predictions = relationship("Prediction", back_populates="user")
    payments = relationship("Payment", back_populates="user")
    participants = relationship("StageParticipant", back_populates="user")
    payouts = relationship("Payout", back_populates="user")
    crypto_wallets = relationship("CryptoWallet", back_populates="user")
