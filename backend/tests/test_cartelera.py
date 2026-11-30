"""Contrato HTTP de la cartelera sin ejecutar comandos contra una base de datos."""

from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.routers.programacion.viajes import conexion


def test_busqueda_filtra_por_ciudades_y_fecha():
    db = object()
    app.dependency_overrides[conexion] = lambda: db
    try:
        with patch("app.routers.programacion.viajes.consultar", return_value=[]) as consultar:
            respuesta = TestClient(app).get(
                "/programacion/viajes",
                params={"origen": "Pamplona", "destino": "Cúcuta", "fecha": "2027-01-03"},
            )
            assert respuesta.status_code == 200
            assert respuesta.json() == []
            consultar.assert_called_once_with(db, "Pamplona", "Cúcuta", date(2027, 1, 3), 1, 50)
    finally:
        app.dependency_overrides.pop(conexion)


def test_viaje_inexistente():
    app.dependency_overrides[conexion] = lambda: object()
    try:
        with patch("app.routers.programacion.viajes.consultar", return_value=[]):
            assert TestClient(app).get("/programacion/viajes/999/sillas").status_code == 404
    finally:
        app.dependency_overrides.pop(conexion)
