"""Persistencia de mensajes con verificación explícita de propiedad."""

import json

from sqlalchemy.engine import Connection

from app.repositories.venta.operaciones import filas, primero

ROLES = ("USUARIO", "ASISTENTE")


def guardar(
    db: Connection,
    id_conversacion: int,
    id_usuario: int,
    rol: str,
    contenido: str,
    metadatos: dict | None = None,
) -> dict:
    if rol not in ROLES:
        raise ValueError("Rol de mensaje no permitido.")
    return primero(
        db,
        """INSERT INTO mensaje_asistente(
            id_conversacion,rol,contenido,creado_en,metadatos)
        SELECT c.id_conversacion,:rol,:contenido,
            timezone('America/Bogota',now()),CAST(:m AS jsonb)
        FROM conversacion_asistente c
        WHERE c.id_conversacion=:id AND c.id_usuario=:u
        RETURNING *""",
        id=id_conversacion,
        u=id_usuario,
        rol=rol,
        contenido=contenido,
        m=json.dumps(metadatos or {}, ensure_ascii=False),
    )


def listar(db: Connection, id_conversacion: int, id_usuario: int, limite: int) -> list[dict]:
    return filas(
        db,
        """SELECT * FROM (
            SELECT m.* FROM mensaje_asistente m
            JOIN conversacion_asistente c USING(id_conversacion)
            WHERE c.id_conversacion=:id AND c.id_usuario=:u
            ORDER BY m.id_mensaje DESC LIMIT :l
        ) ORDER BY id_mensaje""",
        id=id_conversacion,
        u=id_usuario,
        l=limite,
    )
