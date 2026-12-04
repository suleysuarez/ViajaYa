
# M9 — Seguridad HTTP en producción

## 1. Objetivo

Fortalecer la seguridad del backend de ViajaYa mediante
la separación de entornos, la desactivación de la
documentación pública en producción y la incorporación
de cabeceras HTTP de seguridad.

## 2. Configuración de entornos

Se agregó la variable APP_ENV, que admite dos valores:

- development
- production

El valor predeterminado es development para conservar
la compatibilidad con los entornos locales existentes.

Los valores desconocidos son rechazados mediante
validación de Pydantic.

Para el despliegue en producción se debe establecer:

APP_ENV=production

## 3. Documentación de la API

| Endpoint | Desarrollo | Producción |
|---|---|---|
| /docs | 200 | 404 |
| /redoc | 200 | 404 |
| /openapi.json | 200 | 404 |
| /docs/oauth2-redirect | Disponible | 404 |
| /health | 200 | 200 |

## 4. Cabeceras de seguridad

En producción se incorporan las siguientes cabeceras:

| Cabecera | Valor |
|---|---|
| X-Content-Type-Options | nosniff |
| Strict-Transport-Security | max-age=31536000 |
| Content-Security-Policy | Política restrictiva |
| Referrer-Policy | no-referrer |
| X-Frame-Options | DENY |

La política Content-Security-Policy contiene:

- default-src 'none'
- frame-ancestors 'none'
- base-uri 'none'
- form-action 'none'

Estas medidas reducen riesgos relacionados con la
interpretación incorrecta de contenido, clickjacking,
carga de recursos no autorizados y exposición de
información de referencia.

## 5. Manejo de errores internos

Se incorporó un manejador de excepciones no controladas
en producción que devuelve HTTP 500 con el mensaje:

Internal Server Error

La respuesta incluye las cabeceras de seguridad y no
expone detalles internos de la excepción.

Los manejadores existentes de HTTPException,
RequestValidationError e IntegrityError se conservan.

## 6. Compatibilidad

Se conserva el comportamiento habitual de CORS,
los endpoints existentes, la autenticación de Clerk
y las tareas programadas de la aplicación.

El middleware restrictivo no se habilita en desarrollo,
permitiendo utilizar Swagger y ReDoc normalmente.

No se requieren nuevas dependencias ni migraciones.

## 7. Pruebas automatizadas

| Categoría | Aprobadas |
|---|---:|
| Pruebas existentes del backend | 473 |
| Pruebas nuevas de seguridad M9 | 28 |
| Total | 501 |

Resultados:

- 501 pruebas aprobadas.
- 0 pruebas fallidas.
- 12 advertencias preexistentes.
- Ruff check y format aprobados.
- Alembic check sin diferencias.
- Rebase con develop sin conflictos.
- Tiempo de ejecución: 15,10 segundos.

Las pruebas específicas verifican ambos entornos,
las cabeceras HTTP, la documentación de la API,
CORS y las respuestas de error.

## 8. Entorno de pruebas

- Python 3.12.10.
- PostgreSQL 16 mediante Docker.
- Base de datos local aislada.
- Migración vigente: 0004_correo_unico.
- Base final de develop: 6c4fcb6.

No se modificó la base de datos compartida de Neon.

## 9. Consideraciones para el despliegue

- Configurar APP_ENV=production.
- Garantizar que la aplicación se sirva mediante HTTPS.
- Verificar las cabeceras en el dominio desplegado.
- Mantener configurados los orígenes permitidos de CORS.
- Aplicar políticas independientes al servidor frontend.

HSTS requiere una conexión HTTPS válida para que
el navegador aplique la política.

Las cabeceras protegen las respuestas generadas por
la aplicación, no los errores generados directamente
por un proxy externo.

El comportamiento de CORS ante excepciones internas
no controladas permanece sin modificaciones.

La validación del despliegue real queda pendiente.

## 10. Archivos modificados y nuevos

- .env.example
- backend/app/core/config.py
- backend/app/core/security_headers.py
- backend/app/main.py
- backend/tests/test_seguridad_produccion.py
- backend/SEGURIDAD_PRODUCCION.md
