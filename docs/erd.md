# ERD - Modelo de datos de ViajaYa

Diagrama generado a partir de los modelos SQLAlchemy.
Representa los metadatos ORM, no una inspeccion de produccion.

## Diagrama entidad-relacion

```mermaid
erDiagram
    USUARIO ||--o{ COMPRA : id_usuario
    USUARIO ||--o{ CONVERSACION_ASISTENTE : id_usuario
    BUS ||--o{ SILLA : id_bus
    RUTA ||--o{ VIAJE : id_ruta
    CONDUCTOR ||--o{ VIAJE : id_conductor
    BUS ||--o{ VIAJE : id_bus
    CONVERSACION_ASISTENTE ||--o{ MENSAJE_ASISTENTE : id_conversacion
    COMPRA ||--o{ PAGO : id_compra
    SILLA ||--o{ RESERVA_SILLA : id_silla
    VIAJE ||--o{ RESERVA_SILLA : id_viaje
    COMPRA ||--o{ RESERVA_SILLA : id_compra
    SILLA ||--o{ TIQUETE : id_silla
    COMPRA ||--o{ TIQUETE : id_compra
    VIAJE ||--o{ TIQUETE : id_viaje
    TIQUETE ||--o| CANCELACION : id_tiquete

    BUS {
        SMALLINT id_bus PK "NOT NULL"
        CHAR(6) placa UK "NOT NULL"
        VARCHAR(30) modelo  "NOT NULL"
        SMALLINT capacidad  "NOT NULL"
        VARCHAR(24) estado  "NOT NULL"
        VARCHAR(200) imagen_public_id  "NULL"
        VARCHAR(500) imagen_url  "NULL"
    }
    CONDUCTOR {
        SMALLINT id_conductor PK "NOT NULL"
        VARCHAR(100) nombre  "NOT NULL"
        VARCHAR(15) documento UK "NOT NULL"
        VARCHAR(20) licencia  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
    }
    RUTA {
        SMALLINT id_ruta PK "NOT NULL"
        VARCHAR(50) origen  "NOT NULL"
        VARCHAR(50) destino  "NOT NULL"
        SMALLINT distancia_km  "NOT NULL"
        SMALLINT duracion_estimada_min  "NOT NULL"
        NUMERIC(10,2) precio_base  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
        VARCHAR(200) imagen_public_id  "NULL"
        VARCHAR(500) imagen_url  "NULL"
    }
    USO_ASISTENTE {
        BIGINT id PK "NOT NULL"
        VARCHAR(100) clave  "NOT NULL"
        VARCHAR(12) tipo  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_hora  "NOT NULL"
        BOOLEAN uso_modelo  "NOT NULL"
        VARCHAR(64) modelo  "NULL"
        BOOLEAN rechazada  "NOT NULL"
        BIGINT tokens_entrada  "NOT NULL"
        BIGINT tokens_salida  "NOT NULL"
    }
    USUARIO {
        INTEGER id_usuario PK "NOT NULL"
        VARCHAR(255) clerk_user_id UK "NOT NULL"
        VARCHAR(50) nombre  "NOT NULL"
        VARCHAR(50) apellido  "NOT NULL"
        CHAR(2) tipo_documento  "NULL"
        VARCHAR(15) num_documento UK "NULL"
        VARCHAR(100) correo UK "NOT NULL"
        VARCHAR(15) telefono  "NULL"
        VARCHAR(20) rol  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_registro  "NOT NULL"
        INTEGER puntos_acumulados  "NOT NULL"
    }
    COMPRA {
        BIGINT id_compra PK "NOT NULL"
        INTEGER id_usuario FK "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_compra  "NOT NULL"
        NUMERIC(12,2) total  "NOT NULL"
        INTEGER puntos_ganados  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
    }
    CONVERSACION_ASISTENTE {
        BIGINT id_conversacion PK "NOT NULL"
        INTEGER id_usuario FK "NOT NULL"
        VARCHAR(120) titulo  "NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE creado_en  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE actualizado_en  "NOT NULL"
    }
    SILLA {
        INTEGER id_silla PK "NOT NULL"
        SMALLINT id_bus FK "NOT NULL"
        SMALLINT numero_silla  "NOT NULL"
        VARCHAR(20) categoria  "NOT NULL"
        NUMERIC(10,2) recargo  "NOT NULL"
    }
    VIAJE {
        INTEGER id_viaje PK "NOT NULL"
        SMALLINT id_ruta FK "NOT NULL"
        SMALLINT id_bus FK "NOT NULL"
        SMALLINT id_conductor FK "NOT NULL"
        DATE fecha_salida  "NOT NULL"
        TIME_WITHOUT_TIME_ZONE hora_salida  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_llegada_estimada  "NOT NULL"
        NUMERIC(10,2) precio  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
    }
    MENSAJE_ASISTENTE {
        BIGINT id_mensaje PK "NOT NULL"
        BIGINT id_conversacion FK "NOT NULL"
        TEXT rol  "NOT NULL"
        TEXT contenido  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE creado_en  "NOT NULL"
        JSONB metadatos  "NOT NULL"
        BIGINT tokens_entrada  "NOT NULL"
        BIGINT tokens_salida  "NOT NULL"
        VARCHAR(64) modelo  "NULL"
        VARCHAR(16) origen  "NULL"
    }
    PAGO {
        BIGINT id_pago PK "NOT NULL"
        BIGINT id_compra FK "NOT NULL"
        VARCHAR(12) metodo  "NOT NULL"
        NUMERIC(12,2) monto  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha  "NOT NULL"
        VARCHAR(50) referencia_pasarela  "NOT NULL"
        VARCHAR(16) estado  "NOT NULL"
        NUMERIC(12,2) reembolsado  "NOT NULL"
        VARCHAR(64) idempotency_key  "NULL"
    }
    RESERVA_SILLA {
        BIGINT id_reserva PK "NOT NULL"
        INTEGER id_viaje FK "NOT NULL"
        INTEGER id_silla FK "NOT NULL"
        BIGINT id_compra FK "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_inicio  "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_expiracion  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
    }
    TIQUETE {
        BIGINT id_tiquete PK "NOT NULL"
        BIGINT id_compra FK "NOT NULL"
        INTEGER id_viaje FK "NOT NULL"
        INTEGER id_silla FK "NOT NULL"
        VARCHAR(100) nombre_pasajero  "NOT NULL"
        VARCHAR(15) documento_pasajero  "NOT NULL"
        NUMERIC(10,2) valor  "NOT NULL"
        VARCHAR(20) estado  "NOT NULL"
        CHAR(10) codigo UK "NOT NULL"
        VARCHAR(10) clase_pasaje  "NULL"
        NUMERIC(10,2) recargo_aplicado  "NULL"
    }
    CANCELACION {
        BIGINT id_cancelacion PK "NOT NULL"
        BIGINT id_tiquete FK, UK "NOT NULL"
        TIMESTAMP_WITHOUT_TIME_ZONE fecha_cancelacion  "NOT NULL"
        INTEGER horas_anticipacion  "NOT NULL"
        SMALLINT porcentaje_reembolso  "NOT NULL"
        NUMERIC(10,2) monto_reembolso  "NOT NULL"
    }
```

## Restricciones e indices

Las siguientes restricciones complementan el diagrama.

### bus

- CHECK: `capacidad BETWEEN 1 AND 255`
- CHECK: `estado IN ('DISPONIBLE','EN_SERVICIO','EN_MANTENIMIENTO')`
- UNIQUE: `placa`

### conductor

- CHECK: `estado IN ('ACTIVO','INACTIVO')`
- UNIQUE: `documento`

### ruta

- CHECK: `destino <> origen`
- CHECK: `distancia_km > 0`
- CHECK: `duracion_estimada_min > 0`
- CHECK: `estado IN ('ACTIVA','INACTIVA')`
- CHECK: `precio_base >= 0`
- INDEX `ix_ruta_busqueda`: `ruta.origen, ruta.destino`

### uso_asistente

- CHECK: `tipo IN ('PUBLICO','REGISTRADO')`
- INDEX `ix_asistente`: `uso_asistente.clave, uso_asistente.fecha_hora`
- INDEX `ix_uso_asistente_tipo_fecha`: `uso_asistente.tipo, uso_asistente.fecha_hora`
- INDEX `ix_uso_asistente_tokens_fecha`: `uso_asistente.fecha_hora, uso_asistente.tipo`

### usuario

- CHECK: `puntos_acumulados >= 0`
- CHECK: `rol IN ('CLIENTE','ADMINISTRADOR')`
- CHECK: `tipo_documento IN ('CC','TI','CE','PA')`
- UNIQUE INDEX `uq_usuario_correo_normalizado`: `lower(TRIM(BOTH FROM correo))`
- UNIQUE: `clerk_user_id`
- UNIQUE: `correo`
- UNIQUE: `num_documento`

### compra

- CHECK: `estado IN ('PENDIENTE','PAGADA','EXPIRADA','RECHAZADA')`
- CHECK: `total >= 0`
- INDEX `ix_compra_usuario`: `compra.id_usuario`

### conversacion_asistente

- INDEX `ix_conversacion_usuario`: `conversacion_asistente.id_usuario, conversacion_asistente.actualizado_en`

### silla

- CHECK: `categoria IN ('ESTANDAR','PREFERENCIAL')`
- CHECK: `numero_silla > 0`
- CHECK: `recargo >= 0`
- UNIQUE: `id_bus, numero_silla`

### viaje

- CHECK: `estado IN ('PROGRAMADO','EN_CURSO','FINALIZADO','CANCELADO')`
- CHECK: `fecha_llegada_estimada > fecha_salida + hora_salida`
- CHECK: `precio >= 0`
- INDEX `ix_viaje_fecha`: `viaje.fecha_salida, viaje.id_ruta`
- INDEX `ix_viaje_ruta`: `viaje.id_ruta`

### mensaje_asistente

- CHECK: `rol IN ('USUARIO','ASISTENTE')`
- INDEX `ix_mensaje_conversacion`: `mensaje_asistente.id_conversacion, mensaje_asistente.id_mensaje`

### pago

- CHECK: `estado IN ('PENDIENTE','APROBADO','RECHAZADO')`
- CHECK: `metodo IN ('TARJETA','PSE','NEQUI')`
- CHECK: `monto > 0`
- CHECK: `reembolsado >= 0 AND reembolsado <= monto`
- INDEX `ix_pago_compra`: `pago.id_compra`
- UNIQUE INDEX `uq_pago_aprobado`: `pago.id_compra` WHERE `estado = 'APROBADO'`
- UNIQUE INDEX `uq_pago_idempotencia`: `pago.idempotency_key` WHERE `idempotency_key IS NOT NULL`

### reserva_silla

- CHECK: `estado IN ('ACTIVA','CONFIRMADA','LIBERADA')`
- CHECK: `fecha_expiracion > fecha_inicio`
- INDEX `ix_reserva_compra`: `reserva_silla.id_compra`
- INDEX `ix_reserva_silla`: `reserva_silla.id_silla`
- INDEX `ix_reserva_vence`: `reserva_silla.fecha_expiracion` WHERE `estado = 'ACTIVA'`
- UNIQUE INDEX `uq_reserva_activa`: `reserva_silla.id_viaje, reserva_silla.id_silla` WHERE `estado = 'ACTIVA'`

### tiquete

- CHECK: `estado IN ('PENDIENTE','ACTIVO','CANCELADO','ANULADO')`
- CHECK: `valor >= 0`
- INDEX `ix_tiquete_compra`: `tiquete.id_compra`
- INDEX `ix_tiquete_silla`: `tiquete.id_silla`
- UNIQUE INDEX `uq_tiquete_activo`: `tiquete.id_viaje, tiquete.id_silla` WHERE `estado = 'ACTIVO'`
- UNIQUE: `codigo`

### cancelacion

- CHECK: `porcentaje_reembolso IN (0,50,90)`
- UNIQUE: `id_tiquete`

## Consideraciones

- Las reglas transaccionales se implementan en los servicios.
- Los indices parciales se detallan fuera del diagrama.
- uso_asistente no declara una FK hacia usuario.
- Los mensajes se eliminan en cascada con su conversacion.
- Las migraciones de Alembic complementan los modelos ORM.
- La consistencia con PostgreSQL debe comprobarse por separado.

Consultar [modelo de datos](modelo-datos.md).
