"""Helpers compartidos de acceso a datos mediante SQLALchemy Core."""

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection


def filas(db: Connection, sql: str, **params) -> list[dict]:
    """Ejecuta una consulta parametrizada y devuelve sus filas como diccionarios."""
    return [dict(x) for x in db.execute(text(sql), params).mappings()]


def primero(db: Connection, sql: str, **params) -> dict:
    """Devuelve la primera fila de una consulta o genera HTTP 404."""
    items = filas(db, sql, **params)
    if not items:
        raise HTTPException(404, "Registro no encontrado.")
    return items[0]
