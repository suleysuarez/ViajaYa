"""Esquemas de salida para compras."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class CompraOut(BaseModel):
    id_compra: int
    id_usuario: int
    fecha_compra: datetime
    total: Decimal
    puntos_ganados: int
    estado: str


class CompraDetalleOut(CompraOut):
    tiquetes: list[dict]
    reservas: list[dict]
    pagos: list[dict]
    fecha_expiracion: datetime
