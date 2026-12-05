"""Modelo persistente Bus de ViajaYa."""

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Identity,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Bus(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "bus"
    __table_args__ = (
        CheckConstraint("capacidad BETWEEN 1 AND 255"),
        CheckConstraint("estado IN ('DISPONIBLE','EN_SERVICIO','EN_MANTENIMIENTO')"),
    )

    id_bus: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    placa: Mapped[str] = mapped_column(CHAR(6), unique=True)
    modelo: Mapped[str] = mapped_column(String(30))
    capacidad: Mapped[int] = mapped_column(SmallInteger)
    estado: Mapped[str] = mapped_column(String(24), server_default="DISPONIBLE")
    imagen_public_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    imagen_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
