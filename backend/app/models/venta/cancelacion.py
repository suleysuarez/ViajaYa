"""Modelo persistente Cancelacion de ViajaYa."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    Numeric,
    SmallInteger,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Cancelacion(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "cancelacion"
    __table_args__ = (CheckConstraint("porcentaje_reembolso IN (0,50,90)"),)

    id_cancelacion: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_tiquete: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tiquete.id_tiquete"), unique=True
    )
    fecha_cancelacion: Mapped[datetime] = mapped_column(DateTime)
    horas_anticipacion: Mapped[int] = mapped_column(Integer)
    porcentaje_reembolso: Mapped[int] = mapped_column(SmallInteger)
    monto_reembolso: Mapped[Decimal] = mapped_column(Numeric(10, 2))
