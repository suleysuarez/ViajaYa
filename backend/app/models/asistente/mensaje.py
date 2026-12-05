"""Mensajes que componen el historial de una conversación.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MensajeAsistente(Base):
    """Solo se almacenan mensajes del usuario y respuestas del asistente."""

    __tablename__ = "mensaje_asistente"
    __table_args__ = (
        CheckConstraint("rol IN ('USUARIO','ASISTENTE')"),
        Index("ix_mensaje_conversacion", "id_conversacion", "id_mensaje"),
    )

    id_mensaje: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_conversacion: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("conversacion_asistente.id_conversacion", ondelete="CASCADE"),
    )
    rol: Mapped[str] = mapped_column(Text)
    contenido: Mapped[str] = mapped_column(Text)
    creado_en: Mapped[datetime] = mapped_column(DateTime)
    metadatos: Mapped[dict] = mapped_column(JSONB, default=dict)
    tokens_entrada: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default=text("0")
    )
    tokens_salida: Mapped[int] = mapped_column(
        BigInteger, default=0, server_default=text("0")
    )
    modelo: Mapped[str | None] = mapped_column(String(64), nullable=True)
    origen: Mapped[str | None] = mapped_column(String(16), nullable=True)
