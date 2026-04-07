from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class MonitorTargetOut(BaseModel):
    id: int
    competitor_id: int
    target_type: str
    url: str
    check_frequency_hours: int
    last_checked: Optional[datetime]
    last_changed: Optional[datetime]
    is_active: bool
    error_message: Optional[str]

    class Config:
        from_attributes = True


class MonitorTargetCreate(BaseModel):
    competitor_id: int
    target_type: str
    url: str
    check_frequency_hours: int = 24


class MonitorTargetUpdate(BaseModel):
    check_frequency_hours: Optional[int] = None
    is_active: Optional[bool] = None
    url: Optional[str] = None


class CompetitorCreate(BaseModel):
    name: str
    website_url: Optional[str] = None
    description: Optional[str] = None
    category: str = "direct"
    hq_location: Optional[str] = None
    employee_count_estimate: Optional[int] = None


class CompetitorUpdate(BaseModel):
    name: Optional[str] = None
    website_url: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None
    hq_location: Optional[str] = None
    employee_count_estimate: Optional[int] = None


class CompetitorOut(BaseModel):
    id: int
    user_id: int
    name: str
    website_url: Optional[str]
    description: Optional[str]
    category: str
    threat_score: int
    first_added: datetime
    last_activity: Optional[datetime]
    is_active: bool
    logo_url: Optional[str]
    hq_location: Optional[str]
    employee_count_estimate: Optional[int]
    signal_count_7d: Optional[int] = 0

    class Config:
        from_attributes = True


class CompetitorDetail(CompetitorOut):
    monitor_targets: List[MonitorTargetOut] = []
