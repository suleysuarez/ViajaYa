# B3 — Fortalecimiento de la validación JWT

## 1. Objetivo

Fortalecer la autenticación del backend mediante la validación de audiencia de los tokens JWT y la comprobación del correo principal verificado antes de crear nuevos usuarios en PostgreSQL.

## 2. Cambios implementados

- Validación de audiencia mediante PyJWT.
- Configuración de la audiencia esperada.
- Rechazo de tokens con audiencia incorrecta o ausente cuando se exige.
- Validación estricta del tipo booleano del claim `email_verified`.
- Creación del servicio `clerk_identity.py`.
- Consulta a la API de Clerk durante la creación de nuevos usuarios en modo obligatorio.
- Identificación del correo principal mediante `primary_email_address_id`.
- Comprobación de coincidencia entre el correo principal de Clerk y el correo del JWT.
- Comprobación del estado de verificación del correo principal.
- Manejo controlado de errores de comunicación con Clerk.
- Conservación de la identidad y los roles almacenados en PostgreSQL.

## 3. Variables de configuración

| Variable | Valor inicial | Propósito |
|---|---|---|
| CLERK_AUDIENCE | Vacío | Audiencia esperada del JWT |
| CLERK_REQUIRE_EMAIL_VERIFIED | false | Activar la comprobación obligatoria del correo |
| CLERK_SECRET_KEY | Vacío | Credencial de servidor para consultar Clerk |

Las variables iniciales mantienen la compatibilidad con la configuración existente.

La configuración objetivo, una vez coordinada la activación, es:

```dotenv
CLERK_AUDIENCE=viajaya-api
CLERK_REQUIRE_EMAIL_VERIFIED=true
CLERK_SECRET_KEY=<credencial-segura-del-entorno>
```

La credencial debe pertenecer a la misma instancia de Clerk utilizada para autenticar los tokens. Nunca debe publicarse en GitHub ni exponerse al frontend.

## 4. Claims de Clerk

Configuración propuesta del token de sesión:

```json
{
  "email": "{{user.primary_email_address}}",
  "given_name": "{{user.first_name}}",
  "family_name": "{{user.last_name}}",
  "viajaya_role": "{{user.public_metadata.rol}}",
  "email_verified": "{{user.email_verified}}",
  "aud": "viajaya-api"
}
```

El claim `email_verified` no constituye por sí solo evidencia suficiente de que el correo principal esté verificado.

Por este motivo, en modo obligatorio se consulta la API de Clerk, se identifica el correo principal y se verifica su estado antes de crear el usuario.

Debe confirmarse en la instancia de desarrollo que los claims personalizados tienen los valores y tipos esperados.

## 5. Comportamiento de seguridad

| Escenario | Resultado |
|---|---|
| Audiencia correcta | Token aceptado si supera las demás validaciones |
| Audiencia incorrecta | HTTP 401 |
| Audiencia obligatoria ausente | HTTP 401 |
| Correo inválido o ausente | HTTP 422 |
| Correo sin verificar | HTTP 403 |
| Correo principal diferente al declarado | HTTP 403 |
| Correo asociado a otra identidad | HTTP 409 |
| Identidad de Clerk inexistente | HTTP 401 |
| Servicio Clerk no disponible | HTTP 503 |
| Usuario existente con token válido | Recuperación de identidad y rol local |

Las validaciones de firma, emisor, expiración, origen autorizado y sesión se conservan.

Los usuarios existentes no requieren una consulta adicional a la API de Clerk para recuperar su perfil.

## 6. Compatibilidad y activación

El modo compatible permite utilizar los tokens actuales mientras se coordina la actualización de Clerk.

Este modo es temporal y no proporciona todas las garantías de B3.

La activación debe realizarse conjuntamente con el responsable de Clerk y del despliegue:

1. Revisar y aprobar el Pull Request de B3.
2. Preparar un entorno de desarrollo o pruebas aislado.
3. Configurar la credencial de servidor de la instancia correspondiente.
4. Coordinar la incorporación de los claims y la configuración de audiencia del backend.
5. Renovar los tokens de sesión.
6. Comprobar que los nuevos claims tengan los valores y tipos esperados.
7. Activar la verificación obligatoria del correo.
8. Validar registros, inicio de sesión y acceso de clientes y administradores.
9. Autorizar la activación en el entorno compartido después de superar las pruebas.

La incorporación del claim `aud` debe coordinarse con la configuración del backend, ya que el backend anterior rechaza tokens con audiencia no configurada y el modo obligatorio rechaza tokens sin audiencia.

En el entorno compartido puede ser necesaria una ventana de mantenimiento para evitar interrupciones durante la transición.

Ante un problema, debe coordinarse la reversión conjunta de los claims y de las variables del backend.

## 7. Docker y dependencias

El Docker Compose de desarrollo utiliza el archivo `.env`.

El Docker Compose de producción utiliza el archivo definido mediante `BACKEND_ENV_FILE`, cuyo valor predeterminado es `.env.production`.

No se requieren modificaciones en los archivos Compose para transmitir las nuevas variables al backend.

La dependencia `httpx` debe mantenerse entre las dependencias de producción, dado que se utiliza para consultar la API de Clerk.

## 8. Pruebas automatizadas

Se incorporaron tres archivos:

- `tests/test_jwt_validation.py`: 15 pruebas.
- `tests/test_clerk_identity.py`: 18 pruebas.
- `tests/test_auth_email_verified.py`: 14 pruebas.

Las pruebas utilizan claves RSA locales, respuestas simuladas de Clerk y dobles de persistencia. No requieren credenciales reales.

## 9. Resultados de validación local

| Indicador | Resultado |
|---|---:|
| Nuevas pruebas B3 | 47/47 |
| Autenticación y correo único | 88/88 |
| Backend completo | 613/613 |
| Integración PostgreSQL | 64/64 |
| Frontend | 171/171 |
| Total de pruebas | 784/784 |
| Cobertura de security.py | 88.89% |
| Cobertura de auth_service.py | 92.86% |
| Cobertura de clerk_identity.py | 97.30% |
| Cobertura combinada de seguridad | 93.40% |
| Cobertura de compra y cancelación | 94.29% |

Las pruebas específicas y de integración están incluidas en el total del backend.

Ruff, Alembic y la compilación del frontend fueron aprobados.

Se conserva una advertencia preexistente de ESLint en Assistant.tsx y las advertencias de dependencias del backend.

## 10. Alcance y pendientes

No se modificaron:

- La estructura de PostgreSQL.
- La base de datos Neon.
- Las reglas de asignación de roles.
- El frontend.
- La configuración compartida de Clerk.

Pendientes:

- Revisión e integración del Pull Request.
- Confirmación del CI remoto.
- Activación coordinada de las variables y claims.
- Pruebas reales de registro e inicio de sesión con Clerk.

Estado: implementación local completada y pruebas automatizadas aprobadas. Activación obligatoria pendiente.