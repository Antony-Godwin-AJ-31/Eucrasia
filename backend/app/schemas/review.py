from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

class ReviewCreate(BaseModel):
    booking_id: str
    rating: int = Field(ge=1, le=5)
    comment: str | None = None

class ReviewResponse(BaseModel):
    id: UUID
    booking_id: UUID
    patient_session_id: UUID
    practitioner_id: UUID
    rating: int
    comment: str | None
    created_at: datetime
    
    model_config = {"from_attributes": True}
