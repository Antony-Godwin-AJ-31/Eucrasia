from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.practitioner import Practitioner
from app.schemas.auth import LoginRequest, TokenResponse
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.core.exceptions import AuthenticationError, NotFoundError

async def authenticate_practitioner(db: AsyncSession, login_req: LoginRequest) -> TokenResponse:
    clean_email = str(login_req.email).strip().lower()
    result = await db.execute(select(Practitioner).where(Practitioner.email == clean_email))
    practitioner = result.scalar_one_or_none()

    
    if not practitioner or not verify_password(login_req.password, practitioner.hashed_password):
        raise AuthenticationError("Invalid email or password")
    
    if not practitioner.is_active:
        raise AuthenticationError("Account is inactive")
        
    practitioner.last_login_at = datetime.now(timezone.utc)
    await db.commit()
    
    access_token = create_access_token(
        subject=str(practitioner.id),
        role=practitioner.role,
        email=practitioner.email,
    )
    refresh_token = create_refresh_token(
        subject=str(practitioner.id),
        role=practitioner.role,
        email=practitioner.email,
    )
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=str(practitioner.id),
        role=practitioner.role,
    )

from uuid import UUID

async def get_practitioner_by_id(db: AsyncSession, practitioner_id: str) -> Practitioner:
    result = await db.execute(select(Practitioner).where(Practitioner.id == UUID(practitioner_id)))
    practitioner = result.scalar_one_or_none()
    if not practitioner:
        raise NotFoundError("Practitioner not found")
    return practitioner
