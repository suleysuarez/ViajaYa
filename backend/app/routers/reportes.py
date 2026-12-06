"""Descargas administrativas autenticadas."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.engine import Connection

from app.core.clerk import administrador
from app.core.database import conexion
from app.services import reportes as service

router = APIRouter(prefix="/admin/reportes", tags=["reportes"],
                   dependencies=[Depends(administrador)])


@router.get("/{tipo}")
def descargar(
    tipo: Literal["ventas", "viajes", "pasajeros", "financiero", "ocupacion", "clientes"],
    formato: Literal["pdf", "xlsx"],
    desde: date,
    hasta: date,
    ruta: int | None = Query(None, ge=1),
    viaje: int | None = Query(None, ge=1),
    bus: int | None = Query(None, ge=1),
    db: Connection = Depends(conexion),
) -> Response:
    """Genera un reporte administrativo en PDF o XLSX. Aplica los filtros recibidos y
    devuelve el archivo como descarga con cabeceras que impiden su almacenamiento
    en cache.
    """
    data = service.generar(db, tipo, formato, desde, hasta, ruta, viaje, bus)
    media = "application/pdf" if formato == "pdf" else (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    name = f"ViajaYa-{tipo}-{desde}-{hasta}.{formato}"
    return Response(data, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="{name}"',
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })
