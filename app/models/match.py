import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.models.base import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    stage_id = Column(String(36), ForeignKey("stages.id"), nullable=False)
    team_a = Column(String(128), nullable=False)
    team_b = Column(String(128), nullable=False)
    match_time = Column(DateTime, nullable=False)
    result_team_a = Column(Integer, nullable=True)
    result_team_b = Column(Integer, nullable=True)
    status = Column(String(20), default="upcoming")
    created_at = Column(DateTime, default=datetime.utcnow)

    stage = relationship("Stage", back_populates="matches")
    predictions = relationship("Prediction", back_populates="match")
