"""Reglas de negocio para el pago simulado de compras."""

from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from app.core.config import settings


def obtener_de_usuario(db: Connection, id_pago: int, user: int) -> dict:
    from app.repositories.venta import operaciones as ops

    return ops.pago_de_usuario(db, id_pago, user)


def pagar(
    db: Connection,
    id: int,
    user: int,
    metodo: str,
    resultado: str,
    pago: int | None = None,
) -> dict:
    from app.repositories.venta import operaciones as ops

    if settings.pasarela_modo != "simulado":
        raise HTTPException(403, "Simulación deshabilitada.")

    c = ops.compra(db, id, user, True)
    vencida = ops.compra_vencida(db, id)
    if c["estado"] == "EXPIRADA" or (c["estado"] == "PENDIENTE" and vencida):
        raise HTTPException(410, "La reserva venció.")
    if c["estado"] == "PAGADA":
        raise HTTPException(409, "Esta compra ya fue pagada.")
    if c["estado"] != "PENDIENTE":
        raise HTTPException(409, "Compra cerrada.")

    pendientes = ops.filas(
        db, "SELECT id_pago FROM pago WHERE id_compra=:id AND estado='PENDIENTE'", id=id
    )
    if pago is None:
        if pendientes:
            raise HTTPException(409, "Resuelve el pago pendiente.")
        pago = ops.crear_pago(db, id, metodo, c["total"], "DEMO-" + uuid4().hex, resultado)
    else:
        if not any(p["id_pago"] == pago for p in pendientes):
            raise HTTPException(409, "Pago cerrado.")
        ops.actualizar_pago(db, pago, resultado)

    if resultado == "APROBADO":
        puntos = int(c["total"] // settings.puntos_por_pesos)
        ops.asignar_puntos(db, id, puntos)
        ops.sumar_puntos_usuario(db, user, puntos)
        ops.activar_tiquetes(db, id)
        ops.confirmar_reservas(db, id)
        ops.cambiar_estado(db, id, "PAGADA")

    return {**ops.primero(db, "SELECT * FROM pago WHERE id_pago=:p", p=pago), "simulado": True}
