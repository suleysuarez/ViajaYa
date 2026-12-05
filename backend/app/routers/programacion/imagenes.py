"""
Módulo: imagenes
Autor: [pendiente]
Descripción: Endpoints administrativos para cargas directas de imágenes.
Modificado por:
"""

from fastapi import APIRouter, Depends

from app.core.clerk import administrador
from app.schemas.programacion.imagen import (
    AsociarImagenIn,
    FirmaImagenIn,
    FirmaImagenOut,
)
from app.services.programacion import imagenes_service

router = APIRouter(
    prefix="/programacion",
    tags=["imágenes"],
    dependencies=[Depends(administrador)],
)


@router.post("/imagenes/firma", response_model=FirmaImagenOut)
def firmar_carga(datos: FirmaImagenIn) -> dict:
    """Entrega una firma temporal para carga directa desde el navegador."""
    return imagenes_service.generar_firma(datos.tipo)


@router.patch("/rutas/{id}/imagen")
def asociar_imagen_ruta(id: int, datos: AsociarImagenIn) -> dict:
    """Asocia una imagen Cloudinary con una ruta/destino."""
    return imagenes_service.asociar_imagen("destino", id, datos.public_id)


@router.delete("/rutas/{id}/imagen")
def quitar_imagen_ruta(id: int) -> dict:
    """Retira la imagen asociada a una ruta/destino."""
    return imagenes_service.quitar_imagen("destino", id)


@router.patch("/buses/{id}/imagen")
def asociar_imagen_bus(id: int, datos: AsociarImagenIn) -> dict:
    """Asocia una imagen Cloudinary con un bus."""
    return imagenes_service.asociar_imagen("bus", id, datos.public_id)


@router.delete("/buses/{id}/imagen")
def quitar_imagen_bus(id: int) -> dict:
    """Retira la imagen asociada a un bus."""
    return imagenes_service.quitar_imagen("bus", id)
