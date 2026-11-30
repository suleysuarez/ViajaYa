from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.clerk import administrador, usuario

router = APIRouter(prefix="/auth")


@router.get("/me")
def obtener_usuario(
    user: Annotated[dict, Depends(usuario)],
):
    return {
        "clerk_id": user["clerk_user_id"],
        "rol": user["rol"],
    }


@router.get("/admin")
def verificar_admin(
    user: Annotated[dict, Depends(administrador)],
):
    return {
        "mensaje": "Acceso de administrador autorizado",
        "usuario": {
            "clerk_id": user["clerk_user_id"],
            "rol": user["rol"],
        },
    }
