"""Acceso a persistencia de Cancelacion."""

from sqlalchemy import text
from sqlalchemy.engine import Connection


def crear(
    db: Connection,
    id_tiquete: int,
    fecha,
    horas: int,
    porcentaje: int,
    monto,
) -> None:
    db.execute(
        text("""INSERT INTO cancelacion(
            id_tiquete,fecha_cancelacion,horas_anticipacion,
            porcentaje_reembolso,monto_reembolso)
        VALUES(:id,:n,:h,:p,:m)"""),
        {"id": id_tiquete, "n": fecha, "h": horas, "p": porcentaje, "m": monto},
    )
