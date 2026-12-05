"""
Módulo: test_asistente_limites
Autor: [pendiente]
Descripción: Pruebas de límites, presupuestos, huella y endpoints del asistente.
Modificado por:
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Lock
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.core import database
from app.core.clerk import claims, usuario
from app.core.exceptions import error_controlado
from app.main import app
from app.repositories.asistente import uso_repo
from app.routers import asistente as router_mod
from app.routers.programacion.viajes import conexion
from app.services.asistente import limites_service


class RepositorioMemoria:
    """Simula uso_asistente en memoria con bloqueo de hilo para pruebas de concurrencia."""

    def __init__(self) -> None:
        self.lock = Lock()
        self.registros: list[dict] = []
        self.siguiente_id = 1

    def bloquear_clave(self, db, clave: str) -> None:
        return None

    def registrar_uso(
        self,
        db,
        clave: str,
        tipo: str,
        fecha_hora: datetime,
        uso_modelo: bool = False,
        modelo: str | None = None,
        rechazada: bool = False,
    ) -> int:
        with self.lock:
            id_reg = self.siguiente_id
            self.siguiente_id += 1
            self.registros.append(
                {
                    "id": id_reg,
                    "clave": clave,
                    "tipo": tipo,
                    "fecha_hora": fecha_hora,
                    "uso_modelo": uso_modelo,
                    "modelo": modelo,
                    "rechazada": rechazada,
                    "tokens_entrada": 0,
                    "tokens_salida": 0,
                }
            )
            return id_reg

    def actualizar_uso_modelo(self, db, id_registro: int, modelo: str | None) -> None:
        with self.lock:
            for reg in self.registros:
                if reg["id"] == id_registro:
                    reg["uso_modelo"] = True
                    reg["modelo"] = modelo
                    return

    def registrar_tokens(self, db, id_registro: int, entrada: int, salida: int) -> None:
        for registro in self.registros:
            if registro["id"] == id_registro:
                registro["tokens_entrada"] += entrada
                registro["tokens_salida"] += salida
                return

    def contar_tokens_dia(self, db, inicio_dia, clave=None, tipo=None) -> int:
        return sum(
            r["tokens_entrada"] + r["tokens_salida"]
            for r in self.registros
            if r["fecha_hora"] >= inicio_dia
            and (clave is None or r["clave"] == clave)
            and (tipo is None or r["tipo"] == tipo)
        )

    def eliminar_registro(self, db, id_registro: int) -> None:
        with self.lock:
            self.registros = [r for r in self.registros if r["id"] != id_registro]

    def contar_ventana(self, db, clave: str, desde: datetime) -> dict:
        with self.lock:
            filtrados = [
                r["fecha_hora"]
                for r in self.registros
                if r["clave"] == clave and not r["rechazada"] and r["fecha_hora"] > desde
            ]
            return {
                "usadas": len(filtrados),
                "primera": min(filtrados) if filtrados else None,
            }

    def contar_dia(self, db, clave: str, inicio_dia: datetime) -> int:
        with self.lock:
            return sum(
                1
                for r in self.registros
                if r["clave"] == clave and not r["rechazada"] and r["fecha_hora"] >= inicio_dia
            )

    def contar_modelo_dia(self, db, inicio_dia: datetime, tipo: str | None = None) -> int:
        with self.lock:
            return sum(
                1
                for r in self.registros
                if r["uso_modelo"]
                and not r["rechazada"]
                and r["fecha_hora"] >= inicio_dia
                and (tipo is None or r["tipo"] == tipo)
            )

    def resumen_dia(self, db, inicio_dia: datetime) -> dict:
        with self.lock:
            dia = [r for r in self.registros if r["fecha_hora"] >= inicio_dia]
            return {
                "consultas_publico": sum(
                    1 for r in dia if r["tipo"] == "PUBLICO" and not r["rechazada"]
                ),
                "consultas_registrado": sum(
                    1 for r in dia if r["tipo"] == "REGISTRADO" and not r["rechazada"]
                ),
                "modelo_publico": sum(
                    1
                    for r in dia
                    if r["tipo"] == "PUBLICO" and r["uso_modelo"] and not r["rechazada"]
                ),
                "modelo_registrado": sum(
                    1
                    for r in dia
                    if r["tipo"] == "REGISTRADO" and r["uso_modelo"] and not r["rechazada"]
                ),
                "rechazadas_publico": sum(
                    1 for r in dia if r["tipo"] == "PUBLICO" and r["rechazada"]
                ),
                "rechazadas_registrado": sum(
                    1 for r in dia if r["tipo"] == "REGISTRADO" and r["rechazada"]
                ),
                "tokens_publico": sum(
                    r["tokens_entrada"] + r["tokens_salida"]
                    for r in dia if r["tipo"] == "PUBLICO"
                ),
                "tokens_registrado": sum(
                    r["tokens_entrada"] + r["tokens_salida"]
                    for r in dia if r["tipo"] == "REGISTRADO"
                ),
            }


@pytest.fixture
def entorno_limites(monkeypatch):
    """Configura un reloj controlable, configuración de límites y repositorio en memoria."""
    reloj = {"actual": datetime(2026, 12, 4, 10, 0, 0)}
    repo = RepositorioMemoria()

    monkeypatch.setattr(limites_service.tiempo, "ahora", lambda: reloj["actual"])
    monkeypatch.setattr(limites_service.settings, "database_url", None)
    monkeypatch.setattr(limites_service.settings, "asistente_limite_hora_publico", 2)
    monkeypatch.setattr(limites_service.settings, "asistente_limite_dia_publico", 7)
    monkeypatch.setattr(limites_service.settings, "asistente_limite_hora_registrado", 10)
    monkeypatch.setattr(limites_service.settings, "asistente_limite_dia_registrado", 20)
    monkeypatch.setattr(limites_service.settings, "asistente_presupuesto_diario_publico", 80)
    monkeypatch.setattr(limites_service.settings, "asistente_presupuesto_diario_total", 300)
    monkeypatch.setattr(limites_service.settings, "asistente_sal_huella", "sal-secreta-test")
    monkeypatch.setattr(limites_service.settings, "asistente_confiar_proxy", True)

    for nombre in (
        "bloquear_clave",
        "registrar_uso",
        "actualizar_uso_modelo",
        "eliminar_registro",
        "contar_ventana",
        "contar_dia",
        "contar_modelo_dia",
        "resumen_dia",
        "registrar_tokens",
        "contar_tokens_dia",
    ):
        monkeypatch.setattr(uso_repo, nombre, getattr(repo, nombre))

    return reloj, repo


def _visitante() -> limites_service.Solicitante:
    return limites_service.Solicitante(
        tipo="VISITANTE", tipo_bd="PUBLICO", clave="v:hash1", id_usuario=None
    )


def _registrado(id_usuario: int = 7) -> limites_service.Solicitante:
    return limites_service.Solicitante(
        tipo="REGISTRADO", tipo_bd="REGISTRADO", clave=f"u:{id_usuario}", id_usuario=id_usuario
    )


def test_limites_visitante_hora_y_dia_bordes(entorno_limites) -> None:
    reloj, repo = entorno_limites
    sol = _visitante()

    # 2 permitidas en la primera hora
    limites_service.verificar_y_reservar(Mock(), sol)
    limites_service.verificar_y_reservar(Mock(), sol)

    # La 3ra en la misma hora falla con 429 y no se cuenta como uso
    with pytest.raises(HTTPException) as exc:
        limites_service.verificar_y_reservar(Mock(), sol)
    assert exc.value.status_code == 429
    assert exc.value.detail["codigo"] == "LIMITE_CONSULTAS"
    assert exc.value.detail["detalle"]["tipo_limite"] == "HORA"
    assert "regístrate" in exc.value.detail["mensaje"].lower()
    assert repo.contar_dia(Mock(), sol.clave, reloj["actual"].replace(hour=0, minute=0)) == 2

    # Avanza 61 minutos: recupera cupo horario y continúa hasta el tope diario de 7
    for _ in range(2):
        reloj["actual"] += timedelta(minutes=61)
        limites_service.verificar_y_reservar(Mock(), sol)
        limites_service.verificar_y_reservar(Mock(), sol)

    reloj["actual"] += timedelta(minutes=61)
    _, _, cupo = limites_service.verificar_y_reservar(Mock(), sol)
    assert cupo["dia"]["usadas"] == 7
    assert cupo["dia"]["restantes"] == 0

    # La 8va en el mismo día falla por límite DIA
    with pytest.raises(HTTPException) as exc_dia:
        limites_service.verificar_y_reservar(Mock(), sol)
    assert exc_dia.value.status_code == 429
    assert exc_dia.value.detail["detalle"]["tipo_limite"] == "DIA"

    # A medianoche de Colombia se reinicia el día
    reloj["actual"] = datetime(2026, 12, 5, 0, 0, 1)
    _, _, cupo_nuevo = limites_service.verificar_y_reservar(Mock(), sol)
    assert cupo_nuevo["dia"]["usadas"] == 1


def test_limites_registrado_hora_y_dia_bordes(entorno_limites) -> None:
    reloj, _ = entorno_limites
    sol = _registrado(42)

    for _ in range(10):
        limites_service.verificar_y_reservar(Mock(), sol)

    with pytest.raises(HTTPException) as exc:
        limites_service.verificar_y_reservar(Mock(), sol)
    assert exc.value.status_code == 429
    assert exc.value.detail["detalle"]["tipo_limite"] == "HORA"
    assert "reinicia" in exc.value.detail["mensaje"].lower()

    # Avanza 2 horas y consume hasta llegar a 20
    reloj["actual"] += timedelta(hours=1, minutes=1)
    for _ in range(9):
        limites_service.verificar_y_reservar(Mock(), sol)
    reloj["actual"] += timedelta(hours=1, minutes=1)
    for _ in range(1):
        limites_service.verificar_y_reservar(Mock(), sol)

    with pytest.raises(HTTPException) as exc_dia:
        limites_service.verificar_y_reservar(Mock(), sol)
    assert exc_dia.value.detail["detalle"]["tipo_limite"] == "DIA"


def test_presupuesto_publico_agotado_y_total_agotado(entorno_limites, monkeypatch) -> None:
    _, repo = entorno_limites
    monkeypatch.setattr(limites_service.settings, "asistente_presupuesto_diario_publico", 2)
    monkeypatch.setattr(limites_service.settings, "asistente_presupuesto_diario_total", 3)

    v1 = limites_service.Solicitante("VISITANTE", "PUBLICO", "v:1", None)
    v2 = limites_service.Solicitante("VISITANTE", "PUBLICO", "v:2", None)
    v3 = limites_service.Solicitante("VISITANTE", "PUBLICO", "v:3", None)
    r1 = _registrado(1)
    r2 = _registrado(2)

    id1, modo1, _ = limites_service.verificar_y_reservar(Mock(), v1)
    assert modo1 == "modelo"
    limites_service.registrar_intento_modelo(Mock(), v1, "gemini-2.5-flash", id1)

    id2, modo2, _ = limites_service.verificar_y_reservar(Mock(), v2)
    assert modo2 == "modelo"
    limites_service.registrar_intento_modelo(Mock(), v2, "gemini-2.5-flash", id2)

    # Presupuesto público agotado (2/2): visitante pasa a básico, registrado sigue con modelo
    _, modo3, _ = limites_service.verificar_y_reservar(Mock(), v3)
    assert modo3 == "basico"

    id_r1, modo_r1, _ = limites_service.verificar_y_reservar(Mock(), r1)
    assert modo_r1 == "modelo"
    limites_service.registrar_intento_modelo(Mock(), r1, "gemini-2.5-flash", id_r1)

    # Presupuesto total agotado (3/3): todos pasan a básico
    _, modo_r2, _ = limites_service.verificar_y_reservar(Mock(), r2)
    assert modo_r2 == "basico"
    assert repo.contar_modelo_dia(Mock(), datetime(2026, 12, 4, 0, 0, 0)) == 3


def test_reglas_y_cache_no_consumen_modelo_pero_reintentos_si(entorno_limites) -> None:
    _, repo = entorno_limites
    sol = _registrado(9)

    # Respuesta de reglas o caché: reserva solicitud sin marcar uso_modelo
    limites_service.verificar_y_reservar(Mock(), sol)
    assert repo.contar_modelo_dia(Mock(), datetime(2026, 12, 4, 0, 0, 0)) == 0

    # Llamada al modelo + reintento/respaldo: cuentan ambos contra el presupuesto
    id_reg, _, _ = limites_service.verificar_y_reservar(Mock(), sol)
    limites_service.registrar_intento_modelo(Mock(), sol, "gemini-2.5-flash", id_reg)
    limites_service.registrar_intento_modelo(Mock(), sol, "gemini-2.5-flash-lite")
    assert repo.contar_modelo_dia(Mock(), datetime(2026, 12, 4, 0, 0, 0)) == 2


def test_solicitudes_en_paralelo_no_superan_el_limite(entorno_limites, monkeypatch) -> None:
    _, repo = entorno_limites
    sol = _visitante()
    # Serializa la sección crítica en memoria simulando pg_advisory_xact_lock
    tx_lock = Lock()
    orig_bloquear = repo.bloquear_clave
    monkeypatch.setattr(uso_repo, "bloquear_clave", lambda db, clave: tx_lock.acquire())

    def _liberar_y_verificar():
        try:
            return limites_service.verificar_y_reservar(Mock(), sol)
        finally:
            if tx_lock.locked():
                tx_lock.release()

    assert orig_bloquear(Mock(), sol.clave) is None
    with ThreadPoolExecutor(max_workers=6) as pool:
        futuros = [pool.submit(_liberar_y_verificar) for _ in range(6)]

    exitosas = 0
    rechazadas = 0
    for f in futuros:
        try:
            f.result()
            exitosas += 1
        except HTTPException as exc:
            assert exc.status_code == 429
            rechazadas += 1

    assert exitosas == 2
    assert rechazadas == 4


def test_huella_visitante_oculta_ip_y_cambia_con_sal(monkeypatch) -> None:
    ip = "190.25.10.99"
    h1 = limites_service.huella_visitante(ip, "Mozilla/5.0", sal="sal-1")
    h2 = limites_service.huella_visitante(ip, "Mozilla/5.0", sal="sal-2")

    assert ip not in h1
    assert h1 != h2
    assert h1.startswith("v:")

    req = SimpleNamespace(
        headers={"x-forwarded-for": "203.0.113.5, 10.0.0.1", "user-agent": "UA"},
        client=SimpleNamespace(host="127.0.0.1"),
    )
    assert limites_service.extraer_ip_cliente(req, confiar_proxy=True) == "203.0.113.5"
    assert limites_service.extraer_ip_cliente(req, confiar_proxy=False) == "127.0.0.1"


def test_huella_visitante_ignora_user_agent_para_no_reiniciar_la_cuota() -> None:
    ip = "190.25.10.99"
    con_ua1 = limites_service.huella_visitante(ip, "Mozilla/5.0", sal="sal-1")
    con_ua2 = limites_service.huella_visitante(ip, "Otro navegador", sal="sal-1")

    assert con_ua1 == con_ua2
    assert con_ua1 != limites_service.huella_visitante("190.25.10.100", "Mozilla/5.0", sal="sal-1")


def test_x_forwarded_for_se_ignora_si_no_se_confia_en_el_proxy() -> None:
    req = SimpleNamespace(
        headers={"x-forwarded-for": "203.0.113.5", "user-agent": "UA"},
        client=SimpleNamespace(host="127.0.0.1"),
    )

    assert limites_service.settings.asistente_confiar_proxy is False
    assert limites_service.extraer_ip_cliente(req) == "127.0.0.1"


def test_fallo_al_persistir_rechazo_se_registra_y_usa_conexion_actual(
    monkeypatch,
    caplog,
) -> None:
    class MotorFallido:
        def begin(self):
            raise SQLAlchemyError("fallo de conexión")

    registro = Mock()
    monkeypatch.setattr(limites_service.settings, "database_url", "postgresql+psycopg://")
    monkeypatch.setattr(database, "motor", lambda: MotorFallido())
    monkeypatch.setattr(uso_repo, "registrar_uso", registro)

    solicitante = _visitante()
    actual = datetime(2026, 12, 4, 10, 0)
    with caplog.at_level("ERROR"):
        limites_service._registrar_rechazo_aislado(Mock(), solicitante, actual)

    assert "No se pudo registrar el rechazo del límite" in caplog.text
    registro.assert_called_once()


def test_endpoints_cupo_429_y_admin_uso(entorno_limites, monkeypatch) -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    cliente = TestClient(app)
    resp_cupo = cliente.get("/asistente/cupo")
    assert resp_cupo.status_code == 200
    datos_cupo = resp_cupo.json()
    assert datos_cupo["tipo"] == "VISITANTE"
    assert datos_cupo["hora"]["limite"] == 2
    assert datos_cupo["dia"]["limite"] == 7
    assert datos_cupo["modo"] == "modelo"

    # Admin sin sesión -> 401
    assert cliente.get("/asistente/admin/uso").status_code == 401

    # Admin como cliente -> 403
    app.dependency_overrides[claims] = lambda: {"sub": "u_cli"}
    app.dependency_overrides[usuario] = lambda: {"id_usuario": 2, "rol": "CLIENTE"}
    assert cliente.get("/asistente/admin/uso").status_code == 403

    # Admin real -> 200 sin huellas ni IPs
    app.dependency_overrides[usuario] = lambda: {"id_usuario": 1, "rol": "ADMINISTRADOR"}
    resp_admin = cliente.get("/asistente/admin/uso")
    assert resp_admin.status_code == 200
    cuerpo = resp_admin.json()
    assert "presupuesto_restante" in cuerpo
    assert "rechazadas_por_limite" in cuerpo
    assert "v:" not in resp_admin.text

    # Verifica formato 429 a través del manejador global de excepciones
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(limites_service.settings, "asistente_presupuesto_diario_publico", 0)
    r1 = cliente.post("/asistente/consultas", json={"mensaje": "métodos de pago"})
    r2 = cliente.post("/asistente/consultas", json={"mensaje": "métodos de pago"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    resp_429 = cliente.post("/asistente/consultas", json={"mensaje": "métodos de pago"})
    assert resp_429.status_code == 429
    assert "Retry-After" in resp_429.headers
    cuerpo_429 = resp_429.json()
    assert cuerpo_429["codigo"] == "LIMITE_CONSULTAS"
    assert cuerpo_429["detalle"]["tipo_limite"] == "HORA"
    assert cuerpo_429["detalle"]["cupo"]["tipo"] == "VISITANTE"
    app.dependency_overrides.clear()
    assert error_controlado is not None


def test_limites_diarios_por_defecto() -> None:
    """Visitantes 7 consultas/día y registrados 20/día (M8)."""
    assert limites_service.settings.asistente_limite_dia_publico == 7
    assert limites_service.settings.asistente_limite_dia_registrado == 20
    assert limites_service.settings.asistente_confiar_proxy is False



def test_limite_diario_tokens_por_solicitante_retorna_429(entorno_limites, monkeypatch) -> None:
    reloj, repo = entorno_limites
    sol = _visitante()
    monkeypatch.setattr(limites_service.settings, "asistente_tokens_dia_publico", 10)
    registro = repo.registrar_uso(
        Mock(), sol.clave, sol.tipo_bd, reloj["actual"], uso_modelo=True
    )
    repo.registrar_tokens(Mock(), registro, 8, 1)

    with pytest.raises(HTTPException) as exc:
        limites_service.verificar_presupuesto_tokens(Mock(), sol, 2)

    assert exc.value.status_code == 429
    assert exc.value.detail["detalle"]["tipo_limite"] == "TOKENS_DIA"


def test_presupuesto_global_tokens_activa_modo_basico(entorno_limites, monkeypatch) -> None:
    reloj, repo = entorno_limites
    sol = _visitante()
    monkeypatch.setattr(
        limites_service.settings, "asistente_presupuesto_tokens_dia_publico", 10
    )
    monkeypatch.setattr(
        limites_service.settings, "asistente_presupuesto_tokens_dia_total", 100
    )
    registro = repo.registrar_uso(
        Mock(), sol.clave, sol.tipo_bd, reloj["actual"], uso_modelo=True
    )
    repo.registrar_tokens(Mock(), registro, 6, 2)

    assert limites_service.verificar_presupuesto_tokens(Mock(), sol, 2) == "modelo"
    assert limites_service.verificar_presupuesto_tokens(Mock(), sol, 3) == "basico"



def test_cupo_refleja_presupuesto_global_tokens_agotado(entorno_limites, monkeypatch) -> None:
    reloj, repo = entorno_limites
    sol = _visitante()
    monkeypatch.setattr(
        limites_service.settings, "asistente_presupuesto_tokens_dia_publico", 5
    )
    registro = repo.registrar_uso(
        Mock(), sol.clave, sol.tipo_bd, reloj["actual"], uso_modelo=True
    )
    repo.registrar_tokens(Mock(), registro, 3, 2)

    cupo = limites_service.consultar_cupo(Mock(), sol)

    assert cupo["tokens"] == {"usados_dia": 5, "limite_dia": 15000}
    assert cupo["modo"] == "basico"



def test_presupuesto_tokens_total_activa_reglas_para_todos(entorno_limites, monkeypatch) -> None:
    reloj, repo = entorno_limites
    monkeypatch.setattr(
        limites_service.settings, "asistente_presupuesto_tokens_dia_publico", 100
    )
    monkeypatch.setattr(
        limites_service.settings, "asistente_presupuesto_tokens_dia_total", 10
    )
    registrado = _registrado(44)
    registro = repo.registrar_uso(
        Mock(), registrado.clave, registrado.tipo_bd, reloj["actual"], uso_modelo=True
    )
    repo.registrar_tokens(Mock(), registro, 6, 2)

    assert limites_service.verificar_presupuesto_tokens(
        Mock(), _visitante(), 3
    ) == "basico"
    assert limites_service.verificar_presupuesto_tokens(
        Mock(), _registrado(45), 3
    ) == "basico"
