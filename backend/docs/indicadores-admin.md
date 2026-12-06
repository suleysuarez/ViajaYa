# Indicadores administrativos (tarea A1)

Endpoint para el dashboard de administración: `GET /venta/admin/indicadores`.

Requiere rol `ADMINISTRADOR`.

## Endpoint

```
GET /venta/admin/indicadores?desde=AAAA-MM-DD&hasta=AAAA-MM-DD
```

## Query params

| Parámetro | Tipo | Requisitos | Descripción |
|-----------|------|------------|-------------|
| `desde` | date | requerido | Fecha de inicio del período (inclusive). |
| `hasta` | date | requerido | Fecha de fin del período (inclusive). Debe ser >= `desde`. |
| `id_ruta` | integer | `>= 1`, opcional | Filtra por ruta. |
| `id_bus` | integer | `>= 1`, opcional | Filtra por bus. |
| `id_conductor` | integer | `>= 1`, opcional | Filtra por conductor. |
| `agrupacion` | string | `dia` \| `semana` \| `mes`, opcional | Agrupación temporal de la serie de ingresos. Si se omite, no se devuelve `desglose_temporal`. |

## Fórmula oficial de ingresos (regla acordada con QA)

- **Ventas brutas**: suma de `tiquete.valor` (incluye recargo de silla) de tiquetes
  en estado `ACTIVO` o `CANCELADO` pertenecientes a compras en estado `PAGADA`
  con pago `APROBADO`, filtrados por la fecha del pago aprobado dentro del
  período. Se excluyen compras `PENDIENTE`, `EXPIRADA` o `RECHAZADA`, y
  tiquetes `PENDIENTE` o `ANULADO`.
- **Reembolsos**: suma de `cancelacion.monto_reembolso` filtrados por la fecha
  de cancelación dentro del período.
- **Ingresos netos**: `ventas_brutas - reembolsos`. Puede ser negativo si en el
  período hay reembolsos de ventas anteriores; nunca se fuerza a cero.
- **Puntos**: los puntos redimidos no se restan de los ingresos.
- **Ingreso promedio por viaje**: `ingresos_netos / viajes_con_ventas_en_el_período`;
  si no hay viajes con ventas, se devuelve `0` (evita división por cero).

## Corrección de demanda

`demanda_periodo` cuenta `DISTINCT t.id_tiquete` con `t.estado = 'ACTIVO'` y
compra `PAGADA`, evitando multiplicar resultados cuando existan pagos
duplicados para la misma compra.

## Estructura de respuesta

```json
{
  "ventas_brutas": "100000.00",
  "reembolsos": "10000.00",
  "ingresos_netos": "90000.00",
  "ingreso_promedio_por_viaje": "45000.00",
  "vendidos": 2,
  "ocupacion_porcentaje": "75.00",
  "viajes_proximos": 1,
  "baja_ocupacion": 0,
  "cancelaciones": 1,
  "porcentaje_cancelaciones": "50.00",
  "demanda_por_ruta": [
    {
      "id": 1,
      "nombre": "Bogotá - Cúcuta",
      "ventas_brutas": "100000.00",
      "reembolsos": "10000.00",
      "ingresos_netos": "90000.00",
      "vendidos": 2
    }
  ],
  "desglose_temporal": [
    {
      "periodo": "2027-02-01",
      "ventas_brutas": "100000.00",
      "reembolsos": "10000.00",
      "ingresos_netos": "90000.00",
      "vendidos": 2
    }
  ],
  "calidad_datos": {
    "D1": 0,
    "D2": 0,
    "D3": 0,
    "D4": 0,
    "D5": 0,
    "D6": 0
  },
  "alertas": []
}
```

### Campos principales

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `ventas_brutas` | string (decimal) | Ventas brutas del período (COP). |
| `reembolsos` | string (decimal) | Reembolsos del período (COP). |
| `ingresos_netos` | string (decimal) | Ingresos netos = ventas_brutas - reembolsos (COP). |
| `ingreso_promedio_por_viaje` | string (decimal) | Ingreso promedio por viaje con ventas (COP). |
| `vendidos` | integer | Tiquetes activos vendidos (sin duplicación). |
| `ocupacion_porcentaje` | string (decimal) | Ocupación ponderada (%). |
| `viajes_proximos` | integer | Viajes para salir en las próximas 24 h. |
| `baja_ocupacion` | integer | Viajes con ocupación bajo el umbral. |
| `cancelaciones` | integer | Número de cancelaciones en el período. |
| `porcentaje_cancelaciones` | string (decimal) | % de tiquetes vendidos en el periodo y cancelados hasta la fecha final. |

### `calidad_datos` (reglas D1-D6)

| Campo | Título | Descripción |
|-------|--------|-------------|
| `D1` | Compras pendientes con pago aprobado | Compras `PENDIENTE` con pago `APROBADO`. |
| `D2` | Pagos aprobados duplicados | Compras con más de un pago `APROBADO`. |
| `D3` | Tiquetes duplicados por viaje y silla | Tiquetes `ACTIVO` duplicados mismo viaje+silla. |
| `D4` | Reservas confirmadas de tiquetes cancelados | Tiquetes en estado `CANCELADO`. |
| `D5` | Totales de compra descuadrados | Compras `PAGADA` cuyo total ≠ suma de tiquetes. |
| `D6` | Compras pagadas sin pago aprobado | Compras `PAGADA` sin ningún pago `APROBADO`. |

### `alertas`

Lista de alertas para reglas con `count > 0`. Cada alerta tiene:
- `id`: identificador de la regla (D1..D6).
- `titulo`: título legible.
- `count`: cantidad de incidencias.
- `estado`: `"ok"`, `"warning"` (solo D4) o `"danger"` (resto).
- `mensaje`: texto descriptivo.

### Códigos de respuesta

| Código | Significado |
|--------|-------------|
| 200 | Éxito, devuelve el objeto de indicadores. |
| 403 | Usuario no es administrador. |
| 422 | `desde` > `hasta`, o parámetros fuera de rango. |

## Ejemplos de llamada

Indicadores de febrero sin filtros:

```
GET /venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28
```

Con filtros de ruta y bus, agrupados por semana:

```
GET /venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28&id_ruta=1&id_bus=2&agrupacion=semana
```

## Implementación (capa backend)

- `app/routers/gestion.py`: endpoint `GET /venta/admin/indicadores` con
  `response_model=IndicadoresOut`.
- `app/services/gestion.py::indicadores_avanzados`: ensambla todos los KPIs,
  aplica la fórmula oficial, calcula calidad de datos y genera alertas.
- `app/repositories/gestion.py`: consultas SQL parametrizadas para
  `ventas_brutas_periodo`, `viajes_con_ventas_periodo`, `demanda_periodo`
  (corregido con DISTINCT), `cancelaciones_periodo`, `ocupacion_periodo`,
  desgloses temporales y por entidad, y reglas D1-D6.
- `app/schemas/gestion.py`: `IndicadoresOut`, `CalidadDatosOut`, `AlertaOut`,
  `DesgloseTemporalItem`, `DesgloseEntidadItem`.

## Endpoint relacionado

`GET /venta/admin/kpis` devuelve solo las cuatro cifras oficiales de ingresos
(`ventas_brutas`, `reembolsos`, `ingresos_netos`, `ingreso_promedio_por_viaje`)
en el esquema `KPIsOut`.
