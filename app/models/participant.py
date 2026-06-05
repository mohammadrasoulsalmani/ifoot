import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.models.base import Base


class StageParticipant(Base):
    __tablename__ = "stage_participants"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    stage_id = Column(String(36), ForeignKey("stages.id"), nullable=False)
    paid = Column(Boolean, default=False)
    total_points = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="participants")
    stage = relationship("Stage", back_populates="participants")
