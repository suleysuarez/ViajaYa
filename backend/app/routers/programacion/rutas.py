"""Consulta pública del catálogo de rutas activas."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.core.database import conexion
from app.schemas.programacion.ruta import RutaOut
from app.services.programacion import ruta_service

router = APIRouter()


@router.get("/rutas", response_model=list[RutaOut])
def rutas(
    origen: str | None = None,
    destino: str | None = None,
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Consulta rutas activas mediante filtros opcionales y paginacion."""
    return ruta_service.listar_rutas(db, origen, destino, page, size)
