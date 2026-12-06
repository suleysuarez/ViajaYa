"""Reglas de negocio para cancelaciones y reembolsos."""

from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.config import settings
from app.integraciones.pasarela_pagos import obtener_pasarela


def porcentaje(segundos: float) -> int:
    """Calcula el porcentaje de reembolso segun la anticipacion.

    Devuelve 90 por ciento para mas de 24 horas, 50 por ciento entre 2 y 24 horas y cero
    para menos de 2 horas. Genera HTTP 409 si el viaje ya salio.
    """
    if segundos <= 0:
        raise HTTPException(409, "El viaje ya salió.")
    if segundos > 86400:
        return 90
    return 50 if segundos >= 7200 else 0


def reembolso(db: Connection, id: int, user: int, confirmar: bool) -> dict:
    """Estima o confirma el reembolso de un tiquete activo del usuario.

    Al confirmar, valida el pago, solicita el reembolso cuando corresponde, registra la
    cancelacion, libera la reserva y recalcula los puntos de la compra.
    """
    from app.repositories.venta import operaciones as ops

    t = ops.primero(
        db,
        """SELECT t.*,v.fecha_salida+v.hora_salida AS salida FROM tiquete t
        JOIN compra c USING(id_compra) JOIN viaje v USING(id_viaje)
        WHERE t.id_tiquete=:id AND c.id_usuario=:u FOR UPDATE OF c,t""",
        id=id,
        u=user,
    )
    if t["estado"] != "ACTIVO":
        raise HTTPException(409, "El tiquete debe estar activo.")

    now = db.scalar(text("SELECT timezone('America/Bogota',clock_timestamp())"))
    segundos = (t["salida"] - now).total_seconds()
    tasa = porcentaje(segundos)
    monto = (t["valor"] * tasa / 100).quantize(Decimal(".01"))

    if confirmar:
        pago = ops.pago_aprobado_compra(db, t["id_compra"])
        if not pago:
            raise HTTPException(409, "La compra no tiene un pago aprobado.")
        if monto > 0:
            if pago["reembolsado"] + monto > pago["monto"]:
                raise HTTPException(409, "El reembolso supera el monto pagado.")
            reembolso_pasarela = obtener_pasarela().reembolsar(
                referencia=pago["referencia_pasarela"],
                monto=monto,
                idempotency_key=f"cancelacion:{id}",
            )
            if reembolso_pasarela.estado != "APROBADO":
                raise HTTPException(402, "La pasarela rechazó el reembolso.")

        ops.registrar_cancelacion(db, id, now, int(segundos // 3600), tasa, monto)
        ops.cambiar_estado_tiquete(db, id, "CANCELADO")

        cid = t["id_compra"]
        ops.liberar_reserva_confirmada(db, cid, t["id_viaje"], t["id_silla"])
        ops.sumar_reembolso(db, cid, monto)

        restante = ops.suma_activa(db, cid)
        puntos = int(restante // settings.puntos_por_pesos)
        anteriores = ops.compra(db, cid, user)["puntos_ganados"]
        ops.asignar_puntos(db, cid, puntos)
        ops.restar_puntos_usuario(db, user, anteriores - puntos)

    return {"monto_reembolso": monto, "porcentaje_reembolso": tasa}


def verificar_consistencia_reservas(db: Connection) -> list[dict]:
    """Retorna tiquetes cancelados cuya reserva asociada siga en CONFIRMADA."""
    from app.repositories.venta import operaciones as ops

    return ops.inconsistencias_reserva_cancelacion(db)
