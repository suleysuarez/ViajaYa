"""Consultas públicas de programación y disponibilidad en hora colombiana."""

from datetime import date

from sqlalchemy import text
from sqlalchemy.engine import Connection

LIBRE = """
NOT EXISTS (SELECT 1 FROM tiquete t WHERE t.id_viaje=v.id_viaje
            AND t.id_silla=s.id_silla AND t.estado='ACTIVO')
AND NOT EXISTS (SELECT 1 FROM reserva_silla rs WHERE rs.id_viaje=v.id_viaje
                AND rs.id_silla=s.id_silla AND rs.estado='ACTIVA'
                AND rs.fecha_expiracion > timezone('America/Bogota', now()))
"""


def consultar(
    db: Connection,
    origen: str | None,
    destino: str | None,
    fecha: date | None,
    page: int,
    size: int,
    id_viaje: int | None = None,
) -> list[dict]:
    """Devuelve solo salidas futuras a la venta con el número real de sillas libres."""
    filtros = [
        "r.estado='ACTIVA'",
        "v.estado='PROGRAMADO'",
        "v.fecha_salida + v.hora_salida > timezone('America/Bogota', now())",
    ]
    params = {"limite": size, "offset": (page - 1) * size}
    for valor, nombre, condicion in (
        (origen, "origen", "lower(r.origen)=lower(:origen)"),
        (destino, "destino", "lower(r.destino)=lower(:destino)"),
        (fecha, "fecha", "v.fecha_salida=:fecha"),
        (id_viaje, "id", "v.id_viaje=:id"),
    ):
        if valor is not None:
            filtros.append(condicion)
            params[nombre] = valor.strip() if isinstance(valor, str) else valor
    sql = f"""SELECT v.id_viaje,r.origen,r.destino,v.fecha_salida,v.hora_salida,
        v.fecha_salida + v.hora_salida AS salida,v.fecha_llegada_estimada,v.precio,
        b.placa,b.capacidad,v.estado,
        b.imagen_public_id AS bus_imagen_public_id,
        b.imagen_url AS bus_imagen_url,
        (SELECT count(*) FROM silla s WHERE s.id_bus=b.id_bus AND {LIBRE}) AS sillas_disponibles
        FROM viaje v JOIN ruta r USING(id_ruta) JOIN bus b USING(id_bus)
        WHERE {" AND ".join(filtros)}
        ORDER BY v.fecha_salida,v.hora_salida,v.id_viaje LIMIT :limite OFFSET :offset"""
    return [dict(row) for row in db.execute(text(sql), params).mappings()]


def mapa(db: Connection, id_viaje: int) -> list[dict]:
    """Distingue sillas vendidas, reservadas y libres sin esperar la limpieza."""
    sql = """SELECT s.id_silla,s.numero_silla,s.categoria,s.recargo,
        CASE WHEN EXISTS (SELECT 1 FROM tiquete t WHERE t.id_viaje=v.id_viaje
             AND t.id_silla=s.id_silla AND t.estado='ACTIVO') THEN 'OCUPADA'
        WHEN EXISTS (SELECT 1 FROM reserva_silla rs WHERE rs.id_viaje=v.id_viaje
             AND rs.id_silla=s.id_silla AND rs.estado='ACTIVA'
             AND rs.fecha_expiracion > timezone('America/Bogota',now())) THEN 'RESERVADA'
        ELSE 'LIBRE' END AS estado FROM viaje v JOIN silla s USING(id_bus)
        WHERE v.id_viaje=:id ORDER BY s.numero_silla"""
    return [dict(row) for row in db.execute(text(sql), {"id": id_viaje}).mappings()]
