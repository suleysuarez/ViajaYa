"""Consulta pública de viajes programados y sillas."""

from collections.abc import Iterator
from datetime import date
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.engine import Connection

from app.core.config import settings
from app.core.database import get_engine
from app.repositories.programacion.cartelera import consultar, mapa

router = APIRouter()
motor = lru_cache(maxsize=1)(get_engine)


def conexion() -> Iterator[Connection]:
    if not settings.database_url:
        raise HTTPException(503, "Base de datos pendiente de configuración.")
    with motor().begin() as db:
        yield db


@router.get("/viajes")
def viajes(
    origen: str | None = None,
    destino: str | None = None,
    fecha: date | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    return consultar(db, origen, destino, fecha, page, size)


@router.get("/viajes/{id}")
def viaje(id: int, db: Connection = Depends(conexion)) -> dict:
    resultados = consultar(db, None, None, None, 1, 1, id)
    if not resultados:
        raise HTTPException(404, "Viaje no disponible.")
    return resultados[0]


@router.get("/viajes/{id}/sillas")
def sillas(id: int, db: Connection = Depends(conexion)) -> list[dict]:
    viaje(id, db)
    return mapa(db, id)
