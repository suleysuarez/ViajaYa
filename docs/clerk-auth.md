# Autenticación de ViajaYa

## Tecnologías

- Clerk: registro e inicio de sesión.
- React: interfaz y envío de tokens JWT.
- FastAPI: validación de tokens.
- PostgreSQL (Neon): usuarios y permisos.

## Roles

- CLIENTE
- ADMINISTRADOR

Los roles se almacenan en PostgreSQL.
Los metadatos de Clerk no conceden permisos administrativos.

## Endpoints

- GET /acceso/me
- PATCH /acceso/me
- GET /acceso/auth/me
- GET /acceso/auth/admin

## Estado de la integración

- Conflictos entre ramas resueltos.
- Autenticación unificada.
- 29 pruebas automatizadas aprobadas.
- Compilación del frontend exitosa.
- ESLint sin errores.

## Pendientes

- Conexión con Neon.
- Verificación y aplicación de migraciones.
- Carga de datos nacionales.
- Pruebas integrales de compras y administración.
- Despliegue definitivo.