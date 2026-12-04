"""A3b/M4: unicidad y normalización de correos electrónicos."""

from sqlalchemy import text

from alembic import op

revision = "0004_correo_unico"
down_revision = "0007_asistente_limites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Normaliza los correos y evita identidades duplicadas."""

    db = op.get_bind()

    # Evita escrituras concurrentes durante la comprobación.
    op.execute("LOCK TABLE usuario IN SHARE ROW EXCLUSIVE MODE")

    duplicados = db.execute(
        text("""
            SELECT COUNT(*)
            FROM (
                SELECT lower(trim(correo))
                FROM usuario
                GROUP BY lower(trim(correo))
                HAVING COUNT(*) > 1
            ) AS grupos
        """)
    ).scalar_one()

    if duplicados:
        raise RuntimeError(
            f"Existen {duplicados} grupos de correos duplicados. "
            "Se requiere revisión manual antes de aplicar "
            "la migración 0004."
        )

    op.execute("""
        UPDATE usuario
        SET correo = lower(trim(correo))
        WHERE correo <> lower(trim(correo))
    """)

    op.execute("""
        CREATE UNIQUE INDEX uq_usuario_correo_normalizado
        ON usuario (lower(trim(correo)))
    """)


def downgrade() -> None:
    """Retira el índice único funcional."""

    op.execute("DROP INDEX uq_usuario_correo_normalizado")
