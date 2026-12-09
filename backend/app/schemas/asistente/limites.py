"""Esquemas de respuesta para cupo, consultas y monitoreo del asistente.

Autor: Suley.
Modificado por: Suley.
Tarea: Historial de chats y control de tokens.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class VentanaCupoOut(BaseModel):
    """Estado de consumo dentro de una ventana de tiempo."""

    usadas: int = Field(ge=0)
    limite: int = Field(ge=0)
    restantes: int = Field(ge=0)
    reinicia_en_segundos: int = Field(ge=0)


class TokensCupoOut(BaseModel):
    """Consumo diario individual de tokens."""

    usados_dia: int = Field(ge=0)
    limite_dia: int = Field(ge=0)


class CupoOut(BaseModel):
    """Cupo y modo vigente para el solicitante actual."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tipo": "VISITANTE",
                "hora": {"usadas": 1, "limite": 2, "restantes": 1, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 7, "restantes": 6, "reinicia_en_segundos": 0},
                "tokens": {"usados_dia": 1200, "limite_dia": 15000},
                "modo": "modelo",
            }
        }
    )

    tipo: Literal["VISITANTE", "REGISTRADO"]
    hora: VentanaCupoOut
    dia: VentanaCupoOut
    tokens: TokensCupoOut
    modo: Literal["modelo", "basico"]


class ConsultaOut(BaseModel):
    """Respuesta consolidada de POST /asistente/consultas."""

    conversacion_id: int | None = None
    mensaje_id: int | None = None
    respuesta: str
    origen: Literal["modelo", "reglas", "cache"]
    modo: Literal["modelo", "basico"]
    motivo_modo_basico: str | None = None
    modelo: str | None = None
    viajes_relacionados: list[dict[str, Any]] = Field(default_factory=list)
    sugerencias_seguimiento: list[str] = Field(default_factory=list)
    cupo: CupoOut
    aviso_privacidad: str = "No compartas datos personales con el asistente"


class UsoAdminOut(BaseModel):
    """Métricas agregadas sin claves, prompts ni datos personales."""

    fecha: str
    consultas_por_tipo: dict[str, int]
    llamadas_modelo: dict[str, int]
    presupuesto_restante: dict[str, int]
    rechazadas_por_limite: dict[str, int]
    tokens_consumidos: dict[str, int]
    presupuesto_tokens_restante: dict[str, int]
