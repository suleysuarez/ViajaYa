"""Agrega índices en claves foráneas de reserva_silla, tiquete y viaje."""

from alembic import op

revision = "0006_indices_fk"
down_revision = "0005_pagos_restricciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Crea índices B-tree para acelerar joins y filtros por clave foránea."""
    op.create_index("ix_reserva_compra", "reserva_silla", ["id_compra"], if_not_exists=True)
    op.create_index("ix_reserva_silla", "reserva_silla", ["id_silla"], if_not_exists=True)
    op.create_index("ix_tiquete_silla", "tiquete", ["id_silla"], if_not_exists=True)
    op.create_index("ix_viaje_ruta", "viaje", ["id_ruta"], if_not_exists=True)


def downgrade() -> None:
    """Elimina los índices de claves foráneas agregados en 0006."""
    op.drop_index("ix_viaje_ruta", table_name="viaje", if_exists=True)
    op.drop_index("ix_tiquete_silla", table_name="tiquete", if_exists=True)
    op.drop_index("ix_reserva_silla", table_name="reserva_silla", if_exists=True)
    op.drop_index("ix_reserva_compra", table_name="reserva_silla", if_exists=True)
