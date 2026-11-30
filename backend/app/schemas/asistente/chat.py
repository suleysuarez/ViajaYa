"""Solicitudes del chat del asistente."""

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    """El historial siempre se obtiene del backend; el cliente solo envía el mensaje."""

    model_config = ConfigDict(str_strip_whitespace=True)

    mensaje: str = Field(min_length=1, max_length=1000)
    conversacion_id: int | None = None
