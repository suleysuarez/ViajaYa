"""Funciones de estadistica descriptiva para indicadores administrativos."""

from decimal import Decimal
from statistics import mean, stdev


def _round(value):
    return Decimal(str(value)).quantize(Decimal("0.01"))


def percentil(valores, p):
    """Calcula un percentil mediante interpolacion lineal.

    Recibe una proporcion entre cero y uno, ordena los valores y devuelve el resultado
    redondeado a dos decimales. Devuelve None cuando la coleccion esta vacia.
    """
    if not valores:
        return None

    ordenados = sorted(valores)
    posicion = Decimal(len(ordenados) - 1) * Decimal(str(p))

    inferior = int(posicion)
    superior = min(inferior + 1, len(ordenados) - 1)
    fraccion = posicion - inferior

    return _round(
        ordenados[inferior]
        + fraccion * (
            ordenados[superior] - ordenados[inferior]
        )
    )


def describir(valores):
    """Calcula estadisticas descriptivas e histogramas de valores numericos.

    Excluye valores nulos, calcula media, mediana, desviacion estandar muestral y
    percentiles. Marca como insuficientes las muestras menores de cinco observaciones.
    """
    datos = sorted(
        Decimal(str(v))
        for v in valores
        if v is not None
    )

    n = len(datos)

    resultado = {
        "n": n,
        "media": None,
        "mediana": None,
        "desviacion_estandar": None,
        "minimo": None,
        "maximo": None,
        "p25": None,
        "p75": None,
        "p90": None,
        "muestra_insuficiente": n < 5,
        "histograma": [],
    }

    if not datos:
        return resultado

    minimo = datos[0]
    maximo = datos[-1]

    resultado.update({
        "media": _round(mean(datos)),
        "mediana": percentil(datos, 0.5),
        "desviacion_estandar": (
            _round(stdev(datos)) if n > 1 else None
        ),
        "minimo": minimo,
        "maximo": maximo,
        "p25": percentil(datos, 0.25),
        "p75": percentil(datos, 0.75),
        "p90": percentil(datos, 0.90),
    })

    if minimo == maximo:
        resultado["histograma"] = [{
            "desde": minimo,
            "hasta": maximo,
            "cantidad": n,
        }]

        return resultado

    intervalos = min(10, max(2, int(n ** 0.5)))
    ancho = (maximo - minimo) / intervalos

    histograma = []

    for i in range(intervalos):
        desde = minimo + i * ancho
        hasta = (
            maximo if i == intervalos - 1
            else minimo + (i + 1) * ancho
        )

        cantidad = sum(
            1 for v in datos
            if desde <= v and (
                v <= hasta if i == intervalos - 1
                else v < hasta
            )
        )

        histograma.append({
            "desde": desde,
            "hasta": hasta,
            "cantidad": cantidad,
        })

    resultado["histograma"] = histograma

    return resultado
