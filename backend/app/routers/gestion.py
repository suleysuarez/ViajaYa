"""Catálogos, asignación, despachos y reportes del administrador."""

import os
from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import IntegrityError

from app.core.clerk import administrador
from app.repositories.venta.operaciones import expirar, filas, primero
from app.routers.programacion.viajes import conexion

router = APIRouter(dependencies=[Depends(administrador)], tags=["administración"])


class Ruta(BaseModel):
    origen: str = Field(min_length=1, max_length=50)
    destino: str = Field(min_length=1, max_length=50)
    distancia_km: int = Field(gt=0, le=32767)
    duracion_estimada_min: int = Field(gt=0, le=32767)
    precio_base: Decimal = Field(ge=0)
    estado: Literal["ACTIVA", "INACTIVA"] = "ACTIVA"


class Bus(BaseModel):
    placa: str = Field(pattern=r"^[A-Z0-9]{6}$")
    modelo: str = Field(min_length=1, max_length=30)
    capacidad: int = Field(ge=1, le=255)
    estado: Literal["DISPONIBLE", "EN_SERVICIO", "EN_MANTENIMIENTO"] = "DISPONIBLE"


class Conductor(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    documento: str = Field(min_length=1, max_length=15)
    licencia: str = Field(min_length=1, max_length=20)
    estado: Literal["ACTIVO", "INACTIVO"] = "ACTIVO"


class Asignar(BaseModel):
    id_bus: int
    id_conductor: int


class Salida(Asignar):
    id_ruta: int
    fecha_salida: date
    hora_salida: time
    fecha_llegada_estimada: datetime
    precio: Decimal = Field(gt=0)


class Categoria(BaseModel):
    categoria: Literal["ESTANDAR", "PREFERENCIAL"]
    recargo: Decimal = Field(ge=0)


def guardar(db: Connection, tabla: str, datos: dict, id: int | None = None) -> dict:
    # Tabla y nombres de campos provienen exclusivamente de los routers tipados.
    if id is None:
        sql = (
            f"INSERT INTO {tabla} ({','.join(datos)}) "
            f"VALUES ({','.join(':' + k for k in datos)}) RETURNING *"
        )
    else:
        sql = (
            f"UPDATE {tabla} SET "
            + ",".join(k + "=:" + k for k in datos)
            + f" WHERE id_{tabla}=:id RETURNING *"
        )
    try:
        return primero(db, sql, **datos, id=id)
    except IntegrityError as e:
        nombre = getattr(getattr(e.orig, "diag", None), "constraint_name", "") or ""
        if nombre.startswith("ex_viaje_"):
            raise HTTPException(409, "Cruce de horarios de bus o conductor.") from e
        raise HTTPException(409, "Datos repetidos o referencia inválida.") from e


@router.get("/programacion/admin/rutas")
def listar_rutas(db: Connection = Depends(conexion)) -> list[dict]:
    return filas(db, "SELECT * FROM ruta ORDER BY id_ruta")


@router.post("/programacion/rutas", status_code=201)
def crear_ruta(datos: Ruta, db: Connection = Depends(conexion)) -> dict:
    item = guardar(db, "ruta", datos.model_dump())
    return item


@router.put("/programacion/rutas/{id}")
def editar_ruta(id: int, datos: Ruta, db: Connection = Depends(conexion)) -> dict:
    return guardar(db, "ruta", datos.model_dump(), id)


@router.delete("/programacion/rutas/{id}")
def retirar_ruta(id: int, db: Connection = Depends(conexion)) -> dict:
    return guardar(db, "ruta", {"estado": "INACTIVA"}, id)


@router.get("/programacion/admin/buses")
def listar_buses(db: Connection = Depends(conexion)) -> list[dict]:
    return filas(db, "SELECT * FROM bus ORDER BY id_bus")


@router.post("/programacion/buses", status_code=201)
def crear_bus(datos: Bus, db: Connection = Depends(conexion)) -> dict:
    item = guardar(db, "bus", datos.model_dump())
    db.execute(
        text(
            "INSERT INTO silla(id_bus,numero_silla) SELECT :id,n FROM generate_series(1,:cap) AS n"
        ),
        {"id": item["id_bus"], "cap": item["capacidad"]},
    )
    return item


@router.put("/programacion/buses/{id}")
def editar_bus(id: int, datos: Bus, db: Connection = Depends(conexion)) -> dict:
    actual = primero(db, "SELECT capacidad FROM bus WHERE id_bus=:id FOR UPDATE", id=id)
    if actual["capacidad"] != datos.capacidad:
        raise HTTPException(409, "La configuración de sillas de este bus ya existe.")
    return guardar(db, "bus", datos.model_dump(), id)


@router.delete("/programacion/buses/{id}")
def retirar_bus(id: int, db: Connection = Depends(conexion)) -> dict:
    return guardar(db, "bus", {"estado": "EN_MANTENIMIENTO"}, id)


@router.get("/programacion/admin/conductores")
def listar_conductores(db: Connection = Depends(conexion)) -> list[dict]:
    return filas(db, "SELECT * FROM conductor ORDER BY id_conductor")


@router.post("/programacion/conductores", status_code=201)
def crear_conductor(datos: Conductor, db: Connection = Depends(conexion)) -> dict:
    item = guardar(db, "conductor", datos.model_dump())
    return item


@router.put("/programacion/conductores/{id}")
def editar_conductor(id: int, datos: Conductor, db: Connection = Depends(conexion)) -> dict:
    return guardar(db, "conductor", datos.model_dump(), id)


@router.delete("/programacion/conductores/{id}")
def retirar_conductor(id: int, db: Connection = Depends(conexion)) -> dict:
    return guardar(db, "conductor", {"estado": "INACTIVO"}, id)


@router.get("/programacion/buses/{id}/sillas")
def sillas_bus(id: int, db: Connection = Depends(conexion)) -> list[dict]:
    return filas(db, "SELECT * FROM silla WHERE id_bus=:id ORDER BY numero_silla", id=id)


@router.put("/programacion/buses/{id}/sillas/{silla}")
def categoria_silla(
    id: int, silla: int, data: Categoria, db: Connection = Depends(conexion)
) -> dict:
    if (data.categoria == "PREFERENCIAL" and data.recargo <= 0) or (
        data.categoria == "ESTANDAR" and data.recargo != 0
    ):
        raise HTTPException(
            422, "Normal usa tarifa base. Premium requiere un recargo mayor que cero."
        )
    return primero(
        db,
        "UPDATE silla SET categoria=:categoria,recargo=:recargo "
        "WHERE id_bus=:id AND id_silla=:s RETURNING *",
        id=id,
        s=silla,
        **data.model_dump(),
    )


@router.get("/programacion/admin/viajes")
def viajes(db: Connection = Depends(conexion)) -> list[dict]:
    return filas(
        db,
        "SELECT v.*,r.origen,r.destino FROM viaje v JOIN ruta r USING(id_ruta) "
        "ORDER BY fecha_salida,hora_salida",
    )


def recursos(db: Connection, bus: int, conductor: int) -> None:
    primero(
        db, "SELECT id_bus FROM bus WHERE id_bus=:id AND estado='DISPONIBLE' FOR UPDATE", id=bus
    )
    primero(
        db,
        "SELECT id_conductor FROM conductor WHERE id_conductor=:id AND estado='ACTIVO' FOR UPDATE",
        id=conductor,
    )


@router.post("/programacion/viajes", status_code=201)
def programar(datos: Salida, db: Connection = Depends(conexion)) -> dict:
    recursos(db, datos.id_bus, datos.id_conductor)
    primero(db, "SELECT id_ruta FROM ruta WHERE id_ruta=:id AND estado='ACTIVA'", id=datos.id_ruta)
    ahora = db.scalar(text("SELECT timezone('America/Bogota',now())"))
    if (
        datos.fecha_llegada_estimada.tzinfo
        or datos.hora_salida.tzinfo
        or datetime.combine(datos.fecha_salida, datos.hora_salida) <= ahora
    ):
        raise HTTPException(422, "Usa un horario futuro en hora local colombiana.")
    return guardar(db, "viaje", datos.model_dump())


def editable(db: Connection, id: int) -> None:
    primero(db, "SELECT 1 FROM viaje WHERE id_viaje=:id AND estado='PROGRAMADO' FOR UPDATE", id=id)
    expirar(db, id)
    if filas(
        db,
        "SELECT 1 FROM tiquete WHERE id_viaje=:id AND estado IN ('PENDIENTE','ACTIVO') LIMIT 1",
        id=id,
    ):
        raise HTTPException(409, "El viaje tiene reservas o ventas vigentes.")


@router.patch("/programacion/viajes/{id}/asignacion")
def asignar(id: int, data: Asignar, db: Connection = Depends(conexion)) -> dict:
    editable(db, id)
    recursos(db, data.id_bus, data.id_conductor)
    return guardar(db, "viaje", data.model_dump(), id)


@router.patch("/programacion/viajes/{id}/cancelar")
def cancelar_viaje(id: int, db: Connection = Depends(conexion)) -> dict:
    editable(db, id)
    return guardar(db, "viaje", {"estado": "CANCELADO"}, id)


@router.patch("/programacion/viajes/{id}/despacho")
def despachar(
    id: int, estado: Literal["EN_CURSO", "FINALIZADO"], db: Connection = Depends(conexion)
) -> dict:
    anterior = "PROGRAMADO" if estado == "EN_CURSO" else "EN_CURSO"
    result = filas(
        db,
        """UPDATE viaje SET estado=:estado WHERE id_viaje=:id AND estado=:anterior
        AND fecha_salida+hora_salida<=timezone('America/Bogota',now()) RETURNING *""",
        id=id,
        estado=estado,
        anterior=anterior,
    )
    if not result:
        raise HTTPException(409, "Revisa el horario y el estado del despacho.")
    return result[0]


@router.get("/venta/admin/kpis")
def indicadores(desde: date, hasta: date, db: Connection = Depends(conexion)) -> dict:
    if desde > hasta:
        raise HTTPException(422, "Período inválido.")
    args = {"d": desde, "h": hasta}
    p = primero(
        db,
        "SELECT coalesce(sum(monto),0) AS ingresos FROM pago "
        "WHERE estado='APROBADO' AND fecha::date BETWEEN :d AND :h",
        **args,
    )
    c = primero(
        db,
        "SELECT count(*) AS cancelaciones,coalesce(sum(monto_reembolso),0) AS reembolsos "
        "FROM cancelacion WHERE fecha_cancelacion::date BETWEEN :d AND :h",
        **args,
    )
    demanda = filas(
        db,
        """SELECT r.origen,r.destino,count(*) AS vendidos FROM pago p
        JOIN tiquete t USING(id_compra) JOIN viaje v USING(id_viaje)
        JOIN ruta r USING(id_ruta) WHERE p.estado='APROBADO'
        AND p.fecha::date BETWEEN :d AND :h GROUP BY r.origen,r.destino ORDER BY vendidos DESC""",
        **args,
    )
    ocup = filas(
        db,
        """SELECT v.id_viaje,b.capacidad,count(t.id_tiquete) AS ocupadas,
        v.estado='PROGRAMADO' AND v.fecha_salida+v.hora_salida
            BETWEEN timezone('America/Bogota',now())
        AND timezone('America/Bogota',now())+interval '1 day' AS proximo
        FROM viaje v JOIN bus b USING(id_bus)
        LEFT JOIN tiquete t ON t.id_viaje=v.id_viaje AND t.estado='ACTIVO'
        WHERE v.estado<>'CANCELADO' AND v.fecha_salida BETWEEN :d AND :h
        GROUP BY v.id_viaje,b.capacidad""",
        **args,
    )
    vendidos = sum(r["vendidos"] for r in demanda)
    ingresos = p["ingresos"] - c["reembolsos"]
    return {
        **c,
        "ingresos": ingresos,
        "vendidos": vendidos,
        "ocupacion_por_viaje": ocup,
        "ocupacion_porcentaje": 100
        * sum(x["ocupadas"] for x in ocup)
        / max(1, sum(x["capacidad"] for x in ocup)),
        "viajes_proximos": sum(x["proximo"] for x in ocup),
        "baja_ocupacion": sum(
            x["ocupadas"] / x["capacidad"] < float(os.getenv("UMBRAL_BAJA_OCUPACION", "0.3"))
            for x in ocup
        ),
        "porcentaje_cancelaciones": 100 * c["cancelaciones"] / vendidos if vendidos else 0,
        "ingreso_promedio_por_viaje": ingresos / len(ocup) if ocup else 0,
        "demanda": demanda,
    }


@router.get("/venta/admin/{recurso}")
def ventas(
    recurso: Literal["compras", "tiquetes", "pagos", "cancelaciones"],
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=100),
    db: Connection = Depends(conexion),
) -> list[dict]:
    tabla = {
        "compras": "compra",
        "tiquetes": "tiquete",
        "pagos": "pago",
        "cancelaciones": "cancelacion",
    }[recurso]
    return filas(
        db,
        f"SELECT * FROM {tabla} ORDER BY id_{tabla} DESC LIMIT :s OFFSET :o",
        s=size,
        o=(page - 1) * size,
    )
