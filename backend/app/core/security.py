from functools import lru_cache

import jwt
from fastapi import HTTPException

from app.core.config import settings

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def get_jwks_client():
    return jwt.PyJWKClient(
        settings.clerk_jwks_url,
        timeout=5,
    )


def verify_token(token: str) -> dict:
    unauthorized = HTTPException(
        status_code=401,
        detail="Token invalido o sesion no autenticada",
        headers={"WWW-Authenticate": "Bearer"},
    )

        timeout=5
    )


def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme)
    ]
):
    unauthorized = HTTPException(
        status_code=401,
        detail="Token invalido o sesion no autenticada",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    if not (
        settings.clerk_issuer
        and settings.clerk_jwks_url
        and settings.clerk_authorized_parties
    ):
        raise HTTPException(
            status_code=503,
            detail="Clerk no esta configurado",
        )

    try:
        signing_key = (
            get_jwks_client()
            .get_signing_key_from_jwt(token)
        )
            detail="Clerk no esta configurado"
        )

    token = credentials.credentials

    try:
        signing_key = get_jwks_client().get_signing_key_from_jwt(token)

        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=settings.clerk_issuer,
            options={
                "require": [
                    "exp",
                    "iat",
                    "nbf",
                    "iss",
                    "sub",
                    "sid",
                    "azp",
                ]
            },
                    "exp", "iat", "nbf",
                    "iss", "sub", "sid", "azp"
                ]
            }
        )

    except jwt.exceptions.PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Clerk no esta disponible",
            detail="Clerk no esta disponible"
        ) from None

    except jwt.PyJWTError:
        raise unauthorized from None

    if payload.get("azp") not in settings.clerk_authorized_parties:
        raise unauthorized

    if payload.get("sts", "active") != "active":
        raise unauthorized

    return payload
    return {
        "clerk_id": payload["sub"],
        "rol": (
            "ADMIN"
            if payload.get("viajaya_role") == "ADMIN"
            else "CLIENTE"
        )
    }


def require_admin(
    user: Annotated[dict, Depends(get_current_user)]
):
    if user["rol"] != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos de administrador"
        )

    return user
