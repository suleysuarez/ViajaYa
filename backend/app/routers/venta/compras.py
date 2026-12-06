"""Reservas y consulta de compras del cliente autenticado."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.core.database import conexion
from app.schemas.venta.compra import CompraDetalleOut
from app.schemas.venta.reserva_silla import Reserva
from app.services.venta import compra_service, reserva_service

router = APIRouter()


@router.post("/compras", status_code=201, response_model=CompraDetalleOut)
def crear(
    data: Reserva, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> dict:
    """Crea una compra pendiente y reserva las sillas solicitadas por el usuario."""
    return reserva_service.reservar(
        db, u["id_usuario"], data.id_viaje, [p.model_dump() for p in data.pasajeros]
    )


@router.get("/compras/{id}", response_model=CompraDetalleOut)
def detalle(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    """Consulta el detalle de una compra del usuario autenticado."""
    return compra_service.detalle(db, id, u["id_usuario"])


@router.get("/mis-compras", response_model=list[CompraDetalleOut])
def historial(
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(50, ge=1, le=100),
    u: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Devuelve el historial paginado de compras del usuario autenticado."""
    return compra_service.historial(db, u["id_usuario"], page, size)


@router.post("/compras/{id}/abandonar", response_model=CompraDetalleOut)
def abandonar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    """Abandona una compra pendiente cuando las reglas de negocio lo permiten."""
    return compra_service.abandonar(db, id, u["id_usuario"])
