# Arquitectura inicial

Backend por capas: routers → services → repositories → models. Los schemas validan contratos de entrada/salida.

Dominios: `acceso`, `programacion`, `venta`. Venta puede consumir servicios de acceso y programación; esos dominios no dependen de venta.

La integración con la pasarela de pagos inicia como contrato, sin lógica de cobro.

## Modelo de datos

El ERD propuesto y su revisión se documentan en [docs/erd.md](erd.md). Las entidades se distribuyen en `models/acceso` (Usuario), `models/programacion` (Ruta, Conductor, Bus, Viaje, Silla) y `models/venta` (Compra, Pago, ReservaSilla, Tiquete, Cancelacion).

El scaffold todavía no contiene clases ORM ni migraciones de entidades. Antes de generar migraciones, registrar los modelos en una metadata SQLAlchemy compartida y aplicar las restricciones descritas en el ERD.
