"""Asistente conversacional de ViajaYa: SSE, historial y herramientas de lectura."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.engine import Connection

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
from app.services.asistente.gemini_service import GeminiError, GeminiService
from app.services.asistente.rules_service import RulesService

router = APIRouter(prefix="/asistente", tags=["asistente"])

CABECERAS_SSE = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def evento(nombre: str, datos: dict) -> str:
    return "event: " + nombre + "\ndata: " + json.dumps(datos, ensure_ascii=False) + "\n\n"


def servicio(db: Connection, user: dict) -> ConversationService:
    return ConversationService(db, user["id_usuario"])


def _contexto_solicitante(
    request: Request,
    info: dict | None,
    db: Connection,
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


@router.get("/cupo", response_model=CupoOut)
def obtener_cupo(
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> dict:
    """Devuelve el cupo por hora, por día y el modo vigente sin consumir cuota."""
    solicitante, _, _ = _contexto_solicitante(request, info, db)
    return limites_service.consultar_cupo(db, solicitante)


@router.get("/admin/uso", response_model=UsoAdminOut)
def obtener_uso_admin(
    _admin: dict = Depends(administrador),
    db: Connection = Depends(conexion),
) -> dict:
    """Devuelve métricas agregadas del consumo diario del asistente para administradores."""
    return limites_service.obtener_resumen_admin(db)


@router.post("/consultas", response_model=ConsultaOut)
async def consultar_asistente(
    data: ChatRequest,
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> dict:
    """Ejecuta una consulta síncrona al asistente aplicando límites, modo y cupo."""
    solicitante, id_usuario, conversacion = _contexto_solicitante(request, info, db)
    id_registro, modo, cupo = limites_service.verificar_y_reservar(db, solicitante)

    if id_usuario is not None:
        id_conversacion, historial = conversacion.preparar(data.mensaje, data.conversacion_id)
    else:
        id_conversacion = None
        historial = [{"role": "user", "parts": [{"text": data.mensaje}]}]

    origen = "reglas" if modo == "basico" else "modelo"
    herramientas: list[dict] = []
    texto: list[str] = []

    if origen == "reglas":
        async for parte in RulesService().stream(data.mensaje, db, id_usuario):
            if parte["tipo"] == "token":
                texto.append(parte["texto"])
            elif parte["tipo"] == "herramienta":
                herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
            elif parte["tipo"] == "fin":
                respuesta = parte["respuesta"] or "".join(texto)
                break
        else:
            respuesta = "".join(texto)
    else:
        if not settings.gemini_api_key:
            raise HTTPException(503, "El asistente de IA no está configurado.")
        try:
            gemini = GeminiService()
            limites_service.registrar_intento_modelo(
                db, solicitante, settings.gemini_model, id_registro_base=id_registro
            )
            async for parte in gemini.stream(historial, db, id_usuario):
                if parte["tipo"] == "token":
                    texto.append(parte["texto"])
                elif parte["tipo"] == "herramienta":
                    herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
                elif parte["tipo"] == "fin":
                    respuesta = parte["respuesta"] or "".join(texto)
                    break
            else:
                respuesta = "".join(texto)
        except GeminiError as exc:
            raise HTTPException(exc.status_code, exc.mensaje) from exc

    mensaje_id: int | None = None
    if id_conversacion is not None:
        mensaje = conversacion.guardar_respuesta(
            id_conversacion,
            respuesta,
            {
                "herramientas": herramientas,
                "modelo": None if origen == "reglas" else settings.gemini_model,
                "origen": origen,
                "modo_basico": origen == "reglas",
            },
        )
        mensaje_id = mensaje["id_mensaje"]

    return {
        "conversacion_id": id_conversacion,
        "mensaje_id": mensaje_id,
        "respuesta": respuesta,
        "origen": origen,
        "modo": modo,
        "cupo": cupo,
    }


@router.post("/chat")
async def chat(
    data: ChatRequest,
    request: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> StreamingResponse:
    """Transmite la respuesta del modelo o del proveedor de reglas y persiste si hay sesión."""
    solicitante, id_usuario, conversacion = _contexto_solicitante(request, info, db)
    id_registro, modo, _cupo = limites_service.verificar_y_reservar(db, solicitante)

    if id_usuario is not None:
        id_conversacion: int | None
        id_conversacion, historial = conversacion.preparar(data.mensaje, data.conversacion_id)
    else:
        id_conversacion = None
        historial = [{"role": "user", "parts": [{"text": data.mensaje}]}]

    modo_basico = modo == "basico"
    origen = "reglas" if modo_basico else "modelo"
    if modo_basico:
        proveedor_stream = RulesService().stream(data.mensaje, db, id_usuario)
    else:
        if not settings.gemini_api_key:
            raise HTTPException(503, "El asistente de IA no está configurado.")
        try:
            gemini = GeminiService()
        except GeminiError as exc:
            raise HTTPException(exc.status_code, exc.mensaje) from exc
        limites_service.registrar_intento_modelo(
            db, solicitante, settings.gemini_model, id_registro_base=id_registro
        )
        proveedor_stream = gemini.stream(historial, db, id_usuario)

    async def stream() -> AsyncIterator[str]:
        texto: list[str] = []
        herramientas: list[dict] = []
        yield evento(
            "inicio",
            {
                "conversacion_id": id_conversacion,
                "origen": origen,
                "modo_basico": modo_basico,
            },
        )
        try:
            async for parte in proveedor_stream:
                tipo = parte["tipo"]
                if tipo == "token":
                    texto.append(parte["texto"])
                    yield evento("token", {"texto": parte["texto"]})
                elif tipo == "herramienta":
                    herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
                    yield evento("herramienta", herramientas[-1])
                elif tipo == "fin":
                    respuesta = parte["respuesta"] or "".join(texto)
                    mensaje_id: int | None = None
                    if id_conversacion is not None:
                        mensaje = conversacion.guardar_respuesta(
                            id_conversacion,
                            respuesta,
                            {
                                "herramientas": herramientas,
                                "modelo": None if modo_basico else settings.gemini_model,
                                "origen": origen,
                                "modo_basico": modo_basico,
                            },
                        )
                        mensaje_id = mensaje["id_mensaje"]
                    yield evento(
                        "fin",
                        {
                            "mensaje_id": mensaje_id,
                            "texto": respuesta,
                            "origen": origen,
                            "modo_basico": modo_basico,
                        },
                    )
        except GeminiError as exc:
            yield evento(
                "error",
                {"codigo": "ProveedorNoDisponible", "mensaje": exc.mensaje},
            )

    return StreamingResponse(stream(), media_type="text/event-stream", headers=CABECERAS_SSE)


@router.get("/conversaciones", response_model=list[ConversacionOut])
def listar_conversaciones(
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    return servicio(db, user).listar()


@router.post("/conversaciones", response_model=ConversacionCreateOut, status_code=201)
def crear_conversacion(
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> dict:
    return servicio(db, user).crear()


@router.get("/conversaciones/{id_conversacion}", response_model=list[MensajeOut])
def obtener_conversacion(
    id_conversacion: int,
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> list[dict]:
    conversacion = servicio(db, user)
    conversacion.obtener(id_conversacion)
    return conversacion.mensajes(id_conversacion)


@router.delete("/conversaciones/{id_conversacion}", status_code=204)
def eliminar_conversacion(
    id_conversacion: int,
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> None:
    servicio(db, user).eliminar(id_conversacion)
