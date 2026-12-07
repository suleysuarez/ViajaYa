"""Fachada de compatibilidad del dominio venta.

Las consultas viven en los repositorios, las reglas de negocio en los servicios.
Este módulo conserva los nombres históricos para no romper asistentes ni routers.
"""

from app.repositories import base
from app.repositories.venta import cancelacion as cancelacion_repo
from app.repositories.venta import compra as compra_repo
from app.repositories.venta import pago as pago_repo
from app.repositories.venta import reserva_silla as reserva_repo
from app.repositories.venta import tiquete as tiquete_repo
from app.services.venta.cancelacion_service import (
    porcentaje,
    reembolso,
    verificar_consistencia_reservas,
)
from app.services.venta.compra_service import abandonar, detalle, historial
from app.services.venta.pago_service import pagar
from app.services.venta.reserva_service import reservar
from app.services.venta.tiquete_service import listar_tiquetes, obtener_tiquete

filas = base.filas
primero = base.primero

compra = compra_repo.obtener
bloquear_usuario = compra_repo.bloquear_usuario
pendientes_usuario = compra_repo.pendientes_usuario
crear_compra = compra_repo.crear
ids_compra_usuario = compra_repo.ids_por_usuario
cambiar_estado = compra_repo.cambiar_estado
asignar_puntos = compra_repo.asignar_puntos
sumar_puntos_usuario = compra_repo.sumar_puntos_usuario
restar_puntos_usuario = compra_repo.restar_puntos_usuario

pagos_por_compra = pago_repo.listar_por_compra
pagos_pendientes = pago_repo.pendientes
pago_pendiente = pago_repo.pendiente
pago_por_idempotencia = pago_repo.por_idempotencia
pago_aprobado = pago_repo.aprobado
pago_aprobado_compra = pago_repo.aprobado_de_compra
pago_de_usuario = pago_repo.obtener_de_usuario
crear_pago = pago_repo.crear
actualizar_pago = pago_repo.actualizar_estado
actualizar_entidad_pago = pago_repo.actualizar_entidad
sumar_reembolso = pago_repo.sumar_reembolso
rechazar_pendientes = pago_repo.rechazar_pendientes

reservas_por_compra = reserva_repo.listar_por_compra
crear_reserva = reserva_repo.crear
liberar = reserva_repo.liberar
liberar_reserva_confirmada = reserva_repo.liberar_confirmada
expirar = reserva_repo.expirar
confirmar_reservas = reserva_repo.confirmar
compra_vencida = reserva_repo.vencida
inconsistencias_reserva_cancelacion = reserva_repo.inconsistencias_cancelacion

tiquetes_por_compra = tiquete_repo.listar_por_compra
tiquetes_de_usuario = tiquete_repo.listar_por_usuario
tiquete_de_usuario = tiquete_repo.obtener_de_usuario
crear_tiquete = tiquete_repo.crear
activar_tiquetes = tiquete_repo.activar
anular_pendientes = tiquete_repo.anular_pendientes
suma_activa = tiquete_repo.suma_activa
cambiar_estado_tiquete = tiquete_repo.cambiar_estado
activo_con_salida = tiquete_repo.activo_con_salida

registrar_cancelacion = cancelacion_repo.crear

__all__ = [
    "abandonar",
    "activar_tiquetes",
    "activo_con_salida",
    "actualizar_pago",
    "actualizar_entidad_pago",
    "anular_pendientes",
    "asignar_puntos",
    "bloquear_usuario",
    "cambiar_estado",
    "cambiar_estado_tiquete",
    "compra",
    "compra_vencida",
    "confirmar_reservas",
    "crear_compra",
    "crear_pago",
    "crear_reserva",
    "crear_tiquete",
    "detalle",
    "expirar",
    "filas",
    "historial",
    "ids_compra_usuario",
    "inconsistencias_reserva_cancelacion",
    "liberar",
    "liberar_reserva_confirmada",
    "listar_tiquetes",
    "obtener_tiquete",
    "pagar",
    "pago_aprobado",
    "pago_aprobado_compra",
    "pago_de_usuario",
    "pago_pendiente",
    "pago_por_idempotencia",
    "pagos_pendientes",
    "pagos_por_compra",
    "pendientes_usuario",
    "porcentaje",
    "primero",
    "rechazar_pendientes",
    "registrar_cancelacion",
    "reembolso",
    "reservar",
    "reservas_por_compra",
    "restar_puntos_usuario",
    "suma_activa",
    "sumar_puntos_usuario",
    "sumar_reembolso",
    "tiquete_de_usuario",
    "tiquetes_de_usuario",
    "tiquetes_por_compra",
    "verificar_consistencia_reservas",
]
