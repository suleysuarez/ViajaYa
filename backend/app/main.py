"""
Módulo: main
Autor: [pendiente]
Descripción: Punto de entrada de la API ViajaYa.
Modificado por:
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.acceso import router as acceso_router
from app.routers.programacion import router as programacion_router
from app.routers.venta import router as venta_router

app = FastAPI(title="ViajaYa API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip() and s.strip() != "*"],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(acceso_router)
app.include_router(programacion_router)
app.include_router(venta_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
