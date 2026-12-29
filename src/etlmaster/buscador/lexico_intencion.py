"""Léxico de conceptos de intención y lectura de raíces.

La tarea contada en llano se normaliza a tokens y cada token casa con
raíces de concepto: la conjugación, el género y el número no importan.
Los sinónimos de tarea viven aquí como raíces, nunca como frases
memorizadas de un caso concreto.
"""

import unicodedata

__all__ = [
    "_DIMENSION_TRAS_POR",
    "_LEXICO_INTENCION",
    "_casa_raiz",
    "_cerca",
    "_hay_raiz",
    "_normalizar_intencion",
    "_posiciones",
    "_tokens_intencion",
]


def _normalizar_intencion(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", str(texto or "").lower())
    sin_acentos = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " " + " ".join(
        "".join(c if c.isalnum() else " " for c in sin_acentos).split()
    ) + " "


# Resolución de intención por conceptos y puntuación, no por frases:
# la tarea contada en llano se normaliza a tokens, cada token casa con
# raíces de concepto (conjugación, género y número no importan) y los
# conceptos relacionales se calculan de la estructura («por/cada/
# según» + dimensión, otra tabla, umbral, antes/después, sube+baja,
# ratio por unidad…). Cada destino del catálogo tiene un perfil
# de pesos por concepto, penalizaciones por
# concepto vecino que roba y prioridad de oficio para desempatar.
# Sinónimos de tarea viven en el léxico de conceptos, nunca como
# frases memorizadas de un caso concreto.

# Léxico de conceptos: concepto -> raíces. Una raíz de 4+ letras casa
# por prefijo (filtr- casa filtrar/filtro/filtradas); una corta casa
# solo como palabra entera.
_LEXICO_INTENCION: dict[str, tuple[str, ...]] = {
    "filtrar": ("filtr", "exclu", "descart", "seleccion"),
    "quedarse": ("qued", "deja", "mostr", "ensen"),
    "solo": ("solo", "sola", "solamente", "unicamente"),
    "ordenar": ("orden",),
    "quitar": ("quit", "elimin", "borr", "suprim"),
    "duplicado": ("duplic", "dupliqu", "identic", "calcad"),
    "repetido": ("repet", "repit"),
    "unir": ("unir", "une", "unen", "uniendo", "juntar", "junta", "juntan", "juntando", "cruz", "pega",
             "enlaz", "conect", "anex"),
    "clave": ("codigo", "referencia", "identificador", "clave", "id"),
    "comprobar": ("comprob", "comprueb", "valid", "verific",
                   "revis"),
    "reglas": ("regla", "reglas"),
    "calidad": ("calidad",),
    "negativo": ("negativ",),
    "falta": ("falt",),
    "blanco": ("blanc", "vaci"),
    "cumplen": ("cumpl",),
    "convertir": ("convert", "cambi", "pasa"),
    "texto_tipo": ("texto", "numer", "fecha", "tipo"),
    "atipico": ("atipic", "raro", "rara", "rari", "disparat", "anomal",
                "extrem", "desvia", "desorbit", "desmesur", "exager"),
    "comparar": ("compar",),
    "diferencia": ("difer", "difier", "distint"),
    "relacion": ("relacion", "correl", "mano", "juntos", "juntas",
                 "acompan", "ligad", "vincul", "asociad", "asociac"),
    "explicar": ("explic", "influy", "depend", "regres", "efecto",
                 "pesa", "pesan", "pesar"),
    "prever": ("prev", "anticip", "pronostic", "estim"),
    "tendencia": ("tendenc", "evolucion"),
    "acumulado": ("acumul", "movil"),
    "repartir": ("repart", "prorrat", "distribu"),
    "redactar": ("redact", "escrib"),
    "texto": ("texto", "parraf", "inform", "resum"),
    "cifras": ("cifr",),
    "palabras": ("palabr", "termin", "vocabulari"),
    "aparece": ("aparec", "repit", "frecuent", "sale", "salen"),
    "grafico": ("grafic", "barra", "barras", "histogram", "dibuj", "visualiz",
                "pinta", "pinte"),
    "segmentar": ("segment", "cluster"),
    "densidad": ("densidad", "dbscan"),
    "ruido_grupo": ("ruido",),
    "parecido": ("parec", "similar", "semejant"),
    "habitos": ("habit", "comportamient", "clientela"),
    "grupo": ("grupo", "perfil", "segmento"),
    "nombre": ("nombr",),
    "solape": ("solap", "pisa", "choqu"),
    "vencimiento": ("venc", "caduc", "expir"),
    "tarda": ("tard", "demor"),
    "antiguedad": ("antigued",),
    "calculo": ("media", "medio", "mediana", "promedio", "ponderad",
                "porcent", "proporc", "fracc", "percentil", "parte"),
    "proporcion": ("porcent", "proporc", "fracc"),
    "total_clasico": ("total", "suma", "sumo", "contar", "cuenta",
                      "conteo", "cuant", "vend", "vent", "factur",
                      "ingres", "recaud", "cobr", "gast", "gana",
                      "gano", "gane", "ganar", "ganad"),
    "agrupar": ("agrup",),
    "conversion": ("convier", "convert", "convers"),
    "version": ("version", "variante", "pagina", "diseno", "landing"),
    "mejor": ("mejor", "peor"),
    "duda": ("casualidad", "suerte", "azar", "verdad", "signific",
             "real", "ruido"),
    # Cobrado/ingresado es medida total que agrupa, no ratio:
    # ratio es margen/beneficio/coste/ganancia/queda por unidad.
    "ratio_nombre": ("margen", "benefici", "cost", "cuest",
                     "gananci", "gana", "gano", "gane", "ganar",
                     "queda", "quedan", "rentabil"),
    "ratio": ("ratio",),
    "columna": ("columna", "campo"),
    "nueva": ("nueva", "nuevo", "calculad", "crea", "hace", "haci",
              "anad"),
    "multiplicar": ("multiplic", "multipliqu"),
    "apilar": ("apil", "debajo"),
    "espacios": ("espaci", "unific"),
    "caso": ("mayuscul", "minuscul"),
    "rellenar": ("rellen", "huec"),
    "girar": ("gir",),
    "dividir": ("divid",),
    "vigente": ("vigent", "valia"),
    "calendario": ("calendari", "laborabl", "festiv"),
    "buscar": ("busc",),
    "traer": ("trae", "traig"),
    "pareja": ("pareja",),
    "arqueo": ("arqueo", "parcial", "caja", "descuadr"),
    "esperado": ("esperad",),
    "consumo": ("consum", "lectur", "contador"),
    "necesidades": ("repon", "fabricar", "fabricacion", "producir"),
    "resumir": ("resum",),
    "dispersion": ("dispersion", "dispers", "cuartil", "varian",
                   "variabil", "mueven", "mueve", "oscil"),
    "anova": ("anova",),
    "contingencia": ("contingencia", "chi"),
    "probabilidad": ("probabil", "probabl"),
    "supervivencia": ("superviv", "abandon"),
    "control": ("control", "establ"),
    "benford": ("benford", "inventad", "digit"),
    "muestra": ("muestr",),
    "auditoria": ("auditori",),
    "estudios": ("estudi",),
    "escala": ("escal", "fiabil", "cronbach"),
    "clasificar": ("clasific", "predec", "arbol"),
    "mapa": ("mapa",),
    "segun": ("segun",),
    "por": ("por",),
    "cada": ("cada",),
    "veces": ("veces",),
    "antes": ("antes",),
    "despues": ("despues",),
    "sube": ("sube", "subi", "subo", "suben", "subir", "subida",
             "aument", "crec", "encarec"),
    "baja": ("baja", "disminu", "descend", "cae", "caen", "abarat"),
    "mas": ("mas",),
    "numero_palabra": ("dos", "tres", "cuatro", "cinco", "seis",
                       "siete", "ocho", "nueve", "diez", "once",
                       "doce", "quince", "veinte", "cincuenta",
                       "cien"),
    "superlativo_nombre": ("mejores", "mayores", "menores",
                           "primeros", "principales", "peores"),
    "dimension": ("sede", "tienda", "sucursal", "canal", "client",
                  "product", "zona", "region", "departament",
                  "comercial", "vendedor", "mes", "meses", "trimestr",
                  "semana", "ano", "grupo", "hogar", "ciudad", "pais",
                  "provinci", "marca", "proveedor", "emplead",
                  "turno", "equipo", "articulo", "servici", "almacen",
                  "oficina", "delegacion", "cuadrilla", "web", "familia",
                  "caja", "internet"),
    "separar": ("separ",),
    "conciliar": ("concili", "emparej", "cuadr", "cotej"),
    "panel": ("panel", "tablero", "dashboard"),
    "brecha": ("brech",),
    "vistazo": ("vistazo",),
    "mes_nombre": ("enero", "febrero", "marzo", "abril", "mayo",
                   "junio", "julio", "agosto", "septiembre",
                   "octubre", "noviembre", "diciembre"),
    "racha": ("racha", "ritmo", "sigue", "siguiendo", "marcha"),
    "estacion": ("primavera", "verano", "otono", "invierno"),
    "peso": ("peso", "pesos"),
    "sobrante": ("sobr",),
    "mismo": ("mismo", "misma", "mismos", "mismas"),
    "igual": ("igual",),
    "detras": ("detras", "atras", "rezagad", "flojea"),
    "rinde": ("rind",),
    "rendimiento": ("rendimient", "productividad"),
    "categoria": ("estado", "tipo", "valor", "categori", "clase",
                  "respuesta", "opcion"),
}

# Dimensiones que también agrupan tras «por/según» aunque tras «cada»
# cuenten como categoría de frecuencias («de cada estado»).
_DIMENSION_TRAS_POR = ("categori", "estado", "tipo", "valor")


def _tokens_intencion(consulta: str) -> list[str]:
    return _normalizar_intencion(consulta).split()


def _casa_raiz(token: str, raiz: str) -> bool:
    return token == raiz or (len(raiz) >= 4 and token.startswith(raiz))


def _hay_raiz(tokens: list[str], raices: tuple[str, ...]) -> bool:
    return any(_casa_raiz(t, r) for t in tokens for r in raices)


def _posiciones(tokens: list[str], raices: tuple[str, ...]) -> list[int]:
    return [i for i, t in enumerate(tokens)
            if any(_casa_raiz(t, r) for r in raices)]


def _cerca(tokens: list[str], raices_a: tuple[str, ...],
           raices_b: tuple[str, ...], ventana: int = 3) -> bool:
    """True si alguna raíz de A sale a ``ventana`` tokens de una de B
    que va después (estructura «por/cada/según + dimensión»)."""
    for i in _posiciones(tokens, raices_a):
        for j in _posiciones(tokens, raices_b):
            if 0 < j - i <= ventana:
                return True
    return False
