# ViajaYa

Plataforma web para consultar rutas y horarios de transporte intermunicipal, comprar y gestionar tiquetes.

## Stack
- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL (Neon)
- Frontend: React, TypeScript, Vite
- Contenedores: Docker Compose

## Estructura del backend

```text
backend/
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── core/
│   ├── integraciones/
│   │   └── pasarela_pagos.py
│   ├── models/
│   │   ├── acceso/       # usuario
│   │   ├── programacion/ # ruta, viaje, bus, conductor, silla
│   │   └── venta/        # compra, tiquete, reserva_silla, pago, cancelacion
│   ├── schemas/
│   │   ├── acceso/
│   │   ├── programacion/
│   │   └── venta/
│   ├── repositories/
│   │   ├── acceso/
│   │   ├── programacion/
│   │   └── venta/
│   ├── services/
│   │   ├── acceso/       # auth_service, usuario_service
│   │   ├── programacion/ # ruta, viaje, bus, conductor
│   │   └── venta/        # compra, reserva, tiquete, pago, cancelacion
│   ├── routers/
│   │   ├── acceso/       # auth, usuarios
│   │   ├── programacion/ # rutas, viajes, buses, conductores
│   │   └── venta/        # compras, tiquetes, pagos
│   └── main.py
└── tests/
```

Cada capa organiza sus módulos por área funcional. Los paquetes de routers exponen un único `router` por área, registrado desde `main.py`. Las entidades son placeholders sin columnas ni mapeo ORM hasta una tarea posterior.

## Inicio local
1. Copia `.env.example` a `.env` y configura `DATABASE_URL` de Neon.
2. Ejecuta `docker compose up --build`.
3. Backend: http://localhost:8000/health
4. Frontend: http://localhost:5173

## Git
Trabajar desde `develop` en ramas `tipo/numero-descripcion`. Commits convencionales en inglés. PR siempre hacia `develop`; `main` se reserva para versiones estables.

## Integración y despliegue continuo
- **CI:** en cada PR y push a `develop` o `main`, ejecuta `pytest` en backend y `lint` + `build` en frontend.
- **CD:** al actualizar `main`, puede desplegar frontend en Vercel y backend en Render. Los despliegues permanecen desactivados hasta habilitarlos explícitamente mediante las variables de repositorio `ENABLE_VERCEL_DEPLOY=true` y `ENABLE_RENDER_DEPLOY=true` y configurar los secretos requeridos.
- Secretos Vercel: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`. Secreto Render: `RENDER_DEPLOY_HOOK`.

## Estado
Scaffold inicial; no contiene lógica de negocio.
