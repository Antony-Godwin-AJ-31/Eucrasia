from pydantic import BaseModel
from datetime import datetime

class SessionInitResponse(BaseModel):
    session_id: str

class SessionMeResponse(BaseModel):
    session_id: str
    expires_at: datetime
    locale: str
    metadata_: dict | None = None
