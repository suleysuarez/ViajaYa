"""Esquemas de entrada para la administración de ViajaYa."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field, ValidationInfo, field_validator

T = TypeVar("T")


class Ruta(BaseModel):
    """Datos para crear o actualizar una ruta de transporte."""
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
        """Rechaza destinos iguales al origen, ignorando espacios y mayusculas."""
        origen = info.data.get("origen")

        if origen is not None:
            if origen.strip().casefold() == destino.strip().casefold():
                raise ValueError("El origen y el destino deben ser diferentes.")

        return destino


class Bus(BaseModel):
    """Datos administrativos de un bus, incluida su capacidad y estado."""
    placa: str = Field(pattern=r"^[A-Z0-9]{6}$")
    modelo: str = Field(min_length=1, max_length=30)
    capacidad: int = Field(ge=1, le=255)
    estado: Literal["DISPONIBLE", "EN_SERVICIO", "EN_MANTENIMIENTO"] = "DISPONIBLE"


class Conductor(BaseModel):
    """Datos de identificacion, licencia y estado de un conductor."""
    nombre: str = Field(min_length=1, max_length=100)
    documento: str = Field(min_length=1, max_length=15)
    licencia: str = Field(min_length=1, max_length=20)
    estado: Literal["ACTIVO", "INACTIVO"] = "ACTIVO"


class Asignar(BaseModel):
    """Identificadores del bus y conductor asignados a un viaje."""
    id_bus: int
    id_conductor: int


class Salida(Asignar):
    """Datos necesarios para programar una salida de transporte."""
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
        """Rechaza horas que incluyen informacion de zona horaria."""
        if hora.tzinfo is not None:
            raise ValueError("Usa un horario futuro en hora local colombiana.")

        return hora

    @field_validator("fecha_llegada_estimada")
    @classmethod
    def validar_llegada(cls, llegada: datetime, info: ValidationInfo) -> datetime:
        """Exige una llegada sin zona horaria y posterior a la salida."""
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
    """Categoria de una silla y recargo monetario solicitado."""
    categoria: Literal["ESTANDAR", "PREFERENCIAL", "VIP"]
    recargo: Decimal = Field(
        ge=0,
        le=Decimal("99999999.99"),
        max_digits=10,
        decimal_places=2,
    )


# Esquemas para la gestión administrativa de clientes.


class ClienteResumen(BaseModel):
    """Datos de identificacion, contacto y puntos del cliente."""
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
    """Contrato de respuesta para el detalle de un cliente."""
    pass


class CompraCliente(BaseModel):
    """Resumen administrativo de una compra de cliente."""
    id_compra: int
    id_usuario: int
    fecha_compra: datetime
    total: Decimal
    puntos_ganados: int
    estado: str


class ClientesPaginados(BaseModel):
    """Listado de clientes con metadatos de paginacion."""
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
    """Datos de una ruta en los listados administrativos."""
    id_ruta: int
    origen: str
    destino: str
    distancia_km: int
    duracion_estimada_min: int
    precio_base: Decimal
    estado: str


class BusListadoOut(BaseModel):
    """Datos de un bus en los listados administrativos."""
    id_bus: int
    placa: str
    modelo: str
    capacidad: int
    estado: str


class ConductorListadoOut(BaseModel):
    """Datos de un conductor en los listados administrativos."""
    id_conductor: int
    nombre: str
    documento: str
    licencia: str
    estado: str


class ViajeListadoOut(BaseModel):
    """Datos de un viaje en los listados administrativos."""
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


# Esquemas de indicadores administrativos (tarea A1).
# Reglas de calidad D1-D6: frontend/src/pages/IndicadoresAlertas.tsx


class CalidadDatosOut(BaseModel):
    """Bloque de reglas de calidad de datos D1 a D6.

    Cada campo es el conteo de incidencias detectadas. Cero significa que la
    regla se cumple sin anomalías.
    """

    D1: int = Field(
        ge=0,
        description="Compras pendientes con pago aprobado (inconsistencia de estado).",
    )
    D2: int = Field(
        ge=0,
        description="Compras con más de un pago aprobado (duplicación de cobro).",
    )
    D3: int = Field(
        ge=0,
        description="Tiquetes activos duplicados por viaje y silla.",
    )
    D4: int = Field(
        ge=0,
        description="Tiquetes cancelados con reservas que siguen confirmadas.",
    )
    D5: int = Field(
        ge=0,
        description="Compras pagadas cuyo total no coincide con la suma de tiquetes.",
    )
    D6: int = Field(
        ge=0,
        description="Compras pagadas sin ningún pago aprobado.",
    )


class AlertaOut(BaseModel):
    """Alerta generada a partir de una regla de calidad de datos."""

    id: str = Field(description="Identificador de la regla (D1..D6).")
    titulo: str = Field(description="Título legible de la regla.")
    count: int = Field(ge=0, description="Cantidad de incidencias detectadas.")
    estado: str = Field(description="Estado de la alerta: 'ok', 'warning' o 'danger'.")
    mensaje: str = Field(description="Mensaje descriptivo para el frontend.")


class DesgloseTemporalItem(BaseModel):
    """Ítem de desglose temporal de indicadores (agrupación día/semana/mes)."""

    periodo: str = Field(description="Etiqueta del período (fecha, semana o mes).")
    ventas_brutas: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ventas brutas del subperíodo (COP).",
    )
    reembolsos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Reembolsos del subperíodo (COP).",
    )
    ingresos_netos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ingresos netos del subperíodo (COP).",
    )
    vendidos: int = Field(ge=0, description="Tiquetes activos vendidos en el subperíodo.")

    viajes_programados: int = 0
    viajes_despachados: int = 0
    capacidad_total: int = 0
    asientos_ocupados: int = 0
    ocupacion_porcentaje: Decimal | None = None
    cumplimiento_despacho: Decimal | None = None

    compras_creadas: int = 0
    compras_pagadas: int = 0
    conversion_compras: Decimal | None = None
    ticket_promedio: Decimal | None = None
    pagos_aprobados: int = 0
    pagos_rechazados: int = 0
    tasa_aprobacion: Decimal | None = None

    cancelaciones: int = 0
    porcentaje_cancelaciones: Decimal | None = None

    clientes_activos: int = 0
    clientes_nuevos: int = 0
    compras_clientes: int = 0
    puntos_otorgados: int = 0
    puntos_promedio_compra: Decimal | None = None


class DesgloseEntidadItem(BaseModel):
    """Ítem de desglose por entidad (ruta, bus o conductor)."""

    id: int | None = Field(
        default=None,
        description="Identificador de la entidad (puede ser nulo para totales).",
    )
    nombre: str = Field(description="Nombre o etiqueta de la entidad.")
    ventas_brutas: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ventas brutas de la entidad (COP).",
    )
    reembolsos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Reembolsos de la entidad (COP).",
    )
    ingresos_netos: Decimal = Field(
        max_digits=14,
        decimal_places=2,
        description="Ingresos netos de la entidad (COP).",
    )
    vendidos: int = Field(ge=0, description="Tiquetes activos vendidos de la entidad.")


class OcupacionViajeOut(BaseModel):
    """Capacidad, ocupacion y proximidad de un viaje."""
    id_viaje: int
    capacidad: int = Field(ge=0)
    ocupadas: int = Field(ge=0)
    proximo: bool


class DemandaHorariaOut(BaseModel):
    """Cantidad de tiquetes vendidos por dia y hora."""
    dia: int = Field(ge=1, le=7)
    hora: int = Field(ge=0, le=23)
    vendidos: int = Field(ge=0)


class DistribucionReembolsoOut(BaseModel):
    """Cantidad y monto de cancelaciones por tramo de reembolso."""
    tramo: Literal["90%", "50%", "0%"]
    cantidad: int = Field(ge=0)
    monto: Decimal = Decimal(0)


class EtapaPagoOut(BaseModel):
    """Cantidad de registros en una etapa del embudo de pagos."""
    etapa: str
    cantidad: int = Field(ge=0)


class ParetoRutaOut(BaseModel):
    """Ventas por ruta y porcentaje acumulado del analisis Pareto."""
    origen: str
    destino: str
    vendidos: int = Field(ge=0)
    acumulado: Decimal = Field(
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )


class OcupacionRutaOut(BaseModel):
    """Ocupacion promedio y tamano de muestra por ruta."""
    id_ruta: int
    origen: str
    destino: str
    viajes: int = Field(ge=0)
    ocupacion_promedio: Decimal | None = None
    muestra_insuficiente: bool


class EstadisticasOperacionOut(BaseModel):
    """Indicadores de despacho y estadisticas de ocupacion de viajes."""
    viajes_programados: int = 0
    viajes_despachados: int = 0
    cumplimiento_despacho: Decimal | None = None
    ocupacion_media: Decimal | None = None
    ocupacion_mediana: Decimal | None = None
    ocupacion_p90: Decimal | None = None
    muestra: int = 0
    muestra_insuficiente: bool = True
    ocupacion_por_ruta: list[OcupacionRutaOut] = Field(
        default_factory=list,
    )


class PasajerosCompraOut(BaseModel):
    """Distribucion de compras segun cantidad de pasajeros."""
    pasajeros: int
    compras: int


class CategoriaVentaOut(BaseModel):
    """Cantidad de ventas y recargo promedio por categoria."""
    categoria: str
    cantidad: int
    recargo_promedio: Decimal | None = None


class CompraPendienteOut(BaseModel):
    """Cantidad, valor y antiguedad de compras por estado."""
    estado: str
    cantidad: int
    valor: Decimal
    antiguedad_horas: Decimal | None = None


class EstadisticasVentasOut(BaseModel):
    """Estadisticas de pasajeros, categorias, pagos y compras pendientes."""
    pasajeros_promedio: Decimal | None = None
    pasajeros_por_compra: list[PasajerosCompraOut] = Field(
        default_factory=list,
    )
    categorias: list[CategoriaVentaOut] = Field(
        default_factory=list,
    )
    pagos_aprobados: int = 0
    pagos_rechazados: int = 0
    tasa_aprobacion: Decimal | None = None
    tiempo_pago_media: Decimal | None = None
    tiempo_pago_mediana: Decimal | None = None
    tiempo_pago_p90: Decimal | None = None
    muestra_tiempo_pago: int = 0
    muestra_insuficiente: bool = True
    compras_pendientes: list[CompraPendienteOut] = Field(
        default_factory=list,
    )


class CancelacionesRutaOut(BaseModel):
    """Cantidad y monto de cancelaciones por ruta."""
    id_ruta: int
    origen: str
    destino: str
    cantidad: int
    monto: Decimal


class CancelacionRecienteOut(BaseModel):
    """Detalle de una cancelacion reciente con su ruta y reembolso."""
    id_cancelacion: int
    fecha_cancelacion: datetime
    horas_anticipacion: int
    porcentaje_reembolso: int
    monto_reembolso: Decimal
    id_ruta: int
    origen: str
    destino: str


class EstadisticasCancelacionesOut(BaseModel):
    """Estadisticas de anticipacion, reembolsos y cancelaciones por ruta."""
    porcentaje_reembolsos: Decimal | None = None
    anticipacion_media: Decimal | None = None
    anticipacion_mediana: Decimal | None = None
    anticipacion_p90: Decimal | None = None
    muestra: int = 0
    muestra_insuficiente: bool = True
    por_ruta: list[CancelacionesRutaOut] = Field(
        default_factory=list,
    )
    recientes: list[CancelacionRecienteOut] = Field(
        default_factory=list,
    )


class ComprasClienteOut(BaseModel):
    """Distribucion de clientes por cantidad de compras."""
    compras: int
    clientes: int


class EstadisticasClientesOut(BaseModel):
    """Indicadores de actividad, recurrencia, compras y puntos de clientes."""
    activos: int = 0
    compras_pagadas: int = 0
    compras_promedio: Decimal | None = None
    compras_mediana: Decimal | None = None
    distribucion_compras: list[ComprasClienteOut] = Field(
        default_factory=list,
    )
    recurrencia: Decimal | None = None
    muestra_recurrencia: int = 0
    nuevos: int = 0
    puntos_otorgados: int = 0
    puntos_promedio_compra: Decimal | None = None
    saldo_puntos_total: int = 0
    saldo_puntos_media: Decimal | None = None
    saldo_puntos_mediana: Decimal | None = None
    muestra_saldos: int = 0
    muestra_insuficiente: bool = True


class EstadisticasAsistenteOut(BaseModel):
    """Metricas agregadas de solicitudes, consultas, limites e historial."""
    solicitudes: int = 0
    consultas: int = 0
    rechazadas: int = 0
    usuarios_unicos: int = 0
    consultas_media: Decimal | None = None
    consultas_mediana: Decimal | None = None
    consultas_p90: Decimal | None = None
    tasa_limite: Decimal | None = None
    conversaciones: int = 0
    mensajes: int = 0
    mensajes_promedio: Decimal | None = None
    muestra_insuficiente: bool = True
    retencion_horas: int = 24
    alcance: str = "GLOBAL"
    historial_limitado: bool = True


class IntervaloHistogramaOut(BaseModel):
    """Intervalo numerico y frecuencia de un histograma."""
    desde: Decimal
    hasta: Decimal
    cantidad: int = Field(ge=0)


class EstadisticaDescriptivaOut(BaseModel):
    """Resumen descriptivo con dispersion, percentiles e histograma."""
    n: int = Field(ge=0)
    media: Decimal | None = None
    mediana: Decimal | None = None
    desviacion_estandar: Decimal | None = None
    minimo: Decimal | None = None
    maximo: Decimal | None = None
    p25: Decimal | None = None
    p75: Decimal | None = None
    p90: Decimal | None = None
    muestra_insuficiente: bool = True
    histograma: list[IntervaloHistogramaOut] = Field(
        default_factory=list,
    )


class SerieAsistenteItem(BaseModel):
    """Metricas del asistente agrupadas por periodo."""
    periodo: str
    solicitudes: int = 0
    consultas: int = 0
    rechazadas: int = 0
    usuarios_unicos: int = 0
    tasa_limite: Decimal | None = None


class IndicadoresOut(BaseModel):
    """Respuesta completa de indicadores del período (GET /venta/admin/indicadores).

    Incluye las cifras oficiales de ingresos, demanda, ocupación, cancelaciones,
    desgloses temporales y por entidad, y el bloque de calidad de datos con
    sus alertas asociadas.
    """

    # Cifras oficiales de ingresos (regla acordada con QA).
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
        description="Ingresos netos entre viajes con ventas; 0 si no hay viajes (COP).",
    )

    # Demanda y ocupación.
    vendidos: int = Field(
        ge=0,
        description="Tiquetes activos vendidos en el período.",
    )
    ocupacion_porcentaje: Decimal = Field(
        max_digits=6,
        decimal_places=2,
        description="Ocupación ponderada del período (%).",
    )
    viajes_proximos: int = Field(
        ge=0,
        description="Viajes programados para salir en las próximas 24 h.",
    )
    baja_ocupacion: int = Field(
        ge=0,
        description="Viajes con ocupación por debajo del umbral configurado.",
    )

    tiquetes_vendidos: int = Field(ge=0)
    ticket_promedio: Decimal | None = None
    estadisticas_descriptivas: dict[str, EstadisticaDescriptivaOut | None] = Field(
        default_factory=dict
    )

    estadisticas_clientes: EstadisticasClientesOut = Field(
        default_factory=EstadisticasClientesOut,
    )
    estadisticas_asistente: EstadisticasAsistenteOut | None = None
    serie_asistente: list[SerieAsistenteItem] = Field(default_factory=list)

    estadisticas_ventas: EstadisticasVentasOut = Field(
        default_factory=EstadisticasVentasOut,
    )
    estadisticas_cancelaciones: EstadisticasCancelacionesOut = Field(
        default_factory=EstadisticasCancelacionesOut,
    )
    operacion: EstadisticasOperacionOut = Field(
        default_factory=EstadisticasOperacionOut,
    )

    capacidad_total: int = Field(ge=0)
    asientos_ocupados: int = Field(ge=0)
    ocupacion_por_viaje: list[OcupacionViajeOut] = Field(
        default_factory=list,
    )

    # Cancelaciones.
    cancelaciones: int = Field(ge=0, description="Número de cancelaciones en el período.")
    porcentaje_cancelaciones: Decimal = Field(
        max_digits=6,
        decimal_places=2,
        description=(
            "Porcentaje de tiquetes vendidos en el periodo "
            "y cancelados hasta la fecha final (%)."
        ),
    )

    # Desgloses.
    pareto_rutas: list[ParetoRutaOut] = Field(
        default_factory=list,
    )

    compras_creadas: int = Field(ge=0)
    compras_pagadas: int = Field(ge=0)
    conversion_compras: Decimal = Field(
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )
    embudo_pagos: list[EtapaPagoOut] = Field(
        default_factory=list,
    )

    distribucion_reembolsos: list[DistribucionReembolsoOut] = Field(
        default_factory=list,
    )

    demanda_horaria: list[DemandaHorariaOut] = Field(
        default_factory=list,
    )

    demanda_por_ruta: list[DesgloseEntidadItem] = Field(
        default_factory=list,
        description="Vendidos agrupados por ruta de origen-destino.",
    )
    desglose_temporal: list[DesgloseTemporalItem] = Field(
        default_factory=list,
        description="Serie temporal de ingresos según agrupación (día/semana/mes).",
    )

    # Calidad de datos y alertas.
    calidad_datos: CalidadDatosOut = Field(
        default_factory=CalidadDatosOut,
        description="Resultados de las reglas de calidad de datos D1 a D6.",
    )
    alertas: list[AlertaOut] = Field(
        default_factory=list,
        description="Alertas generadas a partir de las reglas de calidad que fallan.",
    )
