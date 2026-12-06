"""Orquestación de la consulta pública de rutas activas."""

from sqlalchemy.engine import Connection

from app.repositories.programacion import ruta as repo


def listar_rutas(
    db: Connection,
    origen: str | None,
    destino: str | None,
    page: int,
    size: int,
) -> list[dict]:
    """Consulta rutas mediante filtros de origen, destino y paginacion."""
    return repo.listar(db, origen, destino, page, size)
