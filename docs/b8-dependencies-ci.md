# B8 — Organización de dependencias y fortalecimiento del CI

## 1. Objetivo

Separar las dependencias de producción y desarrollo, fortalecer las comprobaciones automáticas de calidad y conservar la estabilidad funcional de ViajaYa.

## 2. Organización de dependencias

### requirements.txt

Contiene las 12 dependencias directas necesarias para ejecutar el backend, incluyendo las relacionadas con:

- FastAPI y Uvicorn.
- PostgreSQL, SQLAlchemy y Alembic.
- Configuración y autenticación JWT.
- HTTPX.
- Programación de tareas.
- Inteligencia artificial.
- Generación de reportes.

HTTPX permanece como dependencia de producción debido a su utilización en el servicio de verificación de identidad de Clerk implementado en B3.

### requirements-dev.txt

Incluye las dependencias de producción mediante `-r requirements.txt` y añade las herramientas de desarrollo:

- Pytest.
- Pytest-cov.
- Ruff.

### requirements-test.txt

Se conserva como archivo de compatibilidad con las instrucciones anteriores. Su contenido referencia requirements-dev.txt.

## 3. Instalación

### Producción

Desde el directorio backend:

```bash
python -m pip install -r requirements.txt
python -m pip check
```

### Desarrollo y pruebas

Desde el directorio backend:

```bash
python -m pip install -r requirements-dev.txt
python -m pip check
```

### Comprobación de calidad

```bash
python -m ruff check app tests scripts alembic
```

### Ejecución de pruebas

```bash
python -m pytest -q
```

Las pruebas de integración deben utilizar una base de datos PostgreSQL exclusiva para pruebas.

## 4. Correcciones de calidad

Se corrigieron 14 errores de Ruff existentes en la rama develop:

- 10 errores E501: líneas demasiado largas.
- 3 errores I001: importaciones desordenadas.
- 1 error F401: importación sin utilizar.

También se eliminaron espacios sobrantes introducidos durante la edición.

Los cambios se limitaron a ajustes de formato, organización de importaciones y eliminación de una importación sin uso, sin modificar intencionalmente las reglas de negocio.

## 5. Fortalecimiento del CI

El workflow de integración continua incorpora:

- Instalación mediante requirements-dev.txt para el job de pruebas.
- Caché de los archivos de dependencias correspondientes.
- Comprobación de compatibilidad mediante pip check.
- Ejecución global de Ruff sobre app, tests, scripts y alembic.

Se conservan:

- Python 3.12.
- PostgreSQL 16.
- Node 24.
- npm ci.
- Pruebas unitarias y de integración.
- Cobertura mínima del 71%.
- Validación individual de cobertura de compra y cancelación.
- Comprobaciones de migraciones Alembic.
- Nombres originales de los jobs de GitHub Actions.

## 6. Docker

El Dockerfile de desarrollo instala requirements-dev.txt.

El Dockerfile de producción continúa instalando exclusivamente requirements.txt.

Se comprobó en imágenes Docker nuevas que HTTPX está disponible en producción y que Pytest, Pytest-cov y Ruff no están instalados.

| Indicador | Desarrollo | Producción |
|---|---:|---:|
| Espacio en disco | 463 MB | 405 MB |
| Tamaño del contenido | 109 MB | 93.8 MB |
| Pip check | Aprobado | Aprobado |

La imagen de producción presenta una diferencia de 58 MB respecto a la imagen de desarrollo construida durante las validaciones de B8.

La comparación corresponde a las imágenes actuales y no representa una medición aislada de la reducción causada únicamente por B8.

## 7. Seguridad de dependencias del frontend

Se identificó una vulnerabilidad de severidad baja en la dependencia indirecta minimatch.

Referencia: GHSA-3924-r96c-gp9w.

Se actualizó minimatch de la versión 11.0.9 a la versión 11.0.10 mediante npm audit fix, sin utilizar la opción force.

Se verificó la corrección mediante una instalación limpia con npm ci.

Resultados:

- npm audit: 0 vulnerabilidades detectadas.
- npm audit --omit=dev: 0 vulnerabilidades detectadas.
- Pruebas del frontend: aprobadas.
- Compilación: aprobada.

## 8. Versiones verificadas

| Herramienta | Versión |
|---|---|
| Python | 3.12.10 |
| Pytest | 8.4.2 |
| Pytest-cov | 7.1.0 |
| Ruff | 0.17.6 |
| HTTPX | 0.29.0 |
| Node | 24 |
| Vitest | 5.1.2 |
| Vite | 6.4.6 |

Se conservaron los rangos de versiones de las dependencias directas de Python para evitar introducir actualizaciones mayores no evaluadas.

## 9. Resultados de validación local

| Indicador | Resultado |
|---|---:|
| Backend completo | 656/656 |
| Integración PostgreSQL | 66/66 |
| Frontend | 225/225 |
| Total de pruebas | 881/881 |
| Cobertura de compra | 96% |
| Cobertura de cancelación | 93.33% |
| Cobertura combinada | 94.29% |
| Errores de Ruff | 0 |
| Vulnerabilidades npm detectadas | 0 |
| Actionlint | Código de salida 0 |
| ESLint | 0 errores, 1 advertencia |
| Compilación frontend | 2.63 segundos |

Las 66 pruebas de integración están incluidas en las 656 pruebas del backend.

Las validaciones del backend se realizaron utilizando entornos virtuales nuevos y una base de datos PostgreSQL local.

Alembic se encuentra en la revisión 0008_asistente_tokens, sin operaciones de actualización pendientes.

## 10. Limitaciones y mantenimiento futuro

- Se mantienen 13 advertencias preexistentes del backend.
- Se mantiene una advertencia de ESLint relacionada con cargarCupo en Assistant.tsx.
- Se conserva una advertencia de React relacionada con fetchPriority.
- Las actualizaciones mayores de React, ESLint, TypeScript, Pytest y otras dependencias deberán evaluarse por separado.
- Los rangos de versiones de Python permiten resolver versiones diferentes en instalaciones futuras; no constituyen un archivo de bloqueo completo.
- Pip check valida la compatibilidad declarada entre paquetes, no la ausencia de vulnerabilidades de seguridad.
- Dependabot continuará facilitando la revisión periódica de actualizaciones.
- No se modificó la base de datos Neon ni la configuración de producción compartida.

Estado: implementación y validaciones locales completadas. Pendiente de revisión final, publicación del Pull Request y aprobación del CI remoto.