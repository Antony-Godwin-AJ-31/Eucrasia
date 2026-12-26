from pydantic import BaseModel
from typing import Optional, List


class GeoLocation(BaseModel):
    lat: float
    lng: float


class HealthcareFacility(BaseModel):
    id: str
    name: str
    address: str
    distance_km: float
    distance_type: str = "straight_line"  # "road" | "straight_line"
    drive_time_mins: Optional[int] = None
    specialties: List[str]
    emergency_capable: bool
    rating: Optional[float] = None
    contact_number: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    facility_type: str = "hospital"  # "hospital" | "clinic" | "doctor"
    source: str = "live_osm"  # "verified_india_directory" | "live_osm" | "live_poi"


class AmbulanceService(BaseModel):
    id: str
    provider_name: str
    estimated_arrival_mins: Optional[int] = None
    is_available: bool = True
    contact_number: str
    vehicle_type: str
    service_scope: str = "helpline"  # "national_helpline" | "hospital_desk"
    distance_km: Optional[float] = None


class GeocodeResult(BaseModel):
    display_name: str
    lat: float
    lng: float


class DiscoveryResponse(BaseModel):
    facilities: List[HealthcareFacility]
    ambulances: List[AmbulanceService]
