"""Agrega métricas de tokens y metadatos explícitos al historial del asistente.

Autor: Suley.
Tarea: Historial de chats y control de tokens del asistente.
"""

from alembic import op

revision = "0008_asistente_tokens"
down_revision = "0007_asistente_limites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Agrega columnas de consumo sin alterar ni eliminar el historial existente."""
    op.execute(
        "ALTER TABLE uso_asistente "
        "ADD COLUMN IF NOT EXISTS tokens_entrada BIGINT NOT NULL DEFAULT 0"
    )
    op.execute(
        "ALTER TABLE uso_asistente "
        "ADD COLUMN IF NOT EXISTS tokens_salida BIGINT NOT NULL DEFAULT 0"
    )
    op.execute(
        "ALTER TABLE mensaje_asistente "
        "ADD COLUMN IF NOT EXISTS tokens_entrada BIGINT NOT NULL DEFAULT 0"
    )
    op.execute(
        "ALTER TABLE mensaje_asistente "
        "ADD COLUMN IF NOT EXISTS tokens_salida BIGINT NOT NULL DEFAULT 0"
    )
    op.execute("ALTER TABLE mensaje_asistente ADD COLUMN IF NOT EXISTS modelo VARCHAR(64)")
    op.execute("ALTER TABLE mensaje_asistente ADD COLUMN IF NOT EXISTS origen VARCHAR(16)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_uso_asistente_tokens_fecha "
        "ON uso_asistente(fecha_hora, tipo)"
    )


def downgrade() -> None:
    """Revierte exclusivamente las columnas añadidas por esta migración."""
    op.execute("DROP INDEX IF EXISTS ix_uso_asistente_tokens_fecha")
    op.execute("ALTER TABLE mensaje_asistente DROP COLUMN IF EXISTS origen")
    op.execute("ALTER TABLE mensaje_asistente DROP COLUMN IF EXISTS modelo")
    op.execute("ALTER TABLE mensaje_asistente DROP COLUMN IF EXISTS tokens_salida")
    op.execute("ALTER TABLE mensaje_asistente DROP COLUMN IF EXISTS tokens_entrada")
    op.execute("ALTER TABLE uso_asistente DROP COLUMN IF EXISTS tokens_salida")
    op.execute("ALTER TABLE uso_asistente DROP COLUMN IF EXISTS tokens_entrada")
