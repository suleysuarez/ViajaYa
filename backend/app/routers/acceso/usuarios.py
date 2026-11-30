"""Consulta y actualización del perfil del usuario autenticado."""

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.core.clerk import usuario
from app.routers.programacion.viajes import conexion

router = APIRouter()


class Perfil(BaseModel):
    telefono: str | None = Field(None, max_length=15)
    num_documento: str | None = Field(None, max_length=15)
    tipo_documento: Literal["CC", "TI", "CE", "PA"] | None = None


@router.get("/me")
def perfil(user: dict = Depends(usuario)) -> dict:
    return user


@router.patch("/me")
def actualizar(
    datos: Perfil, user: dict = Depends(usuario), db: Connection = Depends(conexion)
) -> dict:
    cambios = datos.model_dump(exclude_unset=True)
    if not cambios:
        return user
    columnas = ", ".join(f"{k}=:{k}" for k in cambios)
    return dict(
        db.execute(
            text(f"UPDATE usuario SET {columnas} WHERE id_usuario=:id RETURNING *"),
            {**cambios, "id": user["id_usuario"]},
        )
        .mappings()
        .one()
    )
