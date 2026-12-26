from fastapi import APIRouter, Depends, Response, Request, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
import secrets
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests

from app.db.session import get_db
from app.core.config import get_settings
from app.schemas.auth import (
    LoginRequest, TokenResponse, RefreshRequest, PractitionerResponse, GoogleLoginRequest,
    RequestOTPRequest, VerifyOTPRequest, AuthUserResponse
)
from app.schemas.practitioner import PractitionerRegisterRequest, PractitionerProfileResponse
from app.services.auth_service import authenticate_practitioner, get_practitioner_by_id
from app.services.otp_service import set_login_otp, verify_login_otp
from app.services.email_service import send_otp_email
from app.core.security import verify_token, create_access_token, create_refresh_token, hash_password
from app.core.exceptions import AuthenticationError
from app.models.practitioner import Practitioner
from app.models.delivery_partner import DeliveryPartner, DeliveryPartnerStatus
from app.models.rhm_emergency_contact import RHMEmergencyContact

router = APIRouter()


def _set_role_cookies(
    response: Response,
    role: str,
    access_token: str,
    refresh_token: str,
    max_age: int = 31536000,
) -> None:
    response.set_cookie(key="access_token", value=access_token, httponly=True, samesite="lax", max_age=max_age)
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, samesite="lax", max_age=max_age)
    if role == "caregiver":
        response.set_cookie(key="caregiver_token", value=access_token, httponly=True, samesite="lax", max_age=max_age)
    elif role == "delivery_partner":
        response.set_cookie(key="partner_token", value=access_token, httponly=True, samesite="lax", max_age=max_age)
    else:
        response.set_cookie(key="practitioner_token", value=access_token, httponly=True, samesite="lax", max_age=max_age)


async def get_current_practitioner(request: Request, db: AsyncSession = Depends(get_db)) -> PractitionerResponse:
    auth_header = request.headers.get("Authorization")
    token = None

    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1]
    else:
        token = request.cookies.get("practitioner_token") or request.cookies.get("access_token")

    if not token:
        raise AuthenticationError("Not authenticated")

    try:
        payload = verify_token(token)
        if payload.get("type") != "access":
            raise AuthenticationError("Invalid token type")
        if payload.get("role") in ("caregiver", "delivery_partner"):
            raise AuthenticationError("Practitioner credentials required")

        request.state.token_payload = payload
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token payload")

        practitioner = await get_practitioner_by_id(db, user_id)
        return PractitionerResponse.model_validate(practitioner)
    except Exception as e:
        raise AuthenticationError(str(e))


@router.post("/register", response_model=PractitionerProfileResponse, status_code=201)
async def register(reg: PractitionerRegisterRequest, db: AsyncSession = Depends(get_db)):
    clean_email = str(reg.email).strip().lower()
    result = await db.execute(select(Practitioner).where(Practitioner.email == clean_email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    practitioner = Practitioner(
        email=clean_email,
        hashed_password=hash_password(reg.password),
        full_name=reg.full_name.strip(),
        verification_status="pending",
        onboarding_complete=False,
    )
    db.add(practitioner)
    await db.commit()
    await db.refresh(practitioner)
    return practitioner


@router.post("/login", response_model=TokenResponse)
async def login(login_req: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    tokens = await authenticate_practitioner(db, login_req)
    _set_role_cookies(response, tokens.role or "practitioner", tokens.access_token, tokens.refresh_token, max_age=3600 * 24 * 7)
    return tokens


@router.post("/google-login", response_model=TokenResponse)
async def google_login(login_req: GoogleLoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    try:
        if login_req.credential.startswith("mock_google_token_for_"):
            if settings.ENVIRONMENT != "development":
                raise HTTPException(status_code=403, detail="Mock OAuth tokens are disabled outside development")
            mock_email = login_req.credential.replace("mock_google_token_for_", "", 1)
            id_info = {"email": mock_email, "name": mock_email.split("@")[0]}
        else:
            client_id = settings.GOOGLE_CLIENT_ID or None
            id_info = id_token.verify_oauth2_token(login_req.credential, google_requests.Request(), audience=client_id)

        email = id_info.get("email", "").strip().lower()
        if not email:
            raise HTTPException(status_code=400, detail="No email in Google token")

        full_name = id_info.get("name") or email.split("@")[0]
        role = (login_req.role or "practitioner").strip().lower()

        if role == "caregiver":
            user_id = email
            access_token = create_access_token(subject=user_id, role="caregiver", email=email, persistent=True)
            refresh_token = create_refresh_token(subject=user_id, role="caregiver", email=email)

        elif role == "delivery_partner":
            result = await db.execute(
                select(DeliveryPartner).where(
                    (DeliveryPartner.email == email) | (DeliveryPartner.phone == email)
                )
            )
            dp = result.scalars().first()
            if not dp:
                partner_phone = email[:20] if len(email) <= 20 else f"+91-{secrets.randbelow(9000000000) + 1000000000}"
                dp = DeliveryPartner(
                    full_name=full_name or email.split("@")[0],
                    phone=partner_phone,
                    email=email,
                    password_hash=hash_password(secrets.token_urlsafe(24)),
                    status=DeliveryPartnerStatus.ACTIVE if settings.ENVIRONMENT == "development" else DeliveryPartnerStatus.PENDING,
                    service_radius_km=15.0,
                    current_workload=0,
                    max_concurrent_deliveries=3,
                )
                db.add(dp)
                await db.commit()
                await db.refresh(dp)

            user_id = str(dp.id)
            access_token = create_access_token(subject=user_id, role="delivery_partner", email=email, persistent=True)
            refresh_token = create_refresh_token(subject=user_id, role="delivery_partner", email=email)

        else:
            result = await db.execute(select(Practitioner).where(Practitioner.email == email))
            practitioner = result.scalars().first()
            if not practitioner:
                is_dev = settings.ENVIRONMENT == "development"
                practitioner = Practitioner(
                    email=email,
                    hashed_password=hash_password(secrets.token_urlsafe(24)),
                    full_name=full_name,
                    specialty="General Practitioner",
                    is_active=True,
                    verification_status="verified" if is_dev else "pending",
                    onboarding_complete=is_dev,
                )
                db.add(practitioner)
                await db.commit()
                await db.refresh(practitioner)

            user_id = str(practitioner.id)
            role = practitioner.role
            access_token = create_access_token(subject=user_id, role=role, email=email, persistent=True)
            refresh_token = create_refresh_token(subject=user_id, role=role, email=email)

        _set_role_cookies(response, role, access_token, refresh_token)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token, user_id=user_id, role=role)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Google token: {str(e)}")


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    try:
        refresh_token = request.cookies.get("refresh_token")
        if not refresh_token:
            try:
                body = await request.json()
                refresh_token = body.get("refresh_token")
            except Exception:
                pass

        if not refresh_token:
            raise AuthenticationError("No refresh token")

        payload = verify_token(refresh_token)
        if payload.get("type") != "refresh":
            raise AuthenticationError("Invalid token type")

        user_id = payload.get("sub")
        role = payload.get("role", "practitioner")
        email = payload.get("email")

        if role == "caregiver":
            access_token = create_access_token(subject=user_id, role="caregiver", email=email or user_id, persistent=True)
        elif role == "delivery_partner":
            dp = await db.get(DeliveryPartner, UUID(user_id))
            if not dp:
                raise AuthenticationError("Delivery partner not found")
            access_token = create_access_token(subject=str(dp.id), role="delivery_partner", email=dp.email, persistent=True)
        else:
            practitioner = await get_practitioner_by_id(db, user_id)
            role = practitioner.role
            access_token = create_access_token(subject=str(practitioner.id), role=role, email=practitioner.email)

        _set_role_cookies(response, role, access_token, refresh_token)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token, user_id=user_id, role=role)
    except Exception:
        raise AuthenticationError("Invalid refresh token")


@router.post("/logout")
async def logout(response: Response):
    for key in ("access_token", "refresh_token", "practitioner_token", "caregiver_token", "partner_token"):
        response.delete_cookie(key=key)
    return {"message": "Logged out successfully"}


@router.post("/otp/request")
async def request_login_otp(
    payload: RequestOTPRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    email = payload.email.strip().lower()
    role = payload.role.strip().lower()

    if role not in ["practitioner", "caregiver"]:
        raise HTTPException(status_code=400, detail="Invalid role specified. Must be 'practitioner' or 'caregiver'.")

    role_display = "Practitioner" if role == "practitioner" else "Caregiver / Emergency Contact"
    otp_code = set_login_otp(identifier=email, role=role)
    background_tasks.add_task(send_otp_email, to_email=email, otp_code=otp_code, role_title=role_display)

    return {
        "message": f"Verification OTP sent to {email}",
        "email": email,
        "role": role,
    }


@router.post("/otp/verify", response_model=TokenResponse)
async def verify_login_otp_endpoint(
    payload: VerifyOTPRequest,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    settings = get_settings()
    email = payload.email.strip().lower()
    role = payload.role.strip().lower()
    plain_otp = payload.otp.strip()

    is_valid = verify_login_otp(identifier=email, role=role, plain_otp=plain_otp)
    if not is_valid:
        raise HTTPException(status_code=401, detail="Invalid or expired OTP. Please request a new code.")

    if role == "caregiver":
        user_id = email
        access_token = create_access_token(subject=user_id, role="caregiver", email=email, persistent=True)
        refresh_token = create_refresh_token(subject=user_id, role="caregiver", email=email)
        _set_role_cookies(response, "caregiver", access_token, refresh_token)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token, user_id=user_id, role="caregiver")
    else:
        result = await db.execute(select(Practitioner).where(Practitioner.email == email))
        practitioner = result.scalars().first()

        if not practitioner:
            is_dev = settings.ENVIRONMENT == "development"
            practitioner = Practitioner(
                email=email,
                hashed_password=hash_password(secrets.token_urlsafe(24)),
                full_name=email.split("@")[0].capitalize(),
                specialty="General Practitioner",
                is_active=True,
                verification_status="verified" if is_dev else "pending",
                onboarding_complete=is_dev,
            )
            db.add(practitioner)
            await db.commit()
            await db.refresh(practitioner)

        access_token = create_access_token(
            subject=str(practitioner.id), role=practitioner.role, email=practitioner.email, persistent=True
        )
        refresh_token = create_refresh_token(
            subject=str(practitioner.id), role=practitioner.role, email=practitioner.email
        )
        _set_role_cookies(response, practitioner.role, access_token, refresh_token)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user_id=str(practitioner.id),
            role=practitioner.role,
        )


@router.get("/me", response_model=AuthUserResponse)
async def get_me(request: Request, db: AsyncSession = Depends(get_db)):
    auth_header = request.headers.get("Authorization")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1]
    else:
        token = (
            request.cookies.get("access_token")
            or request.cookies.get("practitioner_token")
            or request.cookies.get("caregiver_token")
            or request.cookies.get("partner_token")
        )

    if not token:
        raise AuthenticationError("Not authenticated")

    try:
        payload = verify_token(token)
        user_id = payload.get("sub", "")
        role = payload.get("role", "practitioner")
        email = payload.get("email", "")

        if role == "caregiver":
            resolved_email = email or (user_id.replace("caregiver_", "") if "@" in user_id else "")
            name = resolved_email.split("@")[0] if resolved_email else "Caregiver"
            if resolved_email:
                res = await db.execute(select(RHMEmergencyContact).where(RHMEmergencyContact.email == resolved_email))
                contact = res.scalars().first()
                if contact:
                    name = contact.name
            return AuthUserResponse(
                id=user_id,
                email=resolved_email or "caregiver@eucrasia.local",
                full_name=name,
                role="caregiver",
                is_active=True,
            )
        elif role == "delivery_partner":
            dp = await db.get(DeliveryPartner, UUID(user_id))
            if not dp:
                raise AuthenticationError("Delivery partner not found")
            return AuthUserResponse(
                id=str(dp.id),
                email=dp.email or f"{dp.phone}@partner.eucrasia.local",
                full_name=dp.full_name,
                role="delivery_partner",
                is_active=True,
            )
        else:
            practitioner = await get_practitioner_by_id(db, user_id)
            return AuthUserResponse(
                id=str(practitioner.id),
                email=practitioner.email,
                full_name=practitioner.full_name,
                role=practitioner.role,
                is_active=practitioner.is_active,
            )
    except Exception as e:
        raise AuthenticationError(str(e))


@router.post("/super-admin/verify-mfa", response_model=TokenResponse)
async def verify_mfa(
    mfa_code: str,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(get_current_practitioner),
):
    """After initial login, Super Admin must verify MFA to get elevated token."""
    from app.models.super_admin import MFAConfig
    from app.core.security import verify_totp

    if current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Not a Super Admin")

    result = await db.execute(
        select(MFAConfig).where(MFAConfig.user_id == current_user.id, MFAConfig.is_enabled == True)
    )
    mfa_config = result.scalar_one_or_none()

    if not mfa_config:
        raise HTTPException(status_code=400, detail="MFA not configured")

    if not verify_totp(mfa_config.secret_encrypted, mfa_code):
        from app.services.audit_service import log_audit_event
        await log_audit_event(
            db, event_type="super_admin.mfa_failed",
            actor_id=current_user.id, actor_type="super_admin",
            ip_address=request.client.host if request.client else None,
        )
        await db.commit()
        raise HTTPException(status_code=401, detail="Invalid MFA code")

    from app.models.permission import ROLE_PERMISSIONS
    perms = [p.value for p in ROLE_PERMISSIONS.get("super_admin", frozenset())]
    access_token = create_access_token(
        subject=str(current_user.id), role="super_admin",
        permissions=perms, mfa_verified=True, email=current_user.email,
    )
    refresh_token = create_refresh_token(subject=str(current_user.id), role="super_admin", email=current_user.email)

    response.set_cookie(key="access_token", value=access_token, httponly=True, samesite="strict", secure=True)
    response.set_cookie(key="practitioner_token", value=access_token, httponly=True, samesite="strict", secure=True)
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, samesite="strict", secure=True)

    from app.services.audit_service import log_audit_event
    await log_audit_event(
        db, event_type="super_admin.mfa_verified",
        actor_id=current_user.id, actor_type="super_admin",
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_token, user_id=str(current_user.id), role="super_admin")
