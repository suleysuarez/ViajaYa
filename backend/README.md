# ViajaYa API

FastAPI y PostgreSQL con SQLAlchemy, Alembic y autenticación de Clerk. Los modelos están distribuidos en `app/models/{acceso,programacion,venta,asistente}`. Los routers de las áreas exponen las operaciones de la API. `app/repositories/programacion/cartelera.py` consulta salidas y disponibilidad. `app/repositories/venta/operaciones.py` agrupa las escrituras transaccionales de venta. El asistente conversacional usa `google-genai` con Function Calling de solo lectura, límites por solicitante/presupuesto diario (`app/services/asistente/limites_service.py`) y respaldo por reglas (`app/services/asistente/rules_service.py`), transmitiendo por SSE en `/asistente/chat` o JSON en `/asistente/consultas`. La migración inicial se encuentra en `alembic/versions`. Los scripts manuales de administrador y datos ficticios viven en `scripts/` y las pruebas en `tests/`.

- [Configuración, migración y pruebas](docs/puesta-en-marcha.md)
- [Endpoints por nivel de acceso](docs/API.md)
- [Regla oficial de ingresos y KPIs](docs/kpis-ingresos.md)


## Historial y presupuesto de tokens del asistente

Los clientes registrados conservan sus conversaciones en PostgreSQL; los visitantes no crean historial en servidor y pueden enviar un contexto efímero de hasta 3 mensajes en total (incluida la pregunta actual) en cada solicitud. El backend limita el contexto enviado a Gemini a 6 mensajes para registrados y 3 para visitantes, recortando primero los mensajes más antiguos. Los listados de conversaciones admiten `limit` y `offset`; el usuario puede eliminar una conversación o todo su historial.

Los límites visibles de consultas se mantienen en 20 por día para registrados y 7 para visitantes. Los límites internos de caracteres, tokens de entrada/salida, tokens diarios por solicitante y presupuestos globales se configuran mediante las variables `ASISTENTE_MAX_*`, `ASISTENTE_TOKENS_DIA_*` y `ASISTENTE_PRESUPUESTO_TOKENS_DIA_*` documentadas en `.env.example`. El consumo se suma con metadatos de Gemini cuando existen y, en su ausencia, con una estimación de caracteres/4.

Si se supera el límite diario individual de tokens, la API responde HTTP 429 con `tipo_limite: TOKENS_DIA`. Si se agota el presupuesto global de tokens, el asistente cambia al proveedor local de reglas hasta el siguiente día de Colombia. El proveedor Gemini solo recibe herramientas públicas de rutas y políticas; las herramientas que consultan compras, tiquetes o viajes personales quedan excluidas del prompt.

La API expone el aviso `No compartas datos personales con el asistente` en el evento SSE `inicio`. La retención automática elimina conversaciones sin actividad durante el número de días definido por `ASISTENTE_RETENCION_DIAS` (30 por defecto), con eliminación en cascada de mensajes. La migración `0008_asistente_tokens.py` agrega los campos de consumo; debe revisarse y ejecutarse por el responsable del despliegue, nunca desde esta tarea.

## Instalación de dependencias — B8

Desde el directorio backend.

Para producción:

    python -m pip install -r requirements.txt
    python -m pip check

Para desarrollo y pruebas:

    python -m pip install -r requirements-dev.txt
    python -m pip check
    python -m ruff check app tests scripts alembic

Las pruebas de integración deben utilizar una base de datos exclusiva para pruebas, nunca Neon.

Consulta la [documentación técnica de B8](../docs/b8-dependencies-ci.md).


## Imágenes de destinos y buses — Cloudinary

El backend firma cargas directas desde el navegador. El secreto de Cloudinary permanece exclusivamente en el servidor; el frontend recibe únicamente el nombre de nube, la API key pública, la marca de tiempo y la firma temporal.

Configura en el entorno del backend:

- `CLOUDINARY_CLOUD_NAME`
- `CLOUDINARY_API_KEY`
- `CLOUDINARY_API_SECRET`
- `CLOUDINARY_CARPETA=ViajaYa`
- `CLOUDINARY_MODO_CARPETAS=dinamico` (recomendado) o `fijo`
- `CLOUDINARY_MAX_BYTES=2097152` (2 MB)

Todas las imágenes de destinos y buses se guardan directamente en la carpeta raíz `ViajaYa`; no se crean subcarpetas. El modo `dinamico` firma el parámetro `asset_folder`, que organiza el recurso sin incluir la carpeta en el `public_id`. El modo `fijo` firma `folder`, por lo que Cloudinary incluye `ViajaYa/` en el `public_id`. El backend valida la carpeta, el formato JPG/JPEG/PNG/WEBP y el tamaño real consultando el recurso en Cloudinary después de la carga.

Los endpoints administrativos son `POST /programacion/programacion/imagenes/firma`, `PATCH|DELETE /programacion/programacion/rutas/{id}/imagen` y `PATCH|DELETE /programacion/programacion/buses/{id}/imagen`. Solo el rol administrador puede utilizarlos. La migración `0009_imagenes_cloudinary.py` agrega referencias opcionales a rutas y buses; debe revisarse y ejecutarse por el responsable del despliegue, no desde esta tarea.

## Proveedores del asistente

El asistente incorpora un mecanismo de respaldo entre Gemini y Groq.
La selección de proveedores se realiza mediante provider_manager.py.

Los intentos fallidos no deben publicar fragmentos parciales al cliente.
La configuración de modelos, claves y tiempos de espera se realiza
exclusivamente en el backend.

Consultar la sección de proveedores de la
[guía de puesta en marcha](docs/puesta-en-marcha.md).

## Referencias técnicas actualizadas

- [Catálogo de endpoints](docs/catalogo-endpoints.md).
- [Arquitectura del sistema](../docs/architecture.md).
- [Modelo de datos](../docs/modelo-datos.md).
- [Diagrama entidad-relación](../docs/erd.md).
- [Seguridad y autenticación JWT](../docs/b3-jwt-validation.md).
- [Pruebas de integración](PRUEBAS_INTEGRACION.md).

El catálogo se genera a partir de las operaciones registradas en FastAPI.
Complementa el contrato HTTP y permite consultar las rutas actuales.
