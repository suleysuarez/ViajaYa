# Arquitectura inicial

Backend por capas: routers → services → repositories → models. Los schemas validan contratos de entrada/salida.

Dominios: `acceso`, `programacion`, `venta`. Venta puede consumir servicios de acceso y programación; esos dominios no dependen de venta.

La integración con la pasarela de pagos inicia como contrato, sin lógica de cobro.
