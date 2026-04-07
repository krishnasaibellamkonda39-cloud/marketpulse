from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class Battlecard(Base):
    __tablename__ = "battlecards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    competitor_id = Column(Integer, ForeignKey("competitors.id"), nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow)
    version = Column(Integer, default=1)
    positioning_statement = Column(Text, nullable=True)
    their_strengths = Column(Text, nullable=True)  # JSON array
    their_weaknesses = Column(Text, nullable=True)  # JSON array
    our_advantages = Column(Text, nullable=True)    # JSON array
    common_objections = Column(Text, nullable=True) # JSON array of {objection, response}
    landmines = Column(Text, nullable=True)          # JSON array
    win_themes = Column(Text, nullable=True)         # JSON array
    proof_points = Column(Text, nullable=True)       # JSON array
    when_we_win = Column(Text, nullable=True)
    when_we_lose = Column(Text, nullable=True)
    signal_count = Column(Integer, default=0)

    user = relationship("User", back_populates="battlecards")
    competitor = relationship("Competitor", back_populates="battlecards")
