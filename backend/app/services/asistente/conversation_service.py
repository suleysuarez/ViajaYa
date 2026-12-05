"""Orquestación de conversaciones, historial y cupo del asistente.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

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
        self.contexto = contexto

    def _exigir_registrado(self) -> int:
        if self.id_usuario is None:
            raise HTTPException(401, "Inicia sesión para acceder al historial.")
        return self.id_usuario

    def crear(self, titulo: str | None = None) -> dict:
        id_usuario = self._exigir_registrado()
        uso_repo.bloquear_clave(self.db, f"conv:{id_usuario}")
        if conversacion_repo.contar(self.db, id_usuario) >= settings.asistente_max_conversaciones:
            raise HTTPException(
                409,
                "Alcanzaste el límite de conversaciones. Elimina una para crear otra.",
            )
        return conversacion_repo.crear(self.db, id_usuario, (titulo or "")[:60] or None)

    def listar(self, limite: int = 20, offset: int = 0) -> list[dict]:
        return conversacion_repo.listar(self.db, self._exigir_registrado(), limite, offset)

    def obtener(self, id_conversacion: int) -> dict:
        resultado = conversacion_repo.obtener(
            self.db, id_conversacion, self._exigir_registrado()
        )
        if not resultado:
            raise HTTPException(404, "Conversación no encontrada.")
        return resultado

    def mensajes(self, id_conversacion: int) -> list[dict]:
        self.obtener(id_conversacion)
        return mensaje_repo.listar(
            self.db, id_conversacion, self._exigir_registrado(), 200
        )

    def eliminar(self, id_conversacion: int) -> None:
        self.obtener(id_conversacion)
        conversacion_repo.eliminar(
            self.db, id_conversacion, self._exigir_registrado()
        )

    def eliminar_todas(self) -> int:
        return conversacion_repo.eliminar_todas(
            self.db, self._exigir_registrado()
        )

    def preparar(self, mensaje: str, id_conversacion: int | None) -> tuple[int, list[dict]]:
        """Persiste la pregunta y devuelve solo el contexto reciente permitido."""
        id_usuario = self._exigir_registrado()
        if id_conversacion is None:
            conversacion = self.crear(mensaje[:60])
        else:
            conversacion = self.obtener(id_conversacion)
        identificado = conversacion["id_conversacion"]
        mensaje_repo.guardar(
            self.db, identificado, id_usuario, "USUARIO", mensaje
        )
        conversacion_repo.actualizar_actividad(self.db, identificado, id_usuario)
        return identificado, self.historial(identificado)

    def historial(self, id_conversacion: int) -> list[dict]:
        id_usuario = self._exigir_registrado()
        limite = (
            settings.asistente_max_historial_registrado
            if self.contexto is None
            else self.contexto
        )
        filas = mensaje_repo.listar(
            self.db, id_conversacion, id_usuario, max(1, limite)
        )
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
        tokens_entrada: int = 0,
        tokens_salida: int = 0,
        modelo: str | None = None,
        origen: str | None = None,
    ) -> dict:
        return mensaje_repo.guardar(
            self.db,
            id_conversacion,
            self._exigir_registrado(),
            "ASISTENTE",
            contenido,
            metadatos,
            tokens_entrada,
            tokens_salida,
            modelo,
            origen,
        )
