from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class SignalOut(BaseModel):
    id: int
    user_id: int
    competitor_id: int
    snapshot_id: Optional[int]
    signal_type: str
    title: str
    description: Optional[str]
    raw_evidence: Optional[str]
    impact_level: str
    strategic_implication: Optional[str]
    is_dismissed: bool
    detected_at: datetime
    competitor_name: Optional[str] = None

    class Config:
        from_attributes = True


class BattlecardOut(BaseModel):
    id: int
    user_id: int
    competitor_id: int
    last_updated: datetime
    version: int
    positioning_statement: Optional[str]
    their_strengths: Optional[str]
    their_weaknesses: Optional[str]
    our_advantages: Optional[str]
    common_objections: Optional[str]
    landmines: Optional[str]
    win_themes: Optional[str]
    proof_points: Optional[str]
    when_we_win: Optional[str]
    when_we_lose: Optional[str]
    signal_count: int
    competitor_name: Optional[str] = None

    class Config:
        from_attributes = True


class BriefOut(BaseModel):
    id: int
    user_id: int
    period_start: datetime
    period_end: datetime
    generated_at: datetime
    signal_count: int
    executive_summary: Optional[str]
    key_threats: Optional[str]
    opportunities: Optional[str]
    recommended_actions: Optional[str]
    competitor_snapshots: Optional[str]
    pdf_path: Optional[str]
    sent_via_email: bool

    class Config:
        from_attributes = True


class AnalyticsOverview(BaseModel):
    total_competitors: int
    signals_this_week: int
    critical_signals: int
    highest_threat_competitor: Optional[str]
    highest_threat_score: Optional[int]
    signals_by_type: List[dict]
    threat_score_trend: List[dict]
    signal_daily_counts: List[dict]
