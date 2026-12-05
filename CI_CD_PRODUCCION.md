
# M11 — Automatización CI/CD y migraciones

## 1. Objetivo

Automatizar el despliegue de ViajaYa después de
una ejecución satisfactoria de integración continua.

## 2. Archivos modificados

- .github/workflows/cd.yml
- scripts/test_cd.py
- CI_CD_PRODUCCION.md

## 3. Flujo de despliegue

1. Actualización de main.
2. Ejecución del workflow CI.
3. Comprobación del resultado exitoso.
4. Verificación del commit autorizado.
5. Ejecución de migraciones Alembic.
6. Activación del Deploy Hook de Render.
7. Seguimiento del estado del despliegue.
8. Verificación del SHA desplegado.
9. Smoke test del backend.
10. Despliegue del frontend en Vercel, si está habilitado.

## 4. Variables de GitHub Actions

Configurar como variables de repositorio:

- ENABLE_RENDER_DEPLOY
- ENABLE_VERCEL_DEPLOY
- RENDER_SERVICE_ID
- BACKEND_HEALTH_URL

Los despliegues deben permanecer desactivados hasta
obtener autorización del equipo.

## 5. Secretos requeridos

Configurar preferiblemente en el entorno production:

- PRODUCTION_DATABASE_URL
- RENDER_DEPLOY_HOOK
- RENDER_API_KEY
- VERCEL_TOKEN
- VERCEL_ORG_ID
- VERCEL_PROJECT_ID

No almacenar valores reales en el repositorio.

## 6. Migraciones

Antes de activar Render se ejecutan:

python -m alembic upgrade head
python -m alembic current
python -m alembic check

Si alguna operación falla, el trabajo se interrumpe.

Migración actual: 0004_correo_unico.

## 7. Seguridad y control

- Despliegues limitados a main.
- Dependencia de CI exitoso.
- Verificación del repositorio de origen.
- Checkout del SHA validado.
- Comprobación de vigencia del commit.
- Concurrencia controlada.
- Permisos mínimos de GitHub Actions.
- Entorno production.
- Tiempos máximos de ejecución.
- Credenciales almacenadas como secretos.
- Despliegues habilitados explícitamente.

## 8. Verificación de Render

El Deploy Hook recibe el SHA del commit autorizado.

La respuesta HTTP 200 debe incluir un identificador
de despliegue válido.

El workflow consulta el estado del despliegue mediante
la API de Render hasta comprobar el estado live.

También valida que el commit desplegado corresponda
al commit que superó el CI.

Una respuesta HTTP 202 provoca un fallo controlado
porque no proporciona un identificador verificable.

## 9. Smoke test

La URL configurada debe responder con HTTP 200 y:

{"status":"ok"}

Las respuestas incorrectas, errores HTTP y problemas
de conexión provocan un fallo después de los intentos
establecidos.

## 10. Validaciones locales

Commit base: f2415d8.

Backend:

- 551 pruebas aprobadas.
- 64 pruebas de integración incluidas.
- 13 advertencias no bloqueantes.
- Cobertura de compras: 96%.
- Cobertura de cancelaciones: 93.33%.
- Cobertura conjunta: 94.29%.
- Ruff aprobado.

Frontend:

- 167 pruebas aprobadas.
- 17 archivos de pruebas aprobados.
- ESLint: 0 errores y 1 advertencia.
- Compilación de producción aprobada.
- npm ci: 0 vulnerabilidades reportadas.

Automatización:

- Actionlint aprobado.
- Migraciones locales aprobadas.
- Alembic check sin diferencias.
- 17 simulaciones iniciales aprobadas.

## 11. Reproducir las simulaciones

Crear una imagen temporal con el siguiente Dockerfile:

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends bash jq curl && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir PyYAML==6.0.4
WORKDIR /repo

Construirla con la etiqueta viajaya-cd-test:local.

Desde PowerShell, en la raíz del repositorio:

docker run --rm --network none -v "${PWD}:/repo:ro" -w /repo viajaya-cd-test:local python scripts/test_cd.py

Las simulaciones utilizan respuestas ficticias y
se ejecutan sin conexión de red.

## 12. Configuración previa a la activación

El administrador del repositorio debe:

- Incorporar los workflows a main mediante el
  procedimiento autorizado por el equipo.
- Configurar el entorno production y sus protecciones.
- Configurar las variables y secretos requeridos.
- Verificar que Render esté conectado al repositorio
  y configurado para desplegar commits Git.
- Verificar que Render utilice backend/Dockerfile.prod
  si se selecciona el despliegue mediante Docker.
- Revisar y desactivar automatizaciones externas
  que puedan omitir las comprobaciones del CD.
- Confirmar la base de datos de producción autorizada.
- Preparar respaldo y procedimiento de recuperación.
- Validar el flujo en un entorno de staging.

## 13. Limitaciones

No se ejecutaron migraciones sobre Neon.

No se activaron despliegues reales en Render o Vercel.

Las simulaciones no sustituyen las pruebas reales
del workflow en GitHub Actions.

Una respuesta HTTP 202 puede dejar un despliegue
en cola en Render aunque el workflow falle.

El fallo del smoke test no realiza rollback automático.

La comprobación de vigencia del SHA reduce el riesgo
de desplegar versiones anteriores, pero no elimina
todas las condiciones de carrera externas.

Las migraciones deben ser compatibles con la versión
de la aplicación que continúa en ejecución durante
el proceso de despliegue.

El endpoint /health comprueba disponibilidad HTTP,
no la disponibilidad de PostgreSQL.

La activación definitiva requiere autorización
y validación del equipo responsable.


## 14. Resultados definitivos de M11

Se completaron 22 pruebas simuladas del workflow:

- Activación de Render: 4/4.
- Seguimiento del despliegue: 5/5.
- Smoke test: 8/8.
- Control de migraciones: 5/5.

Las pruebas verificaron que los fallos de upgrade,
current y check impiden continuar con la activación
del Deploy Hook en los comandos encadenados.

También se verificó el rechazo de una configuración
sin DATABASE_URL.

Resultados consolidados:

- Backend: 551 pruebas aprobadas.
- Frontend: 167 pruebas aprobadas.
- Automatización CD: 22 pruebas aprobadas.
- Total: 740 pruebas aprobadas.
- Pruebas fallidas: 0.
- Actionlint: código de salida 0.
- Git diff check: sin errores.

Las simulaciones se ejecutaron en Docker con
--network none, sin acceso a servicios externos.

La implementación se encuentra validada localmente.
La ejecución completa del workflow en GitHub Actions,
la configuración del entorno production y el despliegue
real quedan pendientes de autorización y validación
por parte del equipo.
