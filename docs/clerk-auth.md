
# Autenticación de ViajaYa

## Tecnologías

- Clerk: registro e inicio de sesión.
- React: interfaz y envío de tokens JWT.
- FastAPI: validación de tokens.
- PostgreSQL (Neon): usuarios y permisos.

## Roles

- CLIENTE
- ADMINISTRADOR

Los roles se almacenan en PostgreSQL.
Los metadatos de Clerk no conceden permisos administrativos.

## Endpoints

### Perfil y autenticación

- GET /acceso/me
- PATCH /acceso/me

### Asistente

- POST /asistente/chat (SSE, admite visitantes sin sesión).
- GET y POST /asistente/conversaciones (sesión obligatoria).
- GET y DELETE /asistente/conversaciones/{id} (sesión obligatoria).

El asistente identifica a los usuarios autenticados mediante
el claim `sub` y consulta únicamente sus propios viajes,
tiquetes y conversaciones.

Los roles siguen leyéndose de PostgreSQL.

## Unificación de rutas — B1b

GET /acceso/me es el endpoint único para consultar
la identidad, el perfil y el rol del usuario autenticado.

PATCH /acceso/me permite actualizar los datos del perfil.

Los endpoints antiguos /acceso/auth/me y
/acceso/auth/admin fueron eliminados por redundancia.

El frontend utiliza /acceso/me para determinar
el acceso a los paneles de CLIENTE y ADMINISTRADOR.

Los permisos administrativos siguen verificándose
en el backend mediante la dependencia administrador.

Los metadatos de Clerk no conceden permisos
administrativos. El rol autorizado se obtiene
de PostgreSQL.

El cambio fue coordinado con el responsable
del frontend, quien confirmó que las rutas
eliminadas no tienen consumidores pendientes.

## Rutas administrativas conservadas

- GET /acceso/admin/clientes
- GET /acceso/admin/clientes/{id}
- GET /acceso/admin/clientes/{id}/compras

Estas rutas mantienen sus restricciones de acceso.

## Estado de la integración

### Validaciones históricas

- Conflictos entre ramas resueltos.
- Autenticación unificada.
- 60 pruebas automatizadas aprobadas.
- Compilación del frontend exitosa.
- ESLint sin errores.


### Validaciones de B1b

- 17 pruebas de autenticación aprobadas.
- Incremento de 10 a 17 pruebas de autenticación.
- 558 pruebas de backend aprobadas.
- 64 pruebas de integración PostgreSQL aprobadas.
- 167 pruebas de frontend aprobadas.
- 725 pruebas automatizadas aprobadas en total.
- 0 pruebas fallidas.
- Cobertura combinada de compra y cancelación: 94.29%.
- Cobertura de compra: 96%.
- Cobertura de cancelación: 93.33%.
- Ruff sin errores en los archivos evaluados.
- ESLint sin errores y una advertencia preexistente.
- Compilación del frontend exitosa.
- Alembic sin nuevas operaciones de actualización.
- Rutas redundantes eliminadas correctamente.
- Rutas administrativas conservadas.
- Validación de roles conservada.
- Actualización autenticada del perfil verificada.
- Acceso administrativo autenticado verificado.
- Sin cambios en el frontend.
- Sin nuevas migraciones de base de datos.
- Cambio coordinado con el responsable del frontend.

Las pruebas se realizaron en el entorno local,
sin modificar la base de datos Neon.

Las pruebas específicas de autenticación y de
integración están incluidas en el total del backend.

Las pruebas JWT utilizan claves de prueba y las
operaciones de perfil y gestión administrativa
utilizan dependencias simuladas.


## Pendientes
- Integración mediante Pull Request.
- Validación real de autenticación y acceso a ambos paneles.
- Confirmación del estado de migraciones en producción.
- Confirmación de carga de datos nacionales.
- Despliegue definitivo.
