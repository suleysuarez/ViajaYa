from unittest.mock import Mock, patch

from app.services import gestion


def test_paginacion_calcula_desplazamiento():
    db = Mock()

    with patch.object(gestion.repo, "listar_paginado") as repo:
        repo.return_value = {
            "registros": [{"id_ruta": 21}],
            "total": 45,
            "estados": ["ACTIVA", "INACTIVA"],
        }

        resultado = gestion.listar_paginado(
            db, "rutas", "Pamplona", "ACTIVA", 2, 20
        )

        repo.assert_called_once_with(
            db, "rutas", "Pamplona", "ACTIVA", 20, 20
        )

        assert resultado["page"] == 2
        assert resultado["size"] == 20
        assert resultado["total"] == 45
        assert resultado["total_paginas"] == 3
        assert resultado["registros"] == [{"id_ruta": 21}]


def test_paginacion_sin_resultados():
    db = Mock()

    with patch.object(gestion.repo, "listar_paginado") as repo:
        repo.return_value = {
            "registros": [],
            "total": 0,
            "estados": [],
        }

        resultado = gestion.listar_paginado(
            db, "buses", None, None, 1, 20
        )

        assert resultado["total"] == 0
        assert resultado["total_paginas"] == 0
        assert resultado["registros"] == []


def test_busqueda_elimina_espacios_externos():
    db = Mock()

    with patch.object(gestion.repo, "listar_paginado") as repo:
        repo.return_value = {
            "registros": [],
            "total": 0,
            "estados": [],
        }

        gestion.listar_paginado(
            db, "conductores", "  Carlos  ", None, 1, 20
        )

        repo.assert_called_once_with(
            db, "conductores", "Carlos", None, 20, 0
        )
