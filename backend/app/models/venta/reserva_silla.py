"""Modelo persistente ReservaSilla de ViajaYa."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ReservaSilla(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "reserva_silla"
    __table_args__ = (
        CheckConstraint("fecha_expiracion > fecha_inicio"),
        CheckConstraint("estado IN ('ACTIVA','CONFIRMADA','LIBERADA')"),
        Index(
            "uq_reserva_activa",
            "id_viaje",
            "id_silla",
            unique=True,
            postgresql_where=text("estado = 'ACTIVA'"),
        ),
        Index(
            "ix_reserva_vence",
            "fecha_expiracion",
            postgresql_where=text("estado = 'ACTIVA'"),
        ),
        Index("ix_reserva_compra", "id_compra"),
        Index("ix_reserva_silla", "id_silla"),
    )

    id_reserva: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    id_viaje: Mapped[int] = mapped_column(Integer, ForeignKey("viaje.id_viaje"))
    id_silla: Mapped[int] = mapped_column(Integer, ForeignKey("silla.id_silla"))
    id_compra: Mapped[int] = mapped_column(BigInteger, ForeignKey("compra.id_compra"))
    fecha_inicio: Mapped[datetime] = mapped_column(DateTime)
    fecha_expiracion: Mapped[datetime] = mapped_column(DateTime)
    estado: Mapped[str] = mapped_column(String(20), server_default="ACTIVA")
