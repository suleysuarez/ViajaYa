"""Conserva clase y recargo pactados para compras nuevas."""
from alembic import op
import sqlalchemy as sa

revision = "0002_clase_tiquete"
down_revision = "0001_viajaya"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Las compras anteriores conservan su valor y su clase histórica desconocida.
    op.add_column("tiquete", sa.Column("clase_pasaje", sa.String(10), nullable=True))
    op.add_column("tiquete", sa.Column("recargo_aplicado", sa.Numeric(10, 2), nullable=True))
    op.create_check_constraint("ck_tiquete_clase", "tiquete",
                               "clase_pasaje IN ('NORMAL','PREMIUM')")
    op.create_check_constraint("ck_tiquete_recargo", "tiquete", "recargo_aplicado >= 0")


def downgrade() -> None:
    op.drop_constraint("ck_tiquete_recargo", "tiquete", type_="check")
    op.drop_constraint("ck_tiquete_clase", "tiquete", type_="check")
    op.drop_column("tiquete", "recargo_aplicado")
    op.drop_column("tiquete", "clase_pasaje")
