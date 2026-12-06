"""Guarda el banco PSE elegido para mostrarlo en el comprobante.

No almacena números de cuenta, credenciales ni datos de autenticación bancaria.
"""

import sqlalchemy as sa

from alembic import op

revision = "0011_pago_entidad"
down_revision = "0010_metodo_nequi"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pago", sa.Column("entidad", sa.String(length=32), nullable=True))


def downgrade() -> None:
    op.drop_column("pago", "entidad")
