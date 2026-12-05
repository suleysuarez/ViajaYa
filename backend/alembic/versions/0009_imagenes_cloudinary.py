"""Agrega referencias de imágenes Cloudinary a rutas y buses.

Autor: [pendiente].
Tarea: Persistencia de imágenes para destinos y buses.
"""

from alembic import op

revision = "0009_imagenes_cloudinary"
down_revision = "0008_asistente_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Añade referencias opcionales a imágenes sin alterar registros existentes."""
    op.execute("ALTER TABLE ruta ADD COLUMN IF NOT EXISTS imagen_public_id VARCHAR(200)")
    op.execute("ALTER TABLE ruta ADD COLUMN IF NOT EXISTS imagen_url VARCHAR(500)")
    op.execute("ALTER TABLE bus ADD COLUMN IF NOT EXISTS imagen_public_id VARCHAR(200)")
    op.execute("ALTER TABLE bus ADD COLUMN IF NOT EXISTS imagen_url VARCHAR(500)")


def downgrade() -> None:
    """Elimina únicamente las columnas añadidas por esta migración."""
    op.execute("ALTER TABLE bus DROP COLUMN IF EXISTS imagen_url")
    op.execute("ALTER TABLE bus DROP COLUMN IF EXISTS imagen_public_id")
    op.execute("ALTER TABLE ruta DROP COLUMN IF EXISTS imagen_url")
    op.execute("ALTER TABLE ruta DROP COLUMN IF EXISTS imagen_public_id")
