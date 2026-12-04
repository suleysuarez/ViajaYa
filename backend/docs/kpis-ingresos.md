# Regla oficial de ingresos y KPIs (tarea B4)

Endpoint: `GET /venta/admin/kpis?desde=AAAA-MM-DD&hasta=AAAA-MM-DD` (rol `ADMINISTRADOR`).

## Cifras de respuesta

El endpoint devuelve las tres cifras por separado, para que el frontend muestre el detalle:

| Campo | Significado |
|---|---|
| `ventas_brutas` | Ventas brutas del período (COP). |
| `reembolsos` | Reembolsos del período (COP). |
| `ingresos_netos` | Ingresos netos del período = `ventas_brutas - reembolsos` (COP). |
| `ingreso_promedio_por_viaje` | Ingreso promedio por viaje con ventas en el período (COP). |

## Ventas brutas

Suma de `tiquete.valor` (que ya incluye el recargo de silla) de tiquetes en
estado `ACTIVO` o `CANCELADO` pertenecientes a compras en estado `PAGADA`,
filtrados por la fecha del pago aprobado (`pago.estado = 'APROBADO'`) dentro
del período consultado.

Se excluyen:
- compras en estado `PENDIENTE`, `EXPIRADA` o `RECHAZADA`, aunque tengan tiquetes o pagos;
- tiquetes en estado `PENDIENTE` o `ANULADO`.

## Reembolsos

Suma de `cancelacion.monto_reembolso` filtrados por la fecha de cancelación
(`cancelacion.fecha_cancelacion`) dentro del período consultado.

## Ingresos netos

`ingresos_netos = ventas_brutas - reembolsos`.

Puede ser negativo si en un período hay reembolsos de ventas de períodos
anteriores. Nunca se fuerza a cero ni se oculta el signo.

## Puntos

Los puntos redimidos o usados no se restan de los ingresos.

## Ingreso promedio por viaje

`ingreso_promedio_por_viaje = ingresos_netos / cantidad_de_viajes_con_ventas_en_el_período`.

La cantidad de viajes son los viajes distintos que tuvieron ventas brutas en
el período (mismo filtro que ventas brutas). Si no hay viajes con ventas en
el período, se devuelve `0`, evitando la división por cero.

## Implementación por capa

- `app/repositories/gestion.py`: `ventas_brutas_periodo` y `viajes_con_ventas_periodo` (SQL parametrizado); `cancelaciones_periodo` para los reembolsos.
- `app/services/gestion.py`: `indicadores` aplica la fórmula y devuelve `KPIsOut`.
- `app/schemas/gestion.py`: `KPIsOut` es el esquema de respuesta.
- `app/routers/gestion.py`: `GET /venta/admin/kpis` con `response_model=KPIsOut`.

## Ejemplo

Venta pagada en febrero de $100.000; cancelación con reembolso del 50 % en
marzo:

- Febrero: `ventas_brutas = 100.000`, `reembolsos = 0`,
  `ingresos_netos = 100.000`.
- Marzo: `ventas_brutas = 0` (el pago se abonó en febrero),
  `reembolsos = 50.000`, `ingresos_netos = -50.000`.
