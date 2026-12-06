"""
Módulo: almacenamiento_imagenes
Autor: [pendiente]
Descripción: Contrato y proveedor Cloudinary para almacenar imágenes de ViajaYa.
Modificado por:
"""

from abc import ABC, abstractmethod
from typing import Any

import cloudinary
import cloudinary.api
import cloudinary.uploader
import cloudinary.utils

from app.core.config import settings


class AlmacenamientoImagenes(ABC):
    """Contrato para firmar cargas, consultar recursos y eliminarlos."""

    @abstractmethod
    def generar_firma(self, parametros: dict[str, Any]) -> str:
        """Firma los parámetros de una carga directa desde el navegador."""

    @abstractmethod
    def obtener_recurso(self, public_id: str) -> dict[str, Any]:
        """Consulta los metadatos de un recurso de imagen."""

    @abstractmethod
    def eliminar_recurso(self, public_id: str) -> None:
        """Elimina un recurso remoto por su identificador público."""


class AlmacenamientoCloudinary(AlmacenamientoImagenes):
    """Implementación del contrato mediante el SDK oficial de Cloudinary."""

    def _configurar(self) -> None:
        credenciales = (
            settings.cloudinary_cloud_name,
            settings.cloudinary_api_key,
            settings.cloudinary_api_secret,
        )
        if not all(credenciales):
            raise RuntimeError("Cloudinary no está configurado.")
        cloudinary.config(
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret,
            secure=True,
        )

    def generar_firma(self, parametros: dict[str, Any]) -> str:
        """Firma los parametros de carga con el secreto de Cloudinary."""
        self._configurar()
        return cloudinary.utils.api_sign_request(
            parametros,
            settings.cloudinary_api_secret,
        )

    def obtener_recurso(self, public_id: str) -> dict[str, Any]:
        """Consulta los metadatos de una imagen cargada en Cloudinary."""
        self._configurar()
        return cloudinary.api.resource(
            public_id,
            resource_type="image",
            type="upload",
        )

    def eliminar_recurso(self, public_id: str) -> None:
        """Solicita la eliminacion remota de una imagen e invalida su cache."""
        self._configurar()
        cloudinary.uploader.destroy(
            public_id, resource_type="image", type="upload", invalidate=True
        )


almacenamiento_imagenes: AlmacenamientoImagenes = AlmacenamientoCloudinary()
