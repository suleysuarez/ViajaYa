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
    return consultar(db, origen, destino, fecha, page, size)


def obtener_viaje(
    db: Connection,
    id_viaje: int,
    consultar: Callable[..., list[dict]],
) -> dict:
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
    obtener_viaje(db, id_viaje, consultar)
    return mapa(db, id_viaje)
