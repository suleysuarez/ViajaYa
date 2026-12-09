"""Persistencia de mensajes con verificación explícita de propiedad.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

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
    tokens_entrada: int = 0,
    tokens_salida: int = 0,
    modelo: str | None = None,
    origen: str | None = None,
) -> dict:
    """Persiste un mensaje comprobando el rol y la propiedad de la conversacion.
    Incluye metadatos y contadores de tokens no negativos.
    """
    if rol not in ROLES:
        raise ValueError("Rol de mensaje no permitido.")
    return primero(
        db,
        """INSERT INTO mensaje_asistente(
            id_conversacion,rol,contenido,creado_en,metadatos,
            tokens_entrada,tokens_salida,modelo,origen)
        SELECT c.id_conversacion,:rol,:contenido,timezone('America/Bogota',now()),
            CAST(:m AS jsonb),:te,:ts,:modelo,:origen
        FROM conversacion_asistente c
        WHERE c.id_conversacion=:id AND c.id_usuario=:u
        RETURNING *""",
        id=id_conversacion,
        u=id_usuario,
        rol=rol,
        contenido=contenido,
        m=json.dumps(metadatos or {}, ensure_ascii=False),
        te=max(0, tokens_entrada),
        ts=max(0, tokens_salida),
        modelo=modelo,
        origen=origen,
    )


def listar(
    db: Connection, id_conversacion: int, id_usuario: int, limite: int | None = None,
    antes_de: int | None = None,
) -> list[dict]:
    """Recupera los mensajes recientes de una conversacion del usuario.

    Soporta paginacion por cursor con ``antes_de``: devuelve mensajes anteriores
    al identificador dado (para scroll infinito hacia arriba). Limita el
    resultado a un maximo de 200 mensajes en orden cronologico.
    """
    if limite is None:
        limite = 100
    condicion_antes = ""
    params: dict = {"id": id_conversacion, "u": id_usuario, "l": min(max(limite, 1), 200)}
    if antes_de is not None:
        condicion_antes = "AND m.id_mensaje < :ad"
        params["ad"] = antes_de
    return filas(
        db,
        f"""SELECT * FROM (
            SELECT m.* FROM mensaje_asistente m
            JOIN conversacion_asistente c USING(id_conversacion)
            WHERE c.id_conversacion=:id AND c.id_usuario=:u {condicion_antes}
            ORDER BY m.id_mensaje DESC LIMIT :l
        ) ORDER BY id_mensaje""",
        **params,
    )
