"""Esquemas de transferencia para Ruta."""

from decimal import Decimal

from pydantic import BaseModel


class RutaOut(BaseModel):
    """Informacion de una ruta y sus referencias opcionales de imagen."""
    id_ruta: int
    origen: str
    destino: str
    distancia_km: int
    duracion_estimada_min: int
    precio_base: Decimal
    estado: str
    imagen_public_id: str | None = None
    imagen_url: str | None = None
