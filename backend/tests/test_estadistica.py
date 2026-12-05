from decimal import Decimal

from app.services.estadistica import describir


def test_estadistica_descriptiva():
    r = describir([10, 20, 30, 40, 50])

    assert r["n"] == 5
    assert r["media"] == Decimal("30")
    assert r["mediana"] == Decimal("30")
    assert r["minimo"] == Decimal("10")
    assert r["maximo"] == Decimal("50")
    assert r["p25"] == Decimal("20")
    assert r["p75"] == Decimal("40")
    assert r["p90"] == Decimal("46")
    assert r["desviacion_estandar"] == Decimal("15.81")
    assert r["muestra_insuficiente"] is False


def test_sin_datos():
    r = describir([])

    assert r["n"] == 0
    assert r["media"] is None
    assert r["histograma"] == []
    assert r["muestra_insuficiente"] is True


def test_muestra_insuficiente():
    r = describir([10, 20])

    assert r["n"] == 2
    assert r["muestra_insuficiente"] is True


def test_histograma_conserva_total():
    datos = list(range(100))
    r = describir(datos)

    assert sum(
        h["cantidad"] for h in r["histograma"]
    ) == len(datos)


def test_valores_iguales():
    r = describir([5, 5, 5, 5, 5])

    assert r["desviacion_estandar"] == 0
    assert r["histograma"][0]["cantidad"] == 5


def test_unico_valor():
    r = describir([10])

    assert r["media"] == 10
    assert r["desviacion_estandar"] is None


def test_ignora_nulos():
    r = describir([10, None, 20])

    assert r["n"] == 2
    assert r["media"] == 15
