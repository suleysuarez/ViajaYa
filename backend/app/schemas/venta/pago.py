"""Esquemas de entrada y salida para pagos."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class Pago(BaseModel):
    """Solicitud de pago mediante TARJETA, PSE o NEQUI."""
    metodo: Literal["TARJETA", "PSE", "NEQUI"]
    entidad: Literal[
        "BANCOLOMBIA", "DAVIVIENDA", "BANCO_BOGOTA", "BBVA",
        "BANCO_CAJA_SOCIAL", "BANCO_POPULAR", "BANCO_OCCIDENTE",
        "SCOTIABANK_COLPATRIA", "BANCO_AGRARIO", "BANCO_AV_VILLAS", "NU",
    ] | None = None


class PagoOut(BaseModel):
    """Resultado del pago con referencia, estado y monto reembolsado."""
    id_pago: int
    id_compra: int
    metodo: str
    entidad: str | None = None
    monto: Decimal
    fecha: datetime
    referencia_pasarela: str
    estado: str
    reembolsado: Decimal
    simulado: bool = False
