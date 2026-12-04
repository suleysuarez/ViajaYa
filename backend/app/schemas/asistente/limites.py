"""
Módulo: limites
Autor: [pendiente]
Descripción: Esquemas de respuesta para cupo, consultas y monitoreo administrativo del asistente.
Modificado por:
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VentanaCupoOut(BaseModel):
    """Estado de consumo dentro de una ventana de tiempo (hora móvil o día calendario)."""

    usadas: int = Field(ge=0, description="Consultas aceptadas en la ventana actual.")
    limite: int = Field(ge=0, description="Máximo permitido en la ventana.")
    restantes: int = Field(ge=0, description="Consultas disponibles en la ventana.")
    reinicia_en_segundos: int = Field(
        ge=0,
        description="Segundos hasta recuperar cupo (0 si aún hay disponibles).",
    )


class CupoOut(BaseModel):
    """Cupo y modo vigente para el solicitante actual (visitante o registrado)."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "tipo": "VISITANTE",
                "hora": {
                    "usadas": 1,
                    "limite": 2,
                    "restantes": 1,
                    "reinicia_en_segundos": 0,
                },
                "dia": {
                    "usadas": 1,
                    "limite": 5,
                    "restantes": 4,
                    "reinicia_en_segundos": 0,
                },
                "modo": "modelo",
            }
        }
    )

    tipo: Literal["VISITANTE", "REGISTRADO"]
    hora: VentanaCupoOut
    dia: VentanaCupoOut
    modo: Literal["modelo", "basico"] = Field(
        description="Indica 'basico' cuando el presupuesto del modelo se agotó y responde reglas."
    )


class ConsultaOut(BaseModel):
    """Respuesta consolidada de POST /asistente/consultas con origen y cupo actualizado."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "conversacion_id": 12,
                "mensaje_id": 45,
                "respuesta": "Aceptamos TARJETA y PSE.",
                "origen": "reglas",
                "modo": "basico",
                "cupo": {
                    "tipo": "VISITANTE",
                    "hora": {
                        "usadas": 2,
                        "limite": 2,
                        "restantes": 0,
                        "reinicia_en_segundos": 3590,
                    },
                    "dia": {
                        "usadas": 2,
                        "limite": 5,
                        "restantes": 3,
                        "reinicia_en_segundos": 0,
                    },
                    "modo": "basico",
                },
            }
        }
    )

    conversacion_id: int | None = None
    mensaje_id: int | None = None
    respuesta: str
    origen: Literal["modelo", "reglas", "cache"]
    modo: Literal["modelo", "basico"]
    cupo: CupoOut


class UsoAdminOut(BaseModel):
    """Métricas agregadas del día para administradores sin datos personales ni huellas."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "fecha": "2026-12-04",
                "consultas_por_tipo": {"VISITANTE": 40, "REGISTRADO": 55},
                "llamadas_modelo": {"VISITANTE": 32, "REGISTRADO": 50, "TOTAL": 82},
                "presupuesto_restante": {"publico": 48, "total": 218},
                "rechazadas_por_limite": {"VISITANTE": 7, "REGISTRADO": 2, "TOTAL": 9},
            }
        }
    )

    fecha: str
    consultas_por_tipo: dict[str, int]
    llamadas_modelo: dict[str, int]
    presupuesto_restante: dict[str, int]
    rechazadas_por_limite: dict[str, int]
