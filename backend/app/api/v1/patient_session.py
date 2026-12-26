from fastapi import APIRouter, Depends, Response, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.models.patient_session import PatientSession
from app.schemas.patient_session import SessionInitResponse, SessionMeResponse
from app.services.patient_session_service import create_patient_session, get_valid_session, invalidate_session
from app.core.exceptions import AuthenticationError

router = APIRouter()


async def get_or_create_patient_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> PatientSession:
    """Resolve current PatientSession from cookie, or create a persistent one and set cookie."""
    token = request.cookies.get("eucrasia_session")
    if token:
        try:
            return await get_valid_session(db, token)
        except AuthenticationError:
            pass

    session, raw_token = await create_patient_session(db)
    response.set_cookie(
        key="eucrasia_session",
        value=raw_token,
        httponly=True,
        samesite="lax",
        max_age=30 * 24 * 3600,
    )
    return session


async def get_current_patient_session_id(
    session: PatientSession = Depends(get_or_create_patient_session),
) -> str:
    """Return canonical PatientSession UUID string for RHM and patient-scoped modules."""
    return str(session.id)


@router.post("/init", response_model=SessionInitResponse)
async def init_session(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    # Reuse active valid session if present instead of silently orphan-replacing prior records
    token = request.cookies.get("eucrasia_session")
    if token:
        try:
            existing = await get_valid_session(db, token)
            return SessionInitResponse(session_id=str(existing.id))
        except AuthenticationError:
            pass

    session, raw_token = await create_patient_session(db)
    response.set_cookie(
        key="eucrasia_session",
        value=raw_token,
        httponly=True,
        samesite="lax",
        max_age=30 * 24 * 3600,
    )
    return SessionInitResponse(session_id=str(session.id))


@router.get("/me", response_model=SessionMeResponse)
async def get_session_me(request: Request, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get("eucrasia_session")
    if not token:
        raise AuthenticationError("No session token provided")

    session = await get_valid_session(db, token)
    return SessionMeResponse(
        session_id=str(session.id),
        expires_at=session.expires_at,
        locale=session.locale,
        metadata_=session.metadata_,
    )


@router.delete("")
async def delete_session(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get("eucrasia_session")
    if token:
        try:
            await invalidate_session(db, token)
        except AuthenticationError:
            pass

    response.delete_cookie(key="eucrasia_session")
    return {"message": "Session deleted"}
