"""Ejecución restringida de herramientas contra repositorios existentes.

Modificado por: Suley.
Tarea: Permitir consultas de precio por destino sin origen.
"""

from datetime import date
from typing import Any

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy.engine import Connection

from app.repositories.programacion.cartelera import consultar
from app.repositories.venta.operaciones import filas, porcentaje, primero
from app.services.asistente.sesiones import SesionBajoDemanda, con_sesion
from app.services.asistente.tools import PUBLIC_TOOL_NAMES, TOOL_NAMES


def _entero(valor: Any, campo: str) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{campo} debe ser un número entero.") from exc


def _texto(valor: Any, campo: str, maximo: int = 80) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo} es obligatorio.")
    texto = valor.strip()
    if len(texto) > maximo:
        raise ValueError(f"{campo} es demasiado largo.")
    return texto


def _mis_viajes(db: Connection, id_usuario: int, proximos: bool, limite: int) -> list[dict]:
    sql = """SELECT t.id_tiquete,t.codigo,t.estado AS estado_tiquete,
        v.id_viaje,r.origen,r.destino,v.fecha_salida+v.hora_salida AS salida,
        v.estado AS estado_viaje
        FROM tiquete t JOIN compra c USING(id_compra)
        JOIN viaje v ON v.id_viaje=t.id_viaje JOIN ruta r USING(id_ruta)
        WHERE c.id_usuario=:u"""
    if proximos:
        sql += (
            " AND t.estado='ACTIVO' AND v.fecha_salida+v.hora_salida > "
            "timezone('America/Bogota',now())"
        )
    sql += " ORDER BY salida DESC LIMIT :l"
    return filas(db, sql, u=id_usuario, l=limite)


def _detalle_viaje(db: Connection, id_usuario: int, id_viaje: int) -> dict:
    return primero(
        db,
        """SELECT v.id_viaje,r.origen,r.destino,v.fecha_salida+v.hora_salida AS salida,
        v.fecha_llegada_estimada,v.precio,b.placa,v.estado
        FROM viaje v JOIN ruta r USING(id_ruta) JOIN bus b USING(id_bus)
        WHERE v.id_viaje=:id AND EXISTS (
            SELECT 1 FROM tiquete t JOIN compra c USING(id_compra)
            WHERE t.id_viaje=v.id_viaje AND c.id_usuario=:u)""",
        id=id_viaje,
        u=id_usuario,
    )


def _tiquetes(db: Connection, id_usuario: int, id_tiquete: Any) -> list[dict]:
    sql = """SELECT t.id_tiquete,t.codigo,t.estado,t.valor,
        r.origen,r.destino,v.fecha_salida+v.hora_salida AS salida
        FROM tiquete t JOIN compra c USING(id_compra)
        JOIN viaje v ON v.id_viaje=t.id_viaje JOIN ruta r USING(id_ruta)
        WHERE c.id_usuario=:u"""
    params: dict[str, Any] = {"u": id_usuario, "l": 20}
    if id_tiquete is not None:
        sql += " AND t.id_tiquete=:id"
        params["id"] = _entero(id_tiquete, "id_tiquete")
    sql += " ORDER BY t.id_tiquete DESC LIMIT :l"
    return filas(db, sql, **params)


def _compra_por_referencia(
    db: Connection, id_usuario: int, referencia: Any
) -> dict | None:
    """Consulta una compra propia mediante su referencia pública CMP-000014."""
    import re

    texto = _texto(referencia, "referencia", 40).upper()
    coincidencia = re.fullmatch(r"(?:REF\\.?\\s*)?CMP-(\\d{1,12})", texto)
    if not coincidencia:
        raise ValueError("La referencia debe tener el formato CMP-000014.")
    id_compra = int(coincidencia.group(1))
    compra = primero(
        db,
        """SELECT id_compra,estado,fecha_compra,total,puntos_ganados
        FROM compra WHERE id_compra=:id AND id_usuario=:u""",
        id=id_compra,
        u=id_usuario,
    )
    if not compra:
        return None
    tiquetes = filas(
        db,
        """SELECT t.codigo,t.estado AS estado_tiquete,t.valor,
        r.origen,r.destino,v.fecha_salida+v.hora_salida AS salida
        FROM tiquete t JOIN viaje v ON v.id_viaje=t.id_viaje
        JOIN ruta r ON r.id_ruta=v.id_ruta
        WHERE t.id_compra=:id ORDER BY t.id_tiquete""",
        id=id_compra,
    )
    return {"referencia": f"CMP-{id_compra:06d}", "compra": compra, "tiquetes": tiquetes}


def _buscar_rutas(db: Connection, args: dict) -> dict:
    # El destino es obligatorio, pero el origen puede omitirse para responder
    # preguntas como «precio a Bucaramanga» con todas las rutas que llegan allí.
    destino = _texto(args.get("destino"), "destino")
    origen = None
    if args.get("origen"):
        origen = _texto(args.get("origen"), "origen")
    fecha = None
    if args.get("fecha"):
        try:
            fecha = date.fromisoformat(str(args["fecha"]))
        except ValueError as exc:
            raise ValueError("La fecha debe tener formato AAAA-MM-DD.") from exc
    # Sin origen se piden más resultados para cubrir varias ciudades de salida.
    limite = 100 if origen is None else 5
    viajes = consultar(db, origen, destino, fecha, 1, limite)
    return {"origen": origen, "destino": destino, "viajes": viajes, "cantidad": len(viajes)}


def _politica() -> dict:
    return {
        "reglas": [
            {
                "anticipacion": "más de 24 horas antes de la salida",
                "porcentaje_reembolso": porcentaje(86401),
            },
            {
                "anticipacion": "entre 2 y 24 horas antes de la salida",
                "porcentaje_reembolso": porcentaje(7200),
            },
            {
                "anticipacion": "menos de 2 horas antes de la salida",
                "porcentaje_reembolso": porcentaje(3600),
            },
        ],
        "nota": (
            "Si el viaje ya salió no se puede cancelar. El servidor calcula el valor exacto "
            "al confirmar la cancelación en la sección Mis viajes."
        ),
    }


def _metodos_pago() -> dict:
    return {
        "metodos": ["TARJETA", "PSE", "NEQUI"],
        "nota": (
            "El pago es simulado. ViajaYa nunca solicita datos de tarjeta en el chat; "
            "para pagar usa la sección de compras."
        ),
    }


def _consultar_bd(
    name: str, args: dict, db: Connection, id_usuario: int | None
) -> object:
    """Herramientas que necesitan leer de la base de datos."""
    if name == "get_purchase_by_reference":
        return _compra_por_referencia(
            db, id_usuario, args.get("referencia")
        )  # type: ignore[arg-type]
    if name == "get_my_trips":
        return _mis_viajes(db, id_usuario, False, 20)  # type: ignore[arg-type]
    if name == "get_upcoming_trips":
        limite = min(max(_entero(args.get("limite", 5), "limite"), 1), 10)
        return _mis_viajes(db, id_usuario, True, limite)  # type: ignore[arg-type]
    if name == "get_trip_details":
        return _detalle_viaje(
            db, id_usuario, _entero(args.get("id_viaje"), "id_viaje")
        )  # type: ignore[arg-type]
    if name == "get_ticket_details":
        return _tiquetes(db, id_usuario, args.get("id_tiquete"))  # type: ignore[arg-type]
    return _buscar_rutas(db, args)


def execute(
    name: str,
    args: dict,
    db: Connection | SesionBajoDemanda,
    id_usuario: int | None,
) -> dict:
    """Devuelve siempre una respuesta estructurada y sin datos internos sensibles."""
    if name not in TOOL_NAMES:
        return {"ok": False, "error": "Herramienta no disponible."}
    if id_usuario is None and name not in PUBLIC_TOOL_NAMES:
        return {
            "ok": False,
            "error": "Inicia sesión para consultar tus viajes o tiquetes personales.",
        }
    try:
        if name == "get_cancellation_policy":
            datos = _politica()
        elif name == "get_payment_methods":
            datos = _metodos_pago()
        else:
            # Durante el streaming ``db`` puede ser una sesión bajo demanda:
            # cada herramienta abre y cierra su propio contexto.
            datos = con_sesion(
                db,
                lambda conexion: _consultar_bd(name, args, conexion, id_usuario),
            )
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    except HTTPException as exc:
        if exc.status_code == 404:
            return {"ok": False, "error": "No encontré información para ese recurso propio."}
        return {"ok": False, "error": "No se pudo completar la consulta."}
    except Exception:
        return {"ok": False, "error": "No se pudo consultar la información."}
    return {"ok": True, "datos": jsonable_encoder(datos)}
