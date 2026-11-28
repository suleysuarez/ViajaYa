# ViajaYa · Frontend

Desde `frontend/`, ejecuta `npm install`, copia `.env.example` como `.env.local` y ejecuta `npm run dev`. Abre la dirección que muestra Vite.

## Configuración

- `VITE_API_BASE_URL` es el origen de FastAPI. En develop solo está implementado GET /health. Las demás operaciones muestran su estado de integración hasta verificar los contratos definitivos.
- `VITE_CLERK_PUBLISHABLE_KEY` es la clave pública de Clerk. Habilita en Clerk el registro y acceso por correo y contraseña y el flujo de recuperación. Clerk gestiona los campos y su verificación. Para administración se lee publicMetadata.rol igual a ADMIN. El backend deberá verificar los permisos en cada operación.
- `VITE_DEMO_MODE=true` habilita un entorno independiente con perfiles ficticios de cliente y administrador, salidas para hoy y los próximos 14 días en Colombia y pagos simulados. Usa datos de pasajero ficticios. Los datos se comparten entre los dos perfiles de prueba de una pestaña y se descartan al recargar. Reinicia Vite después de cambiar variables.

## Recorrido de prueba

1. En modo demo, pulsa una ruta destacada y busca viajes. Selecciona la salida e ingresa con el perfil de cliente.
2. Continúa la compra. Selecciona hasta cinco sillas, completa los pasajeros y confirma la reserva. Prueba Tarjeta o PSE y los resultados pendiente, rechazado y aprobado.
3. En Mis viajes revisa el tiquete, la estimación del reembolso y la cancelación. Una reserva pendiente puede retomarse o abandonarse.
4. Sal e ingresa con el perfil de administrador para revisar movimientos, cambiar de período, gestionar catálogos y programar viajes.
5. Desactiva el modo demo para probar Clerk con la clave pública de tu instancia. La demo del asistente consulta viajes en memoria. Los cupos y permisos reales dependen de la API.

Ejecuta `npm run lint` y `npm run build` para comprobar el proyecto.
