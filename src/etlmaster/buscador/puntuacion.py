"""Puntuación de búsqueda por palabras, raíces y sinónimos.

Palabras vacías fuera, raíces verbales, sinónimos de intención y suma
de campos con rareza: quien escribe «impagados» encuentra la plantilla
de cobros aunque el catálogo no nombre esa palabra. La frase entera
sigue casando en nombre y variantes, que es donde «no» y «sin»
significan algo.
"""

import math
from functools import lru_cache

from .metadatos import _sin_acentos

__all__ = [
    "_MAX_RESULTADOS_BUSQUEDA",
    "_PALABRAS_EXTRA_BUSQUEDA",
    "_coincide_frase_propia",
    "_frase_en_texto",
    "_indexar_campos",
    "_normalizar_busqueda",
    "_puntuar_campos",
    "_recortar_busqueda",
    "_tokens_busqueda",
    "puntuar_busqueda",
]


# Palabras que no buscan nada por sí solas: «a» o «de» no pueden
# devolver medio catálogo por subcadena.
# Sinónimos de negocio que la gente escribe y el catálogo no nombra:
# «impagados», «conciliación bancaria» o «salarios» devolvían cero
# resultados. Van por id de plantilla o de base y solo buscan; no
# cambian la variante preseleccionada ni el nombre exacto.
_PALABRAS_EXTRA_BUSQUEDA: dict[str, tuple[str, ...]] = {
    "cobros-impagos": ("impagados", "morosos", "deudores", "sin pagar"),
    "sec-vencimientos-proximos": (
        "impagados",
        "morosos",
        "proveedores",
        "pagos a proveedores",
        "sin pagar",
        "caducidades",
        "caducidad",
        "fechas de caducidad",
    ),
    "conciliar-banco-facturas": (
        "conciliación bancaria",
        "conciliar banco",
        "extracto bancario",
        "movimientos del banco",
    ),
    "horas-rrhh": ("salarios", "sueldos", "nómina", "personal", "plantilla"),
    "sec-ratio-rendimiento": ("beneficio", "ganancia", "rentabilidad", "objetivos"),
    "sec-duplicados-calidad": (
        "teléfonos",
        "correos electrónicos",
        "datos de contacto",
        "limpiar la lista",
    ),
    "gen-juntar-dos-archivos": (
        "fusionar",
        "fusionar archivos",
        "unir tablas",
    ),
    # «Excel» a secas es Limpiar un Excel, no juntar archivos.
    "gen-limpiar-excel": ("hoja de cálculo", "excel", "xlsx", "archivo excel"),
    "sec-variantes-limpieza": ("tildes", "acentos", "mayúsculas y minúsculas"),
    "gen-calcular-fechas": ("cumpleaños", "edades", "edad", "antigüedad"),
    "sec-arqueo-parcial": ("proveedores", "pagos parciales a proveedores"),
    # Tareas que la gente nombra así y devolvían cero resultados.
    "sec-solapes": ("citas", "agenda", "turnos que se pisan"),
    "avisos-servicios-tecnicos": (
        "garantías",
        "incidencias",
        "tickets",
        "soporte técnico",
    ),
    "gen-columna-calculada": ("descuentos", "comisiones", "precio con descuento"),
    "ventas-stock-tienda": ("devoluciones",),
    "food-cost-restaurante": ("menús", "escandallos"),
    "gen-descriptivos-frecuencias": ("encuestas", "satisfacción"),
}

# Palabras que no buscan nada por sí solas: artículos, pronombres,
# auxiliares y muletillas de quien pide («quiero», «me», «han»,
# «no», «sin»…). No puntúan como token; la frase entera sí sigue
# casando en nombre y variantes («sin pareja», «quién no ha
# pagado»), que es donde «no»/«sin» significan algo.
_PALABRAS_VACIAS_BUSQUEDA = frozenset(
    {
        "a",
        "al",
        "algo",
        "alguien",
        "algun",
        "alguna",
        "algunas",
        "alguno",
        "algunos",
        "ante",
        "antes",
        "asi",
        "aun",
        "aunque",
        "bajo",
        "bien",
        "cada",
        "como",
        "con",
        "contra",
        "cual",
        "cuales",
        "cuando",
        "cuanta",
        "cuantas",
        "cuanto",
        "cuantos",
        "dame",
        "de",
        "del",
        "desde",
        "despues",
        "dime",
        "donde",
        "durante",
        "e",
        "el",
        "ella",
        "ellas",
        "ello",
        "ellos",
        "en",
        "entre",
        "es",
        "esa",
        "esas",
        "ese",
        "eso",
        "esos",
        "esta",
        "estan",
        "estas",
        "este",
        "esto",
        "estos",
        "estoy",
        "fue",
        "fueron",
        "ha",
        "habia",
        "habian",
        "han",
        "hasta",
        "hay",
        "he",
        "hemos",
        "hola",
        "hoy",
        "la",
        "las",
        "le",
        "les",
        "lo",
        "los",
        "mas",
        "me",
        "mi",
        "mis",
        "mucho",
        "mucha",
        "muchas",
        "muchos",
        "muy",
        "necesito",
        "ni",
        "no",
        "nos",
        "nosotros",
        "nuestro",
        "nuestra",
        "o",
        "os",
        "otra",
        "otras",
        "otro",
        "otros",
        "para",
        "pero",
        "poco",
        "poca",
        "por",
        "porque",
        "puedo",
        "que",
        "quien",
        "quienes",
        "quiero",
        "quieres",
        "quisiera",
        "saber",
        "se",
        "segun",
        "ser",
        "si",
        "sin",
        "sobre",
        "solo",
        "sola",
        "solamente",
        "son",
        "su",
        "sus",
        "tambien",
        "te",
        "tengo",
        "tiene",
        "tienen",
        "toda",
        "todas",
        "todo",
        "todos",
        "tras",
        "tu",
        "tus",
        "ultimamente",
        "un",
        "una",
        "unas",
        "uno",
        "unos",
        "ver",
        "vosotros",
        "vs",
        "y",
        "ya",
        "yo",
        "busco",
        "buscar",
        "busca",
        "gustaria",
        "mostrar",
        "muestra",
        "ensenar",
        "ensename",
        "ahora",
        "siempre",
        "nunca",
        "todavia",
        "puede",
        "pueden",
        "podria",
        "podrian",
        "deberia",
        "deberian",
        "nadie",
        "demas",
        "hace",
        "hacen",
    }
)

# Tope de palabras que puntúan: buscar es una frase, no un documento.
_MAX_TOKENS_BUSQUEDA = 24
# Corte de la cola: la interfaz pinta 10 y «ver más» despliega el
# resto; el backend no devuelve cientos de tarjetas de ruido.
_MAX_RESULTADOS_BUSQUEDA = 50


@lru_cache(maxsize=8192)
def _normalizar_busqueda(texto: str) -> str:
    """Sin acentos, puntuación a espacio y espacios colapsados."""
    sin_acentos = _sin_acentos(texto)
    limpio = "".join(c if c.isalnum() else " " for c in sin_acentos)
    return " ".join(limpio.split())


@lru_cache(maxsize=32768)
def _raiz_palabra(palabra: str) -> str:
    """Raíz ligera en español: faltan/faltas/falta -> falt.

    La persona habla con verbos y el catálogo nombra con sustantivos.
    Se recortan sufijos verbales y derivativos de más largo a más
    corto, sin bajar de tres letras. No es un lematizador: «archivo»
    y «archivado» comparten raíz, pero el acierto exacto pesa más
    que el de raíz, así que el nombre exacto sigue mandando.
    """
    raiz = palabra
    # Pronombre pegado al infinitivo/gerundio: «dejarlo», «tirarlo»,
    # «venderlas», «dejándolo» buscan como el verbo solo. La base ha
    # de parecer infinitivo de verdad («parte»/«suerte» no se tocan).
    for clitico in ("los", "las", "les", "nos", "lo", "la", "le", "me", "te", "se", "os"):
        if not raiz.endswith(clitico):
            continue
        base = raiz[: -len(clitico)]
        if (
            (len(base) >= 4 and base.endswith(("ar", "ir")))
            or (len(base) >= 5 and base.endswith("er"))
            or (len(base) >= 6 and base.endswith(("ando", "iendo")))
        ):
            raiz = base
        break
    if len(raiz) > 4 and raiz.endswith("ces"):
        raiz = raiz[:-3] + "z"
    for sufijo in (
        "aciones",
        "acion",
        "amientos",
        "amiento",
        "imientos",
        "imiento",
        "idades",
        "idad",
        "ables",
        "able",
        "ibles",
        "ible",
        "mente",
        "adores",
        "adoras",
        "ador",
        "adora",
        "ando",
        "iendo",
        "ados",
        "adas",
        "ado",
        "ada",
        "idos",
        "idas",
        "ido",
        "ida",
        "aron",
        "aban",
        "aste",
        "ar",
        "er",
        "ir",
        "an",
        "en",
    ):
        # «publicable»/«comparable» comparten raíz con el verbo;
        # «rentable»/«contable» no se fuerzan a «renta»/«contar».
        minimo = 5 if sufijo in ("ables", "able", "ibles", "ible") else 3
        if raiz.endswith(sufijo) and len(raiz) - len(sufijo) >= minimo:
            raiz = raiz[: -len(sufijo)]
            break
    if len(raiz) > 4 and raiz.endswith("es"):
        raiz = raiz[:-2]
    elif len(raiz) > 3 and raiz.endswith("s"):
        raiz = raiz[:-1]
    if len(raiz) > 3 and raiz[-1] in "aeo":
        raiz = raiz[:-1]
    # Ortografía c/qu ante e: «caduque» y «busque» son «caduc»/«busc».
    if raiz.endswith("qu"):
        raiz = raiz[:-2] + "c"
    return raiz


@lru_cache(maxsize=1)
def _conceptos_intencion() -> tuple[dict[str, frozenset[int]], dict[str, frozenset[int]]]:
    """Conceptos de sinónimos del registro, por palabra y por raíz.

    Una sola fuente: ``GRUPOS_SINONIMOS_INTENCION`` de
    ``registro_tareas``. «pagado» y «debe» comparten concepto;
    «faltan» y «ausencias» también.
    """
    from etlmaster.trabajo.registro_tareas import GRUPOS_SINONIMOS_INTENCION

    por_palabra: dict[str, set[int]] = {}
    por_raiz: dict[str, set[int]] = {}
    for indice, grupo in enumerate(GRUPOS_SINONIMOS_INTENCION):
        for palabra in grupo:
            for token in _normalizar_busqueda(palabra).split():
                por_palabra.setdefault(token, set()).add(indice)
                por_raiz.setdefault(_raiz_palabra(token), set()).add(indice)
    return (
        {k: frozenset(v) for k, v in por_palabra.items()},
        {k: frozenset(v) for k, v in por_raiz.items()},
    )


@lru_cache(maxsize=32768)
def _conceptos_token(token: str) -> frozenset[int]:
    por_palabra, por_raiz = _conceptos_intencion()
    return por_palabra.get(token, frozenset()) | por_raiz.get(_raiz_palabra(token), frozenset())


def _recortar_busqueda(texto: str) -> str:
    """Tope de longitud sin partir la última palabra («fa» no busca)."""
    if len(texto) <= 2000:
        return texto
    return texto[:2000].rsplit(" ", 1)[0]


def _tokens_busqueda(frase_normalizada: str) -> list[str]:
    """Tokens que puntúan: sin vacías, sin repetir, con tope."""
    tokens: list[str] = []
    for token in frase_normalizada.split():
        if len(token) < 2 or token in _PALABRAS_VACIAS_BUSQUEDA:
            continue
        if token not in tokens:
            tokens.append(token[:64])
            if len(tokens) >= _MAX_TOKENS_BUSQUEDA:
                break
    return tokens


@lru_cache(maxsize=8192)
def _formas_palabra(palabra: str) -> frozenset[str]:
    """Formas singular/plural: cobro~cobros, mes~meses."""
    formas = {palabra}
    if len(palabra) > 3 and palabra.endswith("s"):
        formas.add(palabra[:-1])
    if len(palabra) > 4 and palabra.endswith("es"):
        formas.add(palabra[:-2])
    return frozenset(formas)


@lru_cache(maxsize=32768)
def _misma_palabra(a: str, b: str) -> bool:
    return bool(_formas_palabra(a) & _formas_palabra(b))


def _frase_en_texto(frase: str, texto_normalizado: str) -> bool:
    """La frase aparece como palabras enteras (singular/plural vale)."""
    buscadas = frase.split()
    palabras = texto_normalizado.split()
    if not buscadas or len(buscadas) > len(palabras):
        return False
    return any(
        all(_misma_palabra(b, palabras[i + j]) for j, b in enumerate(buscadas))
        for i in range(len(palabras) - len(buscadas) + 1)
    )


def _distancia_uno(a: str, b: str) -> bool:
    """Una edición: sustitución, inserción, borrado o transposición."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        distintas = [i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y]
        if len(distintas) == 1:
            return True
        if len(distintas) == 2:
            i, j = distintas
            return j == i + 1 and a[i] == b[j] and a[j] == b[i]
        return False
    corta, larga = (a, b) if len(a) < len(b) else (b, a)
    i = j = 0
    saltada = False
    while i < len(corta) and j < len(larga):
        if corta[i] == larga[j]:
            i += 1
            j += 1
        elif not saltada:
            saltada = True
            j += 1
        else:
            return False
    return True


def _indexar_campos(campos: list[tuple[str, float, tuple[str, ...]]]) -> list[dict]:
    """Campos buscables indexados: tokens, raíces y conceptos.

    Cada campo es (etiqueta, peso, textos). La etiqueta manda en el
    motivo y en la penalización de «solo descripción».
    """
    indexados = []
    for etiqueta, peso, textos in campos:
        limpios = tuple(t for t in textos if t)
        if not limpios:
            continue
        tokens: set[str] = set()
        normalizados = []
        for texto in limpios:
            normalizado = _normalizar_busqueda(texto)
            normalizados.append(normalizado)
            tokens.update(t for t in normalizado.split() if t not in _PALABRAS_VACIAS_BUSQUEDA)
        conceptos: set[int] = set()
        for token in tokens:
            conceptos.update(_conceptos_token(token))
        indexados.append(
            {
                "etiqueta": etiqueta,
                "peso": peso,
                "textos": limpios,
                "normalizados": tuple(normalizados),
                "tokens": frozenset(tokens),
                "raices": frozenset(_raiz_palabra(t) for t in tokens),
                "conceptos": frozenset(conceptos),
            }
        )
    return indexados


# Rareza de cada raíz/concepto en el catálogo completo (368): una
# palabra que sale en media lista («informe», «cliente») pesa menos
# que una que solo nombra tu tarea («derrama», «escandallo»).
_RAREZA: dict | None = None


def _rareza() -> dict:
    global _RAREZA
    if _RAREZA is None:
        from .busqueda import _entradas_busqueda

        entradas = _entradas_busqueda()
        df_raiz: dict[str, int] = {}
        df_concepto: dict[int, int] = {}
        vocabulario: set[str] = set()
        for entrada in entradas:
            raices: set[str] = set()
            conceptos: set[int] = set()
            for campo in entrada["campos"]:
                raices.update(campo["raices"])
                conceptos.update(campo["conceptos"])
                vocabulario.update(campo["tokens"])
            for raiz in raices:
                df_raiz[raiz] = df_raiz.get(raiz, 0) + 1
            for concepto in conceptos:
                df_concepto[concepto] = df_concepto.get(concepto, 0) + 1
        total = len(entradas)
        _RAREZA = {
            "total": total,
            "idf_raiz": {r: math.log(1 + total / (1 + df)) for r, df in df_raiz.items()},
            "idf_concepto": {c: math.log(1 + total / (1 + df)) for c, df in df_concepto.items()},
            "vocabulario": frozenset(vocabulario),
        }
    return _RAREZA


@lru_cache(maxsize=32768)
def _idf_token(token: str, por_concepto: bool) -> float:
    import math

    rareza = _rareza()
    # La rareza es de la palabra que escribes: «impagados» es rara
    # aunque su concepto (pago/deuda) salga en muchas tareas. Solo
    # si tu raíz no sale en el catálogo se usa la del concepto.
    if _raiz_palabra(token) in rareza["idf_raiz"]:
        return rareza["idf_raiz"][_raiz_palabra(token)]
    if por_concepto:
        valores = [
            rareza["idf_concepto"][c]
            for c in _conceptos_token(token)
            if c in rareza["idf_concepto"]
        ]
        if valores:
            return max(valores)
    return math.log(1 + rareza["total"] / 2)


@lru_cache(maxsize=32768)
def _correccion_errata(token: str) -> tuple[frozenset, frozenset, str]:
    """Errata de una edición en una palabra que el catálogo no conoce.

    «bende» y «eletricidad» no casan con nada tal cual, pero están a
    una edición de «vende»/«electricidad», que sí nombran conceptos
    (rotación, energía). Se corrige contra el vocabulario del
    catálogo y las palabras de los grupos de sinónimos, solo si la
    palabra escrita no existe ni nombra concepto alguno: una palabra
    conocida nunca se «corrige» a otra. Antes esto solo se intentaba
    si salían pocos resultados, y con otros tokens acertados la
    errata quedaba sin corregir y la tarea esperada, fuera.
    """
    if len(token) < 5 or _conceptos_token(token):
        return frozenset(), frozenset(), ""
    rareza = _rareza()
    if _raiz_palabra(token) in rareza["idf_raiz"]:
        return frozenset(), frozenset(), ""
    from etlmaster.trabajo.registro_tareas import GRUPOS_SINONIMOS_INTENCION

    conocidas = set(rareza["vocabulario"])
    for grupo in GRUPOS_SINONIMOS_INTENCION:
        for palabra in grupo:
            conocidas.update(_normalizar_busqueda(palabra).split())
    vecinas = [p for p in conocidas if _distancia_uno(token, p)]
    if not vecinas:
        return frozenset(), frozenset(), ""
    raices = frozenset(_raiz_palabra(p) for p in vecinas)
    conceptos: set[int] = set()
    for vecina in vecinas:
        conceptos.update(_conceptos_token(vecina))
    correccion = sorted(vecinas, key=lambda p: (abs(len(p) - len(token)), p))[0]
    return raices, frozenset(conceptos), correccion


def _puntuar_campos(
    tokens: list[str], campos: list[dict], con_errata: bool = False
) -> tuple[float, set[str], set[str]]:
    """Puntos sumando campos, con rareza y calidad de acierto.

    Por token: exacto > raíz verbal > sinónimo > errata de una
    edición. Los campos suman con rendimiento decreciente (el mejor
    entero, el resto a un quinto) para que repetir la misma palabra
    en nombre, descripción y salida no infle sin límite; si solo
    acierta la descripción, se penaliza: mencionar de pasada no es
    resolver tu tarea. Devuelve (puntos, tokens acertados, erratas
    corregidas como «escrito→corregido»).
    """
    puntos = 0.0
    acertados: set[str] = set()
    erratas: set[str] = set()
    for token in tokens:
        raiz = _raiz_palabra(token)
        conceptos = _conceptos_token(token)
        raices_errata, conceptos_errata, correccion = _correccion_errata(token)
        contribuciones: list[tuple[float, str]] = []
        mejor_calidad = 0.0
        for campo in campos:
            if token in campo["tokens"]:
                calidad = 1.0
            elif raiz in campo["raices"]:
                calidad = 0.92
            elif conceptos and conceptos & campo["conceptos"]:
                calidad = 0.68
            elif correccion and raices_errata & campo["raices"]:
                calidad = 0.55
                erratas.add(f"{token}→{correccion}")
            elif correccion and conceptos_errata & campo["conceptos"]:
                # Solo el concepto de la corrección («bende»->«vende»
                # encuentra «rota»): vale menos que la palabra misma,
                # para que «inbentario» no premie a todo el almacén.
                calidad = 0.42
                erratas.add(f"{token}→{correccion}")
            elif con_errata and len(token) >= 5:
                parecida = next(
                    (t for t in campo["tokens"] if len(t) >= 5 and _distancia_uno(token, t)),
                    None,
                )
                if parecida is None:
                    continue
                calidad = 0.55
                erratas.add(f"{token}→{parecida}")
            else:
                continue
            mejor_calidad = max(mejor_calidad, calidad)
            contribuciones.append((campo["peso"] * calidad, campo["etiqueta"]))
        if not contribuciones:
            continue
        acertados.add(token)
        contribuciones.sort(reverse=True)
        suma_campos = contribuciones[0][0] + 0.2 * sum(c for c, _ in contribuciones[1:])
        if all(etiqueta == "descripcion" for _, etiqueta in contribuciones):
            suma_campos *= 0.45
        por_concepto = mejor_calidad <= 0.68
        puntos += min(suma_campos, 14.0) * _idf_token(token, por_concepto)
    if tokens and acertados:
        # Cubrir todas tus palabras manda sobre acertar una suelta.
        puntos *= 0.55 + 0.45 * (len(acertados) / len(tokens))
    return puntos, acertados, erratas


def puntuar_busqueda(
    texto: str, campos: list[tuple[str, float, tuple[str, ...]]]
) -> tuple[int, str]:
    """La misma regla de búsqueda para otros buscadores del catálogo.

    ``plantillas.buscar_plantillas`` y el repuesto de la interfaz
    siguen esta regla (vacías, raíces, sinónimos, rareza, suma de
    campos) en vez de puntuar cada uno por su lado.
    """
    frase = _normalizar_busqueda(_recortar_busqueda(str(texto or "")))
    tokens = _tokens_busqueda(frase)
    if not tokens:
        return 0, ""
    puntos, acertados, _ = _puntuar_campos(tokens, _indexar_campos(campos))
    motivo = "encaja con lo que buscas: " + ", ".join(sorted(acertados)) if acertados else ""
    return round(puntos), motivo


def _coincide_frase_propia(frase: str, nombre: str, palabras) -> str:
    """Frase propia (nombre o palabra) que la búsqueda nombra entera."""
    for candidata in [nombre, *palabras]:
        normalizada = _normalizar_busqueda(candidata)
        if normalizada and _frase_en_texto(normalizada, frase):
            return candidata
    return ""
