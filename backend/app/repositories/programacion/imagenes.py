"""
Módulo: imagenes
Autor: [pendiente]
Descripción: Persistencia de asociaciones de imágenes con rutas y buses.
Modificado por:
"""

from sqlalchemy import text
from sqlalchemy.engine import Connection


_TABLAS = {
    "destino": ("ruta", "id_ruta"),
    "bus": ("bus", "id_bus"),
}


def actualizar_imagen(
    db: Connection,
    tipo: str,
    identificador: int,
    public_id: str | None,
    url: str | None,
) -> dict | None:
    """Actualiza la imagen y devuelve los valores anteriores para su limpieza."""
    if tipo not in _TABLAS:
        raise ValueError("Tipo de imagen no permitido.")
    tabla, columna_id = _TABLAS[tipo]
    anterior = db.execute(
        text(
            f"SELECT imagen_public_id, imagen_url FROM {tabla} "
            f"WHERE {columna_id}=:id FOR UPDATE"
        ),
        {"id": identificador},
    ).mappings().first()
    if anterior is None:
        return None
    actual = db.execute(
        text(
            f"UPDATE {tabla} SET imagen_public_id=:public_id, imagen_url=:url "
            f"WHERE {columna_id}=:id RETURNING imagen_public_id, imagen_url"
        ),
        {"id": identificador, "public_id": public_id, "url": url},
    ).mappings().one()
    return {
        "anterior_public_id": anterior["imagen_public_id"],
        "imagen_public_id": actual["imagen_public_id"],
        "imagen_url": actual["imagen_url"],
    }
