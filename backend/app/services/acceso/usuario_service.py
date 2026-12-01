"""Reglas de negocio del perfil del usuario autenticado."""

from sqlalchemy.engine import Connection

from app.repositories.acceso import usuario as repo
from app.schemas.acceso.usuario import Perfil


def actualizar_perfil(db: Connection, user: dict, datos: Perfil) -> dict:
    cambios = datos.model_dump(exclude_unset=True)
    if not cambios:
        return user
    return repo.actualizar_perfil(db, user["id_usuario"], cambios)
