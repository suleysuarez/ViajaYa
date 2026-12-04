"""Modelo persistente Usuario de ViajaYa."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    DateTime,
    Identity,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Usuario(Base):
    """La base aplica las restricciones estructurales. Los servicios validan las operaciones."""

    __tablename__ = "usuario"

    id_usuario: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    clerk_user_id: Mapped[str] = mapped_column(String(255), unique=True)
    nombre: Mapped[str] = mapped_column(String(50))
    apellido: Mapped[str] = mapped_column(String(50))
    tipo_documento: Mapped[str | None] = mapped_column(CHAR(2))
    num_documento: Mapped[str | None] = mapped_column(String(15), unique=True)
    correo: Mapped[str] = mapped_column(String(100), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(15))
    rol: Mapped[str] = mapped_column(String(20), server_default="CLIENTE")
    fecha_registro: Mapped[datetime] = mapped_column(DateTime)
    puntos_acumulados: Mapped[int] = mapped_column(Integer, server_default="0")

    __table_args__ = (
        CheckConstraint("tipo_documento IN ('CC','TI','CE','PA')"),
        CheckConstraint("rol IN ('CLIENTE','ADMINISTRADOR')"),
        CheckConstraint("puntos_acumulados >= 0"),
        Index(
            "uq_usuario_correo_normalizado",
            text("lower(TRIM(BOTH FROM correo))"),
            unique=True,
        ),
    )
