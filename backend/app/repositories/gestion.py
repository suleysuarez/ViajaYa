"""Persistencia del módulo administrativo. No contiene decisiones de negocio."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.venta.operaciones import expirar, filas, primero

# Los identificadores SQL no se pueden parametrizar. Se limitan a estos campos fijos.
_CAMPOS = {
    "ruta": {"origen", "destino", "distancia_km", "duracion_estimada_min", "precio_base", "estado"},
    "bus": {"placa", "modelo", "capacidad", "estado"},
    "conductor": {"nombre", "documento", "licencia", "estado"},
    "viaje": {
        "id_ruta",
        "id_bus",
        "id_conductor",
        "fecha_salida",
        "hora_salida",
        "fecha_llegada_estimada",
        "precio",
        "estado",
    },
}
_TABLAS_VENTA = {
    "compras": "compra",
    "tiquetes": "tiquete",
    "pagos": "pago",
    "cancelaciones": "cancelacion",
}


def guardar(db: Connection, tabla: str, datos: dict, id: int | None = None) -> dict:
    """Inserta o actualiza un registro administrativo. Valida la tabla y los campos
    contra la lista permitida.
    """
    if tabla not in _CAMPOS or not datos or not datos.keys() <= _CAMPOS[tabla]:
        raise ValueError("Tabla o campos administrativos no permitidos.")
    if id is None:
        sql = (
            f"INSERT INTO {tabla} ({','.join(datos)}) "
            f"VALUES ({','.join(':' + k for k in datos)}) RETURNING *"
        )
    else:
        sql = (
            f"UPDATE {tabla} SET "
            + ",".join(k + "=:" + k for k in datos)
            + f" WHERE id_{tabla}=:id RETURNING *"
        )
    return primero(db, sql, **datos, id=id)


def listar_rutas(db: Connection) -> list[dict]:
    """Lista las rutas ordenadas por identificador."""
    return filas(db, "SELECT * FROM ruta ORDER BY id_ruta")


def listar_buses(db: Connection) -> list[dict]:
    """Lista los buses ordenados por identificador."""
    return filas(db, "SELECT * FROM bus ORDER BY id_bus")


def crear_sillas(db: Connection, id_bus: int, capacidad: int) -> None:
    """Genera las sillas numeradas desde uno hasta la capacidad del bus."""
    db.execute(
        text(
            "INSERT INTO silla(id_bus,numero_silla) SELECT :id,n FROM generate_series(1,:cap) AS n"
        ),
        {"id": id_bus, "cap": capacidad},
    )


def capacidad_bus(db: Connection, id: int) -> int:
    """Consulta la capacidad del bus y bloquea su registro para actualizarlo."""
    return primero(db, "SELECT capacidad FROM bus WHERE id_bus=:id FOR UPDATE", id=id)["capacidad"]


def listar_conductores(db: Connection) -> list[dict]:
    """Lista los conductores ordenados por identificador."""
    return filas(db, "SELECT * FROM conductor ORDER BY id_conductor")


def sillas_bus(db: Connection, id: int) -> list[dict]:
    """Consulta las sillas del bus ordenadas por numero."""
    return filas(db, "SELECT * FROM silla WHERE id_bus=:id ORDER BY numero_silla", id=id)


def actualizar_categoria(
    db: Connection, id: int, silla: int, categoria: str, recargo: Decimal
) -> dict:
    """Actualiza la categoria y el recargo de una silla perteneciente al bus."""
    return primero(
        db,
        "UPDATE silla SET categoria=:categoria,recargo=:recargo "
        "WHERE id_bus=:id AND id_silla=:s RETURNING *",
        id=id,
        s=silla,
        categoria=categoria,
        recargo=recargo,
    )


def viajes(db: Connection) -> list[dict]:
    """Lista viajes con ruta, recursos y ocupacion para los tableros administrativos."""
    return filas(
        db,
        """
        SELECT v.*, r.origen, r.destino, r.distancia_km, r.duracion_estimada_min,
               b.placa, b.capacidad, c.nombre AS conductor_nombre,
               coalesce(o.ocupadas, 0) AS ocupadas
        FROM viaje v
        JOIN ruta r USING(id_ruta)
        JOIN bus b USING(id_bus)
        JOIN conductor c USING(id_conductor)
        LEFT JOIN (
            SELECT id_viaje, count(*) AS ocupadas
            FROM tiquete
            WHERE estado = 'ACTIVO'
            GROUP BY id_viaje
        ) o USING(id_viaje)
        ORDER BY fecha_salida, hora_salida
        """,
    )


def bloquear_bus_disponible(db: Connection, id: int) -> dict:
    """Bloquea el registro de un bus cuyo estado es DISPONIBLE."""
    return primero(
        db, "SELECT id_bus FROM bus WHERE id_bus=:id AND estado='DISPONIBLE' FOR UPDATE", id=id
    )


def bloquear_conductor_activo(db: Connection, id: int) -> dict:
    """Bloquea el registro de un conductor cuyo estado es ACTIVO."""
    return primero(
        db,
        "SELECT id_conductor FROM conductor WHERE id_conductor=:id AND estado='ACTIVO' FOR UPDATE",
        id=id,
    )


def ruta_activa(db: Connection, id: int) -> dict:
    """Recupera el identificador de una ruta activa."""
    return primero(db, "SELECT id_ruta FROM ruta WHERE id_ruta=:id AND estado='ACTIVA'", id=id)


def ahora_local(db: Connection) -> datetime:
    """Consulta la hora actual de PostgreSQL en America/Bogota."""
    return db.scalar(text("SELECT timezone('America/Bogota',now())"))


def bloquear_viaje_programado(db: Connection, id: int) -> dict:
    """Bloquea el registro de un viaje que permanece en estado PROGRAMADO."""
    return primero(
        db, "SELECT 1 FROM viaje WHERE id_viaje=:id AND estado='PROGRAMADO' FOR UPDATE", id=id
    )


def expirar_reservas(db: Connection, id: int) -> None:
    """Delega la expiracion de reservas vencidas del viaje."""
    expirar(db, id)


def tiene_tiquetes_vigentes(db: Connection, id: int) -> bool:
    """Indica si el viaje tiene tiquetes pendientes o activos."""
    return bool(
        filas(
            db,
            "SELECT 1 FROM tiquete WHERE id_viaje=:id AND estado IN ('PENDIENTE','ACTIVO') LIMIT 1",
            id=id,
        )
    )


def tiene_ventas(db: Connection, id_viaje: int) -> bool:
    """True si el viaje tiene tiquetes vendidos (ACTIVO/CANCELADO) de compras pagadas."""
    return bool(
        filas(
            db,
            """
            SELECT 1 FROM tiquete t
            JOIN compra c ON c.id_compra = t.id_compra
            WHERE t.id_viaje = :id_viaje
              AND t.estado IN ('ACTIVO', 'CANCELADO')
              AND c.estado = 'PAGADA'
            LIMIT 1
            """,
            id_viaje=id_viaje,
        )
    )


def _filtros_venta_periodo(
    id_ruta: int | None,
    id_bus: int | None,
    id_conductor: int | None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> tuple[str, dict]:
    """Construye condiciones WHERE y parámetros para filtros de ruta/bus/conductor sobre viaje."""
    condiciones = []
    params: dict = {}
    if id_ruta is not None:
        condiciones.append("v.id_ruta = :id_ruta")
        params["id_ruta"] = id_ruta
    if id_bus is not None:
        condiciones.append("v.id_bus = :id_bus")
        params["id_bus"] = id_bus
    if id_conductor is not None:
        condiciones.append("v.id_conductor = :id_conductor")
        params["id_conductor"] = id_conductor
    if estado_viaje is not None:
        condiciones.append("v.estado = :estado_viaje")
        params["estado_viaje"] = estado_viaje
    where = " AND " + " AND ".join(condiciones) if condiciones else ""
    return where, params


def ventas_brutas_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> Decimal:
    """Suma de tiquete.valor de ventas cobradas en el período.

    Cuenta tiquetes ACTIVO o CANCELADO de compras PAGADA con pago APROBADO,
    filtrados por la fecha del pago aprobado. Excluye compras PENDIENTE,
    EXPIRADA y RECHAZADA, y tiquetes PENDIENTE y ANULADO.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return primero(
        db,
        f"""
        SELECT coalesce(sum(t.valor), 0) AS ventas_brutas
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND EXISTS (
              SELECT 1 FROM pago p
              WHERE p.id_compra = c.id_compra
                AND p.estado = 'APROBADO'
                AND p.fecha::date BETWEEN :d AND :h
          ){where}
        """,
        d=desde,
        h=hasta,
        **params,
    )["ventas_brutas"]


def viajes_con_ventas_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> int:
    """Cantidad de viajes distintos con ventas brutas en el período."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return primero(
        db,
        f"""
        SELECT count(DISTINCT t.id_viaje) AS n
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN pago p ON p.id_compra = c.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND p.estado = 'APROBADO'
          AND ((p.fecha AT TIME ZONE 'America/Bogota')
               AT TIME ZONE 'UTC')::date BETWEEN :d AND :h{where}
        """,
        d=desde,
        h=hasta,
        **params,
    )["n"]


def bus_tiene_viajes_futuros_con_ventas(db: Connection, id_bus: int) -> bool:
    """True si el bus tiene viajes futuros con tiquetes vendidos o reservas activas."""
    ahora = ahora_local(db)
    return bool(
        filas(
            db,
            """
            SELECT 1 FROM viaje v
            WHERE v.id_bus = :id_bus
              AND v.estado <> 'CANCELADO'
              AND (
                  v.fecha_salida > :hoy
                  OR (v.fecha_salida = :hoy AND v.hora_salida > :hora_ahora)
              )
              AND EXISTS (
                  SELECT 1 FROM tiquete t
                  WHERE t.id_viaje = v.id_viaje
                    AND t.estado IN ('ACTIVO', 'CANCELADO', 'PENDIENTE')
                  LIMIT 1
              )
            LIMIT 1
            """,
            id_bus=id_bus,
            hoy=ahora.date(),
            hora_ahora=ahora.time(),
        )
    )


def ruta_tiene_viajes_con_ventas(db: Connection, id_ruta: int) -> bool:
    """True si la ruta tiene viajes con ventas registradas (cualquier momento)."""
    return bool(
        filas(
            db,
            """
            SELECT 1 FROM viaje v
            WHERE v.id_ruta = :id_ruta
              AND EXISTS (
                  SELECT 1 FROM tiquete t
                  WHERE t.id_viaje = v.id_viaje
                    AND t.estado IN ('ACTIVO', 'CANCELADO', 'PENDIENTE')
                    LIMIT 1
              )
            LIMIT 1
            """,
            id_ruta=id_ruta,
        )
    )


def actualizar_despacho(db: Connection, id: int, estado: str, anterior: str) -> list[dict]:
    """Actualiza el estado de despacho si coincide con el estado anterior y se
    alcanzo la fecha y hora de salida.
    """
    return filas(
        db,
        """UPDATE viaje SET estado=:estado WHERE id_viaje=:id AND estado=:anterior
        AND fecha_salida+hora_salida<=timezone('America/Bogota',now()) RETURNING *""",
        id=id,
        estado=estado,
        anterior=anterior,
    )


def cancelaciones_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Cuenta cancelaciones y suma los reembolsos por fecha de cancelacion, aplicando
    los filtros solicitados.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return primero(
        db,
        f"""
        SELECT count(*) AS cancelaciones,
               coalesce(sum(x.monto_reembolso), 0) AS reembolsos
        FROM cancelacion x
        JOIN tiquete t ON t.id_tiquete = x.id_tiquete
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE x.fecha_cancelacion::date BETWEEN :d AND :h{where}
        """,
        d=desde,
        h=hasta,
        **params,
    )


def demanda_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Vendidos por ruta contando tiquetes ACTIVO distintos.

    Evita duplicación por pagos repetidos.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return filas(
        db,
        f"""
        SELECT r.origen, r.destino,
               count(DISTINCT t.id_tiquete) AS vendidos
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN pago p ON p.id_compra = c.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        JOIN ruta r ON r.id_ruta = v.id_ruta
        WHERE t.estado = 'ACTIVO'
          AND c.estado = 'PAGADA'
          AND p.estado = 'APROBADO'
          AND ((p.fecha AT TIME ZONE 'America/Bogota')
               AT TIME ZONE 'UTC')::date BETWEEN :d AND :h{where}
        GROUP BY r.origen, r.destino
        ORDER BY vendidos DESC
        """,
        d=desde,
        h=hasta,
        **params,
    )


def ocupacion_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Consulta capacidad y tiquetes activos de viajes no cancelados. Identifica los
    viajes programados para las proximas 24 horas.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    filtro_ocupadas = ""
    if estado_compra is not None:
        filtro_ocupadas = (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return filas(
        db,
        f"""
        SELECT v.id_viaje, b.capacidad,
               v.estado, v.id_ruta,
               rt.origen, rt.destino,
               count(t.id_tiquete) AS ocupadas,
               v.estado='PROGRAMADO'
               AND v.fecha_salida+v.hora_salida
               BETWEEN timezone('America/Bogota',now())
               AND timezone('America/Bogota',now())
                   + interval '1 day' AS proximo
        FROM viaje v JOIN bus b USING(id_bus)
        JOIN ruta rt ON rt.id_ruta = v.id_ruta
        LEFT JOIN tiquete t
          ON t.id_viaje=v.id_viaje
          AND t.estado='ACTIVO'{filtro_ocupadas}
        WHERE v.estado<>'CANCELADO'
          AND v.fecha_salida BETWEEN :d AND :h{where}
        GROUP BY v.id_viaje, b.capacidad, rt.origen, rt.destino
        """,
        d=desde,
        h=hasta,
        **params,
    )


# Reglas de calidad de datos D1-D6 (tarea A1).


def d1_compras_pendientes_con_pago_aprobado(db: Connection) -> int:
    """Compras en estado PENDIENTE que tienen un pago APROBADO (inconsistencia)."""
    return primero(
        db,
        """
        SELECT count(*) AS d1 FROM compra c
        JOIN pago p ON p.id_compra = c.id_compra
        WHERE c.estado = 'PENDIENTE' AND p.estado = 'APROBADO'
        """,
    )["d1"]


def d2_pagos_aprobados_duplicados(db: Connection) -> int:
    """Compras con más de un pago APROBADO (duplicación de cobro)."""
    return primero(
        db,
        """
        SELECT count(*) AS d2 FROM (
            SELECT id_compra FROM pago
            WHERE estado = 'APROBADO'
            GROUP BY id_compra
            HAVING count(*) > 1
        ) dup
        """,
    )["d2"]


def d3_tiquetes_duplicados_por_viaje_y_silla(db: Connection) -> int:
    """Tiquetes ACTIVO duplicados para el mismo viaje y silla."""
    return primero(
        db,
        """
        SELECT count(*) AS d3 FROM (
            SELECT id_viaje, id_silla FROM tiquete
            WHERE estado = 'ACTIVO'
            GROUP BY id_viaje, id_silla
            HAVING count(*) > 1
        ) dup
        """,
    )["d3"]


def d4_reservas_confirmadas_de_tiquetes_cancelados(
    db: Connection,
) -> int:
    """Cuenta tiquetes cancelados cuya reserva correspondiente continua confirmada,
    segun la regla de calidad D4.
    """
    return primero(
        db,
        """
        SELECT count(*) AS d4
        FROM tiquete t
        WHERE t.estado = 'CANCELADO'
          AND EXISTS (
              SELECT 1
              FROM reserva_silla rs
              WHERE rs.id_compra = t.id_compra
                AND rs.id_viaje = t.id_viaje
                AND rs.id_silla = t.id_silla
                AND rs.estado = 'CONFIRMADA'
          )
        """,
    )["d4"]


def d5_totales_de_compra_descuadrados(db: Connection) -> int:
    """Compras PAGADA cuyo total no coincide con la suma de sus tiquetes."""
    return primero(
        db,
        """
        SELECT count(*) AS d5 FROM compra c
        WHERE c.estado = 'PAGADA'
          AND c.total <> coalesce((
              SELECT sum(t.valor) FROM tiquete t WHERE t.id_compra = c.id_compra
          ), 0)
        """,
    )["d5"]


def d6_compras_pagadas_sin_pago_aprobado(db: Connection) -> int:
    """Compras PAGADA que no tienen ningún pago APROBADO."""
    return primero(
        db,
        """
        SELECT count(*) AS d6 FROM compra c
        WHERE c.estado = 'PAGADA'
          AND NOT EXISTS (
              SELECT 1 FROM pago p
              WHERE p.id_compra = c.id_compra AND p.estado = 'APROBADO'
          )
        """,
    )["d6"]


# Desgloses temporales y por entidad para indicadores (tarea A1).


def _eventos_financieros(
    id_ruta=None,
    id_bus=None,
    id_conductor=None,
    estado_viaje=None,
    estado_compra=None,
):
    """Base comun de ventas y reembolsos sin duplicar tiquetes."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)

    if estado_compra is not None:
        where += " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    sql = f"""
        WITH pagos_aprobados AS (
            SELECT id_compra, min(fecha) AS fecha
            FROM pago
            WHERE estado = 'APROBADO'
              AND fecha::date BETWEEN :d AND :h
            GROUP BY id_compra
        ),
        eventos AS (
            SELECT p.fecha::date AS fecha,
                   v.id_ruta,
                   v.id_bus,
                   v.id_conductor,
                   t.valor AS ventas_brutas,
                   0::numeric AS reembolsos,
                   1 AS vendidos,
                   CASE WHEN EXISTS (
                       SELECT 1 FROM cancelacion xc
                       WHERE xc.id_tiquete = t.id_tiquete
                         AND xc.fecha_cancelacion::date <= :h
                   ) THEN 1 ELSE 0 END AS vendidos_cancelados
            FROM tiquete t
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN pagos_aprobados p ON p.id_compra = c.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE t.estado IN ('ACTIVO', 'CANCELADO')
              AND c.estado = 'PAGADA'{where}

            UNION ALL

            SELECT x.fecha_cancelacion::date AS fecha,
                   v.id_ruta,
                   v.id_bus,
                   v.id_conductor,
                   0::numeric AS ventas_brutas,
                   x.monto_reembolso AS reembolsos,
                   0 AS vendidos,
                   0 AS vendidos_cancelados
            FROM cancelacion x
            JOIN tiquete t ON t.id_tiquete = x.id_tiquete
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE x.fecha_cancelacion::date BETWEEN :d AND :h{where}
        )
    """
    return sql, params


def desglose_temporal_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    agrupacion: str,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Agrupa los indicadores financieros, operativos y comerciales por dia, semana o
    mes, incluyendo periodos sin registros.
    """
    trunc = {"dia": "day", "semana": "week", "mes": "month"}[agrupacion]

    sql, params = _eventos_financieros(
        id_ruta,
        id_bus,
        id_conductor,
        estado_viaje,
        estado_compra,
    )

    where, _ = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)

    filtro_compra = ""
    filtro_ocupadas = ""

    if estado_compra is not None:
        filtro_compra = " AND c.estado = :estado_compra"
        filtro_ocupadas = """
            AND EXISTS (
                SELECT 1 FROM compra cf
                WHERE cf.id_compra = t.id_compra
                AND cf.estado = :estado_compra
            )
        """

    filtro_viaje = ""

    if where:
        filtro_viaje = f"""
            AND EXISTS (
                SELECT 1 FROM tiquete t
                JOIN viaje v ON v.id_viaje = t.id_viaje
                WHERE t.id_compra = c.id_compra{where}
            )
        """

    return filas(
        db,
        sql
        + f"""
        , periodos AS (
            SELECT generate_series(
                date_trunc('{trunc}', cast(:d AS timestamp)),
                date_trunc('{trunc}', cast(:h AS timestamp)),
                interval '1 {trunc}'
            )::date AS periodo
        ),
        finanzas AS (
            SELECT date_trunc('{trunc}', fecha)::date AS periodo,
                   sum(ventas_brutas) AS ventas_brutas,
                   sum(reembolsos) AS reembolsos,
                   sum(vendidos) AS vendidos,
                   sum(vendidos_cancelados) AS vendidos_cancelados
            FROM eventos
            GROUP BY 1
        ),
        viajes AS (
            SELECT v.id_viaje, v.fecha_salida, v.estado,
                   b.capacidad,
                   count(t.id_tiquete) AS ocupadas
            FROM viaje v
            JOIN bus b USING(id_bus)
            LEFT JOIN tiquete t
                ON t.id_viaje = v.id_viaje
                AND t.estado = 'ACTIVO'
                {filtro_ocupadas}
            WHERE v.estado <> 'CANCELADO'
              AND v.fecha_salida BETWEEN :d AND :h{where}
            GROUP BY v.id_viaje, b.capacidad
        ),
        operacion AS (
            SELECT date_trunc(
                       '{trunc}', fecha_salida
                   )::date AS periodo,
                   count(*) AS viajes_programados,
                   count(*) FILTER (
                       WHERE estado IN ('EN_CURSO', 'FINALIZADO')
                   ) AS viajes_despachados,
                   sum(capacidad) AS capacidad_total,
                   sum(ocupadas) AS asientos_ocupados
            FROM viajes
            GROUP BY 1
        ),
        conversion AS (
            SELECT date_trunc(
                       '{trunc}', c.fecha_compra
                   )::date AS periodo,
                   count(*) AS compras_creadas,
                   count(*) FILTER (
                       WHERE c.estado = 'PAGADA'
                       AND EXISTS (
                           SELECT 1 FROM pago p
                           WHERE p.id_compra = c.id_compra
                             AND p.estado = 'APROBADO'
                       )
                   ) AS compras_pagadas
            FROM compra c
            WHERE c.fecha_compra::date BETWEEN :d AND :h
            {filtro_compra}{filtro_viaje}
            GROUP BY 1
        ),
        pagos AS (
            SELECT date_trunc(
                       '{trunc}', p.fecha
                   )::date AS periodo,
                   count(*) FILTER (
                       WHERE p.estado = 'APROBADO'
                   ) AS aprobados,
                   count(*) FILTER (
                       WHERE p.estado = 'RECHAZADO'
                   ) AS rechazados
            FROM pago p
            JOIN compra c ON c.id_compra = p.id_compra
            WHERE p.fecha::date BETWEEN :d AND :h
            {filtro_compra}{filtro_viaje}
            GROUP BY 1
        ),
        canceladas AS (
            SELECT date_trunc(
                       '{trunc}', x.fecha_cancelacion
                   )::date AS periodo,
                   count(*) AS cancelaciones
            FROM cancelacion x
            JOIN tiquete t ON t.id_tiquete = x.id_tiquete
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE x.fecha_cancelacion::date BETWEEN :d AND :h
            {filtro_compra}{where}
            GROUP BY 1
        ),
        primeros_pagos AS (
            SELECT id_compra, min(fecha) AS fecha_pago
            FROM pago
            WHERE estado = 'APROBADO'
            GROUP BY id_compra
        ),
        clientes_pagados AS (
            SELECT c.id_compra, c.id_usuario,
                   c.puntos_ganados, p.fecha_pago
            FROM compra c
            JOIN primeros_pagos p USING(id_compra)
            WHERE c.estado = 'PAGADA'
              AND p.fecha_pago::date BETWEEN :d AND :h
              {filtro_compra}{filtro_viaje}
        ),
        clientes AS (
            SELECT date_trunc(
                       '{trunc}', fecha_pago
                   )::date AS periodo,
                   count(DISTINCT id_usuario) AS clientes_activos,
                   count(*) AS compras_clientes,
                   sum(puntos_ganados) AS puntos_otorgados
            FROM clientes_pagados
            GROUP BY 1
        ),
        nuevos AS (
            SELECT date_trunc(
                       '{trunc}', min(p.fecha_pago)
                   )::date AS periodo,
                   u.id_usuario
            FROM usuario u
            JOIN clientes_pagados p USING(id_usuario)
            WHERE u.rol = 'CLIENTE'
              AND u.fecha_registro::date BETWEEN :d AND :h
              AND NOT EXISTS (
                  SELECT 1
                  FROM compra c
                  JOIN pago pg USING(id_compra)
                  WHERE c.id_usuario = u.id_usuario
                    AND c.estado = 'PAGADA'
                    AND pg.estado = 'APROBADO'
                    AND pg.fecha::date < :d
              )
            GROUP BY u.id_usuario
        ),
        nuevos_periodo AS (
            SELECT periodo, count(*) AS clientes_nuevos
            FROM nuevos
            GROUP BY periodo
        )
        SELECT p.periodo,
               coalesce(f.ventas_brutas, 0) AS ventas_brutas,
               coalesce(f.reembolsos, 0) AS reembolsos,
               coalesce(f.ventas_brutas, 0)
                   - coalesce(f.reembolsos, 0) AS ingresos_netos,
               coalesce(f.vendidos, 0) AS vendidos,
               coalesce(f.vendidos_cancelados, 0) AS vendidos_cancelados,
               coalesce(o.viajes_programados, 0) AS viajes_programados,
               coalesce(o.viajes_despachados, 0) AS viajes_despachados,
               coalesce(o.capacidad_total, 0) AS capacidad_total,
               coalesce(o.asientos_ocupados, 0) AS asientos_ocupados,
               coalesce(c.compras_creadas, 0) AS compras_creadas,
               coalesce(c.compras_pagadas, 0) AS compras_pagadas,
               coalesce(pg.aprobados, 0) AS pagos_aprobados,
               coalesce(pg.rechazados, 0) AS pagos_rechazados,
               coalesce(x.cancelaciones, 0) AS cancelaciones,
               coalesce(k.clientes_activos, 0) AS clientes_activos,
               coalesce(k.compras_clientes, 0) AS compras_clientes,
               coalesce(k.puntos_otorgados, 0) AS puntos_otorgados,
               coalesce(n.clientes_nuevos, 0) AS clientes_nuevos
        FROM periodos p
        LEFT JOIN finanzas f USING(periodo)
        LEFT JOIN operacion o USING(periodo)
        LEFT JOIN conversion c USING(periodo)
        LEFT JOIN pagos pg USING(periodo)
        LEFT JOIN canceladas x USING(periodo)
        LEFT JOIN clientes k USING(periodo)
        LEFT JOIN nuevos_periodo n USING(periodo)
        ORDER BY p.periodo
        """,
        d=desde,
        h=hasta,
        **params,
    )


def _desglose_entidad(
    db,
    desde,
    hasta,
    entidad,
    id_ruta=None,
    id_bus=None,
    id_conductor=None,
    estado_viaje=None,
    estado_compra=None,
):
    nombres = {
        "ruta": "e.origen || ' - ' || e.destino",
        "bus": "e.placa",
        "conductor": "e.nombre",
    }
    nombre = nombres[entidad]

    sql, params = _eventos_financieros(id_ruta, id_bus, id_conductor, estado_viaje, estado_compra)

    return filas(
        db,
        sql
        + f"""
        SELECT e.id_{entidad} AS id,
               {nombre} AS nombre,
               sum(f.ventas_brutas) AS ventas_brutas,
               sum(f.reembolsos) AS reembolsos,
               sum(f.ventas_brutas) - sum(f.reembolsos) AS ingresos_netos,
               sum(f.vendidos) AS vendidos
        FROM eventos f
        JOIN {entidad} e ON e.id_{entidad} = f.id_{entidad}
        GROUP BY 1, 2
        ORDER BY ventas_brutas DESC, id
        """,
        d=desde,
        h=hasta,
        **params,
    )


def desglose_ventas_por_ruta(
    db: Connection,
    desde: date,
    hasta: date,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    id_ruta: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Consulta el desglose financiero del periodo agrupado por ruta."""
    return _desglose_entidad(
        db,
        desde,
        hasta,
        "ruta",
        id_ruta,
        id_bus,
        id_conductor,
        estado_viaje,
        estado_compra,
    )


def desglose_ventas_por_bus(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_conductor: int | None = None,
) -> list[dict]:
    """Consulta el desglose financiero por bus con filtros de ruta y conductor."""
    return _desglose_entidad(
        db,
        desde,
        hasta,
        "bus",
        id_ruta=id_ruta,
        id_conductor=id_conductor,
    )


def desglose_ventas_por_conductor(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
) -> list[dict]:
    """Consulta el desglose financiero por conductor con filtros de ruta y bus."""
    return _desglose_entidad(
        db,
        desde,
        hasta,
        "conductor",
        id_ruta=id_ruta,
        id_bus=id_bus,
    )


def ventas(db: Connection, recurso: str, limite: int, desplazamiento: int) -> list[dict]:
    """Consulta registros paginados de una tabla comercial permitida."""
    tabla = _TABLAS_VENTA[recurso]
    return filas(
        db,
        f"SELECT * FROM {tabla} ORDER BY id_{tabla} DESC LIMIT :s OFFSET :o",
        s=limite,
        o=desplazamiento,
    )


# Gestion administrativa de clientes.


def listar_clientes(
    db: Connection,
    buscar: str | None,
    limite: int,
    desplazamiento: int,
) -> list[dict]:
    """Lista usuarios con rol CLIENTE mediante paginacion. Admite busqueda por
    nombre, correo o documento.
    """
    return filas(
        db,
        """
        SELECT
            id_usuario,
            nombre,
            apellido,
            correo,
            tipo_documento,
            num_documento,
            telefono,
            fecha_registro,
            puntos_acumulados
        FROM usuario
        WHERE rol = 'CLIENTE'
        AND (
            CAST(:buscar AS TEXT) IS NULL
            OR concat_ws(' ', nombre, apellido) ILIKE :buscar
            OR correo ILIKE :buscar
            OR num_documento ILIKE :buscar
        )
        ORDER BY id_usuario DESC
        LIMIT :limite OFFSET :desplazamiento
        """,
        buscar=f"%{buscar}%" if buscar else None,
        limite=limite,
        desplazamiento=desplazamiento,
    )


def detalle_cliente(
    db: Connection,
    id_cliente: int,
) -> dict:
    """Recupera los datos de un usuario cuyo rol es CLIENTE."""
    return primero(
        db,
        """
        SELECT
            id_usuario,
            nombre,
            apellido,
            correo,
            tipo_documento,
            num_documento,
            telefono,
            fecha_registro,
            puntos_acumulados
        FROM usuario
        WHERE id_usuario = :id
        AND rol = 'CLIENTE'
        """,
        id=id_cliente,
    )


def compras_cliente(
    db: Connection,
    id_cliente: int,
    limite: int,
    desplazamiento: int,
) -> list[dict]:
    """Consulta las compras paginadas de un usuario por fecha descendente."""
    return filas(
        db,
        """
        SELECT
            id_compra,
            id_usuario,
            fecha_compra,
            total,
            puntos_ganados,
            estado
        FROM compra
        WHERE id_usuario = :id
        ORDER BY fecha_compra DESC, id_compra DESC
        LIMIT :limite OFFSET :desplazamiento
        """,
        id=id_cliente,
        limite=limite,
        desplazamiento=desplazamiento,
    )


def contar_clientes(
    db: Connection,
    buscar: str | None,
) -> int:
    """Cuenta clientes aplicando el filtro de busqueda solicitado."""
    resultado = primero(
        db,
        """
        SELECT COUNT(*) AS total
        FROM usuario
        WHERE rol = 'CLIENTE'
        AND (
            CAST(:buscar AS TEXT) IS NULL
            OR concat_ws(' ', nombre, apellido) ILIKE :buscar
            OR correo ILIKE :buscar
            OR num_documento ILIKE :buscar
        )
        """,
        buscar=f"%{buscar}%" if buscar else None,
    )

    return int(resultado["total"])


# M13: consultas administrativas paginadas.

_LISTADOS_ADMIN = {
    "rutas": (
        "SELECT * FROM ruta",
        "id_ruta",
    ),
    "buses": (
        "SELECT * FROM bus",
        "id_bus",
    ),
    "conductores": (
        "SELECT * FROM conductor",
        "id_conductor",
    ),
    "viajes": (
        """
        SELECT v.*, r.origen, r.destino, b.placa,
               b.capacidad, c.nombre AS conductor_nombre,
               coalesce(o.ocupadas, 0) AS ocupadas
        FROM viaje v
        JOIN ruta r USING(id_ruta)
        JOIN bus b USING(id_bus)
        JOIN conductor c USING(id_conductor)
        LEFT JOIN (
            SELECT id_viaje, count(*) AS ocupadas
            FROM tiquete
            WHERE estado = 'ACTIVO'
            GROUP BY id_viaje
        ) o USING(id_viaje)
        """,
        "fecha_salida, hora_salida, id_viaje",
    ),
}


def listar_paginado(
    db: Connection,
    recurso: str,
    buscar: str | None,
    estado: str | None,
    limite: int,
    desplazamiento: int,
) -> dict:
    """Consulta un recurso administrativo con filtros de texto y estado. Devuelve
    registros, total filtrado y estados disponibles.
    """
    consulta, orden = _LISTADOS_ADMIN[recurso]

    condiciones = []
    params = {}

    for i, termino in enumerate((buscar or "").split()):
        clave = f"buscar_{i}"
        condiciones.append(
            f"strpos(translate(lower(CAST(registro AS TEXT)), "
            f"'áéíóúüñ_', 'aeiouun '), "
            f"translate(lower(CAST(:{clave} AS TEXT)), "
            f"'áéíóúüñ_', 'aeiouun ')) > 0"
        )
        params[clave] = termino

    if estado:
        condiciones.append("CAST(registro.estado AS TEXT) = :estado")
        params["estado"] = estado

    origen = f"FROM ({consulta}) AS registro"

    where = " WHERE " + " AND ".join(condiciones) if condiciones else ""

    total = db.scalar(
        text(f"SELECT COUNT(*) {origen}{where}"),
        params,
    )

    estados = filas(
        db,
        f"SELECT DISTINCT estado {origen} ORDER BY estado",
    )

    registros = filas(
        db,
        f"SELECT registro.* {origen}{where} ORDER BY {orden} LIMIT :limite OFFSET :desplazamiento",
        **params,
        limite=limite,
        desplazamiento=desplazamiento,
    )

    return {
        "registros": registros,
        "total": int(total or 0),
        "estados": [item["estado"] for item in estados],
    }


def demanda_horaria_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Demanda por dia de semana y hora de salida."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return filas(
        db,
        f"""
        SELECT
            EXTRACT(ISODOW FROM v.fecha_salida)::integer AS dia,
            EXTRACT(HOUR FROM v.hora_salida)::integer AS hora,
            count(DISTINCT t.id_tiquete) AS vendidos
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE t.estado = 'ACTIVO'
          AND c.estado = 'PAGADA'
          AND v.fecha_salida BETWEEN :d AND :h
          AND v.estado <> 'CANCELADO'{where}
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
        d=desde,
        h=hasta,
        **params,
    )


def distribucion_reembolsos_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> list[dict]:
    """Distribucion de cancelaciones por porcentaje de reembolso."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return filas(
        db,
        f"""
        SELECT
            x.porcentaje_reembolso::text || '%' AS tramo,
            count(*) AS cantidad,
            coalesce(sum(x.monto_reembolso), 0) AS monto
        FROM cancelacion x
        JOIN tiquete t ON t.id_tiquete = x.id_tiquete
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE x.fecha_cancelacion::date BETWEEN :d AND :h{where}
        GROUP BY x.porcentaje_reembolso
        ORDER BY x.porcentaje_reembolso DESC
        """,
        d=desde,
        h=hasta,
        **params,
    )


def embudo_pagos_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Conversion de compras creadas a compras pagadas."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    filtro_estado_compra = ""
    if estado_compra is not None:
        filtro_estado_compra = " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    filtro_viaje = ""
    if where:
        filtro_viaje = f"""
          AND EXISTS (
              SELECT 1 FROM tiquete t
              JOIN viaje v ON v.id_viaje = t.id_viaje
              WHERE t.id_compra = c.id_compra{where}
          )
        """

    return primero(
        db,
        f"""
        SELECT
            count(*) AS creadas,
            count(*) FILTER (
                WHERE EXISTS (
                    SELECT 1 FROM pago p
                    WHERE p.id_compra = c.id_compra
                )
            ) AS con_intento,
            count(*) FILTER (
                WHERE c.estado = 'PAGADA'
                  AND EXISTS (
                      SELECT 1 FROM pago p
                      WHERE p.id_compra = c.id_compra
                        AND p.estado = 'APROBADO'
                  )
            ) AS pagadas
        FROM compra c
        WHERE c.fecha_compra::date BETWEEN :d AND :h{filtro_estado_compra}
        {filtro_viaje}
        """,
        d=desde,
        h=hasta,
        **params,
    )


def tiquetes_vendidos_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> int:
    """Tiquetes vendidos, incluyendo cancelaciones posteriores."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    return primero(
        db,
        f"""
        SELECT count(DISTINCT t.id_tiquete) AS total
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND EXISTS (
              SELECT 1 FROM pago p
              WHERE p.id_compra = c.id_compra
                AND p.estado = 'APROBADO'
                AND p.fecha::date BETWEEN :d AND :h
          ){where}
        """,
        d=desde,
        h=hasta,
        **params,
    )["total"]


def estadisticas_ventas_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Agrupa estadisticas de pasajeros, categorias, pagos y compras pendientes.
    Aplica los filtros administrativos del periodo.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    filtro_estado_compra = ""
    if estado_compra is not None:
        filtro_estado_compra = " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    argumentos = {"d": desde, "h": hasta, **params}

    base = f"""
        WITH ventas AS (
            SELECT t.id_tiquete, t.id_compra, t.valor,
                   t.clase_pasaje, t.recargo_aplicado
            FROM tiquete t
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE c.estado = 'PAGADA'{filtro_estado_compra}
              AND t.estado IN ('ACTIVO', 'CANCELADO')
              AND EXISTS (
                  SELECT 1 FROM pago p
                  WHERE p.id_compra = c.id_compra
                    AND p.estado = 'APROBADO'
                    AND p.fecha::date BETWEEN :d AND :h
              ){where}
        )
    """

    pasajeros_sql = (
        base
        + """
        SELECT pasajeros, count(*) AS compras
        FROM (
            SELECT id_compra, count(*) AS pasajeros
            FROM ventas
            GROUP BY id_compra
        ) grupos
        GROUP BY pasajeros
        ORDER BY pasajeros
        """
    )

    categorias_sql = (
        base
        + """
        SELECT coalesce(clase_pasaje, 'SIN DATO') AS categoria,
               count(*) AS cantidad,
               round(avg(recargo_aplicado), 2) AS recargo_promedio
        FROM ventas
        GROUP BY 1
        ORDER BY cantidad DESC, categoria
        """
    )

    filtro_compra = ""

    if where:
        filtro_compra = f"""
            AND EXISTS (
                SELECT 1
                FROM tiquete t
                JOIN viaje v ON v.id_viaje = t.id_viaje
                WHERE t.id_compra = c.id_compra{where}
            )
        """

    pagos_sql = f"""
        WITH datos AS (
            SELECT p.estado,
                   extract(epoch FROM (
                       p.fecha - c.fecha_compra
                   )) / 60 AS minutos
            FROM pago p
            JOIN compra c ON c.id_compra = p.id_compra
            WHERE p.fecha::date BETWEEN :d AND :h{filtro_estado_compra}
            {filtro_compra}
        )
        SELECT
            count(*) FILTER (
                WHERE estado = 'APROBADO'
            ) AS aprobados,
            count(*) FILTER (
                WHERE estado = 'RECHAZADO'
            ) AS rechazados,
            count(*) FILTER (
                WHERE estado = 'APROBADO' AND minutos >= 0
            ) AS muestra_tiempo,
            round(avg(minutos) FILTER (
                WHERE estado = 'APROBADO' AND minutos >= 0
            ), 2) AS tiempo_medio,
            round((percentile_cont(0.5)
                WITHIN GROUP (ORDER BY minutos)
                FILTER (
                    WHERE estado = 'APROBADO' AND minutos >= 0
                ))::numeric, 2) AS tiempo_mediana,
            round((percentile_cont(0.9)
                WITHIN GROUP (ORDER BY minutos)
                FILTER (
                    WHERE estado = 'APROBADO' AND minutos >= 0
                ))::numeric, 2) AS tiempo_p90
        FROM datos
        """

    pendientes_sql = f"""
        SELECT c.estado,
               count(*) AS cantidad,
               sum(c.total) AS valor,
               round(avg(extract(epoch FROM (
                   cast(:h AS date) + interval '1 day'
                   - c.fecha_compra
               )) / 3600), 2) AS antiguedad_horas
        FROM compra c
        WHERE c.estado IN ('PENDIENTE', 'EXPIRADA')
          AND c.fecha_compra::date <= :h{filtro_estado_compra}
          {filtro_compra}
        GROUP BY c.estado
        ORDER BY c.estado
        """

    resultados = _consultas_estadisticas_agrupadas(
        db,
        {
            "pasajeros": pasajeros_sql,
            "categorias": categorias_sql,
            "pagos": pagos_sql,
            "pendientes": pendientes_sql,
        },
        argumentos,
    )
    pasajeros = resultados["pasajeros"]
    categorias = resultados["categorias"]
    pagos = resultados["pagos"][0]
    pendientes = resultados["pendientes"]

    return {
        "pasajeros": pasajeros,
        "categorias": categorias,
        "pagos": pagos,
        "pendientes": pendientes,
    }


def estadisticas_cancelaciones_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Consulta estadisticas de anticipacion y cancelaciones por ruta, incluyendo
    hasta cien cancelaciones recientes.
    """
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    if estado_compra is not None:
        where += (
            " AND EXISTS (SELECT 1 FROM compra cf "
            "WHERE cf.id_compra = t.id_compra "
            "AND cf.estado = :estado_compra)"
        )
        params["estado_compra"] = estado_compra

    argumentos = {"d": desde, "h": hasta, **params}

    base = f"""
        WITH datos AS (
            SELECT x.id_cancelacion,
                   x.fecha_cancelacion,
                   x.horas_anticipacion,
                   x.porcentaje_reembolso,
                   x.monto_reembolso,
                   rt.id_ruta, rt.origen, rt.destino
            FROM cancelacion x
            JOIN tiquete t ON t.id_tiquete = x.id_tiquete
            JOIN viaje v ON v.id_viaje = t.id_viaje
            JOIN ruta rt ON rt.id_ruta = v.id_ruta
            WHERE x.fecha_cancelacion::date
                BETWEEN :d AND :h{where}
        )
    """

    anticipacion_sql = (
        base
        + """
        SELECT count(*) AS muestra,
               round(avg(horas_anticipacion), 2) AS media,
               round((percentile_cont(0.5)
                   WITHIN GROUP (
                       ORDER BY horas_anticipacion
                   ))::numeric, 2) AS mediana,
               round((percentile_cont(0.9)
                   WITHIN GROUP (
                       ORDER BY horas_anticipacion
                   ))::numeric, 2) AS p90
        FROM datos
        """
    )

    rutas_sql = (
        base
        + """
        SELECT id_ruta, origen, destino,
               count(*) AS cantidad,
               sum(monto_reembolso) AS monto
        FROM datos
        GROUP BY id_ruta, origen, destino
        ORDER BY cantidad DESC, id_ruta
        """
    )

    recientes_sql = (
        base
        + """
        SELECT *
        FROM datos
        ORDER BY fecha_cancelacion DESC, id_cancelacion DESC
        LIMIT 100
        """
    )

    resultados = _consultas_estadisticas_agrupadas(
        db,
        {
            "anticipacion": anticipacion_sql,
            "rutas": rutas_sql,
            "recientes": recientes_sql,
        },
        argumentos,
    )
    anticipacion = resultados["anticipacion"][0]
    rutas = resultados["rutas"]
    recientes = resultados["recientes"]

    for fila in recientes:
        if fila["fecha_cancelacion"] is not None:
            fila["fecha_cancelacion"] = datetime.fromisoformat(fila["fecha_cancelacion"])

    return {
        "anticipacion": anticipacion,
        "rutas": rutas,
        "recientes": recientes,
    }


def estadisticas_clientes_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Consulta las metricas de actividad, compras y puntos de clientes."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)
    filtro_estado_compra = ""
    if estado_compra is not None:
        filtro_estado_compra = " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    filtro = ""

    if where:
        filtro = f"""
            AND EXISTS (
                SELECT 1
                FROM tiquete t
                JOIN viaje v ON v.id_viaje = t.id_viaje
                WHERE t.id_compra = c.id_compra{where}
            )
        """

    argumentos = {"d": desde, "h": hasta, **params}

    base = f"""
        WITH pagadas AS (
            SELECT c.id_compra, c.id_usuario,
                   c.puntos_ganados,
                   p.fecha_pago
            FROM compra c
            JOIN (
                SELECT id_compra, min(fecha) AS fecha_pago
                FROM pago
                WHERE estado = 'APROBADO'
                GROUP BY id_compra
            ) p ON p.id_compra = c.id_compra
            WHERE c.estado = 'PAGADA'{filtro_estado_compra}
            {filtro}
        ),
        periodo AS (
            SELECT * FROM pagadas
            WHERE fecha_pago::date BETWEEN :d AND :h
        ),
        clientes AS (
            SELECT id_usuario,
                   count(*) AS compras,
                   sum(puntos_ganados) AS puntos
            FROM periodo
            GROUP BY id_usuario
        )
    """

    resumen_sql = (
        base
        + """
        SELECT count(*) AS activos,
               coalesce(sum(compras), 0) AS compras_pagadas,
               coalesce(sum(puntos), 0) AS puntos_otorgados,
               round(avg(compras), 2) AS compras_promedio,
               round((percentile_cont(0.5)
                   WITHIN GROUP (
                       ORDER BY compras
                   ))::numeric, 2) AS compras_mediana
        FROM clientes
        """
    )

    distribucion_sql = (
        base
        + """
        SELECT compras, count(*) AS clientes
        FROM clientes
        GROUP BY compras
        ORDER BY compras
        """
    )

    recurrencia_sql = (
        base
        + """
        SELECT count(*) AS muestra,
               count(*) FILTER (
                   WHERE compras >= 2
               ) AS recurrentes
        FROM (
            SELECT id_usuario, count(*) AS compras
            FROM pagadas
            WHERE fecha_pago::date <= :h
              AND fecha_pago::date >
                  cast(:h AS date) - interval '12 months'
            GROUP BY id_usuario
        ) grupos
        """
    )

    nuevos_sql = (
        base
        + """
        SELECT count(*) AS cantidad
        FROM usuario u
        WHERE u.rol = 'CLIENTE'
          AND u.fecha_registro::date BETWEEN :d AND :h
          AND EXISTS (
              SELECT 1 FROM periodo p
              WHERE p.id_usuario = u.id_usuario
          )
          AND NOT EXISTS (
              SELECT 1
              FROM compra c
              JOIN pago p ON p.id_compra = c.id_compra
              WHERE c.id_usuario = u.id_usuario
                AND c.estado = 'PAGADA'
                AND p.estado = 'APROBADO'
                AND p.fecha::date < :d
          )
        """
    )

    saldos_sql = (
        base
        + """
        SELECT count(*) AS muestra,
               coalesce(sum(u.puntos_acumulados), 0) AS total,
               round(avg(u.puntos_acumulados), 2) AS media,
               round((percentile_cont(0.5)
                   WITHIN GROUP (
                       ORDER BY u.puntos_acumulados
                   ))::numeric, 2) AS mediana
        FROM usuario u
        JOIN clientes c ON c.id_usuario = u.id_usuario
        """
    )

    resultados = _consultas_estadisticas_agrupadas(
        db,
        {
            "resumen": resumen_sql,
            "distribucion": distribucion_sql,
            "recurrencia": recurrencia_sql,
            "nuevos": nuevos_sql,
            "saldos": saldos_sql,
        },
        argumentos,
    )
    resumen = resultados["resumen"][0]
    distribucion = resultados["distribucion"]
    recurrencia = resultados["recurrencia"][0]
    nuevos = resultados["nuevos"][0]
    saldos = resultados["saldos"][0]

    return {
        "resumen": resumen,
        "distribucion": distribucion,
        "recurrencia": recurrencia,
        "nuevos": nuevos["cantidad"],
        "saldos": saldos,
    }


# S1-S4: uso del asistente.
# Se excluyen eventos separados de llamadas al modelo.


def estadisticas_asistente_periodo(
    db: Connection,
    desde: date,
    hasta: date,
) -> dict | None:
    """Consulta estadisticas agregadas de utilizacion del asistente."""
    columnas = primero(
        db,
        """
        SELECT count(DISTINCT column_name) AS cantidad
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'uso_asistente'
          AND column_name IN ('rechazada', 'uso_modelo')
        """,
    )

    if columnas["cantidad"] != 2:
        return None

    argumentos = {"d": desde, "h": hasta}

    base = """
        WITH solicitudes AS (
            SELECT clave, rechazada, fecha_hora
            FROM uso_asistente
            WHERE fecha_hora::date BETWEEN :d AND :h
              AND uso_modelo = false
              AND fecha_hora >=
                  timezone('America/Bogota', now())
                  - interval '24 hours'
        )
    """

    uso = primero(
        db,
        base
        + """
        SELECT count(*) AS solicitudes,
               count(*) FILTER (
                   WHERE rechazada = false
               ) AS consultas,
               count(*) FILTER (
                   WHERE rechazada = true
               ) AS rechazadas,
               count(DISTINCT clave) FILTER (
                   WHERE rechazada = false
               ) AS usuarios,
               (
                   SELECT CAST(
                       coalesce(json_agg(q ORDER BY q.periodo), '[]'::json)
                       AS text
                   )
                   FROM (
                       SELECT fecha_hora::date AS periodo,
                              count(*) AS solicitudes,
                              count(*) FILTER (
                                  WHERE rechazada = false
                              ) AS consultas,
                              count(*) FILTER (
                                  WHERE rechazada = true
                              ) AS rechazadas,
                              count(DISTINCT clave) FILTER (
                                  WHERE rechazada = false
                              ) AS usuarios_unicos
                       FROM solicitudes
                       GROUP BY fecha_hora::date
                   ) q
               ) AS serie_diaria
        FROM solicitudes
        """,
        **argumentos,
    )

    distribucion = primero(
        db,
        base
        + """
        SELECT count(*) AS muestra,
               round(avg(consultas), 2) AS media,
               round((percentile_cont(0.5)
                   WITHIN GROUP (
                       ORDER BY consultas
                   ))::numeric, 2) AS mediana,
               round((percentile_cont(0.9)
                   WITHIN GROUP (
                       ORDER BY consultas
                   ))::numeric, 2) AS p90
        FROM (
            SELECT clave, count(*) AS consultas
            FROM solicitudes
            WHERE rechazada = false
            GROUP BY clave
        ) grupos
        """,
        **argumentos,
    )

    conversaciones = primero(
        db,
        """
        SELECT count(*) AS conversaciones,
               coalesce(sum(mensajes), 0) AS mensajes,
               round(avg(mensajes), 2) AS mensajes_promedio
        FROM (
            SELECT c.id_conversacion,
                   count(m.id_mensaje) AS mensajes
            FROM conversacion_asistente c
            LEFT JOIN mensaje_asistente m
                ON m.id_conversacion = c.id_conversacion
                AND m.creado_en::date <= :h
            WHERE c.creado_en::date BETWEEN :d AND :h
            GROUP BY c.id_conversacion
        ) grupos
        """,
        **argumentos,
    )

    return {
        "uso": uso,
        "distribucion": distribucion,
        "conversaciones": conversaciones,
    }


def observaciones_estadisticas_periodo(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
    asistente_disponible: bool = False,
) -> dict:
    """Recupera observaciones utilizadas en las estadisticas descriptivas."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)

    filtro_estado = ""

    if estado_compra is not None:
        filtro_estado = " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    filtro_viaje = ""

    if where:
        filtro_viaje = f"""
            AND EXISTS (
                SELECT 1
                FROM tiquete t
                JOIN viaje v ON v.id_viaje = t.id_viaje
                WHERE t.id_compra = c.id_compra{where}
            )
        """

    argumentos = {"d": desde, "h": hasta, **params}

    observaciones = filas(
        db,
        f"""
        WITH ventas AS (
            SELECT t.id_tiquete, t.id_compra, t.valor
            FROM tiquete t
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE c.estado = 'PAGADA'{filtro_estado}
              AND t.estado IN ('ACTIVO', 'CANCELADO')
              AND EXISTS (
                  SELECT 1 FROM pago p
                  WHERE p.id_compra = c.id_compra
                    AND p.estado = 'APROBADO'
                    AND p.fecha::date BETWEEN :d AND :h
              ){where}
        ),
        pasajeros AS (
            SELECT count(*) AS cantidad
            FROM ventas
            GROUP BY id_compra
        ),
        tiempos AS (
            SELECT extract(epoch FROM (
                p.fecha - c.fecha_compra
            )) / 60 AS minutos
            FROM pago p
            JOIN compra c ON c.id_compra = p.id_compra
            WHERE p.estado = 'APROBADO'
              AND p.fecha::date BETWEEN :d AND :h
              AND p.fecha >= c.fecha_compra
              {filtro_estado}
              {filtro_viaje}
        ),
        puntos AS (
            SELECT c.puntos_ganados
            FROM compra c
            JOIN (
                SELECT id_compra, min(fecha) AS fecha_pago
                FROM pago
                WHERE estado = 'APROBADO'
                GROUP BY id_compra
            ) p ON p.id_compra = c.id_compra
            WHERE c.estado = 'PAGADA'
              AND p.fecha_pago::date BETWEEN :d AND :h
              {filtro_estado}
              {filtro_viaje}
        ),
        anticipacion AS (
            SELECT x.horas_anticipacion
            FROM cancelacion x
            JOIN tiquete t ON t.id_tiquete = x.id_tiquete
            JOIN compra c ON c.id_compra = t.id_compra
            JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE x.fecha_cancelacion::date
                BETWEEN :d AND :h
                {filtro_estado}{where}
        )

        SELECT 'valor_tiquete' AS variable,
               valor::numeric AS valor
        FROM ventas

        UNION ALL

        SELECT 'pasajeros_compra', cantidad::numeric
        FROM pasajeros

        UNION ALL

        SELECT 'tiempo_pago', minutos::numeric
        FROM tiempos

        UNION ALL

        SELECT 'puntos_compra', puntos_ganados::numeric
        FROM puntos

        UNION ALL

        SELECT 'anticipacion_cancelacion',
               horas_anticipacion::numeric
        FROM anticipacion
        """,
        **argumentos,
    )

    resultado = {
        "valor_tiquete": [],
        "pasajeros_compra": [],
        "tiempo_pago": [],
        "puntos_compra": [],
        "anticipacion_cancelacion": [],
        "consultas_usuario": None,
    }

    for row in observaciones:
        resultado[row["variable"]].append(row["valor"])

    if asistente_disponible:
        resultado["consultas_usuario"] = [
            row["cantidad"]
            for row in filas(
                db,
                """
                SELECT count(*) AS cantidad
                FROM uso_asistente
                WHERE fecha_hora::date BETWEEN :d AND :h
                  AND uso_modelo = false
                  AND rechazada = false
                  AND fecha_hora >=
                      timezone('America/Bogota', now())
                      - interval '24 hours'
                GROUP BY clave
                """,
                d=desde,
                h=hasta,
            )
        ]

    return resultado


def calidad_datos_consolidada(db: Connection) -> dict:
    """Consulta las seis reglas en una sola comunicacion."""
    return primero(
        db,
        """
SELECT
(SELECT count(*) AS d1 FROM compra c
        JOIN pago p ON p.id_compra = c.id_compra
        WHERE c.estado = 'PENDIENTE' AND p.estado = 'APROBADO') AS d1,
(SELECT count(*) AS d2 FROM (
            SELECT id_compra FROM pago
            WHERE estado = 'APROBADO'
            GROUP BY id_compra
            HAVING count(*) > 1
        ) dup) AS d2,
(SELECT count(*) AS d3 FROM (
            SELECT id_viaje, id_silla FROM tiquete
            WHERE estado = 'ACTIVO'
            GROUP BY id_viaje, id_silla
            HAVING count(*) > 1
        ) dup) AS d3,
(SELECT count(*) AS d4
        FROM tiquete t
        WHERE t.estado = 'CANCELADO'
          AND EXISTS (
              SELECT 1
              FROM reserva_silla rs
              WHERE rs.id_compra = t.id_compra
                AND rs.id_viaje = t.id_viaje
                AND rs.id_silla = t.id_silla
                AND rs.estado = 'CONFIRMADA'
          )) AS d4,
(SELECT count(*) AS d5 FROM compra c
        WHERE c.estado = 'PAGADA'
          AND c.total <> coalesce((
              SELECT sum(t.valor) FROM tiquete t WHERE t.id_compra = c.id_compra
          ), 0)) AS d5,
(SELECT count(*) AS d6 FROM compra c
        WHERE c.estado = 'PAGADA'
          AND NOT EXISTS (
              SELECT 1 FROM pago p
              WHERE p.id_compra = c.id_compra AND p.estado = 'APROBADO'
          )) AS d6
    """,
    )


def resumen_ventas_consolidado(
    db: Connection,
    desde: date,
    hasta: date,
    id_ruta: int | None = None,
    id_bus: int | None = None,
    id_conductor: int | None = None,
    estado_viaje: str | None = None,
    estado_compra: str | None = None,
) -> dict:
    """Consolida los indicadores de ventas del periodo aplicando sus filtros."""
    where, params = _filtros_venta_periodo(id_ruta, id_bus, id_conductor, estado_viaje)

    if estado_compra is not None:
        where += " AND c.estado = :estado_compra"
        params["estado_compra"] = estado_compra

    return primero(
        db,
        f"""
        SELECT coalesce(sum(t.valor), 0) AS ventas_brutas,
               count(DISTINCT t.id_tiquete) AS tiquetes_vendidos,
               count(DISTINCT t.id_tiquete) FILTER (
                   WHERE EXISTS (
                       SELECT 1 FROM cancelacion xc
                       WHERE xc.id_tiquete = t.id_tiquete
                         AND xc.fecha_cancelacion::date <= :h
                   )
               ) AS vendidos_cancelados,
               count(DISTINCT t.id_viaje) AS viajes_con_ventas
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN viaje v ON v.id_viaje = t.id_viaje
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND EXISTS (
              SELECT 1 FROM pago p
              WHERE p.id_compra = c.id_compra
                AND p.estado = 'APROBADO'
                AND p.fecha::date BETWEEN :d AND :h
          ){where}
        """,
        d=desde,
        h=hasta,
        **params,
    )


def _consultas_estadisticas_agrupadas(db, consultas, argumentos):
    import json

    partes = [
        f"""(
            SELECT CAST(coalesce(json_agg(q), '[]'::json) AS text)
            FROM ({sql}) AS q
        ) AS {nombre}"""
        for nombre, sql in consultas.items()
    ]

    fila = primero(
        db,
        "SELECT " + ", ".join(partes),
        **argumentos,
    )

    return {nombre: json.loads(fila[nombre], parse_float=Decimal) for nombre in consultas}


def impacto_retiro(db: Connection, recurso: str, id: int) -> dict:
    """Consulta las dependencias operativas relacionadas con el retiro de un recurso
    administrativo.
    """
    if recurso not in ("rutas", "buses"):
        raise ValueError("Recurso no permitido.")

    campo = "id_ruta" if recurso == "rutas" else "id_bus"
    params = {"id": id}
    filtro = ""

    if recurso == "buses":
        ahora = ahora_local(db)
        params.update(hoy=ahora.date(), hora=ahora.time())
        filtro = """
            AND v.estado <> 'CANCELADO'
            AND (
                v.fecha_salida > :hoy
                OR (v.fecha_salida = :hoy AND v.hora_salida > :hora)
            )
        """

    return primero(
        db,
        f"""
        SELECT
            COUNT(DISTINCT v.id_viaje) AS viajes,
            COUNT(DISTINCT t.id_tiquete) AS tiquetes
        FROM viaje v
        JOIN tiquete t ON t.id_viaje = v.id_viaje
        WHERE v.{campo} = :id
          AND t.estado IN ('ACTIVO', 'CANCELADO', 'PENDIENTE')
          {filtro}
        """,
        **params,
    )
