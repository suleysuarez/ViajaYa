"""Esquemas de transferencia para Usuario."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Perfil(BaseModel):
    """Campos editables del perfil del usuario autenticado."""
    telefono: str | None = Field(None, max_length=15)
    num_documento: str | None = Field(None, max_length=15)
    tipo_documento: Literal["CC", "TI", "CE", "PA"] | None = None


class UsuarioOut(BaseModel):
    """Representacion del perfil local y rol del usuario."""
    id_usuario: int
    clerk_user_id: str
    nombre: str = ""
    apellido: str = ""
    tipo_documento: str | None = None
    num_documento: str | None = None
    correo: str = ""
    telefono: str | None = None
    rol: str = "CLIENTE"
    fecha_registro: datetime | None = None
    puntos_acumulados: int = 0
