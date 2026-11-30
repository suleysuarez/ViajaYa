"""Consistencia de los datos que comparten la demo de React y la carga manual."""

from scripts.seed_demo import catalogo


def test_red_completa_sin_solapamientos():
    rutas = catalogo()
    destinos = {(r["origin"], r["destination"]) for r in rutas}
    assert len(destinos) == 40
    assert len({r["origin"] for r in rutas}) == 21
    assert len({r["plate"] for r in rutas}) == len({r["driver"] for r in rutas}) == 40
    assert len({r["doc"] for r in rutas}) == 40
    for r in rutas:
        assert (r["destination"], r["origin"]) in destinos
        assert len(r["plate"]) == 6
        assert 0 < r["minutes"] < 24 * 60
        assert r["price"] > 0
