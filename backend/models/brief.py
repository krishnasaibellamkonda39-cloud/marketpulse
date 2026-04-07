from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Brief(Base):
    __tablename__ = "briefs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    signal_count = Column(Integer, default=0)
    executive_summary = Column(Text, nullable=True)
    key_threats = Column(Text, nullable=True)       # JSON
    opportunities = Column(Text, nullable=True)     # JSON
    recommended_actions = Column(Text, nullable=True)  # JSON array
    competitor_snapshots = Column(Text, nullable=True) # JSON
    pdf_path = Column(String(500), nullable=True)
    sent_via_email = Column(Boolean, default=False)

    user = relationship("User", back_populates="briefs")
