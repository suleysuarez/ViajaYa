"""A3a y B5: pago único, rango de reembolso, idempotencia y total de compra.

La numeración sigue el plan del equipo (0004 correo, 0005 pagos, 0006 índices
FK). Como 0004 todavía no existe en develop, esta revisión se enlaza al head
actual; quien cree 0004 después debe encadenarla a esta revisión.
"""

from alembic import op

revision = "0005_pagos_restricciones"
down_revision = "0003_asistente_conversaciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Normaliza datos heredados y agrega las garantías estructurales de A3a."""
    # C1: una compra con pago aprobado nunca debe quedar PENDIENTE.
    op.execute(
        """UPDATE compra c SET estado = 'PAGADA'
        WHERE c.estado = 'PENDIENTE'
        AND EXISTS (
            SELECT 1 FROM pago p
            WHERE p.id_compra = c.id_compra AND p.estado = 'APROBADO'
        )"""
    )

    # A3a: conserva un solo pago aprobado por compra antes del índice único.
    # Los reembolsos de los duplicados se acumulan en el pago que se conserva.
    op.execute(
        """WITH duplicados AS (
            SELECT id_compra, MIN(id_pago) AS conservar
            FROM pago
            WHERE estado = 'APROBADO'
            GROUP BY id_compra
            HAVING COUNT(*) > 1
        ), sobrantes AS (
            SELECT p.id_compra, COALESCE(SUM(p.reembolsado), 0) AS extra
            FROM pago p
            JOIN duplicados d ON d.id_compra = p.id_compra
            WHERE p.estado = 'APROBADO' AND p.id_pago <> d.conservar
            GROUP BY p.id_compra
        )
        UPDATE pago k SET reembolsado = LEAST(k.monto, k.reembolsado + s.extra)
        FROM sobrantes s
        JOIN duplicados d ON d.id_compra = s.id_compra
        WHERE k.id_compra = s.id_compra AND k.id_pago = d.conservar"""
    )
    op.execute(
        """UPDATE pago p SET estado = 'RECHAZADO', reembolsado = 0
        WHERE p.estado = 'APROBADO'
        AND EXISTS (
            SELECT 1 FROM pago q
            WHERE q.id_compra = p.id_compra AND q.estado = 'APROBADO'
            AND q.id_pago < p.id_pago
        )"""
    )

    # Un reembolso nunca puede superar el monto cobrado.
    op.execute("UPDATE pago SET reembolsado = LEAST(reembolsado, monto) WHERE reembolsado > monto")
    op.execute(
        """ALTER TABLE pago ADD CONSTRAINT ck_pago_reembolso_rango
        CHECK (reembolsado >= 0 AND reembolsado <= monto)"""
    )
    op.execute("ALTER TABLE pago ADD COLUMN idempotency_key VARCHAR(64)")
    op.execute(
        "CREATE UNIQUE INDEX uq_pago_idempotencia ON pago(idempotency_key) "
        "WHERE idempotency_key IS NOT NULL"
    )

    op.execute("CREATE UNIQUE INDEX uq_pago_aprobado ON pago(id_compra) WHERE estado = 'APROBADO'")

    # compra.total debe ser siempre la suma de los tiquetes. El trigger es
    # diferido porque la reserva inserta la compra y luego sus tiquetes dentro
    # de la misma transacción.
    op.execute(
        """CREATE FUNCTION validar_total_compra() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            cid BIGINT;
            esperado NUMERIC(12,2);
            real NUMERIC(12,2);
        BEGIN
            IF TG_OP = 'DELETE' THEN
                cid := OLD.id_compra;
            ELSE
                cid := NEW.id_compra;
            END IF;

            SELECT total INTO esperado FROM compra WHERE id_compra = cid;
            IF NOT FOUND THEN
                RETURN NULL;
            END IF;

            SELECT COALESCE(SUM(valor), 0) INTO real
            FROM tiquete WHERE id_compra = cid;
            IF real <> esperado THEN
                RAISE EXCEPTION
                    'compra.total (%) no coincide con la suma de tiquetes (%)',
                    esperado, real
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$"""
    )
    op.execute(
        """CREATE CONSTRAINT TRIGGER trg_total_compra
        AFTER INSERT OR UPDATE OR DELETE ON tiquete
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION validar_total_compra()"""
    )


def downgrade() -> None:
    """Retira las garantías agregadas; las correcciones de datos no se revierten."""
    op.execute("DROP TRIGGER trg_total_compra ON tiquete")
    op.execute("DROP FUNCTION validar_total_compra()")
    op.execute("DROP INDEX uq_pago_aprobado")
    op.execute("DROP INDEX uq_pago_idempotencia")
    op.execute("ALTER TABLE pago DROP COLUMN idempotency_key")
    op.execute("ALTER TABLE pago DROP CONSTRAINT ck_pago_reembolso_rango")
