# Preparar la cartelera de ViajaYa

Esta rama incorpora una migración inicial de PostgreSQL, la búsqueda pública por origen, destino y fecha y el mapa de sillas.

## Configuración local

Desde la raíz del repositorio, copia `.env.example` como `.env`. La responsable de la base coloca en `DATABASE_URL` la URL de Neon con el controlador `postgresql+psycopg://` y SSL. Define `CORS_ORIGINS` con el origen exacto del frontend y `VITE_API_URL` con la dirección pública del backend, o http://localhost:8000 para desarrollo.

```sh
docker compose build
docker compose run --rm backend alembic upgrade head --sql
```

El último comando genera SQL offline para revisión. Si Neon ya contiene tablas, compara su esquema con la revisión antes de aplicarla. Cuando la responsable confirme que corresponde a esa base, puede ejecutar los siguientes comandos:

```sh
docker compose run --rm backend alembic upgrade head
docker compose up
```

Consulta `http://localhost:8000/docs` y abre el frontend en `http://localhost:5173`. Una base recién creada devuelve listas vacías hasta que tenga rutas, buses, sillas, conductores y salidas futuras.

| Operación pública | Respuesta |
|---|---|
| GET /health | Estado del proceso |
| GET /programacion/viajes?origen=Pamplona&destino=Cúcuta&fecha=AAAA-MM-DD | Salidas futuras y número de sillas libres |
| GET /programacion/viajes/{id} | Detalle de la salida |
| GET /programacion/viajes/{id}/sillas | Sillas libres, reservadas u ocupadas y recargos |

Las pruebas de contrato sustituyen la conexión por un doble. La verificación de PostgreSQL, de sus restricciones concurrentes y del despliegue corresponde a la integración con la base del equipo.

## Inicio con ventas, administración y asistente

Configura una instancia de Clerk de desarrollo con correo y contraseña. La sesión debe incluir el claim firmado `email` con el correo principal verificado, y opcionalmente `given_name` y `family_name`. En el backend configura `CLERK_ISSUER`, `CLERK_JWKS_URL` y `CLERK_AUTHORIZED_PARTIES`. En el frontend configura `VITE_CLERK_PUBLISHABLE_KEY`. Los permisos se leen de `usuario.rol`. En una instalación real, restringe el acceso directo a la API si delegas la identificación de visitantes a un proxy.

Para el despliegue actual, `CLERK_AUTHORIZED_PARTIES` debe incluir el origen exacto de producción `https://viaja-ya-ten.vercel.app` y, si se usa desarrollo local, `http://localhost:5173`. Los valores no llevan barra final. Esta lista valida el claim `azp` del JWT y es independiente de `CORS_ORIGINS`: configurar CORS no autoriza automáticamente el origen para Clerk. Si Render tiene definida esta variable, su valor reemplaza el predeterminado del código y debe actualizarse allí también.

Desde la raíz, después de revisar y aplicar la migración al entorno de desarrollo:

```sh
docker compose run --rm backend python -m scripts.seed_demo
docker compose up --build
```

Inicia sesión una vez con la cuenta que administrará ViajaYa. En otra terminal, sustituye el argumento por su correo:

```sh
docker compose exec backend python -m scripts.crear_admin correo-del-administrador
```

Recarga la sesión para leer el rol actualizado. El perfil cliente compra, reintenta pagos rechazados, resuelve pagos pendientes, abandona reservas y consulta o cancela sus propios tiquetes. La simulación admite TARJETA, PSE y NEQUI. El checkout permite seleccionar el banco y validar datos básicos de PSE o el celular de Nequi; esos datos no se envían ni se almacenan. Nunca pide claves, PIN ni números de tarjeta. Las reservas vencen a los diez minutos por defecto. La API consulta la expiración al vender y dispone de limpieza periódica.

El contrato ejecutable está en /docs y /openapi.json. Las rutas públicas consultan viajes y sillas. El asistente conversacional (`/asistente/chat`, `/asistente/consultas` y `/asistente/cupo`) admite visitantes sin sesión; los visitantes tienen 7 consultas diarias y no guardan historial. Las rutas `/asistente/conversaciones` exigen una sesión Clerk y conservan el historial de los usuarios registrados, que tienen 20 consultas diarias. /acceso/me y /venta/compras, /venta/mis-compras, /venta/mis-tiquetes, pagos y cancelaciones exigen una sesión. Los catálogos administrativos, programación y /venta/admin requieren el rol ADMINISTRADOR.

Variables opcionales: RESERVA_MINUTOS=10, PASARELA_MODO=simulado, PUNTOS_POR_PESOS=1000, ASISTENTE_LIMITE_REGISTRADO=30, ASISTENTE_CONTEXTO_MENSAJES=10, ASISTENTE_LIMITE_DIA_PUBLICO=7, ASISTENTE_LIMITE_DIA_REGISTRADO=20, ASISTENTE_MAX_CONVERSACIONES=20, ASISTENTE_CONFIAR_PROXY=false, GEMINI_MODEL=gemini-2.5-flash y GEMINI_TIMEOUT_SECONDS=20. Las cancelaciones y los reembolsos se atribuyen a la fecha de cancelación. La ocupación baja se calcula sobre viajes del período y un umbral del 30 %.

## Asistente con respaldo Gemini y Groq

1. Configura `GEMINI_API_KEY` desde Google AI Studio y `GROQ_API_KEY` desde Groq Console, exclusivamente en el entorno del backend.
2. La secuencia es `GEMINI_MODEL` (por defecto `gemini-2.5-flash`), `GEMINI_FALLBACK_MODEL` (por defecto `gemini-2.5-flash-lite`) y `GROQ_MODEL` (por defecto `openai/gpt-oss-20b`).
3. El cambio automático se activa ante cuota agotada, timeout o indisponibilidad. Los errores de autenticación/configuración no se ocultan con reintentos. Cada intento se registra con proveedor y modelo.
4. Groq utiliza Function Calling con las mismas herramientas públicas de solo lectura. No se exponen herramientas privadas de compras ni tiquetes.
5. Para evitar respuestas duplicadas, cada intento se completa y valida antes de emitir sus fragmentos al cliente; esto puede hacer que el primer token tarde un poco más. Si todos los proveedores fallan, se devuelve un error controlado.
6. `GEMINI_TIMEOUT_SECONDS` y `GROQ_TIMEOUT_SECONDS` limitan el tiempo de espera. Las claves nunca deben estar en el frontend ni en el repositorio.

Verificación con el equipo: abre dos sesiones distintas, intenta reservar la misma silla, simula un pago aprobado y recarga la cuenta. Comprueba el tiquete, el reembolso y los indicadores del período con la sesión de administración.

## Red nacional y clases de pasaje

El catálogo académico tiene 21 ciudades, 20 conexiones de ida y vuelta, 40 buses y 40 conductores ficticios. Cada sentido tiene su propio vehículo y conductor. React genera salidas de muestra durante 15 días. La carga manual programa los siguientes siete días y permite volver a ejecutarla. Los horarios, distancias y precios son ejemplos del proyecto.

Normal ofrece la silla estándar. Premium representa una silla más amplia y reclinable. En la flota de ejemplo, las sillas 1 a 4 son Premium y suman COP 6.000 a la tarifa por pasajero. Administración puede definir otro recargo positivo en cada silla Premium. Desde la migración 0002 el tiquete conserva su clase y recargo al reservar. Los tiquetes anteriores mantienen su valor original.

## Crear la instancia de Clerk del equipo

1. En https://dashboard.clerk.com crea la aplicación ViajaYa. Habilita correo y contraseña con verificación del correo.
2. En Development → API keys copia la Publishable key a VITE_CLERK_PUBLISHABLE_KEY. En el backend configura CLERK_ISSUER con la URL de la Frontend API y CLERK_JWKS_URL con esa misma URL seguida de /.well-known/jwks.json.
3. En Sessions → Customize session token añade el claim firmado `"email": "{{user.primary_email_address}}"`. Usa el correo principal verificado.
4. Configura CLERK_AUTHORIZED_PARTIES como una lista JSON que incluya el origen exacto de Vercel (`https://viaja-ya-ten.vercel.app`) y el origen local (`http://localhost:5173`). Configura CORS_ORIGINS con los orígenes frontend que correspondan. Reinicia o reconstruye el backend después de cambiar variables y reconstruye el frontend después de cambiar variables VITE_.
5. Prueba registro, ingreso y recuperación con una cuenta de desarrollo. Confirma que /acceso/me retorna el perfil antes de conceder el rol de administración.

## Validación reforzada de autenticación JWT — B3

Consulta la [documentación técnica de B3](../../docs/b3-jwt-validation.md)
para configurar la audiencia JWT, la verificación del correo principal
y el procedimiento de activación coordinada con Clerk.

## Dependencias de producción y desarrollo — B8

Desde el directorio backend, instalar las dependencias de desarrollo:

    python -m pip install -r requirements-dev.txt
    python -m pip check

Las instalaciones de producción utilizan únicamente requirements.txt.

Las pruebas de integración deben utilizar una base PostgreSQL local exclusiva para pruebas, nunca Neon.

Consulta la [documentación técnica de B8](../../docs/b8-dependencies-ci.md)
y la [guía de pruebas de integración](../PRUEBAS_INTEGRACION.md).
