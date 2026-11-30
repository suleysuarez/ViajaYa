"""
Módulo: env
Autor: [pendiente]
Descripción: Configura Alembic e importa las entidades para el autogenerate.
Modificado por:
"""

from sqlalchemy import engine_from_config, pool

from alembic import context
from app import models  # noqa: F401 — registra todas las entidades en el paquete.
from app.core.config import settings

config = context.config
if settings.database_url:
    config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
# Las clases de dominio siguen siendo placeholders sin columnas ni mapeo ORM.
# Al introducir DeclarativeBase, sustituir None por Base.metadata.
target_metadata = getattr(models, "Base", None)
target_metadata = target_metadata.metadata if target_metadata is not None else None


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url") or "postgresql+psycopg://"
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
