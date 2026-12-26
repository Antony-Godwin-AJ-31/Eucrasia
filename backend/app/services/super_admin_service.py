from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.super_admin import MFAConfig, MFAMethod
from app.models.practitioner import Practitioner, PractitionerRole
from app.models.system_config import SystemConfig, FeatureFlag
from app.core.security import generate_totp_secret, verify_totp


async def generate_mfa_setup(db: AsyncSession, user_id: UUID) -> dict:
    """Generates a new TOTP secret for a Super Admin."""
    user = await db.get(Practitioner, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    secret = generate_totp_secret()
    
    # Store or update the MFA config as disabled until verified
    result = await db.execute(select(MFAConfig).where(MFAConfig.user_id == user_id))
    mfa_config = result.scalar_one_or_none()
    
    if mfa_config:
        mfa_config.secret_encrypted = secret
        mfa_config.is_enabled = False
    else:
        mfa_config = MFAConfig(
            user_id=user_id,
            method=MFAMethod.TOTP,
            secret_encrypted=secret,
            is_enabled=False
        )
        db.add(mfa_config)
    
    await db.commit()
    
    issuer = "Eucrasia Platform"
    provisioning_uri = f"otpauth://totp/{issuer}:{user.email}?secret={secret}&issuer={issuer}"
    
    return {
        "secret": secret,
        "provisioning_uri": provisioning_uri,
        "backup_codes": [] # simplified for now
    }


async def verify_and_enable_mfa(db: AsyncSession, user_id: UUID, code: str) -> bool:
    """Verifies TOTP and enables MFA."""
    result = await db.execute(select(MFAConfig).where(MFAConfig.user_id == user_id))
    mfa_config = result.scalar_one_or_none()
    
    if not mfa_config or mfa_config.is_enabled:
        raise HTTPException(status_code=400, detail="MFA setup not pending")
        
    if verify_totp(mfa_config.secret_encrypted, code):
        mfa_config.is_enabled = True
        await db.commit()
        return True
    
    return False


async def update_user_role(db: AsyncSession, target_user_id: UUID, new_role: PractitionerRole) -> Practitioner:
    """Changes a user's role (Super Admin only)."""
    user = await db.get(Practitioner, target_user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.role = new_role.value
    await db.commit()
    await db.refresh(user)
    return user


async def get_system_configs(db: AsyncSession) -> list[SystemConfig]:
    result = await db.execute(select(SystemConfig))
    return list(result.scalars().all())


async def set_system_config(db: AsyncSession, key: str, value: dict, user_id: UUID) -> SystemConfig:
    result = await db.execute(select(SystemConfig).where(SystemConfig.config_key == key))
    config = result.scalar_one_or_none()
    
    if config:
        config.config_value = value
        config.updated_by = user_id
    else:
        config = SystemConfig(config_key=key, config_value=value, updated_by=user_id)
        db.add(config)
        
    await db.commit()
    await db.refresh(config)
    return config
