"""Asistente de ViajaYa: consultas, privacidad, tokens e historial.

Autor: Suley.
Modificado por: Suley.
Tarea: Historial de chats y control de tokens.
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Callable

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.engine import Connection

from app.core import database
from app.core.clerk import administrador, claims, usuario
from app.core.config import settings
from app.routers.programacion.viajes import conexion
from app.schemas.asistente import (
    ChatRequest,
    ConsultaOut,
    ConversacionCreateOut,
    ConversacionOut,
    CupoOut,
    MensajeOut,
    UsoAdminOut,
)
from app.services.acceso import auth_service
from app.services.asistente import limites_service
from app.services.asistente.conversation_service import ConversationService
from app.services.asistente.domain_guard import DecisionDominio, evaluar_mensaje
from app.services.asistente.gemini_service import GeminiError, GeminiService, estimar_tokens
from app.services.asistente.prompts import SYSTEM_PROMPT
from app.services.asistente.provider_manager import ProviderManager
from app.services.asistente.rules_service import RulesService
from app.services.asistente.sesiones import SesionBajoDemanda
from app.services.asistente.tools import FUNCTION_DECLARATIONS, PUBLIC_TOOL_NAMES

router = APIRouter(prefix="/asistente", tags=["asistente"])

logger = logging.getLogger(__name__)

CABECERAS_SSE = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}
AVISO_PRIVACIDAD = "No compartas datos personales con el asistente"


def _crear_gemini_para_manager(config, model):
    """Permite sustituir GeminiService en pruebas sin alterar el proveedor real."""
    try:
        return GeminiService(config, model=model)
    except TypeError as exc:
        # Los dobles históricos de pruebas no reciben configuración ni modelo.
        if "unexpected keyword" not in str(exc) and "positional argument" not in str(exc):
            raise
        return GeminiService()


def evento(nombre: str, datos: dict) -> str:
    """Serializa un evento SSE con su nombre y contenido JSON."""
    return "event: " + nombre + "\ndata: " + json.dumps(datos, ensure_ascii=False) + "\n\n"


def servicio(db: Connection, user: dict) -> ConversationService:
    """Construye el servicio de conversaciones para el usuario actual."""
    return ConversationService(db, user["id_usuario"])


def sesion_stream():
    """Sesión nueva para el trabajo que ocurre después de responder.

    FastAPI cierra la dependencia ``conexion`` antes de consumir el
    ``StreamingResponse``; por eso el generador nunca debe reutilizarla.
    """
    return database.sesion()


def _registrar_seguro(descripcion: str, operacion: Callable[[Connection], None]) -> None:
    """Ejecuta una escritura sin permitir que un fallo corte el stream."""
    try:
        with sesion_stream() as db:
            operacion(db)
    except Exception:
        logger.exception(
            "No se pudo %s durante el streaming del asistente", descripcion
        )


def _guardar_respuesta_segura(
    id_conversacion: int,
    id_usuario: int | None,
    respuesta: str,
    metadatos: dict,
    tokens_entrada: int,
    tokens_salida: int,
    modelo: str | None,
    origen: str,
) -> int | None:
    """Persiste la respuesta en su propia sesión y nunca interrumpe el stream."""
    try:
        with sesion_stream() as db:
            conversacion = ConversationService(db, id_usuario)
            mensaje = conversacion.guardar_respuesta(
                id_conversacion,
                respuesta,
                metadatos,
                tokens_entrada,
                tokens_salida,
                modelo,
                origen,
            )
            return mensaje["id_mensaje"]
    except Exception:
        logger.exception(
            "No se pudo guardar el historial de la conversación %s", id_conversacion
        )
        return None


def _contexto_solicitante(
    request: Request, info: dict | None, db: Connection
) -> tuple[limites_service.Solicitante, int | None, ConversationService]:
    if info is not None:
        user = auth_service.obtener_o_crear_usuario(db, info)
        id_usuario: int | None = user["id_usuario"]
        conversacion = servicio(db, user)
    else:
        id_usuario = None
        conversacion = ConversationService(db, None)
    solicitante = limites_service.identificar_solicitante(request, id_usuario)
    return solicitante, id_usuario, conversacion


def _validar_mensaje(mensaje: str, registrado: bool) -> None:
    limite = (
        settings.asistente_max_caracteres_mensaje_registrado
        if registrado
        else settings.asistente_max_caracteres_mensaje_publico
    )
    if len(mensaje) > limite:
        raise HTTPException(
            422,
            detail={
                "codigo": "MENSAJE_DEMASIADO_LARGO",
                "mensaje": f"El mensaje no puede superar {limite} caracteres.",
            },
        )


def _historial_dominio(
    data: ChatRequest, id_usuario: int | None, conversacion: ConversationService
) -> list[str]:
    """Texto previo del usuario para validar el contexto de la intención.

    Los visitantes envían su contexto efímero. Los registrados se leen de la
    conversación propia, lo que también verifica que no se acceda a otra cuenta.
    """
    textos = [item.texto for item in data.historial if item.role == "user"]
    if id_usuario is not None and data.conversacion_id is not None:
        filas = conversacion.mensajes(data.conversacion_id)
        textos = [
            str(fila.get("contenido") or "")
            for fila in filas
            if fila.get("rol") == "USUARIO"
        ][-6:]
    return textos


def _sugerencias_dominio() -> list[str]:
    return [
        "¿Qué rutas y destinos tienen?",
        "¿Cuánto cuesta viajar a Bucaramanga?",
    ]


def _respuesta_chat_rechazada(
    decision: DecisionDominio,
    cupo: dict,
    id_conversacion: int | None,
) -> StreamingResponse:
    """Responde una consulta ajena sin llamar al modelo ni persistir historial."""
    modo = str(cupo.get("modo") or "basico")

    async def stream() -> AsyncIterator[str]:
        yield evento(
            "inicio",
            {
                "conversacion_id": id_conversacion,
                "origen": "reglas",
                "modo_basico": True,
                "aviso_privacidad": AVISO_PRIVACIDAD,
            },
        )
        yield evento("token", {"texto": decision.respuesta})
        yield evento(
            "fin",
            {
                "mensaje_id": None,
                "texto": decision.respuesta,
                "origen": "reglas",
                "proveedor": "reglas",
                "modelo": None,
                "modo_basico": True,
                "tokens_entrada": 0,
                "tokens_salida": 0,
                "viajes_relacionados": [],
                "sugerencias_seguimiento": _sugerencias_dominio(),
                "cupo": {**cupo, "modo": modo},
            },
        )

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers=CABECERAS_SSE
    )


def _respuesta_consulta_rechazada(
    decision: DecisionDominio,
    cupo: dict,
    id_conversacion: int | None,
) -> dict:
    """Equivalente JSON de una consulta fuera del dominio de ViajaYa."""
    return {
        "conversacion_id": id_conversacion,
        "mensaje_id": None,
        "respuesta": decision.respuesta,
        "origen": "reglas",
        "modo": cupo.get("modo") or "basico",
        "modelo": None,
        "viajes_relacionados": [],
        "sugerencias_seguimiento": _sugerencias_dominio(),
        "cupo": cupo,
        "aviso_privacidad": AVISO_PRIVACIDAD,
    }


def _historial_modelo(
    data: ChatRequest, id_usuario: int | None, conversacion: ConversationService
) -> tuple[int | None, list[dict]]:
    if id_usuario is not None:
        return conversacion.preparar(data.mensaje, data.conversacion_id)
    limite = max(0, settings.asistente_max_historial_publico - 1)
    anteriores = [
        {"role": item.role, "parts": [{"text": item.texto}]}
        for item in data.historial[-limite:]
    ] if limite else []
    anteriores.append({"role": "user", "parts": [{"text": data.mensaje}]})
    return None, anteriores


def _estimar_entrada(historial: list[dict], registrado: bool) -> int:
    maximo = (
        settings.asistente_max_tokens_entrada_registrado
        if registrado
        else settings.asistente_max_tokens_entrada_publico
    )
    maximo_salida = (
        settings.asistente_max_tokens_salida_registrado
        if registrado
        else settings.asistente_max_tokens_salida_publico
    )
    herramientas = [
        declaracion.model_dump(exclude_none=True)
        for declaracion in FUNCTION_DECLARATIONS
        if declaracion.name in PUBLIC_TOOL_NAMES
    ]
    texto = (
        SYSTEM_PROMPT
        + json.dumps(herramientas, ensure_ascii=False, default=str)
        + json.dumps(historial, ensure_ascii=False)
    )
    return min(maximo, estimar_tokens(texto)) + maximo_salida


def _registrar_tokens(
    db: Connection, id_registro: int, evento_fin: dict
) -> tuple[int, int]:
    entrada = max(0, int(evento_fin.get("tokens_entrada", 0)))
    salida = max(0, int(evento_fin.get("tokens_salida", 0)))
    limites_service.registrar_consumo_tokens(db, id_registro, entrada, salida)
    return entrada, salida


def _plazo_total() -> float:
    """Plazo máximo de una consulta, también para la respuesta por reglas."""
    valor = getattr(settings, "asistente_plazo_total_segundos", None)
    return float(valor) if valor and valor > 0 else 25.0


def _sin_proveedores() -> bool:
    """Sin claves de IA se responde en modo básico sin intentar el modelo."""
    return not settings.gemini_api_key and not settings.groq_api_key


def _liberar_reserva_segura(id_registro: int) -> None:
    """Devuelve la cuota reservada cuando el stream termina sin respuesta."""
    _registrar_seguro(
        "liberar la reserva de la consulta fallida",
        lambda db: limites_service.liberar_reserva(db, id_registro),
    )


@router.get("/cupo", response_model=CupoOut)
def obtener_cupo(
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> dict:
    """Devuelve el cupo por hora, día y tokens sin consumir cuota."""
    solicitante, _, _ = _contexto_solicitante(request, info, db)
    return limites_service.consultar_cupo(db, solicitante)


@router.get("/admin/uso", response_model=UsoAdminOut)
def obtener_uso_admin(
    _admin: dict = Depends(administrador),
    db: Connection = Depends(conexion),
) -> dict:
    """Devuelve métricas agregadas sin claves, prompts ni datos personales."""
    return limites_service.obtener_resumen_admin(db)


@router.post("/consultas", response_model=ConsultaOut)
async def consultar_asistente(
    data: ChatRequest,
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> dict:
    """Ejecuta una consulta y persiste historial solo para usuarios registrados."""
    solicitante, id_usuario, conversacion = _contexto_solicitante(request, info, db)
    _validar_mensaje(data.mensaje, id_usuario is not None)
    id_registro, modo, cupo = limites_service.verificar_y_reservar(db, solicitante)
    decision = evaluar_mensaje(
        data.mensaje, _historial_dominio(data, id_usuario, conversacion)
    )
    if not decision.permitida:
        cupo["modo"] = "basico"
        cupo["tokens"] = limites_service.consultar_tokens(db, solicitante)
        return _respuesta_consulta_rechazada(
            decision, cupo, data.conversacion_id if id_usuario else None
        )
    id_conversacion, historial = _historial_modelo(data, id_usuario, conversacion)

    motivo_modo_basico: str | None = None
    if modo == "basico":
        if _sin_proveedores():
            motivo_modo_basico = "sin_clave"

    tokens_entrada = tokens_salida = 0
    if modo == "modelo":
        estimacion = _estimar_entrada(historial, id_usuario is not None)
        modo_previo = modo
        modo = limites_service.verificar_presupuesto_tokens(
            db, solicitante, estimacion
        )
        if modo == "basico" and modo_previo == "modelo":
            motivo_modo_basico = "presupuesto_total"
    if motivo_modo_basico:
        logger.info(
            "Modo basico activado: motivo=%s solicitante=%s",
            motivo_modo_basico,
            solicitante.tipo,
        )
    origen = "reglas" if modo == "basico" else "modelo"
    herramientas: list[dict] = []
    texto: list[str] = []
    viajes_relacionados: list[dict] = []
    respuesta = ""
    proveedor_usado: str | None = None
    modelo_usado: str | None = None
    primer_modelo = True

    if origen == "reglas":
        try:
            async with asyncio.timeout(_plazo_total()):
                async for parte in RulesService().stream(
                    data.mensaje, db, id_usuario, historial
                ):
                    if parte["tipo"] == "token":
                        texto.append(parte["texto"])
                    elif parte["tipo"] == "herramienta":
                        herramientas.append(
                            {"nombre": parte["nombre"], "estado": parte["estado"]}
                        )
                    elif parte["tipo"] == "fin":
                        respuesta = parte["respuesta"] or "".join(texto)
                        viajes_relacionados = (parte.get("viajes_relacionados") or [])[:5]
                        break
        except TimeoutError as exc:
            limites_service.liberar_reserva(db, id_registro)
            raise HTTPException(
                504, "El asistente tardó demasiado en responder. Intenta de nuevo."
            ) from exc
        except Exception as exc:
            limites_service.liberar_reserva(db, id_registro)
            logger.exception("Falló el respaldo por reglas del asistente")
            raise HTTPException(
                502, "No se pudo completar la consulta con el respaldo disponible."
            ) from exc
        if not respuesta:
            respuesta = "".join(texto)
    else:
        manager = ProviderManager(settings, gemini_service_factory=_crear_gemini_para_manager)
        try:
            async with asyncio.timeout(_plazo_total()):
                async for parte in manager.stream(historial, db, id_usuario):
                    tipo = parte["tipo"]
                    if tipo == "proveedor":
                        proveedor_usado = parte["proveedor"]
                        if proveedor_usado == "reglas":
                            # El proveedor de reglas no consume presupuesto de modelo.
                            origen = "reglas"
                            modelo_usado = None
                        else:
                            modelo_usado = parte["modelo"]
                            limites_service.registrar_intento_modelo(
                                db,
                                solicitante,
                                f"{proveedor_usado}:{modelo_usado}",
                                id_registro_base=id_registro if primer_modelo else None,
                            )
                            primer_modelo = False
                    elif tipo == "token":
                        texto.append(parte["texto"])
                    elif tipo == "herramienta":
                        herramientas.append(
                            {"nombre": parte["nombre"], "estado": parte["estado"]}
                        )
                    elif tipo == "uso":
                        entrada = int(parte.get("tokens_entrada", 0))
                        salida = int(parte.get("tokens_salida", 0))
                        tokens_entrada += entrada
                        tokens_salida += salida
                        limites_service.registrar_consumo_tokens(
                            db, id_registro, entrada, salida
                        )
                    elif tipo == "fin":
                        respuesta = parte["respuesta"] or "".join(texto)
                        viajes_relacionados = (parte.get("viajes_relacionados") or [])[:5]
        except GeminiError as exc:
            # Se libera de forma explícita y la transacción se revierte: la
            # consulta fallida no consume cuota ni presupuesto de modelo.
            limites_service.liberar_reserva(db, id_registro)
            raise HTTPException(exc.status_code, exc.mensaje) from exc
        except TimeoutError as exc:
            limites_service.liberar_reserva(db, id_registro)
            raise HTTPException(
                504, "El asistente tardó demasiado en responder. Intenta de nuevo."
            ) from exc
        except Exception as exc:
            limites_service.liberar_reserva(db, id_registro)
            logger.exception("Fallo al completar la consulta del asistente")
            raise HTTPException(
                503, "No se pudo completar la consulta del asistente. Intenta de nuevo."
            ) from exc

    if not respuesta.strip():
        limites_service.liberar_reserva(db, id_registro)
        raise HTTPException(
            502, "El asistente no devolvió una respuesta. Intenta de nuevo."
        )

    mensaje_id: int | None = None
    if id_conversacion is not None:
        mensaje = conversacion.guardar_respuesta(
            id_conversacion,
            respuesta,
            {
                "herramientas": herramientas,
                "modelo": None if origen == "reglas" else modelo_usado,
                "proveedor": proveedor_usado,
                "origen": origen,
                "modo_basico": origen == "reglas",
            },
            tokens_entrada,
            tokens_salida,
            None if origen == "reglas" else f"{proveedor_usado}:{modelo_usado}",
            origen,
        )
        mensaje_id = mensaje["id_mensaje"]

    modo = "basico" if origen == "reglas" else modo
    cupo["modo"] = modo
    cupo["tokens"] = limites_service.consultar_tokens(db, solicitante)
    return {
        "conversacion_id": id_conversacion,
        "mensaje_id": mensaje_id,
        "respuesta": respuesta,
        "origen": origen,
        "modo": modo,
        "motivo_modo_basico": motivo_modo_basico,
        "modelo": None if origen == "reglas" else modelo_usado,
        "viajes_relacionados": viajes_relacionados,
        "sugerencias_seguimiento": (
            ["¿Qué horarios tienen esos viajes?", "¿Cuántas sillas quedan disponibles?"]
            if viajes_relacionados
            else ["¿Desde qué ciudad viajas?", "¿Qué otras rutas están disponibles?"]
        ),
        "cupo": cupo,
        "aviso_privacidad": AVISO_PRIVACIDAD,
    }


@router.post("/chat")
async def chat(
    data: ChatRequest,
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> StreamingResponse:
    """Transmite respuesta SSE; visitantes no generan registros de conversaciones."""
    solicitante, id_usuario, conversacion = _contexto_solicitante(request, info, db)
    _validar_mensaje(data.mensaje, id_usuario is not None)
    id_registro, modo, cupo = limites_service.verificar_y_reservar(db, solicitante)
    decision = evaluar_mensaje(
        data.mensaje, _historial_dominio(data, id_usuario, conversacion)
    )
    if not decision.permitida:
        cupo["modo"] = "basico"
        cupo["tokens"] = limites_service.consultar_tokens(db, solicitante)
        return _respuesta_chat_rechazada(
            decision, cupo, data.conversacion_id if id_usuario else None
        )
    id_conversacion, historial = _historial_modelo(data, id_usuario, conversacion)

    motivo_modo_basico: str | None = None
    if modo == "basico":
        if _sin_proveedores():
            motivo_modo_basico = "sin_clave"
    if modo == "modelo":
        estimacion = _estimar_entrada(historial, id_usuario is not None)
        modo_previo = modo
        modo = limites_service.verificar_presupuesto_tokens(db, solicitante, estimacion)
        if modo == "basico" and modo_previo == "modelo":
            # El presupuesto de tokens o el global puso el modo en basico.
            motivo_modo_basico = "presupuesto_total"
    if motivo_modo_basico:
        logger.info(
            "Modo basico activado: motivo=%s solicitante=%s",
            motivo_modo_basico,
            solicitante.tipo,
        )
    cupo["modo"] = modo

    modo_basico = modo == "basico"
    origen = "reglas" if modo_basico else "modelo"
    # El generador se ejecuta después de que FastAPI cerró ``db``. Se entrega
    # una fábrica de sesiones para que cada herramienta abra la suya.
    db_proveedor = SesionBajoDemanda(sesion_stream)
    proveedor_stream = ProviderManager(
        settings, gemini_service_factory=_crear_gemini_para_manager
    ).stream(historial, db_proveedor, id_usuario, forzar_reglas=modo == "basico")

    async def proveedor_con_plazo() -> AsyncIterator[dict]:
        async with asyncio.timeout(_plazo_total()):
            async for parte in proveedor_stream:
                yield parte

    async def stream() -> AsyncIterator[str]:
        """Transmite eventos SSE, contabiliza el uso de proveedores y persiste la
        respuesta cuando corresponde.
        """
        texto: list[str] = []
        herramientas: list[dict] = []
        tokens_entrada_total = 0
        tokens_salida_total = 0
        proveedor_usado: str | None = None
        modelo_usado: str | None = None
        origen_efectivo = origen
        modo_basico_efectivo = modo_basico
        motivo_modo_basico_efectivo = motivo_modo_basico
        primer_modelo = True
        respuesta_entregada = False
        viajes_relacionados: list[dict] = []
        yield evento(
            "inicio",
            {
                "conversacion_id": id_conversacion,
                "origen": origen,
                "modo_basico": modo_basico,
                "motivo_modo_basico": motivo_modo_basico_efectivo,
                "aviso_privacidad": AVISO_PRIVACIDAD,
            },
        )
        try:
            async for parte in proveedor_con_plazo():
                tipo = parte["tipo"]
                if tipo == "proveedor":
                    proveedor_usado = parte["proveedor"]
                    if proveedor_usado == "reglas":
                        # Fallback transparente: se respondió sin consumir modelo.
                        origen_efectivo = "reglas"
                        modo_basico_efectivo = True
                        modelo_usado = None
                        if motivo_modo_basico_efectivo is None:
                            motivo_modo_basico_efectivo = "error_modelo"
                    else:
                        modelo_usado = parte["modelo"]
                        id_base = id_registro if primer_modelo else None

                        def registrar_intento(db, modelo=modelo_usado, base=id_base):
                            """Registra el modelo solo cuando ya respondió bien."""
                            limites_service.registrar_intento_modelo(
                                db,
                                solicitante,
                                f"{proveedor_usado}:{modelo}",
                                id_registro_base=base,
                            )

                        _registrar_seguro(
                            "registrar el modelo usado", registrar_intento
                        )
                        primer_modelo = False
                elif tipo == "token":
                    texto.append(parte["texto"])
                    yield evento("token", {"texto": parte["texto"]})
                elif tipo == "herramienta":
                    herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
                    yield evento("herramienta", herramientas[-1])
                elif tipo == "uso":
                    entrada = int(parte.get("tokens_entrada", 0))
                    salida = int(parte.get("tokens_salida", 0))
                    tokens_entrada_total += entrada
                    tokens_salida_total += salida

                    def registrar_tokens(db, e=entrada, s=salida):
                        """Registra el consumo de tokens asociado a la consulta."""
                        limites_service.registrar_consumo_tokens(db, id_registro, e, s)

                    _registrar_seguro(
                        "registrar el consumo de tokens", registrar_tokens
                    )
                elif tipo == "fin":
                    respuesta = parte["respuesta"] or "".join(texto)
                    viajes_relacionados = parte.get("viajes_relacionados", [])
                    if not respuesta.strip():
                        raise GeminiError(502, "El asistente no devolvió una respuesta.")
                    respuesta_entregada = True
                    tokens_entrada = tokens_entrada_total
                    tokens_salida = tokens_salida_total
                    mensaje_id: int | None = None
                    if id_conversacion is not None:
                        mensaje_id = _guardar_respuesta_segura(
                            id_conversacion,
                            id_usuario,
                            respuesta,
                            {
                                "herramientas": herramientas,
                                "modelo": None if modo_basico_efectivo else modelo_usado,
                                "proveedor": proveedor_usado,
                                "origen": origen_efectivo,
                                "modo_basico": modo_basico_efectivo,
                            },
                            tokens_entrada,
                            tokens_salida,
                            None
                            if modo_basico_efectivo
                            else f"{proveedor_usado}:{modelo_usado}",
                            origen_efectivo,
                        )
                    cupo_actual = cupo

                    def consultar_cupo_actual(db):
                        nonlocal cupo_actual
                        cupo_actual = limites_service.consultar_cupo(db, solicitante)

                    _registrar_seguro(
                        "consultar el cupo actualizado", consultar_cupo_actual
                    )
                    if cupo_actual is not None:
                        cupo_actual["modo"] = (
                            "basico" if modo_basico_efectivo else "modelo"
                        )
                    yield evento(
                        "fin",
                        {
                            "mensaje_id": mensaje_id,
                            "texto": respuesta,
                            "origen": origen_efectivo,
                            "proveedor": proveedor_usado,
                            "modelo": modelo_usado,
                            "modo_basico": modo_basico_efectivo,
                            "motivo_modo_basico": motivo_modo_basico_efectivo,
                            "tokens_entrada": tokens_entrada,
                            "tokens_salida": tokens_salida,
                            "viajes_relacionados": viajes_relacionados,
                            "sugerencias_seguimiento": (
                                [
                                    "¿Qué horarios tienen esos viajes?",
                                    "¿Cuántas sillas quedan disponibles?",
                                ]
                                if viajes_relacionados
                                else [
                                    "¿Desde qué ciudad viajas?",
                                    "¿Qué otras rutas están disponibles?",
                                ]
                            ),
                            "cupo": cupo_actual,
                        },
                    )
                    return
        except GeminiError as exc:
            if not respuesta_entregada:
                _liberar_reserva_segura(id_registro)
            yield evento(
                "error",
                {"codigo": "ProveedorNoDisponible", "mensaje": exc.mensaje},
            )
        except TimeoutError:
            if not respuesta_entregada:
                _liberar_reserva_segura(id_registro)
            logger.warning("El asistente agotó el plazo total sin respuesta")
            yield evento(
                "error",
                {
                    "codigo": "TiempoAgotado",
                    "mensaje": (
                        "El asistente tardó demasiado en responder. "
                        "Intenta de nuevo en unos segundos."
                    ),
                },
            )
        except Exception:
            if not respuesta_entregada:
                _liberar_reserva_segura(id_registro)
            logger.exception(
                "Fallo inesperado durante el streaming del asistente"
            )
            yield evento(
                "error",
                {
                    "codigo": "ErrorInterno",
                    "mensaje": "No se pudo completar la respuesta del asistente.",
                },
            )

    return StreamingResponse(stream(), media_type="text/event-stream", headers=CABECERAS_SSE)


@router.get("/conversaciones", response_model=list[ConversacionOut])
def listar_conversaciones(
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Lista conversaciones propias, de más recientes a más antiguas, con paginación."""
    return servicio(db, user).listar(limit, offset)


@router.post("/conversaciones", response_model=ConversacionCreateOut, status_code=201)
def crear_conversacion(
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> dict:
    """Crea una conversacion del usuario autenticado."""
    return servicio(db, user).crear()


@router.get("/conversaciones/{id_conversacion}", response_model=list[MensajeOut])
def obtener_conversacion(
    id_conversacion: int,
    limite: int = Query(default=50, ge=1, le=200),
    antes_de: int | None = Query(default=None, ge=1),
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Recupera los mensajes de una conversacion propia, con paginacion por cursor."""
    return servicio(db, user).mensajes(id_conversacion, limite, antes_de)


@router.delete("/conversaciones/{id_conversacion}", status_code=204)
def eliminar_conversacion(
    id_conversacion: int,
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> Response:
    """Elimina una conversacion propia y devuelve HTTP 204."""
    servicio(db, user).eliminar(id_conversacion)
    return Response(status_code=204)


@router.delete("/conversaciones", status_code=204)
def eliminar_todas_conversaciones(
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> Response:
    """Elimina únicamente el historial del usuario autenticado."""
    servicio(db, user).eliminar_todas()
    return Response(status_code=204)
