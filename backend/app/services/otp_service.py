"""
OTP Service for Eucrasia.
Supports:
1. Delivery verification: Pickup OTP & Delivery OTP.
2. In-memory ephemeral OTPs for Practitioner & Caregiver Email Login:
   - Fresh 6-digit OTP generated each time.
   - Stored strictly in-memory (never persisted to DB).
   - Removed immediately upon single verification or expiration (10 min).
"""
import hashlib
import secrets
from datetime import datetime, timezone, timedelta
from typing import Dict, Any

from app.db.datetime_utils import ensure_utc

# In-memory ephemeral store for active login OTPs
# Format: { f"{role}:{email}": {"hash": str, "expires_at": datetime, "attempts": int} }
_EPHEMERAL_OTPS: Dict[str, Dict[str, Any]] = {}

# OTP configuration
OTP_LENGTH = 6
OTP_EXPIRY_MINUTES = 15
MAX_OTP_ATTEMPTS = 5


def generate_otp() -> tuple[str, str]:
    """
    Generate a cryptographically secure 6-digit OTP.
    Returns: (plaintext_otp, hashed_otp)
    """
    otp = "".join([str(secrets.randbelow(10)) for _ in range(OTP_LENGTH)])
    hashed = _hash_otp(otp)
    return otp, hashed


def set_login_otp(identifier: str, role: str) -> str:
    """
    Generate a new OTP for email login, saving only the hash in-memory.
    Overwrites any existing OTP for this email/role (no storing multiple OTPs).
    Returns the plain OTP to be sent via email.
    """
    key = f"{role.lower().strip()}:{identifier.lower().strip()}"
    plain_otp, hashed = generate_otp()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRY_MINUTES)
    
    _EPHEMERAL_OTPS[key] = {
        "hash": hashed,
        "expires_at": expires_at,
        "attempts": 0
    }
    return plain_otp


def verify_login_otp(identifier: str, role: str, plain_otp: str) -> bool:
    """
    Verify the login OTP against the ephemeral in-memory hash.
    On success or max attempts or expiry, removes the OTP completely.
    """
    key = f"{role.lower().strip()}:{identifier.lower().strip()}"
    record = _EPHEMERAL_OTPS.get(key)
    
    if not record:
        return False
        
    # Check expiration
    if datetime.now(timezone.utc) > record["expires_at"]:
        _EPHEMERAL_OTPS.pop(key, None)
        return False
        
    # Check attempts
    if record["attempts"] >= MAX_OTP_ATTEMPTS:
        _EPHEMERAL_OTPS.pop(key, None)
        return False
        
    record["attempts"] += 1
    
    # Constant-time comparison
    if verify_otp(plain_otp.strip(), record["hash"]):
        # Once verified, delete immediately so it cannot be reused
        _EPHEMERAL_OTPS.pop(key, None)
        return True
        
    return False


def verify_otp(plain_otp: str, stored_hash: str) -> bool:
    """Verify a plaintext OTP against its stored hash. Constant-time comparison."""
    computed = _hash_otp(plain_otp)
    return secrets.compare_digest(computed, stored_hash)


def is_otp_expired(generated_at: datetime | None) -> bool:
    """Check if the OTP has expired based on generation timestamp."""
    if not generated_at:
        return True
    expiry = ensure_utc(generated_at) + timedelta(minutes=OTP_EXPIRY_MINUTES)
    return datetime.now(timezone.utc) > expiry


def hash_otp(otp: str) -> str:
    """SHA-256 hash of the OTP with a salt prefix."""
    salted = f"eucrasia_otp_{otp}"
    return hashlib.sha256(salted.encode()).hexdigest()


def _hash_otp(otp: str) -> str:
    return hash_otp(otp)
