"""Declaraciones de herramientas compartidas por los proveedores del asistente."""

from google.genai import types

TOOL_NAMES = frozenset(
    {
        "get_my_trips",
        "get_upcoming_trips",
        "get_trip_details",
        "get_ticket_details",
        "get_purchase_by_reference",
        "search_routes",
        "get_cancellation_policy",
        "get_payment_methods",
        "buscar_viajes",
        "calcular_precio",
        "buscar_conexiones",
        "consultar_referencia",
    }
)

PUBLIC_TOOL_NAMES = frozenset(
    {
        "search_routes",
        "get_cancellation_policy",
        "get_payment_methods",
        "buscar_viajes",
    }
)


def _obj(**properties: types.Schema) -> types.Schema:
    # Nota: no se envía ``additional_properties``; la API de Gemini rechaza ese
    # campo con 400 INVALID_ARGUMENT ("Unknown name additional_properties").
    return types.Schema(
        type=types.Type.OBJECT,
        properties=properties,
    )


FUNCTION_DECLARATIONS = [
    types.FunctionDeclaration(
        name="get_my_trips",
        description=(
            "Lista los viajes asociados a los tiquetes del usuario autenticado. "
            "Incluye historial y viajes pasados."
        ),
        parameters=_obj(),
    ),
    types.FunctionDeclaration(
        name="get_upcoming_trips",
        description=(
            "Lista los próximos viajes activos del usuario autenticado, en orden de salida."
        ),
        parameters=_obj(
            limite=types.Schema(
                type=types.Type.INTEGER,
                description="Cantidad máxima de viajes a devolver, entre 1 y 10.",
                minimum=1,
                maximum=10,
                default=5,
            )
        ),
    ),
    types.FunctionDeclaration(
        name="get_trip_details",
        description=(
            "Obtiene horario, ruta, precio y bus de un viaje, solo si el usuario tiene "
            "un tiquete asociado a ese viaje."
        ),
        parameters=_obj(
            id_viaje=types.Schema(
                type=types.Type.INTEGER,
                description="Identificador numérico del viaje.",
            )
        ),
        # El identificador es obligatorio.
    ),
    types.FunctionDeclaration(
        name="get_ticket_details",
        description=(
            "Consulta los tiquetes propios del usuario. Si se omite el identificador, "
            "devuelve los más recientes."
        ),
        parameters=_obj(
            id_tiquete=types.Schema(
                type=types.Type.INTEGER,
                description="Identificador opcional de un tiquete propio.",
            )
        ),
    ),
    types.FunctionDeclaration(
        name="get_purchase_by_reference",
        description=(
            "Consulta una compra propia por su referencia visible CMP-000014 o REF. CMP-000014. "
            "Devuelve estado, fecha, total y origen, destino y fecha de salida de sus tiquetes. "
            "Solo funciona para el usuario autenticado y nunca consulta compras ajenas."
        ),
        parameters=_obj(
            referencia=types.Schema(
                type=types.Type.STRING,
                description="Referencia de compra, por ejemplo REF. CMP-000014.",
                max_length=40,
            )
        ),
    ),
    types.FunctionDeclaration(
        name="search_routes",
        description=(
            "Busca salidas futuras disponibles entre dos ciudades, con fecha opcional. "
            "Devuelve horarios, precios y sillas libres reales."
        ),
        parameters=_obj(
            origen=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de origen.",
                max_length=80,
            ),
            destino=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de destino.",
                max_length=80,
            ),
            fecha=types.Schema(
                type=types.Type.STRING,
                description="Fecha opcional en formato AAAA-MM-DD.",
                pattern=r"^\d{4}-\d{2}-\d{2}$",
            ),
        ),
    ),
    types.FunctionDeclaration(
        name="get_cancellation_policy",
        description=(
            "Devuelve los porcentajes de reembolso reales y las reglas de cancelación de ViajaYa."
        ),
        parameters=_obj(),
    ),
    types.FunctionDeclaration(
        name="get_payment_methods",
        description="Lista los métodos de pago disponibles en la plataforma.",
        parameters=_obj(),
    ),
    types.FunctionDeclaration(
        name="buscar_viajes",
        description=(
            "Busca salidas futuras disponibles entre origen y destino, o hacia un destino "
            "sin origen especificado. Admite ventana de fechas (fecha_desde, fecha_hasta) y "
            "limite de resultados. Si el usuario dice 'cualquier fecha', omite la fecha y "
            "busca las proximas salidas dentro de la ventana configurada."
        ),
        parameters=_obj(
            origen=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de origen (opcional).",
                max_length=80,
            ),
            destino=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de destino.",
                max_length=80,
            ),
            fecha_desde=types.Schema(
                type=types.Type.STRING,
                description="Fecha inicial opcional en formato AAAA-MM-DD.",
                pattern=r"^\d{4}-\d{2}-\d{2}$",
            ),
            fecha_hasta=types.Schema(
                type=types.Type.STRING,
                description="Fecha final opcional en formato AAAA-MM-DD.",
                pattern=r"^\d{4}-\d{2}-\d{2}$",
            ),
            limite=types.Schema(
                type=types.Type.INTEGER,
                description="Cantidad maxima de resultados, entre 1 y 50.",
                minimum=1,
                maximum=50,
                default=10,
            ),
        ),
    ),
    types.FunctionDeclaration(
        name="calcular_precio",
        description=(
            "Calcula el precio total de un viaje para un numero de pasajeros, incluyendo "
            "recargos de sillas preferenciales si se especifican. Maximo 5 pasajeros."
        ),
        parameters=_obj(
            id_viaje=types.Schema(
                type=types.Type.INTEGER,
                description="Identificador numerico del viaje.",
            ),
            pasajeros=types.Schema(
                type=types.Type.INTEGER,
                description="Cantidad de pasajeros (1 a 5).",
                minimum=1,
                maximum=5,
                default=1,
            ),
            sillas_preferenciales=types.Schema(
                type=types.Type.INTEGER,
                description="Cantidad de sillas preferenciales con recargo (0 a pasajeros).",
                minimum=0,
                maximum=5,
                default=0,
            ),
        ),
    ),
    types.FunctionDeclaration(
        name="buscar_conexiones",
        description=(
            "Busca conexiones (hasta 2 tramos) cuando no hay ruta directa entre origen y "
            "destino. Combina salidas con un tiempo minimo entre tramos configurable."
        ),
        parameters=_obj(
            origen=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de origen.",
                max_length=80,
            ),
            destino=types.Schema(
                type=types.Type.STRING,
                description="Ciudad de destino.",
                max_length=80,
            ),
            fecha_desde=types.Schema(
                type=types.Type.STRING,
                description="Fecha inicial opcional en formato AAAA-MM-DD.",
                pattern=r"^\d{4}-\d{2}-\d{2}$",
            ),
            fecha_hasta=types.Schema(
                type=types.Type.STRING,
                description="Fecha final opcional en formato AAAA-MM-DD.",
                pattern=r"^\d{4}-\d{2}-\d{2}$",
            ),
        ),
    ),
    types.FunctionDeclaration(
        name="consultar_referencia",
        description=(
            "Consulta una compra propia por su referencia visible (CMP-000014 o TIQ-xxxxxx), "
            "reconociendo 'REF.' y minusculas. Solo para usuarios registrados. Valida que la "
            "referencia pertenezca al usuario de la sesion. Devuelve datos del viaje: origen, "
            "destino, fecha y hora de salida y llegada estimada, categoria de silla, estado y "
            "porcentaje de reembolso que corresponderia hoy segun la anticipacion."
        ),
        parameters=_obj(
            referencia=types.Schema(
                type=types.Type.STRING,
                description="Referencia de compra o tiquete, por ejemplo REF. CMP-000014.",
                max_length=40,
            ),
        ),
    ),
]

# Los parámetros requeridos se fijan después para mantener las declaraciones legibles.
for _declaration, _required in zip(
    FUNCTION_DECLARATIONS,
    [
        [],
        [],
        ["id_viaje"],
        [],
        ["referencia"],
        ["origen", "destino"],
        [],
        [],
        ["destino"],           # buscar_viajes
        ["id_viaje"],          # calcular_precio
        ["origen", "destino"], # buscar_conexiones
        ["referencia"],        # consultar_referencia
    ],
    strict=True,
):
    if _required and _declaration.parameters is not None:
        _declaration.parameters.required = _required

TOOLS = [types.Tool(function_declarations=FUNCTION_DECLARATIONS)]
