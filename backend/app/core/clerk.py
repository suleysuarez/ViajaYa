from fastapi import Depends, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.security import verify_token
from app.routers.programacion.viajes import conexion


def claims(
    authorization: str | None = Header(None),
) -> dict | None:

    if authorization is None:
        return None

    tipo, _, token = authorization.partition(" ")

    if tipo.lower() != "bearer" or not token:
        raise HTTPException(
            401, "Sesion invalida."
        )

    return verify_token(token)


def required_claims(
    info: dict | None = Depends(claims),
) -> dict:

    if info is None:
        raise HTTPException(
            401, "Inicia sesion."
        )

    return info


def usuario(
    info: dict = Depends(required_claims),
    db: Connection = Depends(conexion),
) -> dict:

    params = {"sub": info["sub"]}

    lookup = text(
        "SELECT * FROM usuario "
        "WHERE clerk_user_id=:sub"
    )

    fila = (
        db.execute(lookup, params)
        .mappings()
        .first()
    )

    if fila is None:
        if not info.get("email"):
            raise HTTPException(
                422,
                "Incluye el correo verificado "
                "en el claim email de Clerk.",
            )

        db.execute(
            text("""
                INSERT INTO usuario(
                    clerk_user_id,
                    correo,
                    nombre,
                    apellido,
                    fecha_registro
                )
                VALUES (
                    :sub,
                    :correo,
                    :nombre,
                    :apellido,
                    timezone('America/Bogota', now())
                )
                ON CONFLICT (clerk_user_id)
                DO NOTHING
            """),
            {
                **params,
                "correo": info["email"],
                "nombre": info.get("given_name") or "",
                "apellido": info.get("family_name") or "",
            },
        )

        fila = (
            db.execute(lookup, params)
            .mappings()
            .one()
        )

    return dict(fila)


def administrador(
    user: dict = Depends(usuario),
) -> dict:

    if user["rol"] != "ADMINISTRADOR":
        raise HTTPException(
            403,
            "Se requiere el rol administrador.",
        )

    return user
