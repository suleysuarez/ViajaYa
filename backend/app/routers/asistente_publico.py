"""Consultas de viajes con cupo horario por visitante o usuario."""

import hashlib
import os
from datetime import date
from unicodedata import combining, normalize

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.clerk import claims
from app.repositories.programacion.cartelera import consultar
from app.routers.programacion.viajes import conexion

router = APIRouter(prefix="/asistente", tags=["asistente"])


class Pregunta(BaseModel):
    consulta: str = Field(min_length=1, max_length=350)


def identidad(req: Request, info: dict | None) -> tuple[str, int, str]:
    if info:
        return "u:" + info["sub"], int(os.getenv("ASISTENTE_LIMITE_REGISTRADO", "30")), "REGISTRADO"
    host = req.client.host if req.client else "visitante"
    clave = hashlib.sha256((host + "|" + req.headers.get("user-agent", "")).encode()).hexdigest()
    return clave, int(os.getenv("ASISTENTE_LIMITE_PUBLICO", "5")), "PUBLICO"


def saldo(db: Connection, clave: str, limite: int) -> dict:
    row = (
        db.execute(
            text("""SELECT count(*) AS usadas,
        greatest(0,ceil(extract(epoch FROM min(fecha_hora)+interval '1 hour'
            - timezone('America/Bogota',now())))) AS espera
        FROM uso_asistente WHERE clave=:clave
        AND fecha_hora>timezone('America/Bogota',now())-interval '1 hour'"""),
            {"clave": clave},
        )
        .mappings()
        .one()
    )
    return dict(
        usadas=row["usadas"],
        limite=limite,
        restantes=max(0, limite - row["usadas"]),
        espera_segundos=int(row["espera"] or 0) if row["usadas"] >= limite else 0,
    )


@router.get("/cupo")
def cupo(
    req: Request, info: dict | None = Depends(claims), db: Connection = Depends(conexion)
) -> dict:
    clave, limite, _ = identidad(req, info)
    return saldo(db, clave, limite)


def sencillo(valor: str) -> str:
    return "".join(c for c in normalize("NFD", valor.casefold()) if not combining(c))


@router.post("/consultas")
def responder(
    data: Pregunta,
    req: Request,
    info: dict | None = Depends(claims),
    db: Connection = Depends(conexion),
) -> dict:
    clave, limite, tipo = identidad(req, info)
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:c,0))"), {"c": clave})
    cuota = saldo(db, clave, limite)
    if not cuota["restantes"]:
        raise HTTPException(
            429,
            "Agotaste el cupo por hora.",
            headers={"Retry-After": str(cuota["espera_segundos"])},
        )
    q = sencillo(data.consulta)
    if any(x in q for x in ("comprar", "cancelar", "reservar")):
        mensaje = "Para gestionar tus tiquetes utiliza el buscador o Mis viajes."
    elif "mis viajes" in q:
        if info:
            total = db.scalar(
                text("""SELECT count(*) FROM compra JOIN usuario USING(id_usuario)
                WHERE clerk_user_id=:sub AND estado='PAGADA'"""),
                {"sub": info["sub"]},
            )
            mensaje = f"Tienes {total} compras pagadas. Puedes verlas en Mis viajes."
        else:
            mensaje = "Inicia sesión para consultar tus compras."
    else:
        ciudades = db.scalars(text("SELECT origen FROM ruta UNION SELECT destino FROM ruta")).all()
        lugares = sorted(
            (c for c in ciudades if sencillo(c) in q), key=lambda c: q.index(sencillo(c))
        )
        if len(lugares) < 2:
            mensaje = "Escribe el origen y el destino, por ejemplo Pamplona a Cúcuta."
        else:
            fecha = None
            for palabra in q.split():
                try:
                    fecha = date.fromisoformat(palabra)
                    break
                except ValueError:
                    continue
            viajes = consultar(db, lugares[0], lugares[1], fecha, 1, 3)
            mensaje = (
                "\n".join(
                    f"{v['origen']} → {v['destino']}: {v['salida']:%d/%m %H:%M}, "
                    f"COP {v['precio']:,.0f}, {v['sillas_disponibles']} sillas."
                    for v in viajes
                )
                or "No hay salidas para esa consulta."
            )
    db.execute(
        text("""INSERT INTO uso_asistente(clave,tipo,fecha_hora)
        VALUES (:c,:t,timezone('America/Bogota',now()))"""),
        {"c": clave, "t": tipo},
    )
    return {"mensaje": mensaje, **saldo(db, clave, limite)}
