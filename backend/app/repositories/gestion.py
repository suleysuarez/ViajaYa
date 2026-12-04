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
    return filas(db, "SELECT * FROM ruta ORDER BY id_ruta")


def listar_buses(db: Connection) -> list[dict]:
    return filas(db, "SELECT * FROM bus ORDER BY id_bus")


def crear_sillas(db: Connection, id_bus: int, capacidad: int) -> None:
    db.execute(
        text(
            "INSERT INTO silla(id_bus,numero_silla) SELECT :id,n FROM generate_series(1,:cap) AS n"
        ),
        {"id": id_bus, "cap": capacidad},
    )


def capacidad_bus(db: Connection, id: int) -> int:
    return primero(db, "SELECT capacidad FROM bus WHERE id_bus=:id FOR UPDATE", id=id)["capacidad"]


def listar_conductores(db: Connection) -> list[dict]:
    return filas(db, "SELECT * FROM conductor ORDER BY id_conductor")


def sillas_bus(db: Connection, id: int) -> list[dict]:
    return filas(db, "SELECT * FROM silla WHERE id_bus=:id ORDER BY numero_silla", id=id)


def actualizar_categoria(
    db: Connection, id: int, silla: int, categoria: str, recargo: Decimal
) -> dict:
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
    return filas(
        db,
        "SELECT v.*,r.origen,r.destino FROM viaje v JOIN ruta r USING(id_ruta) "
        "ORDER BY fecha_salida,hora_salida",
    )


def bloquear_bus_disponible(db: Connection, id: int) -> dict:
    return primero(
        db, "SELECT id_bus FROM bus WHERE id_bus=:id AND estado='DISPONIBLE' FOR UPDATE", id=id
    )


def bloquear_conductor_activo(db: Connection, id: int) -> dict:
    return primero(
        db,
        "SELECT id_conductor FROM conductor WHERE id_conductor=:id AND estado='ACTIVO' FOR UPDATE",
        id=id,
    )


def ruta_activa(db: Connection, id: int) -> dict:
    return primero(db, "SELECT id_ruta FROM ruta WHERE id_ruta=:id AND estado='ACTIVA'", id=id)


def ahora_local(db: Connection) -> datetime:
    return db.scalar(text("SELECT timezone('America/Bogota',now())"))


def bloquear_viaje_programado(db: Connection, id: int) -> dict:
    return primero(
        db, "SELECT 1 FROM viaje WHERE id_viaje=:id AND estado='PROGRAMADO' FOR UPDATE", id=id
    )


def expirar_reservas(db: Connection, id: int) -> None:
    expirar(db, id)


def tiene_tiquetes_vigentes(db: Connection, id: int) -> bool:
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
    return filas(
        db,
        """UPDATE viaje SET estado=:estado WHERE id_viaje=:id AND estado=:anterior
        AND fecha_salida+hora_salida<=timezone('America/Bogota',now()) RETURNING *""",
        id=id,
        estado=estado,
        anterior=anterior,
    )


def ventas_brutas_periodo(db: Connection, desde: date, hasta: date) -> Decimal:
    """Suma de tiquete.valor de ventas cobradas en el período.

    Cuenta tiquetes ACTIVO o CANCELADO de compras PAGADA con pago APROBADO,
    filtrados por la fecha del pago aprobado. Excluye compras PENDIENTE,
    EXPIRADA y RECHAZADA, y tiquetes PENDIENTE y ANULADO.
    """
    return primero(
        db,
        """
        SELECT coalesce(sum(t.valor), 0) AS ventas_brutas
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN pago p ON p.id_compra = c.id_compra
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND p.estado = 'APROBADO'
          AND p.fecha::date BETWEEN :d AND :h
        """,
        d=desde,
        h=hasta,
    )["ventas_brutas"]


def viajes_con_ventas_periodo(db: Connection, desde: date, hasta: date) -> int:
    """Cantidad de viajes distintos con ventas brutas en el período."""
    return primero(
        db,
        """
        SELECT count(DISTINCT t.id_viaje) AS n
        FROM tiquete t
        JOIN compra c ON c.id_compra = t.id_compra
        JOIN pago p ON p.id_compra = c.id_compra
        WHERE t.estado IN ('ACTIVO', 'CANCELADO')
          AND c.estado = 'PAGADA'
          AND p.estado = 'APROBADO'
          AND p.fecha::date BETWEEN :d AND :h
        """,
        d=desde,
        h=hasta,
    )["n"]


def cancelaciones_periodo(db: Connection, desde: date, hasta: date) -> dict:
    return primero(
        db,
        "SELECT count(*) AS cancelaciones,coalesce(sum(monto_reembolso),0) AS reembolsos "
        "FROM cancelacion WHERE fecha_cancelacion::date BETWEEN :d AND :h",
        d=desde,
        h=hasta,
    )


def demanda_periodo(db: Connection, desde: date, hasta: date) -> list[dict]:
    return filas(
        db,
        """SELECT r.origen,r.destino,count(*) AS vendidos FROM pago p
        JOIN tiquete t USING(id_compra) JOIN viaje v USING(id_viaje)
        JOIN ruta r USING(id_ruta) WHERE p.estado='APROBADO'
        AND p.fecha::date BETWEEN :d AND :h GROUP BY r.origen,r.destino ORDER BY vendidos DESC""",
        d=desde,
        h=hasta,
    )


def ocupacion_periodo(db: Connection, desde: date, hasta: date) -> list[dict]:
    return filas(
        db,
        """SELECT v.id_viaje,b.capacidad,count(t.id_tiquete) AS ocupadas,
        v.estado='PROGRAMADO' AND v.fecha_salida+v.hora_salida
            BETWEEN timezone('America/Bogota',now())
        AND timezone('America/Bogota',now())+interval '1 day' AS proximo
        FROM viaje v JOIN bus b USING(id_bus)
        LEFT JOIN tiquete t ON t.id_viaje=v.id_viaje AND t.estado='ACTIVO'
        WHERE v.estado<>'CANCELADO' AND v.fecha_salida BETWEEN :d AND :h
        GROUP BY v.id_viaje,b.capacidad""",
        d=desde,
        h=hasta,
    )


def ventas(db: Connection, recurso: str, limite: int, desplazamiento: int) -> list[dict]:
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
        "SELECT v.*, r.origen, r.destino FROM viaje v "
        "JOIN ruta r USING(id_ruta)",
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

    where = (
        " WHERE " + " AND ".join(condiciones)
        if condiciones
        else ""
    )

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
        f"SELECT registro.* {origen}{where} "
        f"ORDER BY {orden} LIMIT :limite OFFSET :desplazamiento",
        **params,
        limite=limite,
        desplazamiento=desplazamiento,
    )

    return {
        "registros": registros,
        "total": int(total or 0),
        "estados": [item["estado"] for item in estados],
    }
