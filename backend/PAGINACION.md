
# M1 — Límites de paginación de la API

Autor: Brayan
Rama: fix/m1-pagination-limits

## Problema identificado

Los endpoints paginados permitían recibir valores de page
excesivamente grandes, lo que podía provocar errores en
las consultas de base de datos.

## Solución implementada

Se establecieron restricciones de validación mediante
FastAPI Query para los parámetros de paginación.

| Parámetro | Mínimo | Máximo |
|---|---:|---:|
| page | 1 | 10000 |
| size | 1 | 100 |

Los valores fuera de estos límites generan HTTP 422.

Se conservaron los valores predeterminados existentes
de cada endpoint.

## Endpoints modificados

- GET /programacion/rutas
- GET /programacion/viajes
- GET /venta/mis-compras
- GET /venta/mis-tiquetes
- GET /venta/admin/{recurso}
- GET /acceso/admin/clientes
- GET /acceso/admin/clientes/{id}/compras

## Archivos modificados

- app/routers/programacion/rutas.py
- app/routers/programacion/viajes.py
- app/routers/venta/compras.py
- app/routers/venta/tiquetes.py
- app/routers/gestion.py

## Pruebas automatizadas

Se agregó tests/test_paginacion.py con 77 casos:

- 28 pruebas de páginas inválidas.
- 28 pruebas de tamaños inválidos.
- 7 pruebas de restricciones OpenAPI.
- 14 comprobaciones de valores límite del contrato.

Resultado: 77 pruebas aprobadas.

Las pruebas utilizan dependencias simuladas y no
requieren una conexión a la base de datos compartida.

Las comprobaciones de OpenAPI validan el contrato,
pero no sustituyen las pruebas funcionales HTTP 200
con valores límite válidos.

## Ejecutar las pruebas

python -m pytest tests/test_paginacion.py -q

## Compatibilidad

No se modificaron los modelos de datos, los servicios,
los repositorios ni el frontend.

No se requieren migraciones.

El único cambio del contrato es el límite máximo
de 10000 para el parámetro page.
