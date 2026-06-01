"""
Role-Based Access Control.
Roles: viewer < analyst < researcher < admin
Each endpoint declares required permission via Depends(require_permission(...)).
"""
from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.auth.jwt_handler import verify_access_token

bearer_scheme = HTTPBearer()


class Role(StrEnum):
    VIEWER = "viewer"
    ANALYST = "analyst"
    RESEARCHER = "researcher"
    ADMIN = "admin"


ROLE_HIERARCHY: dict[Role, int] = {
    Role.VIEWER: 0,
    Role.ANALYST: 1,
    Role.RESEARCHER: 2,
    Role.ADMIN: 3,
}

# Fine-grained permission map
PERMISSIONS: dict[str, set[Role]] = {
    "analysis:read": {Role.VIEWER, Role.ANALYST, Role.RESEARCHER, Role.ADMIN},
    "analysis:write": {Role.ANALYST, Role.RESEARCHER, Role.ADMIN},
    "model:train": {Role.RESEARCHER, Role.ADMIN},
    "model:deploy": {Role.ADMIN},
    "dataset:read": {Role.ANALYST, Role.RESEARCHER, Role.ADMIN},
    "dataset:write": {Role.RESEARCHER, Role.ADMIN},
    "benchmark:run": {Role.RESEARCHER, Role.ADMIN},
    "report:generate": {Role.ANALYST, Role.RESEARCHER, Role.ADMIN},
    "admin:*": {Role.ADMIN},
}


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
) -> dict:
    try:
        payload = verify_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def require_permission(permission: str):
    async def _check(user: Annotated[dict, Depends(get_current_user)]):
        role = Role(user.get("role", "viewer"))
        allowed = PERMISSIONS.get(permission, set())
        if role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role}' lacks permission '{permission}'",
            )
        return user
    return _check


def require_role(minimum_role: Role):
    async def _check(user: Annotated[dict, Depends(get_current_user)]):
        role = Role(user.get("role", "viewer"))
        if ROLE_HIERARCHY[role] < ROLE_HIERARCHY[minimum_role]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Minimum role '{minimum_role}' required",
            )
        return user
    return _check
