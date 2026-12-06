"""Esquemas de salida para tiquetes."""

from decimal import Decimal

from pydantic import BaseModel


class TiqueteOut(BaseModel):
    """Informacion del tiquete, pasajero, tarifa y estado."""
    id_tiquete: int
    id_compra: int
    id_viaje: int
    id_silla: int
    nombre_pasajero: str
    documento_pasajero: str
    valor: Decimal
    estado: str
    codigo: str
    clase_pasaje: str | None = None
    recargo_aplicado: Decimal | None = None
