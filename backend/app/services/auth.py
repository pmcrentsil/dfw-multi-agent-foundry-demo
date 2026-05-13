from __future__ import annotations

from functools import lru_cache
from typing import Any

import httpx
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.algorithms import RSAAlgorithm

from app.config import (
    ENTRA_ALLOWED_SCOPES,
    ENTRA_AUTH_ENABLED,
    ENTRA_CLIENT_ID,
    ENTRA_ISSUER,
    ENTRA_JWKS_URL,
)

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def get_jwks() -> dict[str, Any]:
    """Fetch Microsoft Entra public signing keys."""
    if not ENTRA_JWKS_URL:
        raise RuntimeError("ENTRA_JWKS_URL is not configured.")
    with httpx.Client(timeout=10.0) as client:
        response = client.get(ENTRA_JWKS_URL)
        response.raise_for_status()
        return response.json()


def _get_signing_key(token: str):
    """Find the public key matching the JWT key id."""
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")
    if not kid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token header does not contain a key id.",
        )

    jwks = get_jwks()
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return RSAAlgorithm.from_jwk(key)

    get_jwks.cache_clear()
    jwks = get_jwks()
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return RSAAlgorithm.from_jwk(key)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No matching signing key found for token.",
    )


def _validate_scopes_or_roles(payload: dict[str, Any]) -> None:
    """Validate scopes when configured.

    For delegated user tokens, Entra sends scp.
    For application permissions, Entra sends roles.
    """
    if not ENTRA_ALLOWED_SCOPES:
        return

    token_scopes = set(str(payload.get("scp", "")).split())
    token_roles = set(payload.get("roles", []) or [])
    allowed = set(ENTRA_ALLOWED_SCOPES)

    if not (token_scopes & allowed or token_roles & allowed):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token does not include a required scope or role.",
        )


async def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """FastAPI dependency that protects endpoints with Microsoft Entra ID.

    Local demo mode:
    If ENTRA_AUTH_ENABLED=false, returns a local demo user.

    Protected mode:
    If ENTRA_AUTH_ENABLED=true, validates Bearer token signature, issuer,
    audience, expiration, and optional scopes or roles.
    """
    if not ENTRA_AUTH_ENABLED:
        return {
            "auth_mode": "local_demo",
            "name": "Local Demo User",
            "oid": "local-demo",
        }

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token.",
        )

    token = credentials.credentials
    key = _get_signing_key(token)

    try:
        payload = jwt.decode(
            token,
            key=key,
            algorithms=["RS256"],
            audience=ENTRA_CLIENT_ID,
            issuer=ENTRA_ISSUER,
            options={"verify_signature": True, "verify_exp": True},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
        ) from exc

    _validate_scopes_or_roles(payload)
    return payload
