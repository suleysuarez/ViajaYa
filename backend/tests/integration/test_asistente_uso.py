"""Pruebas de integración del uso y la purga del asistente.

Autor: Suley.
Tarea: A7a / M8.
"""

from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core.tiempo import ahora
from app.repositories.asistente import uso_repo

pytestmark = pytest.mark.integration


def test_purga_elimina_uso_mayor_a_24_horas(db):
    clave = "purga:test"
    actual = ahora()

    db.execute(
        text(
            """INSERT INTO uso_asistente(
                clave, tipo, fecha_hora, uso_modelo, modelo, rechazada
            ) VALUES
                (:clave, 'REGISTRADO', :viejo, false, NULL, false),
                (:clave, 'REGISTRADO', :reciente, false, NULL, false)"""
        ),
        {
            "clave": clave,
            "viejo": actual - timedelta(hours=25),
            "reciente": actual - timedelta(hours=1),
        },
    )

    eliminados = uso_repo.limpiar_antiguos(db, actual, horas=24)

    assert eliminados >= 1
    assert (
        db.scalar(
            text("SELECT count(*) FROM uso_asistente WHERE clave=:c"),
            {"c": clave},
        )
        == 1
    )
    assert (
        db.scalar(
            text(
                "SELECT count(*) FROM uso_asistente "
                "WHERE clave=:c AND fecha_hora < :corte"
            ),
            {"c": clave, "corte": actual - timedelta(hours=24)},
        )
        == 0
    )


def test_purga_no_borra_el_historial_de_registrados(db, usuario_cliente):
    """La purga de uso no toca conversaciones ni mensajes de usuarios."""

    id_conversacion = db.scalar(
        text(
            """INSERT INTO conversacion_asistente(id_usuario, titulo)
            VALUES (:u, 'Historial conservado')
            RETURNING id_conversacion"""
        ),
        {"u": usuario_cliente},
    )
    db.execute(
        text(
            """INSERT INTO mensaje_asistente(id_conversacion, rol, contenido)
            VALUES (:c, 'USUARIO', 'hola')"""
        ),
        {"c": id_conversacion},
    )

    uso_repo.limpiar_antiguos(db, ahora(), horas=24)

    assert (
        db.scalar(
            text(
                "SELECT count(*) FROM conversacion_asistente "
                "WHERE id_conversacion=:c"
            ),
            {"c": id_conversacion},
        )
        == 1
    )
    assert (
        db.scalar(
            text(
                "SELECT count(*) FROM mensaje_asistente "
                "WHERE id_conversacion=:c"
            ),
            {"c": id_conversacion},
        )
        == 1
    )
