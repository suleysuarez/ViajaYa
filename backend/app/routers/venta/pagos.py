"""Cobro simulado y resolución de pagos del cliente autenticado."""

from fastapi import APIRouter, Depends, Header
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.core.database import conexion
from app.schemas.venta.pago import Pago, PagoOut
from app.services.venta import pago_service

router = APIRouter()


def respuesta(p: dict) -> JSONResponse:
    """Construye la respuesta JSON del pago. Devuelve HTTP 402 cuando el cobro fue
    rechazado.
    """
    if p["estado"] == "RECHAZADO":
        return JSONResponse(
            status_code=402,
            content=jsonable_encoder(
                {
                    "codigo": "PagoRechazado",
                    "mensaje": "Pago rechazado. Puedes reintentar.",
                    "detalle": p,
                }
            ),
        )
    return JSONResponse(content=jsonable_encoder(p))


@router.post("/compras/{id}/pagos", response_model=PagoOut)
def pagar(
    id: int,
    data: Pago,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", max_length=64),
    u: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> JSONResponse:
    """Procesa un pago simulado para una compra del usuario autenticado. Admite una
    clave de idempotencia opcional.
    """
    return respuesta(
        pago_service.pagar(
            db, id, u["id_usuario"], data.metodo, idempotency_key, data.entidad
        )
    )


@router.post("/pagos/{id}/simular-resultado", response_model=PagoOut)
def resolver(
    id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> JSONResponse:
    """Resuelve el resultado simulado de un pago perteneciente al usuario."""
    return respuesta(pago_service.resolver(db, id, u["id_usuario"]))
