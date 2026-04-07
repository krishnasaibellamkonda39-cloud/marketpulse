from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    snapshot_id = Column(Integer, ForeignKey("snapshots.id"), nullable=True)
    signal_type = Column(String(50), nullable=False)
    # pricing_change|new_feature|hiring_signal|review_trend|messaging_shift|
    # product_launch|leadership_change|funding|other
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    raw_evidence = Column(Text, nullable=True)
    impact_level = Column(String(20), default="medium")  # critical|high|medium|low
    strategic_implication = Column(Text, nullable=True)
    is_dismissed = Column(Boolean, default=False)
    detected_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="signals")
    competitor = relationship("Competitor", back_populates="signals")
    snapshot = relationship("Snapshot", back_populates="signals")
