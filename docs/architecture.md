# Arquitectura inicial

Backend por capas: routers → services → repositories → models. Los schemas validan contratos de entrada/salida.

Dominios: `acceso`, `programacion`, `venta`. Venta puede consumir servicios de acceso y programación; esos dominios no dependen de venta.

La pasarela de pagos es una simulación en el servidor: implementa el contrato `PasarelaPagos` (`cobrar`, `reembolsar`, `consultar`), decide el resultado de cada cobro y nunca recibe datos de tarjeta. El modo `PASARELA_MODO=simulado` es el único admitido.

## Modelo de datos

El ERD propuesto y su revisión se documentan en [docs/erd.md](erd.md). Las entidades se distribuyen en `models/acceso` (Usuario), `models/programacion` (Ruta, Conductor, Bus, Viaje, Silla) y `models/venta` (Compra, Pago, ReservaSilla, Tiquete, Cancelacion).

El scaffold todavía no contiene clases ORM ni migraciones de entidades. Antes de generar migraciones, registrar los modelos en una metadata SQLAlchemy compartida y aplicar las restricciones descritas en el ERD.
