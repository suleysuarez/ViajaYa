"""Consultas de solo lectura para informes administrativos."""

from datetime import date

from sqlalchemy.engine import Connection

from app.repositories.base import filas

# Los filtros se parametrizan; los nombres de columnas y SQL son constantes.
_FILTRO = """
AND (CAST(:ruta AS integer) IS NULL OR v.id_ruta = :ruta)
AND (CAST(:viaje AS integer) IS NULL OR v.id_viaje = :viaje)
AND (CAST(:bus AS integer) IS NULL OR v.id_bus = :bus)
"""
_VIAJE = """
JOIN viaje v ON v.id_viaje = t.id_viaje
JOIN ruta r ON r.id_ruta = v.id_ruta
"""
_COMPRA_FILTRO = f"""
AND EXISTS (SELECT 1 FROM tiquete t JOIN viaje v ON v.id_viaje = t.id_viaje
            WHERE t.id_compra = c.id_compra {_FILTRO})
"""

CONSULTAS = {
    "ventas": f"""
        SELECT c.id_compra AS compra, c.fecha_compra AS fecha,
               c.id_usuario AS cliente, c.estado,
               (SELECT count(*) FROM tiquete t WHERE t.id_compra = c.id_compra) AS tiquetes,
               c.total, c.puntos_ganados AS puntos
        FROM compra c
        WHERE c.fecha_compra::date BETWEEN :desde AND :hasta
        {_COMPRA_FILTRO}
        ORDER BY c.fecha_compra DESC, c.id_compra DESC
    """,
    "viajes": f"""
        SELECT v.id_viaje AS viaje, r.origen, r.destino, v.fecha_salida AS fecha,
               v.hora_salida AS hora, b.placa, d.nombre AS conductor, v.precio, v.estado
        FROM viaje v JOIN ruta r USING(id_ruta) JOIN bus b USING(id_bus)
        JOIN conductor d USING(id_conductor)
        WHERE v.fecha_salida BETWEEN :desde AND :hasta {_FILTRO}
        ORDER BY v.fecha_salida, v.hora_salida, v.id_viaje
    """,
    "pasajeros": f"""
        SELECT v.id_viaje AS viaje, r.origen, r.destino, v.fecha_salida AS fecha,
               v.hora_salida AS hora, t.nombre_pasajero AS pasajero,
               s.numero_silla AS silla, t.clase_pasaje AS clase, t.codigo, t.estado
        FROM tiquete t {_VIAJE} JOIN silla s USING(id_silla)
        WHERE v.fecha_salida BETWEEN :desde AND :hasta
          AND t.estado = 'ACTIVO' {_FILTRO}
        ORDER BY v.fecha_salida, v.hora_salida, v.id_viaje, s.numero_silla
    """,
    "financiero": f"""
        SELECT * FROM (
            SELECT p.fecha, 'Pago aprobado' AS concepto, p.id_pago AS referencia,
                   p.id_compra AS compra, p.metodo, p.monto AS valor
            FROM pago p JOIN compra c USING(id_compra)
            WHERE p.estado = 'APROBADO' AND p.fecha::date BETWEEN :desde AND :hasta
            {_COMPRA_FILTRO}
            UNION ALL
            SELECT x.fecha_cancelacion AS fecha, 'Reembolso' AS concepto,
                   x.id_cancelacion AS referencia, t.id_compra AS compra,
                   '-' AS metodo, -x.monto_reembolso AS valor
            FROM cancelacion x JOIN tiquete t USING(id_tiquete) {_VIAJE}
            WHERE x.fecha_cancelacion::date BETWEEN :desde AND :hasta {_FILTRO}
        ) movimientos ORDER BY fecha DESC, concepto, referencia DESC
    """,
    "ocupacion": f"""
        SELECT v.id_viaje AS viaje, r.origen, r.destino, v.fecha_salida AS fecha,
               b.placa, b.capacidad, count(t.id_tiquete) AS vendidas,
               round(100.0 * count(t.id_tiquete) / b.capacidad, 2) AS ocupacion,
               v.estado
        FROM viaje v JOIN ruta r USING(id_ruta) JOIN bus b USING(id_bus)
        LEFT JOIN tiquete t ON t.id_viaje = v.id_viaje AND t.estado = 'ACTIVO'
        WHERE v.fecha_salida BETWEEN :desde AND :hasta
          AND v.estado <> 'CANCELADO' {_FILTRO}
        GROUP BY v.id_viaje, r.origen, r.destino, b.placa, b.capacidad
        ORDER BY v.fecha_salida, v.id_viaje
    """,
    "clientes": """
        SELECT id_usuario AS cliente, nombre, apellido, correo,
               fecha_registro AS fecha, puntos_acumulados AS puntos
        FROM usuario WHERE rol = 'CLIENTE'
          AND fecha_registro::date BETWEEN :desde AND :hasta
        ORDER BY fecha_registro DESC, id_usuario DESC
    """,
}


def consultar(
    db: Connection,
    tipo: str,
    desde: date,
    hasta: date,
    ruta: int | None,
    viaje: int | None,
    bus: int | None,
    limite: int,
) -> list[dict]:
    """Ejecuta la consulta del reporte seleccionado con filtros y limite de
    registros.
    """
    sql = CONSULTAS[tipo] + " LIMIT :limite"
    params = {"desde": desde, "hasta": hasta, "limite": limite}
    if tipo != "clientes":
        params.update(ruta=ruta, viaje=viaje, bus=bus)
    return filas(db, sql, **params)
