"""Pruebas HTTP de validación monetaria.

Autor: Brayan.
Tarea: M2b.
"""

from decimal import Decimal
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


def verificar_error_monetario(respuesta, campo):
    assert respuesta.status_code == 422

    contenido = respuesta.json()

    assert contenido["codigo"] == "PeticionInvalida"
    assert contenido["mensaje"] == "Revisa los datos enviados."
    assert isinstance(contenido["detalle"], list)

    assert any(
        error["campo"] == ["body", campo] and isinstance(error["mensaje"], str) and error["mensaje"]
        for error in contenido["detalle"]
    )


DATOS_RUTA = {
    "origen": "Bucaramanga",
    "destino": "Pamplona",
    "distancia_km": 120,
    "duracion_estimada_min": 180,
}

DATOS_VIAJE = {
    "id_ruta": 1,
    "id_bus": 1,
    "id_conductor": 1,
    "fecha_salida": "2030-01-01",
    "hora_salida": "08:00:00",
    "fecha_llegada_estimada": "2030-01-01T11:00:00",
}

DATOS_SILLA = {
    "categoria": "PREFERENCIAL",
}

CASOS = [
    (
        "POST",
        "/programacion/rutas",
        "precio_base",
        DATOS_RUTA,
        "crear_ruta",
        201,
    ),
    (
        "PUT",
        "/programacion/rutas/1",
        "precio_base",
        DATOS_RUTA,
        "editar_ruta",
        200,
    ),
    (
        "POST",
        "/programacion/viajes",
        "precio",
        DATOS_VIAJE,
        "programar",
        201,
    ),
    (
        "PUT",
        "/programacion/buses/1/sillas/1",
        "recargo",
        DATOS_SILLA,
        "categoria_silla",
        200,
    ),
]


@pytest.fixture
def cliente_admin():
    """API aislada con dependencias simuladas."""

    app = FastAPI()
    app.include_router(router)

    app.add_exception_handler(
        RequestValidationError,
        error_validacion,
    )

    db = Mock()

    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: db

    with TestClient(app) as cliente:
        yield cliente, db


@pytest.mark.parametrize(
    "metodo,url,campo,datos,servicio,status",
    CASOS,
)
@pytest.mark.parametrize(
    "valor",
    [
        "100000000",
        "999999999999",
        "99999999.999",
        "50000.123",
        "0.001",
        "-1",
        "NaN",
        "Infinity",
        "texto",
    ],
)
def test_api_rechaza_importe_invalido(
    cliente_admin,
    monkeypatch,
    metodo,
    url,
    campo,
    datos,
    servicio,
    status,
    valor,
):
    cliente, db = cliente_admin

    operacion = Mock()
    monkeypatch.setattr(service, servicio, operacion)

    respuesta = cliente.request(
        metodo,
        url,
        json={**datos, campo: valor},
    )

    verificar_error_monetario(respuesta, campo)

    operacion.assert_not_called()
    db.execute.assert_not_called()


@pytest.mark.parametrize(
    "metodo,url,campo,datos,servicio,status",
    CASOS,
)
@pytest.mark.parametrize(
    "valor",
    [
        "0.01",
        "50000.99",
        "99999999.99",
    ],
)
def test_api_acepta_importe_valido(
    cliente_admin,
    monkeypatch,
    metodo,
    url,
    campo,
    datos,
    servicio,
    status,
    valor,
):
    cliente, db = cliente_admin

    operacion = Mock(return_value={"resultado": "ok"})
    monkeypatch.setattr(service, servicio, operacion)

    respuesta = cliente.request(
        metodo,
        url,
        json={**datos, campo: valor},
    )

    assert respuesta.status_code == status
    operacion.assert_called_once()

    argumentos = operacion.call_args.args

    assert argumentos[0] is db
    assert getattr(argumentos[-1], campo) == Decimal(valor)


def test_api_rechaza_precio_viaje_cero(
    cliente_admin,
    monkeypatch,
):
    cliente, db = cliente_admin

    operacion = Mock()
    monkeypatch.setattr(service, "programar", operacion)

    respuesta = cliente.post(
        "/programacion/viajes",
        json={**DATOS_VIAJE, "precio": "0"},
    )

    verificar_error_monetario(respuesta, "precio")

    operacion.assert_not_called()
    db.execute.assert_not_called()


@pytest.mark.parametrize(
    "valor",
    [100000000, 50000.123, -1],
)
def test_api_rechaza_importe_json_numerico(
    cliente_admin,
    monkeypatch,
    valor,
):
    cliente, db = cliente_admin

    operacion = Mock()
    monkeypatch.setattr(service, "crear_ruta", operacion)

    respuesta = cliente.post(
        "/programacion/rutas",
        json={**DATOS_RUTA, "precio_base": valor},
    )

    verificar_error_monetario(respuesta, "precio_base")

    operacion.assert_not_called()
    db.execute.assert_not_called()
