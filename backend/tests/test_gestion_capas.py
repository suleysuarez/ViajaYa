"""Regresión de administración: sin conexiones a Neon ni servicios externos."""

from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.core.clerk import administrador
from app.repositories import gestion as repo
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion
from app.schemas.gestion import Asignar, Bus, Categoria, Ruta, Salida
from app.services import gestion as service


def test_router_conserva_25_endpoints():
    expected = {
        ("GET", "/programacion/admin/rutas"),
        ("GET", "/programacion/admin/listados/{recurso}"),
        ("POST", "/programacion/rutas"),
        ("PUT", "/programacion/rutas/{id}"),
        ("DELETE", "/programacion/rutas/{id}"),
        ("GET", "/programacion/admin/buses"),
        ("POST", "/programacion/buses"),
        ("PUT", "/programacion/buses/{id}"),
        ("DELETE", "/programacion/buses/{id}"),
        ("GET", "/programacion/admin/conductores"),
        ("POST", "/programacion/conductores"),
        ("PUT", "/programacion/conductores/{id}"),
        ("DELETE", "/programacion/conductores/{id}"),
        ("GET", "/programacion/buses/{id}/sillas"),
        ("PUT", "/programacion/buses/{id}/sillas/{silla}"),
        ("GET", "/programacion/admin/viajes"),
        ("POST", "/programacion/viajes"),
        ("PATCH", "/programacion/viajes/{id}/asignacion"),
        ("PATCH", "/programacion/viajes/{id}/cancelar"),
        ("PATCH", "/programacion/viajes/{id}/despacho"),
        ("GET", "/venta/admin/kpis"),
        ("GET", "/venta/admin/{recurso}"),
        ("GET", "/acceso/admin/clientes"),
        ("GET", "/acceso/admin/clientes/{id}"),
        ("GET", "/acceso/admin/clientes/{id}/compras"),
    }
    actual = {(m, route.path) for route in router.routes for m in route.methods}
    assert actual == expected
    assert all(
        any(dep.call is administrador for dep in route.dependant.dependencies)
        for route in router.routes
    )


@pytest.fixture
def cliente_admin():
    app = FastAPI()
    app.include_router(router)
    db = Mock()
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: db
    return TestClient(app), db


def test_router_delega_creacion_ruta(cliente_admin, monkeypatch):
    client, db = cliente_admin
    crear = Mock(return_value={"id_ruta": 1})
    monkeypatch.setattr(service, "crear_ruta", crear)
    response = client.post(
        "/programacion/rutas",
        json={
            "origen": "Pamplona",
            "destino": "Cucuta",
            "distancia_km": 75,
            "duracion_estimada_min": 150,
            "precio_base": 32000,
        },
    )
    assert response.status_code == 201
    assert response.json() == {"id_ruta": 1}
    assert crear.call_args.args[0] is db
    assert isinstance(crear.call_args.args[1], Ruta)


def test_router_rechaza_paginacion_invalida(cliente_admin):
    client, _ = cliente_admin
    assert client.get("/venta/admin/compras?size=101").status_code == 422


def test_bus_crea_sillas_en_misma_conexion(monkeypatch):
    db = Mock()
    item = {"id_bus": 1, "capacidad": 16}
    monkeypatch.setattr(repo, "guardar", Mock(return_value=item))
    crear = Mock()
    monkeypatch.setattr(repo, "crear_sillas", crear)
    datos = Bus(placa="ABC123", modelo="Demo", capacidad=16)
    assert service.crear_bus(db, datos) == item
    crear.assert_called_once_with(db, 1, 16)


def test_bus_no_cambia_capacidad(monkeypatch):
    monkeypatch.setattr(repo, "capacidad_bus", Mock(return_value=16))
    guardar = Mock()
    monkeypatch.setattr(repo, "guardar", guardar)
    with pytest.raises(HTTPException) as exc:
        service.editar_bus(Mock(), 1, Bus(placa="ABC123", modelo="Demo", capacidad=20))
    assert exc.value.status_code == 409
    guardar.assert_not_called()


@pytest.mark.parametrize("categoria,recargo", [("PREFERENCIAL", 0), ("ESTANDAR", 10)])
def test_recargo_invalido_no_escribe(monkeypatch, categoria, recargo):
    guardar = Mock()
    monkeypatch.setattr(repo, "actualizar_categoria", guardar)
    with pytest.raises(HTTPException) as exc:
        service.categoria_silla(Mock(), 1, 2, Categoria(categoria=categoria, recargo=recargo))
    assert exc.value.status_code == 422
    guardar.assert_not_called()


@pytest.mark.parametrize("accion", ["asignar", "cancelar"])
def test_viaje_con_ventas_no_se_modifica(monkeypatch, accion):
    db = Mock()
    monkeypatch.setattr(repo, "bloquear_viaje_programado", Mock())
    expirar = Mock()
    monkeypatch.setattr(repo, "expirar_reservas", expirar)
    monkeypatch.setattr(repo, "tiene_tiquetes_vigentes", Mock(return_value=True))
    guardar = Mock()
    monkeypatch.setattr(repo, "guardar", guardar)
    with pytest.raises(HTTPException) as exc:
        if accion == "asignar":
            service.asignar(db, 1, Asignar(id_bus=2, id_conductor=3))
        else:
            service.cancelar_viaje(db, 1)
    assert exc.value.status_code == 409
    expirar.assert_called_once_with(db, 1)
    guardar.assert_not_called()


def test_programacion_rechaza_horario_pasado(monkeypatch):
    for name in ("bloquear_bus_disponible", "bloquear_conductor_activo", "ruta_activa"):
        monkeypatch.setattr(repo, name, Mock())
    monkeypatch.setattr(repo, "ahora_local", Mock(return_value=datetime(2027, 1, 2)))
    guardar = Mock()
    monkeypatch.setattr(repo, "guardar", guardar)
    datos = Salida(
        id_bus=1,
        id_conductor=1,
        id_ruta=1,
        fecha_salida="2027-01-01",
        hora_salida="08:00",
        fecha_llegada_estimada="2027-01-01T10:00:00",
        precio=32000,
    )
    with pytest.raises(HTTPException) as exc:
        service.programar(Mock(), datos)
    assert exc.value.status_code == 422
    guardar.assert_not_called()


def test_conflicto_de_horarios_conserva_mensaje(monkeypatch):
    orig = Exception("Conflicto")
    orig.diag = SimpleNamespace(constraint_name="ex_viaje_bus")
    monkeypatch.setattr(repo, "guardar", Mock(side_effect=IntegrityError("", {}, orig)))
    with pytest.raises(HTTPException) as exc:
        service.retirar_ruta(Mock(), 1)
    assert exc.value.status_code == 409
    assert exc.value.detail == "Cruce de horarios de bus o conductor."


def test_despacho_respeta_estado_anterior(monkeypatch):
    db = Mock()
    actualizar = Mock(return_value=[])
    monkeypatch.setattr(repo, "actualizar_despacho", actualizar)
    with pytest.raises(HTTPException) as exc:
        service.despachar(db, 1, "FINALIZADO")
    assert exc.value.status_code == 409
    actualizar.assert_called_once_with(db, 1, "FINALIZADO", "EN_CURSO")


def test_indicadores_aplican_formula_oficial(monkeypatch):
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": Decimal("20000")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=4))
    kpis = service.indicadores(Mock(), date(2027, 1, 1), date(2027, 1, 2))
    assert kpis.ventas_brutas == Decimal("100000")
    assert kpis.reembolsos == Decimal("20000")
    assert kpis.ingresos_netos == Decimal("80000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("20000")


def test_indicadores_netos_pueden_ser_negativos(monkeypatch):
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("0")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": Decimal("50000")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=0))
    kpis = service.indicadores(Mock(), date(2027, 1, 1), date(2027, 1, 2))
    assert kpis.ventas_brutas == Decimal("0")
    assert kpis.reembolsos == Decimal("50000")
    assert kpis.ingresos_netos == Decimal("-50000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("0")


def test_periodo_invalido_no_consulta(monkeypatch):
    consultar = Mock()
    monkeypatch.setattr(repo, "ventas_brutas_periodo", consultar)
    with pytest.raises(HTTPException) as exc:
        service.indicadores(Mock(), date(2027, 1, 2), date(2027, 1, 1))
    assert exc.value.status_code == 422
    consultar.assert_not_called()


def test_ventas_calcula_desplazamiento(monkeypatch):
    db = Mock()
    consultar = Mock(return_value=[])
    monkeypatch.setattr(repo, "ventas", consultar)
    assert service.ventas(db, "compras", 3, 50) == []
    consultar.assert_called_once_with(db, "compras", 50, 100)


def test_repositorio_no_permite_identificadores_arbitrarios():
    db = Mock()
    with pytest.raises(ValueError):
        repo.guardar(db, "usuario", {"rol": "ADMINISTRADOR"})
    with pytest.raises(ValueError):
        repo.guardar(db, "ruta", {"campo_invalido": 1})
    db.execute.assert_not_called()
