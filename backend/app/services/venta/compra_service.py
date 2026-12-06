"""Reglas de negocio para consultar y abandonar compras."""

from fastapi import HTTPException
from sqlalchemy.engine import Connection


def detalle(db: Connection, id: int, user: int) -> dict:
    """Consulta una compra del usuario con sus tiquetes, reservas, pagos y fecha de expiracion
    mas cercana.
    """
    from app.repositories.venta import operaciones as ops

    c = ops.compra(db, id, user)
    c["tiquetes"] = ops.tiquetes_por_compra(db, id)
    c["reservas"] = ops.reservas_por_compra(db, id)
    c["pagos"] = ops.pagos_por_compra(db, id)
    c["fecha_expiracion"] = min(r["fecha_expiracion"] for r in c["reservas"])
    return c


def historial(db: Connection, user: int, page: int, size: int) -> list[dict]:
    """Expira las reservas vencidas y devuelve las compras del usuario mediante paginacion.
    """
    from app.repositories.venta import operaciones as ops

    ops.expirar(db)
    rows = ops.ids_compra_usuario(db, user, size, (page - 1) * size)
    return [ops.detalle(db, r["id_compra"], user) for r in rows]


def abandonar(db: Connection, id: int, user: int) -> dict:
    """Libera las reservas de una compra pendiente sin pago aprobado. Genera HTTP 409 si la
    compra ya fue pagada o tiene un pago aprobado.
    """
    from app.repositories.venta import operaciones as ops

    c = ops.compra(db, id, user, True)
    if c["estado"] == "PAGADA":
        raise HTTPException(409, "La compra ya fue pagada y no se puede abandonar.")
    if c["estado"] == "PENDIENTE":
        if ops.pago_aprobado(db, id):
            raise HTTPException(409, "La compra tiene un pago aprobado.")
        ops.liberar(db, id, "RECHAZADA")
    return ops.detalle(db, id, user)
