"""
Módulo: acceso.__init__
Autor: [pendiente]
Descripción: Agrupa los routers del área acceso.
Modificado por:
"""

from fastapi import APIRouter

from app.routers.acceso.auth import router as auth_router
from app.routers.acceso.usuarios import router as usuarios_router

router = APIRouter(prefix="/acceso", tags=["acceso"])
router.include_router(auth_router)
router.include_router(usuarios_router)
