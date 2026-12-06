"""Acceso a persistencia de Ruta."""

from sqlalchemy import func, select
from sqlalchemy.engine import Connection

from app.models.programacion.ruta import Ruta


def listar(
    db: Connection,
    origen: str | None,
    destino: str | None,
    page: int,
    size: int,
) -> list[dict]:
    """Lista rutas activas con filtros de origen y destino sin distinguir mayusculas,
    orden estable y paginacion.
    """
    stmt = select(Ruta.__table__).where(Ruta.estado == "ACTIVA")
    if origen:
        stmt = stmt.where(func.lower(Ruta.origen) == origen.strip().lower())
    if destino:
        stmt = stmt.where(func.lower(Ruta.destino) == destino.strip().lower())
    stmt = (
        stmt.order_by(Ruta.origen, Ruta.destino, Ruta.id_ruta)
        .limit(size)
        .offset((page - 1) * size)
    )
    return [dict(row) for row in db.execute(stmt).mappings()]
