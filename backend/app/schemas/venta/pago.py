"""Esquemas de entrada y salida para pagos."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class Pago(BaseModel):
    metodo: Literal["TARJETA", "PSE"]
    resultado_simulado: Literal["APROBADO", "RECHAZADO", "PENDIENTE"]


class Resolucion(BaseModel):
    resultado_simulado: Literal["APROBADO", "RECHAZADO"]


class PagoOut(BaseModel):
    id_pago: int
    id_compra: int
    metodo: str
    monto: Decimal
    fecha: datetime
    referencia_pasarela: str
    estado: str
    reembolsado: Decimal
    simulado: bool = False
