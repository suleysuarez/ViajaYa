"""Helpers compartidos de acceso a datos mediante SQLALchemy Core."""

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection


def filas(db: Connection, sql: str, **params) -> list[dict]:
    return [dict(x) for x in db.execute(text(sql), params).mappings()]


def primero(db: Connection, sql: str, **params) -> dict:
    items = filas(db, sql, **params)
    if not items:
        raise HTTPException(404, "Registro no encontrado.")
    return items[0]
