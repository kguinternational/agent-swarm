from __future__ import annotations

import os
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

import jwt

# Secret used to sign tokens. Set ANTIGRAVITY_JWT_SECRET in environment for production.
JWT_SECRET = os.getenv("ANTIGRAVITY_JWT_SECRET", "")
JWT_ALG = "HS256"


class JWTError(Exception):
    pass


def create_token(subject: str, roles: Optional[List[str]] = None, expires_minutes: int = 60) -> str:
    """Create a signed JWT. Roles is a list of strings describing permissions."""
    if not JWT_SECRET:
        raise RuntimeError("ANTIGRAVITY_JWT_SECRET is not configured")
    now = datetime.utcnow()
    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
        "roles": roles or [],
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    # PyJWT returns str on recent versions
    return token


def verify_token(token: str) -> Dict[str, Any]:
    """Verify and decode a JWT, returning the payload or raise JWTError."""
    if not JWT_SECRET:
        raise JWTError("ANTIGRAVITY_JWT_SECRET is not configured on the server")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        return payload
    except jwt.ExpiredSignatureError:
        raise JWTError("token_expired")
    except jwt.InvalidTokenError as e:
        raise JWTError("invalid_token: %s" % str(e))


def has_role(payload: Dict[str, Any], role: str) -> bool:
    r = payload.get("roles") or []
    return role in r
