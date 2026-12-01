"""Acceso a persistencia de Compra."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas, primero


def obtener(db: Connection, id: int, user: int, lock: bool = False) -> dict:
    return primero(
        db,
        "SELECT * FROM compra WHERE id_compra=:id AND id_usuario=:u"
        + (" FOR UPDATE" if lock else ""),
        id=id,
        u=user,
    )


def ids_por_usuario(db: Connection, user: int, limite: int, desplazamiento: int) -> list[dict]:
    return filas(
        db,
        "SELECT id_compra FROM compra WHERE id_usuario=:u "
        "ORDER BY id_compra DESC LIMIT :s OFFSET :o",
        u=user,
        s=limite,
        o=desplazamiento,
    )


def crear(db: Connection, user: int, fecha, total) -> int:
    return db.scalar(
        text("""INSERT INTO compra(id_usuario,fecha_compra,total) VALUES(:u,:n,:t)
                         RETURNING id_compra"""),
        {"u": user, "n": fecha, "t": total},
    )


def cambiar_estado(
    db: Connection, id: int, estado: str, anterior: str = "PENDIENTE"
) -> None:
    db.execute(
        text("UPDATE compra SET estado=:estado WHERE id_compra=:id AND estado=:anterior"),
        {"id": id, "estado": estado, "anterior": anterior},
    )


def asignar_puntos(db: Connection, id: int, puntos: int) -> None:
    db.execute(
        text("UPDATE compra SET puntos_ganados=:p WHERE id_compra=:id"),
        {"p": puntos, "id": id},
    )


def sumar_puntos_usuario(db: Connection, user: int, puntos: int) -> None:
    db.execute(
        text("UPDATE usuario SET puntos_acumulados=puntos_acumulados+:p WHERE id_usuario=:u"),
        {"p": puntos, "u": user},
    )


def restar_puntos_usuario(db: Connection, user: int, delta: int) -> None:
    db.execute(
        text(
            "UPDATE usuario SET puntos_acumulados="
            "greatest(0,puntos_acumulados-:d) WHERE id_usuario=:u"
        ),
        {"d": delta, "u": user},
    )
