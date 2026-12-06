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
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Pago(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "pago"
    __table_args__ = (
        CheckConstraint("metodo IN ('TARJETA','PSE','NEQUI')", name="ck_pago_metodo"),
        CheckConstraint("monto > 0"),
        CheckConstraint("estado IN ('PENDIENTE','APROBADO','RECHAZADO')"),
        CheckConstraint(
            "reembolsado >= 0 AND reembolsado <= monto", name="ck_pago_reembolso_rango"
        ),
        Index("ix_pago_compra", "id_compra"),
        Index(
            "uq_pago_aprobado",
            "id_compra",
            unique=True,
            postgresql_where=text("estado = 'APROBADO'"),
        ),
        Index(
            "uq_pago_idempotencia",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id_pago: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_compra: Mapped[int] = mapped_column(BigInteger, ForeignKey("compra.id_compra"))
    metodo: Mapped[str] = mapped_column(String(12))
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    fecha: Mapped[datetime] = mapped_column(DateTime)
    referencia_pasarela: Mapped[str] = mapped_column(String(50))
    entidad: Mapped[str | None] = mapped_column(String(32), nullable=True)
    estado: Mapped[str] = mapped_column(String(16), server_default="PENDIENTE")
    reembolsado: Mapped[Decimal] = mapped_column(Numeric(12, 2), server_default="0")
    idempotency_key: Mapped[str | None] = mapped_column(String(64))
