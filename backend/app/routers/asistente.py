"""Asistente de ViajaYa: consultas, privacidad, tokens e historial.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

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
    id_conversacion, historial = _historial_modelo(data, id_usuario, conversacion)

    tokens_entrada = tokens_salida = 0
    if modo == "modelo":
        estimacion = _estimar_entrada(historial, id_usuario is not None)
        modo = limites_service.verificar_presupuesto_tokens(
            db, solicitante, estimacion
        )

    origen = "reglas" if modo == "basico" else "modelo"
    herramientas: list[dict] = []
    texto: list[str] = []
    respuesta = ""
    proveedor_usado: str | None = None
    modelo_usado: str | None = None

    if origen == "reglas":
        async for parte in RulesService().stream(data.mensaje, db, id_usuario):
            if parte["tipo"] == "token":
                texto.append(parte["texto"])
            elif parte["tipo"] == "herramienta":
                herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
            elif parte["tipo"] == "fin":
                respuesta = parte["respuesta"] or "".join(texto)
                break
        if not respuesta:
            respuesta = "".join(texto)
    else:
        manager = ProviderManager(settings, gemini_service_factory=_crear_gemini_para_manager)
        primer_intento = True
        try:
            async for parte in manager.stream(historial, db, id_usuario):
                if parte["tipo"] == "intento":
                    limites_service.registrar_intento_modelo(
                        db, solicitante, f'{parte["proveedor"]}:{parte["modelo"]}',
                        id_registro_base=id_registro if primer_intento else None,
                    )
                    primer_intento = False
                elif parte["tipo"] == "proveedor":
                    proveedor_usado = parte["proveedor"]
                    modelo_usado = parte["modelo"]
                elif parte["tipo"] == "token":
                    texto.append(parte["texto"])
                elif parte["tipo"] == "herramienta":
                    herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
                elif parte["tipo"] == "uso":
                    tokens_entrada += int(parte.get("tokens_entrada", 0))
                    tokens_salida += int(parte.get("tokens_salida", 0))
                    limites_service.registrar_consumo_tokens(
                        db, id_registro, parte.get("tokens_entrada", 0),
                        parte.get("tokens_salida", 0)
                    )
                elif parte["tipo"] == "fin":
                    respuesta = parte["respuesta"] or "".join(texto)
        except GeminiError as exc:
            raise HTTPException(exc.status_code, exc.mensaje) from exc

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

    cupo["modo"] = modo
    cupo["tokens"] = limites_service.consultar_tokens(db, solicitante)
    return {
        "conversacion_id": id_conversacion,
        "mensaje_id": mensaje_id,
        "respuesta": respuesta,
        "origen": origen,
        "modo": modo,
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
    id_registro, modo, _cupo = limites_service.verificar_y_reservar(db, solicitante)
    id_conversacion, historial = _historial_modelo(data, id_usuario, conversacion)

    if modo == "modelo":
        estimacion = _estimar_entrada(historial, id_usuario is not None)
        modo = limites_service.verificar_presupuesto_tokens(db, solicitante, estimacion)

    modo_basico = modo == "basico"
    if not modo_basico and not settings.gemini_api_key and not settings.groq_api_key:
        raise HTTPException(
            status_code=503,
            detail="El asistente no tiene proveedores de IA configurados.",
        )
    origen = "reglas" if modo_basico else "modelo"
    # El generador se ejecuta después de que FastAPI cerró ``db``. Se entrega
    # una fábrica de sesiones para que cada herramienta abra la suya.
    db_proveedor = SesionBajoDemanda(sesion_stream)
    if modo_basico:
        proveedor_stream = RulesService().stream(data.mensaje, db_proveedor, id_usuario)
    else:
        proveedor_stream = ProviderManager(
            settings, gemini_service_factory=_crear_gemini_para_manager
        ).stream(historial, db_proveedor, id_usuario)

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
        primer_intento = True
        yield evento(
            "inicio",
            {
                "conversacion_id": id_conversacion,
                "origen": origen,
                "modo_basico": modo_basico,
                "aviso_privacidad": AVISO_PRIVACIDAD,
            },
        )
        try:
            async for parte in proveedor_stream:
                tipo = parte["tipo"]
                if tipo == "intento":
                    modelo_intento = f'{parte["proveedor"]}:{parte["modelo"]}'
                    id_base = id_registro if primer_intento else None

                    def registrar_intento(db, modelo=modelo_intento, base=id_base):
                        """Registra el intento de ejecucion del proveedor."""
                        limites_service.registrar_intento_modelo(
                            db, solicitante, modelo, id_registro_base=base
                        )

                    _registrar_seguro(
                        "registrar el intento del modelo", registrar_intento
                    )
                    primer_intento = False
                elif tipo == "proveedor":
                    proveedor_usado = parte["proveedor"]
                    modelo_usado = parte["modelo"]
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
                                "modelo": None if modo_basico else modelo_usado,
                                "proveedor": proveedor_usado,
                                "origen": origen,
                                "modo_basico": modo_basico,
                            },
                            tokens_entrada,
                            tokens_salida,
                            None if modo_basico else f"{proveedor_usado}:{modelo_usado}",
                            origen,
                        )
                    yield evento(
                        "fin",
                        {
                            "mensaje_id": mensaje_id,
                            "texto": respuesta,
                            "origen": origen,
                            "proveedor": proveedor_usado,
                            "modelo": modelo_usado,
                            "modo_basico": modo_basico,
                            "tokens_entrada": tokens_entrada,
                            "tokens_salida": tokens_salida,
                        },
                    )
        except GeminiError as exc:
            yield evento(
                "error",
                {"codigo": "ProveedorNoDisponible", "mensaje": exc.mensaje},
            )
        except Exception:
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
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Recupera los mensajes de una conversacion propia."""
    return servicio(db, user).mensajes(id_conversacion)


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
