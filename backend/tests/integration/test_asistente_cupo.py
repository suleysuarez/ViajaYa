"""Pruebas de integración del cupo concurrente del asistente.

Autor: Suley.
Tarea: A2 / A7a.
"""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.core.config import settings
from app.services.asistente import limites_service

pytestmark = pytest.mark.integration


def test_cupo_concurrente_acepta_exactamente_el_limite(postgres_engine, monkeypatch):
    """Con límite 5 y 25 peticiones simultáneas, solo 5 deben aceptarse."""

    monkeypatch.setattr(settings, "asistente_limite_hora_registrado", 5)
    monkeypatch.setattr(settings, "asistente_limite_dia_registrado", 100)
    monkeypatch.setattr(limites_service, "_registrar_rechazo_aislado", lambda *args: None)

    clave = f"u:test_{uuid4().hex}"
    solicitante = limites_service.Solicitante(
        tipo="REGISTRADO",
        tipo_bd="REGISTRADO",
        clave=clave,
        id_usuario=1,
    )

    def intento(_: int) -> bool:
        with postgres_engine.connect() as conexion:
            transaccion = conexion.begin()
            try:
                limites_service.verificar_y_reservar(conexion, solicitante)
                transaccion.commit()
                return True
            except HTTPException as error:
                transaccion.rollback()
                assert error.status_code == 429
                return False

    try:
        with ThreadPoolExecutor(max_workers=25) as ejecutor:
            resultados = list(ejecutor.map(intento, range(25)))

        assert resultados.count(True) == 5
        assert resultados.count(False) == 20

        with postgres_engine.connect() as conexion:
            filas = conexion.scalar(
                text("SELECT count(*) FROM uso_asistente WHERE clave=:c"),
                {"c": clave},
            )
        assert filas == 5

    finally:
        with postgres_engine.begin() as conexion:
            conexion.execute(
                text("DELETE FROM uso_asistente WHERE clave=:c"),
                {"c": clave},
            )
