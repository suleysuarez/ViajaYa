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
        """Crea una conversacion para el usuario autenticado.

        El limite es solo por consultas (verificado en limites_service), nunca
        por cantidad de conversaciones guardadas. Como proteccion tecnica opcional,
        si se supera ASISTENTE_MAX_CONVERSACIONES_POR_USUARIO se borra automaticamente
        la conversacion mas antigua sin bloquear la creacion.
        """
        id_usuario = self._exigir_registrado()
        tope = settings.asistente_max_conversaciones_por_usuario
        if conversacion_repo.contar(self.db, id_usuario) >= tope:
            filas = conversacion_repo.listar(self.db, id_usuario, limite=1, offset=0)
            if filas:
                conversacion_repo.eliminar(
                    self.db, filas[0]["id_conversacion"], id_usuario
                )
        return conversacion_repo.crear(self.db, id_usuario, (titulo or "")[:60] or None)

    def listar(self, limite: int = 20, offset: int = 0) -> list[dict]:
        """Lista las conversaciones propias mediante limite y desplazamiento."""
        return conversacion_repo.listar(self.db, self._exigir_registrado(), limite, offset)

    def obtener(self, id_conversacion: int) -> dict:
        """Recupera una conversacion perteneciente al usuario autenticado.

        Genera HTTP 404 si la conversacion no existe o no le pertenece.
        """
        resultado = conversacion_repo.obtener(
            self.db, id_conversacion, self._exigir_registrado()
        )
        if not resultado:
            raise HTTPException(404, "Conversación no encontrada.")
        return resultado

    def mensajes(
        self, id_conversacion: int, limite: int = 50, antes_de: int | None = None
    ) -> list[dict]:
        """Verifica la propiedad de la conversacion y recupera mensajes paginados.

        ``antes_de`` permite cargar mensajes anteriores al identificador dado
        (scroll infinito hacia arriba).
        """
        self.obtener(id_conversacion)
        return mensaje_repo.listar(
            self.db, id_conversacion, self._exigir_registrado(), limite, antes_de
        )

    def eliminar(self, id_conversacion: int) -> None:
        """Elimina una conversacion despues de comprobar su propietario."""
        self.obtener(id_conversacion)
        conversacion_repo.eliminar(
            self.db, id_conversacion, self._exigir_registrado()
        )

    def eliminar_todas(self) -> int:
        """Elimina las conversaciones del usuario y devuelve la cantidad eliminada."""
        return conversacion_repo.eliminar_todas(
            self.db, self._exigir_registrado()
        )

    def verificar_cupo(self, clerk_sub: str, limite: int) -> None:
        """Mantiene compatibilidad con consumidores internos del servicio anterior."""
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
        """Compatibilidad del selector de proveedor basado en presupuestos de llamadas."""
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
        """Obtiene el contexto reciente en el formato utilizado por Gemini.

        Aplica el limite configurado o el contexto indicado al crear el servicio.
        """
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
        """Persiste una respuesta del asistente asociada al usuario autenticado.

        Incluye metadatos, consumo de tokens, modelo y origen cuando se proporcionan.
        """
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
