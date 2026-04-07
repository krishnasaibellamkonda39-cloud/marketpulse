from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from urllib.parse import urljoin

from database import get_db
from routers.auth import get_current_user
from models.user import User
from models.competitor import Competitor
from models.monitor_target import MonitorTarget
from models.signal import Signal
from schemas.competitor import (
    CompetitorCreate, CompetitorUpdate, CompetitorOut, CompetitorDetail,
    MonitorTargetOut, MonitorTargetCreate, MonitorTargetUpdate
)

router = APIRouter(prefix="/api/competitors", tags=["competitors"])

_scan_status = {}  # competitor_id -> {scanning, last_scanned, signals_found}


def _default_monitor_targets(competitor_id: int, base_url: str) -> List[dict]:
    def url(path):
        if not base_url:
            return ""
        base = base_url.rstrip("/")
        return f"{base}{path}"

    return [
        {"target_type": "homepage", "url": base_url or "", "check_frequency_hours": 24},
        {"target_type": "pricing", "url": url("/pricing"), "check_frequency_hours": 24},
        {"target_type": "jobs", "url": url("/careers"), "check_frequency_hours": 24},
        {"target_type": "blog", "url": url("/blog"), "check_frequency_hours": 48},
    ]


@router.post("/", response_model=CompetitorOut)
def create_competitor(
    data: CompetitorCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    competitor = Competitor(
        user_id=current_user.id,
        name=data.name,
        website_url=data.website_url,
        description=data.description,
        category=data.category,
        hq_location=data.hq_location,
        employee_count_estimate=data.employee_count_estimate,
    )
    db.add(competitor)
    db.commit()
    db.refresh(competitor)

    # Auto-create monitor targets
    for mt_data in _default_monitor_targets(competitor.id, data.website_url or ""):
        if mt_data["url"]:
            mt = MonitorTarget(competitor_id=competitor.id, **mt_data)
            db.add(mt)
    db.commit()

    setattr(competitor, "signal_count_7d", 0)
    return competitor


@router.get("/", response_model=List[CompetitorOut])
def list_competitors(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    competitors = db.query(Competitor).filter(
        Competitor.user_id == current_user.id,
        Competitor.is_active == True
    ).order_by(Competitor.threat_score.desc()).all()

    week_ago = datetime.utcnow() - timedelta(days=7)
    result = []
    for c in competitors:
        count = db.query(Signal).filter(
            Signal.competitor_id == c.id,
            Signal.detected_at >= week_ago
        ).count()
        setattr(c, "signal_count_7d", count)
        result.append(c)
    return result


@router.get("/{competitor_id}", response_model=CompetitorDetail)
def get_competitor(competitor_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")
    week_ago = datetime.utcnow() - timedelta(days=7)
    count = db.query(Signal).filter(Signal.competitor_id == c.id, Signal.detected_at >= week_ago).count()
    setattr(c, "signal_count_7d", count)
    return c


@router.patch("/{competitor_id}", response_model=CompetitorOut)
def update_competitor(
    competitor_id: int,
    data: CompetitorUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    db.commit()
    db.refresh(c)
    setattr(c, "signal_count_7d", 0)
    return c


@router.delete("/{competitor_id}")
def delete_competitor(competitor_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")
    db.delete(c)
    db.commit()
    return {"ok": True}


@router.post("/{competitor_id}/scan")
def trigger_scan(
    competitor_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")

    _scan_status[competitor_id] = {"scanning": True, "last_scanned": None, "signals_found": 0}

    def do_scan():
        from scheduler import trigger_immediate_scan
        trigger_immediate_scan(competitor_id)
        _scan_status[competitor_id]["scanning"] = False
        _scan_status[competitor_id]["last_scanned"] = datetime.utcnow().isoformat()

    background_tasks.add_task(do_scan)
    return {"message": "Scan triggered", "competitor_id": competitor_id}


@router.get("/{competitor_id}/scan-status")
def scan_status(competitor_id: int, current_user: User = Depends(get_current_user)):
    status = _scan_status.get(competitor_id, {"scanning": False, "last_scanned": None, "signals_found": 0})
    return status


# Monitor targets sub-endpoints
@router.get("/{competitor_id}/targets", response_model=List[MonitorTargetOut])
def list_targets(competitor_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")
    return db.query(MonitorTarget).filter(MonitorTarget.competitor_id == competitor_id).all()


@router.post("/{competitor_id}/targets", response_model=MonitorTargetOut)
def add_target(
    competitor_id: int,
    data: MonitorTargetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Competitor).filter(Competitor.id == competitor_id, Competitor.user_id == current_user.id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Competitor not found")
    mt = MonitorTarget(competitor_id=competitor_id, target_type=data.target_type,
                       url=data.url, check_frequency_hours=data.check_frequency_hours)
    db.add(mt)
    db.commit()
    db.refresh(mt)
    return mt


@router.patch("/targets/{target_id}", response_model=MonitorTargetOut)
def update_target(target_id: int, data: MonitorTargetUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    mt = db.query(MonitorTarget).filter(MonitorTarget.id == target_id).first()
    if not mt:
        raise HTTPException(status_code=404, detail="Target not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(mt, field, value)
    db.commit()
    db.refresh(mt)
    return mt


@router.delete("/targets/{target_id}")
def delete_target(target_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    mt = db.query(MonitorTarget).filter(MonitorTarget.id == target_id).first()
    if not mt:
        raise HTTPException(status_code=404, detail="Target not found")
    db.delete(mt)
    db.commit()
    return {"ok": True}
