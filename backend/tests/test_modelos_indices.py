"""Verifica que los modelos SQLAlchemy declaren los índices de las migraciones.

Autor: Suley.
Tarea: Índices para control de tokens del asistente.
"""

from sqlalchemy.dialects import postgresql

from app.models import Base

INDICES_ESPERADOS = {
    ("tiquete", "uq_tiquete_activo"): {
        "columnas": ["id_viaje", "id_silla"],
        "unique": True,
        "where": "estado = 'ACTIVO'",
    },
    ("reserva_silla", "uq_reserva_activa"): {
        "columnas": ["id_viaje", "id_silla"],
        "unique": True,
        "where": "estado = 'ACTIVA'",
    },
    ("uso_asistente", "ix_asistente"): {
        "columnas": ["clave", "fecha_hora"],
        "unique": False,
        "where": None,
    },
    ("uso_asistente", "ix_uso_asistente_tipo_fecha"): {
        "columnas": ["tipo", "fecha_hora"],
        "unique": False,
        "where": None,
    },
    ("uso_asistente", "ix_uso_asistente_tokens_fecha"): {
        "columnas": ["fecha_hora", "tipo"],
        "unique": False,
        "where": None,
    },
    ("viaje", "ix_viaje_fecha"): {
        "columnas": ["fecha_salida", "id_ruta"],
        "unique": False,
        "where": None,
    },
    ("ruta", "ix_ruta_busqueda"): {
        "columnas": ["origen", "destino"],
        "unique": False,
        "where": None,
    },
    ("compra", "ix_compra_usuario"): {
        "columnas": ["id_usuario"],
        "unique": False,
        "where": None,
    },
    ("tiquete", "ix_tiquete_compra"): {
        "columnas": ["id_compra"],
        "unique": False,
        "where": None,
    },
    ("pago", "ix_pago_compra"): {
        "columnas": ["id_compra"],
        "unique": False,
        "where": None,
    },
    ("pago", "uq_pago_aprobado"): {
        "columnas": ["id_compra"],
        "unique": True,
        "where": "estado = 'APROBADO'",
    },
    ("pago", "uq_pago_idempotencia"): {
        "columnas": ["idempotency_key"],
        "unique": True,
        "where": "idempotency_key IS NOT NULL",
    },
    ("reserva_silla", "ix_reserva_vence"): {
        "columnas": ["fecha_expiracion"],
        "unique": False,
        "where": "estado = 'ACTIVA'",
    },
    ("conversacion_asistente", "ix_conversacion_usuario"): {
        "columnas": ["id_usuario", "actualizado_en"],
        "unique": False,
        "where": None,
    },
    ("mensaje_asistente", "ix_mensaje_conversacion"): {
        "columnas": ["id_conversacion", "id_mensaje"],
        "unique": False,
        "where": None,
    },
    ("reserva_silla", "ix_reserva_compra"): {
        "columnas": ["id_compra"],
        "unique": False,
        "where": None,
    },
    ("reserva_silla", "ix_reserva_silla"): {
        "columnas": ["id_silla"],
        "unique": False,
        "where": None,
    },
    ("tiquete", "ix_tiquete_silla"): {
        "columnas": ["id_silla"],
        "unique": False,
        "where": None,
    },
    ("viaje", "ix_viaje_ruta"): {
        "columnas": ["id_ruta"],
        "unique": False,
        "where": None,
    },
    ("usuario", "uq_usuario_correo_normalizado"): {
        "columnas": [],
        "unique": True,
        "where": None,
        "expresiones": ["lower(TRIM(BOTH FROM correo))"],
    },
}


def test_modelos_declaran_todos_los_indices_de_migraciones() -> None:
    """Verifica los 20 índices definidos en las migraciones."""
    dialecto_pg = postgresql.dialect()

    indices_actuales = {
        (tabla.name, indice.name): indice
        for tabla in Base.metadata.tables.values()
        for indice in tabla.indexes
    }

    assert set(indices_actuales) == set(INDICES_ESPERADOS)

    for clave, esperado in INDICES_ESPERADOS.items():
        indice = indices_actuales[clave]

        assert [col.name for col in indice.columns] == esperado["columnas"]
        assert bool(indice.unique) is esperado["unique"]

        if "expresiones" in esperado:
            expresiones = [str(expr.compile(dialect=dialecto_pg)) for expr in indice.expressions]

            assert expresiones == esperado["expresiones"]

        clausula_where = indice.dialect_options["postgresql"].get("where")

        if esperado["where"] is None:
            assert clausula_where is None
        else:
            assert clausula_where is not None
            assert str(clausula_where.compile(dialect=dialecto_pg)) == esperado["where"]
