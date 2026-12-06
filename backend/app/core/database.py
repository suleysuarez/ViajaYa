"""
Módulo: database
Autor: [pendiente]
Descripción: Creación diferida del engine SQLAlchemy y conexión por petición.
Modificado por:
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, Engine

from app.core.config import settings


def get_engine() -> Engine:
    """Crea el motor SQLAlchemy con verificacion de conexiones.

    Genera RuntimeError si DATABASE_URL no esta configurada.
    """
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL no está configurada")
    return create_engine(settings.database_url, pool_pre_ping=True)


motor = lru_cache(maxsize=1)(get_engine)


def conexion() -> Iterator[Connection]:
    """Proporciona una conexion transaccional para una peticion HTTP.

    Confirma o revierte la transaccion al finalizar y genera
    HTTP 503 si la base de datos no esta configurada.
    """
    if not settings.database_url:
        raise HTTPException(503, "Base de datos pendiente de configuración.")
    with motor().begin() as db:
        yield db


@contextmanager
def sesion() -> Iterator[Connection]:
    """Abre una conexión transaccional independiente y la cierra al salir.

    Se usa para el trabajo que ocurre después de devolver la respuesta HTTP,
    por ejemplo dentro de un ``StreamingResponse``. En ese momento FastAPI ya
    ejecutó el cierre de las dependencias con ``yield`` y la conexión del
    request dejó de ser válida.
    """
    if not settings.database_url:
        raise HTTPException(503, "Base de datos pendiente de configuración.")
    with motor().begin() as db:
        yield db
