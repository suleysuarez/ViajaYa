"""Pruebas del proveedor de reglas para el modo básico del asistente."""

# Modificado por: Suley.

import asyncio
from datetime import datetime
from threading import get_ident
from unittest.mock import Mock

from app.services.asistente import rules_service, tool_runner
from app.services.asistente.rules_service import RulesService


def _recolectar(
    mensaje: str,
    id_usuario: int | None,
    db: object | None = None,
    historial: list[dict] | None = None,
) -> list[dict]:
    async def correr() -> list[dict]:
        return [
            evento
            async for evento in RulesService().stream(
                mensaje, db or Mock(), id_usuario, historial
            )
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


def test_reglas_responde_precio_a_bucaramanga_sin_origen(monkeypatch) -> None:
    capturado: dict = {}

    def falso_execute(nombre, args, db, id_usuario):
        capturado.update(args)
        return {
            "ok": True,
            "datos": {
                "origen": None,
                "destino": "Bucaramanga",
                "viajes": [
                    {"origen": "Pamplona", "precio": 38000},
                    {"origen": "Cúcuta", "precio": 45000},
                    {"origen": "Pamplona", "precio": 42000},
                ],
                "cantidad": 3,
            },
        }

    monkeypatch.setattr(rules_service, "execute", falso_execute)

    eventos = _recolectar("Precio a Bucaramanga", None)

    assert eventos[0] == {"tipo": "herramienta", "nombre": "search_routes", "estado": "ok"}
    assert capturado == {"destino": "Bucaramanga"}
    respuesta = eventos[-1]["respuesta"]
    assert "Pamplona → Bucaramanga desde $38.000" in respuesta
    assert "Cúcuta → Bucaramanga desde $45.000" in respuesta
    assert "desde qué ciudad" in respuesta.lower()


def test_reglas_responde_precio_de_pamplona_a_cucuta(monkeypatch) -> None:
    capturado: dict = {}

    def falso_execute(nombre, args, db, id_usuario):
        capturado.update(args)
        return {
            "ok": True,
            "datos": {
                "origen": "Pamplona",
                "destino": "Cúcuta",
                "viajes": [{"precio": 38000, "fecha_salida": "2027-01-10",
                            "hora_salida": "08:00:00", "sillas_disponibles": 4}],
                "cantidad": 1,
            },
        }

    monkeypatch.setattr(rules_service, "execute", falso_execute)

    eventos = _recolectar("¿Cuánto cuesta ir de Pamplona a Cúcuta?", None)

    assert capturado["origen"] == "Pamplona"
    assert capturado["destino"] == "Cúcuta"
    assert "desde $38.000" in eventos[-1]["respuesta"]


def test_reglas_responde_salidas_de_manana_a_cucuta(monkeypatch) -> None:
    capturado: dict = {}

    def falso_execute(nombre, args, db, id_usuario):
        capturado.update(args)
        return {
            "ok": True,
            "datos": {
                "origen": None,
                "destino": "Cúcuta",
                "fecha": args.get("fecha"),
                "viajes": [
                    {
                        "origen": "Pamplona",
                        "fecha_salida": args.get("fecha"),
                        "hora_salida": "08:00:00",
                        "precio": 38000,
                        "sillas_disponibles": 4,
                    }
                ],
                "cantidad": 1,
            },
        }

    monkeypatch.setattr(rules_service, "execute", falso_execute)

    eventos = _recolectar("Viajes de mañana a Cúcuta", None)

    respuesta = eventos[-1]["respuesta"]
    assert capturado["destino"] == "Cúcuta"
    assert capturado.get("origen") is None
    assert "fecha" in capturado
    assert "Salidas hacia Cúcuta" in respuesta
    assert "Pamplona → Cúcuta" in respuesta


def test_consulta_de_rutas_se_ejecuta_fuera_del_event_loop(monkeypatch) -> None:
    hilo_event_loop = get_ident()
    hilos_ejecucion: list[int] = []
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda *_args: hilos_ejecucion.append(get_ident()) or {
            "ok": True,
            "datos": {"origen": None, "destino": "Cúcuta", "viajes": []},
        },
    )

    _recolectar("Viajes a Cúcuta", None)

    assert hilos_ejecucion
    assert hilos_ejecucion[0] != hilo_event_loop


def test_preguntas_directas_de_precio_y_salidas_se_resuelven_con_reglas() -> None:
    assert RulesService.debe_usar_reglas("Precio a Bucaramanga")
    assert RulesService.debe_usar_reglas("¿Cuánto cuesta ir de Pamplona a Cúcuta?")
    assert RulesService.debe_usar_reglas("Viajes de mañana a Cúcuta")
    assert not RulesService.debe_usar_reglas("¿Qué día conviene viajar?")


def test_busqueda_sin_origen_consulta_hasta_cien_viajes(monkeypatch) -> None:
    argumentos: dict = {}

    def consultar(_db, origen, destino, fecha, pagina, limite):
        argumentos.update({
            "origen": origen,
            "destino": destino,
            "fecha": fecha,
            "pagina": pagina,
            "limite": limite,
        })
        return []

    monkeypatch.setattr(tool_runner, "consultar", consultar)
    respuesta = tool_runner._buscar_rutas(Mock(), {"destino": "Bucaramanga"})

    assert respuesta["viajes"] == []
    assert argumentos["origen"] is None
    assert argumentos["destino"] == "Bucaramanga"
    assert argumentos["limite"] == 100


def test_reglas_conserva_contexto_y_usa_pamplona_como_origen(monkeypatch) -> None:
    capturado: dict = {}
    monkeypatch.setattr(
        rules_service.tiempo, "ahora", lambda: datetime(2026, 12, 1, 9, 0, 0)
    )

    def falso_execute(nombre, args, db, id_usuario):
        capturado.update(args)
        return {
            "ok": True,
            "datos": {
                "origen": args["origen"],
                "destino": args["destino"],
                "fecha": args.get("fecha"),
                "viajes": [
                    {
                        "origen": args["origen"],
                        "destino": args["destino"],
                        "fecha_salida": args.get("fecha"),
                        "hora_salida": "08:00:00",
                        "precio": 38000,
                        "sillas_disponibles": 4,
                    }
                ],
            },
        }

    monkeypatch.setattr(rules_service, "execute", falso_execute)
    historial = [
        {
            "role": "user",
            "parts": [{"text": "Quiero viajar a Cúcuta el 7 de diciembre"}],
        }
    ]

    eventos = _recolectar("Pamplona", None, historial=historial)

    assert capturado == {
        "destino": "Cúcuta",
        "origen": "Pamplona",
        "fecha": "2026-12-07",
    }
    respuesta = eventos[-1]["respuesta"]
    assert "Pamplona" in respuesta
    assert "Cúcuta" in respuesta


def test_reglas_sin_resultados_no_inventa_datos_y_pide_origen(monkeypatch) -> None:
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda nombre, args, db, id_usuario: {
            "ok": True,
            "datos": {
                "origen": args.get("origen"),
                "destino": args.get("destino"),
                "fecha": args.get("fecha"),
                "viajes": [],
            },
        },
    )

    eventos = _recolectar("Viajes de mañana a Cúcuta", None)
    respuesta = eventos[-1]["respuesta"]

    assert "No encontré salidas" in respuesta
    assert "Cúcuta" in respuesta
    assert "desde qué ciudad" in respuesta.lower()
    assert "$" not in respuesta


def test_reglas_ofrece_alternativas_reales_en_otras_fechas(monkeypatch) -> None:
    def falso_execute(nombre, args, db, id_usuario):
        if "fecha" in args:
            return {
                "ok": True,
                "datos": {
                    "origen": args.get("origen"),
                    "destino": args["destino"],
                    "fecha": args["fecha"],
                    "viajes": [],
                },
            }
        return {
            "ok": True,
            "datos": {
                "origen": "Pamplona",
                "destino": "Cúcuta",
                "viajes": [
                    {
                        "origen": "Pamplona",
                        "destino": "Cúcuta",
                        "fecha_salida": "2026-12-09",
                        "hora_salida": "08:00:00",
                        "precio": 38000,
                        "sillas_disponibles": 4,
                    }
                ],
            },
        }

    monkeypatch.setattr(rules_service, "execute", falso_execute)

    eventos = _recolectar("Viajes de mañana a Cúcuta", None)
    respuesta = eventos[-1]["respuesta"]

    assert "otras fechas" in respuesta
    assert "Pamplona → Cúcuta" in respuesta
    assert "$38.000" in respuesta


def test_reglas_registrado_consulta_sus_proximos_viajes(monkeypatch) -> None:
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda nombre, args, db, id_usuario: {
            "ok": True,
            "datos": [
                {
                    "origen": "Pamplona",
                    "destino": "Cúcuta",
                    "salida": "2026-12-10 08:00",
                    "estado_viaje": "PROGRAMADO",
                }
            ],
        },
    )

    eventos = _recolectar("¿Cuáles son mis próximos viajes?", 1)

    assert eventos[0] == {
        "tipo": "herramienta",
        "nombre": "get_upcoming_trips",
        "estado": "ok",
    }
    assert "Pamplona → Cúcuta" in eventos[-1]["respuesta"]
