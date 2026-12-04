"""Orquestación de conversaciones, historial y cupo del asistente."""

from fastapi import HTTPException
from sqlalchemy.engine import Connection

from app.core.config import settings
from app.repositories.asistente import conversacion_repo, mensaje_repo, uso_repo


class ConversationService:
    """Toda operación usa el identificador de usuario obtenido del JWT validado."""

    def __init__(
        self, db: Connection, id_usuario: int | None, contexto: int | None = None
    ) -> None:
        self.db = db
        self.id_usuario = id_usuario
        self.contexto = contexto or settings.asistente_contexto_mensajes

    def crear(self, titulo: str | None = None) -> dict:
        if self.id_usuario is not None:
            # Serializa la creación por usuario para que dos peticiones
            # simultáneas no superen el límite de conversaciones.
            uso_repo.bloquear_clave(self.db, f"conv:{self.id_usuario}")
            if (
                conversacion_repo.contar(self.db, self.id_usuario)
                >= settings.asistente_max_conversaciones
            ):
                raise HTTPException(
                    409,
                    "Alcanzaste el límite de conversaciones. "
                    "Tu historial se conserva; elimina una conversación "
                    "para crear otra.",
                )
        return conversacion_repo.crear(self.db, self.id_usuario, titulo)

    def listar(self) -> list[dict]:
        return conversacion_repo.listar(self.db, self.id_usuario)

    def obtener(self, id_conversacion: int) -> dict:
        return conversacion_repo.obtener(self.db, id_conversacion, self.id_usuario)

    def mensajes(self, id_conversacion: int) -> list[dict]:
        self.obtener(id_conversacion)
        return mensaje_repo.listar(self.db, id_conversacion, self.id_usuario, self.contexto)

    def eliminar(self, id_conversacion: int) -> None:
        self.obtener(id_conversacion)
        conversacion_repo.eliminar(self.db, id_conversacion, self.id_usuario)

    def verificar_cupo(self, clerk_sub: str, limite: int) -> None:
        clave = "u:" + clerk_sub
        saldo = uso_repo.saldo(self.db, clave, limite)
        if not saldo["restantes"]:
            raise HTTPException(
                429,
                "Agotaste el cupo de consultas del asistente.",
                headers={"Retry-After": str(saldo["espera_segundos"])},
            )
        uso_repo.registrar(self.db, clave, "REGISTRADO")

    def resolver_origen(
        self, clerk_sub: str | None, clave_publica: str = "p:anonimo"
    ) -> str:
        """Decide si la consulta usa el modelo o cae al proveedor de reglas."""
        total_hoy = uso_repo.usadas_hoy(self.db)
        if total_hoy >= settings.asistente_presupuesto_diario_total:
            return "reglas"

        if clerk_sub is None:
            publico_hoy = uso_repo.usadas_hoy(self.db, "PUBLICO")
            if publico_hoy >= settings.asistente_presupuesto_diario_publico:
                return "reglas"
            uso_repo.registrar(self.db, clave_publica, "PUBLICO")
            return "modelo"

        self.verificar_cupo(clerk_sub, settings.asistente_limite_registrado)
        return "modelo"

    def preparar(self, mensaje: str, id_conversacion: int | None) -> tuple[int, list[dict]]:
        """Crea o valida la conversación y devuelve el historial para Gemini."""
        if id_conversacion is None:
            conversacion = self.crear(mensaje[:120])
        else:
            conversacion = self.obtener(id_conversacion)
        identificado = conversacion["id_conversacion"]
        mensaje_repo.guardar(self.db, identificado, self.id_usuario, "USUARIO", mensaje)
        conversacion_repo.actualizar_actividad(self.db, identificado, self.id_usuario)
        return identificado, self.historial(identificado)

    def historial(self, id_conversacion: int) -> list[dict]:
        filas = mensaje_repo.listar(self.db, id_conversacion, self.id_usuario, self.contexto)
        return [
            {
                "role": "user" if fila["rol"] == "USUARIO" else "model",
                "parts": [{"text": fila["contenido"]}],
            }
            for fila in filas
        ]

    def guardar_respuesta(
        self,
        id_conversacion: int,
        contenido: str,
        metadatos: dict | None = None,
    ) -> dict:
        return mensaje_repo.guardar(
            self.db,
            id_conversacion,
            self.id_usuario,
            "ASISTENTE",
            contenido,
            metadatos,
        )
