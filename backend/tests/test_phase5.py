import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_get_hospitals_no_params(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/discovery/hospitals")
    assert resp.status_code == 422  # Missing lat/lng

@pytest.mark.asyncio
async def test_get_hospitals_valid(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/discovery/hospitals?lat=13.0827&lng=80.2707")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert "distance_km" in data[0]

@pytest.mark.asyncio
async def test_get_hospitals_specialty_filter(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/discovery/hospitals?lat=13.0&lng=80.0&specialty=Neurology")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["name"] == "NeuroSpine Advanced Institute"

@pytest.mark.asyncio
async def test_get_ambulances(async_client: AsyncClient):
    resp = await async_client.get("/api/v1/discovery/ambulances?lat=13.0&lng=80.0")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert "estimated_arrival_mins" in data[0]