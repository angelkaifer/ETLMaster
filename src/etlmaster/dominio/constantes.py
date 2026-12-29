"""Constantes del dominio: tipos, estados y formatos cerrados."""

import re

_NOMBRE_SALIDA_DEFECTO = re.compile(r"^Salida \d+$")


def es_nombre_salida_por_defecto(nombre: object) -> bool:
    """Dice si un nombre es el «Salida N» que pone la aplicación sola.

    Args:
        nombre: nombre a comprobar.

    Returns:
        ``True`` si es «Salida» seguido de un número, sin más.
    """
    return isinstance(nombre, str) and bool(_NOMBRE_SALIDA_DEFECTO.match(nombre.strip()))



# Formatos de archivo que se pueden subir como fuente; el .gz
# sobre texto se guarda con su extensión compuesta («csv.gz»).
_FORMATOS_TEXTO_GZ = (
    "csv",
    "tsv",
    "txt",
    "dat",
    "json",
    "jsonl",
    "ndjson",
    "xml",
    "yaml",
    "yml",
    "html",
    "htm",
    "bc3",
    "eiac",
    "sepa",
    "sql",
)
TIPOS_ARCHIVO = (
    "csv",
    "tsv",
    "txt",
    "dat",
    "json",
    "jsonl",
    "ndjson",
    "xml",
    "xlsx",
    "xlsm",
    "xls",
    "ods",
    "yaml",
    "yml",
    "html",
    "htm",
    "avro",
    "bc3",
    "eiac",
    "sepa",
    "sqlite",
    "db",
    "sqlite3",
    "sql",
    "zip",
    "parquet",
    "feather",
    "arrow",
    "orc",
    "gz",
    *(f"{formato}.gz" for formato in _FORMATOS_TEXTO_GZ),
)
TIPOS_FUENTE = ("archivo", "base_datos", "api", "url", "sheets", "foto")
# Las filas cuyos valores no encajan en el tipo de su columna no pasan
# a la salida, sin excepción: la salida lleva solo filas buenas y las
# demás se descargan aparte con su motivo o se corrigen en Trabajo.
TIPOS_NODO = ("fuente", "accion", "salida", "repetir")
# «entrada_N» y «salida_caja» son los puertos declarados de una caja
# «Repetir por cada…»: ninguna otra conexión cruza su pared.
MODOS_CONEXION = ("copiar", "repartir")
SALIDAS_CONEXION = (
    "correcta",
    "error",
    "entrada_0",
    "entrada_1",
    "entrada_2",
    "entrada_3",
    "salida_caja",
)
MEDIDAS_INFORME = (
    "contar",
    "sumar",
    "media",
    "minimo",
    "maximo",
    "distintos",
    "primero",
    "ultimo",
    "mediana",
    "percentil_25",
    "percentil_75",
    "percentil_90",
    "media_ponderada",
    "porcentaje",
    "porcentaje_total",
)
# Todos los formatos que la tarjeta de informe ofrece y que los
# escritores de formatos.py saben escribir de verdad, más el PDF
# (copia para entregar) y base_datos. Si un formato se ofrece en la
# interfaz, tiene que estar aquí o la copia siempre fallaría.
FORMATOS_COPIA = (
    "pdf",
    "csv",
    "xlsx",
    "ods",
    "json",
    "xml",
    "tsv",
    "jsonl",
    "yaml",
    "html",
    "sqlite",
    "avro",
    "parquet",
    "feather",
    "orc",
    "base_datos",
)
# «pieza»: tarjeta enviada desde el banco de construcción.
# Su fuente es una pieza de análisis, no una salida; exactamente una
# de las dos fuentes, nunca ambas ni ninguna.
TIPOS_INFORME = ("informe", "estadistica", "r", "pieza")
ESTADOS_EJECUCION = (
    "ejecutando",
    "completada",
    "completada_con_errores",
    "detenida",
    "error",
)
ESTADOS_RESULTADO_PASO = ("completado", "error", "omitido", "sin_conectar")
# Programación automática: una programación repite la
# ejecución completa del proyecto a su hora del sistema;
# cada vez que
# toca (o se prueba con «Ejecutar ahora») queda una ejecución
# programada con su resultado en llano. «omitida» es honesta: tocaba
# y no se ejecutó (aplicación cerrada, proyecto archivado o ya se
# estaba ejecutando), nunca se finge que sí.
ESTADOS_EJECUCION_PROGRAMADA = (
    "en_curso",
    "terminada",
    "terminada_con_errores",
    "con_error",
    "omitida",
)
ORIGENES_EJECUCION_PROGRAMADA = ("programada", "ahora")
# Tras la pasada buena, el resultado de una
# salida se deja en una carpeta declarada como archivo fechado que
# nunca pisa el anterior. Formatos de: datos CSV/Excel o HTML
# congelado; personales ocultos por defecto como en e incluirlos
# solo si la programación lo declara expresamente. Nunca
# correo.
FORMATOS_DESTINO_CARPETA = ("csv", "xlsx", "html")
# Decimal del CSV de salida: con coma las columnas se separan
# con punto y coma (Excel en español) y con punto se separan
# con coma (programas que esperan punto). Solo esas dos
# combinaciones se generan; la imposible (columnas y decimal
# con la misma coma) no existe como elección.
DECIMALES_CSV = ("coma", "punto")
# Banco de construcción de resultados: grafo propio, distinto
# del grafo ETL. Las piezas producen tabla, cifra, gráfico o texto por
# puertos tipados; el catálogo completo vive como datos en banco.py.
TIPOS_PIEZA_BANCO = (
    "elegir_tabla",
    "filtrar",
    "agrupar_resumir",
    "descriptivos",
    "frecuencias",
    "palabras_repetidas",
    "curva_roc",
    "comparar_grupos",
    "contingencia",
    "correlacion",
    "regresion",
    "serie_temporal",
    "mi_codigo_r",
    "grafico_investigacion",
    "grafico",
    "texto_huecos",
    "salida_dashboard",
    # Piezas, variantes y comodines declarados.
    "mixtos",
    "mediacion",
    "clustering",
    "agrupar_densidad",
    "arbol_decision",
    "pca",
    "mide_bien",
    "supervivencia",
    "control_proceso",
    "benford",
    "muestra_auditoria",
    "meta_analisis",
    "red_relaciones",
    "variante_anova",
    "variante_pareadas",
    "variante_una_muestra",
    "variante_tost",
    "variante_ancova",
    "variante_manova",
    "variante_logistica",
    "variante_poisson",
    "variante_moderacion",
    "variante_random_forest",
    "variante_icc",
    "variante_bland_altman",
    "variante_binomial",
    "variante_ab",
    "variante_mcnemar",
    "variante_intervalo_proporcion",
    "variante_arima",
    "variante_potencia",
    "comodin_factorial",
    "comodin_bayes",
    "comodin_mapa",
    # Resumir y detectar: trasladadas desde Trabajo ya nacidas en el
    # banco y piezas nuevas de esas familias.
    "ranking_top_n",
    "duplicados_estadisticos",
    "huecos_ausencia",
    "cambios_bruscos",
    "buscar_parecidos",
    "historico_cambios",
    "detectar_solapes",
    "repartir_total",
    "acumulado_media_movil",
    "consumo_entre_lecturas",
    "coste_receta_producto",
    "necesidades_fabricar_comprar",
    "organigrama_categorias",
    # Comparar, segmentar y texto y fechas: trasladadas desde Trabajo
    # ya nacidas en el banco y piezas nuevas de esas familias.
    "calcular_fechas",
    "comparar_cantidades",
    "vencimientos_caducidades",
    "segmentar_por_valor",
    "segmentar_por_comportamiento",
    "extraer_patrones",
)
TIPOS_PUERTO_BANCO = ("tabla", "cifra", "grafico", "texto")
# Como en Trabajo: un cable de tabla sale por la salida correcta
# (las filas que pasan) o por la incorrecta (las que la pieza dejó
# fuera, con su motivo), y a dos destinos duplica (copiar, por
# defecto) o reparte cada fila a un solo destino, por turnos.
SALIDAS_CABLE_BANCO = ("correcta", "error")
ESTADOS_PIEZA_BANCO = ("sin_configurar", "al_dia", "desactualizada", "error")


