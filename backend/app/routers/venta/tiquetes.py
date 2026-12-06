"""Consulta y cancelación de tiquetes del cliente autenticado."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.core.database import conexion
from app.schemas.venta.cancelacion import ReembolsoEstimadoOut
from app.schemas.venta.tiquete import TiqueteOut
from app.services.venta import cancelacion_service, tiquete_service

router = APIRouter()


@router.get("/mis-tiquetes", response_model=list[TiqueteOut])
def tiquetes(
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(50, ge=1, le=100),
    u: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Lista los tiquetes del usuario autenticado mediante paginacion."""
    return tiquete_service.listar_tiquetes(db, u["id_usuario"], page, size)


@router.get("/tiquetes/{id}", response_model=TiqueteOut)
def tiquete(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    """Consulta un tiquete perteneciente al usuario autenticado."""
    return tiquete_service.obtener_tiquete(db, u["id_usuario"], id)


@router.get("/tiquetes/{id}/reembolso-estimado", response_model=ReembolsoEstimadoOut)
def estimar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    """Calcula el reembolso estimado sin confirmar la cancelacion."""
    return cancelacion_service.reembolso(db, id, u["id_usuario"], False)


@router.post("/tiquetes/{id}/cancelar", response_model=ReembolsoEstimadoOut)
def cancelar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    """Confirma la cancelacion y aplica las reglas de reembolso del servicio."""
    return cancelacion_service.reembolso(db, id, u["id_usuario"], True)
