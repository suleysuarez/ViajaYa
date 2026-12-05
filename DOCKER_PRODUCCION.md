
# M10 — Docker de producción

## 1. Objetivo

Preparar imágenes Docker independientes para ejecutar
el backend y frontend de ViajaYa en producción,
aplicando buenas prácticas de seguridad y despliegue.

## 2. Archivos incorporados

- backend/Dockerfile.prod
- backend/.dockerignore
- frontend/Dockerfile.prod
- frontend/.dockerignore
- frontend/nginx.conf
- docker-compose.prod.yml
- DOCKER_PRODUCCION.md

La configuración original de desarrollo se conserva.

## 3. Backend de producción

- Python 3.12 Slim.
- FastAPI 0.115.14 durante las pruebas.
- Usuario no privilegiado appuser, UID 10001.
- Uvicorn sin recarga automática.
- Un worker para evitar duplicar las tareas programadas.
- APP_ENV=production.
- Healthcheck mediante /health.
- Alembic incluido para ejecutar migraciones.
- Copia selectiva del código de aplicación.

## 4. Frontend de producción

Construcción multietapa:

1. Node.js 24 y npm ci.
2. Compilación TypeScript y Vite.
3. Copia de dist a Nginx sin privilegios.

Características:

- Usuario nginx, UID 101.
- Puerto interno 8080.
- Modo demostración desactivado.
- Compatibilidad con rutas SPA.
- Compresión gzip.
- Caché para recursos estáticos.
- Cabeceras HTTP de seguridad.
- Sin Node.js ni node_modules en la imagen final.

## 5. Construcción de imágenes

Desde la raíz del repositorio:

docker build -f backend/Dockerfile.prod -t viajaya-backend:prod backend

Para el frontend, proporcionar la URL pública del backend
y la clave PUBLICABLE de Clerk mediante argumentos de
construcción.

Nunca utilizar claves privadas como argumentos Docker.

## 6. Configuración de Docker Compose

El archivo docker-compose.prod.yml define los servicios
backend y frontend.

La configuración incluye:

- Red bridge independiente.
- Reinicio unless-stopped.
- no-new-privileges:true.
- cap_drop: ALL.
- Dependencia del frontend del healthcheck del backend.
- Puertos publicados únicamente en localhost.
- Ausencia de volúmenes que sustituyan el código.

Variables de configuración:

- BACKEND_ENV_FILE
- BACKEND_PORT
- FRONTEND_PORT
- VITE_API_BASE_URL
- VITE_CLERK_PUBLISHABLE_KEY

BACKEND_ENV_FILE debe apuntar a un archivo externo con
la configuración del backend.

Los archivos de entorno no deben versionarse.

## 7. Ejecución

Validar configuración:

docker compose -f docker-compose.prod.yml config --quiet

Construir imágenes:

docker compose -f docker-compose.prod.yml build

Aplicar migraciones antes de iniciar la aplicación:

docker compose -f docker-compose.prod.yml run --rm --no-deps backend python -m alembic upgrade head

Iniciar servicios:

docker compose -f docker-compose.prod.yml up -d

Consultar estado:

docker compose -f docker-compose.prod.yml ps

Consultar registros:

docker compose -f docker-compose.prod.yml logs --tail=50

## 8. Seguridad

Los archivos .dockerignore excluyen configuraciones
de entorno, claves, entornos virtuales, dependencias
locales, archivos temporales y cachés.

El backend conserva las medidas implementadas en M9:

- X-Content-Type-Options.
- Strict-Transport-Security.
- Content-Security-Policy.
- Referrer-Policy.
- X-Frame-Options.

Swagger, ReDoc y OpenAPI están deshabilitados
en producción.

## 9. Resultados de validación inicial

Commit base: a43df04.

Backend:

- 525 pruebas aprobadas.
- 43 pruebas de integración aprobadas.
- 13 advertencias no bloqueantes.
- Cobertura de compras: 96%.
- Cobertura de cancelaciones: 88.89%.
- Cobertura conjunta: 91.43%.

Frontend:

- 17 archivos de pruebas aprobados.
- 171 pruebas aprobadas.
- ESLint aprobado.
- Compilación de producción aprobada.
- npm ci sin vulnerabilidades reportadas.

Docker:

- Backend y frontend con estado healthy.
- Ejecución sin privilegios root.
- Migraciones Alembic aplicadas correctamente.
- PostgreSQL 16 local con 15 tablas.
- Migración actual: 0004_correo_unico.
- Alembic check sin diferencias.
- CORS validado.
- Endpoint /health con HTTP 200.
- Documentación de API con HTTP 404.

## 10. Tamaño inicial de las imágenes

Backend: 460 MB de espacio en disco.
Frontend: 92.7 MB de espacio en disco.

Mediciones obtenidas mediante Docker Desktop.

## 11. Advertencias y limitaciones

Docker genera advertencias SecretsUsedInArgOrEnv
para VITE_CLERK_PUBLISHABLE_KEY.

Esta variable es una clave publicable destinada
al navegador, no una clave privada.

Las pruebas de construcción utilizaron una clave vacía.
La autenticación real de Clerk no fue validada.

Nginx informa que no puede modificar default.conf
durante el inicio. Esto no impide su funcionamiento.

La validación se realizó en un entorno local aislado,
sin modificar la base de datos compartida de Neon.

Las comprobaciones de archivos sensibles no constituyen
una auditoría exhaustiva de todas las capas Docker.

El endpoint /health comprueba la disponibilidad HTTP,
no la disponibilidad de PostgreSQL.

La imagen backend no incluye los scripts administrativos
ni de carga de datos de desarrollo.

HTTPS y el despliegue público requieren configuración
adicional en la plataforma de alojamiento.

Durante B8 se separaron las dependencias de producción y desarrollo.
El Dockerfile de producción instala exclusivamente requirements.txt,
mientras que el Dockerfile de desarrollo utiliza requirements-dev.txt.

Pytest, Pytest-cov y Ruff quedan excluidos de producción.
HTTPX se conserva por su uso en la autenticación con Clerk.

Consulta la [documentación técnica de B8](docs/b8-dependencies-ci.md).

La automatización del despliegue y las migraciones
corresponde a M11.



## 12. Validación definitiva después de integrar A7b

Commit base de develop: 7674b56.
Pull Request integrado: #54.

Después de sincronizar la rama de M10 con develop,
se repitieron las pruebas del backend y se reconstruyó
la imagen Docker de producción.

### Backend

- 540 pruebas aprobadas.
- 0 pruebas fallidas.
- 13 advertencias no bloqueantes.
- Tiempo de ejecución: 15.19 segundos.
- 58 pruebas de integración PostgreSQL aprobadas.
- Tiempo de integración: 3.07 segundos.
- Ruff: todas las comprobaciones aprobadas.
- Cobertura de compras: 96%.
- Cobertura de cancelaciones: 93.33%.
- Cobertura conjunta: 94.29%.
- Cobertura mínima requerida: 71%.
- Alembic check sin nuevas operaciones.

### Frontend

Se conservan los resultados anteriores debido a que
los cambios de A7b no modificaron archivos del frontend.

- 171 pruebas aprobadas.
- 17 archivos de pruebas aprobados.
- ESLint aprobado.
- Compilación de producción aprobada.

### Docker

- Imagen backend reconstruida correctamente.
- Backend y frontend con estado healthy.
- Conexión a PostgreSQL local verificada.
- Endpoint /health con HTTP 200.
- Endpoint /docs con HTTP 404.
- Cabeceras de seguridad de M9 activas.

### Resultado consolidado

- Backend: 540 pruebas.
- Frontend: 171 pruebas.
- Total: 711 pruebas aprobadas.
- Pruebas fallidas: 0.

La validación se realizó con una base de datos local
aislada. No se modificó la base de datos Neon.

Queda pendiente la validación de CI en GitHub,
la autenticación real mediante Clerk y el despliegue
público con HTTPS.
