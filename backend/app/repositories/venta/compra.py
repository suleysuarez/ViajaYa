"""Acceso a persistencia de Compra."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas, primero


def obtener(db: Connection, id: int, user: int, lock: bool = False) -> dict:
    """Consulta una compra de su propietario con bloqueo opcional FOR UPDATE."""
    return primero(
        db,
        "SELECT * FROM compra WHERE id_compra=:id AND id_usuario=:u"
        + (" FOR UPDATE" if lock else ""),
        id=id,
        u=user,
    )


def bloquear_usuario(db: Connection, user: int) -> None:
    """Serializa reservas concurrentes del mismo usuario dentro de la transacción."""
    primero(db, "SELECT id_usuario FROM usuario WHERE id_usuario=:u FOR UPDATE", u=user)


def pendientes_usuario(db: Connection, user: int, ahora=None) -> dict[str, int]:
    """Cuenta compras pendientes y sillas activas no vencidas del usuario."""
    if ahora is None:
        ahora = db.scalar(text("SELECT timezone('America/Bogota',clock_timestamp())"))
    row = (
        db.execute(
            text("""SELECT
                count(DISTINCT c.id_compra) AS compras,
                count(r.id_reserva) AS sillas
            FROM compra c
            JOIN reserva_silla r ON r.id_compra = c.id_compra
            WHERE c.id_usuario = :u
              AND c.estado = 'PENDIENTE'
              AND r.estado = 'ACTIVA'
              AND r.fecha_expiracion > :ahora"""),
            {"u": user, "ahora": ahora},
        )
        .mappings()
        .one()
    )
    return {"compras": int(row["compras"]), "sillas": int(row["sillas"])}


def ids_por_usuario(db: Connection, user: int, limite: int, desplazamiento: int) -> list[dict]:
    """Lista identificadores de compras del usuario en orden descendente y paginado."""
    return filas(
        db,
        "SELECT id_compra FROM compra WHERE id_usuario=:u "
        "ORDER BY id_compra DESC LIMIT :s OFFSET :o",
        u=user,
        s=limite,
        o=desplazamiento,
    )


def crear(db: Connection, user: int, fecha, total) -> int:
    """Inserta una compra y devuelve su identificador generado."""
    return db.scalar(
        text("""INSERT INTO compra(id_usuario,fecha_compra,total) VALUES(:u,:n,:t)
                         RETURNING id_compra"""),
        {"u": user, "n": fecha, "t": total},
    )


def cambiar_estado(
    db: Connection, id: int, estado: str, anterior: str = "PENDIENTE"
) -> None:
    """Actualiza el estado de una compra si coincide con el estado anterior."""
    db.execute(
        text("UPDATE compra SET estado=:estado WHERE id_compra=:id AND estado=:anterior"),
        {"id": id, "estado": estado, "anterior": anterior},
    )


def asignar_puntos(db: Connection, id: int, puntos: int) -> None:
    """Establece los puntos ganados asociados a una compra."""
    db.execute(
        text("UPDATE compra SET puntos_ganados=:p WHERE id_compra=:id"),
        {"p": puntos, "id": id},
    )


def sumar_puntos_usuario(db: Connection, user: int, puntos: int) -> None:
    """Incrementa los puntos acumulados del usuario."""
    db.execute(
        text("UPDATE usuario SET puntos_acumulados=puntos_acumulados+:p WHERE id_usuario=:u"),
        {"p": puntos, "u": user},
    )


def restar_puntos_usuario(db: Connection, user: int, delta: int) -> None:
    """Descuenta puntos del usuario sin permitir un saldo inferior a cero."""
    db.execute(
        text(
            "UPDATE usuario SET puntos_acumulados="
            "greatest(0,puntos_acumulados-:d) WHERE id_usuario=:u"
        ),
        {"d": delta, "u": user},
    )
