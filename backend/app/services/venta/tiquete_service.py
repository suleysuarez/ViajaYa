"""Consultas de tiquetes del cliente autenticado."""

from sqlalchemy.engine import Connection


def listar_tiquetes(db: Connection, user: int, page: int, size: int) -> list[dict]:
    """Lista los tiquetes del usuario mediante paginacion, ordenados por identificador
    descendente.
    """
    from app.repositories.venta import operaciones as ops

    return ops.filas(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u ORDER BY id_tiquete DESC LIMIT :s OFFSET :o",
        u=user,
        s=size,
        o=(page - 1) * size,
    )


def obtener_tiquete(db: Connection, user: int, id: int) -> dict:
    """Consulta un tiquete por identificador y propietario."""
    from app.repositories.venta import operaciones as ops

    return ops.primero(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u AND id_tiquete=:id",
        u=user,
        id=id,
    )
