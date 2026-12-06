# Modelo de datos de ViajaYa

## 1. Estado actual

El backend implementa entidades persistentes mediante SQLAlchemy
y utiliza Alembic para administrar las migraciones de PostgreSQL.

Los modelos comparten la base declarativa definida en
backend/app/models/base.py.

El paquete backend/app/models/__init__.py registra las entidades
utilizadas por SQLAlchemy y Alembic.

## 2. Entidades por dominio

| Dominio | Entidades | Cantidad |
|---|---|---:|
| Acceso | Usuario | 1 |
| Programación | Ruta, Bus, Conductor, Viaje, Silla | 5 |
| Venta | Compra, Pago, ReservaSilla, Tiquete, Cancelacion | 5 |
| Asistente | ConversacionAsistente, MensajeAsistente, UsoAsistente | 3 |
| Total | | 14 |

## 3. Restricciones estructurales

### Usuario

- Identificador de Clerk único.
- Correo electrónico único.
- Índice único sobre el correo normalizado.
- Documento de identidad opcional y único.
- Roles CLIENTE y ADMINISTRADOR.
- Puntos acumulados no negativos.

La aplicación no almacena contraseñas de autenticación.
Clerk administra las credenciales.

### Programación

- Identificación única de buses mediante placa.
- Identificación única de conductores mediante documento.
- Capacidad del bus entre 1 y 255.
- Número de silla positivo y único dentro de cada bus.
- Origen y destino de una ruta diferentes.
- Distancia y duración positivas.
- Precios y recargos no negativos.
- Llegada estimada posterior a la salida.

Las reglas de disponibilidad y cruces de horarios se complementan
con validaciones de los servicios y operaciones transaccionales.

### Venta

- Una compra admite entre una y cinco sillas distintas.
- Las reservas tienen una expiración configurable, de 10 minutos
  por defecto.
- Los índices únicos parciales impiden duplicar reservas activas
  o tiquetes activos para la misma silla y viaje.
- Los pagos aprobados son únicos por compra.
- Las claves de idempotencia no nulas son únicas.
- Los reembolsos acumulados no pueden superar el monto pagado.
- Cada tiquete admite como máximo una cancelación.

### Asistente

- Las conversaciones pertenecen a usuarios registrados.
- Los mensajes referencian una conversación.
- La eliminación de una conversación elimina sus mensajes en cascada.
- Los registros de uso almacenan tipo de solicitante, fecha,
  consumo de tokens y datos del proveedor cuando corresponda.
- Los registros de uso no declaran una clave foránea a usuario.

## 4. Precisión monetaria

Los importes se almacenan mediante tipos Numeric de SQLAlchemy.

- Precios, recargos, valores de tiquetes y montos de cancelación:
  Numeric(10, 2).
- Totales de compras, montos de pagos y reembolsos acumulados:
  Numeric(12, 2).

Las validaciones de entrada pueden imponer límites adicionales
a los definidos por el tipo de la columna.

## 5. Cancelaciones

La implementación actual utiliza los siguientes porcentajes:

| Anticipación | Reembolso |
|---|---:|
| Más de 24 horas | 90% |
| Entre 2 y 24 horas, inclusive | 50% |
| Más de 0 y menos de 2 horas | 0% |

Cuando el viaje ya salió, la operación se rechaza.

Estos valores describen el comportamiento implementado en
cancelacion_service.py y la restricción del modelo Cancelacion.

Existe una diferencia respecto al enunciado académico inicial,
que debe confirmarse con el equipo. B9 no modifica esta regla.

## 6. Imágenes

Los modelos Ruta y Bus incluyen los campos opcionales:

- imagen_public_id
- imagen_url

Estos campos almacenan referencias a recursos de Cloudinary,
no los archivos binarios de las imágenes.

La migración correspondiente es 0009_imagenes_cloudinary.

## 7. Validación

Los modelos ORM, las migraciones y los servicios constituyen
las referencias técnicas de la implementación.

La comprobación de consistencia se realiza mediante Alembic
y pruebas automatizadas sobre PostgreSQL aislado.

Esta documentación describe el código revisado en B9.
No implica una certificación del esquema desplegado en producción.

Consultar el [ERD](erd.md) para las relaciones entre entidades.
