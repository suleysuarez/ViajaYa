# Contrato HTTP de ViajaYa

Modificado por: Suley.

La aplicación expone el esquema interactivo en /docs y el documento OpenAPI en /openapi.json. Todas las fechas de programación se expresan en hora local de Colombia.

| Nivel | Método y ruta | Operación |
|---|---|---|
| Público | GET /health | Estado del proceso |
| Público | GET /programacion/rutas, /programacion/viajes | Filtrar por origen y destino. Los viajes también admiten fecha, page y size |
| Público | GET /programacion/viajes/{id}, /programacion/viajes/{id}/sillas | Detalle, categoría, precio adicional y disponibilidad |
| Público / Cliente | POST /asistente/chat | Conversación por SSE; sesión opcional y cupo por solicitante |
| Público / Cliente | POST /asistente/consultas | Consulta JSON con origen, respuesta, viajes relacionados, sugerencias y cupo actualizado |
| Cliente | GET /asistente/conversaciones?limit=20&offset=0, POST /asistente/conversaciones | Listar conversaciones propias de forma paginada o crear una vacía |
| Cliente | GET y DELETE /asistente/conversaciones/{id}, DELETE /asistente/conversaciones | Recuperar mensajes, eliminar una conversación o borrar todo el historial propio |
| Cliente | GET y PATCH /acceso/me | Perfil, puntos, rol local, documento y teléfono |
| Cliente | POST /venta/compras | Reservar entre una y cinco sillas del viaje |
| Cliente | GET /venta/mis-compras, /venta/compras/{id} | Historial o estado, tiquetes, reservas y pagos |
| Cliente | GET /venta/compras/{id}/comprobante.pdf | Descargar el comprobante PDF de una compra pagada (una página por tiquete activo) |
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

El servidor fija el valor del tiquete y la expiración. Para cobrar usa `POST /venta/compras/{id}/pagos` con `{"metodo":"PSE","entidad":"BANCOLOMBIA"}`, `{"metodo":"NEQUI"}` y, opcionalmente, la cabecera `Idempotency-Key`. El cliente nunca envía `APROBADO` ni `RECHAZADO`: el resultado lo decide la pasarela simulada en el servidor. Un reintento con la misma clave devuelve el pago original sin cobrar dos veces. Un rechazo devuelve HTTP 402 y permite reintentar mientras la reserva sea válida. Si el pago queda `PENDIENTE`, `POST /venta/pagos/{id}/simular-resultado` consulta la pasarela y aplica el resultado. El reembolso se calcula en el servidor al confirmar; se suma a `pago.reembolsado` solo después de que la pasarela simulada confirma, usando la clave idempotente `cancelacion:{id_tiquete}`.

La pasarela simulada aprueba los montos válidos y rechaza de forma determinista los montos con centavos `.99`, lo que permite probar el flujo de rechazo sin exponer credenciales financieras. `PASARELA_MODO=simulado` es el único valor admitido: cualquier otro valor impide el arranque.

## Asistente con Gemini

`POST /asistente/chat` recibe `{"mensaje":"¿Qué viajes tengo?","conversacion_id":12}`. `conversacion_id` es opcional: si se omite y hay sesión se crea una conversación nueva. Con sesión, el historial se lee de PostgreSQL y el cliente no envía mensajes anteriores; sin sesión la consulta es efímera (`conversacion_id: null`) y el `conversacion_id` enviado se ignora. La respuesta es `text/event-stream`:

```text
event: inicio
data: {"conversacion_id": 12}

event: token
data: {"texto": "Tienes un viaje..."}

event: herramienta
data: {"nombre": "get_upcoming_trips", "estado": "ok"}

event: fin
data: {"mensaje_id": 34, "texto": "Tienes un viaje...", "origen": "modelo", "modelo": "gemini-...", "cupo": {}}

event: error
data: {"codigo": "ProveedorNoDisponible", "mensaje": "..."}
```

`fin` es el cierre explícito de una respuesta correcta; `error` cierra una respuesta fallida. Ambos endpoints respetan `ASISTENTE_PLAZO_TOTAL_SEGUNDOS` (25 s por defecto), y cada intento de proveedor respeta `ASISTENTE_TIMEOUT_SEGUNDOS` (9 s por defecto). `/asistente/consultas` responde JSON con `respuesta`, `viajes_relacionados`, `sugerencias_seguimiento`, `origen`, `modelo` y `cupo`. Los errores del servidor liberan la consulta reservada; las respuestas del proveedor de reglas sí cuentan como consultas aceptadas, pero no consumen presupuesto de modelo.

Todas las rutas de historial (`/asistente/conversaciones*`) exigen el token Clerk. El backend resuelve el usuario desde el claim `sub` y nunca acepta `id_usuario` del cliente. Las herramientas que recibe Gemini se limitan a datos públicos: `search_routes`, `get_cancellation_policy` y `get_payment_methods`. Las consultas personales de viajes y tiquetes se excluyen del esquema de herramientas enviado al proveedor. No se envían nombres, documentos, compras ni tiquetes al modelo. Las acciones de compra, pago, reserva, cancelación y reembolso no se ejecutan desde el chat.

### Límites de uso, presupuestos diarios y modo básico

- `POST /asistente/consultas` (sesión opcional) y `POST /asistente/chat` (SSE, sesión opcional) aplican límites por solicitante en ventana móvil de 60 minutos y día calendario (`America/Bogota`). El contador se reinicia automáticamente a las 00:00 de Colombia.
  - **Visitante** (sin sesión): `ASISTENTE_LIMITE_HORA_PUBLICO` (2) y `ASISTENTE_LIMITE_DIA_PUBLICO` (7). Se identifica con una huella HMAC-SHA256 de su IP (`ASISTENTE_SAL_HUELLA`); el `User-Agent` no forma parte de la identidad para que no pueda reiniciar la cuota cambiándolo. `X-Forwarded-For` solo se lee si `ASISTENTE_CONFIAR_PROXY=true` y la aplicación está detrás de un proxy propio que reescribe la cabecera.
  - **Registrado** (con sesión Clerk válida): `ASISTENTE_LIMITE_HORA_REGISTRADO` (10) y `ASISTENTE_LIMITE_DIA_REGISTRADO` (20). La identidad sale del claim `sub` del JWT; el backend nunca acepta `id_usuario` enviado por el cliente.
  - **Limitación conocida**: la cuota de visitantes se asocia a la IP, por lo que varias personas tras la misma red (NAT) la comparten, y un visitante puede cambiar de red (VPN/proxy) y obtener otra IP. Por eso los presupuestos diarios globales (`ASISTENTE_PRESUPUESTO_DIARIO_PUBLICO=80` y `ASISTENTE_PRESUPUESTO_DIARIO_TOTAL=300`) son la defensa de la cuota del modelo. Al agotarse el presupuesto aplicable, las respuestas pasan al proveedor de reglas (`origen: "reglas"`, `modo: "basico"`) sin consumir cuota del modelo.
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
- `GET /asistente/cupo` (sesión opcional, no consume cuota) devuelve `{ "tipo", "hora", "dia", "modo" }`. Cada ventana incluye `usadas`, `limite`, `restantes` y `reinicia_en_segundos`; el frontend usa `dia.restantes` para mostrar cuántas consultas quedan.
- `GET /asistente/admin/uso` (solo `ADMINISTRADOR`; `401` sin sesión, `403` para clientes) devuelve métricas agregadas del día (`consultas_por_tipo`, `llamadas_modelo`, `presupuesto_restante`, `rechazadas_por_limite`) sin datos personales ni huellas.
- Cada usuario registrado puede tener como máximo `ASISTENTE_MAX_CONVERSACIONES` (20) conversaciones. Al superar el límite, `POST /asistente/conversaciones` y el primer mensaje de una conversación nueva responden HTTP `409`; el cliente debe eliminar una conversación antes de continuar. El límite nunca borra el historial automáticamente: las conversaciones y mensajes de los usuarios registrados se conservan hasta que el propio usuario los elimine.
- Los visitantes sin sesión no generan conversaciones persistidas: su historial es efímero (`conversacion_id: null`) y cualquier `conversacion_id` enviado por el cliente se ignora. Solo se registran sus contadores de uso, que se purgan a las 24 horas.
- El historial de los usuarios registrados se guarda automáticamente en `conversacion_asistente` y `mensaje_asistente`; `GET /asistente/conversaciones` y `GET /asistente/conversaciones/{id}` solo devuelven las conversaciones del usuario autenticado.
- El cumplimiento de los límites es responsabilidad del backend: el cliente no puede enviar contadores ni `id_usuario`, y las peticiones concurrentes se serializan por clave con un bloqueo transaccional para no superar la cuota.
- Los registros de `uso_asistente` se purgan automáticamente a las 03:00 (`America/Bogota`) cuando superan 24 horas de antigüedad.


### Historial, privacidad y tokens

- Antes de escribir, el frontend debe mostrar literalmente: **No compartas datos personales con el asistente**. El mismo aviso se incluye en el evento SSE `inicio` como `aviso_privacidad`.
- `POST /asistente/consultas` y `POST /asistente/chat` aceptan `conversacion_id` opcional. En usuarios registrados, si se omite se crea una conversación al enviar la primera pregunta. Los visitantes no persisten mensajes ni conversaciones; pueden enviar `historial` efímero con un máximo de 3 mensajes enviados al modelo, incluida la pregunta actual.
- `GET /asistente/conversaciones?limit=20&offset=0` lista solo conversaciones propias, ordenadas de más recientes a más antiguas. `limit` acepta 1–50 y `offset` debe ser >=0. `GET /asistente/conversaciones/{id}` devuelve los mensajes de la conversación propia. Un identificador ajeno o inexistente responde 404.
- `DELETE /asistente/conversaciones/{id}` elimina una conversación propia. `DELETE /asistente/conversaciones` elimina todo el historial del usuario autenticado. Los visitantes no pueden usar las rutas de historial.
- El límite visible de consultas permanece en 7 por día para visitantes y 20 para registrados. Los límites internos son 300/500 caracteres por mensaje, 400/600 tokens de salida, 3/6 mensajes de contexto y 2500/4000 tokens de entrada para visitantes/registrados.
- El límite diario individual de tokens es 15000 para visitantes y 100000 para registrados. Al superarlo se responde HTTP 429 con `detail.codigo=LIMITE_TOKENS` y `detail.detalle.tipo_limite=TOKENS_DIA`.
- Los presupuestos globales son 300000 tokens diarios para visitantes y 1200000 para todo el sistema. Al agotarse el presupuesto público, los visitantes pasan a reglas; al agotarse el total, todos pasan a reglas. Los tokens de entrada y salida se guardan por uso, no el contenido del prompt.
- `GET /asistente/cupo` añade `tokens: {usados_dia, limite_dia}`. `GET /asistente/admin/uso` añade `tokens_consumidos` (VISITANTE, REGISTRADO, TOTAL) y `presupuesto_tokens_restante` (publico, total), siempre agregado y sin claves de usuario.
- Gemini informa tokens de entrada/salida mediante metadatos del SDK. Si no están disponibles, se usa la estimación `caracteres / 4`. Las instrucciones de sistema nunca se recortan; primero se eliminan mensajes antiguos y luego se reducen resultados de herramientas.
- La tarea programada elimina conversaciones sin actividad durante `ASISTENTE_RETENCION_DIAS` (30 por defecto), en hora `America/Bogota`, y la FK elimina los mensajes asociados.
- La migración `0008_asistente_tokens.py` es incremental y agrega columnas de tokens a las tablas existentes. Esta entrega no ejecuta migraciones.

## Catálogo actualizado de operaciones

Consultar el [catálogo de endpoints](catalogo-endpoints.md),
generado desde FastAPI y OpenAPI.

La auditoría de B9 identificó 60 operaciones HTTP registradas,
con 60 combinaciones únicas de método y ruta.

Las cinco operaciones de imágenes presentan el prefijo
programacion/programacion. Se documentan las URL registradas
actualmente sin modificar el contrato utilizado por los consumidores.

Los cambios de URLs deben coordinarse con el frontend y validarse
mediante una tarea independiente.


## Comprobantes de tiquetes

- `GET /venta/compras/{id}/comprobante.pdf`: descarga el comprobante PDF de una compra propia con pago aprobado. Genera una página por cada tiquete activo e incluye referencia, pasajero, silla, ruta, fecha del viaje, fecha y método de pago, banco PSE (cuando aplica), código del tiquete y total.
- El endpoint requiere autenticación y verifica que la compra pertenezca al usuario.
