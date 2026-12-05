# B8 — Organización de dependencias y fortalecimiento del CI

## 1. Objetivo

Separar las dependencias de producción y desarrollo, fortalecer las comprobaciones automáticas de calidad y conservar la estabilidad funcional de ViajaYa.

## 2. Organización de dependencias

### requirements.txt

Contiene las 13 dependencias directas necesarias para ejecutar el backend, incluyendo las relacionadas con:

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
| Espacio en disco | 488 MB | 430 MB |
| Tamaño del contenido | 112 MB | 96.4 MB |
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
| OpenAI | 2.54.0 |
| Node | 24 |
| Vitest | 5.1.2 |
| Vite | 6.4.6 |

Se conservaron los rangos de versiones de las dependencias directas de Python para evitar introducir actualizaciones mayores no evaluadas.

## 9. Resultados de validación local

| Indicador | Resultado |
|---|---:|
| Backend completo | 667/667 |
| Integración PostgreSQL | 66/66 |
| Frontend | 241/241 |
| Total de pruebas | 908/908 |
| Cobertura de compra | 96% |
| Cobertura de cancelación | 93.33% |
| Cobertura combinada | 94.29% |
| Errores de Ruff | 0 |
| Vulnerabilidades npm detectadas | 0 |
| Actionlint | Código de salida 0 |
| ESLint | 0 errores, 1 advertencia |
| Compilación frontend | 3.02 segundos |

Las 66 pruebas de integración están incluidas en las 667 pruebas del backend.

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

## 11. Sincronización final con develop

Se incorporaron los cambios de develop hasta el commit 8bd60d1.

Durante la integración:

- Se resolvieron dos conflictos en los archivos de gestión, conservando las funcionalidades actualizadas del equipo.
- Se conservó la dependencia openai utilizada por el proveedor Groq.
- Se corrigieron siete errores de Ruff presentes en la versión integrada.
- Se verificaron las tres pruebas específicas de proveedores del asistente.
- Se ejecutaron nuevamente todas las pruebas del backend y frontend.
- Se reconstruyeron y verificaron ambas imágenes Docker.

La regresión pasó de 881 a 908 pruebas aprobadas debido a las nuevas pruebas incorporadas por el equipo.

La imagen de producción ocupa 58 MB menos en disco que la de desarrollo, una diferencia del 11.89%.

No se realizaron conexiones reales con los proveedores de inteligencia artificial ni despliegues en producción.

La validación remota de GitHub Actions permanece pendiente de la publicación del Pull Request.
