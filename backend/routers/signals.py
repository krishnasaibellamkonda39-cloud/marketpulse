from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional

from database import get_db
from routers.auth import get_current_user
from models.user import User
from models.signal import Signal
from models.competitor import Competitor
from models.snapshot import Snapshot
from schemas.signal import SignalOut

router = APIRouter(prefix="/api/signals", tags=["signals"])


@router.get("/", response_model=List[SignalOut])
def list_signals(
    competitor_id: Optional[int] = None,
    signal_type: Optional[str] = None,
    impact_level: Optional[str] = None,
    dismissed: Optional[bool] = False,
    limit: int = Query(50, le=200),
    after: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Signal).filter(Signal.user_id == current_user.id)
    if competitor_id:
        q = q.filter(Signal.competitor_id == competitor_id)
    if signal_type:
        q = q.filter(Signal.signal_type == signal_type)
    if impact_level:
        q = q.filter(Signal.impact_level == impact_level)
    if dismissed is False:
        q = q.filter(Signal.is_dismissed == False)
    if after:
        q = q.filter(Signal.id > after)
    signals = q.order_by(Signal.detected_at.desc()).limit(limit).all()

    result = []
    for s in signals:
        comp = db.query(Competitor).filter(Competitor.id == s.competitor_id).first()
        d = SignalOut.model_validate(s)
        d.competitor_name = comp.name if comp else None
        result.append(d)
    return result


@router.get("/weekly-count")
def weekly_signal_count(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    thirty_ago = datetime.utcnow() - timedelta(days=30)
    signals = db.query(Signal).filter(
        Signal.user_id == current_user.id,
        Signal.detected_at >= thirty_ago
    ).all()

    from collections import defaultdict
    daily = defaultdict(int)
    for s in signals:
        day = s.detected_at.strftime("%Y-%m-%d")
        daily[day] += 1

    result = []
    for i in range(30):
        day = (datetime.utcnow() - timedelta(days=29 - i)).strftime("%Y-%m-%d")
        result.append({"date": day, "count": daily.get(day, 0)})
    return result


@router.get("/{signal_id}", response_model=SignalOut)
def get_signal(signal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Signal).filter(Signal.id == signal_id, Signal.user_id == current_user.id).first()
    if not s:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Signal not found")
    comp = db.query(Competitor).filter(Competitor.id == s.competitor_id).first()
    d = SignalOut.model_validate(s)
    d.competitor_name = comp.name if comp else None
    # Attach snapshot diff info
    if s.snapshot_id:
        snap = db.query(Snapshot).filter(Snapshot.id == s.snapshot_id).first()
        if snap:
            d.raw_evidence = (d.raw_evidence or "") + f"\n\n[SNAPSHOT DIFF SCORE: {snap.diff_score:.1%}]"
    return d


@router.patch("/{signal_id}/dismiss")
def dismiss_signal(signal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    s = db.query(Signal).filter(Signal.id == signal_id, Signal.user_id == current_user.id).first()
    if not s:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Signal not found")
    s.is_dismissed = True
    db.commit()
    return {"ok": True}


@router.get("/{signal_id}/snapshot")
def get_signal_snapshot(signal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return old and new text for diff viewer."""
    s = db.query(Signal).filter(Signal.id == signal_id, Signal.user_id == current_user.id).first()
    if not s or not s.snapshot_id:
        return {"previous_text": None, "current_text": None, "diff_score": 0}
    snap = db.query(Snapshot).filter(Snapshot.id == s.snapshot_id).first()
    if not snap:
        return {"previous_text": None, "current_text": None, "diff_score": 0}
    return {
        "previous_text": snap.previous_text,
        "current_text": snap.raw_text,
        "diff_score": snap.diff_score,
    }
