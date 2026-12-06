"""Consulta y actualización del perfil del usuario autenticado."""

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.core.database import conexion
from app.schemas.acceso.usuario import Perfil, UsuarioOut
from app.services.acceso import usuario_service

router = APIRouter()


@router.get("/me", response_model=UsuarioOut)
def perfil(user: dict = Depends(usuario)) -> dict:
    """Devuelve el perfil local del usuario autenticado."""
    return user


@router.patch("/me", response_model=UsuarioOut)
def actualizar(
    datos: Perfil, user: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> dict:
    """Actualiza los campos proporcionados del perfil del usuario autenticado."""
    return usuario_service.actualizar_perfil(db, user, datos)
