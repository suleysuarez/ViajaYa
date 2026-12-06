"""Endpoints HTTP del módulo administrativo de ViajaYa."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Connection

from app.core.clerk import administrador
from app.routers.programacion.viajes import conexion
from app.schemas.gestion import (
    Asignar,
    Bus,
    Categoria,
    ClienteDetalle,
    ClientesPaginados,
    CompraCliente,
    Conductor,
    IndicadoresOut,
    KPIsOut,
    PaginadoListOut,
    Ruta,
    Salida,
)
from app.services import gestion as service

router = APIRouter(dependencies=[Depends(administrador)], tags=["administración"])


@router.get("/programacion/admin/rutas")
def listar_rutas(db: Connection = Depends(conexion)) -> list[dict]:
    """Lista las rutas para el administrador."""
    return service.listar_rutas(db)


@router.post("/programacion/rutas", status_code=201)
def crear_ruta(datos: Ruta, db: Connection = Depends(conexion)) -> dict:
    """Registra una nueva ruta de transporte."""
    return service.crear_ruta(db, datos)


@router.put("/programacion/rutas/{id}")
def editar_ruta(id: int, datos: Ruta, db: Connection = Depends(conexion)) -> dict:
    """Actualiza una ruta existente."""
    return service.editar_ruta(db, id, datos)


@router.delete("/programacion/rutas/{id}")
def retirar_ruta(id: int, db: Connection = Depends(conexion)) -> dict:
    """Solicita el retiro de una ruta."""
    return service.retirar_ruta(db, id)


@router.get("/programacion/admin/buses")
def listar_buses(db: Connection = Depends(conexion)) -> list[dict]:
    """Lista los buses para la gestion administrativa."""
    return service.listar_buses(db)


@router.post("/programacion/buses", status_code=201)
def crear_bus(datos: Bus, db: Connection = Depends(conexion)) -> dict:
    """Registra un bus y su configuracion inicial de sillas."""
    return service.crear_bus(db, datos)


@router.put("/programacion/buses/{id}")
def editar_bus(id: int, datos: Bus, db: Connection = Depends(conexion)) -> dict:
    """Actualiza la informacion de un bus."""
    return service.editar_bus(db, id, datos)


@router.delete("/programacion/buses/{id}")
def retirar_bus(id: int, db: Connection = Depends(conexion)) -> dict:
    """Solicita el retiro de un bus de la operacion."""
    return service.retirar_bus(db, id)


@router.get("/programacion/admin/conductores")
def listar_conductores(db: Connection = Depends(conexion)) -> list[dict]:
    """Lista los conductores registrados."""
    return service.listar_conductores(db)


@router.post("/programacion/conductores", status_code=201)
def crear_conductor(datos: Conductor, db: Connection = Depends(conexion)) -> dict:
    """Registra un conductor."""
    return service.crear_conductor(db, datos)


@router.put("/programacion/conductores/{id}")
def editar_conductor(id: int, datos: Conductor, db: Connection = Depends(conexion)) -> dict:
    """Actualiza los datos de un conductor."""
    return service.editar_conductor(db, id, datos)


@router.delete("/programacion/conductores/{id}")
def retirar_conductor(id: int, db: Connection = Depends(conexion)) -> dict:
    """Desactiva un conductor."""
    return service.retirar_conductor(db, id)


@router.get("/programacion/buses/{id}/sillas")
def sillas_bus(id: int, db: Connection = Depends(conexion)) -> list[dict]:
    """Consulta la configuracion de sillas del bus."""
    return service.sillas_bus(db, id)


@router.put("/programacion/buses/{id}/sillas/{silla}")
def categoria_silla(
    id: int, silla: int, data: Categoria, db: Connection = Depends(conexion)
) -> dict:
    """Actualiza la categoria y el recargo de una silla."""
    return service.categoria_silla(db, id, silla, data)


@router.get("/programacion/admin/viajes")
def viajes(db: Connection = Depends(conexion)) -> list[dict]:
    """Lista los viajes para el administrador."""
    return service.viajes(db)


@router.post("/programacion/viajes", status_code=201)
def programar(datos: Salida, db: Connection = Depends(conexion)) -> dict:
    """Registra un nuevo viaje programado."""
    return service.programar(db, datos)


@router.patch("/programacion/viajes/{id}/asignacion")
def asignar(id: int, data: Asignar, db: Connection = Depends(conexion)) -> dict:
    """Solicita el cambio de bus y conductor de un viaje."""
    return service.asignar(db, id, data)


@router.patch("/programacion/viajes/{id}/cancelar")
def cancelar_viaje(id: int, db: Connection = Depends(conexion)) -> dict:
    """Solicita la cancelacion administrativa de un viaje."""
    return service.cancelar_viaje(db, id)


@router.patch("/programacion/viajes/{id}/despacho")
def despachar(
    id: int, estado: Literal["EN_CURSO", "FINALIZADO"], db: Connection = Depends(conexion)
) -> dict:
    """Actualiza el estado de despacho de un viaje."""
    return service.despachar(db, id, estado)


@router.get("/venta/admin/kpis", response_model=KPIsOut)
def indicadores(
    desde: date, hasta: date, db: Connection = Depends(conexion)
) -> KPIsOut:
    """Consulta los indicadores financieros del periodo."""
    return service.indicadores(db, desde, hasta)


@router.get(
    "/venta/admin/indicadores",
    response_model=IndicadoresOut,
)
def indicadores_avanzados(
    desde: date,
    hasta: date,
    id_ruta: int | None = Query(None, ge=1),
    id_bus: int | None = Query(None, ge=1),
    id_conductor: int | None = Query(None, ge=1),
    agrupacion: Literal["dia", "semana", "mes"] | None = Query(
        None, description="Agrupación temporal: dia, semana o mes."
    ),
    estado_viaje: Literal[
        "PROGRAMADO", "EN_CURSO", "FINALIZADO", "CANCELADO"
    ] | None = None,
    estado_compra: Literal[
        "PENDIENTE", "PAGADA", "EXPIRADA", "RECHAZADA"
    ] | None = None,
    db: Connection = Depends(conexion),
) -> IndicadoresOut:
    """Consulta los indicadores administrativos con filtros y agrupacion temporal."""
    return service.indicadores_avanzados(
        db, desde, hasta, id_ruta, id_bus, id_conductor, agrupacion,
        estado_viaje, estado_compra
    )


@router.get("/venta/admin/{recurso}")
def ventas(
    recurso: Literal["compras", "tiquetes", "pagos", "cancelaciones"],
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    """Consulta los registros comerciales del recurso solicitado."""
    return service.ventas(db, recurso, page, size)


# Endpoints administrativos de clientes.


@router.get(
    "/acceso/admin/clientes",
    response_model=ClientesPaginados,
    summary="Listar y buscar clientes",
)
def listar_clientes(
    buscar: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(20, ge=1, le=100),
    db: Connection = Depends(conexion),
):
    """Consulta el listado administrativo de clientes."""
    return service.listar_clientes(db, buscar, page, size)


@router.get(
    "/acceso/admin/clientes/{id}",
    response_model=ClienteDetalle,
    summary="Consultar detalle y puntos del cliente",
)
def detalle_cliente(
    id: int,
    db: Connection = Depends(conexion),
):
    """Consulta el detalle de un cliente."""
    return service.detalle_cliente(db, id)


@router.get(
    "/acceso/admin/clientes/{id}/compras",
    response_model=list[CompraCliente],
    summary="Consultar historial de compras del cliente",
)
def compras_cliente(
    id: int,
    page: int = Query(1, ge=1, le=10000),
    size: int = Query(20, ge=1, le=100),
    db: Connection = Depends(conexion),
):
    """Consulta el historial de compras de un cliente."""
    return service.compras_cliente(db, id, page, size)



# M13: endpoint independiente para listados paginados.

@router.get(
    "/programacion/admin/listados/{recurso}",
    response_model=PaginadoListOut,
)
def listar_paginado(
    recurso: Literal["rutas", "buses", "conductores", "viajes"],
    buscar: str | None = Query(None, max_length=100),
    estado: str | None = Query(None, max_length=50),
    page: int = Query(1, ge=1, description="Página actual (1-based)."),
    size: int = Query(
        20,
        ge=1,
        le=100,
        description="Registros por página (máximo 100).",
    ),
    db: Connection = Depends(conexion),
) -> dict:
    """Consulta listados administrativos paginados."""
    return service.listar_paginado(
        db, recurso, buscar, estado, page, size
    )



@router.get("/venta/admin/indicadores/exportar")
def exportar_indicadores(
    formato: Literal["pdf", "xlsx"],
    desde: date,
    hasta: date,
    id_ruta: int | None = Query(None, ge=1),
    id_bus: int | None = Query(None, ge=1),
    id_conductor: int | None = Query(None, ge=1),
    agrupacion: Literal["dia", "semana", "mes"] = "dia",
    estado_viaje: Literal[
        "PROGRAMADO", "EN_CURSO", "FINALIZADO", "CANCELADO"
    ] | None = None,
    estado_compra: Literal[
        "PENDIENTE", "PAGADA", "EXPIRADA", "RECHAZADA"
    ] | None = None,
    db: Connection = Depends(conexion),
):
    """Genera una exportacion de indicadores administrativos."""
    from fastapi import Response

    from app.services.indicadores_export import generar_indicadores

    resultado = service.indicadores_avanzados(
        db, desde, hasta, id_ruta, id_bus,
        id_conductor, agrupacion,
        estado_viaje=estado_viaje,
        estado_compra=estado_compra,
    )

    filtros = {
        "Desde": str(desde),
        "Hasta": str(hasta),
        "Ruta": id_ruta or "Todas",
        "Bus": id_bus or "Todos",
        "Conductor": id_conductor or "Todos",
        "Estado viaje": estado_viaje or "Todos",
        "Estado compra": estado_compra or "Todos",
        "Agrupacion": agrupacion,
        "Alcance": "Calidad de datos y asistente globales",
    }

    content = generar_indicadores(resultado, formato, filtros)

    media = (
        "application/pdf"
        if formato == "pdf"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    filename = f"ViajaYa-Indicadores-{desde}-{hasta}.{formato}"

    return Response(
        content,
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/programacion/admin/impacto-retiro/{recurso}/{id}")
def impacto_retiro(
    recurso: Literal["rutas", "buses"],
    id: int,
    db: Connection = Depends(conexion),
) -> dict:
    """Consulta el impacto del retiro de un recurso."""
    return service.impacto_retiro(db, recurso, id)
