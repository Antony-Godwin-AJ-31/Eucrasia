from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.patient_session import PatientSession
from app.core.security import create_session_token, hash_session_token, verify_session_token
from app.core.config import get_settings
from app.core.exceptions import AuthenticationError

settings = get_settings()

async def create_patient_session(db: AsyncSession) -> tuple[PatientSession, str]:
    raw_token = create_session_token()
    token_hash = hash_session_token(raw_token)
    
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.SESSION_TOKEN_EXPIRE_DAYS)
    
    session = PatientSession(
        session_token_hash=token_hash,
        expires_at=expires_at,
        last_active_at=datetime.now(timezone.utc)
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    
    return session, raw_token

async def get_valid_session(db: AsyncSession, raw_token: str) -> PatientSession:
    if not verify_session_token(raw_token):
        raise AuthenticationError("Invalid session token format")
        
    token_hash = hash_session_token(raw_token)
    result = await db.execute(select(PatientSession).where(PatientSession.session_token_hash == token_hash))
    session = result.scalar_one_or_none()
    
    if not session:
        raise AuthenticationError("Session not found")
        
    expires_at = session.expires_at.replace(tzinfo=timezone.utc) if session.expires_at.tzinfo is None else session.expires_at
    if not session.is_active or expires_at < datetime.now(timezone.utc):
        raise AuthenticationError("Session expired or inactive")
        
    session.last_active_at = datetime.now(timezone.utc)
    await db.commit()
    
    return session

async def invalidate_session(db: AsyncSession, raw_token: str) -> None:
    session = await get_valid_session(db, raw_token)
    session.is_active = False
    await db.commit()
