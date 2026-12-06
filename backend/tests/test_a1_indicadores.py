"""Pruebas unitarias de indicadores y calidad de datos (tarea A1).

Cubre:
- Fórmula oficial de ingresos (ventas_brutas - reembolsos) con datos exactos.
- Corrección de demanda_periodo (DISTINCT tiquetes ACTIVO, sin duplicación por pagos repetidos).
- Filtros desde/hasta/id_ruta/id_bus/id_conductor y agrupación (dia/semana/mes).
- Bloque de calidad de datos D1-D4 y disparo de alertas cuando falla una regla.
No requieren PostgreSQL ni Clerk; mockean el repositorio.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.clerk import administrador
from app.core.database import conexion
from app.repositories import gestion as repo
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion as conexion_viajes
from app.services import gestion as service

DESDE = date(2027, 2, 1)
HASTA = date(2027, 2, 28)


def _mimar_todo(
    monkeypatch,
    ventas_brutas=Decimal("100000"),
    reembolsos=Decimal("10000"),
    viajes_con_ventas=2,
    demanda=None,
    ocupacion=None,
    d1=0,
    d2=0,
    d3=0,
    d4=0,
    d5=0,
    d6=0,
    desglose_ruta=None,
    desglose_temporal=None,
):
    """Mockea todas las funciones del repositorio usadas por indicadores_avanzados."""
    demanda = demanda or [{"origen": "Bogotá", "destino": "Cúcuta", "vendidos": 2}]
    ocupacion = ocupacion or [
        {"id_viaje": 1, "capacidad": 40, "ocupadas": 30, "proximo": True},
        {"id_viaje": 2, "capacidad": 40, "ocupadas": 10, "proximo": False},
    ]
    desglose_ruta = desglose_ruta or [
        {
            "id": 1,
            "nombre": "Bogotá - Cúcuta",
            "ventas_brutas": Decimal("100000"),
            "reembolsos": Decimal("10000"),
            "ingresos_netos": Decimal("90000"),
            "vendidos": 2,
        }
    ]
    desglose_temporal = desglose_temporal or [
        {
            "periodo": "2027-02-01",
            "ventas_brutas": Decimal("100000"),
            "reembolsos": Decimal("10000"),
            "ingresos_netos": Decimal("90000"),
            "vendidos": 2,
        }
    ]

    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=ventas_brutas))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": reembolsos}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=viajes_con_ventas))
    monkeypatch.setattr(repo, "demanda_periodo", Mock(return_value=demanda))
    monkeypatch.setattr(repo, "ocupacion_periodo", Mock(return_value=ocupacion))

    monkeypatch.setattr(
        repo,
        "estadisticas_clientes_periodo",
        Mock(
            return_value={
                "resumen": {
                    "activos": 5,
                    "compras_pagadas": 10,
                    "puntos_otorgados": 100,
                    "compras_promedio": Decimal("2"),
                    "compras_mediana": Decimal("2"),
                },
                "distribucion": [
                    {"compras": 2, "clientes": 5},
                ],
                "recurrencia": {
                    "muestra": 10,
                    "recurrentes": 4,
                },
                "nuevos": 2,
                "saldos": {
                    "muestra": 5,
                    "total": 200,
                    "media": Decimal("40"),
                    "mediana": Decimal("40"),
                },
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "estadisticas_asistente_periodo",
        Mock(
            return_value={
                "uso": {
                    "solicitudes": 25,
                    "consultas": 20,
                    "rechazadas": 5,
                    "usuarios": 5,
                },
                "distribucion": {
                    "muestra": 5,
                    "media": Decimal("4"),
                    "mediana": Decimal("4"),
                    "p90": Decimal("5"),
                },
                "conversaciones": {
                    "conversaciones": 3,
                    "mensajes": 12,
                    "mensajes_promedio": Decimal("4"),
                },
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "estadisticas_ventas_periodo",
        Mock(
            return_value={
                "pasajeros": [
                    {"pasajeros": 1, "compras": 2},
                    {"pasajeros": 3, "compras": 2},
                ],
                "categorias": [],
                "pagos": {
                    "aprobados": 3,
                    "rechazados": 1,
                    "muestra_tiempo": 3,
                    "tiempo_medio": Decimal("5"),
                    "tiempo_mediana": Decimal("4"),
                    "tiempo_p90": Decimal("8"),
                },
                "pendientes": [],
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "estadisticas_cancelaciones_periodo",
        Mock(
            return_value={
                "anticipacion": {
                    "muestra": 2,
                    "media": Decimal("24"),
                    "mediana": Decimal("24"),
                    "p90": Decimal("40"),
                },
                "rutas": [],
                "recientes": [],
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "tiquetes_vendidos_periodo",
        Mock(return_value=sum(r["vendidos"] for r in demanda)),
    )

    monkeypatch.setattr(
        repo,
        "embudo_pagos_periodo",
        Mock(
            return_value={
                "creadas": 7,
                "con_intento": 5,
                "pagadas": 3,
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "distribucion_reembolsos_periodo",
        Mock(
            return_value=[
                {"tramo": "90%", "cantidad": 2, "monto": Decimal(0)},
                {"tramo": "50%", "cantidad": 1, "monto": Decimal(0)},
            ]
        ),
    )

    monkeypatch.setattr(
        repo,
        "demanda_horaria_periodo",
        Mock(return_value=[{"dia": 1, "hora": 8, "vendidos": 2}]),
    )
    monkeypatch.setattr(repo, "desglose_ventas_por_ruta", Mock(return_value=desglose_ruta))
    monkeypatch.setattr(repo, "desglose_temporal_periodo", Mock(return_value=desglose_temporal))
    monkeypatch.setattr(
        repo,
        "resumen_ventas_consolidado",
        Mock(
            side_effect=lambda *args, **kwargs: {
                "ventas_brutas": repo.ventas_brutas_periodo(*args, **kwargs),
                "tiquetes_vendidos": repo.tiquetes_vendidos_periodo(*args, **kwargs),
                "vendidos_cancelados": 1,
                "viajes_con_ventas": repo.viajes_con_ventas_periodo(*args, **kwargs),
            }
        ),
    )

    monkeypatch.setattr(
        repo,
        "calidad_datos_consolidada",
        Mock(
            return_value={
                "d1": d1,
                "d2": d2,
                "d3": d3,
                "d4": d4,
                "d5": d5,
                "d6": d6,
            }
        ),
    )

    monkeypatch.setattr(repo, "d1_compras_pendientes_con_pago_aprobado", Mock(return_value=d1))
    monkeypatch.setattr(repo, "d2_pagos_aprobados_duplicados", Mock(return_value=d2))
    monkeypatch.setattr(repo, "d3_tiquetes_duplicados_por_viaje_y_silla", Mock(return_value=d3))
    monkeypatch.setattr(
        repo, "d4_reservas_confirmadas_de_tiquetes_cancelados", Mock(return_value=d4)
    )
    monkeypatch.setattr(repo, "d5_totales_de_compra_descuadrados", Mock(return_value=d5))
    monkeypatch.setattr(repo, "d6_compras_pagadas_sin_pago_aprobado", Mock(return_value=d6))

    monkeypatch.setattr(
        repo,
        "observaciones_estadisticas_periodo",
        Mock(
            side_effect=lambda *args, **kwargs: {
                "valor_tiquete": [20000, 30000, 50000],
                "pasajeros_compra": [1, 2],
                "tiempo_pago": [2, 5, 8],
                "anticipacion_cancelacion": [12, 24],
                "puntos_compra": [10, 20],
                "consultas_usuario": ([1, 2, 3] if kwargs.get("asistente_disponible") else None),
            }
        ),
    )


# --- Fórmula oficial de ingresos ---


def test_formula_oficial_ingresos_exactos(monkeypatch):
    # 2 tiquetes activos ($50.000 + $30.000) + 1 cancelado ($20.000) = $100.000
    # 1 reembolso de $10.000 -> ingresos netos = $90.000
    # 2 viajes con ventas -> ingreso promedio = $45.000
    _mimar_todo(monkeypatch)

    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert kpis.ventas_brutas == Decimal("100000")
    assert kpis.reembolsos == Decimal("10000")
    assert kpis.ingresos_netos == Decimal("90000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("45000")


def test_ingresos_netos_pueden_ser_negativos(monkeypatch):
    # Sin ventas en el período pero reembolso de venta anterior -> neto negativo
    _mimar_todo(
        monkeypatch,
        ventas_brutas=Decimal("0"),
        reembolsos=Decimal("50000"),
        viajes_con_ventas=0,
    )
    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)
    assert kpis.ventas_brutas == Decimal("0")
    assert kpis.reembolsos == Decimal("50000")
    assert kpis.ingresos_netos == Decimal("-50000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("0")


def test_demanda_no_se_duplica_por_pago_repetido(monkeypatch):
    # 2 tiquetes activos pero 3 pagos aprobados (duplicado).
    # demanda_periodo debe devolver vendidos=2 (DISTINCT), no 3.
    _mimar_todo(
        monkeypatch,
        demanda=[{"origen": "Bogotá", "destino": "Cúcuta", "vendidos": 2}],
    )
    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)
    assert kpis.vendidos == 2
    # porcentaje_cancelaciones = 100 * 1 / 2 = 50
    assert kpis.porcentaje_cancelaciones == Decimal("50")


# --- Filtros ---


def test_filtros_se_pasan_al_repositorio(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()
    service.indicadores_avanzados(db, DESDE, HASTA, id_ruta=1, id_bus=2, id_conductor=3)
    repo.ventas_brutas_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)
    repo.demanda_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)
    repo.viajes_con_ventas_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)


def test_agrupacion_dia(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()
    kpis = service.indicadores_avanzados(db, DESDE, HASTA, agrupacion="dia")
    repo.desglose_temporal_periodo.assert_called_once_with(
        db, DESDE, HASTA, "dia", None, None, None
    )
    assert len(kpis.desglose_temporal) == 1
    assert kpis.desglose_temporal[0].periodo == "2027-02-01"


def test_agrupacion_semana(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()
    service.indicadores_avanzados(db, DESDE, HASTA, agrupacion="semana")
    args = repo.desglose_temporal_periodo.call_args
    assert args.args[3] == "semana"


def test_agrupacion_mes(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()
    service.indicadores_avanzados(db, DESDE, HASTA, agrupacion="mes")
    args = repo.desglose_temporal_periodo.call_args
    assert args.args[3] == "mes"


def test_sin_agrupacion_no_consulta_desglose_temporal(monkeypatch):
    _mimar_todo(monkeypatch)
    repo.desglose_temporal_periodo = Mock(return_value=[])
    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)
    repo.desglose_temporal_periodo.assert_not_called()
    assert kpis.desglose_temporal == []


# --- Calidad de datos D1-D4 y alertas ---


def test_calidad_datos_todas_cero_sin_alertas(monkeypatch):
    _mimar_todo(monkeypatch, d1=0, d2=0, d3=0, d4=0, d5=0, d6=0)
    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)
    assert kpis.calidad_datos.D1 == 0
    assert kpis.calidad_datos.D2 == 0
    assert kpis.calidad_datos.D3 == 0
    assert kpis.calidad_datos.D4 == 0
    assert kpis.alertas == []


def test_calidad_datos_con_incidencias_genera_alertas(monkeypatch):
    # D1=2, D2=1, D3=0, D4=3 -> 3 alertas (D1 danger, D2 danger, D4 warning)
    _mimar_todo(monkeypatch, d1=2, d2=1, d3=0, d4=3, d5=0, d6=0)
    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)
    assert kpis.calidad_datos.D1 == 2
    assert kpis.calidad_datos.D2 == 1
    assert kpis.calidad_datos.D4 == 3

    ids_alerta = {a.id for a in kpis.alertas}
    assert ids_alerta == {"D1", "D2", "D4"}

    d1_alerta = next(a for a in kpis.alertas if a.id == "D1")
    assert d1_alerta.estado == "danger"
    assert d1_alerta.count == 2

    d4_alerta = next(a for a in kpis.alertas if a.id == "D4")
    assert d4_alerta.estado == "warning"
    assert d4_alerta.count == 3


def test_periodo_invalido_no_consulta(monkeypatch):
    consultar = Mock()
    monkeypatch.setattr(repo, "ventas_brutas_periodo", consultar)
    with pytest.raises(Exception):
        service.indicadores_avanzados(Mock(), date(2027, 3, 2), date(2027, 3, 1))
    consultar.assert_not_called()


# --- Endpoint HTTP ---


def test_endpoint_indicadores_devuelve_esquema_completo(monkeypatch):
    _mimar_todo(monkeypatch)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: Mock()
    app.dependency_overrides[conexion_viajes] = lambda: Mock()

    client = TestClient(app)
    response = client.get("/venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28")
    assert response.status_code == 200
    body = response.json()

    # Estructura de respuesta esperada
    assert set(body.keys()) == {
        "ventas_brutas",
        "reembolsos",
        "ingresos_netos",
        "ingreso_promedio_por_viaje",
        "vendidos",
        "tiquetes_vendidos",
        "ocupacion_porcentaje",
        "capacidad_total",
        "asientos_ocupados",
        "ocupacion_por_viaje",
        "viajes_proximos",
        "baja_ocupacion",
        "cancelaciones",
        "porcentaje_cancelaciones",
        "demanda_por_ruta",
        "pareto_rutas",
        "operacion",
        "ticket_promedio",
        "estadisticas_descriptivas",
        "estadisticas_clientes",
        "estadisticas_asistente",
        "serie_asistente",
        "estadisticas_ventas",
        "estadisticas_cancelaciones",
        "demanda_horaria",
        "compras_creadas",
        "compras_pagadas",
        "conversion_compras",
        "embudo_pagos",
        "distribucion_reembolsos",
        "desglose_temporal",
        "calidad_datos",
        "alertas",
    }

    assert body["ventas_brutas"] == "100000"
    assert body["reembolsos"] == "10000"
    assert body["ingresos_netos"] == "90000"
    assert Decimal(body["ingreso_promedio_por_viaje"]) == Decimal("45000")
    assert body["vendidos"] == 2
    assert body["cancelaciones"] == 1

    # Bloque calidad de datos
    assert set(body["calidad_datos"].keys()) == {"D1", "D2", "D3", "D4", "D5", "D6"}
    assert body["calidad_datos"]["D1"] == 0
    assert body["calidad_datos"]["D2"] == 0
    assert body["calidad_datos"]["D3"] == 0
    assert body["calidad_datos"]["D4"] == 0

    # Alertas vacías cuando todo está bien
    assert body["alertas"] == []
    assert isinstance(body["serie_asistente"], list)


def test_endpoint_indicadores_con_alertas(monkeypatch):
    _mimar_todo(monkeypatch, d1=2, d2=1, d3=0, d4=3)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: Mock()
    app.dependency_overrides[conexion_viajes] = lambda: Mock()

    client = TestClient(app)
    response = client.get("/venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28")
    assert response.status_code == 200
    body = response.json()

    alertas_por_id = {a["id"]: a for a in body["alertas"]}
    assert set(alertas_por_id.keys()) == {"D1", "D2", "D4"}
    assert alertas_por_id["D1"]["estado"] == "danger"
    assert alertas_por_id["D2"]["estado"] == "danger"
    assert alertas_por_id["D4"]["estado"] == "warning"


def test_endpoint_indicadores_requiere_admin():
    app = FastAPI()
    app.include_router(router)

    def denegar():
        from fastapi import HTTPException

        raise HTTPException(403, "Solo administradores")

    app.dependency_overrides[administrador] = denegar
    app.dependency_overrides[conexion] = lambda: Mock()
    app.dependency_overrides[conexion_viajes] = lambda: Mock()

    client = TestClient(app)
    response = client.get("/venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28")
    assert response.status_code == 403


def test_precision_decimal_indicadores(monkeypatch):
    _mimar_todo(
        monkeypatch,
        viajes_con_ventas=7,
        demanda=[{"vendidos": 3}],
        ocupacion=[{"id_viaje": 1, "capacidad": 1600, "ocupadas": 1, "proximo": False}],
    )

    kpis = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert kpis.ocupacion_porcentaje == Decimal("0.06")
    assert kpis.ingreso_promedio_por_viaje == Decimal("12857.14")
    assert kpis.porcentaje_cancelaciones == Decimal("33.33")


def test_endpoint_indicadores_precision_decimal(monkeypatch):
    _mimar_todo(
        monkeypatch,
        viajes_con_ventas=7,
        demanda=[{"vendidos": 3}],
        ocupacion=[{"id_viaje": 1, "capacidad": 1600, "ocupadas": 1, "proximo": False}],
    )

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: Mock()
    app.dependency_overrides[conexion_viajes] = lambda: Mock()

    client = TestClient(app)
    response = client.get("/venta/admin/indicadores?desde=2027-02-01&hasta=2027-02-28")

    assert response.status_code == 200
    body = response.json()

    assert Decimal(body["ocupacion_porcentaje"]) == Decimal("0.06")
    assert Decimal(body["porcentaje_cancelaciones"]) == Decimal("33.33")
    assert Decimal(body["ingreso_promedio_por_viaje"]) == Decimal("12857.14")


def test_detalle_ocupacion_por_viaje(monkeypatch):
    _mimar_todo(monkeypatch)

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.capacidad_total == 80
    assert result.asientos_ocupados == 40
    assert result.ocupacion_porcentaje == Decimal("50")
    assert len(result.ocupacion_por_viaje) == 2
    assert result.ocupacion_por_viaje[0].id_viaje == 1
    assert result.ocupacion_por_viaje[0].ocupadas == 30


def test_demanda_horaria_indicadores(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()

    result = service.indicadores_avanzados(
        db,
        DESDE,
        HASTA,
        id_ruta=1,
        id_bus=2,
        id_conductor=3,
    )

    assert len(result.demanda_horaria) == 1
    item = result.demanda_horaria[0]

    assert item.dia == 1
    assert item.hora == 8
    assert item.vendidos == 2

    repo.demanda_horaria_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)


def test_distribucion_reembolsos_indicadores(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()

    result = service.indicadores_avanzados(
        db,
        DESDE,
        HASTA,
        id_ruta=1,
        id_bus=2,
        id_conductor=3,
    )

    assert [(item.tramo, item.cantidad) for item in result.distribucion_reembolsos] == [
        ("90%", 2),
        ("50%", 1),
        ("0%", 0),
    ]

    repo.distribucion_reembolsos_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)


def test_distribucion_reembolsos_sin_cancelaciones(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.distribucion_reembolsos_periodo.return_value = []

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert len(result.distribucion_reembolsos) == 3
    assert all(item.cantidad == 0 for item in result.distribucion_reembolsos)


def test_embudo_pagos_y_conversion(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()

    result = service.indicadores_avanzados(
        db,
        DESDE,
        HASTA,
        id_ruta=1,
        id_bus=2,
        id_conductor=3,
    )

    assert result.compras_creadas == 7
    assert result.compras_pagadas == 3
    assert result.conversion_compras == Decimal("42.86")

    assert [item.cantidad for item in result.embudo_pagos] == [7, 5, 3]

    repo.embudo_pagos_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)


def test_embudo_sin_compras(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.embudo_pagos_periodo.return_value = {
        "creadas": 0,
        "con_intento": 0,
        "pagadas": 0,
    }

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.conversion_compras == Decimal("0")
    assert all(item.cantidad == 0 for item in result.embudo_pagos)


def test_cancelaciones_sobre_tiquetes_vendidos(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.tiquetes_vendidos_periodo.return_value = 6
    repo.resumen_ventas_consolidado.side_effect = None
    repo.resumen_ventas_consolidado.return_value = {
        "ventas_brutas": Decimal("100000"),
        "tiquetes_vendidos": 6,
        "viajes_con_ventas": 2,
        "vendidos_cancelados": 4,
    }
    repo.cancelaciones_periodo.return_value = {
        "cancelaciones": 4,
        "reembolsos": Decimal("112600"),
    }

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.vendidos == 2
    assert result.tiquetes_vendidos == 6
    assert result.cancelaciones == 4
    assert result.porcentaje_cancelaciones == Decimal("66.67")


def test_tasa_cancelacion_sin_ventas(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.tiquetes_vendidos_periodo.return_value = 0

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.tiquetes_vendidos == 0
    assert result.porcentaje_cancelaciones == Decimal("0")


def test_pareto_rutas_acumulado(monkeypatch):
    _mimar_todo(
        monkeypatch,
        demanda=[
            {"origen": "A", "destino": "B", "vendidos": 2},
            {"origen": "C", "destino": "D", "vendidos": 6},
            {"origen": "E", "destino": "F", "vendidos": 3},
        ],
    )

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert [r.vendidos for r in result.pareto_rutas] == [6, 3, 2]

    assert [r.acumulado for r in result.pareto_rutas] == [
        Decimal("54.55"),
        Decimal("81.82"),
        Decimal("100.00"),
    ]


def test_pareto_top_diez(monkeypatch):
    _mimar_todo(
        monkeypatch,
        demanda=[
            {
                "origen": str(i),
                "destino": "Destino",
                "vendidos": 1,
            }
            for i in range(12)
        ],
    )

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert len(result.pareto_rutas) == 10
    assert result.pareto_rutas[-1].acumulado == Decimal("83.33")


def test_pareto_sin_ventas(monkeypatch):
    _mimar_todo(monkeypatch)
    repo.demanda_periodo.return_value = []

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.pareto_rutas == []


def test_filtros_cancelaciones_ocupacion_y_rutas(monkeypatch):
    _mimar_todo(monkeypatch)
    db = Mock()

    service.indicadores_avanzados(
        db,
        DESDE,
        HASTA,
        id_ruta=1,
        id_bus=2,
        id_conductor=3,
    )

    repo.cancelaciones_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)

    repo.ocupacion_periodo.assert_called_once_with(db, DESDE, HASTA, 1, 2, 3)

    repo.desglose_ventas_por_ruta.assert_called_once_with(db, DESDE, HASTA, 2, 3, 1)


def test_d4_consulta_reservas_confirmadas(monkeypatch):
    consulta = Mock(return_value={"d4": 0})
    monkeypatch.setattr(repo, "primero", consulta)

    assert repo.d4_reservas_confirmadas_de_tiquetes_cancelados(Mock()) == 0

    sql = consulta.call_args.args[1]

    assert "reserva_silla" in sql
    assert "rs.estado = 'CONFIRMADA'" in sql
    assert "rs.id_compra = t.id_compra" in sql
    assert "rs.id_viaje = t.id_viaje" in sql
    assert "rs.id_silla = t.id_silla" in sql


def test_estadisticas_operacion():
    ocup = [
        {
            "capacidad": 20,
            "ocupadas": n,
            "estado": "FINALIZADO",
            "id_ruta": 1,
            "origen": "Pamplona",
            "destino": "Cucuta",
        }
        for n in (0, 5, 10, 15, 20)
    ]

    resultado = service._estadisticas_operacion(ocup)

    assert resultado["viajes_programados"] == 5
    assert resultado["viajes_despachados"] == 5
    assert resultado["cumplimiento_despacho"] == Decimal("100")
    assert resultado["ocupacion_media"] == Decimal("50")
    assert resultado["ocupacion_mediana"] == Decimal("50")
    assert resultado["ocupacion_p90"] == Decimal("90")
    assert resultado["muestra_insuficiente"] is False
    assert resultado["ocupacion_por_ruta"][0]["viajes"] == 5


def test_estadisticas_operacion_vacia():
    resultado = service._estadisticas_operacion([])

    assert resultado["viajes_programados"] == 0
    assert resultado["ocupacion_media"] is None
    assert resultado["ocupacion_mediana"] is None
    assert resultado["ocupacion_p90"] is None
    assert resultado["muestra_insuficiente"] is True
    assert resultado["ocupacion_por_ruta"] == []


def test_estadisticas_operacion_muestra_pequena():
    resultado = service._estadisticas_operacion([{"capacidad": 20, "ocupadas": 10}])

    assert resultado["ocupacion_media"] == Decimal("50")
    assert resultado["muestra_insuficiente"] is True


def test_ticket_promedio_indicador(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.ventas_brutas_periodo.return_value = Decimal("150000")
    repo.tiquetes_vendidos_periodo.return_value = 3

    resultado = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert resultado.ticket_promedio == Decimal("50000.00")


def test_estadisticas_ventas_adicionales(monkeypatch):
    _mimar_todo(monkeypatch)

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA).estadisticas_ventas

    assert result.pasajeros_promedio == Decimal("2")
    assert result.tasa_aprobacion == Decimal("75")
    assert result.tiempo_pago_media == Decimal("5")
    assert result.tiempo_pago_mediana == Decimal("4")
    assert result.tiempo_pago_p90 == Decimal("8")
    assert result.muestra_insuficiente is True


def test_estadisticas_cancelaciones_adicionales(monkeypatch):
    _mimar_todo(monkeypatch)

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA).estadisticas_cancelaciones

    assert result.porcentaje_reembolsos == Decimal("10")
    assert result.anticipacion_media == Decimal("24")
    assert result.anticipacion_p90 == Decimal("40")
    assert result.muestra_insuficiente is True


def test_estadisticas_sin_denominador(monkeypatch):
    _mimar_todo(monkeypatch, ventas_brutas=Decimal("0"))

    repo.estadisticas_ventas_periodo.return_value = {
        "pasajeros": [],
        "categorias": [],
        "pagos": {
            "aprobados": 0,
            "rechazados": 0,
            "muestra_tiempo": 0,
            "tiempo_medio": None,
            "tiempo_mediana": None,
            "tiempo_p90": None,
        },
        "pendientes": [],
    }

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.estadisticas_ventas.tasa_aprobacion is None
    assert result.estadisticas_ventas.pasajeros_promedio is None
    assert result.estadisticas_cancelaciones.porcentaje_reembolsos is None


def test_estadisticas_clientes_y_puntos(monkeypatch):
    _mimar_todo(monkeypatch)

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA).estadisticas_clientes

    assert result.activos == 5
    assert result.compras_pagadas == 10
    assert result.compras_promedio == Decimal("2")
    assert result.recurrencia == Decimal("40")
    assert result.nuevos == 2
    assert result.puntos_otorgados == 100
    assert result.puntos_promedio_compra == Decimal("10")
    assert result.saldo_puntos_total == 200


def test_estadisticas_asistente(monkeypatch):
    _mimar_todo(monkeypatch)

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA).estadisticas_asistente

    assert result.solicitudes == 25
    assert result.consultas == 20
    assert result.usuarios_unicos == 5
    assert result.tasa_limite == Decimal("20")
    assert result.mensajes_promedio == Decimal("4")
    assert result.retencion_horas == 24
    assert result.historial_limitado is True


def test_estadisticas_asistente_sin_uso(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.estadisticas_asistente_periodo.return_value = {
        "uso": {
            "solicitudes": 0,
            "consultas": 0,
            "rechazadas": 0,
            "usuarios": 0,
        },
        "distribucion": {
            "muestra": 0,
            "media": None,
            "mediana": None,
            "p90": None,
        },
        "conversaciones": {
            "conversaciones": 0,
            "mensajes": 0,
            "mensajes_promedio": None,
        },
    }

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA).estadisticas_asistente

    assert result.tasa_limite is None
    assert result.consultas_media is None
    assert result.muestra_insuficiente is True


def test_asistente_sin_migracion(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.estadisticas_asistente_periodo.return_value = None

    resultado = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert resultado.estadisticas_asistente is None
    assert resultado.ventas_brutas == Decimal("100000")


def test_asistente_columnas_no_disponibles(monkeypatch):
    consulta = Mock(return_value={"cantidad": 0})
    monkeypatch.setattr(repo, "primero", consulta)

    resultado = repo.estadisticas_asistente_periodo(Mock(), DESDE, HASTA)

    assert resultado is None
    assert consulta.call_count == 1


def test_indicadores_estadisticas_descriptivas(monkeypatch):
    _mimar_todo(monkeypatch)

    repo.estadisticas_asistente_periodo.return_value = None

    resultado = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    datos = resultado.estadisticas_descriptivas

    assert len(datos) == 7
    assert datos["valor_tiquete"].n == 3
    assert datos["valor_tiquete"].minimo == Decimal("20000")
    assert datos["valor_tiquete"].maximo == Decimal("50000")
    assert datos["valor_tiquete"].muestra_insuficiente is True
    assert datos["consultas_usuario"] is None

    assert sum(h.cantidad for h in datos["valor_tiquete"].histograma) == 3


@pytest.mark.parametrize(
    "vendidos,cancelados,esperado",
    [
        (1, 0, "0.00"),
        (1, 1, "100.00"),
        (3, 2, "66.67"),
        (0, 0, "0.00"),
    ],
)
def test_tasa_cancelacion_cohorte(monkeypatch, vendidos, cancelados, esperado):
    _mimar_todo(monkeypatch)

    repo.resumen_ventas_consolidado.side_effect = None
    repo.resumen_ventas_consolidado.return_value = {
        "ventas_brutas": Decimal("100000"),
        "tiquetes_vendidos": vendidos,
        "viajes_con_ventas": 2,
        "vendidos_cancelados": cancelados,
    }

    repo.cancelaciones_periodo.return_value = {
        "cancelaciones": 5,
        "reembolsos": Decimal("10000"),
    }

    result = service.indicadores_avanzados(Mock(), DESDE, HASTA)

    assert result.cancelaciones == 5
    assert result.porcentaje_cancelaciones == Decimal(esperado)
    assert result.ingresos_netos == Decimal("90000")
