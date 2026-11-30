"""Reservas, pagos simulados, tiquetes y reembolsos del cliente autenticado."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.repositories.venta import operaciones as ops
from app.routers.programacion.viajes import conexion

router = APIRouter()


class Pasajero(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id_silla: int
    nombre: str = Field(min_length=1, max_length=100)
    documento: str = Field(min_length=1, max_length=15)


class Reserva(BaseModel):
    id_viaje: int
    pasajeros: list[Pasajero] = Field(min_length=1, max_length=5)


class Pago(BaseModel):
    metodo: Literal["TARJETA", "PSE"]
    resultado_simulado: Literal["APROBADO", "RECHAZADO", "PENDIENTE"]


class Resolucion(BaseModel):
    resultado_simulado: Literal["APROBADO", "RECHAZADO"]


@router.post("/compras", status_code=201)
def crear(data: Reserva, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    return ops.reservar(
        db, u["id_usuario"], data.id_viaje, [p.model_dump() for p in data.pasajeros]
    )


@router.get("/compras/{id}")
def detalle(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    ops.expirar(db)
    return ops.detalle(db, id, u["id_usuario"])


@router.get("/mis-compras")
def historial(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    u: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    ops.expirar(db)
    rows = ops.filas(
        db,
        "SELECT id_compra FROM compra WHERE id_usuario=:u "
        "ORDER BY id_compra DESC LIMIT :s OFFSET :o",
        u=u["id_usuario"],
        s=size,
        o=(page - 1) * size,
    )
    return [ops.detalle(db, r["id_compra"], u["id_usuario"]) for r in rows]


@router.post("/compras/{id}/abandonar")
def abandonar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    c = ops.compra(db, id, u["id_usuario"], True)
    if c["estado"] == "PENDIENTE":
        ops.liberar(db, id, "RECHAZADA")
    return ops.detalle(db, id, u["id_usuario"])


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


@router.post("/compras/{id}/pagos")
def pagar(
    id: int, data: Pago, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> JSONResponse:
    return respuesta(ops.pagar(db, id, u["id_usuario"], data.metodo, data.resultado_simulado))


@router.post("/pagos/{id}/simular-resultado")
def resolver(
    id: int, data: Resolucion, u: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> JSONResponse:
    p = ops.primero(
        db,
        "SELECT p.* FROM pago p JOIN compra c USING(id_compra) WHERE id_pago=:id AND id_usuario=:u",
        id=id,
        u=u["id_usuario"],
    )
    return respuesta(
        ops.pagar(db, p["id_compra"], u["id_usuario"], p["metodo"], data.resultado_simulado, id)
    )


@router.get("/mis-tiquetes")
def tiquetes(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    u: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    return ops.filas(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u ORDER BY id_tiquete DESC LIMIT :s OFFSET :o",
        u=u["id_usuario"],
        s=size,
        o=(page - 1) * size,
    )


@router.get("/tiquetes/{id}")
def tiquete(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    return ops.primero(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u AND id_tiquete=:id",
        u=u["id_usuario"],
        id=id,
    )


@router.get("/tiquetes/{id}/reembolso-estimado")
def estimar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    return ops.reembolso(db, id, u["id_usuario"], False)


@router.post("/tiquetes/{id}/cancelar")
def cancelar(id: int, u: dict = Depends(usuario), db: Connection = Depends(conexion)) -> dict:
    return ops.reembolso(db, id, u["id_usuario"], True)
