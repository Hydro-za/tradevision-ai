"""
Password hashing and JWT issuance/verification.

Password hashing uses `bcrypt` directly rather than passlib's CryptContext.
passlib has had no release since 2020, is confirmed unmaintained, and its
reliance on Python's deprecated stdlib `crypt` module will break outright
on Python 3.13 (see https://github.com/fastapi/fastapi/discussions/11773,
where FastAPI's own maintainers recommend exactly this migration). Since
we've only ever used a single hashing scheme, CryptContext's main
value-add — multi-scheme migration support — was unused anyway.

bcrypt's 72-byte input limit applies identically either way (passlib's
"bcrypt" scheme calls the same underlying library, unmodified) — this is
not a behavior change, just a dependency removal.
"""
from datetime import datetime, timedelta, timezone
from secrets import token_hex

import bcrypt
import jwt

from app.config import settings


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(subject: str, expires_minutes: int | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {"sub": subject, "exp": expire, "type": "access", "jti": token_hex(8)}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload = {"sub": subject, "exp": expire, "type": "refresh", "jti": token_hex(8)}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None
