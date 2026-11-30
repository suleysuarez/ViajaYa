"""Asistente conversacional de ViajaYa: SSE, historial y herramientas de lectura."""

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.engine import Connection

from app.core.clerk import required_claims, usuario
from app.core.config import settings
from app.routers.programacion.viajes import conexion
from app.schemas.asistente import ChatRequest, ConversacionCreateOut, ConversacionOut, MensajeOut
from app.services.asistente.conversation_service import ConversationService
from app.services.asistente.gemini_service import GeminiError, GeminiService

router = APIRouter(prefix="/asistente", tags=["asistente"])

LIMITE_REGISTRADO = 30

CABECERAS_SSE = {
    "Cache-Control": "no-cache, no-transform",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def evento(nombre: str, datos: dict) -> str:
    return "event: " + nombre + "\ndata: " + json.dumps(datos, ensure_ascii=False) + "\n\n"


def servicio(db: Connection, user: dict) -> ConversationService:
    return ConversationService(db, user["id_usuario"])


@router.post("/chat")
async def chat(
    data: ChatRequest,
    request: Request,
    info: dict = Depends(required_claims),
    user: dict = Depends(usuario),
    db: Connection = Depends(conexion),
) -> StreamingResponse:
    """Transmite la respuesta de Gemini y persiste el intercambio al finalizar."""
    if not settings.gemini_api_key:
        raise HTTPException(503, "El asistente de IA no está configurado.")

    conversacion = servicio(db, user)
    conversacion.verificar_cupo(info["sub"], LIMITE_REGISTRADO)
    id_conversacion, historial = conversacion.preparar(data.mensaje, data.conversacion_id)

    try:
        gemini = GeminiService()
    except GeminiError as exc:
        raise HTTPException(exc.status_code, exc.mensaje) from exc

    async def stream() -> AsyncIterator[str]:
        texto: list[str] = []
        herramientas: list[dict] = []
        yield evento("inicio", {"conversacion_id": id_conversacion})
        try:
            async for parte in gemini.stream(historial, db, user["id_usuario"]):
                if await request.is_disconnected():
                    return
                tipo = parte["tipo"]
                if tipo == "token":
                    texto.append(parte["texto"])
                    yield evento("token", {"texto": parte["texto"]})
                elif tipo == "herramienta":
                    herramientas.append({"nombre": parte["nombre"], "estado": parte["estado"]})
                    yield evento("herramienta", herramientas[-1])
                elif tipo == "fin":
                    respuesta = parte["respuesta"] or "".join(texto)
                    mensaje = conversacion.guardar_respuesta(
                        id_conversacion,
                        respuesta,
                        {"herramientas": herramientas, "modelo": settings.gemini_model},
                    )
                    yield evento(
                        "fin",
                        {"mensaje_id": mensaje["id_mensaje"], "texto": respuesta},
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
