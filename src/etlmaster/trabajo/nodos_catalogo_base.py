"""Piezas para declarar el catálogo de acciones y las unidades."""

from decimal import Decimal


def _parametro(
    clave: str,
    etiqueta: str,
    tipo: str,
    *,
    opciones: list | None = None,
    por_defecto: object = None,
    ayuda: str | None = None,
    tipos_columna: list[str] | None = None,
    opcional: bool = False,
    etiqueta_vacia: str | None = None,
) -> dict:
    """Esquema de un parámetro para el formulario de la interfaz."""
    parametro: dict = {"clave": clave, "etiqueta": etiqueta, "tipo": tipo}
    if opcional:
        parametro["opcional"] = True
    if etiqueta_vacia is not None:
        parametro["etiqueta_vacia"] = etiqueta_vacia
    if opciones is not None:
        parametro["opciones"] = opciones
    if por_defecto is not None:
        parametro["por_defecto"] = por_defecto
    if ayuda is not None:
        parametro["ayuda"] = ayuda
    if tipos_columna is not None:
        parametro["tipos_columna"] = tipos_columna
    return parametro


def _accion(
    id_: str,
    grupo: str,
    nombre: str,
    descripcion: str,
    ejemplo: str,
    icono: str,
    num_entradas: int,
    parametros: list[dict],
    *,
    retirada: bool = False,
    max_entradas: int | None = None,
    avanzado: bool = False,
) -> dict:
    """Entrada del catálogo de acciones.

    Una acción retirada ya no sale en el menú, pero sigue ejecutándose
    para que los flujos guardados que la usan den el mismo resultado.
    """
    return {
        "id": id_,
        "grupo": grupo,
        "nombre": nombre,
        "descripcion": descripcion,
        "ejemplo": ejemplo,
        "icono": icono,
        "num_entradas": num_entradas,
        "max_entradas": max_entradas or num_entradas,
        "parametros": parametros,
        "retirada": retirada,
        "avanzado": avanzado,
    }


def _opciones(*pares: tuple[str, str]) -> list[dict]:
    """Opciones de un desplegable con valor interno y etiqueta llana."""
    return [{"valor": valor, "etiqueta": etiqueta} for valor, etiqueta in pares]


_OPCIONES_OPERADOR = _opciones(
    ("igual", "es igual a"),
    ("distinto", "es distinto de"),
    ("contiene", "contiene"),
    ("no_contiene", "no contiene"),
    ("empieza", "empieza por"),
    ("termina", "termina en"),
    ("mayor", "es mayor que"),
    ("menor", "es menor que"),
    ("mayor_igual", "es mayor o igual que"),
    ("menor_igual", "es menor o igual que"),
    ("vacio", "está vacío"),
    ("no_vacio", "no está vacío"),
)

# Unidades de «Convertir unidades»: clave -> (etiqueta corta, familia,
# cuántas unidades base vale una). Factores exactos en Decimal: la
# conversión es cantidad × factor origen ÷ factor destino, sin
# redondear por el camino. Solo se convierte dentro de la misma
# familia; para lo demás (cajas a unidades, docenas…) está el factor
# propio que declara la persona.
_UNIDADES: dict[str, tuple[str, str, Decimal]] = {
    # Masa, base gramo
    "mg": ("mg", "masa", Decimal("0.001")),
    "g": ("g", "masa", Decimal(1)),
    "kg": ("kg", "masa", Decimal(1000)),
    "t": ("t", "masa", Decimal(1000000)),
    # Volumen, base mililitro
    "ml": ("ml", "volumen", Decimal(1)),
    "cl": ("cl", "volumen", Decimal(10)),
    "l": ("l", "volumen", Decimal(1000)),
    "m3": ("m³", "volumen", Decimal(1000000)),
    # Longitud, base milímetro
    "mm": ("mm", "longitud", Decimal(1)),
    "cm": ("cm", "longitud", Decimal(10)),
    "m": ("m", "longitud", Decimal(1000)),
    "km": ("km", "longitud", Decimal(1000000)),
    # Superficie, base metro cuadrado
    "cm2": ("cm²", "superficie", Decimal("0.0001")),
    "m2": ("m²", "superficie", Decimal(1)),
    "ha": ("ha", "superficie", Decimal(10000)),
    "km2": ("km²", "superficie", Decimal(1000000)),
    # Energía, base vatio hora
    "wh": ("Wh", "energía", Decimal(1)),
    "kwh": ("kWh", "energía", Decimal(1000)),
    "mwh": ("MWh", "energía", Decimal(1000000)),
    # Tiempo, base segundo (cantidad numérica; la duración «7:30»
    # es otro tipo y se convierte con «Cambiar el tipo»)
    "s": ("s", "tiempo", Decimal(1)),
    "min": ("min", "tiempo", Decimal(60)),
    "h": ("h", "tiempo", Decimal(3600)),
    "dia": ("días", "tiempo", Decimal(86400)),
    "semana": ("semanas", "tiempo", Decimal(604800)),
}

# Cómo puede venir escrita la unidad en una columna de la tabla.
_ALIAS_UNIDAD: dict[str, str] = {
    "miligramo": "mg",
    "miligramos": "mg",
    "gramo": "g",
    "gramos": "g",
    "gr": "g",
    "kilo": "kg",
    "kilos": "kg",
    "kilogramo": "kg",
    "kilogramos": "kg",
    "tonelada": "t",
    "toneladas": "t",
    "tn": "t",
    "mililitro": "ml",
    "mililitros": "ml",
    "centilitro": "cl",
    "centilitros": "cl",
    "litro": "l",
    "litros": "l",
    "lt": "l",
    "metrocubico": "m3",
    "metroscubicos": "m3",
    "milimetro": "mm",
    "milimetros": "mm",
    "centimetro": "cm",
    "centimetros": "cm",
    "metro": "m",
    "metros": "m",
    "mt": "m",
    "kilometro": "km",
    "kilometros": "km",
    "centimetrocuadrado": "cm2",
    "centimetroscuadrados": "cm2",
    "metrocuadrado": "m2",
    "metroscuadrados": "m2",
    "hectarea": "ha",
    "hectareas": "ha",
    "kilometrocuadrado": "km2",
    "kilometroscuadrados": "km2",
    "vatiohora": "wh",
    "vatioshora": "wh",
    "kilovatiohora": "kwh",
    "kilovatioshora": "kwh",
    "megavatiohora": "mwh",
    "megavatioshora": "mwh",
    "segundo": "s",
    "segundos": "s",
    "seg": "s",
    "minuto": "min",
    "minutos": "min",
    "hora": "h",
    "horas": "h",
    "hr": "h",
    "dias": "dia",
    "semanas": "semana",
}

_OPCIONES_UNIDAD = _opciones(
    ("mg", "miligramos (mg)"),
    ("g", "gramos (g)"),
    ("kg", "kilos (kg)"),
    ("t", "toneladas (t)"),
    ("ml", "mililitros (ml)"),
    ("cl", "centilitros (cl)"),
    ("l", "litros (l)"),
    ("m3", "metros cúbicos (m³)"),
    ("mm", "milímetros (mm)"),
    ("cm", "centímetros (cm)"),
    ("m", "metros (m)"),
    ("km", "kilómetros (km)"),
    ("cm2", "centímetros cuadrados (cm²)"),
    ("m2", "metros cuadrados (m²)"),
    ("ha", "hectáreas (ha)"),
    ("km2", "kilómetros cuadrados (km²)"),
    ("wh", "vatios hora (Wh)"),
    ("kwh", "kilovatios hora (kWh)"),
    ("mwh", "megavatios hora (MWh)"),
    ("s", "segundos (s)"),
    ("min", "minutos (min)"),
    ("h", "horas (h)"),
    ("dia", "días"),
    ("semana", "semanas"),
    ("propia", "otra unidad, con mi factor (cajas, docenas…)"),
)


