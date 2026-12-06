"""Esquemas de entrada para reservar sillas."""

from pydantic import BaseModel, ConfigDict, Field


class Pasajero(BaseModel):
    """Datos del pasajero y silla seleccionada para la reserva."""
    model_config = ConfigDict(str_strip_whitespace=True)
    id_silla: int
    nombre: str = Field(min_length=1, max_length=100)
    documento: str = Field(
        min_length=1,
        max_length=10,
        pattern=r"^[0-9]{1,10}$",
    )


class Reserva(BaseModel):
    """Solicitud de reserva de uno a cinco pasajeros para un viaje."""
    id_viaje: int
    pasajeros: list[Pasajero] = Field(min_length=1, max_length=5)