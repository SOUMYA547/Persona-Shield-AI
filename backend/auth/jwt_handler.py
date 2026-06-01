"""
JWT authentication — access + refresh token pair.
Access tokens are short-lived (60 min); refresh tokens are stored in Redis
and rotated on each use to prevent replay attacks.
"""
from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
from jose import JWTError, jwt

from backend.config.settings import get_settings
from backend.core.cache import CacheManager

settings = get_settings()
_token_cache = CacheManager("psx:tokens", ttl=86400 * 7)

ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TTL = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
REFRESH_TTL = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + ACCESS_TTL,
        "jti": str(uuid.uuid4()),
        "type": "access",
        **(extra or {}),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


async def create_refresh_token(subject: str) -> str:
    token = secrets.token_urlsafe(64)
    await _token_cache.set(
        f"refresh:{subject}:{token[:16]}",
        {"subject": subject, "token_hash": _hash_token(token)},
        ttl=int(REFRESH_TTL.total_seconds()),
    )
    return token


def verify_access_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != "access":
            raise JWTError("Not an access token")
        return payload
    except JWTError as exc:
        raise ValueError(f"Invalid token: {exc}") from exc


async def rotate_refresh_token(subject: str, old_token: str) -> str | None:
    """Validate old refresh token, invalidate it, issue new one."""
    key = f"refresh:{subject}:{old_token[:16]}"
    stored = await _token_cache.get(key)
    if not stored:
        return None
    if not _verify_token_hash(old_token, stored["token_hash"]):
        return None
    await _token_cache.delete(key)
    return await create_refresh_token(subject)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(settings.BCRYPT_ROUNDS)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def _hash_token(token: str) -> str:
    return bcrypt.hashpw(token.encode(), bcrypt.gensalt(4)).decode()


def _verify_token_hash(token: str, hashed: str) -> bool:
    return bcrypt.checkpw(token.encode(), hashed.encode())
