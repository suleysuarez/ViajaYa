"""Base declarativa compartida por los modelos de ViajaYa."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Metadatos de acceso, programación, venta y asistente."""
