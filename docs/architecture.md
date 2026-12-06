# Arquitectura de ViajaYa

## 1. Arquitectura general

ViajaYa utiliza una arquitectura cliente-servidor.

El frontend está desarrollado con React, TypeScript y Vite.
Se comunica mediante HTTP con una API FastAPI, que utiliza
SQLAlchemy y PostgreSQL para la persistencia de datos.

## 2. Capas del backend

| Capa | Responsabilidad |
|---|---|
| Routers | Endpoints HTTP, dependencias y controles de acceso |
| Services | Reglas de negocio y coordinación de operaciones |
| Repositories | Consultas y operaciones de persistencia |
| Models | Definición de entidades y relaciones |
| Schemas | Validación y contratos de entrada y salida |
| Core | Configuración, seguridad, conexiones y excepciones |
| Integraciones | Comunicación con proveedores externos |

## 3. Dominios funcionales

### Acceso

Gestiona la identidad local, el perfil de usuario, la autenticación
con Clerk y los controles de autorización.

### Programación

Gestiona rutas, buses, conductores, viajes, sillas y disponibilidad.

### Venta

Gestiona compras, reservas, pagos, tiquetes, cancelaciones,
reembolsos y puntos asociados a las compras.

### Asistente

Gestiona las consultas conversacionales, historial, sesiones,
proveedores de inteligencia artificial y límites de consumo.

### Gestión administrativa

Agrupa los procesos administrativos, indicadores, estadísticas,
reportes y operaciones de supervisión del sistema.

## 4. Servicios externos

- Clerk: autenticación e identidad.
- Gemini: proveedor de inteligencia artificial.
- Groq: proveedor alternativo de inteligencia artificial.
- Cloudinary: almacenamiento de imágenes de rutas y buses.
- PostgreSQL: almacenamiento persistente.

La pasarela de pagos es una simulación en el servidor.
Implementa el contrato PasarelaPagos mediante las operaciones
cobrar, reembolsar y consultar.

El modo PASARELA_MODO=simulado es el único admitido.
No se procesan pagos ni datos reales de tarjetas.

## 5. Modelo de datos

El backend contiene modelos SQLAlchemy organizados por dominio
y migraciones versionadas mediante Alembic.

- Acceso: Usuario.
- Programación: Ruta, Conductor, Bus, Viaje y Silla.
- Venta: Compra, Pago, ReservaSilla, Tiquete y Cancelacion.
- Asistente: conversaciones, mensajes y registros de uso.

Consultar el [modelo de datos](modelo-datos.md) y el [ERD](erd.md).

## 6. Seguridad y autorización

El backend valida los tokens JWT y resuelve la identidad local
mediante Clerk.

Las operaciones administrativas requieren el rol ADMINISTRADOR
del usuario local.

Las credenciales privadas de los proveedores externos permanecen
en el servidor.

Consultar:

- [Autenticación Clerk](clerk-auth.md).
- [Validación JWT](b3-jwt-validation.md).
- [Seguridad de producción](../backend/SEGURIDAD_PRODUCCION.md).

## 7. Validación y despliegue

El proyecto utiliza pruebas automatizadas con Pytest y Vitest,
validación estática con Ruff y ESLint, y GitHub Actions.

Las pruebas de integración utilizan PostgreSQL aislado.

Los procedimientos de producción están documentados en:

- [Dependencias y CI](b8-dependencies-ci.md).
- [Docker de producción](../DOCKER_PRODUCCION.md).
- [CI/CD de producción](../CI_CD_PRODUCCION.md).
