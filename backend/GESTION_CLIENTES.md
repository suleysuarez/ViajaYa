
# Módulo administrativo de gestión de clientes — ViajaYa

## 1. Objetivo

Permitir al administrador consultar los clientes registrados,
buscar clientes, visualizar su información personal, consultar
sus puntos acumulados y acceder a su historial de compras.

El módulo es exclusivamente de consulta.

## 2. Arquitectura

Se conserva la arquitectura por capas del backend:

- Routers: exposición de endpoints HTTP.
- Services: lógica de negocio y paginación.
- Repositories: consultas parametrizadas a PostgreSQL.
- Schemas: validación y estructura de las respuestas.

No se requieren nuevas tablas ni migraciones.

## 3. Autenticación y autorización

Todos los endpoints requieren una sesión válida de Clerk
y que el usuario tenga el rol ADMINISTRADOR.

Cabecera requerida:

Authorization: Bearer <token>

URL base de desarrollo:

http://localhost:8000

## 4. Endpoints

### 4.1. Listar y buscar clientes

GET /acceso/admin/clientes

Parámetros opcionales:

| Parámetro | Tipo | Valor predeterminado | Descripción |
|---|---|---|---|
| buscar | string | null | Nombre, apellido, correo o documento |
| page | integer | 1 | Página solicitada |
| size | integer | 20 | Registros por página, entre 1 y 100 |

El parámetro buscar admite hasta 100 caracteres.

Ejemplo:

GET /acceso/admin/clientes?buscar=Carlos&page=1&size=10

Respuesta HTTP 200:

```json
{
  "clientes": [
    {
      "id_usuario": 1,
      "nombre": "Carlos",
      "apellido": "Perez",
      "correo": "cliente@example.com",
      "tipo_documento": "CC",
      "num_documento": "123456789",
      "telefono": "3000000000",
      "fecha_registro": "2026-11-30T10:00:00",
      "puntos_acumulados": 150
    }
  ],
  "total": 1,
  "page": 1,
  "size": 10,
  "total_paginas": 1
}
```

La búsqueda no distingue entre mayúsculas y minúsculas
y admite coincidencias parciales.

El total corresponde a los clientes que coinciden con
el criterio de búsqueda.

Cuando no existen coincidencias, se devuelve una lista
vacía con total y total_paginas iguales a cero.

### 4.2. Consultar detalle del cliente

GET /acceso/admin/clientes/{id}

Ejemplo:

GET /acceso/admin/clientes/1

Respuesta HTTP 200:

```json
{
  "id_usuario": 1,
  "nombre": "Carlos",
  "apellido": "Perez",
  "correo": "cliente@example.com",
  "tipo_documento": "CC",
  "num_documento": "123456789",
  "telefono": "3000000000",
  "fecha_registro": "2026-11-30T10:00:00",
  "puntos_acumulados": 150
}
```

Los campos tipo_documento, num_documento y telefono
pueden contener valores null.

Si el cliente no existe, se devuelve HTTP 404.

### 4.3. Consultar historial de compras

GET /acceso/admin/clientes/{id}/compras

Parámetros opcionales:

| Parámetro | Tipo | Valor predeterminado |
|---|---|---|
| page | integer | 1 |
| size | integer | 20 |

El tamaño de página debe estar entre 1 y 100.

Ejemplo:

GET /acceso/admin/clientes/1/compras?page=1&size=20

Respuesta HTTP 200:

```json
[
  {
    "id_compra": 1,
    "id_usuario": 1,
    "fecha_compra": "2026-11-30T10:00:00",
    "total": "50000.00",
    "puntos_ganados": 50,
    "estado": "PAGADA"
  }
]
```

Las compras se ordenan desde la más reciente.

Si el cliente existe y no tiene compras, se devuelve [].

Si el cliente no existe, se devuelve HTTP 404.

A diferencia del listado de clientes, el historial devuelve
directamente un arreglo, sin metadatos del total de páginas.

## 5. Códigos de respuesta HTTP

| Código | Significado |
|---|---|
| 200 | Consulta realizada correctamente |
| 401 | Usuario no autenticado |
| 403 | Usuario sin permisos administrativos |
| 404 | Cliente no encontrado |
| 422 | Parámetros inválidos |
| 500 | Error interno del servidor |

## 6. Recomendaciones para la integración frontend

- Utilizar el token de sesión de Clerk.
- Consumir la API mediante solicitudes GET.
- Implementar un buscador de clientes.
- Reiniciar la página a 1 al cambiar el criterio de búsqueda.
- Utilizar total y total_paginas para los controles de paginación.
- Mostrar un estado vacío cuando no existan coincidencias.
- Permitir consultar el detalle y el historial de cada cliente.
- Mostrar los puntos acumulados.
- Contemplar valores null en los campos opcionales.
- Manejar los errores de autenticación y autorización.

## 7. Pruebas realizadas

- 16 pruebas administrativas de regresión aprobadas.
- 15 pruebas automatizadas del módulo de clientes aprobadas.
- Listado real de clientes validado.
- Búsqueda por nombre y correo validada.
- Búsqueda sin coincidencias validada.
- Detalle y puntos acumulados validados.
- Historial con compras reales validado.
- Paginación sobre PostgreSQL validada.
- Acceso sin autenticación: HTTP 401.
- Acceso como cliente: HTTP 403.
- Acceso como administrador: HTTP 200.

Validación pendiente:

La búsqueda por documento está implementada y el envío
del parámetro está cubierto por pruebas automatizadas.
Su validación real está pendiente porque los clientes
consultados no tienen documentos registrados.

## 8. Ejecutar las pruebas

python -m pytest tests/test_gestion_capas.py tests/test_gestion_clientes.py -v

## 9. Alcance

El módulo no permite crear, editar, eliminar ni desactivar
clientes desde la administración.

No se realizaron modificaciones en el frontend ni en
la estructura de la base de datos.
