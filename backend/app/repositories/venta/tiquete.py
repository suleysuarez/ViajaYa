"""Acceso a persistencia de Tiquete."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas, primero


def crear(db: Connection, args: dict) -> None:
    """Inserta un tiquete con datos del pasajero, silla, valor y clase de pasaje."""
    db.execute(
        text("""INSERT INTO tiquete(
            id_compra,id_viaje,id_silla,nombre_pasajero,
            documento_pasajero,valor,codigo,clase_pasaje,recargo_aplicado)
        VALUES(:c,:v,:id_silla,:nombre,:documento,:valor,:codigo,:clase,:recargo)"""),
        args,
    )


def listar_por_compra(db: Connection, id_compra: int) -> list[dict]:
    """Lista los tiquetes de una compra con datos de silla, ruta y salida."""
    return filas(
        db,
        """SELECT t.*,s.numero_silla,r.origen,r.destino,
        v.fecha_salida+v.hora_salida AS salida FROM tiquete t JOIN silla s USING(id_silla)
        JOIN viaje v ON v.id_viaje=t.id_viaje JOIN ruta r ON r.id_ruta=v.id_ruta
        WHERE t.id_compra=:id ORDER BY t.id_tiquete""",
        id=id_compra,
    )


def listar_por_usuario(
    db: Connection, user: int, limite: int, desplazamiento: int
) -> list[dict]:
    """Lista los tiquetes del usuario mediante paginacion descendente."""
    return filas(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u ORDER BY id_tiquete DESC LIMIT :s OFFSET :o",
        u=user,
        s=limite,
        o=desplazamiento,
    )


def obtener_de_usuario(db: Connection, user: int, id: int) -> dict:
    """Recupera un tiquete por identificador y propietario de la compra."""
    return primero(
        db,
        "SELECT t.* FROM tiquete t JOIN compra c USING(id_compra) "
        "WHERE id_usuario=:u AND id_tiquete=:id",
        u=user,
        id=id,
    )


def activar(db: Connection, id_compra: int) -> None:
    """Cambia a ACTIVO los tiquetes pendientes de una compra."""
    db.execute(
        text("UPDATE tiquete SET estado='ACTIVO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id_compra},
    )


def anular_pendientes(db: Connection, id_compra: int) -> None:
    """Cambia a ANULADO los tiquetes pendientes de una compra."""
    db.execute(
        text("UPDATE tiquete SET estado='ANULADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id_compra},
    )


def suma_activa(db: Connection, id_compra: int):
    """Suma los valores de los tiquetes activos y devuelve cero si no existen."""
    return db.scalar(
        text(
            "SELECT coalesce(sum(valor),0) FROM tiquete WHERE estado='ACTIVO' AND id_compra=:id"
        ),
        {"id": id_compra},
    )


def cambiar_estado(db: Connection, id_tiquete: int, estado: str) -> None:
    """Actualiza el estado del tiquete identificado."""
    db.execute(
        text("UPDATE tiquete SET estado=:e WHERE id_tiquete=:id"),
        {"e": estado, "id": id_tiquete},
    )


def activo_con_salida(db: Connection, id_tiquete: int, user: int) -> dict:
    """Recupera un tiquete del usuario con su fecha y hora de salida. Bloquea las
    filas de compra y tiquete para la operacion transaccional. La comprobacion del
    estado activo corresponde al servicio.
    """
    return primero(
        db,
        """SELECT t.*,v.fecha_salida+v.hora_salida AS salida FROM tiquete t
        JOIN compra c USING(id_compra) JOIN viaje v USING(id_viaje)
        WHERE t.id_tiquete=:id AND c.id_usuario=:u FOR UPDATE OF c,t""",
        id=id_tiquete,
        u=user,
    )
