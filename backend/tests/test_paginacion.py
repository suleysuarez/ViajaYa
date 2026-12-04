"""Pruebas de límites de paginación de la API (M1).

Autor: Brayan.
"""

from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.clerk import administrador, usuario
from app.core.database import conexion
from app.routers.gestion import router as gestion_router
from app.routers.programacion.rutas import router as rutas_router
from app.routers.programacion.viajes import router as viajes_router
from app.routers.venta.compras import router as compras_router
from app.routers.venta.tiquetes import router as tiquetes_router

ENDPOINTS = [
    "/programacion/rutas",
    "/programacion/viajes",
    "/venta/mis-compras",
    "/venta/mis-tiquetes",
    "/venta/admin/compras",
    "/acceso/admin/clientes",
    "/acceso/admin/clientes/1/compras",
]


@pytest.fixture
def cliente():
    app = FastAPI()

    app.include_router(rutas_router, prefix="/programacion")
    app.include_router(viajes_router, prefix="/programacion")
    app.include_router(compras_router, prefix="/venta")
    app.include_router(tiquetes_router, prefix="/venta")
    app.include_router(gestion_router)

    db = Mock()

    app.dependency_overrides[conexion] = lambda: db
    app.dependency_overrides[usuario] = lambda: {
        "id_usuario": 1,
        "rol": "CLIENTE",
    }
    app.dependency_overrides[administrador] = lambda: {
        "id_usuario": 2,
        "rol": "ADMINISTRADOR",
    }

    return TestClient(app), db


@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize(
    "page",
    [0, -1, 10001, 999999999999],
)
def test_page_invalida(cliente, endpoint, page):
    client, db = cliente

    response = client.get(
        endpoint,
        params={"page": page},
    )

    assert response.status_code == 422
    assert any(error["loc"] == ["query", "page"] for error in response.json()["detail"])

    db.execute.assert_not_called()


@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize("size", [0, -1, 101, 999999])
def test_size_invalido(cliente, endpoint, size):
    client, db = cliente

    response = client.get(
        endpoint,
        params={"size": size},
    )

    assert response.status_code == 422
    assert any(error["loc"] == ["query", "size"] for error in response.json()["detail"])

    db.execute.assert_not_called()


@pytest.mark.parametrize("endpoint", ENDPOINTS)
def test_limites_documentados(cliente, endpoint):
    client, _ = cliente

    esquema = client.get("/openapi.json").json()

    ruta = endpoint

    if endpoint == "/venta/admin/compras":
        ruta = "/venta/admin/{recurso}"

    if endpoint == "/acceso/admin/clientes/1/compras":
        ruta = "/acceso/admin/clientes/{id}/compras"

    parametros = esquema["paths"][ruta]["get"]["parameters"]

    page = next(p["schema"] for p in parametros if p["name"] == "page")

    size = next(p["schema"] for p in parametros if p["name"] == "size")

    assert page["minimum"] == 1
    assert page["maximum"] == 10000

    assert size["minimum"] == 1
    assert size["maximum"] == 100


@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize(
    "parametros",
    [
        {"page": 1, "size": 1},
        {"page": 10000, "size": 100},
    ],
)
def test_valores_limite_validos(cliente, endpoint, parametros):
    client, _ = cliente

    esquema = client.get("/openapi.json").json()

    ruta = endpoint

    if endpoint == "/venta/admin/compras":
        ruta = "/venta/admin/{recurso}"

    if endpoint == "/acceso/admin/clientes/1/compras":
        ruta = "/acceso/admin/clientes/{id}/compras"

    definiciones = esquema["paths"][ruta]["get"]["parameters"]

    for nombre, valor in parametros.items():
        limites = next(p["schema"] for p in definiciones if p["name"] == nombre)

        assert limites["minimum"] <= valor <= limites["maximum"]
