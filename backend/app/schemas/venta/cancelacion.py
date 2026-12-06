"""Esquemas de salida para cancelaciones y reembolsos."""

from decimal import Decimal

from pydantic import BaseModel


class ReembolsoEstimadoOut(BaseModel):
    """Monto y porcentaje estimados del reembolso."""
    monto_reembolso: Decimal
    porcentaje_reembolso: int
