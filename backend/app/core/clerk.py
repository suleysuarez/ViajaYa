"""Dependencias HTTP de autenticacion y autorizacion con Clerk."""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.engine import Connection

from app.core.database import conexion
from app.core.security import verify_token
from app.services.acceso import auth_service


def claims(
    authorization: str | None = Header(None),
) -> dict | None:

    """Valida el token Bearer cuando se proporciona una sesion.

    Devuelve None si no hay cabecera de autorizacion y genera HTTP 401 si su formato es invalido.
    """
    if authorization is None:
        return None

    tipo, _, token = authorization.partition(" ")

    if tipo.lower() != "bearer" or not token:
        raise HTTPException(401, "Sesion invalida.")

    return verify_token(token)


def required_claims(
    info: dict | None = Depends(claims),
) -> dict:

    """Exige una sesion autenticada y devuelve sus claims.

    Genera HTTP 401 cuando no existe una sesion.
    """
    if info is None:
        raise HTTPException(401, "Inicia sesion.")

    return info


def usuario(
    info: dict = Depends(required_claims),
    db: Connection = Depends(conexion),
) -> dict:

    """Obtiene o registra al usuario local asociado a la identidad de Clerk."""
    return auth_service.obtener_o_crear_usuario(db, info)


def administrador(
    user: dict = Depends(usuario),
) -> dict:

    """Exige que el usuario local tenga el rol ADMINISTRADOR.

    Genera HTTP 403 cuando el usuario no tiene el rol requerido.
    """
    if user["rol"] != "ADMINISTRADOR":
        raise HTTPException(
            403,
            "Se requiere el rol administrador.",
        )

    return user
