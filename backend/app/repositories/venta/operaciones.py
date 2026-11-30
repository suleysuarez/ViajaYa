"""Operaciones transaccionales de compra, liquidación y reembolso."""

import os
from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import Connection


def filas(db: Connection, sql: str, **params) -> list[dict]:
    return [dict(x) for x in db.execute(text(sql), params).mappings()]


def primero(db: Connection, sql: str, **params) -> dict:
    items = filas(db, sql, **params)
    if not items:
        raise HTTPException(404, "Registro no encontrado.")
    return items[0]


def compra(db: Connection, id: int, user: int, lock: bool = False) -> dict:
    return primero(
        db,
        "SELECT * FROM compra WHERE id_compra=:id AND id_usuario=:u"
        + (" FOR UPDATE" if lock else ""),
        id=id,
        u=user,
    )


def liberar(db: Connection, id: int, estado: str) -> None:
    db.execute(
        text("UPDATE reserva_silla SET estado='LIBERADA' WHERE id_compra=:id AND estado='ACTIVA'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE tiquete SET estado='ANULADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE pago SET estado='RECHAZADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id},
    )
    db.execute(
        text("UPDATE compra SET estado=:estado WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id, "estado": estado},
    )


def expirar(db: Connection, viaje: int | None = None) -> None:
    sql = """SELECT c.id_compra FROM compra c WHERE c.estado='PENDIENTE' AND EXISTS
        (SELECT 1 FROM reserva_silla r WHERE c.id_compra=r.id_compra AND r.estado='ACTIVA'
        AND r.fecha_expiracion<=timezone('America/Bogota',clock_timestamp())"""
    sql += (" AND r.id_viaje=:v" if viaje is not None else "") + ") ORDER BY c.id_compra FOR UPDATE"
    for c in filas(db, sql, v=viaje):
        liberar(db, c["id_compra"], "EXPIRADA")


def detalle(db: Connection, id: int, user: int) -> dict:
    c = compra(db, id, user)
    c["tiquetes"] = filas(
        db,
        """SELECT t.*,s.numero_silla,r.origen,r.destino,
        v.fecha_salida+v.hora_salida AS salida FROM tiquete t JOIN silla s USING(id_silla)
        JOIN viaje v ON v.id_viaje=t.id_viaje JOIN ruta r ON r.id_ruta=v.id_ruta
        WHERE t.id_compra=:id ORDER BY t.id_tiquete""",
        id=id,
    )
    c["reservas"] = filas(
        db, "SELECT * FROM reserva_silla WHERE id_compra=:id ORDER BY id_reserva", id=id
    )
    c["pagos"] = filas(db, "SELECT * FROM pago WHERE id_compra=:id ORDER BY id_pago", id=id)
    c["fecha_expiracion"] = min(r["fecha_expiracion"] for r in c["reservas"])
    return c


def reservar(db: Connection, user: int, viaje: int, pasajeros: list[dict]) -> dict:
    if not 1 <= len(pasajeros) <= 5 or len({p["id_silla"] for p in pasajeros}) != len(pasajeros):
        raise HTTPException(422, "Selecciona entre una y cinco sillas distintas.")
    v = primero(
        db,
        """SELECT * FROM viaje WHERE id_viaje=:v AND estado='PROGRAMADO'
        AND fecha_salida+hora_salida>timezone('America/Bogota',clock_timestamp()) FOR UPDATE""",
        v=viaje,
    )
    expirar(db, viaje)
    precios = []
    clases = []
    for p in pasajeros:
        s = filas(
            db,
            """SELECT categoria,recargo FROM silla WHERE id_bus=:b AND id_silla=:s
            AND NOT EXISTS(
                SELECT 1 FROM tiquete
                WHERE id_silla=:s AND id_viaje=:v AND estado='ACTIVO'
            )
            AND NOT EXISTS(
                SELECT 1 FROM reserva_silla
                WHERE id_silla=:s AND id_viaje=:v AND estado='ACTIVA'
            )""",
            b=v["id_bus"],
            s=p["id_silla"],
            v=viaje,
        )
        if not s:
            raise HTTPException(409, "Silla ocupada o ajena al bus.")
        precios.append(v["precio"] + s[0]["recargo"])
        clases.append(
            ("PREMIUM" if s[0]["categoria"] == "PREFERENCIAL" else "NORMAL", s[0]["recargo"])
        )
    now = db.scalar(text("SELECT timezone('America/Bogota',clock_timestamp())"))
    id = db.scalar(
        text("""INSERT INTO compra(id_usuario,fecha_compra,total) VALUES(:u,:n,:t)
                         RETURNING id_compra"""),
        {"u": user, "n": now, "t": sum(precios)},
    )
    for p, valor, (clase, recargo) in zip(pasajeros, precios, clases, strict=True):
        args = {
            **p,
            "clase": clase,
            "recargo": recargo,
            "c": id,
            "v": viaje,
            "n": now,
            "vence": now + timedelta(minutes=int(os.getenv("RESERVA_MINUTOS", "10"))),
            "valor": valor,
            "codigo": uuid4().hex[:10].upper(),
        }
        db.execute(
            text("""INSERT INTO tiquete(
                id_compra,id_viaje,id_silla,nombre_pasajero,
                documento_pasajero,valor,codigo,clase_pasaje,recargo_aplicado)
            VALUES(:c,:v,:id_silla,:nombre,:documento,:valor,:codigo,:clase,:recargo)"""),
            args,
        )
        db.execute(
            text("""INSERT INTO reserva_silla(
                id_compra,id_viaje,id_silla,fecha_inicio,fecha_expiracion)
            VALUES(:c,:v,:id_silla,:n,:vence)"""),
            args,
        )
    return detalle(db, id, user)


def pagar(
    db: Connection, id: int, user: int, metodo: str, resultado: str, pago: int | None = None
) -> dict:
    if os.getenv("PASARELA_MODO", "simulado") != "simulado":
        raise HTTPException(403, "Simulación deshabilitada.")
    c = compra(db, id, user, True)
    vencida = db.scalar(
        text("""SELECT bool_or(fecha_expiracion<=timezone('America/Bogota',clock_timestamp()))
        FROM reserva_silla WHERE id_compra=:id"""),
        {"id": id},
    )
    if c["estado"] == "EXPIRADA" or (c["estado"] == "PENDIENTE" and vencida):
        raise HTTPException(410, "La reserva venció.")
    if c["estado"] != "PENDIENTE":
        raise HTTPException(409, "Compra cerrada.")
    pendientes = filas(
        db, "SELECT id_pago FROM pago WHERE id_compra=:id AND estado='PENDIENTE'", id=id
    )
    if pago is None:
        if pendientes:
            raise HTTPException(409, "Resuelve el pago pendiente.")
        pago = db.scalar(
            text("""INSERT INTO pago(id_compra,metodo,monto,fecha,referencia_pasarela,estado)
            VALUES(:id,:metodo,:monto,timezone('America/Bogota',clock_timestamp()),
                :ref,:estado) RETURNING id_pago"""),
            {
                "id": id,
                "metodo": metodo,
                "monto": c["total"],
                "ref": "DEMO-" + uuid4().hex,
                "estado": resultado,
            },
        )
    else:
        if not any(p["id_pago"] == pago for p in pendientes):
            raise HTTPException(409, "Pago cerrado.")
        db.execute(
            text(
                "UPDATE pago SET estado=:s, "
                "fecha=timezone('America/Bogota',clock_timestamp()) WHERE id_pago=:p"
            ),
            {"s": resultado, "p": pago},
        )
    if resultado == "APROBADO":
        puntos = int(c["total"] // int(os.getenv("PUNTOS_POR_PESOS", "1000")))
        db.execute(
            text("UPDATE compra SET estado='PAGADA', puntos_ganados=:p WHERE id_compra=:id"),
            {"p": puntos, "id": id},
        )
        db.execute(
            text("UPDATE usuario SET puntos_acumulados=puntos_acumulados+:p WHERE id_usuario=:u"),
            {"p": puntos, "u": user},
        )
        db.execute(
            text("UPDATE tiquete SET estado='ACTIVO' WHERE id_compra=:id AND estado='PENDIENTE'"),
            {"id": id},
        )
        db.execute(
            text(
                "UPDATE reserva_silla SET estado='CONFIRMADA' "
                "WHERE id_compra=:id AND estado='ACTIVA'"
            ),
            {"id": id},
        )
    return {**primero(db, "SELECT * FROM pago WHERE id_pago=:p", p=pago), "simulado": True}


def porcentaje(segundos: float) -> int:
    if segundos <= 0:
        raise HTTPException(409, "El viaje ya salió.")
    if segundos > 86400:
        return 90
    return 50 if segundos >= 7200 else 0


def reembolso(db: Connection, id: int, user: int, confirmar: bool) -> dict:
    t = primero(
        db,
        """SELECT t.*,v.fecha_salida+v.hora_salida AS salida FROM tiquete t
        JOIN compra c USING(id_compra) JOIN viaje v USING(id_viaje)
        WHERE t.id_tiquete=:id AND c.id_usuario=:u FOR UPDATE OF c,t""",
        id=id,
        u=user,
    )
    if t["estado"] != "ACTIVO":
        raise HTTPException(409, "El tiquete debe estar activo.")
    now = db.scalar(text("SELECT timezone('America/Bogota',clock_timestamp())"))
    segundos = (t["salida"] - now).total_seconds()
    tasa = porcentaje(segundos)
    monto = (t["valor"] * tasa / 100).quantize(Decimal(".01"))
    if confirmar:
        db.execute(
            text("""INSERT INTO cancelacion(
                id_tiquete,fecha_cancelacion,horas_anticipacion,
                porcentaje_reembolso,monto_reembolso)
            VALUES(:id,:n,:h,:p,:m)"""),
            {"id": id, "n": now, "h": int(segundos // 3600), "p": tasa, "m": monto},
        )
        db.execute(text("UPDATE tiquete SET estado='CANCELADO' WHERE id_tiquete=:id"), {"id": id})
        cid = t["id_compra"]
        db.execute(
            text(
                "UPDATE pago SET reembolsado=reembolsado+:m "
                "WHERE id_compra=:id AND estado='APROBADO'"
            ),
            {"m": monto, "id": cid},
        )
        restante = db.scalar(
            text(
                "SELECT coalesce(sum(valor),0) FROM tiquete WHERE estado='ACTIVO' AND id_compra=:id"
            ),
            {"id": cid},
        )
        puntos = int(restante // int(os.getenv("PUNTOS_POR_PESOS", "1000")))
        anteriores = compra(db, cid, user)["puntos_ganados"]
        db.execute(
            text("UPDATE compra SET puntos_ganados=:p WHERE id_compra=:id"),
            {"p": puntos, "id": cid},
        )
        db.execute(
            text(
                "UPDATE usuario SET puntos_acumulados="
                "greatest(0,puntos_acumulados-:d) WHERE id_usuario=:u"
            ),
            {"d": anteriores - puntos, "u": user},
        )
    return {"monto_reembolso": monto, "porcentaje_reembolso": tasa}
