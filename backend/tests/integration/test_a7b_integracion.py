"""Pruebas de integración A7b — Postgres: indicadores, cancelación, retiro y límites.

Autor: [pendiente]
Tarea: A7b.

Cubre:
- KPIs / indicadores (conteo sin duplicación por pagos, cálculo neto/reembolsos).
- Cancelación de viaje con ventas y consistencia de reserva/tiquete.
- Retiro de bus y retiro de ruta con ventas/viajes.
- Límite de reservas pendientes por usuario y consistencia transaccional.

Estas pruebas requieren PostgreSQL local (TEST_DATABASE_URL). Se omiten si no
está configurada.
"""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.core.config import settings
from app.services import gestion as gestion_service
from app.services.venta import cancelacion_service, reserva_service

pytestmark = pytest.mark.integration


def crear_pago_duplicado(db, id_compra, id_usuario, monto):
    """Crea un segundo pago APROBADO para la misma compra (simula duplicación)."""
    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    id_pago = db.scalar(
        text("""
            INSERT INTO pago (id_compra, metodo, monto, fecha,
                              referencia_pasarela, estado, idempotency_key)
            VALUES (:compra, 'TARJETA', :monto, :fecha, :ref, 'APROBADO', :clave)
            RETURNING id_pago
        """),
        {
            "compra": id_compra,
            "monto": monto,
            "fecha": ahora,
            "ref": f"dup_{id_compra}_{uuid4().hex[:8]}",
            "clave": f"idem_dup_{id_compra}",
        },
    )
    db.execute(
        text("""
            UPDATE usuario
            SET puntos_acumulados = puntos_acumulados + :puntos
            WHERE id_usuario = :usuario
        """),
        {"puntos": monto // settings.puntos_por_pesos, "usuario": id_usuario},
    )
    return id_pago


# --- KPIs / indicadores ---


def test_indicadores_ventas_sin_duplicacion_por_pago_repetido(
    db, compra_pagada, crear_compra, viaje
):
    """Dos pagos aprobados para la misma compra no duplican los vendidos."""
    compra = compra_pagada

    # Segundo pago aprobado para la misma compra.
    crear_pago_duplicado(
        db, compra["id_compra"], compra["id_usuario"], compra["valor"]
    )

    desde = date.today()
    hasta = desde + timedelta(days=1)

    indicadores = gestion_service.indicadores_avanzados(
        db, desde, hasta
    )

    assert indicadores.vendidos == 1, "No debe duplicar por pago repetido"
    assert indicadores.ventas_brutas == Decimal(str(compra["valor"]))
    assert indicadores.reembolsos == Decimal("0")
    assert indicadores.ingresos_netos == Decimal(str(compra["valor"]))


def test_indicadores_compra_pendiente_no_suma(db, compra_pendiente):
    """Las compras PENDIENTE no aportan ventas brutas."""
    desde = date.today()
    hasta = desde + timedelta(days=1)

    indicadores = gestion_service.indicadores_avanzados(
        db, desde, hasta
    )

    assert indicadores.vendidos == 0
    assert indicadores.ventas_brutas == Decimal("0")
    assert indicadores.ingresos_netos == Decimal("0")


def test_indicadores_tiquete_pendiente_no_suma(db, crear_compra, viaje):
    """Los tiquetes PENDIENTE de compras pagadas no cuentan como vendidos."""
    _ = crear_compra(pagada=True)  # tiquete ACTIVO
    crear_compra(pagada=False)  # tiquete PENDIENTE

    desde = date.today()
    hasta = desde + timedelta(days=1)

    indicadores = gestion_service.indicadores_avanzados(
        db, desde, hasta
    )

    assert indicadores.vendidos == 1
    assert indicadores.ventas_brutas == Decimal("50000")


def test_indicadores_con_reembolso(db, compra_pagada, crear_compra, viaje):
    """Ingresos netos = ventas brutas - reembolsos (puede ser negativo)."""
    compra = compra_pagada

    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    db.execute(
        text("""
            INSERT INTO cancelacion (
                id_tiquete, fecha_cancelacion, horas_anticipacion,
                porcentaje_reembolso, monto_reembolso
            )
            VALUES (:tiquete, :fecha, :horas, :porcentaje, :monto)
        """),
        {
            "tiquete": compra["id_tiquete"],
            "fecha": ahora,
            "horas": 48,
            "porcentaje": 90,
            "monto": Decimal("45000.00"),
        },
    )

    desde = date.today()
    hasta = desde + timedelta(days=1)

    indicadores = gestion_service.indicadores_avanzados(
        db, desde, hasta
    )

    assert indicadores.ventas_brutas == Decimal("50000")
    assert indicadores.reembolsos == Decimal("45000")
    assert indicadores.ingresos_netos == Decimal("5000")


def test_indicadores_filtros_ruta_bus_conductor(
    db, compra_pagada, crear_compra, viaje, ruta, bus, conductor
):
    """Los filtros id_ruta, id_bus e id_conductor se aplican correctamente."""
    desde = date.today()
    hasta = desde + timedelta(days=1)

    sin_filtros = gestion_service.indicadores_avanzados(db, desde, hasta)
    con_ruta = gestion_service.indicadores_avanzados(
        db, desde, hasta, id_ruta=ruta
    )
    con_bus = gestion_service.indicadores_avanzados(
        db, desde, hasta, id_bus=bus
    )
    con_conductor = gestion_service.indicadores_avanzados(
        db, desde, hasta, id_conductor=conductor
    )

    assert sin_filtros.vendidos == con_ruta.vendidos == 1
    assert sin_filtros.vendidos == con_bus.vendidos == 1
    assert sin_filtros.vendidos == con_conductor.vendidos == 1


# --- Cancelación de viaje con ventas ---


def test_cancelar_viaje_con_ventas_rechazado(db, compra_pagada, viaje):
    """Un viaje con ventas no se puede cancelar directamente (HTTP 409)."""
    _ = compra_pagada

    with pytest.raises(HTTPException) as error:
        gestion_service.cancelar_viaje(db, viaje)

    assert error.value.status_code == 409
    detail = error.value.detail.lower()
    assert "reservas o ventas vigentes" in detail or "reembolso" in detail

    # El viaje sigue PROGRAMADO.
    estado = db.scalar(
        text("SELECT estado FROM viaje WHERE id_viaje = :id"),
        {"id": viaje},
    )
    assert estado == "PROGRAMADO"


def test_cancelar_viaje_sin_ventas_permitido(db, viaje, ruta, bus, conductor):
    """Un viaje sin ventas se puede cancelar."""
    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    salida = ahora + timedelta(hours=72)
    id_viaje_limpio = db.scalar(
        text("""
            INSERT INTO viaje (id_ruta, id_bus, id_conductor,
                               fecha_salida, hora_salida,
                               fecha_llegada_estimada, precio)
            VALUES (:ruta, :bus, :conductor, :fecha, :hora, :llegada, 50000)
            RETURNING id_viaje
        """),
        {
            "ruta": ruta,
            "bus": bus,
            "conductor": conductor,
            "fecha": salida.date(),
            "hora": salida.time(),
            "llegada": salida + timedelta(hours=3),
        },
    )

    resultado = gestion_service.cancelar_viaje(db, id_viaje_limpio)
    assert resultado["estado"] == "CANCELADO"


def test_cancelar_tiquete_y_consistencia_reserva(db, compra_pagada):
    """Cancelar un tiquete marca CANCELADO y deja la reserva consistente."""
    compra = compra_pagada

    resultado = cancelacion_service.reembolso(
        db, compra["id_tiquete"], compra["id_usuario"], confirmar=True
    )

    assert resultado["porcentaje_reembolso"] == 90
    assert resultado["monto_reembolso"] == Decimal("45000.00")

    estado_tiquete = db.scalar(
        text("SELECT estado FROM tiquete WHERE id_tiquete = :id"),
        {"id": compra["id_tiquete"]},
    )
    assert estado_tiquete == "CANCELADO"

    estado_reserva = db.scalar(
        text("SELECT estado FROM reserva_silla WHERE id_reserva = :id"),
        {"id": compra["id_reserva"]},
    )
    assert estado_reserva == "LIBERADA"

    # La verificación de consistencia no debe encontrar inconsistencias.
    inconsistencias = cancelacion_service.verificar_consistencia_reservas(db)
    assert inconsistencias == []


# --- Retiro de bus y ruta con ventas ---


def test_retirar_bus_con_ventas_rechazado(db, compra_pagada, viaje, bus):
    """Un bus con viajes futuros con ventas no se puede retirar (HTTP 409)."""
    _ = compra_pagada

    with pytest.raises(HTTPException) as error:
        gestion_service.retirar_bus(db, bus)

    assert error.value.status_code == 409
    assert "ventas" in error.value.detail.lower()

    estado = db.scalar(
        text("SELECT estado FROM bus WHERE id_bus = :id"), {"id": bus}
    )
    assert estado == "DISPONIBLE"


def test_retirar_bus_sin_ventas_permitido(db, bus, ruta, conductor):
    """Un bus sin viajes con ventas se puede retirar."""
    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    salida = ahora + timedelta(hours=72)
    id_viaje = db.scalar(
        text("""
            INSERT INTO viaje (id_ruta, id_bus, id_conductor,
                               fecha_salida, hora_salida,
                               fecha_llegada_estimada, precio)
            VALUES (:ruta, :bus, :conductor, :fecha, :hora, :llegada, 50000)
            RETURNING id_viaje
        """),
        {
            "ruta": ruta,
            "bus": bus,
            "conductor": conductor,
            "fecha": salida.date(),
            "hora": salida.time(),
            "llegada": salida + timedelta(hours=3),
        },
    )

    # Cancelar el viaje para que no tenga ventas vigentes.
    gestion_service.cancelar_viaje(db, id_viaje)

    resultado = gestion_service.retirar_bus(db, bus)
    assert resultado["estado"] == "EN_MANTENIMIENTO"


def test_retirar_ruta_con_ventas_rechazado(db, compra_pagada, viaje, ruta):
    """Una ruta con viajes con ventas no se puede retirar (HTTP 409)."""
    _ = compra_pagada

    with pytest.raises(HTTPException) as error:
        gestion_service.retirar_ruta(db, ruta)

    assert error.value.status_code == 409
    assert "ventas" in error.value.detail.lower()

    estado = db.scalar(
        text("SELECT estado FROM ruta WHERE id_ruta = :id"), {"id": ruta}
    )
    assert estado == "ACTIVA"


def test_retirar_ruta_sin_ventas_permitido(db, ruta, bus, conductor):
    """Una ruta sin viajes con ventas se puede retirar."""
    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    salida = ahora + timedelta(hours=72)
    id_viaje = db.scalar(
        text("""
            INSERT INTO viaje (id_ruta, id_bus, id_conductor,
                               fecha_salida, hora_salida,
                               fecha_llegada_estimada, precio)
            VALUES (:ruta, :bus, :conductor, :fecha, :hora, :llegada, 50000)
            RETURNING id_viaje
        """),
        {
            "ruta": ruta,
            "bus": bus,
            "conductor": conductor,
            "fecha": salida.date(),
            "hora": salida.time(),
            "llegada": salida + timedelta(hours=3),
        },
    )

    gestion_service.cancelar_viaje(db, id_viaje)

    resultado = gestion_service.retirar_ruta(db, ruta)
    assert resultado["estado"] == "INACTIVA"


# --- Límite de reservas pendientes por usuario ---


def test_limite_compras_pendientes_por_usuario(db, usuario_cliente, viaje, sillas):
    """Alcanzar el límite de compras pendientes rechaza nuevas reservas (HTTP 409)."""
    id_usuario = usuario_cliente
    id_viaje = viaje
    max_compras = settings.max_compras_pendientes_usuario

    # Crear compras pendientes hasta el límite.
    for i in range(max_compras):
        reserva_service.reservar(
            db,
            id_usuario,
            id_viaje,
            [{"id_silla": sillas[i], "nombre": f"Pasajero {i}",
              "documento": f"123456789{i}"}],
        )

    # La siguiente reserva debe rechazar por límite de compras pendientes.
    with pytest.raises(HTTPException) as error:
        reserva_service.reservar(
            db,
            id_usuario,
            id_viaje,
            [{"id_silla": sillas[max_compras], "nombre_pasajero": "Pasajero extra",
              "documento_pasajero": "1234567899"}],
        )

    assert error.value.status_code == 409
    assert "límite" in error.value.detail.lower()


def test_limite_sillas_reservadas_por_usuario(db, usuario_cliente, viaje, sillas):
    """Alcanzar el límite de sillas reservadas rechaza nuevas reservas (HTTP 409)."""
    id_usuario = usuario_cliente
    id_viaje = viaje
    max_sillas = settings.max_sillas_reservadas_usuario

    # Reservar sillas una por una hasta el límite.
    for i in range(max_sillas):
        reserva_service.reservar(
            db,
            id_usuario,
            id_viaje,
            [{"id_silla": sillas[i], "nombre": f"Pasajero {i}",
              "documento": f"123456789{i}"}],
        )

    # La siguiente silla debe rechazar por límite de sillas reservadas.
    with pytest.raises(HTTPException) as error:
        reserva_service.reservar(
            db,
            id_usuario,
            id_viaje,
            [{"id_silla": sillas[max_sillas], "nombre_pasajero": "Pasajero extra",
              "documento_pasajero": "1234567899"}],
        )

    assert error.value.status_code == 409
    assert "sillas" in error.value.detail.lower()


def test_consistencia_transaccional_reserva_cancelacion(
    db, usuario_cliente, viaje, sillas, compra_pagada
):
    """La cancelación de un tiquete pagado mantiene la consistencia de reserva."""
    compra = compra_pagada

    # Cancelar el tiquete.
    db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))
    cancelacion_service.reembolso(
        db, compra["id_tiquete"], compra["id_usuario"], confirmar=True
    )

    # Verificar que la reserva pasó a LIBERADA.
    estado_reserva = db.scalar(
        text("SELECT estado FROM reserva_silla WHERE id_reserva = :id"),
        {"id": compra["id_reserva"]},
    )
    assert estado_reserva == "LIBERADA"

    # Verificar que el tiquete está CANCELADO.
    estado_tiquete = db.scalar(
        text("SELECT estado FROM tiquete WHERE id_tiquete = :id"),
        {"id": compra["id_tiquete"]},
    )
    assert estado_tiquete == "CANCELADO"

    # No debe haber inconsistencias de reserva vs cancelación.
    inconsistencias = cancelacion_service.verificar_consistencia_reservas(db)
    assert inconsistencias == []
