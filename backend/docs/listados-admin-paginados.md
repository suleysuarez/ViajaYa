# Listados administrativos paginados y búsqueda (M13b)

Endpoint para el frontend (Juan David): integración de listados de administración con paginación y búsqueda.

## Endpoint

```
GET /programacion/admin/listados/{recurso}
```

Requiere rol `ADMINISTRADOR`.

### Parámetros de ruta

| Parámetro | Tipo | Valores admitidos | Descripción |
|-----------|------|-------------------|-------------|
| `recurso` | string (path) | `rutas`, `buses`, `conductores`, `viajes` | Entidad a listar |

### Query params

| Parámetro | Tipo | Default | Requisitos | Descripción |
|-----------|------|---------|------------|-------------|
| `page` | integer | 1 | `>= 1` | Página actual (1-based). |
| `size` | integer | 20 | `>= 1`, `<= 100` | Registros por página. |
| `buscar` | string | `null` | `max 100` | Término de búsqueda insensible a mayúsculas/minúsculas y tildes. Se busca sobre los campos relevantes de cada entidad (origen/destino, placa/modelo, nombre/documento, origen/destino de viaje). Varios términos separados por espacio se ANDean. |
| `estado` | string | `null` | `max 50` | Filtro exacto por el campo `estado` del registro. |

### Estructura de respuesta

```json
{
  "registros": [ { ...campos del recurso... } ],
  "total": 45,
  "page": 1,
  "size": 20,
  "total_paginas": 3,
  "estados": ["ACTIVA", "INACTIVA"]
}
```

- `registros`: lista de ítems de la página solicitada. Cada ítem tiene los campos del recurso (ver tablas abajo).
- `total`: total de registros que coinciden con los filtros `buscar` y `estado`.
- `page`: página actual devuelta.
- `size`: tamaño de página devuelto.
- `total_paginas`: `ceil(total / size)`. Es 0 cuando no hay registros.
- `estados`: valores distintos de `estado` entre los registros filtrados, útiles para armar filtros en el frontend.

### Esquemas de ítem por recurso

#### `rutas`

| Campo | Tipo |
|-------|------|
| `id_ruta` | integer |
| `origen` | string |
| `destino` | string |
| `distancia_km` | integer |
| `duracion_estimada_min` | integer |
| `precio_base` | number (decimal) |
| `estado` | string |

#### `buses`

| Campo | Tipo |
|-------|------|
| `id_bus` | integer |
| `placa` | string |
| `modelo` | string |
| `capacidad` | integer |
| `estado` | string |

#### `conductores`

| Campo | Tipo |
|-------|------|
| `id_conductor` | integer |
| `nombre` | string |
| `documento` | string |
| `licencia` | string |
| `estado` | string |

#### `viajes`

| Campo | Tipo |
|-------|------|
| `id_viaje` | integer |
| `id_ruta` | integer |
| `id_bus` | integer |
| `id_conductor` | integer |
| `fecha_salida` | string (date) |
| `hora_salida` | string (time) |
| `fecha_llegada_estimada` | string (datetime) |
| `precio` | number (decimal) |
| `estado` | string |
| `origen` | string \| null |
| `destino` | string \| null |

### Ejemplos de llamada

Listar rutas, primera página, 20 por página:

```
GET /programacion/admin/listados/rutas?page=1&size=20
```

Buscar rutas que contengan "Pamplona" (case-insensitive, ignora tildes):

```
GET /programacion/admin/listados/rutas?buscar=Pamplona
```

Buscar buses por placa o modelo:

```
GET /programacion/admin/listados/buses?buscar=ABC123
```

Filtrar conductores por estado:

```
GET /programacion/admin/listados/conductores?estado=ACTIVO
```

Combinar búsqueda + paginación + estado:

```
GET /programacion/admin/listados/viajes?buscar=Bogota&estado=PROGRAMADO&page=2&size=10
```

### Códigos de respuesta

| Código | Significado |
|--------|-------------|
| 200 | Éxito, devuelve el objeto paginado. |
| 403 | Usuario no es administrador. |
| 422 | `page` o `size` fuera de rango, o `buscar`/`estado` demasiado largos. |

### Implementación (capa backend)

- `app/routers/gestion.py`: endpoint `GET /programacion/admin/listados/{recurso}` con `response_model=PaginadoListOut`.
- `app/services/gestion.py::listar_paginado`: normaliza `buscar` (trim), calcula desplazamiento, llama al repositorio y añade `page`, `size`, `total_paginas`.
- `app/repositories/gestion.py::listar_paginado`: consulta parametrizada con búsqueda `strpos(translate(lower(...)))` (insensible a mayúsculas/tildes), filtro de `estado`, conteo total, lista de estados distintos, paginación con `LIMIT/OFFSET`.
- `app/schemas/gestion.py`: `PaginadoListOut[T]` genérico y los ítems `RutaListadoOut`, `BusListadoOut`, `ConductorListadoOut`, `ViajeListadoOut`.

La búsqueda es insensible a mayúsculas/minúsculas y normaliza tildes (`áéíóúüñ` → `aeioun`), por lo que `buscar=Bogota` encuentra "Bogotá" y `buscar=BOGOTA` también coincide.
