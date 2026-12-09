"""Punto de entrada FastAPI y tareas programadas de ViajaYa.

Autor: Suley.
Modificado por: Suley.
Tarea: Retención del historial del asistente.
"""

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings
from app.core.database import motor
from app.core.exceptions import error_controlado, error_integridad, error_validacion
from app.core.security_headers import error_interno_seguro, security_headers
from app.core.tiempo import ahora
from app.repositories.asistente import conversacion_repo, uso_repo
from app.repositories.venta.operaciones import expirar
from app.routers.acceso import router as acceso_router
from app.routers.asistente import router as asistente_router
from app.routers.gestion import router as gestion_router
from app.routers.programacion import router as programacion_router
from app.routers.reportes import router as reportes_router
from app.routers.venta import router as venta_router


def limpiar_reservas() -> None:
    """Expira las reservas vencidas dentro de una transaccion."""
    with motor().begin() as db:
        expirar(db)


def limpiar_uso_asistente() -> None:
    """Elimina registros de uso del asistente con más de 24 horas de antigüedad."""
    with motor().begin() as db:
        uso_repo.limpiar_antiguos(db, ahora(), horas=24)


def limpiar_conversaciones_asistente() -> None:
    """Elimina conversaciones sin actividad según la retención configurada."""
    from datetime import timedelta

    corte = ahora() - timedelta(days=settings.asistente_retencion_dias)
    with motor().begin() as db:
        conversacion_repo.limpiar_inactivas(db, corte)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida del planificador de tareas de la API.

    Con una base configurada, inicia la limpieza de reservas, registros de uso y
    conversaciones. Detiene el planificador al finalizar la aplicacion.
    """
    scheduler = BackgroundScheduler(timezone="America/Bogota")

    if not settings.gemini_api_key and not settings.groq_api_key:
        logging.getLogger(__name__).warning(
            "El asistente no tiene claves de IA configuradas; responderá en modo básico."
        )

    if settings.database_url:
        scheduler.add_job(
            limpiar_reservas,
            "interval",
            minutes=1,
            max_instances=1,
        )
        scheduler.add_job(
            limpiar_uso_asistente,
            "cron",
            hour=3,
            minute=0,
            max_instances=1,
        )
        scheduler.add_job(
            limpiar_conversaciones_asistente,
            "cron",
            hour=3,
            minute=15,
            max_instances=1,
        )
        scheduler.start()

    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


class ViajaYaApp(FastAPI):
    """FastAPI con CORS y cabeceras de seguridad aplicados globalmente."""

    def build_middleware_stack(self) -> ASGIApp:
        application = super().build_middleware_stack()

        # CORS procesa OPTIONS antes de que la solicitud llegue a rutas,
        # dependencias o autenticación.
        application = CORSMiddleware(
            app=application,
            allow_origins=settings.allowed_origins,
            # La API usa Authorization: Bearer (Clerk), no cookies cross-site.
            # No se anuncian credenciales en las respuestas CORS.
            allow_credentials=False,
            allow_methods=[
                "GET",
                "POST",
                "PUT",
                "PATCH",
                "DELETE",
                "OPTIONS",
                "HEAD",
            ],
            allow_headers=[
                "Accept",
                "Authorization",
                "Content-Type",
                "Origin",
                "X-Requested-With",
            ],
            expose_headers=["Retry-After"],
        )

        # Envuelve CORS para que también las respuestas OPTIONS rechazadas
        # conserven las cabeceras de seguridad en producción.
        if settings.is_production:
            application = BaseHTTPMiddleware(
                app=application,
                dispatch=security_headers,
            )

        return application


app = ViajaYaApp(
    title="ViajaYa API",
    version="1.0",
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)


# Registro de los módulos de la aplicación.

app.include_router(gestion_router)
app.include_router(reportes_router)
app.include_router(asistente_router)
app.include_router(acceso_router)
app.include_router(programacion_router)
app.include_router(venta_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Informa que el proceso HTTP responde sin consultar la base de datos."""
    return {"status": "ok"}


app.add_exception_handler(HTTPException, error_controlado)
app.add_exception_handler(RequestValidationError, error_validacion)
app.add_exception_handler(IntegrityError, error_integridad)


if settings.is_production:
    app.add_exception_handler(Exception, error_interno_seguro)
