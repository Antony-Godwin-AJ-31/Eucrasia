from fastapi import APIRouter, Depends, Query
from typing import List, Optional
import httpx
from app.schemas.discovery import GeoLocation, HealthcareFacility, AmbulanceService, GeocodeResult
from app.schemas.pharmacy_discovery import PharmacyResult
from app.services.discovery.factory import get_discovery_provider
from app.services.discovery.base import BaseDiscoveryProvider
from app.core.cache import app_cache

router = APIRouter()


@router.get("/hospitals", response_model=List[HealthcareFacility])
async def get_hospitals(
    lat: float = Query(..., description="Patient latitude"),
    lng: float = Query(..., description="Patient longitude"),
    radius_km: float = Query(10.0, description="Search radius in KM"),
    specialty: Optional[str] = Query(None, description="Filter by specialty"),
    facility_type: Optional[str] = Query(
        None,
        description="Filter by facility type: all | hospital | clinic | doctor | clinic_and_doctor",
    ),
    provider: BaseDiscoveryProvider = Depends(get_discovery_provider),
):
    ft_norm = (facility_type or "all").strip().lower()
    cache_key = f"geo:hospitals:v3:{round(lat, 3)}:{round(lng, 3)}:{radius_km}:{specialty or 'all'}:{ft_norm}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    location = GeoLocation(lat=lat, lng=lng)
    facilities = await provider.get_nearby_hospitals(location, radius_km, specialty, ft_norm)
    if facilities:  # Never poison cache with empty list
        await app_cache.set(cache_key, facilities, ttl_seconds=300)
    return facilities


@router.get("/clinics", response_model=List[HealthcareFacility])
async def get_clinics_and_doctors(
    lat: float = Query(..., description="Patient latitude"),
    lng: float = Query(..., description="Patient longitude"),
    radius_km: float = Query(10.0, description="Search radius in KM"),
    specialty: Optional[str] = Query(None, description="Filter by specialty"),
    provider: BaseDiscoveryProvider = Depends(get_discovery_provider),
):
    cache_key = f"geo:clinics:v3:{round(lat, 3)}:{round(lng, 3)}:{radius_km}:{specialty or 'all'}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    location = GeoLocation(lat=lat, lng=lng)
    facilities = await provider.get_nearby_hospitals(location, radius_km, specialty, "clinic_and_doctor")
    if facilities:
        await app_cache.set(cache_key, facilities, ttl_seconds=300)
    return facilities


@router.get("/ambulances", response_model=List[AmbulanceService])
async def get_ambulances(
    lat: float = Query(..., description="Patient latitude"),
    lng: float = Query(..., description="Patient longitude"),
    provider: BaseDiscoveryProvider = Depends(get_discovery_provider),
):
    cache_key = f"geo:ambulances:v2:{round(lat, 3)}:{round(lng, 3)}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    location = GeoLocation(lat=lat, lng=lng)
    ambulances = await provider.get_nearby_ambulances(location)
    if ambulances:
        await app_cache.set(cache_key, ambulances, ttl_seconds=60)
    return ambulances


@router.get("/pharmacies", response_model=List[PharmacyResult])
async def get_nearby_pharmacies(
    lat: float = Query(..., description="Patient latitude"),
    lng: float = Query(..., description="Patient longitude"),
    radius_km: float = Query(15.0, description="Search radius in KM"),
    provider: BaseDiscoveryProvider = Depends(get_discovery_provider),
):
    cache_key = f"geo:pharmacies:v3:{round(lat, 3)}:{round(lng, 3)}:{radius_km}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    location = GeoLocation(lat=lat, lng=lng)
    pharmacies = await provider.get_nearby_pharmacies(location, radius_km)
    if pharmacies:
        await app_cache.set(cache_key, pharmacies, ttl_seconds=300)
    return pharmacies


@router.get("/geocode", response_model=List[GeocodeResult])
async def geocode_india_location(
    q: str = Query(..., min_length=2, description="City, locality, or Indian PIN code"),
):
    """Fast India-scoped location search backed by OpenStreetMap Nominatim."""
    clean_q = q.strip()
    cache_key = f"geo:geocode:{clean_q.lower()}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": clean_q,
        "countrycodes": "in",
        "format": "json",
        "limit": 6,
    }
    headers = {"User-Agent": "Eucrasia-Emergency-Geocoder/1.0"}
    results: List[GeocodeResult] = []
    try:
        async with httpx.AsyncClient(timeout=4.0, verify=False, headers=headers) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                for item in resp.json():
                    results.append(
                        GeocodeResult(
                            display_name=item.get("display_name", clean_q),
                            lat=float(item["lat"]),
                            lng=float(item["lon"]),
                        )
                    )
    except Exception:
        pass

    if results:
        await app_cache.set(cache_key, results, ttl_seconds=3600)
    return results
