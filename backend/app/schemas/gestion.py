"""Esquemas de entrada para la administración de ViajaYa."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field, ValidationInfo, field_validator

T = TypeVar("T")


class Ruta(BaseModel):
    origen: str = Field(min_length=1, max_length=50)
    destino: str = Field(min_length=1, max_length=50)
    distancia_km: int = Field(gt=0, le=32767)
    duracion_estimada_min: int = Field(gt=0, le=32767)
    precio_base: Decimal = Field(
        ge=0,
        le=Decimal("99999999.99"),
        max_digits=10,
        decimal_places=2,
    )
    estado: Literal["ACTIVA", "INACTIVA"] = "ACTIVA"

    @field_validator("destino")
    @classmethod
    def validar_destino(cls, destino: str, info: ValidationInfo) -> str:
        origen = info.data.get("origen")

        if origen is not None:
            if origen.strip().casefold() == destino.strip().casefold():
                raise ValueError("El origen y el destino deben ser diferentes.")

        return destino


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
    precio: Decimal = Field(
        gt=0,
        le=Decimal("99999999.99"),
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("hora_salida")
    @classmethod
    def validar_hora_local(cls, hora: time) -> time:
        if hora.tzinfo is not None:
            raise ValueError("Usa un horario futuro en hora local colombiana.")

        return hora

    @field_validator("fecha_llegada_estimada")
    @classmethod
    def validar_llegada(cls, llegada: datetime, info: ValidationInfo) -> datetime:
        if llegada.tzinfo is not None:
            raise ValueError("Usa un horario futuro en hora local colombiana.")

        fecha = info.data.get("fecha_salida")
        hora = info.data.get("hora_salida")

        if fecha is not None and hora is not None:
            salida = datetime.combine(fecha, hora)

            if llegada <= salida:
                raise ValueError(
                    "La fecha de llegada debe ser posterior a la fecha y hora de salida."
                )

        return llegada


class Categoria(BaseModel):
    categoria: Literal["ESTANDAR", "PREFERENCIAL"]
    recargo: Decimal = Field(
        ge=0,
        le=Decimal("99999999.99"),
        max_digits=10,
        decimal_places=2,
    )


# Esquemas para la gestión administrativa de clientes.


class ClienteResumen(BaseModel):
    id_usuario: int
    nombre: str
    apellido: str
    correo: str
    tipo_documento: str | None
    num_documento: str | None
    telefono: str | None
    fecha_registro: datetime
    puntos_acumulados: int


class ClienteDetalle(ClienteResumen):
    pass


class CompraCliente(BaseModel):
    id_compra: int
    id_usuario: int
    fecha_compra: datetime
    total: Decimal
    puntos_ganados: int
    estado: str


class ClientesPaginados(BaseModel):
    clientes: list[ClienteResumen]
    total: int
    page: int
    size: int
    total_paginas: int


# Indicadores financieros del período (tarea B4: fórmula oficial de ingresos).
# Reglas completas: docs/kpis-ingresos.md


class KPIsOut(BaseModel):
    """Cifras oficiales de ingresos de un período.

    Ventas brutas: suma de ``tiquete.valor`` (incluye recargo de silla) de
    tiquetes en estado ``ACTIVO`` o ``CANCELADO`` pertenecientes a compras
    ``PAGADA`` con pago ``APROBADO``, filtrados por la fecha del pago aprobado
    dentro del período. Se excluyen compras ``PENDIENTE``, ``EXPIRADA`` o
    ``RECHAZADA``, y tiquetes ``PENDIENTE`` o ``ANULADO``.
    Reembolsos: suma de ``cancelacion.monto_reembolso`` filtrados por la fecha
    de cancelación dentro del período.
    Ingresos netos: ``ventas_brutas - reembolsos``; puede ser negativo si en
    el período hay reembolsos de ventas anteriores y nunca se fuerza a cero.
    Los puntos redimidos no se restan de los ingresos.
    Ingreso promedio por viaje: ``ingresos_netos / viajes con ventas en el
    período``; se devuelve ``0`` cuando no hay viajes con ventas (no hay
    división por cero).
    """

    ventas_brutas: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ventas brutas del período (COP).",
    )
    reembolsos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Reembolsos del período (COP).",
    )
    ingresos_netos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ingresos netos = ventas_brutas - reembolsos (COP).",
    )
    ingreso_promedio_por_viaje: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ingresos netos entre viajes con ventas en el período; 0 si no hay (COP).",
    )


# Esquemas de respuesta para listados administrativos paginados (M13b).
# Estos ítems coinciden con las columnas devueltas por repo.listar_paginado.


class RutaListadoOut(BaseModel):
    id_ruta: int
    origen: str
    destino: str
    distancia_km: int
    duracion_estimada_min: int
    precio_base: Decimal
    estado: str


class BusListadoOut(BaseModel):
    id_bus: int
    placa: str
    modelo: str
    capacidad: int
    estado: str


class ConductorListadoOut(BaseModel):
    id_conductor: int
    nombre: str
    documento: str
    licencia: str
    estado: str


class ViajeListadoOut(BaseModel):
    id_viaje: int
    id_ruta: int
    id_bus: int
    id_conductor: int
    fecha_salida: date
    hora_salida: time
    fecha_llegada_estimada: datetime
    precio: Decimal
    estado: str
    origen: str | None = None
    destino: str | None = None


class PaginadoListOut(BaseModel, Generic[T]):
    """Respuesta paginada de un listado administrativo.

    Atributos:
        registros: ítems de la página solicitada (tipo según el recurso).
        total: total de registros que coinciden con los filtros.
        page: página actual (1-based).
        size: cantidad de registros por página.
        total_paginas: total de páginas calculado como ceil(total / size).
        estados: valores distintos de `estado` entre los registros filtrados,
            útiles para filtros de frontend.
    """

    registros: list[T]
    total: int
    page: int
    size: int
    total_paginas: int
    estados: list[str]
