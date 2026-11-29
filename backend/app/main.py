"""
Módulo: main
Autor: [pendiente]
Descripción: Punto de entrada de la API ViajaYa.
Modificado por:
"""
import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.acceso import router as acceso_router
from app.routers.programacion import router as programacion_router
from app.routers.venta import router as venta_router

from app.repositories.venta.operaciones import expirar
from app.routers.programacion.viajes import motor
from app.core.config import settings

def limpiar_reservas() -> None:
    with motor().begin() as db:
        expirar(db)

async def limpieza_periodica() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            await asyncio.to_thread(limpiar_reservas)
        except Exception:
            logging.getLogger(__name__).exception("No se completó la limpieza de reservas")

@asynccontextmanager
async def lifespan(app: FastAPI):
    tarea = asyncio.create_task(limpieza_periodica()) if settings.database_url else None
    try:
        yield
    finally:
        if tarea:
            tarea.cancel()
            with suppress(asyncio.CancelledError):
                await tarea

app = FastAPI(title="ViajaYa API", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip() and s.strip() != "*"],
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Retry-After"],
)
from app.routers.asistente_publico import router as asistente_router

from app.routers.gestion import router as gestion_router

app.include_router(gestion_router)
app.include_router(asistente_router)
app.include_router(acceso_router)
app.include_router(programacion_router)
app.include_router(venta_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
