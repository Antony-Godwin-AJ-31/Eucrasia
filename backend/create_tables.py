import asyncio
from app.db.session import engine
from app.db.base import Base
# ensure all models are imported
from app.models import *

async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully.")

asyncio.run(create_tables())