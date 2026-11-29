from functools import lru_cache

import jwt
from fastapi import HTTPException

from app.core.config import settings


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
        )

    except jwt.exceptions.PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Clerk no esta disponible",
        ) from None

    except jwt.PyJWTError:
        raise unauthorized from None

    if payload.get("azp") not in settings.clerk_authorized_parties:
        raise unauthorized

    if payload.get("sts", "active") != "active":
        raise unauthorized

    return payload