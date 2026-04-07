from datetime import datetime, timedelta
from typing import List
from sqlalchemy.orm import Session

from models.signal import Signal
from models.competitor import Competitor


def compute_threat_score(db: Session, competitor_id: int) -> int:
    """Compute threat score for a competitor based on recent signals."""
    week_ago = datetime.utcnow() - timedelta(days=7)
    signals = (
        db.query(Signal)
        .filter(
            Signal.competitor_id == competitor_id,
            Signal.detected_at >= week_ago,
            Signal.is_dismissed == False
        )
        .all()
    )

    base = 30
    addition = 0

    for signal in signals:
        level = signal.impact_level
        if level == "critical":
            addition += 20
        elif level == "high":
            addition += 12
        elif level == "medium":
            addition += 6
        elif level == "low":
            addition += 2

        # Extra bonuses
        if signal.signal_type == "pricing_change":
            addition += 15
        if signal.signal_type == "hiring_signal":
            desc = (signal.description or "").lower()
            if any(kw in desc for kw in ["product", "engineering", "ml", "ai"]):
                addition += 10

        if signal.signal_type == "review_trend":
            ev = (signal.raw_evidence or "").lower()
            if "declining" in ev:
                addition -= 10
            elif "improving" in ev:
                addition += 8

    score = base + addition
    return max(0, min(100, score))


def determine_impact_level(signal_type: str, description: str, raw_evidence: str = "") -> str:
    """Determine impact level for a signal."""
    desc_lower = (description or "").lower()
    ev_lower = (raw_evidence or "").lower()

    if signal_type == "pricing_change":
        if any(kw in ev_lower + desc_lower for kw in ["20%", "30%", "40%", "50%", "drastic", "major cut", "free tier"]):
            return "critical"
        return "high"

    if signal_type in ("product_launch", "funding"):
        return "high"

    if signal_type == "hiring_signal":
        if any(kw in desc_lower for kw in ["vp", "director", "head of", "chief", "c-suite"]):
            return "high"
        if any(kw in desc_lower for kw in ["product", "engineering", "ml", "ai", "machine learning"]):
            return "medium"
        return "low"

    if signal_type == "review_trend":
        if "rapidly" in desc_lower or "significantly" in desc_lower:
            return "critical" if "improving" in desc_lower else "medium"
        return "medium"

    if signal_type == "leadership_change":
        return "high"

    if signal_type in ("messaging_shift", "new_feature"):
        return "medium"

    return "low"


def update_competitor_threat_score(db: Session, competitor_id: int) -> int:
    """Update competitor's threat score and return new value."""
    score = compute_threat_score(db, competitor_id)
    competitor = db.query(Competitor).filter(Competitor.id == competitor_id).first()
    if competitor:
        competitor.threat_score = score
        db.commit()
    return score
