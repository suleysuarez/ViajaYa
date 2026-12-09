"""Reglas de negocio para el cobro y la resolución de pagos."""

from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from app.core.config import settings
from app.integraciones.pasarela_pagos import obtener_pasarela


def _validar_compra_pagable(c: dict, vencida: bool) -> None:
    if c["estado"] == "EXPIRADA" or (c["estado"] == "PENDIENTE" and vencida):
        raise HTTPException(410, "La reserva venció.")
    if c["estado"] == "PAGADA":
        raise HTTPException(409, "Esta compra ya fue pagada.")
    if c["estado"] != "PENDIENTE":
        raise HTTPException(409, "Compra cerrada.")


def _aprobar(db: Connection, id: int, user: int, c: dict) -> None:
    """Activa tiquetes, confirma reservas, suma puntos y marca la compra PAGADA."""
    from app.repositories.venta import operaciones as ops

    puntos = int(c["total"] // settings.puntos_por_pesos)
    ops.asignar_puntos(db, id, puntos)
    ops.sumar_puntos_usuario(db, user, puntos)
    ops.activar_tiquetes(db, id)
    ops.confirmar_reservas(db, id)
    ops.cambiar_estado(db, id, "PAGADA")


def _resultado(db: Connection, id_pago: int) -> dict:
    from app.repositories.venta import operaciones as ops

    return {**ops.primero(db, "SELECT * FROM pago WHERE id_pago=:p", p=id_pago), "simulado": True}


def pagar(
    db: Connection,
    id: int,
    user: int,
    metodo: str,
    idempotency_key: str | None = None,
    entidad: str | None = None,
) -> dict:
    """Cobra con la pasarela simulada; el servidor decide el resultado."""
    from app.repositories.venta import operaciones as ops

    if metodo not in {"PSE", "NEQUI"}:
        raise HTTPException(422, "Método de pago no soportado. Usa PSE o Nequi.")

    pasarela = obtener_pasarela()
    c = ops.compra(db, id, user, True)

    # Un reintento con la misma clave devuelve el pago original aunque la compra
    # ya esté PAGADA. La compra se bloquea para que dos cobros concurrentes no
    # creen dos pagos aprobados.
    if idempotency_key:
        previo = ops.pago_por_idempotencia(db, idempotency_key)
        if previo:
            if previo["id_compra"] != id:
                raise HTTPException(409, "La clave de idempotencia pertenece a otra compra.")
            return {**previo, "simulado": True}

    _validar_compra_pagable(c, ops.compra_vencida(db, id))

    pendiente = ops.pago_pendiente(db, id)
    if pendiente:
        if entidad:
            ops.actualizar_entidad_pago(db, pendiente["id_pago"], entidad)
        estado = pasarela.consultar(pendiente["referencia_pasarela"])
        ops.actualizar_pago(db, pendiente["id_pago"], estado)
        pago = pendiente["id_pago"]
    else:
        clave = idempotency_key or uuid4().hex
        cobro = pasarela.cobrar(
            id_compra=id,
            monto=c["total"],
            metodo=metodo,
            idempotency_key=clave,
        )
        estado = cobro.estado
        pago = ops.crear_pago(
            db, id, metodo, c["total"], cobro.referencia, estado, clave, entidad
        )

    if estado == "APROBADO":
        _aprobar(db, id, user, c)

    return _resultado(db, pago)


def resolver(db: Connection, id_pago: int, user: int) -> dict:
    """Consulta la pasarela y aplica el resultado de un pago pendiente."""
    from app.repositories.venta import operaciones as ops

    p = ops.pago_de_usuario(db, id_pago, user)
    if p["estado"] != "PENDIENTE":
        return {**p, "simulado": True}

    c = ops.compra(db, p["id_compra"], user, True)
    _validar_compra_pagable(c, ops.compra_vencida(db, p["id_compra"]))

    estado = obtener_pasarela().consultar(p["referencia_pasarela"])
    ops.actualizar_pago(db, id_pago, estado)
    if estado == "APROBADO":
        _aprobar(db, p["id_compra"], user, c)

    return _resultado(db, id_pago)
