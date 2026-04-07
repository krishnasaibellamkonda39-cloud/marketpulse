from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    company_name = Column(String(255), nullable=True)
    own_positioning = Column(Text, nullable=True)
    target_market = Column(Text, nullable=True)
    weekly_brief_email = Column(Boolean, default=False)
    brief_day = Column(String(10), default="monday")
    created_at = Column(DateTime, default=datetime.utcnow)

    competitors = relationship("Competitor", back_populates="user", cascade="all, delete-orphan")
    signals = relationship("Signal", back_populates="user", cascade="all, delete-orphan")
    battlecards = relationship("Battlecard", back_populates="user", cascade="all, delete-orphan")
    briefs = relationship("Brief", back_populates="user", cascade="all, delete-orphan")
