import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.orm import relationship
from app.models.base import Base


class Tournament(Base):
    __tablename__ = "tournaments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(256), nullable=False)
    slug = Column(String(128), unique=True, nullable=False, index=True)
    league = Column(String(128), nullable=True)
    description = Column(Text, nullable=True)
    status = Column(String(20), default="active")
    region = Column(String(10), default="IR", index=True)
    name_en = Column(String(256), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    stages = relationship("Stage", back_populates="tournament")
