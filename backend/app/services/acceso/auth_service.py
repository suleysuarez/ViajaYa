"""Autoprovisión y validación de identidad proveniente de Clerk."""

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from app.repositories.acceso import usuario as repo


def obtener_o_crear_usuario(db: Connection, info: dict) -> dict:
    fila = repo.obtener_por_clerk(db, info["sub"])

    if fila is None:
        if not info.get("email"):
            raise HTTPException(
                422,
                "Incluye el correo verificado en el claim email de Clerk.",
            )

        repo.crear_desde_clerk(
            db,
            info["sub"],
            info["email"],
            info.get("given_name") or "",
            info.get("family_name") or "",
        )

        fila = repo.obtener_por_clerk(db, info["sub"])

    return fila
