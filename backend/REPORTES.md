# Reportes administrativos

`GET /admin/reportes/{tipo}?formato=pdf|xlsx&desde=AAAA-MM-DD&hasta=AAAA-MM-DD`

Tipos: `ventas`, `viajes`, `pasajeros`, `financiero`, `ocupacion`, `clientes`.
Los parámetros opcionales `ruta`, `viaje` y `bus` son identificadores positivos y se
combinan con AND. Clientes solo admite fechas. Todos los endpoints requieren el
rol ADMINISTRADOR validado en el backend; son de solo lectura y no se almacenan
los archivos en el servidor. Los archivos no deben compartirse públicamente.

- Ventas: fecha de creación de la compra; todos los estados, número de tiquetes
  registrados y valor de compra. El valor de compras pagadas no equivale a ingreso neto.
- Viajes: fecha de salida y todos los estados.
- Pasajeros: fecha de salida, exclusivamente tiquetes activos (no pendientes ni anulados).
- Financiero: fecha de pago aprobado o cancelación. Reembolso con signo negativo;
  neto = pagos aprobados menos reembolsos. Son movimientos de pagos simulados.
- Ocupación: fecha de salida; viajes no cancelados, ocupación actual de tiquetes
  activos (no reservas pendientes ni una reconstrucción histórica).
- Clientes: fecha de registro, puntos acumulados actuales. No incluye documentos
  ni teléfonos, por minimización de datos.

El intervalo es inclusivo y admite hasta 366 días. Si se superan 5.000 filas,
se devuelve 422 sin entregar un informe parcial. Las consultas están parametrizadas.
El PDF repite encabezados de tabla en cada página; Excel tiene hojas Resumen y
Datos con encabezados fijos, autofiltro e importes numéricos. Los textos que
provienen de la base de datos se guardan como texto, nunca como fórmulas.

Para instalar dependencias: `python -m pip install -r requirements.txt`.
Para ejecutar pruebas: `python -m pytest -q` desde `backend`.
No se necesitan migraciones. El frontend usa el token de Clerk existente para
descargar el archivo y no requiere dependencias npm nuevas.
