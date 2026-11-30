"""Entidades del área asistente."""

from app.models.asistente.conversacion import ConversacionAsistente as ConversacionAsistente
from app.models.asistente.mensaje import MensajeAsistente as MensajeAsistente
from app.models.asistente.uso_asistente import UsoAsistente as UsoAsistente

__all__ = ["ConversacionAsistente", "MensajeAsistente", "UsoAsistente"]
