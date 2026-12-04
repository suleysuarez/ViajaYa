# M3b — Validación de rutas y horarios de viajes

## 1. Objetivo

Garantizar que las solicitudes administrativas con rutas u horarios inválidos sean rechazadas mediante HTTP 422 y mensajes específicos, antes de ejecutar operaciones de almacenamiento.

## 2. Problema identificado

Los esquemas de entrada no verificaban las siguientes condiciones:

- Que el origen y el destino fueran diferentes.
- Que la fecha de llegada fuera posterior a la fecha y hora de salida.

Estas situaciones podían generar errores de integridad en PostgreSQL y respuestas HTTP 409 genéricas.

## 3. Solución implementada

Se incorporaron validadores de Pydantic mediante `field_validator` y `ValidationInfo` en `app/schemas/gestion.py`.

### Validación de rutas

- Rechaza origen y destino iguales.
- Ignora diferencias entre mayúsculas y minúsculas.
- Ignora espacios externos durante la comparación.
- Conserva los valores originales de las ciudades.
- Identifica el campo destino en la respuesta de validación.

Mensaje: El origen y el destino deben ser diferentes.

### Validación de viajes

- Rechaza llegadas anteriores a la salida.
- Rechaza llegadas iguales a la salida.
- Permite viajes que finalizan en días posteriores.
- Rechaza horarios con zonas horarias explícitas.
- Conserva la validación existente de horarios futuros en el servicio.

Mensaje: La fecha de llegada debe ser posterior a la fecha y hora de salida.

## 4. Endpoints afectados

| Método | Endpoint |
|---|---|
| POST | /programacion/rutas |
| PUT | /programacion/rutas/{id} |
| POST | /programacion/viajes |

Las solicitudes inválidas devuelven HTTP 422 con el código PeticionInvalida y el detalle del campo correspondiente.

## 5. Compatibilidad

Se conservaron las validaciones monetarias de M2b, los endpoints existentes, los servicios administrativos y las restricciones de PostgreSQL.

No se requieren nuevas migraciones ni modificaciones del esquema de la base de datos.

## 6. Pruebas automatizadas

| Categoría | Aprobadas |
|---|---:|
| Pruebas unitarias nuevas | 21 |
| Pruebas HTTP nuevas | 15 |
| Pruebas preexistentes sin integración | 357 |
| Pruebas de integración PostgreSQL | 29 |
| Total | 422 |

Resultados:

- 422 pruebas aprobadas.
- 0 pruebas fallidas.
- 12 advertencias preexistentes.
- Cobertura de compra_service: 96 %.
- Cobertura de cancelacion_service: 88,89 %.
- Cobertura conjunta: 91,43 %.

## 7. Entorno de validación

- Python 3.12.10.
- PostgreSQL 16 mediante Docker.
- Base de datos local aislada.
- Migración vigente: 0007_asistente_limites.
- Alembic check sin diferencias.
- Ruff aprobado.
- Base inicial de develop: d10ac97.

No se modificó la base de datos compartida de Neon.

## 8. Limitaciones

La comparación de ciudades ignora mayúsculas y espacios externos, pero no realiza equivalencias entre nombres alternativos o diferencias de acentuación.

Las pruebas HTTP utilizan dependencias simuladas. Las pruebas PostgreSQL existentes verifican la compatibilidad general del backend.

## 9. Archivos

- app/schemas/gestion.py
- tests/test_validacion_rutas_viajes.py
- tests/test_validacion_rutas_viajes_api.py
- VALIDACION_RUTAS_VIAJES.md