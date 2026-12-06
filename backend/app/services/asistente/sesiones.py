"""Sesiones independientes para el trabajo que ocurre durante el streaming.

``/asistente/chat`` responde con ``StreamingResponse``. FastAPI 0.115 cierra
las dependencias con ``yield`` antes de consumir el cuerpo transmitido, así que
la conexión del request ya no puede usarse dentro del generador. Este módulo
entrega conexiones cortas, abiertas y cerradas en el mismo contexto.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol, TypeVar

from sqlalchemy.engine import Connection

from app.core import database

T = TypeVar("T")


class FabricaSesion(Protocol):
    """Firma de una fábrica de sesiones transaccionales."""

    def __call__(self) -> AbstractContextManager[Connection]: ...


class SesionBajoDemanda:
    """Abre una conexión nueva por cada operación y la cierra al terminar.

    Se pasa a los proveedores del asistente en lugar de una ``Connection`` para
    que cada herramienta que consulta la base de datos use su propio contexto.
    """

    def __init__(self, fabrica: FabricaSesion = database.sesion) -> None:
        self._fabrica = fabrica

    def abrir(self) -> AbstractContextManager[Connection]:
        """Devuelve el contexto transaccional creado por la fabrica de sesiones."""
        return self._fabrica()


def con_sesion(
    db: Connection | SesionBajoDemanda,
    operacion: Callable[[Connection], T],
) -> T:
    """Ejecuta la operación con la conexión recibida o con una sesión efímera."""
    if isinstance(db, SesionBajoDemanda):
        with db.abrir() as conexion:
            return operacion(conexion)
    return operacion(db)
