"""Modelo persistente UsoAsistente de ViajaYa."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Identity,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class UsoAsistente(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "uso_asistente"
    __table_args__ = (
        CheckConstraint("tipo IN ('PUBLICO','REGISTRADO')"),
        Index("ix_asistente", "clave", "fecha_hora"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    clave: Mapped[str] = mapped_column(String(100))
    tipo: Mapped[str] = mapped_column(String(12))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
