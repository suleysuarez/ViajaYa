"""Permite registrar pagos simulados mediante Nequi.

La información del celular y los datos de selección bancaria se validan en
el frontend, pero no se persisten ni se envían a la pasarela simulada.
"""

from alembic import op

revision = "0010_metodo_nequi"
down_revision = "0009_imagenes_cloudinary"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Amplía el catálogo de métodos de pago sin alterar pagos existentes."""
    op.execute("ALTER TABLE pago DROP CONSTRAINT IF EXISTS pago_metodo_check")
    op.execute("ALTER TABLE pago DROP CONSTRAINT IF EXISTS ck_pago_metodo")
    op.execute(
        """ALTER TABLE pago ADD CONSTRAINT ck_pago_metodo
        CHECK (metodo IN ('TARJETA', 'PSE', 'NEQUI'))"""
    )


def downgrade() -> None:
    """Revierte el método Nequi; requiere que no existan pagos NEQUI."""
    op.execute("ALTER TABLE pago DROP CONSTRAINT IF EXISTS ck_pago_metodo")
    op.execute(
        """ALTER TABLE pago ADD CONSTRAINT pago_metodo_check
        CHECK (metodo IN ('TARJETA', 'PSE'))"""
    )
