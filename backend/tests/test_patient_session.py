import pytest

@pytest.mark.asyncio
async def test_session_init(async_client):
    response = await async_client.post("/api/v1/session/init")
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert response.cookies.get("eucrasia_session") is not None

@pytest.mark.asyncio
async def test_session_me_without_cookie(async_client):
    response = await async_client.get("/api/v1/session/me")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_session_me_with_cookie(async_client):
    init_resp = await async_client.post("/api/v1/session/init")
    cookie = init_resp.cookies.get("eucrasia_session")
    
    response = await async_client.get("/api/v1/session/me", cookies={"eucrasia_session": cookie})
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
