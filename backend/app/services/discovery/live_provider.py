import math
import re
import time
import asyncio
from datetime import datetime, timezone
from typing import List, Optional, Dict, Tuple
import httpx
import structlog
from sqlalchemy import select

from app.schemas.discovery import GeoLocation, HealthcareFacility, AmbulanceService
from app.db.session import AsyncSessionLocal
from app.models.emergency_facility import EmergencyFacility
from .base import BaseDiscoveryProvider

logger = structlog.get_logger()

ARCGIS_GEOCODE_URL = (
    "https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates"
)
NOMINATIM_SEARCH_URL = "https://nominatim.openstreetmap.org/search"
PHOTON_SEARCH_URL = "https://photon.komoot.io/api/"
OSRM_BASE = "https://router.project-osrm.org"
POI_HEADERS = {"User-Agent": "Eucrasia-Healthcare-Discovery/2.0"}


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate straight-line distance between two coordinates in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(R * c, 2)


def _normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _bounding_box(lat: float, lng: float, radius_km: float) -> Tuple[float, float, float, float]:
    """Return (min_lng, min_lat, max_lng, max_lat) for a radius around (lat, lng)."""
    dlat = radius_km / 111.0
    dlng = radius_km / (111.0 * max(0.2, math.cos(math.radians(lat))))
    return (lng - dlng, lat - dlat, lng + dlng, lat + dlat)


async def _get_road_distances(
    origin_lat: float,
    origin_lng: float,
    destinations: List[Tuple[float, float]],
) -> Dict[int, Tuple[float, Optional[int]]]:
    """Single fast OSRM Table call returning {index: (road_km, duration_mins)}."""
    if not destinations:
        return {}

    coords_parts = [f"{origin_lng},{origin_lat}"] + [
        f"{dlng},{dlat}" for dlat, dlng in destinations
    ]
    coords_str = ";".join(coords_parts)
    dest_indices = ";".join(str(i) for i in range(1, len(destinations) + 1))
    url = (
        f"{OSRM_BASE}/table/v1/driving/{coords_str}"
        f"?sources=0&destinations={dest_indices}&annotations=distance,duration"
    )

    try:
        async with httpx.AsyncClient(timeout=2.2, verify=False) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == "Ok":
                    dist_row = (data.get("distances") or [[]])[0]
                    dur_row = (data.get("durations") or [[]])[0]
                    result: Dict[int, Tuple[float, Optional[int]]] = {}
                    for i, dist_meters in enumerate(dist_row):
                        if dist_meters is not None:
                            dur_mins = (
                                max(1, int(round(dur_row[i] / 60.0)))
                                if i < len(dur_row) and dur_row[i] is not None
                                else None
                            )
                            result[i] = (round(dist_meters / 1000.0, 1), dur_mins)
                    return result
    except Exception as e:
        logger.warning("osrm_fallback_to_haversine", error=str(e))

    return {}


def _extract_specialties(tags: dict, name: str, facility_type: str = "hospital") -> List[str]:
    specialties: List[str] = []
    raw = tags.get("healthcare:speciality") if tags else None
    if raw:
        for s in raw.split(";"):
            s = s.strip().replace("_", " ").title()
            if s:
                specialties.append(s)

    nl = name.lower()
    if any(k in nl for k in ("heart", "cardiac", "cardiology", "fortis escorts")):
        specialties.append("Cardiology")
    if any(k in nl for k in ("neuro", "brain", "stroke", "nimhans", "spine")):
        specialties.append("Neurology")
    if any(k in nl for k in ("trauma", "accident", "emergency")):
        specialties.append("Trauma")
    if any(k in nl for k in ("ortho", "bone", "joint", "physio")):
        specialties.append("Orthopedics")
    if any(k in nl for k in ("child", "pediatric", "paediatric", "rainbow", "kanchi")):
        specialties.append("Pediatrics")
    if any(k in nl for k in ("maternity", "women", "obstetric", "gynec", "fertility")):
        specialties.append("Maternity")
    if any(k in nl for k in ("cancer", "oncolog")):
        specialties.append("Oncology")
    if any(k in nl for k in ("eye", "ophthal", "nethralaya", "aravind", "sankara")):
        specialties.append("Ophthalmology")
    if any(k in nl for k in ("dental", "tooth", "dentist")):
        specialties.append("Dental")
    if any(k in nl for k in ("skin", "dermat", "hair")):
        specialties.append("Dermatology")
    if any(k in nl for k in ("ent ", "ear", "nose", "throat")):
        specialties.append("ENT")
    if any(k in nl for k in ("diagnostic", "scan", "lab", "pathology", "dialysis")):
        specialties.append("Diagnostics")

    if not specialties:
        if facility_type == "hospital":
            specialties.append("General Emergency")
        elif facility_type == "doctor":
            specialties.append("General Physician")
        else:
            specialties.append("Outpatient Clinic")
    return list(dict.fromkeys(specialties))


def _classify_facility(name: str, raw_type: str = "") -> Tuple[str, bool]:
    """Classify POI into (facility_type, emergency_capable)."""
    nl = name.lower()
    tl = (raw_type or "").lower()

    is_specialized_non_er = any(
        ex in nl
        for ex in (
            "dental",
            "skin",
            "dermat",
            "cosmetic",
            "veterinary",
            "pet ",
            "animal",
            "optical",
            "ayurved",
            "homeopath",
            "siddha",
            "unani",
            "physio",
            "diagnostic",
            "scan centre",
            "dialysis",
        )
    )

    if tl == "doctor" or nl.startswith("dr.") or nl.startswith("dr ") or "doctor" in tl:
        return ("doctor", False)
    if tl == "medical clinic" or "clinic" in tl or "polyclinic" in nl or "clinic" in nl:
        if "hospital" in nl and not is_specialized_non_er:
            return ("hospital", True)
        return ("clinic", False)
    if "hospital" in tl or "hospital" in nl or "medical college" in nl or "nursing home" in nl:
        return ("hospital", not is_specialized_non_er)
    if "diagnostic" in nl or "centre" in nl or "center" in nl or "dispensary" in nl:
        return ("clinic", False)
    return ("clinic", False)


def _format_nominatim_address(item: dict) -> str:
    addr = item.get("address") or {}
    parts = [
        addr.get("road") or addr.get("pedestrian") or "",
        addr.get("suburb") or addr.get("neighbourhood") or addr.get("city_district") or "",
        addr.get("city") or addr.get("town") or addr.get("state_district") or "",
        addr.get("postcode") or "",
    ]
    cleaned = [p.strip() for p in parts if p and p.strip()]
    if cleaned:
        return ", ".join(dict.fromkeys(cleaned))
    disp = item.get("display_name") or ""
    segs = [s.strip() for s in disp.split(",") if s.strip()]
    return ", ".join(segs[1:4]) if len(segs) > 1 else disp


def _format_photon_address(props: dict) -> str:
    parts = [
        props.get("street") or "",
        props.get("district") or props.get("locality") or "",
        props.get("city") or props.get("county") or props.get("state") or "",
        props.get("postcode") or "",
    ]
    cleaned = [str(p).strip() for p in parts if p and str(p).strip()]
    return ", ".join(dict.fromkeys(cleaned))


class LiveDiscoveryProvider(BaseDiscoveryProvider):
    """Multi-source parallel real-world local discovery for Indian pharmacies, hospitals, clinics, and doctors."""

    async def _query_arcgis_pois(
        self,
        client: httpx.AsyncClient,
        lat: float,
        lng: float,
        radius_km: float,
        categories: str,
        max_locations: int = 50,
    ) -> List[dict]:
        min_lng, min_lat, max_lng, max_lat = _bounding_box(lat, lng, radius_km)
        params = {
            "f": "json",
            "category": categories,
            "location": f"{lng},{lat}",
            "searchExtent": f"{min_lng},{min_lat},{max_lng},{max_lat}",
            "maxLocations": max_locations,
            "outFields": "PlaceName,Place_addr,Phone,Type",
        }
        try:
            resp = await client.get(ARCGIS_GEOCODE_URL, params=params)
            if resp.status_code != 200:
                return []
            cands = resp.json().get("candidates") or []
            out = []
            for idx, c in enumerate(cands):
                attrs = c.get("attributes") or {}
                loc = c.get("location") or {}
                name = (attrs.get("PlaceName") or c.get("address") or "").strip()
                plat = loc.get("y")
                plng = loc.get("x")
                if not name or plat is None or plng is None:
                    continue
                out.append(
                    {
                        "id": f"arcgis-{abs(hash((name, round(float(plat), 5), round(float(plng), 5)))) % 10**10}-{idx}",
                        "name": name,
                        "address": (attrs.get("Place_addr") or c.get("address") or "").strip(),
                        "phone": (attrs.get("Phone") or "").strip() or None,
                        "poi_type": (attrs.get("Type") or "").strip(),
                        "lat": float(plat),
                        "lng": float(plng),
                        "source": "live_arcgis",
                    }
                )
            return out
        except Exception as e:
            logger.warning("arcgis_poi_failed", categories=categories, error=str(e))
            return []

    async def _query_nominatim_pois(
        self,
        client: httpx.AsyncClient,
        lat: float,
        lng: float,
        radius_km: float,
        query_term: str,
        limit: int = 40,
    ) -> List[dict]:
        min_lng, min_lat, max_lng, max_lat = _bounding_box(lat, lng, radius_km)
        params = {
            "q": query_term,
            "format": "json",
            "limit": limit,
            "bounded": 1,
            "viewbox": f"{min_lng},{max_lat},{max_lng},{min_lat}",
            "addressdetails": 1,
        }
        try:
            resp = await client.get(NOMINATIM_SEARCH_URL, params=params)
            if resp.status_code != 200:
                return []
            items = resp.json()
            if not isinstance(items, list):
                return []
            out = []
            for item in items:
                cls = (item.get("class") or "").lower()
                itype = (item.get("type") or "").lower()
                if cls in ("highway", "boundary", "landuse", "place"):
                    continue
                name = (item.get("name") or (item.get("display_name") or "").split(",")[0]).strip()
                if not name:
                    continue
                plat = item.get("lat")
                plng = item.get("lon")
                if not plat or not plng:
                    continue
                out.append(
                    {
                        "id": f"nom-{item.get('osm_id') or item.get('place_id')}",
                        "name": name,
                        "address": _format_nominatim_address(item),
                        "phone": None,
                        "poi_type": itype or query_term,
                        "lat": float(plat),
                        "lng": float(plng),
                        "source": "live_osm",
                    }
                )
            return out
        except Exception as e:
            logger.warning("nominatim_poi_failed", query_term=query_term, error=str(e))
            return []

    async def _query_photon_pois(
        self,
        client: httpx.AsyncClient,
        lat: float,
        lng: float,
        radius_km: float,
        query_term: str,
        limit: int = 30,
    ) -> List[dict]:
        min_lng, min_lat, max_lng, max_lat = _bounding_box(lat, lng, radius_km)
        params = {
            "q": query_term,
            "lat": lat,
            "lon": lng,
            "limit": limit,
            "bbox": f"{min_lng},{min_lat},{max_lng},{max_lat}",
        }
        try:
            resp = await client.get(PHOTON_SEARCH_URL, params=params)
            if resp.status_code != 200:
                return []
            features = (resp.json() or {}).get("features") or []
            out = []
            for idx, feat in enumerate(features):
                props = feat.get("properties") or {}
                osm_key = (props.get("osm_key") or "").lower()
                osm_val = (props.get("osm_value") or "").lower()
                if osm_key in ("highway", "boundary", "landuse", "place", "waterway"):
                    continue
                name = (props.get("name") or "").strip()
                coords = (feat.get("geometry") or {}).get("coordinates") or []
                if not name or len(coords) < 2:
                    continue
                out.append(
                    {
                        "id": f"pho-{props.get('osm_id') or idx}",
                        "name": name,
                        "address": _format_photon_address(props),
                        "phone": None,
                        "poi_type": osm_val or query_term,
                        "lat": float(coords[1]),
                        "lng": float(coords[0]),
                        "source": "live_osm",
                    }
                )
            return out
        except Exception as e:
            logger.warning("photon_poi_failed", query_term=query_term, error=str(e))
            return []

    async def _query_local_verified(
        self, user_lat: float, user_lng: float, radius_km: float
    ) -> List[HealthcareFacility]:
        """Fast <10ms local SQLite spatial lookup from verified Indian hospitals table."""
        lat_delta = max(0.2, radius_km / 111.0)
        lng_delta = max(0.2, radius_km / (111.0 * max(0.2, math.cos(math.radians(user_lat)))))
        async with AsyncSessionLocal() as db:
            stmt = select(EmergencyFacility).where(
                EmergencyFacility.lat.between(user_lat - lat_delta, user_lat + lat_delta),
                EmergencyFacility.lng.between(user_lng - lng_delta, user_lng + lng_delta),
            )
            rows = (await db.execute(stmt)).scalars().all()

        local_list: List[HealthcareFacility] = []
        for row in rows:
            dist = haversine_distance(user_lat, user_lng, row.lat, row.lng)
            if dist <= radius_km:
                local_list.append(
                    HealthcareFacility(
                        id=f"dir-{row.id}",
                        name=row.name,
                        address=row.address,
                        distance_km=dist,
                        distance_type="straight_line",
                        specialties=row.specialties_json or ["General Emergency"],
                        emergency_capable=row.emergency_capable,
                        rating=None,
                        contact_number=row.phone,
                        lat=row.lat,
                        lng=row.lng,
                        facility_type="hospital",
                        source=row.source or "verified_india_directory",
                    )
                )
        return local_list

    async def get_nearby_hospitals(
        self,
        location: GeoLocation,
        radius_km: float = 10.0,
        specialty: Optional[str] = None,
        facility_type: Optional[str] = None,
    ) -> List[HealthcareFacility]:
        user_lat = location.lat
        user_lng = location.lng
        search_radius = max(1.0, min(50.0, radius_km))
        ft_filter = (facility_type or "all").strip().lower()

        local_task = asyncio.create_task(
            self._query_local_verified(user_lat, user_lng, search_radius)
        )

        async with httpx.AsyncClient(verify=False, timeout=4.2, headers=POI_HEADERS) as client:
            poi_tasks = []
            if ft_filter in ("all", "hospital"):
                poi_tasks.append(
                    self._query_arcgis_pois(client, user_lat, user_lng, search_radius, "Hospital", 50)
                )
                poi_tasks.append(
                    self._query_nominatim_pois(client, user_lat, user_lng, search_radius, "hospital", 35)
                )
            if ft_filter in ("all", "clinic", "doctor", "clinic_and_doctor"):
                poi_tasks.append(
                    self._query_arcgis_pois(
                        client, user_lat, user_lng, search_radius, "Medical Clinic,Doctor", 50
                    )
                )
                poi_tasks.append(
                    self._query_nominatim_pois(client, user_lat, user_lng, search_radius, "clinic", 35)
                )
                poi_tasks.append(
                    self._query_photon_pois(client, user_lat, user_lng, search_radius, "clinic", 25)
                )

            poi_batches = await asyncio.gather(*poi_tasks, return_exceptions=True)

        local_facilities = await local_task

        merged: List[HealthcareFacility] = []
        if ft_filter in ("all", "hospital"):
            merged.extend(local_facilities)

        seen_keys = {
            (_normalize_name(f.name), round((f.lat or 0) * 500), round((f.lng or 0) * 500))
            for f in merged
        }

        for batch in poi_batches:
            if not isinstance(batch, list):
                continue
            for item in batch:
                name = item["name"]
                lat_p = item["lat"]
                lon_p = item["lng"]
                norm = _normalize_name(name)
                if not norm:
                    continue

                dedup_key = (norm, round(lat_p * 500), round(lon_p * 500))
                if dedup_key in seen_keys:
                    continue
                if any(
                    _normalize_name(f.name) == norm
                    and haversine_distance(lat_p, lon_p, f.lat or 0, f.lng or 0) < 0.5
                    for f in merged
                ):
                    continue
                seen_keys.add(dedup_key)

                h_dist = haversine_distance(user_lat, user_lng, lat_p, lon_p)
                if h_dist > search_radius * 1.15:
                    continue

                ftype, is_emergency = _classify_facility(name, item.get("poi_type", ""))
                specialties = _extract_specialties({}, name, ftype)
                if is_emergency and "Emergency" not in specialties:
                    specialties.insert(0, "Emergency")

                merged.append(
                    HealthcareFacility(
                        id=item["id"],
                        name=name,
                        address=item.get("address") or f"Coordinates {lat_p:.4f}, {lon_p:.4f}",
                        distance_km=h_dist,
                        distance_type="straight_line",
                        specialties=specialties,
                        emergency_capable=is_emergency,
                        rating=None,
                        contact_number=item.get("phone"),
                        lat=lat_p,
                        lng=lon_p,
                        facility_type=ftype,
                        source=item.get("source", "live_poi"),
                    )
                )

        if ft_filter == "hospital":
            merged = [f for f in merged if f.facility_type == "hospital"]
        elif ft_filter == "clinic":
            merged = [f for f in merged if f.facility_type == "clinic"]
        elif ft_filter == "doctor":
            merged = [f for f in merged if f.facility_type == "doctor"]
        elif ft_filter == "clinic_and_doctor":
            merged = [f for f in merged if f.facility_type in ("clinic", "doctor")]

        if specialty and specialty.lower() != "all":
            spec_l = specialty.lower()
            merged = [
                f
                for f in merged
                if any(spec_l in s.lower() for s in f.specialties) or spec_l in f.name.lower()
            ]

        merged.sort(key=lambda x: (x.distance_km, not x.emergency_capable))
        top_candidates = merged[:50]

        # Single fast OSRM Table call for the closest 25 candidates
        road_batch = top_candidates[:25]
        if road_batch:
            destinations = [
                (f.lat, f.lng) for f in road_batch if f.lat is not None and f.lng is not None
            ]
            if destinations:
                road_map = await _get_road_distances(user_lat, user_lng, destinations)
                for idx, (road_km, drive_mins) in road_map.items():
                    if idx < len(road_batch):
                        road_batch[idx].distance_km = road_km
                        road_batch[idx].distance_type = "road"
                        road_batch[idx].drive_time_mins = drive_mins

        top_candidates = [f for f in top_candidates if f.distance_km <= search_radius * 1.4]
        return sorted(top_candidates, key=lambda x: (x.distance_km, not x.emergency_capable))

    async def get_nearby_ambulances(self, location: GeoLocation) -> List[AmbulanceService]:
        """Return verified Indian national emergency helplines plus real hospital emergency desks."""
        services: List[AmbulanceService] = [
            AmbulanceService(
                id="in-helpline-112",
                provider_name="112 India National Emergency Response (ERSS)",
                estimated_arrival_mins=None,
                is_available=True,
                contact_number="112",
                vehicle_type="Centralized Police / Medical / Fire Emergency Dispatch",
                service_scope="national_helpline",
            ),
            AmbulanceService(
                id="in-helpline-108",
                provider_name="108 Free Emergency Ambulance Service",
                estimated_arrival_mins=None,
                is_available=True,
                contact_number="108",
                vehicle_type="State ALS & BLS Paramedic Ambulance Fleet",
                service_scope="national_helpline",
            ),
            AmbulanceService(
                id="in-helpline-102",
                provider_name="102 National Ambulance (Maternal & Infant)",
                estimated_arrival_mins=None,
                is_available=True,
                contact_number="102",
                vehicle_type="Patient Transport & Maternal Emergency Ambulance",
                service_scope="national_helpline",
            ),
        ]

        hospitals = await self.get_nearby_hospitals(
            location, radius_km=10.0, facility_type="hospital"
        )
        for hosp in hospitals:
            if hosp.emergency_capable and hosp.contact_number:
                services.append(
                    AmbulanceService(
                        id=f"desk-{hosp.id}",
                        provider_name=f"{hosp.name} (Emergency Desk)",
                        estimated_arrival_mins=hosp.drive_time_mins
                        or max(5, int(hosp.distance_km * 2.5 + 3)),
                        is_available=True,
                        contact_number=hosp.contact_number,
                        vehicle_type="Hospital Emergency & Trauma Reception",
                        service_scope="hospital_desk",
                        distance_km=hosp.distance_km,
                    )
                )
            if len(services) >= 12:
                break

        return services

    async def get_nearby_pharmacies(
        self, location: GeoLocation, radius_km: float = 15.0
    ):
        from app.schemas.pharmacy_discovery import PharmacyResult
        from app.models.pharmacy import Pharmacy, PharmacyVerificationStatus

        user_lat = location.lat
        user_lng = location.lng
        search_radius = max(1.0, min(50.0, radius_km))

        async with AsyncSessionLocal() as db:
            db_pharms = (
                await db.execute(
                    select(Pharmacy).where(
                        Pharmacy.verification_status == PharmacyVerificationStatus.ACTIVE
                    )
                )
            ).scalars().all()

        async with httpx.AsyncClient(verify=False, timeout=4.2, headers=POI_HEADERS) as client:
            poi_batches = await asyncio.gather(
                self._query_arcgis_pois(client, user_lat, user_lng, search_radius, "Pharmacy", 50),
                self._query_nominatim_pois(client, user_lat, user_lng, search_radius, "pharmacy", 40),
                self._query_nominatim_pois(client, user_lat, user_lng, search_radius, "medical store", 30),
                self._query_photon_pois(client, user_lat, user_lng, search_radius, "pharmacy", 30),
                return_exceptions=True,
            )

        now_utc = datetime.now(timezone.utc)
        facilities: List[PharmacyResult] = []
        seen_coords: set[tuple[str, int, int]] = set()

        # 1. Include Eucrasia active partner pharmacies within radius first
        for p in db_pharms:
            dist = haversine_distance(user_lat, user_lng, p.lat, p.lng)
            if dist <= search_radius:
                norm = _normalize_name(p.name)
                seen_coords.add((norm, round(p.lat * 600), round(p.lng * 600)))
                facilities.append(
                    PharmacyResult(
                        id=str(p.id),
                        name=p.name,
                        address=p.address,
                        distance_km=dist,
                        distance_type="straight_line",
                        phone=p.phone,
                        opening_hours=p.operating_hours,
                        is_open_now=True,
                        is_24_7=p.is_24_7,
                        lat=p.lat,
                        lng=p.lng,
                        last_checked=now_utc,
                        verification_status="ACTIVE_PARTNER",
                        source="eucrasia_partner",
                    )
                )

        # 2. Merge all live pharmacies / medical shops, keeping distinct branches (~160m apart)
        for batch in poi_batches:
            if not isinstance(batch, list):
                continue
            for item in batch:
                name = item["name"]
                norm = _normalize_name(name)
                if not norm:
                    continue
                lat_p = item["lat"]
                lon_p = item["lng"]
                grid_key = (norm, round(lat_p * 600), round(lon_p * 600))
                if grid_key in seen_coords:
                    continue
                if any(
                    _normalize_name(f.name) == norm
                    and haversine_distance(lat_p, lon_p, f.lat, f.lng) < 0.25
                    for f in facilities
                ):
                    continue
                seen_coords.add(grid_key)

                dist = haversine_distance(user_lat, user_lng, lat_p, lon_p)
                if dist > search_radius * 1.15:
                    continue

                nl = name.lower()
                is_24_7 = "24" in nl or "24/7" in nl
                facilities.append(
                    PharmacyResult(
                        id=item["id"],
                        name=name,
                        address=item.get("address") or f"Coordinates {lat_p:.4f}, {lon_p:.4f}",
                        distance_km=dist,
                        distance_type="straight_line",
                        phone=item.get("phone"),
                        opening_hours="24/7" if is_24_7 else None,
                        is_open_now=True if is_24_7 else None,
                        is_24_7=is_24_7,
                        lat=lat_p,
                        lng=lon_p,
                        last_checked=now_utc,
                        verification_status="DISCOVERED",
                        source=item.get("source", "live_poi"),
                    )
                )

        facilities.sort(key=lambda x: x.distance_km)
        top_pharmacies = facilities[:60]

        # Enrich closest 25 pharmacies with actual road distance & driving ETA
        road_batch = top_pharmacies[:25]
        if road_batch:
            road_map = await _get_road_distances(
                user_lat, user_lng, [(f.lat, f.lng) for f in road_batch]
            )
            for idx, (road_km, drive_mins) in road_map.items():
                if idx < len(road_batch):
                    road_batch[idx].distance_km = road_km
                    road_batch[idx].distance_type = "road"
                    road_batch[idx].drive_time_mins = drive_mins

        return sorted(
            [f for f in top_pharmacies if f.distance_km <= search_radius * 1.35],
            key=lambda x: x.distance_km,
        )
