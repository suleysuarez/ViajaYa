"""Modelo persistente Ruta de ViajaYa."""

from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Identity,
    Index,
    Numeric,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Ruta(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "ruta"
    __table_args__ = (
        CheckConstraint("destino <> origen"),
        CheckConstraint("distancia_km > 0"),
        CheckConstraint("duracion_estimada_min > 0"),
        CheckConstraint("precio_base >= 0"),
        CheckConstraint("estado IN ('ACTIVA','INACTIVA')"),
        Index("ix_ruta_busqueda", "origen", "destino"),
    )

    id_ruta: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    origen: Mapped[str] = mapped_column(String(50))
    destino: Mapped[str] = mapped_column(String(50))
    distancia_km: Mapped[int] = mapped_column(SmallInteger)
    duracion_estimada_min: Mapped[int] = mapped_column(SmallInteger)
    precio_base: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    estado: Mapped[str] = mapped_column(String(20), server_default="ACTIVA")
    imagen_public_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    imagen_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
