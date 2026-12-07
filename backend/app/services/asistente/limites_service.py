"""
Módulo: limites_service
Autor: Suley
Descripción: Control de límites por hora/día, presupuestos globales y huella de visitantes.
Modificado por: Suley
"""

import hashlib
import hmac
import logging
import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from fastapi import HTTPException, Request
from sqlalchemy.engine import Connection
from sqlalchemy.exc import SQLAlchemyError

from app.core import database, tiempo
from app.core.config import settings
from app.repositories.asistente import uso_repo

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Solicitante:
    """Identidad normalizada del solicitante para evaluación de límites."""

    tipo: str  # "VISITANTE" | "REGISTRADO"
    tipo_bd: str  # "PUBLICO" | "REGISTRADO"
    clave: str
    id_usuario: int | None


def extraer_ip_cliente(request: Request, confiar_proxy: bool | None = None) -> str:
    """Obtiene la IP real considerando X-Forwarded-For solo si se confía en el proxy."""
    confiar = settings.asistente_confiar_proxy if confiar_proxy is None else confiar_proxy
    if confiar:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            primera = xff.split(",")[0].strip()
            if primera:
                return primera
    return request.client.host if request.client else "desconocida"


def huella_visitante(ip: str, user_agent: str | None = None, sal: str | None = None) -> str:
    """Genera la huella del visitante a partir de su IP, sin datos en claro.

    El ``User-Agent`` se acepta por compatibilidad, pero no forma parte de la
    identidad: permitir que el cliente lo cambie para reiniciar su cuota sería
    una vía directa para saltarse el límite diario.
    """
    _ = user_agent
    secreto = settings.asistente_sal_huella if sal is None else sal
    mensaje = ip.encode("utf-8")
    digest = hmac.new(secreto.encode("utf-8"), mensaje, hashlib.sha256).hexdigest()
    return f"v:{digest[:64]}"


def identificar_solicitante(
    request: Request,
    id_usuario: int | None,
) -> Solicitante:
    """Construye el identificador del solicitante según si tiene sesión o es visitante."""
    if id_usuario is not None:
        return Solicitante(
            tipo="REGISTRADO",
            tipo_bd="REGISTRADO",
            clave=f"u:{id_usuario}",
            id_usuario=id_usuario,
        )
    ip = extraer_ip_cliente(request)
    return Solicitante(
        tipo="VISITANTE",
        tipo_bd="PUBLICO",
        clave=huella_visitante(ip),
        id_usuario=None,
    )


def _inicio_dia(actual: datetime) -> datetime:
    return actual.replace(hour=0, minute=0, second=0, microsecond=0)


def _segundos_hasta_medianoche(actual: datetime) -> int:
    manana = _inicio_dia(actual) + timedelta(days=1)
    return max(1, math.ceil((manana - actual).total_seconds()))


def _limites_para(tipo: str) -> tuple[int, int]:
    if tipo == "REGISTRADO":
        return (
            settings.asistente_limite_hora_registrado,
            settings.asistente_limite_dia_registrado,
        )
    return (
        settings.asistente_limite_hora_publico,
        settings.asistente_limite_dia_publico,
    )


def _modo_para(db: Connection, tipo_bd: str, inicio_dia: datetime) -> str:
    total_modelo = uso_repo.contar_modelo_dia(db, inicio_dia)
    if total_modelo >= settings.asistente_presupuesto_diario_total:
        return "basico"
    if tipo_bd == "PUBLICO":
        publico_modelo = uso_repo.contar_modelo_dia(db, inicio_dia, "PUBLICO")
        if publico_modelo >= settings.asistente_presupuesto_diario_publico:
            return "basico"
    return "modelo"


def _armar_cupo(
    tipo: str,
    usadas_hora: int,
    primera_hora: datetime | None,
    usadas_dia: int,
    actual: datetime,
    modo: str,
) -> dict:
    limite_hora, limite_dia = _limites_para(tipo)
    if usadas_hora >= limite_hora and primera_hora is not None:
        reinicia_hora = max(
            1,
            math.ceil((primera_hora + timedelta(hours=1) - actual).total_seconds()),
        )
    else:
        reinicia_hora = 0

    reinicia_dia = _segundos_hasta_medianoche(actual) if usadas_dia >= limite_dia else 0

    return {
        "tipo": tipo,
        "hora": {
            "usadas": usadas_hora,
            "limite": limite_hora,
            "restantes": max(0, limite_hora - usadas_hora),
            "reinicia_en_segundos": reinicia_hora,
        },
        "dia": {
            "usadas": usadas_dia,
            "limite": limite_dia,
            "restantes": max(0, limite_dia - usadas_dia),
            "reinicia_en_segundos": reinicia_dia,
        },
        "modo": modo,
    }


def consultar_cupo(db: Connection, solicitante: Solicitante) -> dict:
    """Devuelve el estado actual de límites y modo del solicitante sin consumir cuota."""
    actual = tiempo.ahora()
    inicio_dia = _inicio_dia(actual)
    ventana_hora = actual - timedelta(hours=1)

    hora_info = uso_repo.contar_ventana(db, solicitante.clave, ventana_hora)
    usadas_dia = uso_repo.contar_dia(db, solicitante.clave, inicio_dia)
    modo = _modo_para(db, solicitante.tipo_bd, inicio_dia)
    tokens_totales = uso_repo.contar_tokens_dia(db, inicio_dia)
    if tokens_totales >= settings.asistente_presupuesto_tokens_dia_total:
        modo = "basico"
    elif solicitante.tipo_bd == "PUBLICO" and uso_repo.contar_tokens_dia(
        db, inicio_dia, tipo="PUBLICO"
    ) >= settings.asistente_presupuesto_tokens_dia_publico:
        modo = "basico"

    cupo = _armar_cupo(
        solicitante.tipo,
        hora_info["usadas"],
        hora_info["primera"],
        usadas_dia,
        actual,
        modo,
    )
    cupo["tokens"] = consultar_tokens(db, solicitante)
    return cupo


def _registrar_rechazo_aislado(
    db: Connection,
    solicitante: Solicitante,
    actual: datetime,
) -> None:
    """Persiste la métrica de rechazo aunque la transacción principal haga rollback."""
    if settings.database_url:
        try:
            with database.motor().begin() as conn:
                uso_repo.registrar_uso(
                    conn,
                    solicitante.clave,
                    solicitante.tipo_bd,
                    actual,
                    uso_modelo=False,
                    rechazada=True,
                )
            return
        except SQLAlchemyError:
            logger.error(
                "No se pudo registrar el rechazo del límite en una transacción independiente."
            )
    uso_repo.registrar_uso(
        db,
        solicitante.clave,
        solicitante.tipo_bd,
        actual,
        uso_modelo=False,
        rechazada=True,
    )


def verificar_y_reservar(db: Connection, solicitante: Solicitante) -> tuple[int, str, dict]:
    """Valida límites bajo bloqueo transaccional, reserva el uso y define modelo o básico."""
    actual = tiempo.ahora()
    inicio_dia = _inicio_dia(actual)
    ventana_hora = actual - timedelta(hours=1)
    limite_hora, limite_dia = _limites_para(solicitante.tipo)

    uso_repo.bloquear_clave(db, solicitante.clave)
    id_registro = uso_repo.registrar_uso(
        db,
        solicitante.clave,
        solicitante.tipo_bd,
        actual,
        uso_modelo=False,
        rechazada=False,
    )

    hora_info = uso_repo.contar_ventana(db, solicitante.clave, ventana_hora)
    usadas_dia = uso_repo.contar_dia(db, solicitante.clave, inicio_dia)
    modo = _modo_para(db, solicitante.tipo_bd, inicio_dia)

    excede_hora = hora_info["usadas"] > limite_hora
    excede_dia = usadas_dia > limite_dia

    if excede_hora or excede_dia:
        uso_repo.eliminar_registro(db, id_registro)
        _registrar_rechazo_aislado(db, solicitante, actual)

        hora_efectiva = min(hora_info["usadas"] - 1, limite_hora)
        dia_efectivo = min(usadas_dia - 1, limite_dia)
        cupo = _armar_cupo(
            solicitante.tipo,
            max(0, hora_efectiva),
            hora_info["primera"],
            max(0, dia_efectivo),
            actual,
            modo,
        )

        if excede_hora:
            tipo_limite = "HORA"
            reinicia = cupo["hora"]["reinicia_en_segundos"] or 3600
        else:
            tipo_limite = "DIA"
            reinicia = cupo["dia"]["reinicia_en_segundos"] or _segundos_hasta_medianoche(actual)

        minutos = max(1, math.ceil(reinicia / 60))
        if solicitante.tipo == "VISITANTE":
            if tipo_limite == "DIA":
                mensaje = (
                    "Alcanzaste el límite diario de consultas para visitantes. "
                    "Tu cupo se reinicia mañana a las 00:00 (hora Colombia). "
                    "Inicia sesión o regístrate para obtener más consultas "
                    "y conservar tu historial."
                )
            else:
                mensaje = (
                    "Alcanzaste el límite de consultas por hora para visitantes. "
                    f"Tu cupo se reinicia en aproximadamente {minutos} min. "
                    "Inicia sesión o regístrate para obtener más consultas "
                    "y conservar tu historial."
                )
        elif tipo_limite == "DIA":
            mensaje = (
                "Alcanzaste tu límite diario de consultas. "
                "Tu cupo se reinicia mañana a las 00:00 (hora Colombia)."
            )
        else:
            mensaje = (
                "Alcanzaste tu límite de consultas por hora. "
                f"Tu cupo se reinicia en aproximadamente {minutos} min."
            )

        raise HTTPException(
            status_code=429,
            detail={
                "codigo": "LIMITE_CONSULTAS",
                "mensaje": mensaje,
                "detalle": {
                    "tipo_limite": tipo_limite,
                    "reinicia_en_segundos": reinicia,
                    "cupo": cupo,
                },
            },
            headers={"Retry-After": str(reinicia)},
        )

    cupo = _armar_cupo(
        solicitante.tipo,
        hora_info["usadas"],
        hora_info["primera"],
        usadas_dia,
        actual,
        modo,
    )
    return id_registro, modo, cupo


def liberar_reserva(db: Connection, id_registro: int) -> None:
    """Devuelve la cuota reservada cuando no se entrega ninguna respuesta.

    Se usa en el streaming: la reserva ya quedó confirmada antes de abrir el
    generador, así que un error posterior debe eliminarla para que la consulta
    fallida no consuma el cupo del usuario ni el presupuesto del modelo.
    """
    uso_repo.eliminar_registro(db, id_registro)


def registrar_intento_modelo(
    db: Connection,
    solicitante: Solicitante,
    modelo: str,
    id_registro_base: int | None = None,
) -> None:
    """Cuenta un intento real al modelo (inicial, reintento o respaldo) en el presupuesto."""
    if id_registro_base is not None:
        uso_repo.actualizar_uso_modelo(db, id_registro_base, modelo)
    else:
        uso_repo.registrar_uso(
            db,
            solicitante.clave,
            solicitante.tipo_bd,
            tiempo.ahora(),
            uso_modelo=True,
            modelo=modelo,
            rechazada=False,
        )


def obtener_resumen_admin(db: Connection) -> dict:
    """Devuelve el consumo agregado del día y presupuestos restantes para administradores."""
    actual = tiempo.ahora()
    inicio_dia = _inicio_dia(actual)
    datos = uso_repo.resumen_dia(db, inicio_dia)

    total_modelo = datos["modelo_publico"] + datos["modelo_registrado"]
    total_tokens = datos["tokens_publico"] + datos["tokens_registrado"]
    restante_tokens_publico = max(
        0, settings.asistente_presupuesto_tokens_dia_publico - datos["tokens_publico"]
    )
    restante_tokens_total = max(
        0, settings.asistente_presupuesto_tokens_dia_total - total_tokens
    )
    restante_publico = max(
        0, settings.asistente_presupuesto_diario_publico - datos["modelo_publico"]
    )
    restante_total = max(0, settings.asistente_presupuesto_diario_total - total_modelo)

    return {
        "fecha": inicio_dia.date().isoformat(),
        "consultas_por_tipo": {
            "VISITANTE": datos["consultas_publico"],
            "REGISTRADO": datos["consultas_registrado"],
        },
        "llamadas_modelo": {
            "VISITANTE": datos["modelo_publico"],
            "REGISTRADO": datos["modelo_registrado"],
            "TOTAL": total_modelo,
        },
        "presupuesto_restante": {
            "publico": restante_publico,
            "total": restante_total,
        },
        "tokens_consumidos": {
            "VISITANTE": datos["tokens_publico"],
            "REGISTRADO": datos["tokens_registrado"],
            "TOTAL": total_tokens,
        },
        "presupuesto_tokens_restante": {
            "publico": restante_tokens_publico,
            "total": restante_tokens_total,
        },
        "rechazadas_por_limite": {
            "VISITANTE": datos["rechazadas_publico"],
            "REGISTRADO": datos["rechazadas_registrado"],
            "TOTAL": datos["rechazadas_publico"] + datos["rechazadas_registrado"],
        },
    }


def _limite_tokens(tipo: str) -> int:
    return (
        settings.asistente_tokens_dia_registrado
        if tipo == "REGISTRADO"
        else settings.asistente_tokens_dia_publico
    )


def consultar_tokens(db: Connection, solicitante: Solicitante) -> dict:
    """Devuelve tokens usados y límite individual del día colombiano."""
    inicio = _inicio_dia(tiempo.ahora())
    usados = uso_repo.contar_tokens_dia(db, inicio, clave=solicitante.clave)
    return {"usados_dia": usados, "limite_dia": _limite_tokens(solicitante.tipo)}


def verificar_presupuesto_tokens(
    db: Connection, solicitante: Solicitante, tokens_estimados: int
) -> str:
    """Aplica el límite individual y el presupuesto global antes de invocar Gemini."""
    actual = tiempo.ahora()
    inicio = _inicio_dia(actual)
    estimados = max(0, int(tokens_estimados))
    uso_repo.bloquear_clave(db, f"tokens:{inicio.date()}:global")
    uso_repo.bloquear_clave(db, f"tokens:{inicio.date()}:{solicitante.clave}")
    if solicitante.tipo_bd == "PUBLICO":
        uso_repo.bloquear_clave(db, f"tokens:{inicio.date()}:publico")
    usados_solicitante = uso_repo.contar_tokens_dia(
        db, inicio, clave=solicitante.clave
    )
    if usados_solicitante + estimados > _limite_tokens(solicitante.tipo):
        reinicia = _segundos_hasta_medianoche(actual)
        raise HTTPException(
            status_code=429,
            detail={
                "codigo": "LIMITE_TOKENS",
                "mensaje": "Alcanzaste tu límite diario de tokens del asistente.",
                "detalle": {
                    "tipo_limite": "TOKENS_DIA",
                    "reinicia_en_segundos": reinicia,
                    "tokens": {
                        "usados_dia": usados_solicitante,
                        "limite_dia": _limite_tokens(solicitante.tipo),
                    },
                },
            },
            headers={"Retry-After": str(reinicia)},
        )

    total = uso_repo.contar_tokens_dia(db, inicio)
    if total + estimados > settings.asistente_presupuesto_tokens_dia_total:
        return "basico"
    if solicitante.tipo_bd == "PUBLICO":
        publico = uso_repo.contar_tokens_dia(db, inicio, tipo="PUBLICO")
        if publico + estimados > settings.asistente_presupuesto_tokens_dia_publico:
            return "basico"
    return "modelo"


def registrar_consumo_tokens(
    db: Connection,
    id_registro: int,
    tokens_entrada: int,
    tokens_salida: int,
) -> None:
    """Registra el consumo informado por SDK o estimado sin guardar contenido."""
    uso_repo.registrar_tokens(db, id_registro, tokens_entrada, tokens_salida)
