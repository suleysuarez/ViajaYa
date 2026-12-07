"""Acceso a persistencia de Pago."""

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.repositories.base import filas, primero


def listar_por_compra(db: Connection, id_compra: int) -> list[dict]:
    """Lista los pagos de una compra ordenados por identificador."""
    return filas(db, "SELECT * FROM pago WHERE id_compra=:id ORDER BY id_pago", id=id_compra)


def pendientes(db: Connection, id_compra: int) -> list[dict]:
    """Lista los identificadores de pagos pendientes de una compra."""
    return filas(
        db, "SELECT id_pago FROM pago WHERE id_compra=:id AND estado='PENDIENTE'", id=id_compra
    )


def pendiente(db: Connection, id_compra: int) -> dict | None:
    """Primer pago pendiente de la compra, con su referencia de pasarela."""
    rows = filas(
        db,
        "SELECT * FROM pago WHERE id_compra=:id AND estado='PENDIENTE' ORDER BY id_pago LIMIT 1",
        id=id_compra,
    )
    return rows[0] if rows else None


def por_idempotencia(db: Connection, clave: str) -> dict | None:
    """Pago ya registrado con la misma clave de idempotencia, si existe."""
    rows = filas(db, "SELECT * FROM pago WHERE idempotency_key=:k", k=clave)
    return rows[0] if rows else None


def aprobado_de_compra(db: Connection, id_compra: int) -> dict | None:
    """Pago aprobado de la compra, bloqueado para operar el reembolso."""
    rows = filas(
        db,
        "SELECT * FROM pago WHERE id_compra=:id AND estado='APROBADO' FOR UPDATE",
        id=id_compra,
    )
    return rows[0] if rows else None


def aprobado(db: Connection, id_compra: int) -> bool:
    """Indica si la compra ya tiene un pago aprobado (regla de C1)."""
    return bool(
        db.scalar(
            text("SELECT 1 FROM pago WHERE id_compra=:id AND estado='APROBADO' LIMIT 1"),
            {"id": id_compra},
        )
    )


def obtener_de_usuario(db: Connection, id_pago: int, user: int) -> dict:
    """Consulta un pago verificando la propiedad de su compra."""
    return primero(
        db,
        "SELECT p.* FROM pago p JOIN compra c USING(id_compra) WHERE id_pago=:id AND id_usuario=:u",
        id=id_pago,
        u=user,
    )


def crear(
    db: Connection,
    id_compra: int,
    metodo: str,
    monto,
    referencia: str,
    estado: str,
    idempotency_key: str,
    entidad: str | None = None,
) -> int:
    """Registra un pago con referencia, estado y clave de idempotencia. Devuelve su
    identificador y registra la hora local de Colombia.
    """
    return db.scalar(
        text("""INSERT INTO pago(
            id_compra,metodo,monto,fecha,referencia_pasarela,estado,idempotency_key,entidad)
        VALUES(:id,:metodo,:monto,timezone('America/Bogota',clock_timestamp()),
            :ref,:estado,:clave,:entidad) RETURNING id_pago"""),
        {
            "id": id_compra,
            "metodo": metodo,
            "monto": monto,
            "ref": referencia,
            "estado": estado,
            "clave": idempotency_key,
            "entidad": entidad,
        },
    )


def actualizar_estado(db: Connection, id_pago: int, estado: str) -> None:
    """Actualiza el estado del pago y su fecha con la hora local."""
    db.execute(
        text(
            "UPDATE pago SET estado=:s, "
            "fecha=timezone('America/Bogota',clock_timestamp()) WHERE id_pago=:p"
        ),
        {"s": estado, "p": id_pago},
    )


def sumar_reembolso(db: Connection, id_compra: int, monto) -> None:
    """Incrementa el importe reembolsado del pago aprobado de una compra."""
    db.execute(
        text(
            "UPDATE pago SET reembolsado=reembolsado+:m WHERE id_compra=:id AND estado='APROBADO'"
        ),
        {"m": monto, "id": id_compra},
    )


def rechazar_pendientes(db: Connection, id_compra: int) -> None:
    """Cambia a RECHAZADO los pagos pendientes de una compra."""
    db.execute(
        text("UPDATE pago SET estado='RECHAZADO' WHERE id_compra=:id AND estado='PENDIENTE'"),
        {"id": id_compra},
    )


def actualizar_entidad(db: Connection, id_pago: int, entidad: str) -> None:
    """Guarda el banco PSE elegido en un pago que ya estaba pendiente."""
    db.execute(
        text("UPDATE pago SET entidad=:entidad WHERE id_pago=:id"),
        {"entidad": entidad, "id": id_pago},
    )
