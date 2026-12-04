"""Infraestructura de pruebas de integración con PostgreSQL.

Autor: Brayan.
Tarea: A7c.
"""

import os
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.core.config import settings


@pytest.fixture(scope="session")
def test_database_url():
    """Obtiene y valida la conexión exclusiva de pruebas."""

    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        if os.getenv("CI", "").lower() == "true":
            pytest.fail("TEST_DATABASE_URL es obligatoria en CI.")

        pytest.skip("TEST_DATABASE_URL no está configurada.")

    url = make_url(database_url)

    if (
        url.get_backend_name() != "postgresql"
        or url.host not in {"localhost", "127.0.0.1"}
        or url.database != "viajaya_test"
        or url.username != "viajaya_test"
    ):
        pytest.fail(
            "Las pruebas requieren una base PostgreSQL local y exclusiva llamada viajaya_test."
        )

    return database_url


@pytest.fixture(scope="session")
def postgres_engine(test_database_url):
    """Crea el motor PostgreSQL para la sesión de pruebas."""

    engine = create_engine(
        test_database_url,
        pool_pre_ping=True,
    )

    try:
        with engine.connect() as connection:
            database, username = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

            assert database == "viajaya_test"
            assert username == "viajaya_test"

        yield engine

    finally:
        engine.dispose()


@pytest.fixture
def db(postgres_engine):
    """Proporciona una conexión y revierte los cambios al terminar."""

    with postgres_engine.connect() as connection:
        transaction = connection.begin()

        try:
            yield connection

        finally:
            if transaction.is_active:
                transaction.rollback()


@pytest.fixture
def usuario_cliente(db):
    """Crea un cliente ficticio."""

    identificador = uuid4().hex

    return db.scalar(
        text("""
            INSERT INTO usuario (
                clerk_user_id, nombre, apellido,
                correo, rol, fecha_registro
            )
            VALUES (
                :clerk, 'Cliente', 'Prueba',
                :correo, 'CLIENTE',
                timezone('America/Bogota', clock_timestamp())
            )
            RETURNING id_usuario
        """),
        {
            "clerk": f"test_{identificador}",
            "correo": f"{identificador}@example.com",
        },
    )


@pytest.fixture
def usuario_admin(db):
    """Crea un administrador ficticio."""

    identificador = uuid4().hex

    return db.scalar(
        text("""
            INSERT INTO usuario (
                clerk_user_id, nombre, apellido,
                correo, rol, fecha_registro
            )
            VALUES (
                :clerk, 'Administrador', 'Prueba',
                :correo, 'ADMINISTRADOR',
                timezone('America/Bogota', clock_timestamp())
            )
            RETURNING id_usuario
        """),
        {
            "clerk": f"admin_{identificador}",
            "correo": f"{identificador}@example.com",
        },
    )


@pytest.fixture
def ruta(db):
    """Crea una ruta intermunicipal de prueba."""

    return db.scalar(
        text("""
            INSERT INTO ruta (
                origen, destino, distancia_km,
                duracion_estimada_min, precio_base
            )
            VALUES (
                'Bucaramanga', 'Pamplona',
                120, 180, 50000
            )
            RETURNING id_ruta
        """)
    )


@pytest.fixture
def bus(db):
    """Crea un bus ficticio con capacidad para 16 pasajeros."""

    placa = uuid4().hex[:6].upper()

    return db.scalar(
        text("""
            INSERT INTO bus (
                placa, modelo, capacidad
            )
            VALUES (:placa, 'Bus de prueba', 16)
            RETURNING id_bus
        """),
        {"placa": placa},
    )


@pytest.fixture
def conductor(db):
    """Crea un conductor ficticio."""

    documento = str(uuid4().int % 10**10).zfill(10)

    return db.scalar(
        text("""
            INSERT INTO conductor (
                nombre, documento, licencia
            )
            VALUES (
                'Conductor Prueba',
                :documento, :licencia
            )
            RETURNING id_conductor
        """),
        {
            "documento": documento,
            "licencia": documento,
        },
    )


@pytest.fixture
def sillas(db, bus):
    """Crea las 16 sillas del bus de prueba."""

    resultado = db.execute(
        text("""
            INSERT INTO silla (
                id_bus, numero_silla,
                categoria, recargo
            )
            SELECT
                :bus,
                numero,
                'ESTANDAR',
                0
            FROM generate_series(1, 16) AS numero
            RETURNING id_silla
        """),
        {"bus": bus},
    )

    return list(resultado.scalars().all())


@pytest.fixture
def viaje(db, ruta, bus, conductor):
    """Crea un viaje que sale dentro de 48 horas."""

    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))

    salida = ahora + timedelta(hours=48)
    llegada = salida + timedelta(hours=3)

    return db.scalar(
        text("""
            INSERT INTO viaje (
                id_ruta, id_bus, id_conductor,
                fecha_salida, hora_salida,
                fecha_llegada_estimada, precio
            )
            VALUES (
                :ruta, :bus, :conductor,
                :fecha, :hora, :llegada, 50000
            )
            RETURNING id_viaje
        """),
        {
            "ruta": ruta,
            "bus": bus,
            "conductor": conductor,
            "fecha": salida.date(),
            "hora": salida.time(),
            "llegada": llegada,
        },
    )


@pytest.fixture
def escenario_compra(
    usuario_cliente,
    usuario_admin,
    ruta,
    bus,
    conductor,
    sillas,
    viaje,
):
    """Agrupa los datos necesarios para las pruebas de compra."""

    return {
        "id_usuario": usuario_cliente,
        "id_admin": usuario_admin,
        "id_ruta": ruta,
        "id_bus": bus,
        "id_conductor": conductor,
        "id_viaje": viaje,
        "sillas": sillas,
    }


@pytest.fixture
def crear_compra(db, escenario_compra):
    """Factory para crear compras pendientes o pagadas."""

    escenario = escenario_compra

    def crear(pagada=False, indice_silla=0):
        ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))

        valor = 50000
        puntos = valor // settings.puntos_por_pesos if pagada else 0

        estado_compra = "PAGADA" if pagada else "PENDIENTE"
        estado_tiquete = "ACTIVO" if pagada else "PENDIENTE"
        estado_reserva = "CONFIRMADA" if pagada else "ACTIVA"
        estado_pago = "APROBADO" if pagada else "PENDIENTE"

        id_usuario = escenario["id_usuario"]
        id_viaje = escenario["id_viaje"]
        id_silla = escenario["sillas"][indice_silla]

        id_compra = db.scalar(
            text("""
                INSERT INTO compra (
                    id_usuario, fecha_compra, total,
                    puntos_ganados, estado
                )
                VALUES (
                    :usuario, :fecha, :total,
                    :puntos, :estado
                )
                RETURNING id_compra
            """),
            {
                "usuario": id_usuario,
                "fecha": ahora,
                "total": valor,
                "puntos": puntos,
                "estado": estado_compra,
            },
        )

        id_tiquete = db.scalar(
            text("""
                INSERT INTO tiquete (
                    id_compra, id_viaje, id_silla,
                    nombre_pasajero, documento_pasajero,
                    valor, estado, codigo,
                    clase_pasaje, recargo_aplicado
                )
                VALUES (
                    :compra, :viaje, :silla,
                    'Pasajero Prueba', '1234567890',
                    :valor, :estado, :codigo,
                    'NORMAL', 0
                )
                RETURNING id_tiquete
            """),
            {
                "compra": id_compra,
                "viaje": id_viaje,
                "silla": id_silla,
                "valor": valor,
                "estado": estado_tiquete,
                "codigo": uuid4().hex[:8].upper(),
            },
        )

        id_reserva = db.scalar(
            text("""
                INSERT INTO reserva_silla (
                    id_viaje, id_silla, id_compra,
                    fecha_inicio, fecha_expiracion, estado
                )
                VALUES (
                    :viaje, :silla, :compra,
                    :inicio, :expiracion, :estado
                )
                RETURNING id_reserva
            """),
            {
                "viaje": id_viaje,
                "silla": id_silla,
                "compra": id_compra,
                "inicio": ahora,
                "expiracion": ahora + timedelta(minutes=10),
                "estado": estado_reserva,
            },
        )

        id_pago = db.scalar(
            text("""
                INSERT INTO pago (
                    id_compra, metodo, monto,
                    fecha, referencia_pasarela, estado
                )
                VALUES (
                    :compra, 'TARJETA', :monto,
                    :fecha, :referencia, :estado
                )
                RETURNING id_pago
            """),
            {
                "compra": id_compra,
                "monto": valor,
                "fecha": ahora,
                "referencia": uuid4().hex,
                "estado": estado_pago,
            },
        )

        if pagada:
            db.execute(
                text("""
                    UPDATE usuario
                    SET puntos_acumulados =
                        puntos_acumulados + :puntos
                    WHERE id_usuario = :usuario
                """),
                {
                    "puntos": puntos,
                    "usuario": id_usuario,
                },
            )

        return {
            "id_compra": id_compra,
            "id_tiquete": id_tiquete,
            "id_reserva": id_reserva,
            "id_pago": id_pago,
            "id_usuario": id_usuario,
            "id_viaje": id_viaje,
            "id_silla": id_silla,
            "valor": valor,
            "puntos": puntos,
        }

    return crear


@pytest.fixture
def compra_pendiente(crear_compra):
    """Proporciona una compra pendiente de pago."""

    return crear_compra(pagada=False)


@pytest.fixture
def compra_pagada(crear_compra):
    """Proporciona una compra pagada con un tiquete activo."""

    return crear_compra(pagada=True)


@pytest.fixture
def conexiones_independientes(postgres_engine):
    """Proporciona dos conexiones PostgreSQL independientes."""

    with postgres_engine.connect() as conexion_1:
        with postgres_engine.connect() as conexion_2:
            yield conexion_1, conexion_2
