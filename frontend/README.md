# ViajaYa · Frontend

En `frontend/`, instala con `npm ci`. Copia `.env.example` a `.env.local` y ejecuta `npm run dev`. Los controles locales son `npm run lint` y `npm run build`.

- `VITE_DEMO_MODE=true` habilita los datos de ejemplo en la memoria de la pestaña, incluidos los perfiles ficticios de cliente y administrador.
- Para usar el servicio real configura `VITE_DEMO_MODE=false`, `VITE_API_BASE_URL` y `VITE_CLERK_PUBLISHABLE_KEY`. La URL de la API también admite el nombre anterior `VITE_API_URL`. Reinicia Vite después de cambiar variables.
- Clerk gestiona las credenciales. El frontend envía el token al backend y obtiene el rol de `GET /acceso/me`. El rol se asigna en PostgreSQL.
- En modo conectado puedes buscar por origen, destino y fecha, consultar disponibilidad, reservar sillas y pagar con la pasarela académica. En Mis viajes puedes reanudar una compra, consultar el historial o estimar un reembolso. Administración permite gestionar programación, despachos, catálogos y reportes.

Para ejecutar toda la plataforma y configurar Clerk y Neon, consulta [la guía del equipo](../backend/docs/puesta-en-marcha.md).
