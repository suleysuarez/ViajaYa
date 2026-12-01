"""Esquemas de transferencia para Ruta."""

from decimal import Decimal

from pydantic import BaseModel


class RutaOut(BaseModel):
    id_ruta: int
    origen: str
    destino: str
    distancia_km: int
    duracion_estimada_min: int
    precio_base: Decimal
    estado: str
