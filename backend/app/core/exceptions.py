"""
Módulo: exceptions
Autor: [pendiente]
Descripción: Manejadores globales de errores HTTP, validación e integridad.
Modificado por:
"""

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


class CorreoDuplicadoError(HTTPException):
    """El correo pertenece a otra identidad de Clerk."""

    def __init__(self):
        super().__init__(
            status_code=409,
            detail=("El correo electrónico ya está asociado a otra identidad de Clerk."),
        )


async def error_controlado(
    request: Request,
    error: HTTPException,
) -> JSONResponse:

    """Convierte excepciones HTTP en respuestas JSON de la API.

    Conserva el estado y las cabeceras HTTP, y mantiene
    el formato especial del error de correo duplicado.
    """
    codigos = {
        401: "NoAutenticado",
        403: "Prohibido",
        404: "NoEncontrado",
        410: "ReservaExpirada",
        422: "PeticionInvalida",
        429: "LimiteConsultas",
        503: "ServicioNoDisponible",
    }

    if isinstance(error, CorreoDuplicadoError):
        return JSONResponse(
            status_code=409,
            headers=error.headers,
            content={"detail": error.detail},
        )

    codigo = codigos.get(
        error.status_code,
        "ConflictoDeDatos",
    )

    if error.status_code == 409:
        if "Cruce de horarios" in str(error.detail):
            codigo = "CruceDeHorarios"
        elif "Silla" in str(error.detail):
            codigo = "SillaOcupada"
        elif "tiquete" in str(error.detail) or "viaje ya salió" in str(error.detail):
            codigo = "CancelacionNoPermitida"

    if isinstance(error.detail, dict):
        return JSONResponse(
            status_code=error.status_code,
            headers=error.headers,
            content={
                "codigo": error.detail.get("codigo", codigo),
                "mensaje": error.detail.get("mensaje", ""),
                "detalle": error.detail.get("detalle"),
            },
        )

    return JSONResponse(
        status_code=error.status_code,
        headers=error.headers,
        content={
            "codigo": codigo,
            "mensaje": str(error.detail),
            "detalle": None,
        },
    )


async def error_validacion(
    request: Request,
    error: RequestValidationError,
) -> JSONResponse:

    """Devuelve HTTP 422 con los campos y mensajes de validacion.

    Identifica de forma especifica los errores del limite de pasajeros.
    """
    detalles = [
        {
            "campo": list(item["loc"]),
            "mensaje": item["msg"],
        }
        for item in error.errors()
    ]

    codigo = (
        "LimitePasajeros"
        if any("pasajeros" in d["campo"] and d["campo"][-1] == "pasajeros" for d in detalles)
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


async def error_integridad(
    request: Request,
    error: IntegrityError,
) -> JSONResponse:

    """Traduce conflictos de integridad de PostgreSQL a HTTP 409.

    Identifica las restricciones de ocupacion de sillas sin exponer
    detalles internos de la base de datos.
    """
    nombre = (
        getattr(
            getattr(error.orig, "diag", None),
            "constraint_name",
            "",
        )
        or ""
    )

    codigo = (
        "SillaOcupada"
        if nombre
        in {
            "uq_tiquete_activo",
            "uq_reserva_activa",
        }
        else "ConflictoDeDatos"
    )

    return JSONResponse(
        status_code=409,
        content={
            "codigo": codigo,
            "mensaje": ("La operación entra en conflicto con otro registro."),
            "detalle": None,
        },
    )
