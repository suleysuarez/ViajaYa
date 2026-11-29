"""Carga ejemplos ficticios en una base preparada, solo bajo ejecución manual."""
from datetime import datetime,time,timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import text
from app.core.database import get_engine

def main() -> None:
    today=datetime.now(ZoneInfo("America/Bogota")).date()
    with get_engine().begin() as db:
        db.execute(text("SELECT pg_advisory_xact_lock(781254)"))
        for i,(a,b,km,minutes,price) in enumerate([
            ("Pamplona","Cúcuta",75,150,32000),("Bucaramanga","Pamplona",125,270,68000),
            ("Cúcuta","Ocaña",195,300,62000),
        ]):
            args={"a":a,"b":b,"km":km,"min":minutes,"p":price,"placa":f"DEM00{i}","doc":f"DEMO{i}"}
            rid=db.scalar(text("SELECT id_ruta FROM ruta WHERE origen=:a AND destino=:b ORDER BY id_ruta LIMIT 1"),args)
            if not rid:
                rid=db.scalar(text("""INSERT INTO ruta(origen,destino,distancia_km,duracion_estimada_min,precio_base)
                    VALUES(:a,:b,:km,:min,:p) RETURNING id_ruta"""),args)
            bus=db.scalar(text("""INSERT INTO bus(placa,modelo,capacidad) VALUES(:placa,'Demo',16)
                ON CONFLICT (placa) DO UPDATE SET placa=excluded.placa RETURNING id_bus"""),args)
            driver=db.scalar(text("""INSERT INTO conductor(nombre,documento,licencia) VALUES(:doc,:doc,:doc)
                ON CONFLICT (documento) DO UPDATE SET documento=excluded.documento RETURNING id_conductor"""),args)
            db.execute(text("""INSERT INTO silla(id_bus,numero_silla,categoria,recargo)
                SELECT :bus,n,CASE WHEN n<=4 THEN 'PREFERENCIAL' ELSE 'ESTANDAR' END,
                CASE WHEN n<=4 THEN 6000 ELSE 0 END FROM generate_series(1,16) n
                ON CONFLICT (id_bus,numero_silla) DO NOTHING"""),{"bus":bus})
            for offset in range(1,8):
                inicio=datetime.combine(today+timedelta(days=offset),time(8))
                db.execute(text("""INSERT INTO viaje(id_ruta,id_bus,id_conductor,fecha_salida,hora_salida,fecha_llegada_estimada,precio)
                    SELECT :ruta,:bus,:driver,:day,:hour,:fin,:price WHERE NOT EXISTS
                    (SELECT 1 FROM viaje WHERE id_bus=:bus AND fecha_salida=:day AND hora_salida=:hour)"""),
                    {"ruta":rid,"bus":bus,"driver":driver,"day":inicio.date(),"hour":inicio.time(),
                     "fin":inicio+timedelta(minutes=minutes),"price":price})
if __name__=="__main__":
    main()
