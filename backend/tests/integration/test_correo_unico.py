"""Pruebas PostgreSQL de unicidad de correo para A3b/M4."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import CorreoDuplicadoError
from app.repositories.acceso import usuario as repo
from app.services.acceso import auth_service

pytestmark = pytest.mark.integration


@pytest.fixture
def correo_prueba():
    return f"m4_{uuid4().hex}@example.com"


def crear_identidad(db, correo, sub=None):
    return auth_service.obtener_o_crear_usuario(
        db,
        {
            "sub": sub or f"user_{uuid4().hex}",
            "email": correo,
            "given_name": "Cliente",
            "family_name": "Prueba",
        },
    )


def test_crear_usuario_real(db, correo_prueba):
    usuario = crear_identidad(db, correo_prueba)

    assert usuario["id_usuario"] is not None
    assert usuario["correo"] == correo_prueba
    assert usuario["rol"] == "CLIENTE"


def test_normalizar_correo_real(db, correo_prueba):
    usuario = crear_identidad(
        db,
        f"  {correo_prueba.upper()}  ",
    )

    assert usuario["correo"] == correo_prueba


def test_identidad_original_conserva_usuario(db, correo_prueba):
    sub = f"user_{uuid4().hex}"

    original = crear_identidad(db, correo_prueba, sub)
    resultado = crear_identidad(db, correo_prueba, sub)

    assert resultado["id_usuario"] == original["id_usuario"]
    assert resultado["clerk_user_id"] == sub


@pytest.mark.parametrize(
    "variante",
    ["original", "mayusculas", "espacios"],
)
def test_rechazar_otra_identidad_real(
    db,
    correo_prueba,
    variante,
):
    original = crear_identidad(db, correo_prueba)

    correos = {
        "original": correo_prueba,
        "mayusculas": correo_prueba.upper(),
        "espacios": f" {correo_prueba} ",
    }

    with pytest.raises(CorreoDuplicadoError) as error:
        crear_identidad(db, correos[variante])

    assert error.value.status_code == 409

    resultado = repo.obtener_por_correo(db, correo_prueba)

    assert resultado["id_usuario"] == original["id_usuario"]
    assert resultado["clerk_user_id"] == original["clerk_user_id"]


@pytest.mark.parametrize(
    "variante",
    ["mayusculas", "espacios"],
)
def test_indice_impide_duplicados_directos(
    db,
    correo_prueba,
    variante,
):
    crear_identidad(db, correo_prueba)

    correo = correo_prueba.upper() if variante == "mayusculas" else f" {correo_prueba} "

    with pytest.raises(IntegrityError) as error:
        with db.begin_nested():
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
                        'Duplicado',
                        :correo,
                        now()
                    )
                """),
                {
                    "sub": f"user_{uuid4().hex}",
                    "correo": correo,
                },
            )

    assert error.value.orig.diag.constraint_name == "uq_usuario_correo_normalizado"

    assert db.execute(text("SELECT 1")).scalar_one() == 1


def test_conflicto_no_modifica_usuario_original(
    db,
    correo_prueba,
):
    original = crear_identidad(db, correo_prueba)

    with pytest.raises(CorreoDuplicadoError):
        crear_identidad(db, correo_prueba.upper())

    resultado = repo.obtener_por_clerk(
        db,
        original["clerk_user_id"],
    )

    assert resultado == original


def test_correo_unico_despues_del_conflicto(db, correo_prueba):
    crear_identidad(db, correo_prueba)

    with pytest.raises(CorreoDuplicadoError):
        crear_identidad(db, correo_prueba)

    cantidad = db.execute(
        text("""
            SELECT COUNT(*)
            FROM usuario
            WHERE lower(trim(correo)) = :correo
        """),
        {"correo": correo_prueba},
    ).scalar_one()

    assert cantidad == 1


def test_indice_unico_existe(db):
    indice = db.execute(
        text("""
            SELECT indexdef
            FROM pg_indexes
            WHERE schemaname = current_schema()
            AND tablename = 'usuario'
            AND indexname = 'uq_usuario_correo_normalizado'
        """)
    ).scalar_one()

    assert "CREATE UNIQUE INDEX" in indice
    assert "lower(" in indice.lower()
    assert "trim(" in indice.lower()


def test_registro_concurrente_mismo_correo(
    postgres_engine,
    correo_prueba,
    monkeypatch,
):
    """Dos identidades concurrentes no pueden compartir correo."""

    barrera = Barrier(2)
    buscar_original = repo.obtener_por_correo

    identidades = [
        f"user_{uuid4().hex}",
        f"user_{uuid4().hex}",
    ]

    def buscar_simultaneamente(db, correo):
        resultado = buscar_original(db, correo)
        barrera.wait(timeout=10)
        return resultado

    monkeypatch.setattr(
        repo,
        "obtener_por_correo",
        buscar_simultaneamente,
    )

    def registrar(sub):
        try:
            with postgres_engine.begin() as conexion:
                conexion.execute(text("SET LOCAL statement_timeout = '15s'"))

                crear_identidad(
                    conexion,
                    correo_prueba,
                    sub,
                )

            return 200

        except CorreoDuplicadoError as error:
            return error.status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(registrar, identidades))

        assert sorted(resultados) == [200, 409]

        with postgres_engine.connect() as conexion:
            cantidad = conexion.execute(
                text("""
                    SELECT COUNT(*)
                    FROM usuario
                    WHERE lower(trim(correo)) = :correo
                """),
                {"correo": correo_prueba},
            ).scalar_one()

            assert cantidad == 1

    finally:
        with postgres_engine.begin() as conexion:
            conexion.execute(
                text("""
                    DELETE FROM usuario
                    WHERE correo = :correo
                    AND clerk_user_id IN (:sub1, :sub2)
                """),
                {
                    "correo": correo_prueba,
                    "sub1": identidades[0],
                    "sub2": identidades[1],
                },
            )
