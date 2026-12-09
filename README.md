# ViajaYa

Plataforma web de transporte intermunicipal que permite consultar rutas y horarios, reservar sillas, comprar tiquetes, gestionar cancelaciones y administrar la operación de transporte.

## Tecnologías

- Backend: Python 3.12, FastAPI, SQLAlchemy y Alembic.
- Base de datos: PostgreSQL.
- Frontend: React, TypeScript y Vite.
- Autenticación: Clerk y JWT.
- Inteligencia artificial: Gemini y Groq.
- Almacenamiento de imágenes: Cloudinary.
- Contenedores: Docker y Docker Compose.
- Integración continua: GitHub Actions.
- Pruebas: Pytest, Vitest y PostgreSQL de pruebas.

## Funcionalidades implementadas

### Visitantes

- Consulta de rutas, horarios y disponibilidad.
- Exploración de destinos.
### Asistente conversacional (Visitantes y Clientes)

- Consulta de rutas, horarios, precios y sillas disponibles mediante IA (Gemini) cuando hay cupo y presupuesto.
- Modo básico (reglas) como último recurso cuando la IA no está disponible, con motivo explicable (`motivo_modo_basico`).
- Búsqueda de viajes por origen, destino y ventana de fechas ("cualquier fecha" busca las próximas salidas en 30 días, ampliable a 90).
- Cálculo de precios con desglose de recargos de sillas preferenciales (máximo 5 pasajeros).
- Búsqueda de conexiones de hasta 2 tramos cuando no hay ruta directa.
- Consulta de compras y tiquetes por referencia (CMP-/TIQ-) solo para usuarios registrados.
- Historial de conversaciones sin límite de cantidad (el único límite es por consultas por hora y por día).
- Panel de chat con encabezado y caja de escribir fijos, desplazamiento solo en la zona de mensajes, y navegación desde el encabezado del sitio incluso con el panel maximizado.

### Clientes registrados

- Gestión del perfil.
- Reserva de sillas y compra de tiquetes.
- Pagos mediante pasarela simulada.
- Historial de compras y tiquetes.
- Cancelaciones y reembolsos.
- Historial de conversaciones con el asistente.

### Administración

- Gestión de rutas, buses y conductores.
- Programación y despacho de viajes.
- Gestión de clientes.
- Indicadores operativos y financieros.
- Reportes y exportaciones.
- Administración de imágenes de destinos y buses.

## Arquitectura

El backend utiliza una arquitectura por capas:

    Routers -> Services -> Repositories -> Models
                     |
                  Schemas

Organización principal:

    backend/
        app/
            core/
            integraciones/
            models/
            schemas/
            repositories/
            services/
            routers/
            main.py
        alembic/
        scripts/
        tests/
        docs/
    frontend/
        src/
            auth/
            components/
            pages/
            services/
            types/
            utils/
    docs/
    .github/workflows/

Los dominios principales son acceso, programación, venta y asistente.

## Desarrollo local

Requisitos:

- Python 3.12.
- Node.js 24.
- PostgreSQL 16.
- Docker Desktop si se utilizan contenedores.

Consultar la guía de puesta en marcha antes de configurar las variables de entorno.

### Backend

Desde backend:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements-dev.txt
    python -m pip check

Configurar las variables de entorno necesarias antes de iniciar el servidor. Consulta `backend/.env.example` para el listado completo, incluyendo las nuevas variables del asistente:

- `ASISTENTE_MAX_CONVERSACIONES_POR_USUARIO=200` (tope técnico soft-limit, nunca bloquea)
- `ASISTENTE_DIAS_BUSQUEDA=30` (ventana de búsqueda de viajes por defecto)
- `ASISTENTE_DIAS_BUSQUEDA_AMPLIADA=90` (ampliación si no hay resultados)
- `ASISTENTE_TIEMPO_MINIMO_CONEXION_MINUTOS=30` (tiempo mínimo entre tramos de conexión)
- `ASISTENTE_MAX_PASAJEROS=5` (máximo de pasajeros por consulta de precio)

    python -m uvicorn app.main:app --reload --port 8000

### Frontend

Desde frontend:

    npm ci
    npm run dev

Configurar las variables de entorno de Clerk y la URL del backend.

### Direcciones locales

- Backend: http://localhost:8000
- Estado del backend: http://localhost:8000/health
- Swagger en desarrollo: http://localhost:8000/docs
- Frontend: http://localhost:5173

## Pruebas y calidad

Desde backend:

    python -m ruff check app tests scripts alembic
    python -m pytest -q

Las pruebas de integración requieren una base PostgreSQL exclusiva para pruebas. Nunca deben ejecutarse contra Neon ni contra bases compartidas de producción.

Desde frontend:

    npm run lint
    npm run test
    npm run build
    npm audit

## Integración y despliegue continuo

GitHub Actions verifica:

- Pruebas del backend.
- Pruebas de integración con PostgreSQL.
- Cobertura de compras y cancelaciones.
- Calidad del código mediante Ruff.
- Consistencia de migraciones Alembic.
- Lint, pruebas y compilación del frontend.
- Escaneo de secretos.

El despliegue de producción está condicionado a las comprobaciones de CI y a la configuración autorizada de Render, Vercel y las migraciones.

## Flujo de trabajo Git

- Crear ramas independientes desde develop.
- Utilizar commits convencionales en inglés.
- Crear Pull Requests hacia develop.
- Aprobar las comprobaciones automáticas y la revisión requerida.
- Reservar main para versiones estables.

## Documentación técnica

| Documento | Descripción |
|---|---|
| [Arquitectura](docs/architecture.md) | Organización y responsabilidades del sistema |
| [Modelo de datos](docs/modelo-datos.md) | Entidades y reglas de persistencia |
| [ERD](docs/erd.md) | Diagrama relacional |
| [Backend](backend/README.md) | Configuración y funcionalidades de la API |
| [Frontend](frontend/README.md) | Configuración de la interfaz web |
| [Puesta en marcha](backend/docs/puesta-en-marcha.md) | Instalación y configuración |
| [Contrato HTTP](backend/docs/API.md) | Endpoints de la API |
| [Autenticación Clerk](docs/clerk-auth.md) | Identidad y autorización |
| [Validación JWT](docs/b3-jwt-validation.md) | Seguridad de tokens y correo |
| [Dependencias y CI](docs/b8-dependencies-ci.md) | Organización de dependencias |
| [Pruebas de integración](backend/PRUEBAS_INTEGRACION.md) | Infraestructura de pruebas |
| [Docker de producción](DOCKER_PRODUCCION.md) | Contenedores de producción |
| [CI/CD de producción](CI_CD_PRODUCCION.md) | Despliegue y migraciones |
| [Seguridad del repositorio](SEGURIDAD_REPOSITORIO.md) | Controles de seguridad |
| [Flujo Git](docs/git-workflow.md) | Convenciones de colaboración |

## Seguridad

Las credenciales y secretos deben mantenerse fuera del repositorio.

Los pagos utilizan una pasarela académica simulada y no procesan información real de tarjetas.

La documentación interactiva de la API se encuentra habilitada en desarrollo y restringida en producción.

## Estado del proyecto

Aplicación funcional en desarrollo, con funcionalidades de clientes, administración, ventas, autenticación y asistencia conversacional.

La integración y el despliegue de nuevas versiones están sujetos a revisión, pruebas automatizadas y configuración del entorno correspondiente.

## Documentación técnica B9

- [Informe de documentación y docstrings](docs/b9-documentation-docstrings.md).
- [Catálogo de endpoints](backend/docs/catalogo-endpoints.md).
