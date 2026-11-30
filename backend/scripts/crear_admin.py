"""Promueve a un usuario existente por correo o identificador de Clerk."""

import argparse

from sqlalchemy import text

from app.core.database import get_engine


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("identidad")
    identidad = parser.parse_args().identidad
    with get_engine().begin() as db:
        result = db.execute(
            text("""UPDATE usuario SET rol='ADMINISTRADOR'
            WHERE correo=:id OR clerk_user_id=:id RETURNING id_usuario"""),
            {"id": identidad},
        )
        if result.first() is None:
            raise SystemExit("Primero inicia sesión en ViajaYa con esa cuenta.")


if __name__ == "__main__":
    main()
