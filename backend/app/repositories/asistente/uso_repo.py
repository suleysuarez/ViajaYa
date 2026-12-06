"""Persistencia de contadores, presupuestos y consumo de tokens del asistente.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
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
            text(
                """SELECT count(*) AS usadas,
                greatest(0,ceil(extract(epoch FROM min(fecha_hora)+interval '1 hour'
                    - timezone('America/Bogota',now())))) AS espera
                FROM uso_asistente WHERE clave=:clave AND rechazada=false
                AND fecha_hora>timezone('America/Bogota',now())-interval '1 hour'"""
            ),
            {"clave": clave},
        ).mappings().one()
    )
    return {
        "usadas": row["usadas"],
        "limite": limite,
        "restantes": max(0, limite - row["usadas"]),
        "espera_segundos": int(row["espera"] or 0) if row["usadas"] >= limite else 0,
    }


def usadas_hoy(db: Connection, tipo: str | None = None) -> int:
    """Cuenta las llamadas al modelo del día en America/Bogota."""
    actual = ahora()
    inicio = actual.replace(hour=0, minute=0, second=0, microsecond=0)
    return contar_modelo_dia(db, inicio, tipo)


def bloquear_clave(db: Connection, clave: str) -> None:
    """Toma un bloqueo transaccional por clave en PostgreSQL para evitar carreras."""
    if getattr(getattr(db, "dialect", None), "name", "") == "postgresql":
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
    """Inserta un registro de uso y devuelve su identificador."""
    res = db.execute(
        text(
            """INSERT INTO uso_asistente(clave,tipo,fecha_hora,uso_modelo,modelo,rechazada)
            VALUES (:c,:t,:f,:um,:m,:r) RETURNING id"""
        ),
        {"c": clave, "t": tipo, "f": fecha_hora, "um": uso_modelo, "m": modelo, "r": rechazada},
    )
    return int(res.scalar_one())


def actualizar_uso_modelo(db: Connection, id_registro: int, modelo: str | None) -> None:
    """Marca un registro aceptado como consumo efectivo del modelo."""
    db.execute(
        text("UPDATE uso_asistente SET uso_modelo=true,modelo=:m WHERE id=:id"),
        {"id": id_registro, "m": modelo},
    )


def registrar_tokens(
    db: Connection, id_registro: int, tokens_entrada: int, tokens_salida: int
) -> None:
    """Acumula tokens de cada ronda/reintento sin guardar contenido del prompt."""
    db.execute(
        text(
            """UPDATE uso_asistente SET
            tokens_entrada=tokens_entrada+:entrada,
            tokens_salida=tokens_salida+:salida
            WHERE id=:id"""
        ),
        {
            "id": id_registro,
            "entrada": max(0, int(tokens_entrada)),
            "salida": max(0, int(tokens_salida)),
        },
    )


def eliminar_registro(db: Connection, id_registro: int) -> None:
    """Elimina un registro de uso mediante su identificador."""
    db.execute(text("DELETE FROM uso_asistente WHERE id=:id"), {"id": id_registro})


def contar_ventana(db: Connection, clave: str, desde: datetime) -> dict:
    """Cuenta consultas no rechazadas posteriores al inicio de la ventana. Devuelve
    tambien la fecha de la primera consulta contabilizada.
    """
    row = (
        db.execute(
            text(
                """SELECT count(*) AS usadas,min(fecha_hora) AS primera
                FROM uso_asistente WHERE clave=:clave AND rechazada=false AND fecha_hora>:desde"""
            ),
            {"clave": clave, "desde": desde},
        ).mappings().one()
    )
    return {"usadas": int(row["usadas"] or 0), "primera": row["primera"]}


def contar_dia(db: Connection, clave: str, inicio_dia: datetime) -> int:
    """Cuenta las consultas no rechazadas de una clave desde el inicio del dia."""
    row = db.execute(
        text(
            """SELECT count(*) AS usadas FROM uso_asistente
            WHERE clave=:clave AND rechazada=false AND fecha_hora>=:inicio"""
        ),
        {"clave": clave, "inicio": inicio_dia},
    ).mappings().one()
    return int(row["usadas"] or 0)


def contar_modelo_dia(db: Connection, inicio_dia: datetime, tipo: str | None = None) -> int:
    """Cuenta los usos efectivos del modelo no rechazados desde el inicio del dia.
    Permite filtrar por tipo de solicitante.
    """
    condicion = "AND tipo=:tipo" if tipo is not None else ""
    parametros: dict[str, object] = {"inicio": inicio_dia}
    if tipo is not None:
        parametros["tipo"] = tipo
    row = db.execute(
        text(
            f"""SELECT count(*) AS total FROM uso_asistente
            WHERE uso_modelo=true AND rechazada=false AND fecha_hora>=:inicio {condicion}"""
        ),
        parametros,
    ).mappings().one()
    return int(row["total"] or 0)


def contar_tokens_dia(
    db: Connection, inicio_dia: datetime, clave: str | None = None, tipo: str | None = None
) -> int:
    """Suma entrada y salida por solicitante, tipo o globalmente."""
    condiciones = ["fecha_hora>=:inicio"]
    parametros: dict[str, object] = {"inicio": inicio_dia}
    if clave is not None:
        condiciones.append("clave=:clave")
        parametros["clave"] = clave
    if tipo is not None:
        condiciones.append("tipo=:tipo")
        parametros["tipo"] = tipo
    row = db.execute(
        text(
            "SELECT COALESCE(SUM(tokens_entrada+tokens_salida),0) AS total "
            "FROM uso_asistente WHERE " + " AND ".join(condiciones)
        ),
        parametros,
    ).mappings().one()
    return int(row["total"] or 0)


def resumen_dia(db: Connection, inicio_dia: datetime) -> dict:
    """Agrega consumo sin exponer claves, prompts ni datos personales."""
    row = db.execute(
        text(
            """SELECT
            count(*) FILTER (WHERE tipo='PUBLICO' AND rechazada=false) AS consultas_publico,
            count(*) FILTER (WHERE tipo='REGISTRADO' AND rechazada=false) AS consultas_registrado,
            count(*) FILTER (
                WHERE tipo='PUBLICO' AND uso_modelo=true AND rechazada=false
            ) AS modelo_publico,
            count(*) FILTER (
                WHERE tipo='REGISTRADO' AND uso_modelo=true AND rechazada=false
            ) AS modelo_registrado,
            count(*) FILTER (WHERE rechazada=true AND tipo='PUBLICO') AS rechazadas_publico,
            count(*) FILTER (WHERE rechazada=true AND tipo='REGISTRADO') AS rechazadas_registrado,
            COALESCE(
                SUM(tokens_entrada+tokens_salida) FILTER (WHERE tipo='PUBLICO'),0
            ) AS tokens_publico,
            COALESCE(
                SUM(tokens_entrada+tokens_salida) FILTER (WHERE tipo='REGISTRADO'),0
            ) AS tokens_registrado
            FROM uso_asistente WHERE fecha_hora>=:inicio"""
        ),
        {"inicio": inicio_dia},
    ).mappings().one()
    return {k: int(v or 0) for k, v in row.items()}


def limpiar_antiguos(db: Connection, fecha_actual: datetime, horas: int = 24) -> int:
    """Elimina registros de uso con más de las horas indicadas."""
    res = db.execute(
        text("DELETE FROM uso_asistente WHERE fecha_hora<:corte"),
        {"corte": fecha_actual - timedelta(hours=horas)},
    )
    return int(res.rowcount or 0)
