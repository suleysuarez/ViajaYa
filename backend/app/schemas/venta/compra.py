"""Esquemas de salida para compras."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class CompraOut(BaseModel):
    """Resumen de una compra con total, puntos y estado."""
    id_compra: int
    id_usuario: int
    fecha_compra: datetime
    total: Decimal
    puntos_ganados: int
    estado: str


class CompraDetalleOut(CompraOut):
    """Detalle de compra con tiquetes, reservas, pagos y expiracion."""
    tiquetes: list[dict]
    reservas: list[dict]
    pagos: list[dict]
    fecha_expiracion: datetime
