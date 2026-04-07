from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    website_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String(50), default="direct")  # direct|indirect|emerging
    threat_score = Column(Integer, default=30)
    first_added = Column(DateTime, default=datetime.utcnow)
    last_activity = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    logo_url = Column(String(500), nullable=True)
    hq_location = Column(String(255), nullable=True)
    employee_count_estimate = Column(Integer, nullable=True)

    user = relationship("User", back_populates="competitors")
    monitor_targets = relationship("MonitorTarget", back_populates="competitor", cascade="all, delete-orphan")
    signals = relationship("Signal", back_populates="competitor", cascade="all, delete-orphan")
    battlecards = relationship("Battlecard", back_populates="competitor", cascade="all, delete-orphan")
