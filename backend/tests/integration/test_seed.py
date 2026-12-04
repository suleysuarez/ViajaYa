"""Validación de los datos ficticios de integración.

Autor: Brayan.
Tarea: A7c.
"""

import pytest
from sqlalchemy import text

pytestmark = pytest.mark.integration


def test_usuario_cliente(db, usuario_cliente):
    rol = db.scalar(
        text("""
            SELECT rol FROM usuario
            WHERE id_usuario = :id
        """),
        {"id": usuario_cliente},
    )

    assert rol == "CLIENTE"


def test_usuario_admin(db, usuario_admin):
    rol = db.scalar(
        text("""
            SELECT rol FROM usuario
            WHERE id_usuario = :id
        """),
        {"id": usuario_admin},
    )

    assert rol == "ADMINISTRADOR"


def test_ruta_creada(db, ruta):
    datos = (
        db.execute(
            text("""
            SELECT origen, destino, precio_base
            FROM ruta WHERE id_ruta = :id
        """),
            {"id": ruta},
        )
        .mappings()
        .one()
    )

    assert datos["origen"] == "Bucaramanga"
    assert datos["destino"] == "Pamplona"
    assert datos["precio_base"] == 50000


def test_bus_creado(db, bus):
    capacidad = db.scalar(
        text("""
            SELECT capacidad FROM bus
            WHERE id_bus = :id
        """),
        {"id": bus},
    )

    assert capacidad == 16


def test_conductor_creado(db, conductor):
    estado = db.scalar(
        text("""
            SELECT estado FROM conductor
            WHERE id_conductor = :id
        """),
        {"id": conductor},
    )

    assert estado == "ACTIVO"


def test_sillas_creadas(db, bus, sillas):
    cantidad = db.scalar(
        text("""
            SELECT COUNT(*) FROM silla
            WHERE id_bus = :id
        """),
        {"id": bus},
    )

    assert len(sillas) == 16
    assert cantidad == 16
    assert len(set(sillas)) == 16


def test_viaje_programado(db, viaje):
    datos = (
        db.execute(
            text("""
            SELECT
                estado,
                precio,
                fecha_salida + hora_salida AS salida,
                fecha_llegada_estimada
            FROM viaje
            WHERE id_viaje = :id
        """),
            {"id": viaje},
        )
        .mappings()
        .one()
    )

    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))

    assert datos["estado"] == "PROGRAMADO"
    assert datos["precio"] == 50000
    assert datos["salida"] > ahora
    assert datos["fecha_llegada_estimada"] > datos["salida"]


def test_escenario_compra(db, escenario_compra):
    escenario = escenario_compra

    datos = (
        db.execute(
            text("""
            SELECT id_ruta, id_bus, id_conductor
            FROM viaje
            WHERE id_viaje = :id
        """),
            {"id": escenario["id_viaje"]},
        )
        .mappings()
        .one()
    )

    assert datos["id_ruta"] == escenario["id_ruta"]
    assert datos["id_bus"] == escenario["id_bus"]
    assert datos["id_conductor"] == escenario["id_conductor"]

    assert escenario["id_usuario"] != escenario["id_admin"]
    assert len(escenario["sillas"]) == 16
