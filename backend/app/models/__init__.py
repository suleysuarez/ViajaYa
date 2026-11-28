"""
Módulo: __init__
Autor: [pendiente]
Descripción: Importa todas las entidades para el registro del modelo de Alembic.
Modificado por:
"""
from app.models.acceso import (
    Usuario
)

from app.models.programacion import (
    Ruta,
    Viaje,
    Bus,
    Conductor,
    Silla
)

from app.models.venta import (
    Compra,
    Tiquete,
    ReservaSilla,
    Pago,
    Cancelacion
)
