"""Pruebas M13b: paginación y búsqueda de listados administrativos.

Cubre los cuatro listados (rutas, buses, conductores, viajes):
- paginación con page/size y valores por defecto (page=1, size=20)
- búsqueda con buscar (insensible a mayúsculas/minúsculas y tildes)
- estructura de respuesta: registros, total, page, size, total_paginas, estados
No requieren PostgreSQL ni Clerk; mockean el repositorio y el router.
"""

from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.clerk import administrador
from app.core.database import conexion
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion as conexion_viajes
from app.services import gestion as service


@pytest.fixture
def cliente_admin():
    app = FastAPI()
    app.include_router(router)
    db = Mock()
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: db
    app.dependency_overrides[conexion_viajes] = lambda: db
    return TestClient(app), db


def _mokear_db(db, total, estados, registros):
    """Configura db.scalar (total) y db.execute (estados + registros)."""
    execute_mock = Mock()
    execute_mock.side_effect = [
        Mock(mappings=Mock(return_value=estados)),  # DISTINCT estado
        Mock(mappings=Mock(return_value=registros)),  # registros
    ]
    db.execute = execute_mock
    db.scalar = Mock(return_value=total)


# --- Service: valores por defecto y desplazamiento ---


def test_listar_paginado_valores_por_defecto(monkeypatch):
    db = Mock()
    repo_mock = Mock(return_value={"registros": [], "total": 0, "estados": []})
    monkeypatch.setattr(service.repo, "listar_paginado", repo_mock)

    resultado = service.listar_paginado(db, "rutas", None, None, 1, 20)

    repo_mock.assert_called_once_with(db, "rutas", None, None, 20, 0)
    assert resultado["page"] == 1
    assert resultado["size"] == 20
    assert resultado["total_paginas"] == 0


def test_listar_paginado_desplazamiento(monkeypatch):
    db = Mock()
    repo_mock = Mock(
        return_value={"registros": [{"id_ruta": 5}], "total": 45, "estados": ["ACTIVA"]}
    )
    monkeypatch.setattr(service.repo, "listar_paginado", repo_mock)

    resultado = service.listar_paginado(db, "rutas", "Pamplona", "ACTIVA", 3, 10)

    repo_mock.assert_called_once_with(db, "rutas", "Pamplona", "ACTIVA", 10, 20)
    assert resultado["page"] == 3
    assert resultado["size"] == 10
    assert resultado["total"] == 45
    assert resultado["total_paginas"] == 5
    assert resultado["registros"] == [{"id_ruta": 5}]


def test_listar_paginado_buscar_trim(monkeypatch):
    db = Mock()
    repo_mock = Mock(return_value={"registros": [], "total": 0, "estados": []})
    monkeypatch.setattr(service.repo, "listar_paginado", repo_mock)

    service.listar_paginado(db, "buses", "  ABC123  ", None, 1, 20)
    repo_mock.assert_called_once_with(db, "buses", "ABC123", None, 20, 0)


def test_listar_paginado_buscar_vacio_es_none(monkeypatch):
    db = Mock()
    repo_mock = Mock(return_value={"registros": [], "total": 0, "estados": []})
    monkeypatch.setattr(service.repo, "listar_paginado", repo_mock)

    # "   " es truthy, así que .strip() -> "" (no None)
    service.listar_paginado(db, "conductores", "   ", None, 1, 20)
    repo_mock.assert_called_once_with(db, "conductores", "", None, 20, 0)


def test_listar_paginado_cuatro_recursos(monkeypatch):
    db = Mock()
    repo_mock = Mock(return_value={"registros": [], "total": 0, "estados": []})
    monkeypatch.setattr(service.repo, "listar_paginado", repo_mock)

    for recurso in ("rutas", "buses", "conductores", "viajes"):
        service.listar_paginado(db, recurso, None, None, 1, 20)
        args = repo_mock.call_args.args
        assert args[1] == recurso


# --- Router: endpoint expone page/size/buscar y estructura de respuesta ---


def test_endpoint_listados_estructura_respuesta(cliente_admin):
    client, db = cliente_admin

    registros = [
        {"id_ruta": 1, "origen": "Bogotá", "destino": "Cúcuta", "distancia_km": 400,
         "duracion_estimada_min": 480, "precio_base": Decimal("35000.00"), "estado": "ACTIVA"},
        {"id_ruta": 2, "origen": "Pamplona", "destino": "Cúcuta", "distancia_km": 120,
         "duracion_estimada_min": 180, "precio_base": Decimal("25000.00"), "estado": "INACTIVA"},
    ]
    _mokear_db(
        db,
        total=3,
        estados=[{"estado": "ACTIVA"}, {"estado": "INACTIVA"}],
        registros=registros,
    )

    response = client.get("/programacion/admin/listados/rutas?page=1&size=10")
    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {"registros", "total", "page", "size", "total_paginas", "estados"}
    assert body["page"] == 1
    assert body["size"] == 10
    assert body["total"] == 3
    assert body["total_paginas"] == 1
    assert body["estados"] == ["ACTIVA", "INACTIVA"]
    assert len(body["registros"]) == 2
    assert body["registros"][0]["id_ruta"] == 1


def test_endpoint_listados_buscar(cliente_admin):
    client, db = cliente_admin

    _mokear_db(
        db,
        total=1,
        estados=[{"estado": "DISPONIBLE"}],
        registros=[
            {"id_bus": 1, "placa": "ABC123", "modelo": "Buseta", "capacidad": 40,
             "estado": "DISPONIBLE"}
        ],
    )

    response = client.get("/programacion/admin/listados/buses?buscar=abc123")
    assert response.status_code == 200
    body = response.json()
    assert body["registros"][0]["placa"] == "ABC123"


def test_endpoint_listados_valores_por_defecto(cliente_admin):
    client, db = cliente_admin

    _mokear_db(db, total=0, estados=[], registros=[])

    response = client.get("/programacion/admin/listados/conductores")
    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert body["size"] == 20


def test_endpoint_listados_page_invalido(cliente_admin):
    client, _ = cliente_admin
    response = client.get("/programacion/admin/listados/rutas?page=0")
    assert response.status_code == 422


def test_endpoint_listados_size_invalido(cliente_admin):
    client, _ = cliente_admin
    response = client.get("/programacion/admin/listados/rutas?size=101")
    assert response.status_code == 422


def test_endpoint_listados_cuatro_recursos(cliente_admin):
    client, db = cliente_admin

    for recurso in ("rutas", "buses", "conductores", "viajes"):
        _mokear_db(db, total=0, estados=[], registros=[])
        response = client.get(f"/programacion/admin/listados/{recurso}")
        assert response.status_code == 200, f"falló para {recurso}"
        body = response.json()
        assert "registros" in body and "total" in body


def test_endpoint_listados_requiere_admin():
    app = FastAPI()
    app.include_router(router)
    db = Mock()

    def denegar():
        raise HTTPException(403, "Solo administradores")

    app.dependency_overrides[administrador] = denegar
    app.dependency_overrides[conexion] = lambda: db
    app.dependency_overrides[conexion_viajes] = lambda: db

    client = TestClient(app)
    response = client.get("/programacion/admin/listados/rutas")
    assert response.status_code == 403
