"""Registra las entidades para SQLAlchemy y Alembic."""

from app.models.acceso.usuario import Usuario as Usuario
from app.models.asistente.conversacion import ConversacionAsistente as ConversacionAsistente
from app.models.asistente.mensaje import MensajeAsistente as MensajeAsistente
from app.models.asistente.uso_asistente import UsoAsistente as UsoAsistente
from app.models.base import Base as Base
from app.models.programacion.bus import Bus as Bus
from app.models.programacion.conductor import Conductor as Conductor
from app.models.programacion.ruta import Ruta as Ruta
from app.models.programacion.silla import Silla as Silla
from app.models.programacion.viaje import Viaje as Viaje
from app.models.venta.cancelacion import Cancelacion as Cancelacion
from app.models.venta.compra import Compra as Compra
from app.models.venta.pago import Pago as Pago
from app.models.venta.reserva_silla import ReservaSilla as ReservaSilla
from app.models.venta.tiquete import Tiquete as Tiquete
