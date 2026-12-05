"""
Módulo: imagen
Autor: [pendiente]
Descripción: Esquemas de entrada y salida para imágenes de programación.
Modificado por:
"""

from typing import Literal

from pydantic import BaseModel, Field


class FirmaImagenIn(BaseModel):
    """Tipo lógico de entidad al que se asociará una imagen."""

    tipo: Literal["destino", "bus"]


class FirmaImagenOut(BaseModel):
    """Parámetros públicos para cargar una imagen directamente a Cloudinary."""

    cloud_name: str
    api_key: str
    timestamp: int
    firma: str
    carpeta: str
    parametro_carpeta: Literal["folder", "asset_folder"]
    formatos_permitidos: list[str]
    max_bytes: int


class AsociarImagenIn(BaseModel):
    """Identificador público devuelto por Cloudinary tras una carga."""

    public_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_/-]+$")
