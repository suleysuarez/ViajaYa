"""Esquemas de transferencia para Silla."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class SillaMapaOut(BaseModel):
    """Silla del viaje con categoria, recargo y disponibilidad."""
    id_silla: int
    numero_silla: int
    categoria: str
    recargo: Decimal
    estado: Literal["OCUPADA", "RESERVADA", "LIBRE"]
