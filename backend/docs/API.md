# Contrato HTTP de ViajaYa

La aplicación expone el esquema interactivo en /docs y el documento OpenAPI en /openapi.json. Todas las fechas de programación se expresan en hora local de Colombia.

| Nivel | Método y ruta | Operación |
|---|---|---|
| Público | GET /health | Estado del proceso |
| Público | GET /programacion/rutas, /programacion/viajes | Filtrar por origen y destino. Los viajes también admiten fecha, page y size |
| Público | GET /programacion/viajes/{id}, /programacion/viajes/{id}/sillas | Detalle, categoría, precio adicional y disponibilidad |
| Credenciales opcionales | GET /asistente/cupo, POST /asistente/consultas | Consultar saldo o enviar {"consulta":"Pamplona a Cúcuta"} |
| Cliente | GET y PATCH /acceso/me | Perfil, puntos, rol local, documento y teléfono |
| Cliente | POST /venta/compras | Reservar entre una y cinco sillas del viaje |
| Cliente | GET /venta/mis-compras, /venta/compras/{id} | Historial o estado, tiquetes, reservas y pagos |
| Cliente | POST /venta/compras/{id}/pagos, /venta/pagos/{id}/simular-resultado | Simular o resolver un pago |
| Cliente | POST /venta/compras/{id}/abandonar | Liberar las sillas pendientes |
| Cliente | GET /venta/mis-tiquetes, /venta/tiquetes/{id} | Consultar los tiquetes propios |
| Cliente | GET /venta/tiquetes/{id}/reembolso-estimado, POST /venta/tiquetes/{id}/cancelar | Estimar o confirmar la cancelación |
| Administración | GET /programacion/admin/{rutas,buses,conductores,viajes} | Listados de gestión |
| Administración | POST /programacion/{rutas,buses,conductores}, PUT o DELETE /programacion/{recurso}/{id} | Crear, editar o desactivar el recurso |
| Administración | GET /programacion/buses/{id}/sillas, PUT /programacion/buses/{id}/sillas/{silla} | Configurar categoría y recargo |
| Administración | POST /programacion/viajes, PATCH /programacion/viajes/{id}/{asignacion,cancelar,despacho} | Programar, reasignar, cancelar o registrar salida/llegada |
| Administración | GET /venta/admin/{compras,tiquetes,pagos,cancelaciones} | Listado paginado |
| Administración | GET /venta/admin/kpis?desde=AAAA-MM-DD&hasta=AAAA-MM-DD | Indicadores del período y demanda por ruta |

Ejemplo de creación de reserva:

```json
{"id_viaje":1,"pasajeros":[{"id_silla":2,"nombre":"Pasajero demo","documento":"DEMO123"}]}
```

El servidor fija el valor del tiquete y la expiración. Al pagar usa `{"metodo":"PSE","resultado_simulado":"PENDIENTE"}`. Para resolver el pago usa `{"resultado_simulado":"APROBADO"}`. Un rechazo devuelve HTTP 402 y permite reintentar mientras la reserva sea válida. El reembolso se calcula en el servidor al confirmar. El asistente devuelve el saldo después de cada consulta y HTTP 429 con Retry-After cuando se supera el límite.
