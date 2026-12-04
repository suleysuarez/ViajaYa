"""Acceso a persistencia de Pago."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas, primero


def listar_por_compra(db: Connection, id_compra: int) -> list[dict]:
    return filas(db, "SELECT * FROM pago WHERE id_compra=:id ORDER BY id_pago", id=id_compra)


def pendientes(db: Connection, id_compra: int) -> list[dict]:
    return filas(
        db, "SELECT id_pago FROM pago WHERE id_compra=:id AND estado='PENDIENTE'", id=id_compra
    )


def aprobado(db: Connection, id_compra: int) -> bool:
    """Indica si la compra ya tiene un pago aprobado (regla de C1)."""
    return bool(
        db.scalar(
            text("SELECT 1 FROM pago WHERE id_compra=:id AND estado='APROBADO' LIMIT 1"),
            {"id": id_compra},
        )
    )


def obtener_de_usuario(db: Connection, id_pago: int, user: int) -> dict:
    return primero(
        db,
        "SELECT p.* FROM pago p JOIN compra c USING(id_compra) "
        "WHERE id_pago=:id AND id_usuario=:u",
        id=id_pago,
        u=user,
    )


def crear(
    db: Connection,
    id_compra: int,
    metodo: str,
    monto,
    referencia: str,
    estado: str,
) -> int:
    return db.scalar(
        text("""INSERT INTO pago(id_compra,metodo,monto,fecha,referencia_pasarela,estado)
        VALUES(:id,:metodo,:monto,timezone('America/Bogota',clock_timestamp()),
            :ref,:estado) RETURNING id_pago"""),
        {
            "id": id_compra,
            "metodo": metodo,
            "monto": monto,
            "ref": referencia,
            "estado": estado,
        },
    )


def actualizar_estado(db: Connection, id_pago: int, estado: str) -> None:
    db.execute(
        text(
            "UPDATE pago SET estado=:s, "
            "fecha=timezone('America/Bogota',clock_timestamp()) WHERE id_pago=:p"
        ),
        {"s": estado, "p": id_pago},
    )


def sumar_reembolso(db: Connection, id_compra: int, monto) -> None:
    db.execute(
        text(
            "UPDATE pago SET reembolsado=reembolsado+:m "
            "WHERE id_compra=:id AND estado='APROBADO'"
        ),
        {"m": monto, "id": id_compra},
    )


def rechazar_pendientes(db: Connection, id_compra: int) -> None:
    db.execute(
        text("UPDATE pago SET estado='RECHAZADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id_compra},
    )
