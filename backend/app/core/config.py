"""Configuración central de ViajaYa y límites del asistente.

Autor: Suley.
Modificado por: Suley.
Tarea: Historial de chats y control de tokens.
"""

from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ORIGENES_CORS_PREDETERMINADOS = (
    "https://viaja-ya-ten.vercel.app",
    "http://localhost:5173",
)

PARTES_AUTORIZADAS_CLERK_PREDETERMINADAS = [
    "https://viaja-ya-ten.vercel.app",
    "http://localhost:5173",
]


class Settings(BaseSettings):
    """Configuracion de la aplicacion obtenida de variables de entorno.

    Centraliza la base de datos, autenticacion, servicios externos,
    reservas, pagos simulados y limites del asistente.
    """
    app_env: Literal["development", "production"] = "development"

    database_url: str | None = None

    clerk_issuer: str = ""
    clerk_jwks_url: str = ""
    clerk_authorized_parties: list[str] = Field(
        default_factory=lambda: PARTES_AUTORIZADAS_CLERK_PREDETERMINADAS.copy()
    )
    clerk_audience: str = ""
    clerk_require_email_verified: bool = False
    clerk_secret_key: str = ""
    cors_origins: str | None = None

    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_carpeta: str = "ViajaYa"
    cloudinary_modo_carpetas: Literal["dinamico", "fijo"] = "dinamico"
    cloudinary_max_bytes: int = Field(default=2097152, ge=1)

    reserva_minutos: int = 10
    max_compras_pendientes_usuario: int = Field(default=2, ge=1)
    max_sillas_reservadas_usuario: int = Field(default=5, ge=1)
    pasarela_modo: str = "simulado"
    puntos_por_pesos: int = 1000

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_seconds: float = 20.0
    groq_api_key: str | None = None
    groq_timeout_seconds: float = 20.0
    # Plazo total de una consulta: garantiza que /asistente/consultas y
    # /asistente/chat terminen incluso si un proveedor deja de responder.
    asistente_plazo_total_segundos: float = Field(default=25.0, gt=0)
    # Tiempo máximo por intento de proveedor antes de pasar al siguiente.
    asistente_timeout_segundos: float = Field(default=9.0, gt=0)
    asistente_contexto_mensajes: int = 10
    asistente_limite_registrado: int = 30
    asistente_limite_hora_publico: int = Field(default=2, ge=0)
    asistente_limite_dia_publico: int = Field(default=7, ge=0)
    asistente_limite_hora_registrado: int = Field(default=10, ge=0)
    asistente_limite_dia_registrado: int = Field(default=20, ge=0)
    asistente_max_conversaciones: int = Field(default=20, ge=1)
    asistente_presupuesto_diario_publico: int = Field(default=80, ge=0)
    asistente_presupuesto_diario_total: int = Field(default=300, ge=0)
    asistente_max_caracteres_mensaje_publico: int = Field(default=300, ge=1)
    asistente_max_caracteres_mensaje_registrado: int = Field(default=500, ge=1)
    asistente_max_tokens_salida_publico: int = Field(default=400, ge=1)
    asistente_max_tokens_salida_registrado: int = Field(default=600, ge=1)
    asistente_max_historial_publico: int = Field(default=3, ge=0)
    asistente_max_historial_registrado: int = Field(default=6, ge=0)
    asistente_max_tokens_entrada_publico: int = Field(default=2500, ge=1)
    asistente_max_tokens_entrada_registrado: int = Field(default=4000, ge=1)
    asistente_tokens_dia_publico: int = Field(default=15000, ge=0)
    asistente_tokens_dia_registrado: int = Field(default=100000, ge=0)
    asistente_presupuesto_tokens_dia_publico: int = Field(default=300000, ge=0)
    asistente_presupuesto_tokens_dia_total: int = Field(default=1200000, ge=0)
    asistente_retencion_dias: int = Field(default=30, ge=1)
    asistente_sal_huella: str = ""
    asistente_confiar_proxy: bool = False

    # Tope tecnico (soft limit) de conversaciones por usuario: nunca bloquea,
    # al superarlo se borra automaticamente la mas antigua.
    asistente_max_conversaciones_por_usuario: int = Field(default=200, ge=1)
    # Ventana de busqueda de viajes por defecto (dias) y ampliacion si no hay resultados.
    asistente_dias_busqueda: int = Field(default=30, ge=1)
    asistente_dias_busqueda_ampliada: int = Field(default=90, ge=1)
    # Tiempo minimo entre tramos para conexiones (minutos).
    asistente_tiempo_minimo_conexion_minutos: int = Field(default=30, ge=0)
    # Maximo de pasajeros por compra y por consulta de precio.
    asistente_max_pasajeros: int = Field(default=5, ge=1)

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("pasarela_modo")
    @classmethod
    def validar_pasarela_modo(cls, valor: str) -> str:
        """Esta versión solo admite la pasarela simulada."""
        if valor != "simulado":
            raise ValueError(
                "PASARELA_MODO debe ser 'simulado': esta versión no procesa pagos reales."
            )
        return valor

    @property
    def is_production(self) -> bool:
        """Indica si la aplicación se ejecuta en producción."""
        return self.app_env == "production"

    @property
    def allowed_origins(self) -> list[str]:
        """Devuelve los origenes CORS permitidos sin valores vacios ni comodines.

        Conserva los origenes oficiales y combina los valores de CORS_ORIGINS
        o, en su ausencia, los origenes autorizados de Clerk.
        """
        configurados = (
            self.cors_origins.split(",")
            if self.cors_origins
            else self.clerk_authorized_parties
        )
        valores = [*ORIGENES_CORS_PREDETERMINADOS, *configurados]
        return list(
            dict.fromkeys(
                valor.strip()
                for valor in valores
                if valor.strip() and valor.strip() != "*"
            )
        )


settings = Settings()
