"""Reglas de negocio y coordinación de operaciones administrativas."""

import os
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
    CalidadDatosOut,
    Categoria,
    Conductor,
    IndicadoresOut,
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


def indicadores_avanzados(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    agrupacion: Literal["dia", "semana", "mes"] | None = None,
) -> IndicadoresOut:
    """Indicadores completos del período con la fórmula oficial de ingresos (A1).

    Aplica la regla oficial acordada con QA:
      ventas_brutas = suma de tiquete.valor (ACTIVO/CANCELADO, compras PAGADA,
      pago APROBADO) por fecha del pago aprobado.
      reembolsos = suma de cancelacion.monto_reembolso por fecha de cancelación.
      ingresos_netos = ventas_brutas - reembolsos (puede ser negativo).
      ingreso_promedio_por_viaje = ingresos_netos / viajes_con_ventas (0 si ninguno).
    Los puntos redimidos no se restan de los ingresos.

    Soporta filtros por id_ruta, id_bus, id_conductor y agrupación temporal
    (dia, semana, mes). Incluye el bloque de calidad de datos D1-D6 con sus
    alertas asociadas.
    """
    if desde > hasta:
        raise HTTPException(422, "Período inválido.")

    # Cifras oficiales de ingresos (regla acordada con QA).
    ventas_brutas = repo.ventas_brutas_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor
    ) or Decimal(0)
    cancelaciones_periodo = repo.cancelaciones_periodo(db, desde, hasta, id_ruta, id_bus, id_conductor)
    reembolsos = cancelaciones_periodo.get("reembolsos") or Decimal(0)
    ingresos_netos = ventas_brutas - reembolsos
    viajes_con_ventas = (
        repo.viajes_con_ventas_periodo(db, desde, hasta, id_ruta, id_bus, id_conductor)
        or 0
    )
    ingreso_promedio = (
        ingresos_netos / viajes_con_ventas if viajes_con_ventas else Decimal(0)
    )

    # Demanda y ocupación.
    demanda = repo.demanda_periodo(db, desde, hasta, id_ruta, id_bus, id_conductor)
    vendidos = sum(r["vendidos"] for r in demanda)

    tiquetes_vendidos = repo.tiquetes_vendidos_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor
    )
    ocup = repo.ocupacion_periodo(db, desde, hasta, id_ruta, id_bus, id_conductor)
    capacidad_total = sum(x["capacidad"] for x in ocup)
    ocupadas_total = sum(x["ocupadas"] for x in ocup)
    ocupacion_porcentaje = (
        Decimal(100) * ocupadas_total / capacidad_total if capacidad_total else Decimal(0)
    )
    viajes_proximos = sum(x["proximo"] for x in ocup)
    umbral = float(os.getenv("UMBRAL_BAJA_OCUPACION", "0.3"))
    baja_ocupacion = sum(
        1 for x in ocup if x["capacidad"] > 0 and x["ocupadas"] / x["capacidad"] < umbral
    )

    # Cancelaciones.
    cancelaciones_count = cancelaciones_periodo.get("cancelaciones") or 0
    porcentaje_cancelaciones = (
        Decimal(100) * cancelaciones_count / tiquetes_vendidos
        if tiquetes_vendidos else Decimal(0)
    )

    # Desgloses.
    demanda_por_ruta = [
        {
            "id": r.get("id_ruta"),
            "nombre": r.get("nombre", f"{r.get('origen', '')} - {r.get('destino', '')}"),
            "ventas_brutas": r.get("ventas_brutas", Decimal(0)),
            "reembolsos": r.get("reembolsos", Decimal(0)),
            "ingresos_netos": r.get("ingresos_netos", Decimal(0)),
            "vendidos": r.get("vendidos", 0),
        }
        for r in repo.desglose_ventas_por_ruta(db, desde, hasta, id_bus, id_conductor, id_ruta)
    ]

    desglose_temporal = []
    if agrupacion:
        desglose_temporal = [
            {
                "periodo": str(r["periodo"]),
                "ventas_brutas": r.get("ventas_brutas", Decimal(0)),
                "reembolsos": r.get("reembolsos", Decimal(0)),
                "ingresos_netos": r.get("ingresos_netos", Decimal(0)),
                "vendidos": r.get("vendidos", 0),
            }
            for r in repo.desglose_temporal_periodo(
                db, desde, hasta, agrupacion, id_ruta, id_bus, id_conductor
            )
        ]

    # Calidad de datos D1-D6.
    calidad = CalidadDatosOut(
        D1=repo.d1_compras_pendientes_con_pago_aprobado(db),
        D2=repo.d2_pagos_aprobados_duplicados(db),
        D3=repo.d3_tiquetes_duplicados_por_viaje_y_silla(db),
        D4=repo.d4_reservas_confirmadas_de_tiquetes_cancelados(db),
        D5=repo.d5_totales_de_compra_descuadrados(db),
        D6=repo.d6_compras_pagadas_sin_pago_aprobado(db),
    )

    # Alertas asociadas a reglas que fallan.
    _TITULOS = {
        "D1": "Compras pendientes con pago aprobado",
        "D2": "Pagos aprobados duplicados",
        "D3": "Tiquetes duplicados por viaje y silla",
        "D4": "Reservas confirmadas de tiquetes cancelados",
        "D5": "Totales de compra descuadrados",
        "D6": "Compras pagadas sin pago aprobado",
    }
    alertas: list[dict] = []
    for regla_id in ("D1", "D2", "D3", "D4", "D5", "D6"):
        count = getattr(calidad, regla_id)
        if count > 0:
            estado = "warning" if regla_id == "D4" else "danger"
            alertas.append(
                {
                    "id": regla_id,
                    "titulo": _TITULOS[regla_id],
                    "count": count,
                    "estado": estado,
                    "mensaje": f"{count} incidencia(s) detectada(s) en la regla {regla_id}.",
                }
            )

    demanda_horaria = repo.demanda_horaria_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor
    )

    distribucion = repo.distribucion_reembolsos_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor
    )

    conteos = {
        item["tramo"]: item["cantidad"]
        for item in distribucion
    }

    distribucion_reembolsos = [
        {"tramo": tramo, "cantidad": conteos.get(tramo, 0)}
        for tramo in ("90%", "50%", "0%")
    ]

    pagos = repo.embudo_pagos_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor
    )

    creadas = pagos["creadas"]
    pagadas = pagos["pagadas"]

    conversion = (
        Decimal(100) * pagadas / creadas
        if creadas else Decimal(0)
    ).quantize(Decimal("0.01"))

    embudo = [
        {"etapa": "Compras creadas", "cantidad": creadas},
        {"etapa": "Con intento de pago", "cantidad": pagos["con_intento"]},
        {"etapa": "Compras pagadas", "cantidad": pagadas},
    ]

    pareto_rutas = []
    acumulado = 0

    rutas_ordenadas = sorted(
        demanda,
        key=lambda r: (
            -r["vendidos"],
            r.get("origen", ""),
            r.get("destino", ""),
        ),
    )

    if vendidos > 0:
        for ruta in rutas_ordenadas[:10]:
            acumulado += ruta["vendidos"]

            porcentaje = (
                Decimal(100) * acumulado / vendidos
            ).quantize(Decimal("0.01"))

            pareto_rutas.append({
                "origen": ruta.get("origen", ""),
                "destino": ruta.get("destino", ""),
                "vendidos": ruta["vendidos"],
                "acumulado": porcentaje,
            })

    return IndicadoresOut(
        pareto_rutas=pareto_rutas,
        tiquetes_vendidos=tiquetes_vendidos,
        compras_creadas=creadas,
        compras_pagadas=pagadas,
        conversion_compras=conversion,
        embudo_pagos=embudo,
        distribucion_reembolsos=distribucion_reembolsos,
        demanda_horaria=demanda_horaria,
        capacidad_total=capacidad_total,
        asientos_ocupados=ocupadas_total,
        ocupacion_por_viaje=ocup,
        ventas_brutas=ventas_brutas,
        reembolsos=reembolsos,
        ingresos_netos=ingresos_netos,
        ingreso_promedio_por_viaje=ingreso_promedio.quantize(Decimal("0.01")),
        vendidos=vendidos,
        ocupacion_porcentaje=ocupacion_porcentaje.quantize(Decimal("0.01")),
        viajes_proximos=viajes_proximos,
        baja_ocupacion=baja_ocupacion,
        cancelaciones=cancelaciones_count,
        porcentaje_cancelaciones=porcentaje_cancelaciones.quantize(Decimal("0.01")),
        demanda_por_ruta=demanda_por_ruta,
        desglose_temporal=desglose_temporal,
        calidad_datos=calidad,
        alertas=alertas,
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
