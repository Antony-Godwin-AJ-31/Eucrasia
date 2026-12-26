import pytest
import pytest_asyncio
from httpx import AsyncClient
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

# We reuse conftest fixtures: async_client, db_session
# These test endpoints directly against the TestClient with in-memory DB.

@pytest.mark.asyncio
async def test_validate_prescription_no_session(async_client: AsyncClient):
    """Prescription validation requires a session cookie."""
    resp = await async_client.get("/api/v1/pharmacy/validate/00000000-0000-0000-0000-000000000001")
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_list_orders_no_session(async_client: AsyncClient):
    """Listing orders requires a session cookie."""
    resp = await async_client.get("/api/v1/pharmacy/orders")
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_place_order_no_session(async_client: AsyncClient):
    """Order placement requires a session cookie."""
    resp = await async_client.post("/api/v1/pharmacy/orders", json={
        "prescription_id": "00000000-0000-0000-0000-000000000001",
        "consultation_id": "00000000-0000-0000-0000-000000000001",
        "delivery_address": "123 Test St",
        "items": []
    })
    assert resp.status_code == 401

@pytest.mark.asyncio
async def test_validate_prescription_nonexistent(async_client: AsyncClient):
    """Validation of a non-existent prescription returns is_valid=False."""
    # First create a session
    init_resp = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    assert init_resp.status_code == 200
    cookie = init_resp.cookies.get("eucrasia_session")
    assert cookie is not None

    resp = await async_client.get(
        "/api/v1/pharmacy/validate/00000000-0000-0000-0000-000000000099",
        cookies={"eucrasia_session": cookie},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_valid"] == False
    assert "not found" in data["reason"].lower()

@pytest.mark.asyncio
async def test_orders_empty_for_new_session(async_client: AsyncClient):
    """A new patient session has no orders."""
    init_resp = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    cookie = init_resp.cookies.get("eucrasia_session")

    resp = await async_client.get("/api/v1/pharmacy/orders", cookies={"eucrasia_session": cookie})
    assert resp.status_code == 200
    assert resp.json() == []

@pytest.mark.asyncio
async def test_get_nonexistent_order(async_client: AsyncClient):
    """Getting a non-existent order returns 404."""
    init_resp = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    cookie = init_resp.cookies.get("eucrasia_session")

    resp = await async_client.get(
        "/api/v1/pharmacy/orders/00000000-0000-0000-0000-000000000099",
        cookies={"eucrasia_session": cookie},
    )
    assert resp.status_code == 404

@pytest.mark.asyncio
async def test_cancel_nonexistent_order(async_client: AsyncClient):
    """Cancelling a non-existent order returns 404."""
    init_resp = await async_client.post("/api/v1/session/init", json={"locale": "en"})
    cookie = init_resp.cookies.get("eucrasia_session")

    resp = await async_client.post(
        "/api/v1/pharmacy/orders/00000000-0000-0000-0000-000000000099/cancel",
        cookies={"eucrasia_session": cookie},
    )
    assert resp.status_code == 404
