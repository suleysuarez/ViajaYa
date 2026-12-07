"""Contrato de la pasarela simulada y validación de configuración."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.integraciones.pasarela_pagos import PasarelaSimulada, obtener_pasarela
from app.schemas.venta.pago import Pago


def test_cobro_valido_se_aprueba_con_referencia_estable() -> None:
    pasarela = PasarelaSimulada()
    primero = pasarela.cobrar(
        id_compra=1,
        monto=Decimal("38000.00"),
        metodo="PSE",
        idempotency_key="clave-1",
    )
    segundo = pasarela.cobrar(
        id_compra=1,
        monto=Decimal("38000.00"),
        metodo="PSE",
        idempotency_key="clave-1",
    )

    assert primero.estado == "APROBADO"
    assert primero.referencia == segundo.referencia
    assert primero.referencia.startswith("SIM-PAGO-")


def test_cobro_con_centavos_99_se_rechaza_como_caso_de_prueba() -> None:
    resultado = PasarelaSimulada().cobrar(
        id_compra=1,
        monto=Decimal("100.99"),
        metodo="PSE",
        idempotency_key="clave-2",
    )

    assert resultado.estado == "RECHAZADO"


def test_reembolso_valido_se_aprueba_y_consultar_reconoce_referencias() -> None:
    pasarela = PasarelaSimulada()
    reembolso = pasarela.reembolsar(
        referencia="SIM-PAGO-ABC",
        monto=Decimal("45000.00"),
        idempotency_key="cancelacion:10",
    )

    assert reembolso.estado == "APROBADO"
    assert reembolso.referencia.startswith("SIM-REEMBOLSO-")
    assert pasarela.consultar("SIM-PAGO-ABC") == "APROBADO"
    assert pasarela.consultar("DEMO-ABC") == "APROBADO"
    assert pasarela.consultar("OTRA-ABC") == "RECHAZADO"


def test_obtener_pasarela_devuelve_la_simulada() -> None:
    assert isinstance(obtener_pasarela(), PasarelaSimulada)


def test_modo_de_pasarela_invalido_falla_al_arrancar(monkeypatch) -> None:
    monkeypatch.setenv("PASARELA_MODO", "real")

    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None)

    assert "PASARELA_MODO" in str(exc.value)



def test_esquema_de_pago_acepta_nequi() -> None:
    solicitud = Pago(metodo="NEQUI")
    assert solicitud.metodo == "NEQUI"


def test_esquema_de_pago_rechaza_metodos_no_soportados() -> None:
    with pytest.raises(ValidationError):
        Pago(metodo="CRIPTO")


def test_esquema_de_pago_acepta_el_banco_pse() -> None:
    solicitud = Pago(metodo="PSE", entidad="BANCOLOMBIA")
    assert solicitud.entidad == "BANCOLOMBIA"


def test_esquema_de_pago_rechaza_bancos_no_soportados() -> None:
    with pytest.raises(ValidationError):
        Pago(metodo="PSE", entidad="BANCO_FALSO")


def test_esquema_de_pago_rechaza_tarjeta() -> None:
    with pytest.raises(ValidationError):
        Pago(metodo="TARJETA")
