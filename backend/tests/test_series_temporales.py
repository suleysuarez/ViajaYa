import json
from decimal import Decimal

from app.services.gestion import (
    _indicador_temporal,
    _serie_asistente,
)


def test_porcentajes_temporales():
    r = _indicador_temporal(
        {
            "periodo": "2026-12-01",
            "ventas_brutas": Decimal("100000"),
            "vendidos": 4,
            "capacidad_total": 100,
            "asientos_ocupados": 75,
            "viajes_programados": 10,
            "viajes_despachados": 8,
            "compras_creadas": 10,
            "compras_pagadas": 6,
            "pagos_aprobados": 6,
            "pagos_rechazados": 2,
            "cancelaciones": 1,
            "vendidos_cancelados": 1,
            "compras_clientes": 2,
            "puntos_otorgados": 100,
        }
    )

    assert r["ocupacion_porcentaje"] == Decimal("75.00")
    assert r["cumplimiento_despacho"] == Decimal("80.00")
    assert r["conversion_compras"] == Decimal("60.00")
    assert r["ticket_promedio"] == Decimal("25000.00")
    assert r["tasa_aprobacion"] == Decimal("75.00")
    assert r["porcentaje_cancelaciones"] == Decimal("25.00")
    assert r["puntos_promedio_compra"] == Decimal("50.00")


def test_denominadores_vacios():
    r = _indicador_temporal({"periodo": "2026-12-01"})

    for campo in (
        "ocupacion_porcentaje",
        "cumplimiento_despacho",
        "conversion_compras",
        "ticket_promedio",
        "tasa_aprobacion",
        "porcentaje_cancelaciones",
        "puntos_promedio_compra",
    ):
        assert r[campo] is None


def test_serie_asistente_con_solicitudes():
    uso = {
        "serie_diaria": json.dumps(
            [
                {
                    "periodo": "2026-12-01",
                    "solicitudes": 10,
                    "consultas": 8,
                    "rechazadas": 2,
                    "usuarios_unicos": 3,
                }
            ]
        )
    }

    resultado = _serie_asistente(uso)

    assert len(resultado) == 1
    assert resultado[0]["tasa_limite"] == Decimal("20.00")
    assert resultado[0]["usuarios_unicos"] == 3


def test_serie_asistente_vacia():
    assert _serie_asistente({}) == []
    assert _serie_asistente({"serie_diaria": "[]"}) == []


def test_serie_asistente_sin_denominador():
    uso = {
        "serie_diaria": json.dumps(
            [
                {
                    "periodo": "2026-12-01",
                    "solicitudes": 0,
                    "consultas": 0,
                    "rechazadas": 0,
                    "usuarios_unicos": 0,
                }
            ]
        )
    }

    assert _serie_asistente(uso)[0]["tasa_limite"] is None


def test_cancelaciones_temporales_de_ventas_anteriores():
    r = _indicador_temporal(
        {
            "periodo": "2026-12-01",
            "vendidos": 1,
            "cancelaciones": 2,
            "vendidos_cancelados": 0,
        }
    )

    assert r["porcentaje_cancelaciones"] == Decimal("0.00")


def test_cancelacion_temporal_total():
    r = _indicador_temporal(
        {
            "periodo": "2026-12-01",
            "vendidos": 1,
            "cancelaciones": 2,
            "vendidos_cancelados": 1,
        }
    )

    assert r["porcentaje_cancelaciones"] == Decimal("100.00")
