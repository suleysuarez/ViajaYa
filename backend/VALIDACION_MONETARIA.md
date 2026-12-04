# M2b - Validación de importes monetarios

## 1. Objetivo

Validar los importes monetarios recibidos por la API antes
de ejecutar operaciones en PostgreSQL, evitando errores
de desbordamiento numérico y pérdida de precisión decimal.

## 2. Problema identificado

Los esquemas administrativos únicamente establecían
restricciones mínimas mediante ge=0 y gt=0.

No existían límites máximos ni restricciones sobre la
cantidad de dígitos y posiciones decimales.

## 3. Solución implementada

Archivo modificado:

- app/schemas/gestion.py

Campos modificados:

| Clase | Campo | Mínimo | Máximo |
|---|---|---:|---:|
| Ruta | precio_base | 0 | 99999999.99 |
| Salida | precio | 0.01 | 99999999.99 |
| Categoria | recargo | 0 | 99999999.99 |

Restricciones implementadas:

- max_digits=10
- decimal_places=2
- le=Decimal("99999999.99")

Se conservaron las restricciones mínimas originales.

## 4. Compatibilidad con PostgreSQL

Los tres campos corresponden a columnas NUMERIC(10,2).

Este tipo permite ocho dígitos enteros y dos decimales.

El valor máximo representable es 99999999.99.

No se requieren cambios en los modelos SQLAlchemy
ni nuevas migraciones de Alembic.

## 5. Endpoints afectados

- POST /programacion/rutas
- PUT /programacion/rutas/{id}
- POST /programacion/viajes
- PUT /programacion/buses/{id}/sillas/{silla}

Las solicitudes con importes inválidos devuelven HTTP 422.

## 6. Pruebas automatizadas

Archivos creados:

- tests/test_importes_monetarios.py
- tests/test_importes_api.py

Casos evaluados:

- Importes positivos válidos.
- Valores máximos permitidos.
- Valores superiores al máximo.
- Importes negativos.
- Exceso de posiciones decimales.
- Valores iguales a cero.
- NaN e Infinity.
- Entradas no numéricas.
- Respuestas HTTP 422.
- Identificación del campo inválido.
- Ausencia de llamadas al servicio ante entradas inválidas.

## 7. Resultados locales

Validación realizada después del rebase con develop,
commit base 497c58a.

| Categoría | Aprobadas |
|---|---:|
| Pruebas existentes | 228 |
| Validación de esquemas | 57 |
| Validación HTTP | 52 |
| Pruebas de integración PostgreSQL | 29 |
| Total del backend | 366 |

Nuevas pruebas aportadas por M2b: 109.

- Pruebas fallidas: 0.
- Ruff: aprobado.
- Alembic check: aprobado.
- Migración 0005 aplicada en PostgreSQL local.
- Contrato JSON de errores HTTP 422 validado.
- Advertencias existentes de SQLite: 12.

### Cobertura de integración

| Servicio | Cobertura |
|---|---:|
| compra_service.py | 96 % |
| cancelacion_service.py | 88,89 % |
| Total | 91,43 % |

Ambos servicios conservan una cobertura superior al 70 %.

La ejecución remota de GitHub Actions queda pendiente
de validación mediante el Pull Request.

## 8. Ejecución de pruebas

Desde el directorio backend:

    python -m pytest tests/test_importes_monetarios.py tests/test_importes_api.py -v

    python -m ruff check app/schemas/gestion.py tests/test_importes_monetarios.py tests/test_importes_api.py

## 9. Consideraciones y alcance

- No se modificaron las reglas de negocio existentes.
- No se modificaron las migraciones.
- No se utilizó la base de datos compartida de Neon.
- Se utiliza Decimal para preservar la precisión monetaria.
- Las pruebas HTTP utilizan dependencias simuladas.
- No se realizan escrituras reales en PostgreSQL.
- La validación corresponde a importes individuales,
  no a posibles desbordamientos de importes calculados.