"""Pruebas de infraestructura PostgreSQL.

Autor: Brayan.
Tarea: A7c.
"""

import pytest
from sqlalchemy import inspect, text

pytestmark = pytest.mark.integration


def test_conexion_postgresql(db):
    resultado = db.execute(text("SELECT 1")).scalar_one()

    assert resultado == 1


def test_base_datos_aislada(db):
    nombre = db.execute(text("SELECT current_database()")).scalar_one()

    assert nombre == "viajaya_test"


def test_version_postgresql(db):
    version = db.execute(text("SHOW server_version_num")).scalar_one()

    assert 160000 <= int(version) < 170000


def test_tablas_del_dominio(db):
    tablas = set(inspect(db).get_table_names())

    esperadas = {
        "alembic_version",
        "usuario",
        "bus",
        "conductor",
        "ruta",
        "viaje",
        "silla",
        "compra",
        "pago",
        "tiquete",
        "cancelacion",
        "reserva_silla",
        "conversacion_asistente",
        "mensaje_asistente",
        "uso_asistente",
    }

    assert esperadas.issubset(tablas)


def test_rollback_transaccion(postgres_engine):
    with postgres_engine.connect() as connection:
        transaction = connection.begin()

        connection.execute(text("CREATE TABLE a7c_rollback_probe (id INTEGER PRIMARY KEY)"))

        connection.execute(text("INSERT INTO a7c_rollback_probe VALUES (1)"))

        cantidad = connection.execute(text("SELECT COUNT(*) FROM a7c_rollback_probe")).scalar_one()

        assert cantidad == 1

        transaction.rollback()

    with postgres_engine.connect() as connection:
        assert not inspect(connection).has_table("a7c_rollback_probe")
