"""
Módulo: programacion.__init__
Autor: [pendiente]
Descripción: Agrupa los routers del área programacion.
Modificado por:
"""

from fastapi import APIRouter

from app.routers.programacion.buses import router as buses_router
from app.routers.programacion.conductores import router as conductores_router
from app.routers.programacion.imagenes import router as imagenes_router
from app.routers.programacion.rutas import router as rutas_router
from app.routers.programacion.viajes import router as viajes_router

router = APIRouter(prefix="/programacion", tags=["programacion"])
router.include_router(rutas_router)
router.include_router(viajes_router)
router.include_router(buses_router)
router.include_router(conductores_router)
router.include_router(imagenes_router)
