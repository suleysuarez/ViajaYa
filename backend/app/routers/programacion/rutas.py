"""Consulta pública del catálogo de rutas activas."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.engine import Connection

from app.models.programacion.ruta import Ruta
from app.routers.programacion.viajes import conexion

router = APIRouter()


@router.get("/rutas")
def rutas(
    origen: str | None = None,
    destino: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    stmt = select(Ruta.__table__).where(Ruta.estado == "ACTIVA")
    if origen:
        stmt = stmt.where(func.lower(Ruta.origen) == origen.strip().lower())
    if destino:
        stmt = stmt.where(func.lower(Ruta.destino) == destino.strip().lower())
    stmt = (
        stmt.order_by(Ruta.origen, Ruta.destino, Ruta.id_ruta).limit(size).offset((page - 1) * size)
    )
    return [dict(row) for row in db.execute(stmt).mappings()]
