"""Pasarela de pagos simulada de ViajaYa.

La pasarela es un actor externo simulado: el servidor decide el resultado y el
cliente nunca envía APROBADO/RECHAZADO. No se almacenan credenciales financieras.

Caso de prueba documentado: cualquier monto con centavos ``.99`` se rechaza;
el resto de montos válidos se aprueba. Así el comportamiento es determinista y
auditable.
"""

from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from typing import Protocol

from app.core.config import settings

CENTAVOS_RECHAZO = 99


@dataclass(frozen=True)
class Cobro:
    """Resultado de un cobro: estado final y referencia de la pasarela."""

    estado: str
    referencia: str


@dataclass(frozen=True)
class Reembolso:
    """Resultado de un reembolso: estado final y referencia de la pasarela."""

    estado: str
    referencia: str


class PasarelaPagos(Protocol):
    """Contrato mínimo que cumple cualquier pasarela (real o simulada)."""

    def cobrar(
        self,
        *,
        id_compra: int,
        monto: Decimal,
        metodo: str,
        idempotency_key: str,
    ) -> Cobro:
        """Define el contrato de cobro asociado a una compra."""
        ...

    def reembolsar(
        self,
        *,
        referencia: str,
        monto: Decimal,
        idempotency_key: str,
    ) -> Reembolso:
        """Define el contrato de reembolso de un cobro previo."""
        ...

    def consultar(self, referencia: str) -> str:
        """Define la consulta del estado de una referencia de pago."""
        ...


def _referencia(prefijo: str, idempotency_key: str) -> str:
    """Genera una referencia estable a partir de la clave de idempotencia."""
    digest = sha256(idempotency_key.encode("utf-8")).hexdigest()[:16].upper()
    return f"SIM-{prefijo}-{digest}"


def _centavos(monto: Decimal) -> int:
    return int((monto * 100) % 100)


class PasarelaSimulada:
    """Aprueba montos válidos y rechaza el caso de prueba con centavos .99."""

    def cobrar(
        self,
        *,
        id_compra: int,
        monto: Decimal,
        metodo: str,
        idempotency_key: str,
    ) -> Cobro:
        """Simula un cobro con una referencia derivada de la clave de idempotencia.

        Rechaza montos no positivos o terminados en 99 centavos.
        """
        referencia = _referencia("PAGO", idempotency_key)
        if monto <= 0 or _centavos(monto) == CENTAVOS_RECHAZO:
            return Cobro("RECHAZADO", referencia)
        return Cobro("APROBADO", referencia)

    def reembolsar(
        self,
        *,
        referencia: str,
        monto: Decimal,
        idempotency_key: str,
    ) -> Reembolso:
        """Simula un reembolso con una referencia estable.

        Rechaza montos negativos o solicitudes sin referencia original.
        """
        nueva_referencia = _referencia("REEMBOLSO", idempotency_key)
        if monto < 0 or not referencia:
            return Reembolso("RECHAZADO", nueva_referencia)
        return Reembolso("APROBADO", nueva_referencia)

    def consultar(self, referencia: str) -> str:
        """Las referencias emitidas por la simulación se consideran aprobadas."""
        if referencia.startswith(("SIM-", "DEMO-")):
            return "APROBADO"
        return "RECHAZADO"


def obtener_pasarela() -> PasarelaPagos:
    """Devuelve la pasarela configurada; hoy solo existe la simulada."""
    if settings.pasarela_modo != "simulado":
        raise RuntimeError(
            "PASARELA_MODO debe ser 'simulado': esta versión no procesa pagos reales."
        )
    return PasarelaSimulada()
