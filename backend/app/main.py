import os
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.repositories.venta.operaciones import expirar
from app.routers.acceso import router as acceso_router
from app.routers.asistente_publico import router as asistente_router
from app.routers.gestion import router as gestion_router
from app.routers.programacion import router as programacion_router
from app.routers.programacion.viajes import motor
from app.routers.venta import router as venta_router


def limpiar_reservas() -> None:
    with motor().begin() as db:
        expirar(db)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler(
        timezone="America/Bogota"
    )

    if settings.database_url:
        scheduler.add_job(
            limpiar_reservas,
            "interval",
            minutes=1,
            max_instances=1,
        )
        scheduler.start()

    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


app = FastAPI(
    title="ViajaYa API",
    version="1.0",
    lifespan=lifespan,
)

# Configuración de orígenes permitidos.

cors_env = os.getenv("CORS_ORIGINS")

origins = (
    cors_env.split(",")
    if cors_env
    else settings.clerk_authorized_parties
    or ["http://localhost:5173"]
)

allowed_origins = [
    origin.strip()
    for origin in origins
    if origin.strip() and origin.strip() != "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "PUT",
        "DELETE",
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
    ],
    expose_headers=["Retry-After"],
)


# Registro de los módulos de la aplicación.

app.include_router(gestion_router)
app.include_router(asistente_router)
app.include_router(acceso_router)
app.include_router(programacion_router)
app.include_router(venta_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.exception_handler(HTTPException)
async def error_controlado(
    request: Request,
    error: HTTPException,
) -> JSONResponse:

    codigos = {
        401: "NoAutenticado",
        403: "Prohibido",
        404: "NoEncontrado",
        410: "ReservaExpirada",
        422: "PeticionInvalida",
        429: "LimiteConsultas",
        503: "ServicioNoDisponible",
    }

    codigo = codigos.get(
        error.status_code,
        "ConflictoDeDatos",
    )

    if error.status_code == 409:
        if "Cruce de horarios" in str(error.detail):
            codigo = "CruceDeHorarios"
        elif "Silla" in str(error.detail):
            codigo = "SillaOcupada"
        elif (
            "tiquete" in str(error.detail)
            or "viaje ya salió" in str(error.detail)
        ):
            codigo = "CancelacionNoPermitida"

    return JSONResponse(
        status_code=error.status_code,
        headers=error.headers,
        content={
            "codigo": codigo,
            "mensaje": str(error.detail),
            "detalle": None,
        },
    )


@app.exception_handler(RequestValidationError)
async def error_validacion(
    request: Request,
    error: RequestValidationError,
) -> JSONResponse:

    detalles = [
        {
            "campo": list(item["loc"]),
            "mensaje": item["msg"],
        }
        for item in error.errors()
    ]

    codigo = (
        "LimitePasajeros"
        if any(
            "pasajeros" in d["campo"]
            and d["campo"][-1] == "pasajeros"
            for d in detalles
        )
        else "PeticionInvalida"
    )

    return JSONResponse(
        status_code=422,
        content={
            "codigo": codigo,
            "mensaje": "Revisa los datos enviados.",
            "detalle": detalles,
        },
    )


@app.exception_handler(IntegrityError)
async def error_integridad(
    request: Request,
    error: IntegrityError,
) -> JSONResponse:

    nombre = getattr(
        getattr(error.orig, "diag", None),
        "constraint_name",
        "",
    ) or ""

    codigo = (
        "SillaOcupada"
        if nombre in {
            "uq_tiquete_activo",
            "uq_reserva_activa",
        }
        else "ConflictoDeDatos"
    )

    return JSONResponse(
        status_code=409,
        content={
            "codigo": codigo,
            "mensaje": (
                "La operación entra en conflicto "
                "con otro registro."
            ),
            "detalle": None,
        },
    )
git add backend/app/main.py backend/requirements.txt