# Catalogo de endpoints de ViajaYa

Inventario generado desde FastAPI y sus metadatos OpenAPI.

Consultar [contrato HTTP](API.md) para las reglas de consumo.

Total de registros APIRoute: 60.

## Acceso

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/acceso/admin/clientes` | Consulta el listado administrativo de clientes. |
| GET | `/acceso/admin/clientes/{id}` | Consulta el detalle de un cliente. |
| GET | `/acceso/admin/clientes/{id}/compras` | Consulta el historial de compras de un cliente. |
| GET | `/acceso/me` | Devuelve el perfil local del usuario autenticado. |
| PATCH | `/acceso/me` | Actualiza los campos proporcionados del perfil del usuario autenticado. |

## Admin

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/admin/reportes/{tipo}` | Genera un reporte administrativo en PDF o XLSX. Aplica los filtros recibidos y devuelve el archivo como descarga con cabeceras que impiden su almacenamiento en cache. |

## Asistente

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/asistente/admin/uso` | Devuelve métricas agregadas sin claves, prompts ni datos personales. |
| POST | `/asistente/chat` | Transmite respuesta SSE; visitantes no generan registros de conversaciones. |
| POST | `/asistente/consultas` | Ejecuta una consulta y persiste historial solo para usuarios registrados. |
| GET | `/asistente/conversaciones` | Lista conversaciones propias, de más recientes a más antiguas, con paginación. |
| POST | `/asistente/conversaciones` | Crea una conversacion del usuario autenticado. |
| DELETE | `/asistente/conversaciones` | Elimina únicamente el historial del usuario autenticado. |
| GET | `/asistente/conversaciones/{id_conversacion}` | Recupera los mensajes de una conversacion propia. |
| DELETE | `/asistente/conversaciones/{id_conversacion}` | Elimina una conversacion propia y devuelve HTTP 204. |
| GET | `/asistente/cupo` | Devuelve el cupo por hora, día y tokens sin consumir cuota. |

## Health

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/health` | Informa que el proceso HTTP responde sin consultar la base de datos. |

## Programacion

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/programacion/admin/buses` | Lista los buses para la gestion administrativa. |
| GET | `/programacion/admin/conductores` | Lista los conductores registrados. |
| GET | `/programacion/admin/impacto-retiro/{recurso}/{id}` | Consulta el impacto del retiro de un recurso. |
| GET | `/programacion/admin/listados/{recurso}` | Consulta listados administrativos paginados. |
| GET | `/programacion/admin/rutas` | Lista las rutas para el administrador. |
| GET | `/programacion/admin/viajes` | Lista los viajes para el administrador. |
| POST | `/programacion/buses` | Registra un bus y su configuracion inicial de sillas. |
| PUT | `/programacion/buses/{id}` | Actualiza la informacion de un bus. |
| DELETE | `/programacion/buses/{id}` | Solicita el retiro de un bus de la operacion. |
| GET | `/programacion/buses/{id}/sillas` | Consulta la configuracion de sillas del bus. |
| PUT | `/programacion/buses/{id}/sillas/{silla}` | Actualiza la categoria y el recargo de una silla. |
| POST | `/programacion/conductores` | Registra un conductor. |
| PUT | `/programacion/conductores/{id}` | Actualiza los datos de un conductor. |
| DELETE | `/programacion/conductores/{id}` | Desactiva un conductor. |
| PATCH | `/programacion/programacion/buses/{id}/imagen` | Asocia una imagen Cloudinary con un bus. |
| DELETE | `/programacion/programacion/buses/{id}/imagen` | Retira la imagen asociada a un bus. |
| POST | `/programacion/programacion/imagenes/firma` | Entrega una firma temporal para carga directa desde el navegador. |
| PATCH | `/programacion/programacion/rutas/{id}/imagen` | Asocia una imagen Cloudinary con una ruta/destino. |
| DELETE | `/programacion/programacion/rutas/{id}/imagen` | Retira la imagen asociada a una ruta/destino. |
| POST | `/programacion/rutas` | Registra una nueva ruta de transporte. |
| GET | `/programacion/rutas` | Consulta rutas activas mediante filtros opcionales y paginacion. |
| PUT | `/programacion/rutas/{id}` | Actualiza una ruta existente. |
| DELETE | `/programacion/rutas/{id}` | Solicita el retiro de una ruta. |
| POST | `/programacion/viajes` | Registra un nuevo viaje programado. |
| GET | `/programacion/viajes` | Consulta viajes disponibles por origen, destino y fecha con paginacion. |
| GET | `/programacion/viajes/{id}` | Recupera la informacion de un viaje disponible por identificador. |
| PATCH | `/programacion/viajes/{id}/asignacion` | Solicita el cambio de bus y conductor de un viaje. |
| PATCH | `/programacion/viajes/{id}/cancelar` | Solicita la cancelacion administrativa de un viaje. |
| PATCH | `/programacion/viajes/{id}/despacho` | Actualiza el estado de despacho de un viaje. |
| GET | `/programacion/viajes/{id}/sillas` | Consulta el mapa de sillas de un viaje disponible. |

## Venta

| Metodo | Endpoint | Descripcion |
|---|---|---|
| GET | `/venta/admin/indicadores` | Consulta los indicadores administrativos con filtros y agrupacion temporal. |
| GET | `/venta/admin/indicadores/exportar` | Genera una exportacion de indicadores administrativos. |
| GET | `/venta/admin/kpis` | Consulta los indicadores financieros del periodo. |
| GET | `/venta/admin/{recurso}` | Consulta los registros comerciales del recurso solicitado. |
| POST | `/venta/compras` | Crea una compra pendiente y reserva las sillas solicitadas por el usuario. |
| GET | `/venta/compras/{id}` | Consulta el detalle de una compra del usuario autenticado. |
| POST | `/venta/compras/{id}/abandonar` | Abandona una compra pendiente cuando las reglas de negocio lo permiten. |
| POST | `/venta/compras/{id}/pagos` | Procesa un pago simulado para una compra del usuario autenticado. Admite una clave de idempotencia opcional. |
| GET | `/venta/mis-compras` | Devuelve el historial paginado de compras del usuario autenticado. |
| GET | `/venta/mis-tiquetes` | Lista los tiquetes del usuario autenticado mediante paginacion. |
| POST | `/venta/pagos/{id}/simular-resultado` | Resuelve el resultado simulado de un pago perteneciente al usuario. |
| GET | `/venta/tiquetes/{id}` | Consulta un tiquete perteneciente al usuario autenticado. |
| POST | `/venta/tiquetes/{id}/cancelar` | Confirma la cancelacion y aplica las reglas de reembolso del servicio. |
| GET | `/venta/tiquetes/{id}/reembolso-estimado` | Calcula el reembolso estimado sin confirmar la cancelacion. |

## Consideraciones

- El catalogo no sustituye los controles de autenticacion y autorizacion.
- Las operaciones administrativas requieren autorizacion del backend.
- Las rutas de imagenes presentan el prefijo repetido programacion/programacion.
- Se conservan las URL actuales para no romper consumidores existentes.
- La documentacion OpenAPI interactiva esta restringida en produccion.
