"""Modelo persistente UsoAsistente de ViajaYa.

Autor: Suley.
Tarea: Control diario de tokens del asistente.
"""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, Identity, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class UsoAsistente(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "uso_asistente"
    __table_args__ = (
        CheckConstraint("tipo IN ('PUBLICO','REGISTRADO')"),
        Index("ix_asistente", "clave", "fecha_hora"),
        Index("ix_uso_asistente_tipo_fecha", "tipo", "fecha_hora"),
        Index("ix_uso_asistente_tokens_fecha", "fecha_hora", "tipo"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    clave: Mapped[str] = mapped_column(String(100))
    tipo: Mapped[str] = mapped_column(String(12))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
    uso_modelo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    modelo: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rechazada: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    tokens_entrada: Mapped[int] = mapped_column(BigInteger, default=0, server_default=text("0"))
    tokens_salida: Mapped[int] = mapped_column(BigInteger, default=0, server_default=text("0"))
