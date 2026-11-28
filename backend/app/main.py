"""
Módulo: main
Autor: [pendiente]
Descripción: Punto de entrada de la API ViajaYa.
Modificado por:
"""
from fastapi import FastAPI

from app.routers.acceso import router as acceso_router
from app.routers.programacion import router as programacion_router
from app.routers.venta import router as venta_router

app = FastAPI(title="ViajaYa API", version="0.1.0")
app.include_router(acceso_router)
app.include_router(programacion_router)
app.include_router(venta_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
