"""Verificación de identidad de Clerk y permisos almacenados en PostgreSQL."""
import os
from functools import lru_cache

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.routers.programacion.viajes import conexion


@lru_cache(maxsize=2)
def claves(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, timeout=5)


def claims(authorization: str | None = Header(None)) -> dict | None:
    """Obtiene los claims verificados, o None para una visita pública."""
    if authorization is None:
        return None
    tipo, _, token = authorization.partition(" ")
    if tipo.lower() != "bearer" or not token:
        raise HTTPException(401, "Sesión inválida.")
    issuer = os.getenv("CLERK_ISSUER")
    url = os.getenv("CLERK_JWKS_URL")
    if not issuer or not url:
        raise HTTPException(503, "Configura la instancia de Clerk.")
    try:
        key = claves(url).get_signing_key_from_jwt(token)
        info = jwt.decode(token, key.key, algorithms=["RS256"], issuer=issuer,
                          options={"require": ["sub","iss","exp"], "verify_aud": False})
        allowed = {v.strip() for v in os.getenv("CLERK_AUTHORIZED_PARTIES","").split(",") if v.strip()}
        if allowed and info.get("azp") not in allowed:
            raise jwt.InvalidTokenError()
        return info
    except jwt.PyJWKClientConnectionError as exc:
        raise HTTPException(503, "Clerk no está disponible.") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Sesión inválida o vencida.") from exc


def usuario(info: dict | None = Depends(claims), db: Connection = Depends(conexion)) -> dict:
    if info is None:
        raise HTTPException(401, "Inicia sesión.")
    params = {"sub":info["sub"]}
    lookup = text("SELECT * FROM usuario WHERE clerk_user_id=:sub")
    fila = db.execute(lookup,params).mappings().first()
    if fila is None:
        if not info.get("email"):
            raise HTTPException(422,"Incluye el correo verificado en el claim email de Clerk.")
        db.execute(text("""INSERT INTO usuario(clerk_user_id,correo,nombre,apellido,fecha_registro)
            VALUES (:sub,:correo,:nombre,:apellido,timezone('America/Bogota',now()))
            ON CONFLICT (clerk_user_id) DO NOTHING"""), {**params,"correo":info["email"],
            "nombre":info.get("given_name",""),"apellido":info.get("family_name","")})
        fila = db.execute(lookup,params).mappings().one()
    return dict(fila)


def administrador(user: dict = Depends(usuario)) -> dict:
    if user["rol"] != "ADMINISTRADOR":
        raise HTTPException(403, "Se requiere el rol administrador.")
    return user
