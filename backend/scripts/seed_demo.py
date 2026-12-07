"""Prepara una red nacional ficticia. Ejecutar manualmente en una base de demostración.

Modificado por: Suley.
"""

import json
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.core.database import get_engine


def catalogo() -> list[dict]:
    """Carga el mismo catálogo que usa React, en Docker o desde el monorepo."""
    local = Path(__file__).resolve()
    mounted = local.with_name("red-nacional.json")
    archivo = (
        mounted
        if mounted.is_file() and mounted.stat().st_size > 0
        else local.parents[2] / "frontend/src/data/red-nacional.json"
    )
    return json.loads(archivo.read_text(encoding="utf-8"))


def main() -> None:
    today = datetime.now(ZoneInfo("America/Bogota")).date()
    with get_engine().begin() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(781254)"))
        for lane in catalogo():
            rid = db.scalar(
                text("""SELECT id_ruta FROM ruta WHERE origen=:origin AND destino=:destination
                ORDER BY id_ruta LIMIT 1"""),
                lane,
            )
            if rid is None:
                rid = db.scalar(
                    text("""INSERT INTO ruta(
                        origen,destino,distancia_km,duracion_estimada_min,precio_base)
                    VALUES(:origin,:destination,:km,:minutes,:price) RETURNING id_ruta"""),
                    lane,
                )
            bus = db.scalar(
                text("""INSERT INTO bus(placa,modelo,capacidad) VALUES(:plate,'Demo',16)
                ON CONFLICT (placa) DO UPDATE SET placa=excluded.placa WHERE bus.modelo='Demo'
                RETURNING id_bus"""),
                lane,
            )
            if bus is None:
                raise ValueError("La placa demo ya pertenece a un vehículo de otro catálogo.")
            driver = db.scalar(
                text("""INSERT INTO conductor(nombre,documento,licencia) VALUES(:driver,:doc,:doc)
                ON CONFLICT (documento) DO UPDATE SET nombre=CASE
                    WHEN conductor.nombre=conductor.documento THEN excluded.nombre
                    ELSE conductor.nombre END
                WHERE conductor.licencia=excluded.licencia
                RETURNING id_conductor"""),
                lane,
            )
            if driver is None:
                raise ValueError("El documento demo ya pertenece a otro conductor.")
            db.execute(
                text("""INSERT INTO silla(id_bus,numero_silla,categoria,recargo)
                SELECT :bus,n,CASE WHEN n<=4 THEN 'PREFERENCIAL' ELSE 'ESTANDAR' END,
                       CASE WHEN n<=4 THEN 6000 ELSE 0 END FROM generate_series(1,16) n
                ON CONFLICT (id_bus,numero_silla) DO NOTHING"""),
                {"bus": bus},
            )
            for offset in range(1, 8):
                inicio = datetime.combine(today + timedelta(days=offset), time(lane["hour"]))
                db.execute(
                    text("""INSERT INTO viaje(
                        id_ruta,id_bus,id_conductor,fecha_salida,hora_salida,
                        fecha_llegada_estimada,precio)
                    SELECT :ruta,:bus,:driver,:day,:hour,:fin,:price WHERE NOT EXISTS
                    (SELECT 1 FROM viaje WHERE id_bus=:bus AND fecha_salida=:day
                        AND hora_salida=:hour)"""),
                    {
                        "ruta": rid,
                        "bus": bus,
                        "driver": driver,
                        "day": inicio.date(),
                        "hour": inicio.time(),
                        "fin": inicio + timedelta(minutes=lane["minutes"]),
                        "price": lane["price"],
                    },
                )


if __name__ == "__main__":
    main()
