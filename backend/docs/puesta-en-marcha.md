# Preparar la cartelera de ViajaYa

Esta rama incorpora una migración inicial de PostgreSQL, la búsqueda pública por origen, destino y fecha y el mapa de sillas. La demo del frontend sigue seleccionándose con VITE_DEMO_MODE=true.

## Configuración local

Desde la raíz del repositorio, copia `.env.example` como `.env`. La responsable de la base coloca en `DATABASE_URL` la URL de Neon con el controlador `postgresql+psycopg://` y SSL. Define `CORS_ORIGINS` con el origen exacto del frontend y `VITE_API_URL` con la dirección pública del backend, o http://localhost:8000 para desarrollo.

```sh
docker compose build
docker compose run --rm backend python -m pytest -q
docker compose run --rm backend alembic upgrade head --sql
```

El último comando genera SQL offline para revisión. Si Neon ya contiene tablas, compara su esquema con la revisión antes de aplicarla. Cuando la responsable confirme que corresponde a esa base, puede ejecutar los siguientes comandos:

```sh
docker compose run --rm backend alembic upgrade head
docker compose up
```

Consulta `http://localhost:8000/docs` y abre el frontend en `http://localhost:5173`. Una base recién creada devuelve listas vacías hasta que tenga rutas, buses, sillas, conductores y salidas futuras.

| Operación pública | Respuesta |
|---|---|
| GET /health | Estado del proceso |
| GET /programacion/viajes?origen=Pamplona&destino=Cúcuta&fecha=AAAA-MM-DD | Salidas futuras y número de sillas libres |
| GET /programacion/viajes/{id} | Detalle de la salida |
| GET /programacion/viajes/{id}/sillas | Sillas libres, reservadas u ocupadas y recargos |

Las pruebas de contrato sustituyen la conexión por un doble. La verificación de PostgreSQL, de sus restricciones concurrentes y del despliegue corresponde a la integración con la base del equipo.
