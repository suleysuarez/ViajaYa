"""Conversación persistente entre un usuario y el asistente."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ConversacionAsistente(Base):
    """Cada conversación pertenece exclusivamente al usuario autenticado."""

    __tablename__ = "conversacion_asistente"
    __table_args__ = (Index("ix_conversacion_usuario", "id_usuario", "actualizado_en"),)

    id_conversacion: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("usuario.id_usuario"))
    titulo: Mapped[str | None] = mapped_column(String(120), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime)
