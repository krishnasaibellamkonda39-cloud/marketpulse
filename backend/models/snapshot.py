from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, index=True)
    monitor_target_id = Column(Integer, ForeignKey("monitor_targets.id"), nullable=False)
    captured_at = Column(DateTime, default=datetime.utcnow)
    raw_text = Column(Text, nullable=True)
    content_hash = Column(String(32), nullable=True)
    diff_score = Column(Float, default=0.0)
    changed = Column(Boolean, default=False)
    snapshot_file_path = Column(String(500), nullable=True)
    previous_text = Column(Text, nullable=True)

    monitor_target = relationship("MonitorTarget", back_populates="snapshots")
    signals = relationship("Signal", back_populates="snapshot")
