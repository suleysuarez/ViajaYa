# Contrato HTTP de ViajaYa

La aplicación expone el esquema interactivo en /docs y el documento OpenAPI en /openapi.json. Todas las fechas de programación se expresan en hora local de Colombia.

| Nivel | Método y ruta | Operación |
|---|---|---|
| Público | GET /health | Estado del proceso |
| Público | GET /programacion/rutas, /programacion/viajes | Filtrar por origen y destino. Los viajes también admiten fecha, page y size |
| Público | GET /programacion/viajes/{id}, /programacion/viajes/{id}/sillas | Detalle, categoría, precio adicional y disponibilidad |
| Cliente | POST /asistente/chat | Conversación con Gemini por SSE; exige sesión y aplica el cupo por hora |
| Cliente | GET y POST /asistente/conversaciones | Listar o crear conversaciones propias |
| Cliente | GET y DELETE /asistente/conversaciones/{id} | Recuperar los mensajes o eliminar una conversación propia |
| Cliente | GET y PATCH /acceso/me | Perfil, puntos, rol local, documento y teléfono |
| Cliente | POST /venta/compras | Reservar entre una y cinco sillas del viaje |
| Cliente | GET /venta/mis-compras, /venta/compras/{id} | Historial o estado, tiquetes, reservas y pagos |
| Cliente | POST /venta/compras/{id}/pagos, /venta/pagos/{id}/simular-resultado | Cobrar con la pasarela simulada o resolver un pago pendiente |
| Cliente | POST /venta/compras/{id}/abandonar | Liberar las sillas pendientes |
| Cliente | GET /venta/mis-tiquetes, /venta/tiquetes/{id} | Consultar los tiquetes propios |
| Cliente | GET /venta/tiquetes/{id}/reembolso-estimado, POST /venta/tiquetes/{id}/cancelar | Estimar o confirmar la cancelación |
| Administración | GET /programacion/admin/{rutas,buses,conductores,viajes} | Listados de gestión |
| Administración | GET /programacion/admin/listados/{recurso}?page=&size=&buscar=&estado= | Listados paginados con búsqueda (rutas, buses, conductores, viajes); ver docs/listados-admin-paginados.md |
| Administración | POST /programacion/{rutas,buses,conductores}, PUT o DELETE /programacion/{recurso}/{id} | Crear, editar o desactivar el recurso |
| Administración | GET /programacion/buses/{id}/sillas, PUT /programacion/buses/{id}/sillas/{silla} | Configurar categoría y recargo |
| Administración | POST /programacion/viajes, PATCH /programacion/viajes/{id}/{asignacion,cancelar,despacho} | Programar, reasignar, cancelar o registrar salida/llegada |
| Administración | GET /venta/admin/{compras,tiquetes,pagos,cancelaciones} | Listado paginado |
| Administración | GET /venta/admin/kpis?desde=AAAA-MM-DD&hasta=AAAA-MM-DD | Indicadores del período y demanda por ruta (ventas_brutas, reembolsos, ingresos_netos, ingreso_promedio_por_viaje; regla oficial en docs/kpis-ingresos.md) |
| Administración | GET /venta/admin/indicadores?desde=&hasta=&id_ruta=&id_bus=&id_conductor=&agrupacion= | Indicadores completos: ingresos, demanda, ocupación, cancelaciones, desgloses y calidad de datos D1-D6; ver docs/indicadores-admin.md |

Ejemplo de creación de reserva:

```json
{"id_viaje":1,"pasajeros":[{"id_silla":2,"nombre":"Pasajero demo","documento":"DEMO123"}]}
```

El servidor fija el valor del tiquete y la expiración. Para cobrar usa `POST /venta/compras/{id}/pagos` con `{"metodo":"PSE"}` y, opcionalmente, la cabecera `Idempotency-Key`. El cliente nunca envía `APROBADO` ni `RECHAZADO`: el resultado lo decide la pasarela simulada en el servidor. Un reintento con la misma clave devuelve el pago original sin cobrar dos veces. Un rechazo devuelve HTTP 402 y permite reintentar mientras la reserva sea válida. Si el pago queda `PENDIENTE`, `POST /venta/pagos/{id}/simular-resultado` consulta la pasarela y aplica el resultado. El reembolso se calcula en el servidor al confirmar; se suma a `pago.reembolsado` solo después de que la pasarela simulada confirma, usando la clave idempotente `cancelacion:{id_tiquete}`.

La pasarela simulada aprueba los montos válidos y rechaza de forma determinista los montos con centavos `.99`, lo que permite probar el flujo de rechazo sin exponer datos de tarjeta. `PASARELA_MODO=simulado` es el único valor admitido: cualquier otro valor impide el arranque.

## Asistente con Gemini

`POST /asistente/chat` recibe `{"mensaje":"¿Qué viajes tengo?","conversacion_id":12}`. `conversacion_id` es opcional: si se omite se crea una conversación nueva. El historial siempre se lee de PostgreSQL; el cliente no envía mensajes anteriores. La respuesta es `text/event-stream`:

```text
event: inicio
data: {"conversacion_id": 12}

event: token
data: {"texto": "Tienes un viaje..."}

event: herramienta
data: {"nombre": "get_upcoming_trips", "estado": "ok"}

event: fin
data: {"mensaje_id": 34, "texto": "Tienes un viaje..."}

event: error
data: {"codigo": "ProveedorNoDisponible", "mensaje": "..."}
```

Todas las rutas de historial (`/asistente/conversaciones*`) exigen el token Clerk. El backend resuelve el usuario desde el claim `sub` y nunca acepta `id_usuario` del cliente. Las herramientas son de solo lectura: `get_my_trips`, `get_upcoming_trips`, `get_trip_details`, `get_ticket_details`, `search_routes`, `get_cancellation_policy` y `get_payment_methods`. No existen herramientas para comprar, pagar, reservar, cancelar ni reembolsar.

### Límites de uso, presupuestos diarios y modo básico

- `POST /asistente/consultas` (sesión opcional) y `POST /asistente/chat` (SSE, sesión opcional) aplican límites por solicitante en ventana móvil de 60 minutos y día calendario (`America/Bogota`):
  - **Visitante** (sin sesión, identificado por huella HMAC-SHA256 con `ASISTENTE_SAL_HUELLA` sobre IP + `User-Agent`, leyendo `X-Forwarded-For` solo si `ASISTENTE_CONFIAR_PROXY=true`): `ASISTENTE_LIMITE_HORA_PUBLICO` (2) y `ASISTENTE_LIMITE_DIA_PUBLICO` (5).
  - **Registrado** (con sesión Clerk válida, identificado por `id_usuario`): `ASISTENTE_LIMITE_HORA_REGISTRADO` (10) y `ASISTENTE_LIMITE_DIA_REGISTRADO` (25).
  - **Limitación conocida**: un visitante puede rotar su IP; por ello los presupuestos diarios globales (`ASISTENTE_PRESUPUESTO_DIARIO_PUBLICO=80` y `ASISTENTE_PRESUPUESTO_DIARIO_TOTAL=300`) son la defensa principal de la cuota del modelo. Al agotarse el presupuesto aplicable, las respuestas pasan al proveedor de reglas (`origen: "reglas"`, `modo: "basico"`) sin consumir cuota del modelo.
- Cuando se supera el límite del solicitante, responde HTTP `429` con cabecera `Retry-After` y cuerpo:
  ```json
  {
    "codigo": "LIMITE_CONSULTAS",
    "mensaje": "Alcanzaste el límite de consultas...",
    "detalle": {
      "tipo_limite": "HORA",
      "reinicia_en_segundos": 1200,
      "cupo": { "tipo": "VISITANTE", "hora": {}, "dia": {}, "modo": "modelo" }
    }
  }
  ```
- `GET /asistente/cupo` (sesión opcional, no consume cuota) devuelve `{ "tipo", "hora", "dia", "modo" }`.
- `GET /asistente/admin/uso` (solo `ADMINISTRADOR`; `401` sin sesión, `403` para clientes) devuelve métricas agregadas del día (`consultas_por_tipo`, `llamadas_modelo`, `presupuesto_restante`, `rechazadas_por_limite`) sin datos personales ni huellas.
