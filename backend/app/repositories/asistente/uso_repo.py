"""
Módulo: uso_repo
Autor: [pendiente]
Descripción: Consultas y registros transaccionales de uso y límites del asistente en uso_asistente.
Modificado por:
"""

from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.tiempo import ahora


def registrar(db: Connection, clave: str, tipo: str) -> None:
    """Registra una llamada al modelo con la hora actual de Colombia."""
    registrar_uso(db, clave, tipo, ahora(), uso_modelo=True, modelo=None, rechazada=False)


def saldo(db: Connection, clave: str, limite: int) -> dict:
    """Consulta el saldo horario heredado para compatibilidad."""
    row = (
        db.execute(
            text("""SELECT count(*) AS usadas,
        greatest(0,ceil(extract(epoch FROM min(fecha_hora)+interval '1 hour'
            - timezone('America/Bogota',now())))) AS espera
        FROM uso_asistente WHERE clave=:clave AND rechazada=false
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


def usadas_hoy(db: Connection, tipo: str | None = None) -> int:
    """Cuenta las llamadas al modelo registradas en el día actual (America/Bogota)."""
    actual = ahora()
    inicio_dia = actual.replace(hour=0, minute=0, second=0, microsecond=0)
    return contar_modelo_dia(db, inicio_dia, tipo)


def bloquear_clave(db: Connection, clave: str) -> None:
    """Toma un bloqueo transaccional por clave en PostgreSQL para evitar carreras."""
    dialecto = getattr(getattr(db, "dialect", None), "name", "")
    if dialecto == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:clave))"), {"clave": clave})


def registrar_uso(
    db: Connection,
    clave: str,
    tipo: str,
    fecha_hora: datetime,
    uso_modelo: bool = False,
    modelo: str | None = None,
    rechazada: bool = False,
) -> int:
    """Inserta un registro en uso_asistente y devuelve su id."""
    res = db.execute(
        text(
            """INSERT INTO uso_asistente(clave, tipo, fecha_hora, uso_modelo, modelo, rechazada)
            VALUES (:c, :t, :f, :um, :m, :r)
            RETURNING id"""
        ),
        {
            "c": clave,
            "t": tipo,
            "f": fecha_hora,
            "um": uso_modelo,
            "m": modelo,
            "r": rechazada,
        },
    )
    return int(res.scalar_one())


def actualizar_uso_modelo(db: Connection, id_registro: int, modelo: str | None) -> None:
    """Marca un registro aceptado como consumo efectivo del modelo."""
    db.execute(
        text("UPDATE uso_asistente SET uso_modelo = true, modelo = :m WHERE id = :id"),
        {"id": id_registro, "m": modelo},
    )


def eliminar_registro(db: Connection, id_registro: int) -> None:
    """Elimina un registro tentativo cuando la solicitud supera el límite."""
    db.execute(text("DELETE FROM uso_asistente WHERE id = :id"), {"id": id_registro})


def contar_ventana(db: Connection, clave: str, desde: datetime) -> dict:
    """Cuenta consultas aceptadas de una clave desde una fecha dada y devuelve la más antigua."""
    row = (
        db.execute(
            text(
                """SELECT count(*) AS usadas, min(fecha_hora) AS primera
                FROM uso_asistente
                WHERE clave = :clave AND rechazada = false AND fecha_hora > :desde"""
            ),
            {"clave": clave, "desde": desde},
        )
        .mappings()
        .one()
    )
    return {"usadas": int(row["usadas"] or 0), "primera": row["primera"]}


def contar_dia(db: Connection, clave: str, inicio_dia: datetime) -> int:
    """Cuenta consultas aceptadas de una clave en el día calendario actual."""
    row = (
        db.execute(
            text(
                """SELECT count(*) AS usadas
                FROM uso_asistente
                WHERE clave = :clave AND rechazada = false AND fecha_hora >= :inicio"""
            ),
            {"clave": clave, "inicio": inicio_dia},
        )
        .mappings()
        .one()
    )
    return int(row["usadas"] or 0)


def contar_modelo_dia(db: Connection, inicio_dia: datetime, tipo: str | None = None) -> int:
    """Cuenta llamadas al modelo aceptadas en el día actual (opcionalmente por tipo)."""
    if tipo is None:
        sql = """SELECT count(*) AS total
        FROM uso_asistente
        WHERE uso_modelo = true AND rechazada = false AND fecha_hora >= :inicio"""
        params: dict[str, object] = {"inicio": inicio_dia}
    else:
        sql = """SELECT count(*) AS total
        FROM uso_asistente
        WHERE tipo = :tipo AND uso_modelo = true AND rechazada = false AND fecha_hora >= :inicio"""
        params = {"tipo": tipo, "inicio": inicio_dia}
    row = db.execute(text(sql), params).mappings().one()
    return int(row["total"] or 0)


def resumen_dia(db: Connection, inicio_dia: datetime) -> dict:
    """Agrega el consumo diario para monitoreo sin exponer claves ni datos personales."""
    row = (
        db.execute(
            text(
                """SELECT
                count(*) FILTER (WHERE tipo = 'PUBLICO' AND rechazada = false)
                    AS consultas_publico,
                count(*) FILTER (WHERE tipo = 'REGISTRADO' AND rechazada = false)
                    AS consultas_registrado,
                count(*) FILTER (WHERE tipo = 'PUBLICO' AND uso_modelo = true AND rechazada = false)
                    AS modelo_publico,
                count(*) FILTER (
                    WHERE tipo = 'REGISTRADO' AND uso_modelo = true AND rechazada = false
                ) AS modelo_registrado,
                count(*) FILTER (WHERE rechazada = true AND tipo = 'PUBLICO')
                    AS rechazadas_publico,
                count(*) FILTER (WHERE rechazada = true AND tipo = 'REGISTRADO')
                    AS rechazadas_registrado
                FROM uso_asistente
                WHERE fecha_hora >= :inicio"""
            ),
            {"inicio": inicio_dia},
        )
        .mappings()
        .one()
    )
    return {
        "consultas_publico": int(row["consultas_publico"] or 0),
        "consultas_registrado": int(row["consultas_registrado"] or 0),
        "modelo_publico": int(row["modelo_publico"] or 0),
        "modelo_registrado": int(row["modelo_registrado"] or 0),
        "rechazadas_publico": int(row["rechazadas_publico"] or 0),
        "rechazadas_registrado": int(row["rechazadas_registrado"] or 0),
    }


def limpiar_antiguos(db: Connection, fecha_actual: datetime, dias: int = 2) -> int:
    """Elimina registros de uso_asistente con más de `dias` días de antigüedad."""
    corte = fecha_actual - timedelta(days=dias)
    res = db.execute(
        text("DELETE FROM uso_asistente WHERE fecha_hora < :corte"),
        {"corte": corte},
    )
    return int(res.rowcount or 0)
