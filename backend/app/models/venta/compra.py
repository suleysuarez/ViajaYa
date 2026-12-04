"""Modelo persistente Compra de ViajaYa."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Compra(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "compra"
    __table_args__ = (
        CheckConstraint("total >= 0"),
        CheckConstraint("estado IN ('PENDIENTE','PAGADA','EXPIRADA','RECHAZADA')"),
        Index("ix_compra_usuario", "id_usuario"),
    )

    id_compra: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_usuario: Mapped[int] = mapped_column(Integer, ForeignKey("usuario.id_usuario"))
    fecha_compra: Mapped[datetime] = mapped_column(DateTime)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    puntos_ganados: Mapped[int] = mapped_column(Integer, server_default="0")
    estado: Mapped[str] = mapped_column(String(20), server_default="PENDIENTE")
