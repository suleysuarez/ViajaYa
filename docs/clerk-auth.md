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
- React: interfaz y envío automático del JWT.
- FastAPI: validación de identidad y permisos.
- PyJWT: validación criptográfica de tokens.

## Configuración

1. Copiar backend/.env.example como backend/.env.
2. Configurar las variables de Clerk.
3. Configurar frontend/.env.local con la Publishable Key.
4. Establecer VITE_DEMO_MODE=false.
5. Ejecutar el frontend y el backend.

## Roles

- CLIENTE: acceso normal.
- ADMIN: acceso administrativo.

En Clerk, configurar Public metadata:

{"rol": "ADMIN"}

Configurar el claim personalizado del token de sesión:

{"viajaya_role": "{{user.public_metadata.rol}}"}

Los usuarios sin rol ADMIN se consideran clientes.

## Endpoints protegidos

- GET /acceso/auth/me
- GET /acceso/auth/admin

## Pruebas

Ejecutar python -m pytest desde backend.

## Pendientes

- Persistencia de usuarios en Neon.
- Integración de las operaciones del negocio.
- Configuración del despliegue público del backend.
