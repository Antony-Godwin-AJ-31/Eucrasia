import asyncio
from app.services.discovery.live_provider import LiveDiscoveryProvider
from app.schemas.discovery import GeoLocation

async def test():
    provider = LiveDiscoveryProvider()
    loc = GeoLocation(lat=13.0067, lng=80.2571) # Adyar
    hospitals = await provider.get_nearby_hospitals(loc, radius_km=10.0)
    print(f"Total found: {len(hospitals)}")
    for h in hospitals[:10]:
        print(f"{h.name} - {h.distance_km}km")

asyncio.run(test())
