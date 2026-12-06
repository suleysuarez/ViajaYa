"""
Módulo: imagenes_service
Autor: [pendiente]
Descripción: Reglas de firma, validación y asociación de imágenes Cloudinary.
Modificado por:
"""

import logging
import time
from typing import Any, Literal

from fastapi import HTTPException

from app.core.config import settings
from app.core.database import sesion
from app.integraciones.almacenamiento_imagenes import almacenamiento_imagenes
from app.repositories.programacion import imagenes as repo

logger = logging.getLogger(__name__)

TipoImagen = Literal["destino", "bus"]
FORMATOS_PERMITIDOS = ("jpg", "jpeg", "png", "webp")


def _configuracion_disponible() -> None:
    credenciales = (
        settings.cloudinary_cloud_name,
        settings.cloudinary_api_key,
        settings.cloudinary_api_secret,
    )
    if not all(credenciales):
        raise HTTPException(503, "El almacenamiento de imágenes no está configurado.")
    if settings.cloudinary_carpeta != "ViajaYa":
        raise HTTPException(503, "La carpeta de Cloudinary debe ser ViajaYa.")


def generar_firma(tipo: TipoImagen) -> dict[str, Any]:
    """Genera una firma temporal sin exponer el secreto del proveedor."""
    _configuracion_disponible()
    if tipo not in ("destino", "bus"):
        raise HTTPException(422, "Tipo de imagen no permitido.")
    timestamp = int(time.time())
    parametro_carpeta = (
        "asset_folder"
        if settings.cloudinary_modo_carpetas == "dinamico"
        else "folder"
    )
    parametros = {
        "timestamp": timestamp,
        parametro_carpeta: settings.cloudinary_carpeta,
        "allowed_formats": ",".join(FORMATOS_PERMITIDOS),
    }
    try:
        firma = almacenamiento_imagenes.generar_firma(parametros)
    except Exception as exc:
        logger.warning("No fue posible generar la firma de Cloudinary.")
        raise HTTPException(502, "No fue posible preparar la carga de la imagen.") from exc
    return {
        "cloud_name": settings.cloudinary_cloud_name,
        "api_key": settings.cloudinary_api_key,
        "timestamp": timestamp,
        "firma": firma,
        "carpeta": settings.cloudinary_carpeta,
        "parametro_carpeta": parametro_carpeta,
        "formatos_permitidos": list(FORMATOS_PERMITIDOS),
        "max_bytes": settings.cloudinary_max_bytes,
    }


def _pertenece_a_carpeta(recurso: dict[str, Any], public_id: str) -> bool:
    """Comprueba que el recurso está en la única carpeta permitida."""
    if settings.cloudinary_modo_carpetas == "dinamico":
        return (
            recurso.get("asset_folder") == settings.cloudinary_carpeta
            and "/" not in public_id
        )
    return (
        public_id.startswith(f"{settings.cloudinary_carpeta}/")
        and len(public_id.split("/")) == 2
    )


def _validar_recurso(recurso: dict[str, Any], public_id: str) -> tuple[str, str]:
    """Verifica propiedad de carpeta, formato y tamaño del recurso remoto."""
    if recurso.get("public_id") != public_id:
        raise HTTPException(422, "El identificador de imagen no coincide.")
    if not _pertenece_a_carpeta(recurso, public_id):
        raise HTTPException(422, "La imagen debe estar directamente en la carpeta ViajaYa.")
    formato = str(recurso.get("format", "")).lower()
    if formato not in FORMATOS_PERMITIDOS:
        raise HTTPException(422, "Formato de imagen no permitido.")
    bytes_archivo = recurso.get("bytes")
    if not isinstance(bytes_archivo, int) or bytes_archivo <= 0:
        raise HTTPException(422, "No se pudo validar el tamaño de la imagen.")
    if bytes_archivo > settings.cloudinary_max_bytes:
        raise HTTPException(422, "La imagen supera el límite de 2 MB.")
    url = recurso.get("secure_url")
    if not isinstance(url, str) or not url.startswith("https://"):
        raise HTTPException(422, "Cloudinary no devolvió una URL segura para la imagen.")
    return public_id, url


def _eliminar_sin_bloquear(public_id: str | None) -> None:
    if not public_id:
        return
    if public_id.startswith("regional_"):
        return
    try:
        almacenamiento_imagenes.eliminar_recurso(public_id)
    except Exception:
        logger.warning("No fue posible eliminar un recurso antiguo de Cloudinary.")


def asociar_imagen(tipo: TipoImagen, identificador: int, public_id: str) -> dict:
    """Valida un recurso subido y persiste la asociación antes de limpiar el anterior."""
    _configuracion_disponible()
    try:
        recurso = almacenamiento_imagenes.obtener_recurso(public_id)
    except Exception as exc:
        logger.warning("No fue posible consultar el recurso de Cloudinary.")
        raise HTTPException(502, "No fue posible verificar la imagen cargada.") from exc
    if recurso.get("public_id") != public_id or not _pertenece_a_carpeta(
        recurso, public_id
    ):
        raise HTTPException(
            422,
            "La imagen debe estar directamente en la carpeta ViajaYa.",
        )
    try:
        nuevo_public_id, url = _validar_recurso(recurso, public_id)
    except HTTPException:
        _eliminar_sin_bloquear(public_id)
        raise
    try:
        with sesion() as db:
            resultado = repo.actualizar_imagen(db, tipo, identificador, nuevo_public_id, url)
            if resultado is None:
                raise HTTPException(404, "No se encontró el registro solicitado.")
    except Exception:
        _eliminar_sin_bloquear(nuevo_public_id)
        raise
    anterior = resultado["anterior_public_id"]
    if anterior and anterior != nuevo_public_id:
        _eliminar_sin_bloquear(anterior)
    return {
        "imagen_public_id": resultado["imagen_public_id"],
        "imagen_url": resultado["imagen_url"],
    }


def quitar_imagen(tipo: TipoImagen, identificador: int) -> dict:
    """Desvincula la imagen en la base de datos y después intenta borrarla."""
    with sesion() as db:
        resultado = repo.actualizar_imagen(db, tipo, identificador, None, None)
        if resultado is None:
            raise HTTPException(404, "No se encontró el registro solicitado.")
    _eliminar_sin_bloquear(resultado["anterior_public_id"])
    return {"imagen_public_id": None, "imagen_url": None}
