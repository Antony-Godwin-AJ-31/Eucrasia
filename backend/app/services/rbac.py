from uuid import UUID
from typing import Sequence
from fastapi import Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.session import get_db
from app.api.v1.auth import get_current_practitioner
from app.schemas.auth import PractitionerResponse
from app.models.practitioner import PractitionerRole
from app.models.consultation import Consultation
from app.models.permission import Permission, ROLE_PERMISSIONS


def get_permissions_for_role(role: str) -> frozenset[Permission]:
    """Resolve role string to its permission set."""
    return ROLE_PERMISSIONS.get(role, frozenset())


def require_permissions(*required: Permission):
    """
    FastAPI dependency: checks that the current user's role grants
    ALL of the specified permissions. Server-side enforcement.
    """
    async def _guard(
        current_user: PractitionerResponse = Depends(get_current_practitioner),
    ) -> PractitionerResponse:
        user_perms = get_permissions_for_role(current_user.role)
        missing = set(required) - user_perms
        if missing:
            raise HTTPException(
                status_code=403,
                detail=f"Missing permissions: {', '.join(p.value for p in missing)}"
            )
        return current_user
    return _guard


def require_super_admin():
    """
    FastAPI dependency: requires SUPER_ADMIN role AND MFA verification.
    Used for sensitive Super Admin operations.
    """
    async def _guard(
        request: Request,
        current_user: PractitionerResponse = Depends(get_current_practitioner),
    ) -> PractitionerResponse:
        if current_user.role != PractitionerRole.SUPER_ADMIN.value:
            raise HTTPException(status_code=403, detail="Super Admin access required")

        # Check MFA claim in JWT
        token_payload = getattr(request.state, "token_payload", None)
        if token_payload and not token_payload.get("mfa_verified", False):
            raise HTTPException(
                status_code=403,
                detail="MFA verification required for Super Admin operations",
                headers={"X-MFA-Required": "true"},
            )
        return current_user
    return _guard


# ── Backward-compatible aliases ──

async def require_practitioner(
    current_user: PractitionerResponse = Depends(get_current_practitioner),
) -> PractitionerResponse:
    if current_user.role not in (
        PractitionerRole.PRACTITIONER.value,
        PractitionerRole.ADMIN.value,
        PractitionerRole.SUPER_ADMIN.value,
    ):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return current_user


async def require_admin(
    current_user: PractitionerResponse = Depends(get_current_practitioner),
) -> PractitionerResponse:
    if current_user.role not in (
        PractitionerRole.ADMIN.value,
        PractitionerRole.SUPER_ADMIN.value,
    ):
        raise HTTPException(status_code=403, detail="Admin permissions required")
    return current_user


async def require_case_access(
    case_id: UUID,
    current_user: PractitionerResponse = Depends(require_practitioner),
    db: AsyncSession = Depends(get_db),
) -> Consultation:
    result = await db.execute(select(Consultation).where(Consultation.id == case_id))
    consultation = result.scalar_one_or_none()

    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")

    # Super Admin and Admin can access any case
    if current_user.role in (PractitionerRole.ADMIN.value, PractitionerRole.SUPER_ADMIN.value):
        return consultation

    if consultation.assigned_practitioner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this case")

    return consultation
