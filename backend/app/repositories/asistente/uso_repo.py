"""Control de cupo horario del asistente usando la tabla existente."""

from sqlalchemy import text
from sqlalchemy.engine import Connection


def registrar(db: Connection, clave: str, tipo: str) -> None:
    db.execute(
        text("""INSERT INTO uso_asistente(clave,tipo,fecha_hora)
        VALUES (:c,:t,timezone('America/Bogota',now()))"""),
        {"c": clave, "t": tipo},
    )


def saldo(db: Connection, clave: str, limite: int) -> dict:
    row = (
        db.execute(
            text("""SELECT count(*) AS usadas,
        greatest(0,ceil(extract(epoch FROM min(fecha_hora)+interval '1 hour'
            - timezone('America/Bogota',now())))) AS espera
        FROM uso_asistente WHERE clave=:clave
        AND fecha_hora>timezone('America/Bogota',now())-interval '1 hour'"""),
            {"clave": clave},
        )
        .mappings()
        .one()
    )
    return {
        "usadas": row["usadas"],
        "limite": limite,
        "restantes": max(0, limite - row["usadas"]),
        "espera_segundos": int(row["espera"] or 0) if row["usadas"] >= limite else 0,
    }
