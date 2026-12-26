from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.auth import PractitionerResponse, MFASetupResponse, MFAVerifyRequest
from app.services.rbac import require_super_admin, require_permissions
from app.models.permission import Permission
from app.models.practitioner import PractitionerRole
from app.services.super_admin_service import (
    generate_mfa_setup,
    verify_and_enable_mfa,
    update_user_role,
    get_system_configs,
    set_system_config
)
from app.services.audit_service import log_audit_event
from app.core.cache import app_cache
from pydantic import BaseModel

router = APIRouter()

# ── MFA Setup for Super Admins (Requires Super Admin role, but not MFA verified yet) ──
@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_permissions(Permission.SYSTEM_READ))
):
    if current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only Super Admins can setup MFA")
    
    result = await generate_mfa_setup(db, current_user.id)
    
    await log_audit_event(
        db, event_type="mfa.setup_initiated",
        actor_id=current_user.id, actor_type="super_admin",
        target_type="practitioner", target_id=current_user.id,
        action="configure",
        ip_address=request.client.host if request.client else None
    )
    await db.commit()
    return result


@router.post("/mfa/enable")
async def enable_mfa(
    req: MFAVerifyRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_permissions(Permission.SYSTEM_READ))
):
    if current_user.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only Super Admins can enable MFA")
    
    success = await verify_and_enable_mfa(db, current_user.id, req.totp_code)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid TOTP code")
        
    await log_audit_event(
        db, event_type="mfa.enabled",
        actor_id=current_user.id, actor_type="super_admin",
        target_type="practitioner", target_id=current_user.id,
        action="enable",
        ip_address=request.client.host if request.client else None
    )
    await db.commit()
    return {"message": "MFA enabled successfully"}


class RoleUpdateRequest(BaseModel):
    role: PractitionerRole

@router.put("/users/{user_id}/role")
async def change_user_role(
    user_id: UUID,
    req: RoleUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_super_admin())
):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot change your own role")
        
    user = await update_user_role(db, user_id, req.role)
    
    await log_audit_event(
        db, event_type="user.role_changed",
        actor_id=current_user.id, actor_type="super_admin",
        target_type="practitioner", target_id=user_id,
        action="update",
        new_value={"role": req.role.value},
        ip_address=request.client.host if request.client else None
    )
    await db.commit()
    return {"message": "Role updated"}


@router.get("/configs")
async def get_all_system_configs(
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_super_admin())
):
    cache_key = "admin:system_configs"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    configs = await get_system_configs(db)
    await app_cache.set(cache_key, configs, ttl_seconds=3600)
    return configs

@router.put("/configs/{key}")
async def update_config(
    key: str,
    req: Request,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_super_admin())
):
    body = await req.json()
    config_value = body.get("config_value")
    
    config = await set_system_config(db, key, config_value, current_user.id)
    
    # Invalidate cached system configs
    await app_cache.delete("admin:system_configs")

    await log_audit_event(
        db, event_type="config.updated",
        actor_id=current_user.id, actor_type="super_admin",
        target_type="config", target_id=config.id,
        action="update",
        new_value=config_value,
        ip_address=req.client.host if req.client else None
    )
    await db.commit()
    return config

@router.get("/audit")
async def get_audit_logs(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: PractitionerResponse = Depends(require_super_admin())
):
    from app.models.audit_event import AuditEvent
    from sqlalchemy import select
    
    result = await db.execute(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(min(limit, 200))
    )
    return list(result.scalars().all())
