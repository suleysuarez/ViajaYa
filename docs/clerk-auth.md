# Autenticación de ViajaYa

## Tecnologías

- Clerk: registro e inicio de sesión.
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