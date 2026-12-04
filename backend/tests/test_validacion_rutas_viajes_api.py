"""Pruebas del contrato HTTP de rutas y viajes para M3b."""

from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from app.core.clerk import administrador
from app.core.exceptions import error_validacion
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion
from app.services import gestion as service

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


@pytest.fixture
def api():
    app = FastAPI()
    app.include_router(router)

    app.add_exception_handler(
        RequestValidationError,
        error_validacion,
    )

    db = Mock()

    app.dependency_overrides[administrador] = lambda: {
        "rol": "ADMINISTRADOR",
    }

    app.dependency_overrides[conexion] = lambda: db

    with TestClient(app) as cliente:
        yield cliente, db


def verificar_error(respuesta, campo, mensaje):
    assert respuesta.status_code == 422

    contenido = respuesta.json()

    assert contenido["codigo"] == "PeticionInvalida"

    assert any(
        detalle["campo"] == ["body", campo] and mensaje in detalle["mensaje"]
        for detalle in contenido["detalle"]
    )


@pytest.mark.parametrize(
    "metodo,url,servicio",
    [
        (
            "POST",
            "/programacion/rutas",
            "crear_ruta",
        ),
        (
            "PUT",
            "/programacion/rutas/1",
            "editar_ruta",
        ),
    ],
)
@pytest.mark.parametrize(
    "destino",
    [
        "Bucaramanga",
        "BUCARAMANGA",
        " Bucaramanga ",
    ],
)
def test_api_rechaza_ruta_invalida(api, monkeypatch, metodo, url, servicio, destino):
    cliente, db = api

    guardar = Mock()
    monkeypatch.setattr(service, servicio, guardar)

    respuesta = cliente.request(
        metodo,
        url,
        json={**DATOS_RUTA, "destino": destino},
    )

    verificar_error(
        respuesta,
        "destino",
        "El origen y el destino deben ser diferentes.",
    )

    guardar.assert_not_called()
    db.execute.assert_not_called()


@pytest.mark.parametrize(
    "llegada",
    [
        "2030-01-10T07:00:00",
        "2030-01-10T08:00:00",
        "2030-01-09T23:00:00",
    ],
)
def test_api_rechaza_llegada_invalida(api, monkeypatch, llegada):
    cliente, db = api

    programar = Mock()
    monkeypatch.setattr(service, "programar", programar)

    respuesta = cliente.post(
        "/programacion/viajes",
        json={
            **DATOS_VIAJE,
            "fecha_llegada_estimada": llegada,
        },
    )

    verificar_error(
        respuesta,
        "fecha_llegada_estimada",
        "La fecha de llegada debe ser posterior",
    )

    programar.assert_not_called()
    db.execute.assert_not_called()


@pytest.mark.parametrize(
    "metodo,url,servicio,estado",
    [
        (
            "POST",
            "/programacion/rutas",
            "crear_ruta",
            201,
        ),
        (
            "PUT",
            "/programacion/rutas/1",
            "editar_ruta",
            200,
        ),
    ],
)
def test_api_acepta_ruta_valida(api, monkeypatch, metodo, url, servicio, estado):
    cliente, db = api

    guardar = Mock(return_value={"id_ruta": 1})
    monkeypatch.setattr(service, servicio, guardar)

    respuesta = cliente.request(
        metodo,
        url,
        json=DATOS_RUTA,
    )

    assert respuesta.status_code == estado
    guardar.assert_called_once()
    assert guardar.call_args.args[0] is db


@pytest.mark.parametrize(
    "llegada",
    [
        "2030-01-10T11:00:00",
        "2030-01-11T03:00:00",
    ],
)
def test_api_acepta_viaje_valido(api, monkeypatch, llegada):
    cliente, db = api

    programar = Mock(return_value={"id_viaje": 1})
    monkeypatch.setattr(service, "programar", programar)

    respuesta = cliente.post(
        "/programacion/viajes",
        json={
            **DATOS_VIAJE,
            "fecha_llegada_estimada": llegada,
        },
    )

    assert respuesta.status_code == 201
    programar.assert_called_once()
    assert programar.call_args.args[0] is db


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("hora_salida", "08:00:00-05:00"),
        (
            "fecha_llegada_estimada",
            "2030-01-10T11:00:00Z",
        ),
    ],
)
def test_api_rechaza_zona_horaria(api, monkeypatch, campo, valor):
    cliente, db = api

    programar = Mock()
    monkeypatch.setattr(service, "programar", programar)

    respuesta = cliente.post(
        "/programacion/viajes",
        json={**DATOS_VIAJE, campo: valor},
    )

    verificar_error(
        respuesta,
        campo,
        "hora local colombiana",
    )

    programar.assert_not_called()
    db.execute.assert_not_called()
