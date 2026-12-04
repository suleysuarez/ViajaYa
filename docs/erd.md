# ERD — Modelo de datos ViajaYa

Este diagrama documenta el modelo relacional propuesto a partir del ERD entregado. Se conserva la nomenclatura de sus entidades y se marca en la revisión lo que conviene ajustar antes de crear las migraciones.

```mermaid
erDiagram
    USUARIO ||--o{ COMPRA : realiza
    COMPRA ||--o{ PAGO : registra
    COMPRA ||--|{ TIQUETE : contiene
    RUTA ||--o{ VIAJE : programa
    CONDUCTOR ||--o{ VIAJE : conduce
    BUS ||--o{ VIAJE : asignado
    BUS ||--|{ SILLA : tiene
    VIAJE ||--o{ RESERVA_SILLA : recibe
    SILLA ||--o{ RESERVA_SILLA : se_reserva
    COMPRA ||--o{ RESERVA_SILLA : mantiene
    VIAJE ||--o{ TIQUETE : emite
    SILLA ||--o{ TIQUETE : asignada
    TIQUETE ||--o| CANCELACION : puede_generar

    USUARIO {
        INT id_usuario PK
        VARCHAR nombre
        VARCHAR apellido
        CHAR tipo_documento
        VARCHAR num_documento UK
        VARCHAR correo UK
        VARCHAR contrasena_hash
        VARCHAR telefono
        VARCHAR rol
        TIMESTAMP fecha_registro
        INT puntos_acumulados
    }
    RUTA {
        SMALLINT id_ruta PK
        VARCHAR origen
        VARCHAR destino
        NUMERIC distancia_km
        SMALLINT duracion_estimada_min
        NUMERIC precio_base
        VARCHAR estado
    }
    CONDUCTOR {
        SMALLINT id_conductor PK
        VARCHAR nombre
        VARCHAR documento UK
        VARCHAR licencia
        VARCHAR estado
    }
    BUS {
        SMALLINT id_bus PK
        CHAR placa UK
        VARCHAR modelo
        SMALLINT capacidad
        VARCHAR estado
    }
    VIAJE {
        INT id_viaje PK
        SMALLINT id_ruta FK
        SMALLINT id_bus FK
        SMALLINT id_conductor FK
        DATE fecha_salida
        TIME hora_salida
        TIMESTAMP llegada_estimada
        NUMERIC precio
        VARCHAR estado
    }
    SILLA {
        INT id_silla PK
        SMALLINT id_bus FK
        SMALLINT numero_silla
        VARCHAR categoria
        NUMERIC recargo
    }
    COMPRA {
        BIGINT id_compra PK
        INT id_usuario FK
        TIMESTAMP fecha_compra
        NUMERIC total
        INT puntos_ganados
        VARCHAR estado
    }
    PAGO {
        BIGINT id_pago PK
        BIGINT id_compra FK
        VARCHAR metodo
        NUMERIC monto
        TIMESTAMP fecha
        VARCHAR referencia_pasarela
        VARCHAR estado
        NUMERIC reembolsado
        VARCHAR idempotency_key
    }
    RESERVA_SILLA {
        BIGINT id_reserva PK
        INT id_viaje FK
        INT id_silla FK
        BIGINT id_compra FK
        TIMESTAMP fecha_inicio
        TIMESTAMP fecha_expiracion
        VARCHAR estado
    }
    TIQUETE {
        BIGINT id_tiquete PK
        BIGINT id_compra FK
        INT id_viaje FK
        INT id_silla FK
        VARCHAR nombre_pasajero
        VARCHAR documento_pasajero
        NUMERIC valor
        VARCHAR estado
        CHAR codigo UK
    }
    CANCELACION {
        BIGINT id_cancelacion PK
        BIGINT id_tiquete FK, UK
        TIMESTAMP fecha_cancelacion
        SMALLINT horas_anticipacion
        SMALLINT porcentaje_reembolso
        NUMERIC monto_reembolso
    }
```

## Revisión de consistencia

El scaffold actual separa el backend en routers, services, repositories y models, y ya tiene los dominios `acceso`, `programacion` y `venta`. **Todavía no existen modelos SQLAlchemy**: las carpetas contienen marcadores `.gitkeep`. Por tanto, la estructura arquitectónica sí permite implementar este ERD, pero aún no se puede afirmar que el esquema esté implementado o validado contra la base de datos.

### Distribución sugerida de entidades

| Dominio | Modelos |
| --- | --- |
| `acceso` | `Usuario` |
| `programacion` | `Ruta`, `Conductor`, `Bus`, `Viaje`, `Silla` |
| `venta` | `Compra`, `Pago`, `ReservaSilla`, `Tiquete`, `Cancelacion` |

### Ajustes recomendados antes de crear migraciones

1. **Reserva y tiquete:** en el diagrama ambos guardan `id_viaje` y `id_silla`, y la reserva también guarda `id_compra`. Puede mantenerse, pero deben imponerse restricciones para que la reserva y el tiquete correspondan al mismo viaje y silla. Una opción más simple es que `Tiquete` tenga una FK única a `ReservaSilla` y obtener viaje/silla desde la reserva.
2. **Bloqueo de silla:** agregar una restricción única sobre (`id_viaje`, `id_silla`) para reservas activas no expiradas y otra sobre (`id_viaje`, `id_silla`) en tiquetes vigentes. La reserva temporal debe expirar en 10 minutos; no basta con guardar `fecha_expiracion`, se requiere lógica transaccional al reservar y confirmar pago.
3. **Sillas:** agregar UNIQUE (`id_bus`, `numero_silla`) y CHECK (`numero_silla` > 0). La capacidad del bus debe ser positiva y la cantidad de sillas debe coincidir con ella.
4. **Programación:** impedir solapamientos de viajes para el mismo bus o conductor. Validar que la ruta esté activa y que salida/llegada tengan coherencia temporal. Estas reglas requieren validación transaccional; una FK por sí sola no las garantiza.
5. **Tipos numéricos:** definir precisión y escala para precios, recargos, totales, pagos y reembolsos (por ejemplo `NUMERIC(12,2)`). Para distancia, usar `NUMERIC(8,2)` en vez de `SMALLINT` si se requiere fracción de kilómetro.
6. **Relaciones y cardinalidades:** `Compra` puede contener hasta 5 tiquetes, así que debe existir una regla de máximo 5 en el servicio/transacción. `Pago` puede tener varios intentos por compra; mantener historial y distinguir pagos aprobados de fallidos.
7. **Cancelación:** `id_tiquete` debe ser UNIQUE para permitir máximo una cancelación por tiquete. El porcentaje y monto de reembolso se calculan y guardan como valores históricos al cancelar.
8. **Documentos:** confirmar si `documento` del conductor y `num_documento` del usuario deben ser únicos globalmente; el documento del pasajero en tiquete no necesariamente es usuario registrado.

## Correspondencia con la arquitectura

- `backend/app/models/acceso/`: modelo de usuario.
- `backend/app/models/programacion/`: modelos de rutas, flota, viajes y sillas.
- `backend/app/models/venta/`: compras, pagos, reservas, tiquetes y cancelaciones.
- Los modelos deben compartir un `Base` SQLAlchemy y registrarse en metadata para que Alembic pueda autogenerar migraciones.
- Mantener dependencias: `venta` puede utilizar servicios de `acceso` y `programacion`; estos dominios no deben depender de `venta`.
