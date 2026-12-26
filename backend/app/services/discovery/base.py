from abc import ABC, abstractmethod
from typing import List, Optional, TYPE_CHECKING
from app.schemas.discovery import GeoLocation, HealthcareFacility, AmbulanceService

if TYPE_CHECKING:
    from app.schemas.pharmacy_discovery import PharmacyResult


class BaseDiscoveryProvider(ABC):
    @abstractmethod
    async def get_nearby_hospitals(
        self,
        location: GeoLocation,
        radius_km: float,
        specialty: Optional[str] = None,
        facility_type: Optional[str] = None,
    ) -> List[HealthcareFacility]:
        pass

    @abstractmethod
    async def get_nearby_ambulances(self, location: GeoLocation) -> List[AmbulanceService]:
        pass

    @abstractmethod
    async def get_nearby_pharmacies(self, location: GeoLocation, radius_km: float = 15.0) -> List['PharmacyResult']:
        pass
