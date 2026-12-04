"""Cabeceras HTTP de seguridad para el entorno de producción."""

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import PlainTextResponse

CABECERAS_SEGURIDAD = {
    "X-Content-Type-Options": "nosniff",
    "Strict-Transport-Security": "max-age=31536000",
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}


def agregar_cabeceras(response: Response) -> Response:
    """Aplica las cabeceras de seguridad a una respuesta."""

    for nombre, valor in CABECERAS_SEGURIDAD.items():
        response.headers[nombre] = valor

    return response


async def security_headers(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Agrega cabeceras de seguridad a las respuestas HTTP."""

    response = await call_next(request)

    return agregar_cabeceras(response)


async def error_interno_seguro(
    request: Request,
    error: Exception,
) -> Response:
    """Devuelve un error interno sin exponer información sensible."""

    response = PlainTextResponse(
        "Internal Server Error",
        status_code=500,
    )

    return agregar_cabeceras(response)
