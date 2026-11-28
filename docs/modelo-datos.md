# Validación inicial del modelo de datos

## Resultado

La estructura de carpetas del backend ViajaYa es compatible con el ERD recibido: ya está organizada por capas y por los tres dominios funcionales. La validación es **arquitectónica**, no de ejecución: el scaffold aún no tiene clases ORM ni migraciones que permitan comprobar las claves y restricciones en PostgreSQL.

Consulta el [ERD y la revisión de consistencia](erd.md) para el diagrama y las recomendaciones detalladas.

## Mapeo de entidades

- **Acceso:** Usuario.
- **Programación:** Ruta, Conductor, Bus, Viaje, Silla.
- **Venta:** Compra, Pago, ReservaSilla, Tiquete, Cancelacion.

## Condiciones importantes para la implementación

- Las relaciones FK deben reflejar el diagrama y las entidades deben registrarse en SQLAlchemy metadata.
- La silla se identifica por bus y número; el número no debe repetirse dentro del mismo bus.
- No permitir que una misma silla se venda dos veces en el mismo viaje.
- La reserva temporal de silla debe tener expiración y confirmarse/cancelarse de forma transaccional.
- Un bus y un conductor no pueden estar asignados a viajes que se solapen.
- Una compra admite como máximo cinco tiquetes.
- Los importes monetarios requieren precisión decimal explícita.
- Una cancelación se asocia como máximo una vez a cada tiquete y conserva el cálculo del reembolso.

Estas reglas deben convertirse en constraints, índices y validaciones de servicio al desarrollar los modelos; no se consideran implementadas en el scaffold actual.
