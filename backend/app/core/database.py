"""
Módulo: database
Autor: [pendiente]
Descripción: Creación diferida del engine SQLAlchemy y conexión por petición.
Modificado por:
"""

from collections.abc import Iterator
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, Engine

from app.core.config import settings


def get_engine() -> Engine:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL no está configurada")
    return create_engine(settings.database_url, pool_pre_ping=True)


motor = lru_cache(maxsize=1)(get_engine)


def conexion() -> Iterator[Connection]:
    if not settings.database_url:
        raise HTTPException(503, "Base de datos pendiente de configuración.")
    with motor().begin() as db:
        yield db
