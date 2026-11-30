"""Respuestas de conversaciones y mensajes del asistente."""

from datetime import datetime

from pydantic import BaseModel


class ConversacionOut(BaseModel):
    id_conversacion: int
    titulo: str | None
    creado_en: datetime
    actualizado_en: datetime


class ConversacionCreateOut(BaseModel):
    id_conversacion: int
    titulo: str | None
    creado_en: datetime
    actualizado_en: datetime


class MensajeOut(BaseModel):
    id_mensaje: int
    rol: str
    contenido: str
    creado_en: datetime
    metadatos: dict
