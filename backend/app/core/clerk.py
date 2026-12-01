from fastapi import Depends, Header, HTTPException
from sqlalchemy.engine import Connection

from app.core.database import conexion
from app.core.security import verify_token
from app.services.acceso import auth_service


def claims(
    authorization: str | None = Header(None),
) -> dict | None:

    if authorization is None:
        return None

    tipo, _, token = authorization.partition(" ")

    if tipo.lower() != "bearer" or not token:
        raise HTTPException(401, "Sesion invalida.")

    return verify_token(token)


def required_claims(
    info: dict | None = Depends(claims),
) -> dict:

    if info is None:
        raise HTTPException(401, "Inicia sesion.")

    return info


def usuario(
    info: dict = Depends(required_claims),
    db: Connection = Depends(conexion),
) -> dict:

    return auth_service.obtener_o_crear_usuario(db, info)


def administrador(
    user: dict = Depends(usuario),
) -> dict:

    if user["rol"] != "ADMINISTRADOR":
        raise HTTPException(
            403,
            "Se requiere el rol administrador.",
        )

    return user
