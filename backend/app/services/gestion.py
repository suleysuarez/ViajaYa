"""Reglas de negocio y coordinación de operaciones administrativas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.repositories import gestion as repo
from app.schemas.gestion import (
    Asignar,
    Bus,
    Categoria,
    Conductor,
    KPIsOut,
    Ruta,
    Salida,
)


def _guardar(db: Connection, tabla: str, datos: dict, id: int | None = None) -> dict:
    try:
        return repo.guardar(db, tabla, datos, id)
    except IntegrityError as e:
        nombre = getattr(getattr(e.orig, "diag", None), "constraint_name", "") or ""
        if nombre.startswith("ex_viaje_"):
            raise HTTPException(409, "Cruce de horarios de bus o conductor.") from e
        raise HTTPException(409, "Datos repetidos o referencia inválida.") from e


def listar_rutas(db: Connection) -> list[dict]:
    return repo.listar_rutas(db)


def crear_ruta(db: Connection, datos: Ruta) -> dict:
    return _guardar(db, "ruta", datos.model_dump())


def editar_ruta(db: Connection, id: int, datos: Ruta) -> dict:
    return _guardar(db, "ruta", datos.model_dump(), id)


def retirar_ruta(db: Connection, id: int) -> dict:
    if repo.ruta_tiene_viajes_con_ventas(db, id):
        raise HTTPException(
            409,
            "No se puede retirar la ruta: tiene viajes con ventas registradas.",
        )
    return _guardar(db, "ruta", {"estado": "INACTIVA"}, id)


def listar_buses(db: Connection) -> list[dict]:
    return repo.listar_buses(db)


def crear_bus(db: Connection, datos: Bus) -> dict:
    item = _guardar(db, "bus", datos.model_dump())
    repo.crear_sillas(db, item["id_bus"], item["capacidad"])
    return item


def editar_bus(db: Connection, id: int, datos: Bus) -> dict:
    if repo.capacidad_bus(db, id) != datos.capacidad:
        raise HTTPException(409, "La configuración de sillas de este bus ya existe.")
    return _guardar(db, "bus", datos.model_dump(), id)


def retirar_bus(db: Connection, id: int) -> dict:
    if repo.bus_tiene_viajes_futuros_con_ventas(db, id):
        raise HTTPException(
            409,
            "No se puede retirar el bus: tiene viajes futuros con ventas "
            "(tiquetes vendidos o reservas activas).",
        )
    return _guardar(db, "bus", {"estado": "EN_MANTENIMIENTO"}, id)


def listar_conductores(db: Connection) -> list[dict]:
    return repo.listar_conductores(db)


def crear_conductor(db: Connection, datos: Conductor) -> dict:
    return _guardar(db, "conductor", datos.model_dump())


def editar_conductor(db: Connection, id: int, datos: Conductor) -> dict:
    return _guardar(db, "conductor", datos.model_dump(), id)


def retirar_conductor(db: Connection, id: int) -> dict:
    return _guardar(db, "conductor", {"estado": "INACTIVO"}, id)


def sillas_bus(db: Connection, id: int) -> list[dict]:
    return repo.sillas_bus(db, id)


def categoria_silla(db: Connection, id: int, silla: int, data: Categoria) -> dict:
    if (data.categoria == "PREFERENCIAL" and data.recargo <= 0) or (
        data.categoria == "ESTANDAR" and data.recargo != 0
    ):
        raise HTTPException(
            422, "Normal usa tarifa base. Premium requiere un recargo mayor que cero."
        )
    return repo.actualizar_categoria(db, id, silla, data.categoria, data.recargo)


def viajes(db: Connection) -> list[dict]:
    return repo.viajes(db)


def _recursos(db: Connection, bus: int, conductor: int) -> None:
    repo.bloquear_bus_disponible(db, bus)
    repo.bloquear_conductor_activo(db, conductor)


def programar(db: Connection, datos: Salida) -> dict:
    _recursos(db, datos.id_bus, datos.id_conductor)
    repo.ruta_activa(db, datos.id_ruta)
    ahora = repo.ahora_local(db)
    if (
        datos.fecha_llegada_estimada.tzinfo
        or datos.hora_salida.tzinfo
        or datetime.combine(datos.fecha_salida, datos.hora_salida) <= ahora
    ):
        raise HTTPException(422, "Usa un horario futuro en hora local colombiana.")
    return _guardar(db, "viaje", datos.model_dump())


def _editable(db: Connection, id: int) -> None:
    repo.bloquear_viaje_programado(db, id)
    repo.expirar_reservas(db, id)
    if repo.tiene_tiquetes_vigentes(db, id):
        raise HTTPException(409, "El viaje tiene reservas o ventas vigentes.")


def asignar(db: Connection, id: int, data: Asignar) -> dict:
    _editable(db, id)
    _recursos(db, data.id_bus, data.id_conductor)
    return _guardar(db, "viaje", data.model_dump(), id)


def cancelar_viaje(db: Connection, id: int) -> dict:
    _editable(db, id)
    if repo.tiene_ventas(db, id):
        raise HTTPException(
            409,
            "El viaje tiene ventas registradas. Ejecute el flujo de reembolso "
            "correspondiente antes de cancelar el viaje.",
        )
    return _guardar(db, "viaje", {"estado": "CANCELADO"}, id)


def despachar(db: Connection, id: int, estado: Literal["EN_CURSO", "FINALIZADO"]) -> dict:
    anterior = "PROGRAMADO" if estado == "EN_CURSO" else "EN_CURSO"
    result = repo.actualizar_despacho(db, id, estado, anterior)
    if not result:
        raise HTTPException(409, "Revisa el horario y el estado del despacho.")
    return result[0]


def indicadores(db: Connection, desde: date, hasta: date) -> KPIsOut:
    """Indicadores de ingresos del período según la regla oficial (B4).

    Ventas brutas: suma de ``tiquete.valor`` (incluye recargo de silla) de
    tiquetes ACTIVO o CANCELADO de compras PAGADA con pago APROBADO en el
    período, filtrados por la fecha del pago aprobado. Se excluyen compras
    PENDIENTE, EXPIRADA y RECHAZADA, y tiquetes PENDIENTE y ANULADO.
    Reembolsos: suma de ``cancelacion.monto_reembolso`` filtrados por la
    fecha de cancelación en el período.
    Ingresos netos: ``ventas_brutas - reembolsos``; puede ser negativo si en
    el período hay reembolsos de ventas anteriores y nunca se fuerza a cero.
    Los puntos redimidos no se restan de los ingresos.
    Ingreso promedio por viaje: ``ingresos_netos / viajes con ventas en el
    período``; si no hay viajes con ventas, se devuelve 0 (evita división
    por cero).
    """
    if desde > hasta:
        raise HTTPException(422, "Período inválido.")
    ventas_brutas = repo.ventas_brutas_periodo(db, desde, hasta) or Decimal(0)
    reembolsos = (
        repo.cancelaciones_periodo(db, desde, hasta).get("reembolsos") or Decimal(0)
    )
    ingresos_netos = ventas_brutas - reembolsos
    viajes_con_ventas = repo.viajes_con_ventas_periodo(db, desde, hasta) or 0
    promedio = (
        ingresos_netos / viajes_con_ventas if viajes_con_ventas else Decimal(0)
    )
    return KPIsOut(
        ventas_brutas=ventas_brutas,
        reembolsos=reembolsos,
        ingresos_netos=ingresos_netos,
        ingreso_promedio_por_viaje=promedio,
    )


def ventas(db: Connection, recurso: str, page: int, size: int) -> list[dict]:
    return repo.ventas(db, recurso, size, (page - 1) * size)


# Servicios administrativos de clientes.


def listar_clientes(
    db: Connection,
    buscar: str | None,
    page: int,
    size: int,
) -> dict:
    texto = buscar.strip() if buscar else None

    clientes = repo.listar_clientes(
        db,
        texto,
        size,
        (page - 1) * size,
    )

    total = repo.contar_clientes(db, texto)

    total_paginas = (total + size - 1) // size

    return {
        "clientes": clientes,
        "total": total,
        "page": page,
        "size": size,
        "total_paginas": total_paginas,
    }


def detalle_cliente(
    db: Connection,
    id_cliente: int,
) -> dict:
    return repo.detalle_cliente(db, id_cliente)


def compras_cliente(
    db: Connection,
    id_cliente: int,
    page: int,
    size: int,
) -> list[dict]:
    repo.detalle_cliente(db, id_cliente)

    return repo.compras_cliente(
        db,
        id_cliente,
        size,
        (page - 1) * size,
    )



# M13: servicio de listados administrativos.

def listar_paginado(
    db: Connection,
    recurso: str,
    buscar: str | None,
    estado: str | None,
    page: int,
    size: int,
) -> dict:
    resultado = repo.listar_paginado(
        db,
        recurso,
        buscar.strip() if buscar else None,
        estado,
        size,
        (page - 1) * size,
    )

    return {
        **resultado,
        "page": page,
        "size": size,
        "total_paginas": (resultado["total"] + size - 1) // size,
    }
