# A3b/M4 — Correo único y conflictos de identidad de Clerk

## 1. Objetivo

Garantizar que un correo electrónico no pueda estar asociado a dos identidades diferentes de Clerk dentro de ViajaYa, evitando duplicidad de usuarios y conflictos de autenticación.

## 2. Implementación

- Normalización de correos electrónicos a minúsculas y eliminación de espacios externos.
- Búsqueda de usuarios por correo normalizado.
- Conservación del identificador de Clerk como identificador de autenticación.
- Detección de conflictos entre identidades diferentes.
- Respuesta HTTP 409 específica para correos duplicados.
- Protección de registros concurrentes mediante un índice único en PostgreSQL.
- Manejo de errores de integridad mediante savepoints.
- Conservación del comportamiento de los demás errores HTTP.

## 3. Contrato con el frontend

Endpoint: GET /acceso/me

Estado HTTP: 409 Conflict

Respuesta:

```json
{
  "detail": "El correo electrónico ya está asociado a otra identidad de Clerk."
}
```

El frontend integrado mediante el PR #38 detecta el estado HTTP 409 y orienta al usuario para ingresar con su identidad original o recuperar su cuenta.

## 4. Migración de base de datos

- Revision: 0004_correo_unico
- Down revision: 0006_indices_fk
- Índice: uq_usuario_correo_normalizado
- Expresión: lower(TRIM(BOTH FROM correo))
- Tipo: índice único funcional.

La migración comprueba la existencia de correos duplicados antes de modificar los datos.

Si encuentra duplicados históricos, detiene la ejecución y requiere revisión manual. No elimina usuarios, no vincula identidades y no modifica las relaciones de compras, tiquetes o puntos.

El downgrade elimina el índice funcional, pero no recupera el formato original de los correos normalizados.

## 5. Archivos modificados

- app/core/exceptions.py
- app/models/acceso/usuario.py
- app/repositories/acceso/usuario.py
- app/services/acceso/auth_service.py
- tests/test_modelos_indices.py

## 6. Archivos nuevos

- alembic/versions/0004_correo_unico.py
- tests/test_correo_duplicado.py
- tests/test_correo_duplicado_api.py
- tests/integration/test_correo_unico.py
- tests/integration/test_migracion_correo.py
- CORREO_UNICO.md

## 7. Pruebas automatizadas

| Categoría | Pruebas aprobadas |
|---|---:|
| Pruebas unitarias M4 | 13 |
| Pruebas HTTP M4 | 6 |
| Pruebas PostgreSQL M4 | 12 |
| Pruebas de migración | 2 |
| Total de pruebas nuevas | 33 |
| Pruebas preexistentes | 366 |
| Total del backend | 399 |

Resultado: 399 pruebas aprobadas, 0 fallidas y 12 advertencias preexistentes relacionadas con SQLite.

## 8. Validaciones técnicas

- Ruff aprobado en los archivos modificados.
- Migración aplicada correctamente en PostgreSQL 16 local.
- Alembic check sin diferencias.
- Prueba de concurrencia con dos conexiones independientes aprobada.
- Protección de usuarios históricos comprobada.
- Git diff --check sin errores.

## 9. Entorno de pruebas

- Python 3.12.10.
- Pytest 8.4.2.
- PostgreSQL 16 mediante Docker.
- Base de datos local aislada viajaya_test.

No se realizaron modificaciones sobre la base de datos compartida de Neon.

## 10. Alcance y consideraciones pendientes

No se realiza vinculación automática de cuentas de Clerk.

La validación adicional del claim email_verified y de la audiencia del token corresponde a B3.

Las pruebas HTTP utilizan identidades simuladas. La verificación de extremo a extremo con Clerk y el frontend deberá realizarse conjuntamente con el responsable de frontend.

## 11. Estado

Implementación del backend terminada y validada localmente. Pendiente de revisión del Pull Request, ejecución de CI e integración definitiva con el frontend.