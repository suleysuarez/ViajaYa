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
- POST /asistente/chat (SSE, sesión obligatoria)
- GET y POST /asistente/conversaciones
- GET y DELETE /asistente/conversaciones/{id}

El asistente resuelve el usuario desde el claim `sub` y consulta únicamente sus propios viajes, tiquetes y conversaciones. Los roles siguen leyéndose de PostgreSQL.

## Estado de la integración

- Conflictos entre ramas resueltos.
- Autenticación unificada.
- 60 pruebas automatizadas aprobadas.
- Compilación del frontend exitosa.
- ESLint sin errores.

## Pendientes

- Conexión con Neon.
- Verificación y aplicación de migraciones.
- Carga de datos nacionales.
- Pruebas integrales de compras y administración.
- Despliegue definitivo.