# ViajaYa

Plataforma web para consultar rutas y horarios de transporte intermunicipal, comprar y gestionar tiquetes.

## Stack
- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL (Neon)
- Frontend: React, TypeScript, Vite
- Contenedores: Docker Compose

## Documentación
- [Arquitectura](docs/architecture.md)
- [ERD y revisión del modelo de datos](docs/erd.md)
- [Validación inicial del modelo](docs/modelo-datos.md)
- [Flujo Git](docs/git-workflow.md)

## Inicio local
1. Copia `.env.example` a `.env` y configura `DATABASE_URL` de Neon.
2. Ejecuta `docker compose up --build`.
3. Backend: http://localhost:8000/health
4. Frontend: http://localhost:5173

## Git
Trabajar desde `develop` en ramas `tipo/numero-descripcion`. Commits convencionales en inglés. PR siempre hacia `develop`; `main` se reserva para versiones estables.

## Estado
Scaffold inicial; no contiene lógica de negocio. GitHub Actions se configurará más adelante.
