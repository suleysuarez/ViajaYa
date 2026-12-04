"""
Módulo: tiempo
Autor: [pendiente]
Descripción: Reloj centralizado en hora de Colombia (America/Bogota), sustituible en pruebas.
Modificado por:
"""

from datetime import datetime
from zoneinfo import ZoneInfo

ZONA_BOGOTA = ZoneInfo("America/Bogota")


def ahora() -> datetime:
    """Devuelve la fecha y hora actual en America/Bogota (sin tzinfo, acorde a PostgreSQL)."""
    return datetime.now(ZONA_BOGOTA).replace(tzinfo=None)
