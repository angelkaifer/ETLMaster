"""Destino de cada plantilla base: pieza y banco donde aterriza."""

from .puntuacion import puntuar_busqueda

__all__ = [
    "DESTINO_BASE_PLANTILLA",
    "_CALCULADORA",
    "_DESTINO_PREGUNTA",
    "_destino",
    "_r",
    "_trabajo",
    "_ya_en_r",
    "destino_de_base",
    "puntuar_busqueda",
]

# -- Destino de intención por oficio --------------------------------------
# Cada banco tiene su oficio: Trabajo es llegada, limpieza,
# validación, filtro, orden y agrupación clásica; el banco R es todo el
# cálculo. Aquí cada pregunta guiada, cada plantilla base y cada tarea
# contada en llano declara la pieza y el banco donde aterriza. Las
# piezas se nombran por lo que hacen; las preguntas de negocio viven
# solo en este buscador. ``calculadora`` vive en Trabajo: crear una
# columna calculada fila a fila es preparación, no análisis.

def _destino(banco, pieza_id, titulo, familia, estado="vigente",
             banco_final=None, porque=""):
    return {
        "banco": banco,
        "banco_final": banco_final or banco,
        "pieza_id": pieza_id,
        "titulo": titulo,
        "familia": familia,
        "estado": estado,
        "porque": porque,
    }


def _trabajo(pieza_id, titulo, familia="Trabajo", porque=""):
    return _destino("trabajo", pieza_id, titulo, familia, porque=porque)


def _r(pieza_id, titulo, familia, porque=""):
    return _destino("r", pieza_id, titulo, familia, porque=porque)


def _ya_en_r(pieza_id, titulo, familia):
    # Pieza del banco R: el buscador la anuncia en su banco.
    return _r(pieza_id, titulo, familia)


_CALCULADORA = _trabajo(
    "calculadora", "Calculadora", "Crear columnas",
    porque=(
        "Crea una columna nueva calculando cada fila con las "
        "columnas que ya tienes: sumar, restar, multiplicar, "
        "dividir, un porcentaje o tu propia fórmula."
    ),
)

# Destino de cada plantilla base.
DESTINO_BASE_PLANTILLA: dict[str, tuple[dict, ...]] = {
    "gen-juntar-dos-archivos": (_trabajo("unir_tablas", "Unir dos tablas"),),
    "gen-traer-datos-otra-lista": (_trabajo("buscar_en_otra", "Buscar en otra tabla"),),
    "gen-buscar-parecidos": (
        _ya_en_r("buscar_parecidos", "Buscar parecidos en otra tabla", "Detectar"),
    ),
    "sec-sin-pareja": (_trabajo("filas_sin_pareja", "Filas sin pareja en la otra tabla"),),
    "sec-apilar-archivos": (_trabajo("apilar", "Apilar tablas"),),
    "gen-volcar-otra-tabla": (_trabajo("mapear", "Volcar en otra tabla"),),
    "gen-combinaciones-esperadas": (
        _trabajo("generar_esperadas", "Generar combinaciones esperadas"),
        _trabajo("filas_sin_pareja", "Filas sin pareja en la otra tabla"),
    ),
    "gen-valor-vigente-fecha": (
        _trabajo("valor_vigente_fecha", "Traer el valor vigente en la fecha"),
    ),
    "gen-calendario": (
        _trabajo("crear_calendario", "Crear un calendario"),
        _trabajo("aplicar_calendario", "Aplicar un calendario"),
    ),
    "sec-duplicados-calidad": (
        _trabajo("quitar_duplicados", "Quitar repetidos"),
        _trabajo("comprobar_calidad", "Comprobar calidad"),
    ),
    "sec-variantes-limpieza": (
        _trabajo("buscar_reemplazar", "Buscar y reemplazar"),
        _trabajo("mayusculas", "Poner mayúsculas o minúsculas"),
        _trabajo("quitar_acentos", "Quitar acentos"),
    ),
    "sec-texto-a-numeros": (_trabajo("cambiar_tipo", "Cambiar el tipo"),),
    "gen-rellenar-huecos": (_trabajo("rellenar_vacios", "Rellenar vacíos"),),
    "gen-filtrar-filas": (_trabajo("filtrar", "Filtrar filas"),),
    "sec-excepciones-reglas": (_trabajo("comprobar_calidad", "Comprobar calidad"),),
    "sec-agrupar-total": (
        _trabajo(
            "agrupar_resumir", "Agrupar", "Agrupación",
            porque="Contar, sumar y demás agrupación clásica es oficio de Trabajo.",
        ),
        _r(
            "agrupar_resumir", "Agrupar y resumir con cálculo", "Resumir",
            porque="Media, mediana, percentiles y porcentajes son cálculo del banco R.",
        ),
    ),
    "sec-repetir-por-grupo": (_trabajo("repetir_por_cada", "Repetir pasos por cada…"),),
    "sec-serie-temporal": (
        _r("serie_temporal", "Prever una serie en el tiempo", "Prever"),
        _ya_en_r("acumulado_media_movil", "Acumulado y media móvil", "Prever"),
    ),
    "gen-comparar-dos-archivos": (
        _trabajo("unir_tablas", "Unir dos tablas"),
        _ya_en_r("comparar_cantidades", "Comparar esperado y real", "Comparar"),
    ),
    "gen-acumulado-media-movil": (
        _ya_en_r("acumulado_media_movil", "Acumulado y media móvil", "Prever"),
    ),
    "gen-ultima-fila-grupo": (
        _trabajo("ultima_fila_grupo", "Quedarse con la última fila de cada grupo"),
    ),
    "gen-ranking-n-primeros": (
        _r(
            "ranking_top_n",
            "Ordenar en ranking y quedarse con los primeros",
            "Resumir",
        ),
        _trabajo("tomar_muestra", "Quedarse con las primeras filas"),
    ),
    "gen-columna-calculada": (_CALCULADORA,),
    "sec-ratio-rendimiento": (_CALCULADORA,),
    "sec-prorrateo-reparto": (
        _ya_en_r("repartir_total", "Repartir un total", "Resumir"),
    ),
    "sec-arqueo-parcial": (
        _ya_en_r("comparar_cantidades", "Comparar esperado y real", "Comparar"),
    ),
    "sec-vencimientos-proximos": (
        _ya_en_r(
            "vencimientos_caducidades",
            "Calcular días hasta el vencimiento", "Texto y fechas",
        ),
    ),
    "sec-solapes": (
        _ya_en_r("detectar_solapes", "Detectar solapes", "Detectar"),
    ),
    "gen-consumo-entre-lecturas": (
        _ya_en_r(
            "consumo_entre_lecturas", "Calcular consumo entre lecturas",
            "Resumir",
        ),
    ),
    "sec-reponer-fabricar": (
        _ya_en_r(
            "necesidades_fabricar_comprar",
            "Calcular necesidades de fabricación y compra", "Resumir",
        ),
    ),
    "gen-girar-tabla": (
        _trabajo("columnas_a_filas", "Columnas a filas"),
        _trabajo("filas_a_columnas", "Filas a columnas"),
    ),
    "gen-partir-unir-texto": (
        _trabajo("dividir_columna", "Dividir una columna"),
        _trabajo("unir_columnas", "Unir columnas"),
        _trabajo("parte_texto", "Quedarse con una parte del texto"),
    ),
    "gen-calcular-fechas": (
        _ya_en_r("calcular_fechas", "Calcular con fechas", "Texto y fechas"),
    ),
    "sec-mes-nuevo-repetir": (
        _destino(
            "trabajo", None, "Tu flujo guardado entero", "Trabajo",
            estado="sin_pieza_unica",
            porque="Repetir el cierre es volver a ejecutar tu flujo guardado, no una pieza.",
        ),
    ),
    "sec-relacionar-externa": (
        _trabajo("unir_tablas", "Unir dos tablas"),
        _r("correlacion", "Medir la relación entre dos columnas", "Relacionar"),
    ),
    "sec-informe-direccion": (
        _r("grafico", "Dibujar un gráfico", "Gráficos y texto"),
        _r("texto_huecos", "Escribir texto con cifras", "Gráficos y texto"),
    ),
    "gen-descriptivos-frecuencias": (
        _r("descriptivos", "Resumir una columna", "Resumir"),
        _r("frecuencias", "Contar valores y proporciones", "Resumir"),
    ),
    "gen-estadistica-comparada": (
        _r("comparar_grupos", "Comparar grupos", "Comparar"),
        _r("correlacion", "Medir la relación entre dos columnas", "Relacionar"),
        _r("regresion", "Explicar una columna con otras (regresión lineal)", "Relacionar"),
    ),
}


def destino_de_base(base_id: str) -> list[dict]:
    """Pieza(s) y banco donde aterriza una plantilla base.

    Args:
        base_id: id de la plantilla general.

    Returns:
        Lista de destinos declarados (copias), vacía si la base no
        tiene destino declarado.
    """
    return [dict(d) for d in DESTINO_BASE_PLANTILLA.get(base_id, ())]


# Enlace de cada pregunta guiada a su pieza (número -> destinos).
# La 3 declara los dos bancos según la medida: total y contar en
# Trabajo, media y demás cálculo en R. La 42 nombra la salida a
# Dashboard, familia «Salida».
_DESTINO_PREGUNTA: dict[int, tuple[dict, ...]] = {
    1: (_r("descriptivos", "Resumir una columna", "Resumir"),),
    2: (_r("frecuencias", "Contar valores y proporciones", "Resumir"),),
    3: DESTINO_BASE_PLANTILLA["sec-agrupar-total"],
    4: (_r("agrupar_resumir", "Agrupar y resumir con cálculo", "Resumir"),),
    5: DESTINO_BASE_PLANTILLA["gen-ranking-n-primeros"],
    6: (_r("descriptivos", "Resumir una columna", "Resumir"),),
    7: (_r("grafico_investigacion", "Dibujar un gráfico de diagnóstico",
           "Gráficos y texto"),),
    8: (_r("comparar_grupos", "Comparar grupos", "Comparar"),),
    9: (_r("variante_anova", "Comparar más de dos grupos (ANOVA)", "Comparar"),),
    10: (_r("variante_pareadas", "Comparar antes y después", "Comparar"),),
    11: (_r("variante_una_muestra", "Comparar contra una referencia", "Comparar"),),
    12: (_r("variante_tost", "Comprobar equivalencia entre grupos (TOST)",
            "Comparar"),),
    13: (_r("variante_ancova",
            "Comparar grupos teniendo en cuenta otra columna (ANCOVA)",
            "Comparar"),),
    14: (_r("variante_manova", "Comparar varias medidas a la vez (MANOVA)",
            "Comparar"),),
    15: (_r("mixtos", "Comparar grupos dentro de grupos (mixtos)", "Comparar"),),
    16: (_r("correlacion", "Medir la relación entre dos columnas", "Relacionar"),),
    17: (_r("regresion", "Explicar una columna con otras (regresión lineal)",
            "Relacionar"),),
    18: (_r("variante_logistica", "Estimar la probabilidad de sí o no (logística)",
            "Relacionar"),),
    19: (_r("variante_poisson", "Explicar conteos y tasas (Poisson)",
            "Relacionar"),),
    20: (_r("mediacion", "Medir el efecto a través de otra columna (mediación)",
            "Relacionar"),),
    21: (_r("clustering", "Segmentar filas parecidas", "Segmentar"),),
    22: (_r("arbol_decision", "Predecir con reglas sí/no (árbol de decisión)",
            "Prever"),),
    23: (_r("pca", "Resumir muchas columnas en componentes (PCA)", "Resumir"),),
    24: (_r("mide_bien", "Medir la fiabilidad de una escala", "Comparar"),),
    25: (_r("contingencia", "Cruzar dos categorías y contrastar su asociación",
            "Relacionar"),),
    26: (_r("variante_binomial", "Contrastar una proporción con lo esperado",
            "Resumir"),),
    27: (_r("variante_ab", "Comparar conversión A/B", "Comparar"),),
    28: (_r("variante_mcnemar", "Comparar proporción antes y después (McNemar)",
            "Comparar"),),
    29: (_r("variante_intervalo_proporcion",
            "Calcular el intervalo de una proporción", "Resumir"),),
    30: (_r("serie_temporal", "Prever una serie en el tiempo", "Prever"),),
    31: (_r("variante_arima", "Prever una serie (ARIMA)", "Prever"),),
    32: (_r("supervivencia", "Estimar el tiempo hasta un suceso", "Prever"),),
    33: DESTINO_BASE_PLANTILLA["gen-acumulado-media-movil"],
    34: (_r("control_proceso", "Comprobar la estabilidad de un proceso",
            "Detectar"),),
    35: (_r("benford", "Comprobar los dígitos de los importes (Benford)",
            "Detectar"),),
    36: (_r("muestra_auditoria", "Calcular una muestra de auditoría",
            "Detectar"),),
    37: (_r("variante_potencia", "Calcular el tamaño de muestra necesario",
            "Comparar"),),
    38: (_r("meta_analisis", "Combinar resultados de varios estudios",
            "Resumir"),),
    39: (_r("comodin_bayes", "Contrastar con factor de Bayes", "Comparar"),),
    40: (_r("grafico", "Dibujar un gráfico", "Gráficos y texto"),),
    41: (_r("texto_huecos", "Escribir texto con cifras", "Gráficos y texto"),),
    42: (
        _destino(
            "r", "salida_dashboard", "Salida a Dashboard",
            "Salida",
        ),
    ),
    43: (_r("comodin_mapa", "Dibujar un mapa por zona", "Gráficos y texto"),),
    44: (_r("red_relaciones", "Medir una red de relaciones", "Relacionar"),),
    45: DESTINO_BASE_PLANTILLA["gen-combinaciones-esperadas"],
    46: DESTINO_BASE_PLANTILLA["gen-buscar-parecidos"],
    47: DESTINO_BASE_PLANTILLA["gen-comparar-dos-archivos"],
    48: DESTINO_BASE_PLANTILLA["gen-valor-vigente-fecha"],
    49: DESTINO_BASE_PLANTILLA["sec-prorrateo-reparto"],
    50: DESTINO_BASE_PLANTILLA["sec-repetir-por-grupo"],
}
