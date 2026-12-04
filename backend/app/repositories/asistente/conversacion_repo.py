"""Persistencia de conversaciones, siempre filtrada por el usuario autenticado."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.venta.operaciones import filas, primero

LIMITE_LISTADO = 50


def crear(db: Connection, id_usuario: int, titulo: str | None = None) -> dict:
    return primero(
        db,
        """INSERT INTO conversacion_asistente(id_usuario,titulo,creado_en,actualizado_en)
        VALUES (:u,:t,timezone('America/Bogota',now()),timezone('America/Bogota',now()))
        RETURNING *""",
        u=id_usuario,
        t=titulo,
    )


def contar(db: Connection, id_usuario: int) -> int:
    """Cuenta las conversaciones activas del usuario autenticado."""
    return int(
        db.scalar(
            text("SELECT count(*) FROM conversacion_asistente WHERE id_usuario=:u"),
            {"u": id_usuario},
        )
        or 0
    )


def listar(db: Connection, id_usuario: int) -> list[dict]:
    return filas(
        db,
        """SELECT * FROM conversacion_asistente WHERE id_usuario=:u
        ORDER BY actualizado_en DESC, id_conversacion DESC LIMIT :l""",
        u=id_usuario,
        l=LIMITE_LISTADO,
    )


def obtener(db: Connection, id_conversacion: int, id_usuario: int) -> dict:
    return primero(
        db,
        "SELECT * FROM conversacion_asistente WHERE id_conversacion=:id AND id_usuario=:u",
        id=id_conversacion,
        u=id_usuario,
    )


def actualizar_actividad(db: Connection, id_conversacion: int, id_usuario: int) -> None:
    db.execute(
        text(
            """UPDATE conversacion_asistente
            SET actualizado_en=timezone('America/Bogota',now())
            WHERE id_conversacion=:id AND id_usuario=:u"""
        ),
        {"id": id_conversacion, "u": id_usuario},
    )


def eliminar(db: Connection, id_conversacion: int, id_usuario: int) -> None:
    db.execute(
        text("DELETE FROM conversacion_asistente WHERE id_conversacion=:id AND id_usuario=:u"),
        {"id": id_conversacion, "u": id_usuario},
    )
