"""Consulta pública de viajes programados y sillas."""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.core.database import conexion, motor
from app.repositories.programacion.cartelera import consultar, mapa
from app.schemas.programacion.silla import SillaMapaOut
from app.schemas.programacion.viaje import ViajeOut
from app.services.programacion import viaje_service

__all__ = ["conexion", "motor", "router"]

router = APIRouter()


@router.get("/viajes", response_model=list[ViajeOut])
def viajes(
    origen: str | None = None,
    destino: str | None = None,
    fecha: date | None = None,
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Consulta viajes disponibles por origen, destino y fecha con paginacion."""
    return viaje_service.listar_viajes(db, origen, destino, fecha, page, size, consultar)


@router.get("/viajes/{id}", response_model=ViajeOut)
def viaje(id: int, db: Connection = Depends(conexion)) -> dict:
    """Recupera la informacion de un viaje disponible por identificador."""
    return viaje_service.obtener_viaje(db, id, consultar)


@router.get("/viajes/{id}/sillas", response_model=list[SillaMapaOut])
def sillas(id: int, db: Connection = Depends(conexion)) -> list[dict]:
    """Consulta el mapa de sillas de un viaje disponible."""
    return viaje_service.mapa_sillas(db, id, consultar, mapa)
