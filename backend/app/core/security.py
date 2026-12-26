from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
import secrets
import hashlib
import hmac
from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()

def create_access_token(
    subject: str,
    role: str,
    permissions: list[str] | None = None,
    mfa_verified: bool = False,
    persistent: bool = False,
    email: str | None = None,
) -> str:
    if persistent or role == "caregiver":
        # Persistent sessions for caregivers / remember-me: 365 days (until manual logout)
        expire = datetime.now(timezone.utc) + timedelta(days=365)
    elif role == "super_admin":
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "sub": subject,
        "role": role,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "mfa_verified": mfa_verified,
    }
    if email:
        to_encode["email"] = email.strip().lower()
    if permissions is not None:
        to_encode["permissions"] = permissions
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(subject: str, role: str | None = None, email: str | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"sub": subject, "type": "refresh", "exp": expire, "iat": datetime.now(timezone.utc)}
    if role:
        to_encode["role"] = role
    if email:
        to_encode["email"] = email.strip().lower()
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def verify_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise ValueError("Invalid token")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_session_token() -> str:
    raw_token = secrets.token_urlsafe(32)
    sig = hmac.new(settings.SESSION_SECRET.encode(), raw_token.encode(), hashlib.sha256).hexdigest()
    return f"{raw_token}.{sig}"

def verify_session_token(token: str) -> bool:
    try:
        raw_token, sig = token.split(".")
        expected_sig = hmac.new(settings.SESSION_SECRET.encode(), raw_token.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expected_sig)
    except ValueError:
        return False

def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

import pyotp

def generate_totp_secret() -> str:
    return pyotp.random_base32()

def verify_totp(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)
