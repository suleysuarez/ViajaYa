"""Acceso a persistencia de Usuario."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

CAMPOS = (
    "id_usuario, clerk_user_id, nombre, apellido, tipo_documento, "
    "num_documento, correo, telefono, rol, fecha_registro, puntos_acumulados"
)


def obtener_por_clerk(db: Connection, clerk_user_id: str) -> dict | None:
    """Busca un usuario por su identidad de Clerk o devuelve None."""
    fila = (
        db.execute(
            text(f"SELECT {CAMPOS} FROM usuario WHERE clerk_user_id=:sub"),
            {"sub": clerk_user_id},
        )
        .mappings()
        .first()
    )
    return dict(fila) if fila is not None else None


def obtener_por_correo(db: Connection, correo: str) -> dict | None:
    """Busca un usuario por correo sin distinguir mayúsculas."""

    fila = (
        db.execute(
            text(f"SELECT {CAMPOS} FROM usuario WHERE lower(trim(correo)) = lower(trim(:correo))"),
            {"correo": correo.strip()},
        )
        .mappings()
        .first()
    )

    return dict(fila) if fila is not None else None


def crear_desde_clerk(
    db: Connection,
    clerk_user_id: str,
    correo: str,
    nombre: str,
    apellido: str,
) -> None:
    """Inserta un usuario con correo normalizado y fecha local. Ignora conflictos por
    un identificador Clerk ya registrado.
    """
    db.execute(
        text("""
            INSERT INTO usuario(
                clerk_user_id,
                correo,
                nombre,
                apellido,
                fecha_registro
            )
            VALUES (
                :sub,
                :correo,
                :nombre,
                :apellido,
                timezone('America/Bogota', now())
            )
            ON CONFLICT (clerk_user_id)
            DO NOTHING
        """),
        {
            "sub": clerk_user_id,
            "correo": correo.strip().lower(),
            "nombre": nombre,
            "apellido": apellido,
        },
    )


def actualizar_perfil(db: Connection, id_usuario: int, cambios: dict) -> dict:
    """Actualiza los campos recibidos y devuelve el registro resultante."""
    columnas = ", ".join(f"{columna}=:{columna}" for columna in cambios)
    return dict(
        db.execute(
            text(f"UPDATE usuario SET {columnas} WHERE id_usuario=:id RETURNING {CAMPOS}"),
            {**cambios, "id": id_usuario},
        )
        .mappings()
        .one()
    )
