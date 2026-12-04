"""Modelo persistente Pago de ViajaYa."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Pago(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "pago"
    __table_args__ = (
        CheckConstraint("metodo IN ('TARJETA','PSE')"),
        CheckConstraint("monto > 0"),
        CheckConstraint("estado IN ('PENDIENTE','APROBADO','RECHAZADO')"),
        Index("ix_pago_compra", "id_compra"),
    )

    id_pago: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_compra: Mapped[int] = mapped_column(BigInteger, ForeignKey("compra.id_compra"))
    metodo: Mapped[str] = mapped_column(String(12))
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    fecha: Mapped[datetime] = mapped_column(DateTime)
    referencia_pasarela: Mapped[str] = mapped_column(String(50))
    estado: Mapped[str] = mapped_column(String(16), server_default="PENDIENTE")
    reembolsado: Mapped[Decimal] = mapped_column(Numeric(12, 2), server_default="0")
