"""Reglas de negocio para reservar sillas."""

from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.config import settings


def reservar(db: Connection, user: int, viaje: int, pasajeros: list[dict]) -> dict:
    """Crea una compra pendiente y reserva entre una y cinco sillas.

    Valida los limites del usuario, el estado del viaje y la disponibilidad de las sillas.
    Calcula precios y recargos en el servidor y aplica la expiracion configurada.
    """
    from app.repositories.venta import operaciones as ops

    if not 1 <= len(pasajeros) <= 5 or len({p["id_silla"] for p in pasajeros}) != len(pasajeros):
        raise HTTPException(422, "Selecciona entre una y cinco sillas distintas.")

    ops.bloquear_usuario(db, user)
    now = db.scalar(text("SELECT timezone('America/Bogota',clock_timestamp())"))
    pendientes = ops.pendientes_usuario(db, user, now)
    if pendientes["compras"] + 1 > settings.max_compras_pendientes_usuario:
        raise HTTPException(
            409,
            f"Alcanzaste el límite de {settings.max_compras_pendientes_usuario} "
            "compras pendientes simultáneas.",
        )
    if pendientes["sillas"] + len(pasajeros) > settings.max_sillas_reservadas_usuario:
        raise HTTPException(
            409,
            f"Superaste el límite de {settings.max_sillas_reservadas_usuario} "
            "sillas reservadas activas simultáneamente.",
        )

    v = ops.primero(
        db,
        """SELECT * FROM viaje WHERE id_viaje=:v AND estado='PROGRAMADO'
        AND fecha_salida+hora_salida>timezone('America/Bogota',clock_timestamp()) FOR UPDATE""",
        v=viaje,
    )
    ops.expirar(db, viaje)

    precios = []
    clases = []
    for p in pasajeros:
        s = ops.filas(
            db,
            """SELECT categoria,recargo FROM silla WHERE id_bus=:b AND id_silla=:s
            AND NOT EXISTS(
                SELECT 1 FROM tiquete
                WHERE id_silla=:s AND id_viaje=:v AND estado='ACTIVO'
            )
            AND NOT EXISTS(
                SELECT 1 FROM reserva_silla
                WHERE id_silla=:s AND id_viaje=:v AND estado='ACTIVA'
            )""",
            b=v["id_bus"],
            s=p["id_silla"],
            v=viaje,
        )
        if not s:
            raise HTTPException(409, "Silla ocupada o ajena al bus.")
        precios.append(v["precio"] + s[0]["recargo"])
        clases.append(
            ("PREMIUM" if s[0]["categoria"] == "PREFERENCIAL" else "NORMAL", s[0]["recargo"])
        )

    id_compra = ops.crear_compra(db, user, now, sum(precios))

    for p, valor, (clase, recargo) in zip(pasajeros, precios, clases, strict=True):
        args = {
            **p,
            "clase": clase,
            "recargo": recargo,
            "c": id_compra,
            "v": viaje,
            "n": now,
            "vence": now + timedelta(minutes=settings.reserva_minutos),
            "valor": valor,
            "codigo": uuid4().hex[:10].upper(),
        }
        ops.crear_tiquete(db, args)
        ops.crear_reserva(db, args)

    return ops.detalle(db, id_compra, user)
