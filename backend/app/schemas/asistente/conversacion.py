"""Respuestas de conversaciones y mensajes del asistente.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class ConversacionOut(BaseModel):
    """Resumen de una conversacion y sus fechas de actividad."""
    id_conversacion: int
    titulo: str | None
    creado_en: datetime
    actualizado_en: datetime


class ConversacionCreateOut(BaseModel):
    """Respuesta devuelta al crear una conversacion."""
    id_conversacion: int
    titulo: str | None
    creado_en: datetime
    actualizado_en: datetime


class MensajeOut(BaseModel):
    """Mensaje del asistente con metadatos y consumo de tokens."""
    id_mensaje: int
    rol: str
    contenido: str
    creado_en: datetime
    metadatos: dict
    tokens_entrada: int = Field(default=0, ge=0)
    tokens_salida: int = Field(default=0, ge=0)
    modelo: str | None = None
    origen: str | None = None
