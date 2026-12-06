"""Esquemas de transferencia para Viaje."""

from datetime import date, datetime, time
from decimal import Decimal

from pydantic import BaseModel


class ViajeOut(BaseModel):
    """Informacion de una salida, tarifa, disponibilidad y vehiculo asignado."""
    id_viaje: int
    origen: str
    destino: str
    fecha_salida: date
    hora_salida: time
    salida: datetime
    fecha_llegada_estimada: datetime
    precio: Decimal
    placa: str
    capacidad: int
    estado: str
    sillas_disponibles: int
    bus_imagen_public_id: str | None = None
    bus_imagen_url: str | None = None
