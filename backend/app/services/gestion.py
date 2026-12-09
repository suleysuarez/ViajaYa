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
    """Consulta las rutas registradas para la administracion."""
    return repo.listar_rutas(db)


def crear_ruta(db: Connection, datos: Ruta) -> dict:
    """Registra una ruta con los datos validados por el schema."""
    return _guardar(db, "ruta", datos.model_dump())


def editar_ruta(db: Connection, id: int, datos: Ruta) -> dict:
    """Actualiza los datos de una ruta existente."""
    return _guardar(db, "ruta", datos.model_dump(), id)


def retirar_ruta(db: Connection, id: int) -> dict:
    """Desactiva una ruta si no tiene viajes con ventas registradas. Genera HTTP 409
    cuando existen ventas.
    """
    if repo.ruta_tiene_viajes_con_ventas(db, id):
        raise HTTPException(
            409,
            "No se puede retirar la ruta: tiene viajes con ventas registradas.",
        )
    return _guardar(db, "ruta", {"estado": "INACTIVA"}, id)


def listar_buses(db: Connection) -> list[dict]:
    """Consulta los buses registrados."""
    return repo.listar_buses(db)


def crear_bus(db: Connection, datos: Bus) -> dict:
    """Registra un bus y genera sus sillas segun la capacidad indicada."""
    item = _guardar(db, "bus", datos.model_dump())
    repo.crear_sillas(db, item["id_bus"], item["capacidad"])
    return item


def editar_bus(db: Connection, id: int, datos: Bus) -> dict:
    """Actualiza un bus sin modificar su capacidad. Genera HTTP 409 si se intenta
    cambiar la configuracion de sillas.
    """
    if repo.capacidad_bus(db, id) != datos.capacidad:
        raise HTTPException(409, "La configuración de sillas de este bus ya existe.")
    return _guardar(db, "bus", datos.model_dump(), id)


def retirar_bus(db: Connection, id: int) -> dict:
    """Cambia el bus a mantenimiento si no tiene viajes futuros con ventas o reservas
    vigentes.
    """
    if repo.bus_tiene_viajes_futuros_con_ventas(db, id):
        raise HTTPException(
            409,
            "No se puede retirar el bus: tiene viajes futuros con ventas "
            "(tiquetes vendidos o reservas activas).",
        )
    return _guardar(db, "bus", {"estado": "EN_MANTENIMIENTO"}, id)


def listar_conductores(db: Connection) -> list[dict]:
    """Consulta los conductores registrados."""
    return repo.listar_conductores(db)


def crear_conductor(db: Connection, datos: Conductor) -> dict:
    """Registra un conductor con sus datos validados."""
    return _guardar(db, "conductor", datos.model_dump())


def editar_conductor(db: Connection, id: int, datos: Conductor) -> dict:
    """Actualiza la informacion de un conductor existente."""
    return _guardar(db, "conductor", datos.model_dump(), id)


def retirar_conductor(db: Connection, id: int) -> dict:
    """Cambia el estado del conductor a INACTIVO."""
    return _guardar(db, "conductor", {"estado": "INACTIVO"}, id)


def sillas_bus(db: Connection, id: int) -> list[dict]:
    """Consulta las sillas asociadas al bus indicado."""
    return repo.sillas_bus(db, id)


def categoria_silla(db: Connection, id: int, silla: int, data: Categoria) -> dict:
    """Actualiza la categoria y el recargo de una silla. ESTANDAR no tiene recargo;
    PREFERENCIAL y VIP requieren un recargo positivo.
    """
    if (data.categoria in ("PREFERENCIAL", "VIP") and data.recargo <= 0) or (
        data.categoria == "ESTANDAR" and data.recargo != 0
    ):
        raise HTTPException(
            422, "Estándar usa tarifa base. Premium y VIP requieren un recargo mayor que cero."
        )
    return repo.actualizar_categoria(db, id, silla, data.categoria, data.recargo)


def viajes(db: Connection) -> list[dict]:
    """Consulta los viajes para la gestion administrativa."""
    return repo.viajes(db)


def _recursos(db: Connection, bus: int, conductor: int) -> None:
    repo.bloquear_bus_disponible(db, bus)
    repo.bloquear_conductor_activo(db, conductor)


def programar(db: Connection, datos: Salida) -> dict:
    """Programa un viaje con bus disponible, conductor activo y ruta activa. Exige
    una fecha y hora futura en horario local colombiano.
    """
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
    """Reasigna los recursos de un viaje programado cuando no existen reservas ni
    ventas vigentes.
    """
    _editable(db, id)
    _recursos(db, data.id_bus, data.id_conductor)
    return _guardar(db, "viaje", data.model_dump(), id)


def cancelar_viaje(db: Connection, id: int) -> dict:
    """Cancela un viaje editable sin ventas registradas. Rechaza la operacion si
    existen ventas que requieren reembolso.
    """
    _editable(db, id)
    if repo.tiene_ventas(db, id):
        raise HTTPException(
            409,
            "El viaje tiene ventas registradas. Ejecute el flujo de reembolso "
            "correspondiente antes de cancelar el viaje.",
        )
    return _guardar(db, "viaje", {"estado": "CANCELADO"}, id)


def despachar(db: Connection, id: int, estado: Literal["EN_CURSO", "FINALIZADO"]) -> dict:
    """Gestiona las transiciones de despacho a EN_CURSO o FINALIZADO. Genera HTTP 409
    cuando el horario o el estado impiden la transicion.
    """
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
    reembolsos = repo.cancelaciones_periodo(db, desde, hasta).get("reembolsos") or Decimal(0)
    ingresos_netos = ventas_brutas - reembolsos
    viajes_con_ventas = repo.viajes_con_ventas_periodo(db, desde, hasta) or 0
    promedio = ingresos_netos / viajes_con_ventas if viajes_con_ventas else Decimal(0)
    return KPIsOut(
        ventas_brutas=ventas_brutas,
        reembolsos=reembolsos,
        ingresos_netos=ingresos_netos,
        ingreso_promedio_por_viaje=promedio,
    )


def _percentil_ocupacion(
    valores: list[Decimal],
    percentil: Decimal,
) -> Decimal | None:
    if not valores:
        return None

    ordenados = sorted(valores)
    posicion = Decimal(len(ordenados) - 1) * percentil
    inferior = int(posicion)
    superior = min(inferior + 1, len(ordenados) - 1)
    fraccion = posicion - inferior

    return (ordenados[inferior] + (ordenados[superior] - ordenados[inferior]) * fraccion).quantize(
        Decimal("0.01")
    )


def _estadisticas_operacion(ocup: list[dict]) -> dict:
    valores = []
    grupos = {}

    for viaje in ocup:
        capacidad = viaje["capacidad"]

        if capacidad <= 0:
            continue

        porcentaje = Decimal(100) * viaje["ocupadas"] / capacidad

        valores.append(porcentaje)

        id_ruta = viaje.get("id_ruta")

        if id_ruta is not None:
            grupo = grupos.setdefault(
                id_ruta,
                {
                    "id_ruta": id_ruta,
                    "origen": viaje["origen"],
                    "destino": viaje["destino"],
                    "valores": [],
                },
            )
            grupo["valores"].append(porcentaje)

    ranking = []

    for grupo in grupos.values():
        datos = grupo["valores"]
        ranking.append(
            {
                "id_ruta": grupo["id_ruta"],
                "origen": grupo["origen"],
                "destino": grupo["destino"],
                "viajes": len(datos),
                "ocupacion_promedio": (sum(datos) / len(datos)).quantize(Decimal("0.01")),
                "muestra_insuficiente": len(datos) < 5,
            }
        )

    ranking.sort(key=lambda x: (-x["ocupacion_promedio"], x["id_ruta"]))

    despachados = sum(viaje.get("estado") in ("EN_CURSO", "FINALIZADO") for viaje in ocup)

    return {
        "viajes_programados": len(ocup),
        "viajes_despachados": despachados,
        "cumplimiento_despacho": (Decimal(100) * despachados / len(ocup)).quantize(Decimal("0.01"))
        if ocup
        else None,
        "ocupacion_media": (sum(valores) / len(valores)).quantize(Decimal("0.01"))
        if valores
        else None,
        "ocupacion_mediana": _percentil_ocupacion(valores, Decimal("0.5")),
        "ocupacion_p90": _percentil_ocupacion(valores, Decimal("0.9")),
        "muestra": len(valores),
        "muestra_insuficiente": len(valores) < 5,
        "ocupacion_por_ruta": ranking,
    }


def _indicador_temporal(r: dict) -> dict:
    def ratio(numerador, denominador, factor=1):
        """Calcula una razon decimal o devuelve None si no hay denominador."""
        if not denominador:
            return None

        return (Decimal(numerador) * factor / Decimal(denominador)).quantize(Decimal("0.01"))

    resultado = {
        **r,
        "periodo": str(r["periodo"]),
        "ventas_brutas": r.get("ventas_brutas", Decimal(0)),
        "reembolsos": r.get("reembolsos", Decimal(0)),
        "ingresos_netos": r.get("ingresos_netos", Decimal(0)),
        "vendidos": r.get("vendidos", 0),
    }

    resultado.update(
        {
            "ocupacion_porcentaje": ratio(
                r.get("asientos_ocupados", 0),
                r.get("capacidad_total", 0),
                100,
            ),
            "cumplimiento_despacho": ratio(
                r.get("viajes_despachados", 0),
                r.get("viajes_programados", 0),
                100,
            ),
            "conversion_compras": ratio(
                r.get("compras_pagadas", 0),
                r.get("compras_creadas", 0),
                100,
            ),
            "ticket_promedio": ratio(
                resultado["ventas_brutas"],
                resultado["vendidos"],
            ),
            "tasa_aprobacion": ratio(
                r.get("pagos_aprobados", 0),
                r.get("pagos_aprobados", 0) + r.get("pagos_rechazados", 0),
                100,
            ),
            "porcentaje_cancelaciones": ratio(
                r.get("vendidos_cancelados", 0),
                resultado["vendidos"],
                100,
            ),
            "puntos_promedio_compra": ratio(
                r.get("puntos_otorgados", 0),
                r.get("compras_clientes", 0),
            ),
        }
    )

    return resultado


def _serie_asistente(uso: dict) -> list[dict]:
    import json

    datos = json.loads(uso.get("serie_diaria", "[]"))

    return [
        {
            **fila,
            "tasa_limite": (Decimal(100) * fila["rechazadas"] / fila["solicitudes"]).quantize(
                Decimal("0.01")
            )
            if fila["solicitudes"]
            else None,
        }
        for fila in datos
    ]


def indicadores_avanzados(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    agrupacion: Literal["dia", "semana", "mes"] | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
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

    filtros_estado = {}

    if estado_viaje is not None:
        filtros_estado["estado_viaje"] = estado_viaje

    if estado_compra is not None:
        filtros_estado["estado_compra"] = estado_compra

    # Cifras oficiales de ingresos (regla acordada con QA).
    resumen_ventas = repo.resumen_ventas_consolidado(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )
    ventas_brutas = resumen_ventas["ventas_brutas"] or Decimal(0)
    cancelaciones_periodo = repo.cancelaciones_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )
    reembolsos = cancelaciones_periodo.get("reembolsos") or Decimal(0)
    ingresos_netos = ventas_brutas - reembolsos
    viajes_con_ventas = resumen_ventas["viajes_con_ventas"] or 0
    ingreso_promedio = ingresos_netos / viajes_con_ventas if viajes_con_ventas else Decimal(0)

    # Demanda y ocupación.
    demanda = repo.demanda_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )
    vendidos = sum(r["vendidos"] for r in demanda)

    tiquetes_vendidos = resumen_ventas["tiquetes_vendidos"]
    ocup = repo.ocupacion_periodo(db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado)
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
        Decimal(100) * resumen_ventas["vendidos_cancelados"] / tiquetes_vendidos
        if tiquetes_vendidos
        else Decimal(0)
    )

    # Desgloses.
    demanda_por_ruta = [
        {
            "id": r.get("id", r.get("id_ruta")),
            "nombre": r.get("nombre", f"{r.get('origen', '')} - {r.get('destino', '')}"),
            "ventas_brutas": r.get("ventas_brutas", Decimal(0)),
            "reembolsos": r.get("reembolsos", Decimal(0)),
            "ingresos_netos": r.get("ingresos_netos", Decimal(0)),
            "vendidos": r.get("vendidos", 0),
        }
        for r in repo.desglose_ventas_por_ruta(
            db, desde, hasta, id_bus, id_conductor, id_ruta, **filtros_estado
        )
    ]

    desglose_temporal = []

    if agrupacion:
        desglose_temporal = [
            _indicador_temporal(r)
            for r in repo.desglose_temporal_periodo(
                db,
                desde,
                hasta,
                agrupacion,
                id_ruta,
                id_bus,
                id_conductor,
                **filtros_estado,
            )
        ]

    # Calidad de datos D1-D6.
    incidencias = repo.calidad_datos_consolidada(db)
    calidad = CalidadDatosOut(**{k.upper(): v for k, v in incidencias.items()})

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
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    distribucion = repo.distribucion_reembolsos_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    conteos = {item["tramo"]: item for item in distribucion}

    distribucion_reembolsos = [
        {
            "tramo": tramo,
            "cantidad": conteos.get(tramo, {}).get("cantidad", 0),
            "monto": conteos.get(tramo, {}).get("monto", Decimal(0)),
        }
        for tramo in ("90%", "50%", "0%")
    ]

    pagos = repo.embudo_pagos_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    creadas = pagos["creadas"]
    pagadas = pagos["pagadas"]

    conversion = (Decimal(100) * pagadas / creadas if creadas else Decimal(0)).quantize(
        Decimal("0.01")
    )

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

            porcentaje = (Decimal(100) * acumulado / vendidos).quantize(Decimal("0.01"))

            pareto_rutas.append(
                {
                    "origen": ruta.get("origen", ""),
                    "destino": ruta.get("destino", ""),
                    "vendidos": ruta["vendidos"],
                    "acumulado": porcentaje,
                }
            )

    extras_ventas = repo.estadisticas_ventas_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    extras_cancelaciones = repo.estadisticas_cancelaciones_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    estadisticas_pagos = extras_ventas["pagos"]
    aprobados = estadisticas_pagos["aprobados"]
    rechazados = estadisticas_pagos["rechazados"]

    grupos_pasajeros = extras_ventas["pasajeros"]
    total_compras = sum(x["compras"] for x in grupos_pasajeros)
    total_pasajeros = sum(x["pasajeros"] * x["compras"] for x in grupos_pasajeros)

    extras_anticipacion = extras_cancelaciones["anticipacion"]

    extras_clientes = repo.estadisticas_clientes_periodo(
        db, desde, hasta, id_ruta, id_bus, id_conductor, **filtros_estado
    )

    extras_asistente = repo.estadisticas_asistente_periodo(db, desde, hasta)

    clientes = extras_clientes["resumen"]
    recurrentes = extras_clientes["recurrencia"]
    saldos = extras_clientes["saldos"]

    uso_asistente = extras_asistente["uso"] if extras_asistente else {}
    consultas_usuario = extras_asistente["distribucion"] if extras_asistente else {}
    conversaciones = extras_asistente["conversaciones"] if extras_asistente else {}

    from app.services.estadistica import describir

    observaciones = repo.observaciones_estadisticas_periodo(
        db,
        desde,
        hasta,
        id_ruta,
        id_bus,
        id_conductor,
        estado_viaje=estado_viaje,
        estado_compra=estado_compra,
        asistente_disponible=extras_asistente is not None,
    )

    observaciones["ocupacion_viaje"] = [
        Decimal(100) * Decimal(v["ocupadas"]) / Decimal(v["capacidad"])
        for v in ocup
        if v["capacidad"] > 0
    ]

    descriptivas = {
        nombre: describir(valores) if valores is not None else None
        for nombre, valores in observaciones.items()
    }

    return IndicadoresOut(
        serie_asistente=_serie_asistente(uso_asistente),
        estadisticas_descriptivas=descriptivas,
        estadisticas_clientes={
            "activos": clientes["activos"],
            "compras_pagadas": clientes["compras_pagadas"],
            "compras_promedio": clientes["compras_promedio"],
            "compras_mediana": clientes["compras_mediana"],
            "distribucion_compras": extras_clientes["distribucion"],
            "recurrencia": (
                Decimal(100) * recurrentes["recurrentes"] / recurrentes["muestra"]
            ).quantize(Decimal("0.01"))
            if recurrentes["muestra"]
            else None,
            "muestra_recurrencia": recurrentes["muestra"],
            "nuevos": extras_clientes["nuevos"],
            "puntos_otorgados": clientes["puntos_otorgados"],
            "puntos_promedio_compra": (
                Decimal(clientes["puntos_otorgados"]) / clientes["compras_pagadas"]
            ).quantize(Decimal("0.01"))
            if clientes["compras_pagadas"]
            else None,
            "saldo_puntos_total": saldos["total"],
            "saldo_puntos_media": saldos["media"],
            "saldo_puntos_mediana": saldos["mediana"],
            "muestra_saldos": saldos["muestra"],
            "muestra_insuficiente": clientes["activos"] < 5,
        },
        estadisticas_asistente={
            "solicitudes": uso_asistente["solicitudes"],
            "consultas": uso_asistente["consultas"],
            "rechazadas": uso_asistente["rechazadas"],
            "usuarios_unicos": uso_asistente["usuarios"],
            "consultas_media": consultas_usuario["media"],
            "consultas_mediana": consultas_usuario["mediana"],
            "consultas_p90": consultas_usuario["p90"],
            "tasa_limite": (
                Decimal(100) * uso_asistente["rechazadas"] / uso_asistente["solicitudes"]
            ).quantize(Decimal("0.01"))
            if uso_asistente["solicitudes"]
            else None,
            "conversaciones": conversaciones["conversaciones"],
            "mensajes": conversaciones["mensajes"],
            "mensajes_promedio": conversaciones["mensajes_promedio"],
            "muestra_insuficiente": uso_asistente["usuarios"] < 5,
        }
        if extras_asistente is not None
        else None,
        estadisticas_ventas={
            "pasajeros_promedio": (Decimal(total_pasajeros) / total_compras).quantize(
                Decimal("0.01")
            )
            if total_compras
            else None,
            "pasajeros_por_compra": grupos_pasajeros,
            "categorias": extras_ventas["categorias"],
            "pagos_aprobados": aprobados,
            "pagos_rechazados": rechazados,
            "tasa_aprobacion": (Decimal(100) * aprobados / (aprobados + rechazados)).quantize(
                Decimal("0.01")
            )
            if aprobados + rechazados
            else None,
            "tiempo_pago_media": estadisticas_pagos["tiempo_medio"],
            "tiempo_pago_mediana": estadisticas_pagos["tiempo_mediana"],
            "tiempo_pago_p90": estadisticas_pagos["tiempo_p90"],
            "muestra_tiempo_pago": estadisticas_pagos["muestra_tiempo"],
            "muestra_insuficiente": (estadisticas_pagos["muestra_tiempo"] < 5),
            "compras_pendientes": extras_ventas["pendientes"],
        },
        estadisticas_cancelaciones={
            "porcentaje_reembolsos": (Decimal(100) * reembolsos / ventas_brutas).quantize(
                Decimal("0.01")
            )
            if ventas_brutas
            else None,
            "anticipacion_media": extras_anticipacion["media"],
            "anticipacion_mediana": extras_anticipacion["mediana"],
            "anticipacion_p90": extras_anticipacion["p90"],
            "muestra": extras_anticipacion["muestra"],
            "muestra_insuficiente": extras_anticipacion["muestra"] < 5,
            "por_ruta": extras_cancelaciones["rutas"],
            "recientes": extras_cancelaciones["recientes"],
        },
        operacion=_estadisticas_operacion(ocup),
        ticket_promedio=(ventas_brutas / tiquetes_vendidos).quantize(Decimal("0.01"))
        if tiquetes_vendidos
        else None,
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
    """Consulta los registros del recurso comercial solicitado."""
    return repo.ventas(db, recurso, size, (page - 1) * size)


# Servicios administrativos de clientes.


def listar_clientes(
    db: Connection,
    buscar: str | None,
    page: int,
    size: int,
) -> dict:
    """Consulta el listado administrativo de clientes."""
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
    """Recupera la informacion administrativa de un cliente."""
    return repo.detalle_cliente(db, id_cliente)


def compras_cliente(
    db: Connection,
    id_cliente: int,
    page: int,
    size: int,
) -> list[dict]:
    """Consulta las compras asociadas al cliente indicado."""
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
    """Consulta un recurso administrativo mediante paginacion."""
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


def impacto_retiro(db: Connection, recurso: str, id: int) -> dict:
    """Consulta las consecuencias del retiro de un recurso."""
    datos = repo.impacto_retiro(db, recurso, id)
    return {
        "viajes": datos["viajes"],
        "tiquetes": datos["tiquetes"],
        "bloqueado": datos["viajes"] > 0,
    }
