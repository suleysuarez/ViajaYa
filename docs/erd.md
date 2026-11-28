# ERD — Modelo de datos ViajaYa

Este diagrama documenta el modelo relacional propuesto a partir del ERD entregado. Se conserva la nomenclatura de sus entidades y se marca en la revisión lo que conviene ajustar antes de crear las migraciones.

```mermaid
erDiagram
    USUARIO ||--o{ COMPRA : realiza
    COMPRA ||--|{ PAGO : registra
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
        int id_usuario PK
        varchar nombre
        varchar apellido
        char tipo_documento
        varchar num_documento UK
        varchar correo UK
        varchar contrasena_hash
        varchar telefono
        enum rol
        timestamp fecha_registro
        int puntos_acumulados
    }
    RUTA {
        smallint id_ruta PK
        varchar origen
        varchar destino
        numeric distancia_km
        smallint duracion_estimada_min
        numeric precio_base
        enum estado
    }
    CONDUCTOR {
        smallint id_conductor PK
        varchar nombre
        varchar documento UK
        varchar licencia
        enum estado
    }
    BUS {
        smallint id_bus PK
        char placa UK
        varchar modelo
        smallint capacidad
        enum estado
    }
    VIAJE {
        int id_viaje PK
        smallint id_ruta FK
        smallint id_bus FK
        smallint id_conductor FK
        date fecha_salida
        time hora_salida
        timestamp llegada_estimada
        numeric precio
        enum estado
    }
    SILLA {
        int id_silla PK
        smallint id_bus FK
        smallint numero_silla
        enum categoria
        numeric recargo
    }
    COMPRA {
        bigint id_compra PK
        int id_usuario FK
        timestamp fecha_compra
        numeric total
        int puntos_ganados
        enum estado
    }
    PAGO {
        bigint id_pago PK
        bigint id_compra FK
        enum metodo
        numeric monto
        timestamp fecha
        varchar referencia_pasarela
        enum estado
    }
    RESERVA_SILLA {
        bigint id_reserva PK
        int id_viaje FK
        int id_silla FK
        bigint id_compra FK
        timestamp fecha_inicio
        timestamp fecha_expiracion
        enum estado
    }
    TIQUETE {
        bigint id_tiquete PK
        bigint id_compra FK
        int id_viaje FK
        int id_silla FK
        varchar nombre_pasajero
        varchar documento_pasajero
        numeric valor
        enum estado
        char codigo UK
    }
    CANCELACION {
        bigint id_cancelacion PK
        bigint id_tiquete FK_UK
        timestamp fecha_cancelacion
        smallint horas_anticipacion
        smallint porcentaje_reembolso
        numeric monto_reembolso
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
