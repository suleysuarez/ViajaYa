"""Pruebas del módulo administrativo de clientes."""

from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.clerk import administrador
from app.repositories import gestion as repo
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion
from app.services import gestion as service


@pytest.fixture
def cliente_admin():
    app = FastAPI()
    app.include_router(router)

    db = Mock()

    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: db

    return TestClient(app), db


@pytest.fixture
def datos_cliente():
    return {
        "id_usuario": 1,
        "nombre": "Carlos",
        "apellido": "Perez",
        "correo": "cliente@example.com",
        "tipo_documento": "CC",
        "num_documento": "123456789",
        "telefono": "3000000000",
        "fecha_registro": datetime(2026, 11, 30),
        "puntos_acumulados": 150,
    }


def test_listar_clientes(cliente_admin, datos_cliente, monkeypatch):
    client, db = cliente_admin

    consultar = Mock(
        return_value={
            "clientes": [datos_cliente],
            "total": 1,
            "page": 1,
            "size": 20,
            "total_paginas": 1,
        }
    )

    monkeypatch.setattr(service, "listar_clientes", consultar)

    response = client.get("/acceso/admin/clientes")

    assert response.status_code == 200

    datos = response.json()

    assert datos["clientes"][0]["nombre"] == "Carlos"
    assert datos["total"] == 1
    assert datos["page"] == 1
    assert datos["size"] == 20
    assert datos["total_paginas"] == 1

    consultar.assert_called_once_with(db, None, 1, 20)


@pytest.mark.parametrize(
    "buscar",
    ["Carlos", "cliente@example.com", "123456789"],
)
def test_buscar_clientes(cliente_admin, monkeypatch, buscar):
    client, db = cliente_admin

    consultar = Mock(
        return_value={
            "clientes": [],
            "total": 0,
            "page": 1,
            "size": 20,
            "total_paginas": 0,
        }
    )

    monkeypatch.setattr(service, "listar_clientes", consultar)

    response = client.get(
        "/acceso/admin/clientes",
        params={"buscar": buscar},
    )

    assert response.status_code == 200
    assert response.json()["clientes"] == []

    consultar.assert_called_once_with(db, buscar, 1, 20)


def test_paginacion_clientes(monkeypatch):
    db = Mock()

    consultar = Mock(return_value=[])
    contar = Mock(return_value=25)

    monkeypatch.setattr(repo, "listar_clientes", consultar)
    monkeypatch.setattr(repo, "contar_clientes", contar)

    resultado = service.listar_clientes(db, None, 3, 10)

    assert resultado == {
        "clientes": [],
        "total": 25,
        "page": 3,
        "size": 10,
        "total_paginas": 3,
    }

    consultar.assert_called_once_with(db, None, 10, 20)
    contar.assert_called_once_with(db, None)


@pytest.mark.parametrize(
    "parametros",
    [
        {"page": 0},
        {"size": 0},
        {"size": 101},
    ],
)
def test_paginacion_invalida(cliente_admin, parametros):
    client, _ = cliente_admin

    response = client.get(
        "/acceso/admin/clientes",
        params=parametros,
    )

    assert response.status_code == 422


def test_detalle_cliente(cliente_admin, datos_cliente, monkeypatch):
    client, db = cliente_admin

    consultar = Mock(return_value=datos_cliente)

    monkeypatch.setattr(service, "detalle_cliente", consultar)

    response = client.get("/acceso/admin/clientes/1")

    assert response.status_code == 200
    assert response.json()["id_usuario"] == 1
    assert response.json()["puntos_acumulados"] == 150

    consultar.assert_called_once_with(db, 1)


def test_cliente_inexistente(cliente_admin, monkeypatch):
    client, _ = cliente_admin

    monkeypatch.setattr(
        service,
        "detalle_cliente",
        Mock(
            side_effect=HTTPException(
                status_code=404,
                detail="Cliente no encontrado",
            )
        ),
    )

    response = client.get("/acceso/admin/clientes/999")

    assert response.status_code == 404


def test_historial_compras(cliente_admin, monkeypatch):
    client, db = cliente_admin

    compras = [
        {
            "id_compra": 1,
            "id_usuario": 1,
            "fecha_compra": datetime(2026, 11, 30),
            "total": Decimal("50000"),
            "puntos_ganados": 50,
            "estado": "PAGADA",
        }
    ]

    consultar = Mock(return_value=compras)

    monkeypatch.setattr(service, "compras_cliente", consultar)

    response = client.get("/acceso/admin/clientes/1/compras")

    assert response.status_code == 200
    assert response.json()[0]["id_compra"] == 1
    assert response.json()[0]["puntos_ganados"] == 50

    consultar.assert_called_once_with(db, 1, 1, 20)


def test_historial_verifica_cliente(monkeypatch):
    db = Mock()

    detalle = Mock(
        side_effect=HTTPException(
            status_code=404,
            detail="Cliente no encontrado",
        )
    )

    compras = Mock()

    monkeypatch.setattr(repo, "detalle_cliente", detalle)
    monkeypatch.setattr(repo, "compras_cliente", compras)

    with pytest.raises(HTTPException) as exc:
        service.compras_cliente(db, 999, 1, 20)

    assert exc.value.status_code == 404
    compras.assert_not_called()


def test_paginacion_sin_clientes(monkeypatch):
    db = Mock()

    monkeypatch.setattr(
        repo,
        "listar_clientes",
        Mock(return_value=[]),
    )

    monkeypatch.setattr(
        repo,
        "contar_clientes",
        Mock(return_value=0),
    )

    resultado = service.listar_clientes(db, None, 1, 20)

    assert resultado["clientes"] == []
    assert resultado["total"] == 0
    assert resultado["total_paginas"] == 0


def test_paginacion_total_exacto(monkeypatch):
    db = Mock()

    monkeypatch.setattr(
        repo,
        "listar_clientes",
        Mock(return_value=[]),
    )

    monkeypatch.setattr(
        repo,
        "contar_clientes",
        Mock(return_value=40),
    )

    resultado = service.listar_clientes(db, None, 1, 20)

    assert resultado["total_paginas"] == 2


def test_paginacion_con_busqueda(monkeypatch):
    db = Mock()

    consultar = Mock(return_value=[])
    contar = Mock(return_value=5)

    monkeypatch.setattr(repo, "listar_clientes", consultar)
    monkeypatch.setattr(repo, "contar_clientes", contar)

    resultado = service.listar_clientes(db, " Carlos ", 1, 2)

    assert resultado["total"] == 5
    assert resultado["total_paginas"] == 3

    consultar.assert_called_once_with(db, "Carlos", 2, 0)
    contar.assert_called_once_with(db, "Carlos")
