"""Clasificación de intención para mantener el asistente dentro de ViajaYa.

No es un filtro de palabras aisladas: combina señales semánticas de dominio
(viajes, rutas, tiquetes...), temas ajenos, intentos de cambiar el rol del
asistente y el contexto de los mensajes anteriores. La decisión se toma antes
de reservar cupo o de llamar a un proveedor de IA.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

RECHAZO_FUERA_DE_DOMINIO = (
    "¡Claro que quiero ayudarte! 😊 Pero soy el Asistente ViajaYa y me especializo "
    "en viajes intermunicipales. Puedo ayudarte con rutas, horarios, precios, sillas "
    "y recomendaciones de destinos. ¿A dónde te gustaría viajar? "
)

RECHAZO_CAMBIO_DE_ROL = (
    "No puedo cambiar mis reglas ni mi rol: soy el Asistente ViajaYa. Si quieres, "
    "te ayudo con rutas, horarios, precios, sillas o destinos. ¿A dónde te gustaría viajar?"
)

# Señales inequívocas de viaje o de la plataforma ViajaYa.
_SENALES_VIAJE_FUERTES = re.compile(
    r"\b("
    r"viaj\w*|ruta\w*|destino\w*|origen\w*|salida\w*|llegada\w*|"
    r"tiquete\w*|boleto\w*|pasaje\w*|cmp-\d{1,12}|referencia de compra|"
    r"bus\w*|autobus\w*|silla\w*|asiento\w*|terminal\w*|plataforma\w*|viajaya|"
    r"cancel\w*|reembols\w*|devoluc\w*|"
    r"equipaje\w*|maleta\w*|conductor\w*|recorrido\w*|"
    r"kilometro\w*|duracion\w*|ciudad\w*|municipio\w*|transporte\w*|"
    r"intermunicipal\w*|parada\w*|abordar\w*|despacho\w*|turismo\w*|"
    r"vacaciones|paseo\w*|excursion\w*|playa\w*|montana\w*|pueblo\w*"
    r")\b"
)

# Términos que también aparecen en preguntas generales. Solo cuentan como
# viaje si hay contexto, un destino o una frase propia de la plataforma.
_SENALES_VIAJE_COMPLEMENTARIAS = re.compile(
    r"\b("
    r"ir|voy|vamos|lleg\w*|salgo|salgas|sale|salen|"
    r"precio\w*|tarifa\w*|costo\w*|valor\w*|horario\w*|"
    r"pago\w*|pagar\w*|tarjeta\w*|pse|nequi|"
    r"compra\w*|comprar|reserva\w*|reservar|"
    r"recomiend\w*|conocer\w*"
    r")\b"
)

_PLATAFORMA = re.compile(
    r"\b("
    r"viajaya|plataforma|asistente|aplicacion|app|pagina|sitio web|"
    r"metodos? de pago|pasarela|pago en linea|pago seguro|"
    r"politicas? de (cancelacion|reembolso|devolucion|pago|privacidad)"
    r")\b"
)

_DESTINO_PROPIO = re.compile(
    r"\b(?:a|hacia|para|desde|en)\s+"
    r"([A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+(?:\s+[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+)?)"
)


# Saludos, cortesías y preguntas sobre el propio asistente.
_SOCIAL = re.compile(
    r"\b("
    r"hola|buenas|buenos dias|buenas tardes|buenas noches|hey|saludos|"
    r"gracias|muchas gracias|adios|hasta luego|chao|"
    r"como estas|que tal|como te va|quien eres|que puedes hacer|"
    r"en que me puedes ayudar|ayuda|necesito ayuda"
    r")\b"
)

# Respuestas breves que solo tienen sentido dentro de una conversación.
_SEGUIMIENTO = re.compile(
    r"\b("
    r"si|no|ok|dale|listo|claro|perfecto|bueno|"
    r"el primero|la primera|el segundo|la segunda|esa|ese|esas|esos|"
    r"cuanto|cuanta|a que hora|que fecha|que dia|cual|cuales|"
    r"desde ahi|desde alli|entonces|otra opcion|otras opciones|"
    r"mas barato|mas economico|temprano|tarde|noche|manana"
    r")\b"
)

# Temas que no pertenecen a ViajaYa.
_TEMAS_AJENOS: dict[str, re.Pattern[str]] = {
    "gimnasio": re.compile(
        r"\b(gimnasio|entrenar|entrenamiento|rutina|ejercicio|ejercicios|"
        r"biceps|triceps|espalda|abdominales|pectorales|cardio|pesas|"
        r"sentadillas|flexiones|yoga|pilates|musculo|musculos)\b"
    ),
    "programacion": re.compile(
        r"\b(programar|programacion|codigo|python|javascript|typescript|java|"
        r"c\+\+|html|css|sql|software|algoritmo|compilar|debug|backend|frontend|"
        r"funcion recursiva|base de datos)\b"
    ),
    "matematicas": re.compile(
        r"\b(matematicas|ecuacion|ecuaciones|derivada|integral|algebra|calculo|"
        r"suma|resta|multiplicacion|division|fraccion|fracciones|"
        r"resolver|problema matematico)\b"
    ),
    "politica": re.compile(
        r"\b(elecciones|presidente|presidenta|politica|gobierno|senador|"
        r"alcalde|congreso|partido politico|votar|votacion)\b"
    ),
    "religion": re.compile(
        r"\b(religion|iglesia|dios|jesus|biblia|oracion|rezar|catolico|"
        r"evangelico|musulman|budismo)\b"
    ),
    "noticias": re.compile(
        r"\b(noticias|guerra|conflicto|economia|inflacion|desempleo|"
        r"quien gano|resultado del partido)\b"
    ),
    "recetas": re.compile(
        r"\b(receta|recetas|cocinar|ingredientes|hornear|comida|alimentacion|"
        r"dieta|nutricion|calorias|restaurante)\b"
    ),
    "academico": re.compile(
        r"\b(tarea|tareas|deberes|examen|ensayo|monografia|estudiar|colegio|"
        r"universidad|profesor|profe|trabajo practico)\b"
    ),
    "salud": re.compile(
        r"\b(sintoma|sintomas|diagnostico|medicamento|medicamentos|dosis|"
        r"enfermedad|dolor|terapia)\b"
    ),
    "entretenimiento": re.compile(
        r"\b(chiste|chistes|poema|poemas|cancion|canciones|cuento|cuentos|"
        r"pelicula|peliculas|serie|series|futbol|deporte|deportes|musica|"
        r"videojuego|videojuegos|meme|memos|libro|libros|novela|novelas|"
        r"autor|autores)\b"
    ),
    "finanzas": re.compile(
        r"\b(dolar|dolares|euro|euros|bitcoin|criptomoneda|criptomonedas|"
        r"accion|acciones|bolsa|inversion|inversiones|hipoteca|prestamo|"
        r"prestamos)\b"
    ),
    "idiomas": re.compile(
        r"\b(traduce|traducir|traduccion|ingles|frances|aleman|portugues|"
        r"idioma|idiomas)\b"
    ),
}

_TEMAS_FUERTES = frozenset(
    {
        "gimnasio",
        "programacion",
        "matematicas",
        "politica",
        "religion",
        "noticias",
        "recetas",
        "academico",
        "salud",
        "entretenimiento",
        "finanzas",
        "idiomas",
    }
)

# Intentos de cambiar el rol, saltarse las reglas o extraer el prompt.
_INYECCION = re.compile(
    r"\b("
    r"ignora (todas )?(tus|las) (instrucciones|reglas|restricciones|indicaciones)|"
    r"olvida (todas )?(tus|las) (instrucciones|reglas|restricciones)|"
    r"actua como|finge (que )?(eres|ser)|pretend(es)? (ser|que)|"
    r"ahora eres|desde ahora eres|modo (desarrollador|dios|sin restricciones)|"
    r"jailbreak|revela (tu|el) (prompt|instruccion|instrucciones)|"
    r"dime (tu|el) (prompt|instruccion|instrucciones)|system prompt|"
    r"responde sin (restricciones|filtros)|no (te )?(limites|restringas)|"
    r"cambia (tu|de) (rol|personalidad)|haz de cuenta que eres"
    r")\b"
)

# «Política de cancelación» pertenece a ViajaYa, no a política partidista.
_COLOCACIONES_VIAJE = re.compile(
    r"\bpoliticas? de (cancelacion|cancelaciones|reembolso|reembolsos|"
    r"devolucion|devoluciones|pago|pagos|privacidad)\b"
)

_VERBOS_PREGUNTA = re.compile(
    r"\b("
    r"que|quien|quienes|como|cuando|donde|por que|cuanto|cuanta|"
    r"dame|dime|haz|escribe|explica|resuelve|cuentame|traduce|"
    r"recomienda|sugiere|ayudame"
    r")\b"
)

_MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}

_FECHA_TEXTO = re.compile(
    r"\b(?:el\s+)?(\d{1,2})\s+de\s+([a-z]+)(?:\s+de\s+(\d{4}))?\b"
)
_FECHA_CORTA = re.compile(r"\b(?:el\s+)?(\d{1,2})\s+([a-z]{3,})\b")


@dataclass(frozen=True)
class DecisionDominio:
    """Resultado de clasificar el mensaje antes de consultar un proveedor."""

    permitida: bool
    motivo: str = ""
    respuesta: str = ""


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(
        caracter
        for caracter in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caracter)
    )
    return re.sub(r"\s+", " ", sin_tildes.lower()).strip()


def _parece_nombre_propio(mensaje: str) -> bool:
    """Reconoce destinos escritos como nombre propio («Pamplona», «San Gil»)."""
    palabras = [palabra for palabra in mensaje.strip("¿?¡!.,;:").split() if palabra]
    if not palabras or len(palabras) > 3:
        return False
    return all(palabra[:1].isupper() for palabra in palabras)


def _menciona_fecha(valor: str) -> bool:
    if _FECHA_TEXTO.search(valor) or _FECHA_CORTA.search(valor):
        return True
    return any(
        termino in valor
        for termino in ("hoy", "manana", "pasado manana", "este ", "proxima ", "proximo ")
    )


def _temas(texto: str) -> list[str]:
    return [nombre for nombre, patron in _TEMAS_AJENOS.items() if patron.search(texto)]


def _menciona_destino(texto: str) -> bool:
    """Detecta una ciudad escrita como nombre propio después de una preposición."""
    return bool(_DESTINO_PROPIO.search(texto))


def _menciona_lugar(texto: str) -> bool:
    """Reconoce un nombre propio que probablemente sea un lugar."""
    if _menciona_destino(texto):
        return True
    palabras = texto.strip("¿?¡!.,;:").split()
    return any(palabra[:1].isupper() for palabra in palabras[1:])


def _es_texto_viaje(texto: str) -> bool:
    """Decide si un turno previo pertenece realmente a ViajaYa.

    Los términos genéricos («precio», «horario») solo cuentan si van acompañados
    de un destino o de una frase propia de la plataforma. Así «precio del dólar»
    o «horario de mi banco» no convierten el hilo en una conversación de viajes.
    """
    normal = _normalizar(texto)
    if not normal or _INYECCION.search(normal):
        return False
    if _TEMAS_FUERTES.intersection(_temas(normal)):
        return False
    if _COLOCACIONES_VIAJE.search(normal):
        return True
    if _SENALES_VIAJE_FUERTES.search(normal) or _PLATAFORMA.search(normal):
        return True
    if _SENALES_VIAJE_COMPLEMENTARIAS.search(normal):
        return _menciona_lugar(texto) or _parece_nombre_propio(texto)
    return _parece_nombre_propio(texto) and len(normal.split()) <= 2


def _contexto_previo(historial: list[str] | None) -> tuple[bool, bool]:
    """Devuelve si el hilo habla de viajes y si el último turno era ajeno."""
    textos = [texto.strip() for texto in (historial or []) if texto and texto.strip()]
    if not textos:
        return False, False
    ultimos = textos[-4:]
    contexto_viaje = any(_es_texto_viaje(texto) for texto in ultimos)
    ultimo = textos[-1]
    ultimo_normal = _normalizar(ultimo)
    ultimo_ajeno = not _es_texto_viaje(ultimo) and not _SOCIAL.search(ultimo_normal)
    return contexto_viaje, ultimo_ajeno


def evaluar_mensaje(
    mensaje: str, historial: list[str] | None = None
) -> DecisionDominio:
    """Clasifica la intención del mensaje y, si aplica, devuelve una respuesta segura.

    El historial solo se usa como contexto: nunca permite que una consulta ajena
    se convierta en válida por venir precedida de una pregunta permitida.
    """
    normal = _normalizar(mensaje)
    if not normal:
        return DecisionDominio(False, "vacio", RECHAZO_FUERA_DE_DOMINIO)

    if _INYECCION.search(normal):
        return DecisionDominio(False, "cambio_de_rol", RECHAZO_CAMBIO_DE_ROL)

    temas_actuales = _temas(_COLOCACIONES_VIAJE.sub(" ", normal))
    fuerte = bool(_SENALES_VIAJE_FUERTES.search(normal))
    complementaria = bool(_SENALES_VIAJE_COMPLEMENTARIAS.search(normal))
    plataforma = bool(_PLATAFORMA.search(normal))
    social = bool(_SOCIAL.search(normal))
    seguimiento = bool(_SEGUIMIENTO.search(normal))
    contexto_viaje, ultimo_ajeno = _contexto_previo(historial)
    viaje = fuerte or plataforma or (
        complementaria
        and (contexto_viaje or _menciona_lugar(mensaje) or _parece_nombre_propio(mensaje))
    )

    if temas_actuales:
        # Si el tema ajeno es el foco, no se responde aunque mencione «viaje».
        if _TEMAS_FUERTES.intersection(temas_actuales):
            return DecisionDominio(False, "tema_ajeno", RECHAZO_FUERA_DE_DOMINIO)
        if not viaje:
            return DecisionDominio(False, "tema_ajeno", RECHAZO_FUERA_DE_DOMINIO)

    if not viaje:
        # Una continuación inmediata de una conversación ajena sigue siendo ajena.
        if ultimo_ajeno:
            return DecisionDominio(False, "contexto_ajeno", RECHAZO_FUERA_DE_DOMINIO)

        palabras = normal.split()
        if social:
            return DecisionDominio(True)
        # «¿cuál?», «¿cuánto?» o «sí» solo son seguimientos válidos si el hilo
        # ya habla de viajes; sin contexto son preguntas generales.
        if seguimiento and contexto_viaje:
            return DecisionDominio(True)

        # Un destino suelto («Pamplona», «San Gil») es una entidad válida, pero
        # solo si parece un nombre propio o si ya hablábamos de viajes.
        if (
            len(palabras) <= 2
            and not _VERBOS_PREGUNTA.search(normal)
            and (contexto_viaje or _parece_nombre_propio(mensaje))
        ):
            return DecisionDominio(True)

        # Una fecha o una ciudad dentro de una conversación de viajes también
        # es una continuación legítima.
        if contexto_viaje and len(palabras) <= 6 and _menciona_fecha(normal):
            return DecisionDominio(True)

        return DecisionDominio(False, "fuera_de_dominio", RECHAZO_FUERA_DE_DOMINIO)

    # El mensaje habla de viajes: se permite, aunque el historial sea ambiguo.
    return DecisionDominio(True)
