"""Solicitudes del chat del asistente.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MensajeEfimero(BaseModel):
    """Mensaje previo efímero aceptado solo para contexto de visitantes."""

    role: Literal["user", "model"]
    texto: str = Field(min_length=1, max_length=500)


class ChatRequest(BaseModel):
    """Los registrados cargan el historial desde servidor.

    Los visitantes pueden aportar contexto corto.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    mensaje: str = Field(min_length=1, max_length=500)
    conversacion_id: int | None = None
    historial: list[MensajeEfimero] = Field(default_factory=list, max_length=6)
