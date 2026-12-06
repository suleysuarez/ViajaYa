"""Acceso a persistencia de ReservaSilla."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas


def disponibles(db: Connection, id_bus: int, id_silla: int, id_viaje: int) -> list[dict]:
    """Consulta categoria y recargo de una silla del bus sin tiquetes activos ni
    reservas activas para el viaje indicado.
    """
    return filas(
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
        b=id_bus,
        s=id_silla,
        v=id_viaje,
    )


def crear(db: Connection, args: dict) -> None:
    """Inserta una reserva de silla con sus fechas de inicio y expiracion."""
    db.execute(
        text("""INSERT INTO reserva_silla(
            id_compra,id_viaje,id_silla,fecha_inicio,fecha_expiracion)
        VALUES(:c,:v,:id_silla,:n,:vence)"""),
        args,
    )


def liberar(db: Connection, id: int, estado: str) -> None:
    """Libera reservas activas, anula tiquetes pendientes y rechaza pagos pendientes.
    Actualiza el estado de la compra dentro de la transaccion.
    """
    db.execute(
        text("UPDATE reserva_silla SET estado='LIBERADA' WHERE id_compra=:id AND estado='ACTIVA'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE tiquete SET estado='ANULADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE pago SET estado='RECHAZADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE compra SET estado=:estado WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id, "estado": estado},
    )


def expirar(db: Connection, viaje: int | None = None) -> None:
    """Bloquea compras pendientes con reservas vencidas y las libera. Permite
    restringir la operacion a un viaje.
    """
    sql = """SELECT c.id_compra FROM compra c WHERE c.estado='PENDIENTE' AND EXISTS
        (SELECT 1 FROM reserva_silla r WHERE c.id_compra=r.id_compra AND r.estado='ACTIVA'
        AND r.fecha_expiracion<=timezone('America/Bogota',clock_timestamp())"""
    sql += (" AND r.id_viaje=:v" if viaje is not None else "") + ") ORDER BY c.id_compra FOR UPDATE"
    for c in filas(db, sql, v=viaje):
        liberar(db, c["id_compra"], "EXPIRADA")


def confirmar(db: Connection, id_compra: int) -> None:
    """Cambia a CONFIRMADA las reservas activas de una compra."""
    db.execute(
        text(
            "UPDATE reserva_silla SET estado='CONFIRMADA' "
            "WHERE id_compra=:id AND estado='ACTIVA'"
        ),
        {"id": id_compra},
    )


def liberar_confirmada(db: Connection, id_compra: int, id_viaje: int, id_silla: int) -> None:
    """Libera la reserva confirmada asociada al tiquete cancelado."""
    db.execute(
        text(
            "UPDATE reserva_silla SET estado='LIBERADA' "
            "WHERE id_compra=:id_compra AND id_viaje=:id_viaje "
            "AND id_silla=:id_silla AND estado='CONFIRMADA'"
        ),
        {"id_compra": id_compra, "id_viaje": id_viaje, "id_silla": id_silla},
    )


def inconsistencias_cancelacion(db: Connection) -> list[dict]:
    """Detecta tiquetes cancelados cuya reserva asociada permanece en estado CONFIRMADA."""
    return filas(
        db,
        """SELECT t.id_tiquete,t.id_compra,t.id_viaje,t.id_silla,
        t.estado AS estado_tiquete,r.id_reserva,r.estado AS estado_reserva
        FROM tiquete t
        JOIN reserva_silla r
          ON r.id_compra=t.id_compra AND r.id_viaje=t.id_viaje AND r.id_silla=t.id_silla
        WHERE t.estado='CANCELADO' AND r.estado='CONFIRMADA'
        ORDER BY t.id_tiquete,r.id_reserva""",
    )


def vencida(db: Connection, id_compra: int) -> bool:
    """Comprueba si alguna reserva de la compra alcanzo su expiracion."""
    return db.scalar(
        text("""SELECT bool_or(fecha_expiracion<=timezone('America/Bogota',clock_timestamp()))
        FROM reserva_silla WHERE id_compra=:id"""),
        {"id": id_compra},
    )


def listar_por_compra(db: Connection, id_compra: int) -> list[dict]:
    """Lista las reservas de una compra ordenadas por identificador."""
    return filas(
        db, "SELECT * FROM reserva_silla WHERE id_compra=:id ORDER BY id_reserva", id=id_compra
    )
