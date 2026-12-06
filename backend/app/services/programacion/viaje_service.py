"""Orquestación de la consulta pública de viajes y sillas."""

from collections.abc import Callable
from datetime import date

from fastapi import HTTPException
from sqlalchemy.engine import Connection


def listar_viajes(
    db: Connection,
    origen: str | None,
    destino: str | None,
    fecha: date | None,
    page: int,
    size: int,
    consultar: Callable[..., list[dict]],
) -> list[dict]:
    """Delega la consulta paginada de viajes con filtros de ruta y fecha."""
    return consultar(db, origen, destino, fecha, page, size)


def obtener_viaje(
    db: Connection,
    id_viaje: int,
    consultar: Callable[..., list[dict]],
) -> dict:
    """Recupera un viaje disponible por identificador.

    Genera HTTP 404 cuando la consulta no devuelve resultados.
    """
    resultados = consultar(db, None, None, None, 1, 1, id_viaje)
    if not resultados:
        raise HTTPException(404, "Viaje no disponible.")
    return resultados[0]


def mapa_sillas(
    db: Connection,
    id_viaje: int,
    consultar: Callable[..., list[dict]],
    mapa: Callable[..., list[dict]],
) -> list[dict]:
    """Comprueba la disponibilidad del viaje antes de consultar sus sillas."""
    obtener_viaje(db, id_viaje, consultar)
    return mapa(db, id_viaje)
