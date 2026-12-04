"""Pruebas de validación de importes monetarios.

Autor: Brayan.
Tarea: M2b.
"""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.gestion import Categoria, Ruta, Salida

CASOS = [
    (
        Ruta,
        "precio_base",
        {
            "origen": "Bucaramanga",
            "destino": "Pamplona",
            "distancia_km": 120,
            "duracion_estimada_min": 180,
        },
    ),
    (
        Salida,
        "precio",
        {
            "id_ruta": 1,
            "id_bus": 1,
            "id_conductor": 1,
            "fecha_salida": "2030-01-01",
            "hora_salida": "08:00:00",
            "fecha_llegada_estimada": "2030-01-01T11:00:00",
        },
    ),
    (
        Categoria,
        "recargo",
        {
            "categoria": "PREFERENCIAL",
        },
    ),
]


@pytest.mark.parametrize("modelo,campo,datos", CASOS)
@pytest.mark.parametrize(
    "valor",
    [
        "0.01",
        "1",
        "50000",
        "50000.99",
        "99999999.99",
        "100.00",
    ],
)
def test_importe_valido(modelo, campo, datos, valor):
    resultado = modelo.model_validate({**datos, campo: valor})

    assert getattr(resultado, campo) == Decimal(valor)


@pytest.mark.parametrize("modelo,campo,datos", CASOS)
@pytest.mark.parametrize(
    "valor",
    [
        "-0.01",
        "-100",
        "100000000",
        "999999999999",
        "99999999.999",
        "50000.123",
        "0.001",
        "NaN",
        "Infinity",
        "-Infinity",
        "texto",
    ],
)
def test_importe_invalido(modelo, campo, datos, valor):
    with pytest.raises(ValidationError) as error:
        modelo.model_validate({**datos, campo: valor})

    assert any(detalle["loc"] == (campo,) for detalle in error.value.errors())


@pytest.mark.parametrize(
    "modelo,campo,datos",
    [CASOS[0], CASOS[2]],
)
def test_importe_cero_permitido(modelo, campo, datos):
    resultado = modelo.model_validate({**datos, campo: "0"})

    assert getattr(resultado, campo) == Decimal("0")


def test_precio_viaje_cero_rechazado():
    modelo, campo, datos = CASOS[1]

    with pytest.raises(ValidationError) as error:
        modelo.model_validate({**datos, campo: "0"})

    assert any(detalle["loc"] == ("precio",) for detalle in error.value.errors())


@pytest.mark.parametrize("modelo,campo,datos", CASOS)
def test_importe_con_ceros_decimales(modelo, campo, datos):
    resultado = modelo.model_validate({**datos, campo: "50000.1200"})

    assert getattr(resultado, campo) == Decimal("50000.12")
