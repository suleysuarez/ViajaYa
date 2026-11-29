"""Modelo persistente Conductor de ViajaYa."""

from sqlalchemy import (
    CheckConstraint,
    Identity,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Conductor(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "conductor"
    __table_args__ = (
        CheckConstraint("estado IN ('ACTIVO','INACTIVO')"),
    )

    id_conductor: Mapped[int] = mapped_column(SmallInteger, Identity(), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    documento: Mapped[str] = mapped_column(String(15), unique=True)
    licencia: Mapped[str] = mapped_column(String(20))
    estado: Mapped[str] = mapped_column(String(20), server_default="ACTIVO")
