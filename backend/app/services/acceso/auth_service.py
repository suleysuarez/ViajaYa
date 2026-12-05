
"""Autoprovision y validacion de identidad proveniente de Clerk."""

from fastapi import HTTPException
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.exceptions import CorreoDuplicadoError
from app.repositories.acceso import usuario as repo
from app.services.acceso.clerk_identity import verificar_correo_principal


def obtener_o_crear_usuario(db: Connection, info: dict) -> dict:
    """Obtiene o crea un usuario validando su identidad y correo."""

    sub = info["sub"]

    fila = repo.obtener_por_clerk(db, sub)

    if fila is not None:
        return fila

    correo = info.get("email")

    if not isinstance(correo, str) or not correo.strip():
        raise HTTPException(
            422,
            "Incluye el correo verificado en el claim email de Clerk.",
        )

    correo = correo.strip().lower()

    if "email_verified" in info and info["email_verified"] is not True:
        raise HTTPException(
            403,
            "Se requiere un correo electronico verificado.",
        )

    if settings.clerk_require_email_verified:
        if info.get("email_verified") is not True:
            raise HTTPException(
                403,
                "Se requiere un correo electronico verificado.",
            )

        verificar_correo_principal(sub, correo)

    existente = repo.obtener_por_correo(db, correo)

    if existente is not None:
        if existente["clerk_user_id"] != sub:
            raise CorreoDuplicadoError()

        return existente

    try:
        with db.begin_nested():
            repo.crear_desde_clerk(
                db,
                sub,
                correo,
                info.get("given_name") or "",
                info.get("family_name") or "",
            )

    except IntegrityError as error:
        restriccion = getattr(
            getattr(error.orig, "diag", None),
            "constraint_name",
            None,
        )

        if restriccion in {
            "usuario_correo_key",
            "uq_usuario_correo_normalizado",
        }:
            existente = repo.obtener_por_clerk(db, sub)

            if existente is not None:
                return existente

            raise CorreoDuplicadoError() from None

        raise

    fila = repo.obtener_por_clerk(db, sub)

    if fila is None:
        raise HTTPException(
            500,
            "No se pudo obtener el usuario registrado.",
        )

    return fila
