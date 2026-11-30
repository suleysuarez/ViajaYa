"""
Módulo: venta.__init__
Autor: [pendiente]
Descripción: Agrupa los routers del área venta.
Modificado por:
"""

from fastapi import APIRouter

from app.routers.venta.compras import router as compras_router
from app.routers.venta.pagos import router as pagos_router
from app.routers.venta.tiquetes import router as tiquetes_router

router = APIRouter(prefix="/venta", tags=["venta"])
router.include_router(compras_router)
router.include_router(tiquetes_router)
router.include_router(pagos_router)
