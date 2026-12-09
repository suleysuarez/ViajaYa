"""Servicio de conversaciones: propiedad, contexto y cupo.

Autor: Suley.
Tarea: Historial de chats del asistente.
"""

from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.repositories.asistente import conversacion_repo, mensaje_repo, uso_repo
from app.schemas.asistente import ChatRequest
from app.services.asistente import conversation_service


def test_chat_request_limpia_y_limita_el_mensaje() -> None:
    assert ChatRequest(mensaje="  hola  ").mensaje == "hola"

    with pytest.raises(ValidationError):
        ChatRequest(mensaje="   ")

    with pytest.raises(ValidationError):
        ChatRequest(mensaje="x" * 1001)


def test_cupo_agotado_responde_429_con_espera(monkeypatch) -> None:
    monkeypatch.setattr(
        uso_repo,
        "saldo",
        lambda db, clave, limite: {
            "usadas": limite,
            "limite": limite,
            "restantes": 0,
            "espera_segundos": 120,
        },
    )
    registrar = Mock()
    monkeypatch.setattr(uso_repo, "registrar", registrar)
    servicio = conversation_service.ConversationService(Mock(), 1)

    with pytest.raises(HTTPException) as exc:
        servicio.verificar_cupo("user_1", 30)

    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"] == "120"
    registrar.assert_not_called()


def test_cupo_disponible_registra_consumo(monkeypatch) -> None:
    monkeypatch.setattr(
        uso_repo,
        "saldo",
        lambda db, clave, limite: {
            "usadas": 1,
            "limite": limite,
            "restantes": limite - 1,
            "espera_segundos": 0,
        },
    )
    registrar = Mock()
    monkeypatch.setattr(uso_repo, "registrar", registrar)
    servicio = conversation_service.ConversationService(Mock(), 1)

    servicio.verificar_cupo("user_1", 30)

    registrar.assert_called_once()
    assert registrar.call_args.args[1] == "u:user_1"


def test_preparar_crea_conversacion_y_guarda_mensaje(monkeypatch) -> None:
    crear = Mock(return_value={"id_conversacion": 10})
    guardar = Mock()
    actividad = Mock()
    monkeypatch.setattr(conversacion_repo, "contar", Mock(return_value=0))
    monkeypatch.setattr(conversacion_repo, "crear", crear)
    monkeypatch.setattr(mensaje_repo, "guardar", guardar)
    monkeypatch.setattr(conversacion_repo, "actualizar_actividad", actividad)
    monkeypatch.setattr(
        mensaje_repo,
        "listar",
        lambda db, id_conv, id_usuario, limite: [
            {"rol": "USUARIO", "contenido": "hola"},
        ],
    )
    servicio = conversation_service.ConversationService(Mock(), 5)

    id_conversacion, historial = servicio.preparar("hola", None)

    assert id_conversacion == 10
    crear.assert_called_once()
    guardar.assert_called_once()
    actividad.assert_called_once()
    assert historial == [{"role": "user", "parts": [{"text": "hola"}]}]


def test_preparar_conversacion_ajena_no_continua(monkeypatch) -> None:
    monkeypatch.setattr(
        conversacion_repo,
        "obtener",
        Mock(side_effect=HTTPException(404, "Registro no encontrado.")),
    )
    guardar = Mock()
    monkeypatch.setattr(mensaje_repo, "guardar", guardar)
    servicio = conversation_service.ConversationService(Mock(), 5)

    with pytest.raises(HTTPException) as exc:
        servicio.preparar("hola", 99)

    assert exc.value.status_code == 404
    guardar.assert_not_called()


def test_historial_diferencia_roles(monkeypatch) -> None:
    monkeypatch.setattr(
        mensaje_repo,
        "listar",
        lambda db, id_conv, id_usuario, limite: [
            {"rol": "USUARIO", "contenido": "¿mis viajes?"},
            {"rol": "ASISTENTE", "contenido": "Tienes uno."},
        ],
    )
    servicio = conversation_service.ConversationService(Mock(), 5)

    historial = servicio.historial(3)

    assert [h["role"] for h in historial] == ["user", "model"]


def test_eliminar_verifica_propiedad_antes_de_borrar(monkeypatch) -> None:
    monkeypatch.setattr(
        conversacion_repo,
        "obtener",
        Mock(side_effect=HTTPException(404, "Registro no encontrado.")),
    )
    eliminar = Mock()
    monkeypatch.setattr(conversacion_repo, "eliminar", eliminar)
    servicio = conversation_service.ConversationService(Mock(), 5)

    with pytest.raises(HTTPException):
        servicio.eliminar(99)

    eliminar.assert_not_called()


def test_guardar_respuesta_usa_rol_asistente(monkeypatch) -> None:
    guardar = Mock(return_value={"id_mensaje": 20})
    monkeypatch.setattr(mensaje_repo, "guardar", guardar)
    servicio = conversation_service.ConversationService(Mock(), 5)

    assert servicio.guardar_respuesta(3, "respuesta") == {"id_mensaje": 20}
    assert guardar.call_args.args[3] == "ASISTENTE"


def test_resolver_origen_visitante_con_presupuesto_usa_modelo(monkeypatch) -> None:
    monkeypatch.setattr(
        uso_repo, "usadas_hoy", lambda db, tipo=None: 10 if tipo == "PUBLICO" else 20
    )
    registrar = Mock()
    monkeypatch.setattr(uso_repo, "registrar", registrar)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_publico", 100)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_total", 500)
    servicio = conversation_service.ConversationService(Mock(), None)

    assert servicio.resolver_origen(None, "p:127.0.0.1") == "modelo"
    registrar.assert_called_once()
    assert registrar.call_args.args[1:] == ("p:127.0.0.1", "PUBLICO")


def test_resolver_origen_visitante_agotado_pasa_a_reglas_y_cliente_conserva_modelo(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        uso_repo,
        "usadas_hoy",
        lambda db, tipo=None: 100 if tipo == "PUBLICO" else 100,
    )
    monkeypatch.setattr(
        uso_repo,
        "saldo",
        lambda db, clave, limite: {
            "usadas": 0,
            "limite": limite,
            "restantes": limite,
            "espera_segundos": 0,
        },
    )
    registrar = Mock()
    monkeypatch.setattr(uso_repo, "registrar", registrar)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_publico", 100)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_total", 500)

    visitante = conversation_service.ConversationService(Mock(), None)
    assert visitante.resolver_origen(None, "p:127.0.0.1") == "reglas"
    registrar.assert_not_called()

    cliente = conversation_service.ConversationService(Mock(), 7)
    assert cliente.resolver_origen("user_7") == "modelo"
    registrar.assert_called_once()
    assert registrar.call_args.args[1:] == ("u:user_7", "REGISTRADO")


def test_resolver_origen_presupuesto_total_agotado_pasa_todos_a_reglas(monkeypatch) -> None:
    monkeypatch.setattr(uso_repo, "usadas_hoy", lambda db, tipo=None: 500)
    registrar = Mock()
    monkeypatch.setattr(uso_repo, "registrar", registrar)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_publico", 100)
    monkeypatch.setattr(conversation_service.settings, "asistente_presupuesto_diario_total", 500)

    assert conversation_service.ConversationService(Mock(), None).resolver_origen(None) == "reglas"
    assert conversation_service.ConversationService(Mock(), 7).resolver_origen("user_7") == "reglas"
    registrar.assert_not_called()


def test_crear_conversacion_sin_limite_de_cantidad(monkeypatch) -> None:
    """Ya no hay limite de cantidad de conversaciones; solo hay limite de consultas."""
    contar = Mock(return_value=20)
    crear = Mock(return_value={"id_conversacion": 11})
    monkeypatch.setattr(conversacion_repo, "contar", contar)
    monkeypatch.setattr(conversacion_repo, "crear", crear)
    monkeypatch.setattr(
        conversation_service.settings,
        "asistente_max_conversaciones_por_usuario",
        200,
    )

    servicio = conversation_service.ConversationService(Mock(), 5)

    # Se crea aunque el conteo ya esté en el tope anterior: no hay 409.
    assert servicio.crear("nueva") == {"id_conversacion": 11}
    crear.assert_called_once_with(servicio.db, 5, "nueva")
    # El tope tecnico consulta el conteo pero no bloquea.
    contar.assert_called_once_with(servicio.db, 5)


def test_crear_conversacion_sin_validar_contador(monkeypatch) -> None:
    """Al crear no se consulta el contador de conversaciones."""
    contar = Mock(return_value=19)
    crear = Mock(return_value={"id_conversacion": 11})
    monkeypatch.setattr(conversacion_repo, "contar", contar)
    monkeypatch.setattr(conversacion_repo, "crear", crear)
    monkeypatch.setattr(
        conversation_service.settings,
        "asistente_max_conversaciones_por_usuario",
        200,
    )

    servicio = conversation_service.ConversationService(Mock(), 5)

    assert servicio.crear("nueva") == {"id_conversacion": 11}
    crear.assert_called_once_with(servicio.db, 5, "nueva")
    contar.assert_called_once_with(servicio.db, 5)



def test_listar_conversaciones_respeta_paginacion(monkeypatch) -> None:
    listar = Mock(return_value=[{"id_conversacion": 4}])
    monkeypatch.setattr(conversacion_repo, "listar", listar)
    servicio = conversation_service.ConversationService(Mock(), 12)

    assert servicio.listar(10, 20) == [{"id_conversacion": 4}]
    listar.assert_called_once_with(servicio.db, 12, 10, 20)


def test_eliminar_todas_solo_usuario_autenticado(monkeypatch) -> None:
    eliminar = Mock(return_value=3)
    monkeypatch.setattr(conversacion_repo, "eliminar_todas", eliminar)
    servicio = conversation_service.ConversationService(Mock(), 12)

    assert servicio.eliminar_todas() == 3
    eliminar.assert_called_once_with(servicio.db, 12)


def test_visitante_no_puede_crear_historial_persistente() -> None:
    servicio = conversation_service.ConversationService(Mock(), None)
    with pytest.raises(HTTPException) as exc:
        servicio.preparar("hola", None)
    assert exc.value.status_code == 401
