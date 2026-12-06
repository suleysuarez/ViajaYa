"""Persistencia de conversaciones, siempre filtrada por el usuario autenticado.

Autor: Suley.
Tarea: Historial de chats del asistente.
"""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.venta.operaciones import filas, primero


def crear(db: Connection, id_usuario: int, titulo: str | None = None) -> dict:
    """Crea una conversacion del usuario con titulo de hasta 60 caracteres."""
    return primero(
        db,
        """INSERT INTO conversacion_asistente(id_usuario,titulo,creado_en,actualizado_en)
        VALUES (:u,:t,timezone('America/Bogota',now()),timezone('America/Bogota',now()))
        RETURNING *""",
        u=id_usuario,
        t=(titulo or "")[:60] or None,
    )


def contar(db: Connection, id_usuario: int) -> int:
    """Devuelve la cantidad de conversaciones pertenecientes al usuario."""
    return int(
        db.scalar(
            text("SELECT count(*) FROM conversacion_asistente WHERE id_usuario=:u"),
            {"u": id_usuario},
        ) or 0
    )


def listar(db: Connection, id_usuario: int, limite: int = 20, offset: int = 0) -> list[dict]:
    """Lista conversaciones propias por actividad reciente. Limita la cantidad de
    resultados a un rango de 1 a 50.
    """
    return filas(
        db,
        """SELECT * FROM conversacion_asistente WHERE id_usuario=:u
        ORDER BY actualizado_en DESC,id_conversacion DESC LIMIT :l OFFSET :o""",
        u=id_usuario,
        l=min(max(limite, 1), 50),
        o=max(offset, 0),
    )


def obtener(db: Connection, id_conversacion: int, id_usuario: int) -> dict:
    """Recupera una conversacion por identificador y propietario. Genera HTTP 404 si
    no existe una coincidencia.
    """
    return primero(
        db,
        "SELECT * FROM conversacion_asistente WHERE id_conversacion=:id AND id_usuario=:u",
        id=id_conversacion,
        u=id_usuario,
    )


def actualizar_actividad(db: Connection, id_conversacion: int, id_usuario: int) -> None:
    """Actualiza la fecha de actividad de una conversacion del usuario."""
    db.execute(
        text(
            """UPDATE conversacion_asistente SET actualizado_en=timezone('America/Bogota',now())
            WHERE id_conversacion=:id AND id_usuario=:u"""
        ),
        {"id": id_conversacion, "u": id_usuario},
    )


def eliminar(db: Connection, id_conversacion: int, id_usuario: int) -> None:
    """Elimina una conversacion filtrando por identificador y propietario."""
    db.execute(
        text("DELETE FROM conversacion_asistente WHERE id_conversacion=:id AND id_usuario=:u"),
        {"id": id_conversacion, "u": id_usuario},
    )


def eliminar_todas(db: Connection, id_usuario: int) -> int:
    """Elimina las conversaciones propias y devuelve la cantidad eliminada."""
    resultado = db.execute(
        text("DELETE FROM conversacion_asistente WHERE id_usuario=:u"),
        {"u": id_usuario},
    )
    return int(resultado.rowcount or 0)


def limpiar_inactivas(db: Connection, fecha_corte) -> int:
    """Elimina conversaciones inactivas; FK ON DELETE CASCADE elimina sus mensajes."""
    resultado = db.execute(
        text("DELETE FROM conversacion_asistente WHERE actualizado_en<:corte"),
        {"corte": fecha_corte},
    )
    return int(resultado.rowcount or 0)
