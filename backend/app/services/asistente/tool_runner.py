"""Ejecución restringida de herramientas contra repositorios existentes.

Modificado por: Suley.
Tarea: Permitir consultas de precio por destino sin origen.
"""

import re
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.programacion.cartelera import consultar, mapa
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
    texto = _texto(referencia, "referencia", 40).upper()
    coincidencia = re.fullmatch(r"(?:REF\.?\s*)?CMP-(\d{1,12})", texto)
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


def _buscar_viajes(db: Connection, args: dict) -> dict:
    """Busca salidas futuras con ventana de fechas configurable.

    Si no se indica fecha_desde, se parte de hoy. Si no se indica fecha_hasta,
    se usa la ventana por defecto (ASISTENTE_DIAS_BUSQUEDA). Si no hay resultados,
    se amplía una vez hasta ASISTENTE_DIAS_BUSQUEDA_AMPLIADA antes de devolver vacío.
    """
    from app.core.config import settings

    destino = _texto(args.get("destino"), "destino")
    origen = None
    if args.get("origen"):
        origen = _texto(args.get("origen"), "origen")
    fecha_desde = None
    if args.get("fecha_desde"):
        try:
            fecha_desde = date.fromisoformat(str(args["fecha_desde"]))
        except ValueError as exc:
            raise ValueError("fecha_desde debe tener formato AAAA-MM-DD.") from exc
    fecha_hasta = None
    if args.get("fecha_hasta"):
        try:
            fecha_hasta = date.fromisoformat(str(args["fecha_hasta"]))
        except ValueError as exc:
            raise ValueError("fecha_hasta debe tener formato AAAA-MM-DD.") from exc
    limite = min(max(_entero(args.get("limite", 10), "limite"), 1), 50)

    hoy = date.today()
    if fecha_desde is None:
        fecha_desde = hoy
    if fecha_hasta is None:
        fecha_hasta = hoy + timedelta(days=settings.asistente_dias_busqueda)

    def _buscar(fd: date, fh: date) -> list[dict]:
        # consultar soporta una sola fecha; paginamos día por día dentro del rango.
        viajes: list[dict] = []
        actual = fd
        while actual <= fh and len(viajes) < limite:
            lote = consultar(db, origen, destino, actual, 1, limite - len(viajes))
            viajes.extend(lote)
            actual = date.fromisoformat(actual.isoformat())  # no-op, avanza un día
            actual = date(actual.year, actual.month, actual.day) + timedelta(days=1)
        return viajes

    viajes = _buscar(fecha_desde, fecha_hasta)
    ampliado = False
    if not viajes and fecha_hasta < hoy + timedelta(days=settings.asistente_dias_busqueda_ampliada):
        fecha_hasta_ampliada = hoy + timedelta(days=settings.asistente_dias_busqueda_ampliada)
        viajes = _buscar(fecha_desde, fecha_hasta_ampliada)
        fecha_hasta = fecha_hasta_ampliada
        ampliado = True
    return {
        "origen": origen,
        "destino": destino,
        "fecha_desde": fecha_desde.isoformat(),
        "fecha_hasta": fecha_hasta.isoformat(),
        "viajes": viajes[:limite],
        "cantidad": len(viajes[:limite]),
        "ampliado": ampliado,
    }


def _calcular_precio(db: Connection, args: dict, id_usuario: int | None) -> dict:
    """Calcula el precio total de un viaje con recargos de sillas preferenciales.

    total = precio_viaje * pasajeros + recargo_preferencial * sillas_preferenciales
    Maximo 5 pasajeros. Solo lectura: no reserva ni modifica nada.
    """
    id_viaje = _entero(args.get("id_viaje"), "id_viaje")
    pasajeros = min(max(_entero(args.get("pasajeros", 1), "pasajeros"), 1), 5)
    sillas_pref = min(
        max(_entero(args.get("sillas_preferenciales", 0), "sillas_preferenciales"), 0),
        pasajeros,
    )

    viaje = _detalle_viaje_publico(db, id_viaje)
    precio_base = float(viaje.get("precio") or 0)

    # Busca el recargo de la categoria preferencial en las sillas del bus del viaje.
    recargo_pref = 0.0
    try:
        mapa_sillas = mapa(db, id_viaje)
        for silla in mapa_sillas:
            cat = str(silla.get("categoria", "")).lower()
            rec = float(silla.get("recargo") or 0)
            if "prefer" in cat and rec > recargo_pref:
                recargo_pref = rec
    except Exception:
        pass

    subtotal = precio_base * pasajeros
    recargo_total = recargo_pref * sillas_pref
    total = subtotal + recargo_total

    return {
        "id_viaje": id_viaje,
        "origen": viaje.get("origen"),
        "destino": viaje.get("destino"),
        "salida": viaje.get("salida"),
        "precio_base": precio_base,
        "pasajeros": pasajeros,
        "sillas_preferenciales": sillas_pref,
        "recargo_por_silla_preferencial": recargo_pref,
        "recargo_total": recargo_total,
        "total": total,
        "moneda": "COP",
    }


def _detalle_viaje_publico(db: Connection, id_viaje: int) -> dict:
    """Lee datos públicos de un viaje sin requerir propietario."""
    return primero(
        db,
        """SELECT v.id_viaje, r.origen, r.destino, v.fecha_salida, v.hora_salida,
        v.fecha_salida + v.hora_salida AS salida, v.fecha_llegada_estimada,
        v.precio, b.placa, b.capacidad, v.estado
        FROM viaje v JOIN ruta r USING(id_ruta) JOIN bus b USING(id_bus)
        WHERE v.id_viaje=:id AND v.estado='PROGRAMADO'""",
        id=id_viaje,
    )


def _buscar_conexiones(db: Connection, args: dict) -> dict:
    """Busca conexiones de hasta 2 tramos cuando no hay ruta directa.

    Combina salidas de origen hacia ciudades intermedias y desde ellas hacia
    destino, respetando un tiempo mínimo entre tramos.
    """
    from app.core.config import settings

    origen = _texto(args.get("origen"), "origen")
    destino = _texto(args.get("destino"), "destino")
    fecha_desde = None
    if args.get("fecha_desde"):
        try:
            fecha_desde = date.fromisoformat(str(args["fecha_desde"]))
        except ValueError as exc:
            raise ValueError("fecha_desde debe tener formato AAAA-MM-DD.") from exc
    fecha_hasta = None
    if args.get("fecha_hasta"):
        try:
            fecha_hasta = date.fromisoformat(str(args["fecha_hasta"]))
        except ValueError as exc:
            raise ValueError("fecha_hasta debe tener formato AAAA-MM-DD.") from exc

    hoy = date.today()
    if fecha_desde is None:
        fecha_desde = hoy
    if fecha_hasta is None:
        fecha_hasta = hoy + timedelta(days=settings.asistente_dias_busqueda)

    min_entre_tramos = timedelta(
        minutes=settings.asistente_tiempo_minimo_conexion_minutos
    )

    conexiones: list[dict] = []
    actual = fecha_desde
    while actual <= fecha_hasta and len(conexiones) < 10:
        # Tramo 1: origen -> cualquier ciudad intermedia
        tramos1 = consultar(db, origen, None, actual, 1, 20)
        for t1 in tramos1:
            ciudad_inter = t1.get("destino")
            salida1 = t1.get("salida")
            if not ciudad_inter or ciudad_inter == destino or not salida1:
                continue
            # Tramo 2: ciudad_inter -> destino, mismo día o días siguientes
            for dia_offset in range(0, 3):
                fecha2 = actual + timedelta(days=dia_offset)
                if fecha2 > fecha_hasta:
                    break
                tramos2 = consultar(db, ciudad_inter, destino, fecha2, 1, 20)
                for t2 in tramos2:
                    salida2 = t2.get("salida")
                    if not salida2:
                        continue
                    # Verifica tiempo mínimo entre llegada del t1 y salida del t2
                    try:
                        l1 = datetime.fromisoformat(
                            str(t1.get("fecha_llegada_estimada") or salida1)
                        )
                        s2 = datetime.fromisoformat(str(salida2))
                        if (s2 - l1) < min_entre_tramos:
                            continue
                    except Exception:
                        pass
                    conexiones.append({
                        "fecha": actual.isoformat(),
                        "tramo1": {
                            "origen": t1.get("origen"),
                            "destino": t1.get("destino"),
                            "salida": str(salida1)[:16],
                            "llegada_estimada": str(t1.get("fecha_llegada_estimada") or "")[:16],
                            "precio": t1.get("precio"),
                            "sillas_disponibles": t1.get("sillas_disponibles"),
                        },
                        "tramo2": {
                            "origen": t2.get("origen"),
                            "destino": t2.get("destino"),
                            "salida": str(salida2)[:16],
                            "llegada_estimada": str(t2.get("fecha_llegada_estimada") or "")[:16],
                            "precio": t2.get("precio"),
                            "sillas_disponibles": t2.get("sillas_disponibles"),
                        },
                        "precio_total": float(t1.get("precio") or 0) + float(t2.get("precio") or 0),
                    })
                    if len(conexiones) >= 10:
                        break
                if len(conexiones) >= 10:
                    break
            if len(conexiones) >= 10:
                break
        actual = date(actual.year, actual.month, actual.day) + timedelta(days=1)

    return {
        "origen": origen,
        "destino": destino,
        "fecha_desde": fecha_desde.isoformat(),
        "fecha_hasta": fecha_hasta.isoformat(),
        "conexiones": conexiones,
        "cantidad": len(conexiones),
    }


def _consultar_referencia(db: Connection, args: dict, id_usuario: int | None) -> dict | None:
    """Consulta una compra propia por referencia (CMP- o TIQ-).

    Solo para usuarios registrados. Valida que la referencia pertenezca al usuario.
    Devuelve solo datos del viaje (sin datos personales ni de pago).
    """
    if id_usuario is None:
        return None

    import re

    texto = _texto(args.get("referencia"), "referencia", 40).upper()
    coincidencia = re.fullmatch(r"(?:REF\.?\s*)?(CMP|TIQ)-(\d{1,12})", texto)
    if not coincidencia:
        raise ValueError("La referencia debe tener el formato CMP-000014 o TIQ-000014.")

    tipo = coincidencia.group(1)
    numero = int(coincidencia.group(2))

    if tipo == "CMP":
        compra = primero(
            db,
            """SELECT id_compra, estado, fecha_compra, total
            FROM compra WHERE id_compra=:id AND id_usuario=:u""",
            id=numero,
            u=id_usuario,
        )
        if not compra:
            return None
        tiquetes = filas(
            db,
            """SELECT t.codigo, t.estado AS estado_tiquete,
            r.origen, r.destino,
            v.fecha_salida + v.hora_salida AS salida,
            v.fecha_llegada_estimada, s.categoria, s.recargo
            FROM tiquete t
            JOIN viaje v ON v.id_viaje = t.id_viaje
            JOIN ruta r ON r.id_ruta = v.id_ruta
            JOIN silla s ON s.id_silla = t.id_silla
            WHERE t.id_compra = :id ORDER BY t.id_tiquete""",
            id=numero,
        )
        ahora = db.scalar(
            text("SELECT timezone('America/Bogota', clock_timestamp())")
        )
        reembolso_hoy = None
        if tiquetes:
            try:
                salida = datetime.fromisoformat(str(tiquetes[0].get("salida") or ""))
                segundos = (salida - ahora).total_seconds()
                if segundos > 86400:
                    reembolso_hoy = 90
                elif segundos >= 7200:
                    reembolso_hoy = 50
                elif segundos > 0:
                    reembolso_hoy = 0
            except Exception:
                reembolso_hoy = None

        return {
            "referencia": f"CMP-{numero:06d}",
            "tipo": "compra",
            "estado_compra": compra.get("estado"),
            "total": float(compra.get("total") or 0),
            "fecha_compra": str(compra.get("fecha_compra") or ""),
            "viajes": [
                {
                    "origen": t.get("origen"),
                    "destino": t.get("destino"),
                    "salida": str(t.get("salida") or "")[:16],
                    "llegada_estimada": str(t.get("llegada_estimada") or "")[:16],
                    "categoria_silla": t.get("categoria"),
                    "estado_tiquete": t.get("estado_tiquete"),
                    "reembolso_porcentaje_hoy": reembolso_hoy,
                }
                for t in tiquetes
            ],
        }
    else:  # TIQ
        tiquete = primero(
            db,
            """SELECT t.id_tiquete, t.codigo, t.estado AS estado_tiquete,
            r.origen, r.destino,
            v.fecha_salida + v.hora_salida AS salida,
            v.fecha_llegada_estimada, s.categoria,
            c.id_compra, c.estado AS estado_compra
            FROM tiquete t
            JOIN viaje v ON v.id_viaje = t.id_viaje
            JOIN ruta r ON r.id_ruta = v.id_ruta
            JOIN silla s ON s.id_silla = t.id_silla
            JOIN compra c ON c.id_compra = t.id_compra
            WHERE t.id_tiquete = :id AND c.id_usuario = :u""",
            id=numero,
            u=id_usuario,
        )
        if not tiquete:
            return None
        ahora = db.scalar(
            text("SELECT timezone('America/Bogota', clock_timestamp())")
        )
        reembolso_hoy = None
        try:
            salida = datetime.fromisoformat(str(tiquete.get("salida") or ""))
            segundos = (salida - ahora).total_seconds()
            if segundos > 86400:
                reembolso_hoy = 90
            elif segundos >= 7200:
                reembolso_hoy = 50
            elif segundos > 0:
                reembolso_hoy = 0
        except Exception:
            reembolso_hoy = None

        return {
            "referencia": f"TIQ-{numero:06d}",
            "tipo": "tiquete",
            "estado_compra": tiquete.get("estado_compra"),
            "estado_tiquete": tiquete.get("estado_tiquete"),
            "viaje": {
                "origen": tiquete.get("origen"),
                "destino": tiquete.get("destino"),
                "salida": str(tiquete.get("salida") or "")[:16],
                "llegada_estimada": str(tiquete.get("fecha_llegada_estimada") or "")[:16],
                "categoria_silla": tiquete.get("categoria"),
                "reembolso_porcentaje_hoy": reembolso_hoy,
            },
        }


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
    if name == "buscar_viajes":
        return _buscar_viajes(db, args)
    if name == "calcular_precio":
        return _calcular_precio(db, args, id_usuario)
    if name == "buscar_conexiones":
        return _buscar_conexiones(db, args)
    if name == "consultar_referencia":
        return _consultar_referencia(db, args, id_usuario)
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
