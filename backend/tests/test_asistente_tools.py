"""Herramientas del asistente: allowlist, validación y filtrado por usuario."""

from unittest.mock import Mock

from fastapi import HTTPException

from app.services.asistente import tool_runner


def test_rechaza_herramienta_desconocida() -> None:
    resultado = tool_runner.execute("drop_tables", {}, Mock(), 1)

    assert resultado["ok"] is False
    assert "no disponible" in resultado["error"].lower()


def test_mis_viajes_siempre_filtra_por_usuario(monkeypatch) -> None:
    capturado: dict = {}

    def falso_filas(db, sql, **params):
        capturado["sql"] = sql
        capturado["params"] = params
        return []

    monkeypatch.setattr(tool_runner, "filas", falso_filas)

    resultado = tool_runner.execute("get_my_trips", {}, Mock(), 7)

    assert resultado == {"ok": True, "datos": []}
    assert "c.id_usuario=:u" in capturado["sql"]
    assert capturado["params"]["u"] == 7


def test_proximos_viajes_acota_el_limite(monkeypatch) -> None:
    capturado: dict = {}

    def falso_filas(db, sql, **params):
        capturado["params"] = params
        return []

    monkeypatch.setattr(tool_runner, "filas", falso_filas)

    tool_runner.execute("get_upcoming_trips", {"limite": 999}, Mock(), 3)

    assert capturado["params"]["l"] == 10


def test_detalle_de_viaje_ajeno_no_revela_datos(monkeypatch) -> None:
    def falso_primero(db, sql, **params):
        assert "c.id_usuario=:u" in sql
        raise HTTPException(404, "Registro no encontrado.")

    monkeypatch.setattr(tool_runner, "primero", falso_primero)

    resultado = tool_runner.execute("get_trip_details", {"id_viaje": 15}, Mock(), 4)

    assert resultado["ok"] is False
    assert "recurso propio" in resultado["error"].lower()


def test_detalle_de_viaje_exige_identificador() -> None:
    resultado = tool_runner.execute("get_trip_details", {}, Mock(), 4)

    assert resultado["ok"] is False
    assert "id_viaje" in resultado["error"]


def test_busqueda_rechaza_fecha_invalida() -> None:
    resultado = tool_runner.execute(
        "search_routes",
        {"origen": "Pamplona", "destino": "Cúcuta", "fecha": "2026-13-01"},
        Mock(),
        1,
    )

    assert resultado["ok"] is False
    assert "AAAA-MM-DD" in resultado["error"]


def test_busqueda_valida_ciudades() -> None:
    resultado = tool_runner.execute(
        "search_routes",
        {"origen": "   ", "destino": "Cúcuta"},
        Mock(),
        1,
    )

    assert resultado["ok"] is False
    assert "origen" in resultado["error"]


def test_politica_usa_reglas_reales_del_sistema() -> None:
    resultado = tool_runner.execute("get_cancellation_policy", {}, Mock(), 1)

    assert resultado["ok"] is True
    porcentajes = [r["porcentaje_reembolso"] for r in resultado["datos"]["reglas"]]
    assert porcentajes == [90, 50, 0]


def test_metodos_pago_solo_informan() -> None:
    resultado = tool_runner.execute("get_payment_methods", {}, Mock(), 1)

    assert resultado["ok"] is True
    assert resultado["datos"]["metodos"] == ["TARJETA", "PSE", "NEQUI"]


def test_visitante_no_puede_consultar_herramientas_privadas() -> None:
    resultado = tool_runner.execute("get_my_trips", {}, Mock(), None)

    assert resultado["ok"] is False
    assert "Inicia sesión" in resultado["error"]


def test_visitante_puede_consultar_herramientas_publicas() -> None:
    resultado = tool_runner.execute("get_cancellation_policy", {}, Mock(), None)

    assert resultado["ok"] is True
    assert "reglas" in resultado["datos"]
