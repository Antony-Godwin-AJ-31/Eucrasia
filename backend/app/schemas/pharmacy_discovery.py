"""Pharmacy discovery result schema."""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class PharmacyResult(BaseModel):
    id: str
    name: str
    address: str
    distance_km: float
    distance_type: str = "straight_line"
    drive_time_mins: Optional[int] = None
    phone: Optional[str] = None
    opening_hours: Optional[str] = None
    is_open_now: Optional[bool] = None
    is_24_7: bool = False
    lat: float
    lng: float
    last_checked: datetime
    verification_status: str = "DISCOVERED"
    source: str = "live_poi"
