"""Pruebas de aislamiento entre conexiones PostgreSQL.

Autor: Brayan.
Tarea: A7c.
"""

from uuid import uuid4

import pytest
from sqlalchemy import text

pytestmark = pytest.mark.integration


@pytest.fixture
def tabla_aislamiento(postgres_engine):
    """Crea una tabla exclusiva y la elimina al finalizar."""

    tabla = f"a7c_{uuid4().hex}"

    with postgres_engine.begin() as db:
        db.execute(text(f"CREATE TABLE {tabla} (id INTEGER PRIMARY KEY)"))

    try:
        yield tabla

    finally:
        with postgres_engine.begin() as db:
            db.execute(text(f"DROP TABLE IF EXISTS {tabla}"))


def test_conexiones_independientes(conexiones_independientes):
    conexion_1, conexion_2 = conexiones_independientes

    pid_1 = conexion_1.scalar(text("SELECT pg_backend_pid()"))
    pid_2 = conexion_2.scalar(text("SELECT pg_backend_pid()"))

    assert pid_1 != pid_2


def test_datos_sin_commit_no_son_visibles(
    tabla_aislamiento,
    conexiones_independientes,
):
    conexion_1, conexion_2 = conexiones_independientes

    conexion_1.execute(text(f"INSERT INTO {tabla_aislamiento} VALUES (1)"))

    cantidad = conexion_2.scalar(text(f"SELECT COUNT(*) FROM {tabla_aislamiento}"))

    assert cantidad == 0

    conexion_1.rollback()


def test_datos_confirmados_son_visibles(
    tabla_aislamiento,
    conexiones_independientes,
):
    conexion_1, conexion_2 = conexiones_independientes

    conexion_1.execute(text(f"INSERT INTO {tabla_aislamiento} VALUES (1)"))

    conexion_1.commit()

    cantidad = conexion_2.scalar(text(f"SELECT COUNT(*) FROM {tabla_aislamiento}"))

    assert cantidad == 1


def test_rollback_no_persiste_datos(
    tabla_aislamiento,
    conexiones_independientes,
):
    conexion_1, conexion_2 = conexiones_independientes

    conexion_1.execute(text(f"INSERT INTO {tabla_aislamiento} VALUES (1)"))

    conexion_1.rollback()

    cantidad = conexion_2.scalar(text(f"SELECT COUNT(*) FROM {tabla_aislamiento}"))

    assert cantidad == 0
