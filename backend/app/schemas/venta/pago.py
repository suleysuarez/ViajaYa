"""Esquemas de entrada y salida para pagos."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class Pago(BaseModel):
    """Solicitud de pago mediante TARJETA, PSE o NEQUI."""
    metodo: Literal["TARJETA", "PSE", "NEQUI"]


class PagoOut(BaseModel):
    """Resultado del pago con referencia, estado y monto reembolsado."""
    id_pago: int
    id_compra: int
    metodo: str
    monto: Decimal
    fecha: datetime
    referencia_pasarela: str
    estado: str
    reembolsado: Decimal
    simulado: bool = False
