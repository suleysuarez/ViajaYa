"""Pago simulado y resolución de pagos del cliente autenticado."""

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.core.database import conexion
from app.schemas.venta.pago import Pago, PagoOut, Resolucion
from app.services.venta import pago_service

router = APIRouter()


def respuesta(p: dict) -> JSONResponse:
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
    id: int, data: Pago, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> JSONResponse:
    return respuesta(
        pago_service.pagar(db, id, u["id_usuario"], data.metodo, data.resultado_simulado)
    )


@router.post("/pagos/{id}/simular-resultado", response_model=PagoOut)
def resolver(
    id: int, data: Resolucion, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> JSONResponse:
    p = pago_service.obtener_de_usuario(db, id, u["id_usuario"])
    return respuesta(
        pago_service.pagar(
            db, p["id_compra"], u["id_usuario"], p["metodo"], data.resultado_simulado, id
        )
    )
