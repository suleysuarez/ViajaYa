from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.security import get_current_user, require_admin

router = APIRouter(prefix="/auth")


@router.get("/me")
def obtener_usuario(
    user: Annotated[dict, Depends(get_current_user)]
):
    return user


@router.get("/admin")
def verificar_admin(
    user: Annotated[dict, Depends(require_admin)]
):
    return {
        "mensaje": "Acceso de administrador autorizado",
        "usuario": user
    }