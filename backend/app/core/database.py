"""
Módulo: database
Autor: [pendiente]
Descripción: Creación diferida del engine SQLAlchemy; no conecta al importar.
Modificado por:
"""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.core.config import settings


def get_engine() -> Engine:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL no está configurada")
    return create_engine(settings.database_url, pool_pre_ping=True)
