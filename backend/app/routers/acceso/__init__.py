
"""Agrupa las rutas del área de acceso."""

from fastapi import APIRouter

from app.routers.acceso.usuarios import router as usuarios_router

router = APIRouter(prefix="/acceso", tags=["acceso"])
router.include_router(usuarios_router)