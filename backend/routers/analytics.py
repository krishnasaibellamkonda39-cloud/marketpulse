from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from collections import defaultdict

from database import get_db
from routers.auth import get_current_user
from models.user import User
from models.competitor import Competitor
from models.signal import Signal
from schemas.signal import AnalyticsOverview

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    now = datetime.utcnow()
    week_ago = now - timedelta(days=7)

    competitors = db.query(Competitor).filter(
        Competitor.user_id == current_user.id,
        Competitor.is_active == True
    ).all()

    signals_week = db.query(Signal).filter(
        Signal.user_id == current_user.id,
        Signal.detected_at >= week_ago,
        Signal.is_dismissed == False
    ).all()

    critical = sum(1 for s in signals_week if s.impact_level == "critical")

    highest = max(competitors, key=lambda c: c.threat_score) if competitors else None

    # Signals by type
    type_counts = defaultdict(int)
    for s in signals_week:
        type_counts[s.signal_type] += 1
    signals_by_type = [{"type": k, "count": v} for k, v in sorted(type_counts.items(), key=lambda x: -x[1])]

    # Threat score trend (last 4 weeks, use current scores as placeholder)
    threat_trend = []
    for i in range(4):
        week_label = (now - timedelta(weeks=3 - i)).strftime("W%W")
        for c in competitors[:5]:
            threat_trend.append({"week": week_label, "competitor": c.name, "score": c.threat_score})

    # Daily signal counts (last 30 days)
    thirty_ago = now - timedelta(days=30)
    all_signals_30d = db.query(Signal).filter(
        Signal.user_id == current_user.id,
        Signal.detected_at >= thirty_ago
    ).all()
    daily = defaultdict(int)
    for s in all_signals_30d:
        day = s.detected_at.strftime("%Y-%m-%d")
        daily[day] += 1
    signal_daily = []
    for i in range(30):
        day = (now - timedelta(days=29 - i)).strftime("%Y-%m-%d")
        signal_daily.append({"date": day, "count": daily.get(day, 0)})

    return AnalyticsOverview(
        total_competitors=len(competitors),
        signals_this_week=len(signals_week),
        critical_signals=critical,
        highest_threat_competitor=highest.name if highest else None,
        highest_threat_score=highest.threat_score if highest else None,
        signals_by_type=signals_by_type,
        threat_score_trend=threat_trend,
        signal_daily_counts=signal_daily,
    )
