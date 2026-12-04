"""
Módulo: 0007_asistente_limites
Autor: [pendiente]
Descripción: Extiende uso_asistente con trazabilidad de modelo, rechazos e índice por tipo y fecha.
Modificado por:
"""

from alembic import op

revision = "0007_asistente_limites"
down_revision = "0006_indices_fk"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Agrega columnas de uso de modelo, rechazos e índice por (tipo, fecha_hora)."""
    op.execute(
        "ALTER TABLE uso_asistente "
        "ADD COLUMN IF NOT EXISTS uso_modelo BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "ALTER TABLE uso_asistente "
        "ADD COLUMN IF NOT EXISTS modelo VARCHAR(64)"
    )
    op.execute(
        "ALTER TABLE uso_asistente "
        "ADD COLUMN IF NOT EXISTS rechazada BOOLEAN NOT NULL DEFAULT false"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_uso_asistente_tipo_fecha "
        "ON uso_asistente(tipo, fecha_hora)"
    )


def downgrade() -> None:
    """Revierte las columnas y el índice agregados para límites del asistente."""
    op.execute("DROP INDEX IF EXISTS ix_uso_asistente_tipo_fecha")
    op.execute("ALTER TABLE uso_asistente DROP COLUMN IF EXISTS rechazada")
    op.execute("ALTER TABLE uso_asistente DROP COLUMN IF EXISTS modelo")
    op.execute("ALTER TABLE uso_asistente DROP COLUMN IF EXISTS uso_modelo")
