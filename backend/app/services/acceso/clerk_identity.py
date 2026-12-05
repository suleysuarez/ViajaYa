
"""Verificacion del correo principal mediante la API de Clerk."""

from urllib.parse import quote

import httpx
from fastapi import HTTPException

from app.core.config import settings


def verificar_correo_principal(sub: str, correo: str) -> None:
    """Exige que el correo principal de Clerk coincida y este verificado."""

    clave = settings.clerk_secret_key.strip()

    if not clave:
        raise HTTPException(
            503,
            "La verificacion de identidad no esta configurada.",
        )

    url = f"https://api.clerk.com/v1/users/{quote(sub, safe='')}"

    try:
        respuesta = httpx.get(
            url,
            headers={
                "Authorization": f"Bearer {clave}",
                "Accept": "application/json",
            },
            timeout=5.0,
            follow_redirects=False,
        )

        if respuesta.status_code == 404:
            raise HTTPException(
                401,
                "Identidad de Clerk no valida.",
            )

        respuesta.raise_for_status()
        usuario = respuesta.json()

    except (httpx.HTTPError, ValueError):
        raise HTTPException(
            503,
            "No se pudo verificar la identidad con Clerk.",
        ) from None

    if not isinstance(usuario, dict):
        raise HTTPException(
            503,
            "Respuesta de identidad no valida.",
        )

    if usuario.get("id") != sub:
        raise HTTPException(
            401,
            "Identidad de Clerk no valida.",
        )

    correo_principal_id = usuario.get("primary_email_address_id")
    direcciones = usuario.get("email_addresses")

    if not isinstance(direcciones, list):
        raise HTTPException(
            503,
            "Respuesta de identidad no valida.",
        )

    if isinstance(correo_principal_id, str) and correo_principal_id:
        for direccion in direcciones:
            if not isinstance(direccion, dict):
                continue

            if direccion.get("id") != correo_principal_id:
                continue

            email = direccion.get("email_address")
            verificacion = direccion.get("verification")

            if (
                isinstance(email, str)
                and email.strip().lower() == correo.strip().lower()
                and isinstance(verificacion, dict)
                and verificacion.get("status") == "verified"
            ):
                return

            break

    raise HTTPException(
        403,
        "Se requiere un correo principal verificado.",
    )
