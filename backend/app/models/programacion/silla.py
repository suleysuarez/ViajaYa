"""Modelo persistente Silla de ViajaYa."""

from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Silla(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "silla"
    __table_args__ = (
        CheckConstraint("numero_silla > 0"),
        CheckConstraint("categoria IN ('ESTANDAR','PREFERENCIAL')"),
        CheckConstraint("recargo >= 0"),
        UniqueConstraint("id_bus", "numero_silla"),
    )

    id_silla: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    id_bus: Mapped[int] = mapped_column(SmallInteger, ForeignKey("bus.id_bus"))
    numero_silla: Mapped[int] = mapped_column(SmallInteger)
    categoria: Mapped[str] = mapped_column(String(20), server_default="ESTANDAR")
    recargo: Mapped[Decimal] = mapped_column(Numeric(10, 2), server_default="0")
