"""Verifica la migración 0004 ante datos históricos."""

from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import text

pytestmark = pytest.mark.integration


def cargar_migracion():
    from importlib.util import module_from_spec, spec_from_file_location
    from pathlib import Path

    ruta = Path(__file__).resolve().parents[2] / "alembic" / "versions" / "0004_correo_unico.py"

    spec = spec_from_file_location("migracion_m4", ruta)
    modulo = module_from_spec(spec)
    spec.loader.exec_module(modulo)

    return modulo


def insertar_usuario(db, correo):
    db.execute(
        text("""
            INSERT INTO usuario (
                clerk_user_id,
                nombre,
                apellido,
                correo,
                fecha_registro
            )
            VALUES (
                :sub,
                'Cliente',
                'Historico',
                :correo,
                now()
            )
        """),
        {
            "sub": f"user_{uuid4().hex}",
            "correo": correo,
        },
    )


def test_migracion_rechaza_duplicados_historicos(db):
    modulo = cargar_migracion()

    correo = f"m4_{uuid4().hex}@example.com"

    contexto = MigrationContext.configure(db)

    with Operations.context(contexto):
        modulo.downgrade()

        insertar_usuario(db, correo)
        insertar_usuario(db, correo.upper())

        with pytest.raises(
            RuntimeError,
            match="grupos de correos duplicados",
        ):
            modulo.upgrade()

        cantidad = db.execute(
            text("""
                SELECT COUNT(*)
                FROM usuario
                WHERE lower(trim(correo)) = :correo
            """),
            {"correo": correo},
        ).scalar_one()

        assert cantidad == 2


def test_migracion_normaliza_correos_historicos(db):
    modulo = cargar_migracion()

    correo = f"m4_{uuid4().hex}@example.com"

    contexto = MigrationContext.configure(db)

    with Operations.context(contexto):
        modulo.downgrade()

        insertar_usuario(db, f" {correo.upper()} ")

        modulo.upgrade()

        resultado = db.execute(
            text("""
                SELECT correo
                FROM usuario
                WHERE lower(trim(correo)) = :correo
            """),
            {"correo": correo},
        ).scalar_one()

        assert resultado == correo

        indice = db.execute(
            text("""
                SELECT COUNT(*)
                FROM pg_indexes
                WHERE schemaname = current_schema()
                AND tablename = 'usuario'
                AND indexname = 'uq_usuario_correo_normalizado'
            """)
        ).scalar_one()

        assert indice == 1
