"""Modelo persistente Tiquete de ViajaYa."""

from decimal import Decimal

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Tiquete(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "tiquete"
    __table_args__ = (
        CheckConstraint("valor >= 0"),
        CheckConstraint("estado IN ('PENDIENTE','ACTIVO','CANCELADO','ANULADO')"),
        Index(
            "uq_tiquete_activo",
            "id_viaje",
            "id_silla",
            unique=True,
            postgresql_where=text("estado = 'ACTIVO'"),
        ),
        Index("ix_tiquete_compra", "id_compra"),
        Index("ix_tiquete_silla", "id_silla"),
    )

    id_tiquete: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_compra: Mapped[int] = mapped_column(BigInteger, ForeignKey("compra.id_compra"))
    id_viaje: Mapped[int] = mapped_column(Integer, ForeignKey("viaje.id_viaje"))
    id_silla: Mapped[int] = mapped_column(Integer, ForeignKey("silla.id_silla"))
    nombre_pasajero: Mapped[str] = mapped_column(String(100))
    documento_pasajero: Mapped[str] = mapped_column(String(15))
    valor: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    estado: Mapped[str] = mapped_column(String(20), server_default="PENDIENTE")
    codigo: Mapped[str] = mapped_column(CHAR(10), unique=True)
    clase_pasaje: Mapped[str | None] = mapped_column(String(10))
    recargo_aplicado: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
