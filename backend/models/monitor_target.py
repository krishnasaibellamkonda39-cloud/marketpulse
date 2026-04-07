from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class MonitorTarget(Base):
    __tablename__ = "monitor_targets"

    id = Column(Integer, primary_key=True, index=True)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    target_type = Column(String(50), nullable=False)  # pricing|jobs|reviews|homepage|blog|changelog
    url = Column(String(500), nullable=False)
    check_frequency_hours = Column(Integer, default=24)
    last_checked = Column(DateTime, nullable=True)
    last_changed = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    error_message = Column(String(1000), nullable=True)

    competitor = relationship("Competitor", back_populates="monitor_targets")
    snapshots = relationship("Snapshot", back_populates="monitor_target", cascade="all, delete-orphan")
