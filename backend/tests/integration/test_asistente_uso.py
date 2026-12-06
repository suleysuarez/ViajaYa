"""Pruebas de integración del uso y la purga del asistente.

Autor: Suley.
Tarea: A7a / M8.
"""

from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core.tiempo import ahora
from app.repositories.asistente import conversacion_repo, uso_repo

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



def test_persiste_consumo_tokens_por_solicitante_y_tipo(db):
    clave = "tokens:test:visitante"
    actual = ahora()
    id_uso = uso_repo.registrar_uso(
        db, clave, "PUBLICO", actual, uso_modelo=True, modelo="gemini-test"
    )
    uso_repo.registrar_tokens(db, id_uso, 125, 40)

    assert uso_repo.contar_tokens_dia(
        db, actual.replace(hour=0, minute=0, second=0, microsecond=0), clave=clave
    ) == 165
    assert uso_repo.contar_tokens_dia(
        db, actual.replace(hour=0, minute=0, second=0, microsecond=0), tipo="PUBLICO"
    ) >= 165

    db.execute(text("DELETE FROM uso_asistente WHERE clave=:clave"), {"clave": clave})


def test_retencion_elimina_conversaciones_inactivas_y_mensajes(db, usuario_cliente):
    actual = ahora()
    antigua = actual - timedelta(days=31)
    id_antigua = db.scalar(
        text(
            """INSERT INTO conversacion_asistente(
                id_usuario,titulo,creado_en,actualizado_en
            ) VALUES (:u,'Antigua',:fecha,:fecha) RETURNING id_conversacion"""
        ),
        {"u": usuario_cliente, "fecha": antigua},
    )
    id_reciente = db.scalar(
        text(
            """INSERT INTO conversacion_asistente(
                id_usuario,titulo,creado_en,actualizado_en
            ) VALUES (:u,'Reciente',:fecha,:fecha) RETURNING id_conversacion"""
        ),
        {"u": usuario_cliente, "fecha": actual},
    )
    db.execute(
        text(
            """INSERT INTO mensaje_asistente(id_conversacion,rol,contenido)
            VALUES (:id,'USUARIO','mensaje antiguo')"""
        ),
        {"id": id_antigua},
    )

    eliminadas = conversacion_repo.limpiar_inactivas(
        db, actual - timedelta(days=30)
    )

    assert eliminadas >= 1
    assert db.scalar(
        text("SELECT count(*) FROM conversacion_asistente WHERE id_conversacion=:id"),
        {"id": id_antigua},
    ) == 0
    assert db.scalar(
        text("SELECT count(*) FROM mensaje_asistente WHERE id_conversacion=:id"),
        {"id": id_antigua},
    ) == 0
    assert db.scalar(
        text("SELECT count(*) FROM conversacion_asistente WHERE id_conversacion=:id"),
        {"id": id_reciente},
    ) == 1
