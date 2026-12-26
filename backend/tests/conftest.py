import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough"
os.environ["SESSION_SECRET"] = "test-session-secret-that-is-long-enough"

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.core.config import get_settings
from app.models.practitioner import Practitioner
from app.core.security import hash_password

settings = get_settings()
# Override DB URL for tests
settings.DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(settings.DATABASE_URL, echo=False)
TestingSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def override_get_db():
    async with TestingSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

@pytest_asyncio.fixture(autouse=True)
async def init_test_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def test_db():
    async with TestingSessionLocal() as session:
        yield session

@pytest_asyncio.fixture
async def async_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

@pytest_asyncio.fixture
async def sample_practitioner(test_db):
    practitioner = Practitioner(
        email="test@eucrasia.com",
        hashed_password=hash_password("password123"),
        full_name="Test Practitioner"
    )
    test_db.add(practitioner)
    await test_db.commit()
    await test_db.refresh(practitioner)
    return practitioner
