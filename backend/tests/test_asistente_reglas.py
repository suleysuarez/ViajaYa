"""Pruebas del proveedor de reglas para el modo básico del asistente."""

import asyncio
from unittest.mock import Mock

from app.services.asistente import rules_service
from app.services.asistente.rules_service import RulesService


def _recolectar(mensaje: str, id_usuario: int | None, db: object | None = None) -> list[dict]:
    async def correr() -> list[dict]:
        return [
            evento
            async for evento in RulesService().stream(mensaje, db or Mock(), id_usuario)
        ]

    return asyncio.run(correr())


def test_reglas_responde_politica_cancelacion() -> None:
    eventos = _recolectar("¿Cuál es la política de cancelación?", None)

    assert [e["tipo"] for e in eventos] == ["herramienta", "token", "fin"]
    assert eventos[0]["nombre"] == "get_cancellation_policy"
    assert "modo básico" in eventos[-1]["respuesta"].lower()


def test_reglas_responde_metodos_pago() -> None:
    eventos = _recolectar("¿Qué métodos de pago aceptan?", None)

    assert [e["tipo"] for e in eventos] == ["herramienta", "token", "fin"]
    assert eventos[0]["nombre"] == "get_payment_methods"
    assert "TARJETA" in eventos[-1]["respuesta"]


def test_reglas_visitante_en_mis_viajes_pide_sesion() -> None:
    eventos = _recolectar("¿Qué viajes tengo próximamente?", None)

    assert [e["tipo"] for e in eventos] == ["token", "fin"]
    assert "inicia sesión" in eventos[-1]["respuesta"].lower()


def test_reglas_busca_rutas_por_texto(monkeypatch) -> None:
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda nombre, args, db, id_usuario: {
            "ok": True,
            "datos": {
                "origen": args["origen"],
                "destino": args["destino"],
                "viajes": [
                    {
                        "fecha_salida": "2027-01-10",
                        "hora_salida": "08:00:00",
                        "precio": 25000,
                        "sillas_disponibles": 12,
                    }
                ],
                "cantidad": 1,
            },
        },
    )

    eventos = _recolectar("Salidas de Pamplona a Cúcuta", None)

    assert [e["tipo"] for e in eventos] == ["herramienta", "token", "fin"]
    assert eventos[0]["nombre"] == "search_routes"
    assert "Pamplona" in eventos[-1]["respuesta"]
    assert "Cúcuta" in eventos[-1]["respuesta"]
