"""Pruebas de validación de rutas y horarios para M3b."""

import pytest
from pydantic import ValidationError

from app.schemas.gestion import Ruta, Salida

DATOS_RUTA = {
    "origen": "Bucaramanga",
    "destino": "Cúcuta",
    "distancia_km": 200,
    "duracion_estimada_min": 360,
    "precio_base": 50000,
}

DATOS_VIAJE = {
    "id_bus": 1,
    "id_conductor": 1,
    "id_ruta": 1,
    "fecha_salida": "2030-01-10",
    "hora_salida": "08:00",
    "fecha_llegada_estimada": "2030-01-10T11:00:00",
    "precio": 50000,
}


@pytest.mark.parametrize(
    "origen,destino",
    [
        ("Bucaramanga", "Bucaramanga"),
        ("Bucaramanga", "BUCARAMANGA"),
        ("BUCARAMANGA", "bucaramanga"),
        (" Bucaramanga ", "Bucaramanga"),
        ("Cúcuta", "CÚCUTA"),
        ("Pamplona", " Pamplona "),
    ],
)
def test_ruta_rechaza_origen_destino_iguales(origen, destino):
    datos = {
        **DATOS_RUTA,
        "origen": origen,
        "destino": destino,
    }

    with pytest.raises(ValidationError) as error:
        Ruta(**datos)

    detalle = error.value.errors()[0]

    assert detalle["loc"] == ("destino",)
    assert "El origen y el destino deben ser diferentes." in detalle["msg"]


@pytest.mark.parametrize(
    "origen,destino",
    [
        ("Bucaramanga", "Cúcuta"),
        ("Pamplona", "Bogotá"),
        ("Cúcuta", "Bucaramanga"),
    ],
)
def test_ruta_acepta_ciudades_diferentes(origen, destino):
    ruta = Ruta(
        **{
            **DATOS_RUTA,
            "origen": origen,
            "destino": destino,
        }
    )

    assert ruta.origen == origen
    assert ruta.destino == destino


@pytest.mark.parametrize(
    "llegada",
    [
        "2030-01-10T07:00:00",
        "2030-01-10T08:00:00",
        "2030-01-09T23:59:59",
        "2030-01-10T07:59:59",
    ],
)
def test_viaje_rechaza_llegada_invalida(llegada):
    datos = {
        **DATOS_VIAJE,
        "fecha_llegada_estimada": llegada,
    }

    with pytest.raises(ValidationError) as error:
        Salida(**datos)

    detalle = error.value.errors()[0]

    assert detalle["loc"] == ("fecha_llegada_estimada",)
    assert "La fecha de llegada debe ser posterior" in detalle["msg"]


@pytest.mark.parametrize(
    "llegada",
    [
        "2030-01-10T08:00:01",
        "2030-01-10T11:00:00",
        "2030-01-11T03:00:00",
        "2030-01-12T08:00:00",
    ],
)
def test_viaje_acepta_llegada_posterior(llegada):
    viaje = Salida(
        **{
            **DATOS_VIAJE,
            "fecha_llegada_estimada": llegada,
        }
    )

    assert viaje.fecha_llegada_estimada.isoformat() == llegada


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("hora_salida", "08:00:00Z"),
        ("hora_salida", "08:00:00-05:00"),
        (
            "fecha_llegada_estimada",
            "2030-01-10T11:00:00Z",
        ),
        (
            "fecha_llegada_estimada",
            "2030-01-10T11:00:00-05:00",
        ),
    ],
)
def test_viaje_rechaza_zona_horaria_explicita(campo, valor):
    with pytest.raises(ValidationError) as error:
        Salida(**{**DATOS_VIAJE, campo: valor})

    detalles = error.value.errors()

    assert any(
        detalle["loc"] == (campo,) and "hora local colombiana" in detalle["msg"]
        for detalle in detalles
    )
