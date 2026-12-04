"""Modelo persistente Viaje de ViajaYa."""

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Time,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Viaje(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "viaje"
    __table_args__ = (
        CheckConstraint("fecha_llegada_estimada > fecha_salida + hora_salida"),
        CheckConstraint("precio >= 0"),
        CheckConstraint("estado IN ('PROGRAMADO','EN_CURSO','FINALIZADO','CANCELADO')"),
        Index("ix_viaje_fecha", "fecha_salida", "id_ruta"),
        Index("ix_viaje_ruta", "id_ruta"),
    )

    id_viaje: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    id_ruta: Mapped[int] = mapped_column(SmallInteger, ForeignKey("ruta.id_ruta"))
    id_bus: Mapped[int] = mapped_column(SmallInteger, ForeignKey("bus.id_bus"))
    id_conductor: Mapped[int] = mapped_column(SmallInteger, ForeignKey("conductor.id_conductor"))
    fecha_salida: Mapped[date] = mapped_column(Date)
    hora_salida: Mapped[time] = mapped_column(Time)
    fecha_llegada_estimada: Mapped[datetime] = mapped_column(DateTime)
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    estado: Mapped[str] = mapped_column(String(20), server_default="PROGRAMADO")
