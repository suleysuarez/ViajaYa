# ViajaYa API

FastAPI y PostgreSQL con SQLAlchemy, Alembic y autenticación de Clerk. Los modelos están distribuidos en `app/models/{acceso,programacion,venta,asistente}`. Los routers de las áreas exponen las operaciones de la API. `app/repositories/programacion/cartelera.py` consulta salidas y disponibilidad. `app/repositories/venta/operaciones.py` agrupa las escrituras transaccionales de venta. El asistente conversacional usa `google-genai` con Function Calling de solo lectura, límites por solicitante/presupuesto diario (`app/services/asistente/limites_service.py`) y respaldo por reglas (`app/services/asistente/rules_service.py`), transmitiendo por SSE en `/asistente/chat` o JSON en `/asistente/consultas`. La migración inicial se encuentra en `alembic/versions`. Los scripts manuales de administrador y datos ficticios viven en `scripts/` y las pruebas en `tests/`.

- [Configuración, migración y pruebas](docs/puesta-en-marcha.md)
- [Endpoints por nivel de acceso](docs/API.md)
- [Regla oficial de ingresos y KPIs](docs/kpis-ingresos.md)
