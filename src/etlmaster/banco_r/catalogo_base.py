"""Catálogo de piezas del banco R: familias, orden y búsqueda."""

import json
import re
import unicodedata
from typing import Any

from etlmaster.dominio.constantes import MEDIDAS_INFORME
from etlmaster.dominio.piezas_trasladadas import TRASLADADAS_A_R

from .piezas_catalogo import CATALOGO_ESTADISTICO, COMODINES_ESTADISTICOS, VARIANTES_ESTADISTICAS

VERSION_PLANTILLAS_R = 3
# Semilla visible por defecto donde hay aleatoriedad (p simulado en
# contingencia y código tocado): la misma semilla y los mismos datos
# dan el mismo resultado; se puede cambiar en la pieza.
SEMILLA_DEFECTO = 20261213
MAX_CODIGO_R_EDITADO = 20_000
# Piezas cuyo código R se puede tocar: entra una tabla y sale una
# tabla o resultado. «Elegir tabla» (origen), «Gráfico» (sale un
# gráfico) y «Texto con huecos» (sale texto) enseñan su código, pero
# no se editan aquí porque su salida no es tabla/cifra.
TIPOS_CODIGO_R_EDITABLE = (
    "mi_codigo_r",
    *(e["id"] for e in CATALOGO_ESTADISTICO + VARIANTES_ESTADISTICAS + COMODINES_ESTADISTICOS),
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
    # Resumir y detectar de una tabla: su código R se puede tocar.
    # Las de dos tablas lo enseñan con «datos» y «datos_2» para
    # seguir en RStudio; aquí no se edita porque el motor recibe
    # una sola tabla.
    "repartir_total",
    "consumo_entre_lecturas",
    "organigrama_categorias",
    "acumulado_media_movil",
    "historico_cambios",
    "detectar_solapes",
    "ranking_top_n",
    "duplicados_estadisticos",
    "huecos_ausencia",
    "cambios_bruscos",
    # Comparar, segmentar y texto y fechas de una tabla: su código R
    # se puede tocar. «Comparar esperado y real» puede recibir dos
    # tablas y lo enseña con «datos» y «datos_2», sin editar aquí.
    "calcular_fechas",
    "vencimientos_caducidades",
    "segmentar_por_valor",
    "segmentar_por_comportamiento",
    "extraer_patrones",
)
METODOS_CONTINGENCIA = ("auto", "chi_cuadrado", "fisher")
METODOS_CORRELACION = ("ambos", "pearson", "spearman")
TIPOS_GRAFICO_INVESTIGACION = (
    "dispersion_recta",
    "residuos",
    "histograma",
    "densidad",
    "caja_grupo",
    "violin",
    "serie_prevision",
)

# Palabras vacías en español de «Contar palabras repetidas»: visibles en
# la pieza (campo editable) y en su código R, nunca escondidas. Se
# comparan sin acentos ni mayúsculas, como las palabras contadas.
PALABRAS_VACIAS_ES = (
    "a",
    "al",
    "algo",
    "algunas",
    "algunos",
    "ante",
    "antes",
    "como",
    "con",
    "contra",
    "cual",
    "cuando",
    "de",
    "del",
    "desde",
    "donde",
    "durante",
    "e",
    "el",
    "ella",
    "ellas",
    "ellos",
    "en",
    "entre",
    "era",
    "es",
    "esa",
    "esas",
    "ese",
    "eso",
    "esos",
    "esta",
    "estas",
    "este",
    "esto",
    "estos",
    "está",
    "están",
    "fue",
    "ha",
    "han",
    "hasta",
    "hay",
    "la",
    "las",
    "le",
    "les",
    "lo",
    "los",
    "más",
    "me",
    "mi",
    "mis",
    "mucho",
    "muy",
    "ni",
    "no",
    "nos",
    "nuestra",
    "nuestro",
    "o",
    "os",
    "otra",
    "otras",
    "otro",
    "otros",
    "para",
    "pero",
    "poco",
    "por",
    "porque",
    "que",
    "qué",
    "quien",
    "quienes",
    "se",
    "si",
    "sí",
    "sin",
    "sobre",
    "su",
    "sus",
    "también",
    "te",
    "tiene",
    "tienen",
    "tu",
    "tus",
    "un",
    "una",
    "unas",
    "uno",
    "unos",
    "y",
    "ya",
    "yo",
)


def _campo_banco(clave, etiqueta, tipo, defecto, ayuda, **extra):
    """Campo configurable genérico, la misma forma que el resto del banco.

    La interfaz ya pinta estos campos sin saber estadística: columna,
    seleccion (opciones texto u objeto valor/etiqueta), numero y texto.
    """
    campo = {
        "clave": clave,
        "etiqueta": etiqueta,
        "tipo": tipo,
        "opciones": (),
        "defecto": defecto,
        "ayuda": ayuda,
        "requerido": True,
        "rol": "cualquiera",
    }
    campo.update(extra)
    return campo


# Catálogo de piezas como datos extensibles. «vivo» = resultado barato
# que se recalcula al cambiar parámetros; la pieza cara (comparar
# grupos, modelo R) espera a «Ejecutar hasta aquí» / ejecutar todo.
CATALOGO_PIEZAS: tuple[dict[str, Any], ...] = (
    {
        "id": "elegir_tabla",
        "titulo": "Elegir tabla",
        "descripcion": "Parte de una de tus salidas de Trabajo.",
        "entradas": [],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Entrada de la mesa",
        "codigo_r_editable": False,
    },
    {
        "id": "filtrar",
        "titulo": "Filtrar",
        "descripcion": "quedarte con unas filas",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Partir de una tabla",
        "codigo_r_editable": True,
    },
    {
        "id": "agrupar_resumir",
        "titulo": "Agrupar y resumir con cálculo",
        "descripcion": "Agrupa y resume con media, mediana, percentiles, media ponderada y porcentajes.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
    },
    {
        "id": "descriptivos",
        "titulo": "Resumir una columna",
        "descripcion": "Media, mediana, dispersión, cuartiles y valores atípicos de una columna.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
    },
    {
        "id": "frecuencias",
        "titulo": "Contar valores y proporciones",
        "descripcion": "Cuántas veces sale cada valor y qué parte del total es.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
    },
    {
        "id": "palabras_repetidas",
        "titulo": "Contar palabras repetidas",
        "descripcion": "Qué palabras se repiten en textos y en cuántas respuestas sale cada una.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Texto y fechas",
        "codigo_r_editable": True,
        "palabras_clave": "texto palabras repetidas frecuencia respuestas comentarios",
        "campos": (
            _campo_banco(
                "columna_texto",
                "Columna de texto",
                "columna",
                None,
                "La columna con las respuestas o comentarios que quieres contar.",
                rol="cualquiera",
            ),
            _campo_banco(
                "top_n",
                "Cuántas palabras enseñar",
                "numero",
                20,
                "Las más repetidas primero; la cifra dice cuántas distintas hay en total.",
                minimo=1,
                maximo=500,
                entero=True,
            ),
            _campo_banco(
                "minimo_letras",
                "Mínimo de letras por palabra",
                "numero",
                3,
                "Las palabras más cortas que esto no se cuentan y quedan contadas aparte.",
                minimo=1,
                maximo=30,
                entero=True,
            ),
            _campo_banco(
                "quitar_vacias",
                "Quitar palabras vacías (de, la, que…)",
                "seleccion",
                "si",
                "Sin quitarlas, «de» y «la» tapan lo que de verdad se repite.",
                opciones=(
                    {"valor": "si", "etiqueta": "Sí, quitarlas"},
                    {"valor": "no", "etiqueta": "No, contarlas también"},
                ),
            ),
            _campo_banco(
                "palabras_vacias",
                "Palabras vacías que se quitan (separadas por comas)",
                "texto",
                ", ".join(PALABRAS_VACIAS_ES),
                "La lista entera, a la vista: añade o quita las tuyas.",
                requerido=False,
            ),
        ),
        "avisos_interpretacion": (
            "Cuenta palabras tal cual se escriben (sin mayúsculas ni "
            "acentos): no lematiza, así que «corre» y «corriendo» son "
            "palabras distintas, y no entiende negaciones: «no me gusta» "
            "cuenta «gusta» igual.",
        ),
    },
    {
        "id": "comparar_grupos",
        "titulo": "Comparar grupos",
        "descripcion": "Si dos grupos difieren, con los supuestos comprobados.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "comparacion",
        "familia": "Comparar",
        "codigo_r_editable": True,
    },
    {
        "id": "contingencia",
        "titulo": "Cruzar dos categorías y contrastar su asociación",
        "descripcion": "Tabla cruzada de dos columnas y si dependen una de otra.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "tabla",
        "familia": "Relacionar",
        "codigo_r_editable": True,
    },
    {
        "id": "correlacion",
        "titulo": "Medir la relación entre dos columnas",
        "descripcion": "Si dos cantidades suben y bajan a la vez, y cuánto.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "tabla",
        "familia": "Relacionar",
        "codigo_r_editable": True,
    },
    {
        "id": "regresion",
        "titulo": "Explicar una columna con otras (regresión lineal)",
        "descripcion": "Cuánto explica cada columna de la que quieres entender.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "tabla",
        "familia": "Relacionar",
        "codigo_r_editable": True,
    },
    {
        "id": "curva_roc",
        "titulo": "Medir el acierto de una puntuación (curva ROC)",
        "descripcion": "Qué tan bien separa una puntuación el sí del no, y con qué corte.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
            {"puerto": "grafico", "tipo": "grafico"},
        ],
        "vivo": False,
        "resultado_dashboard": "grafico",
        "familia": "Prever",
        "codigo_r_editable": True,
        "palabras_clave": "roc auc curva umbral sensibilidad especificidad clasificar puntuacion",
        "campos": (
            _campo_banco(
                "columna_realidad",
                "Columna de la realidad (sí/no)",
                "columna",
                None,
                "Lo que de verdad pasó, con dos valores distintos.",
                rol="binaria",
            ),
            _campo_banco(
                "valor_si",
                "Valor que cuenta como «sí»",
                "texto",
                "",
                "Escríbelo tal cual sale en la columna, por ejemplo «sí» o «1».",
            ),
            _campo_banco(
                "columna_puntuacion",
                "Columna de puntuación",
                "columna",
                None,
                "El número que ordena: probabilidad, nota, riesgo… cualquier puntuación.",
                rol="numerica",
            ),
            _campo_banco(
                "direccion",
                "¿Una puntuación mayor apunta al «sí»?",
                "seleccion",
                "mayor_es_si",
                "Si menor puntuación significa más «sí», invierte la dirección aquí.",
                opciones=(
                    {"valor": "mayor_es_si", "etiqueta": "Mayor puntuación, más «sí»"},
                    {"valor": "menor_es_si", "etiqueta": "Menor puntuación, más «sí»"},
                ),
            ),
            _campo_banco(
                "umbral",
                "Umbral (vacío = sugerencia de Youden)",
                "texto",
                "",
                "Desde qué puntuación cuentas «sí». Vacío: se sugiere el de Youden, declarado.",
                requerido=False,
            ),
            _campo_banco(
                "nivel_confianza",
                "Nivel de confianza del intervalo",
                "numero",
                0.95,
                "0,95 es lo habitual. El intervalo del AUC lo da R (DeLong).",
                minimo=0.5,
                maximo=0.999,
            ),
            _campo_banco(
                "mismos_datos",
                "¿La puntuación viene de un modelo ajustado con estos mismos datos?",
                "seleccion",
                "no",
                "Si es así, el AUC sale optimista: el modelo ya vio estas filas.",
                opciones=(
                    {"valor": "no", "etiqueta": "No, viene de otra parte"},
                    {"valor": "si", "etiqueta": "Sí, de un modelo con estos datos"},
                ),
            ),
        ),
        "avisos_interpretacion": (
            "AUC 0,5 es azar y 1 es separación perfecta en estas filas; "
            "el umbral de Youden es una sugerencia (equilibra "
            "sensibilidad y especificidad), no una orden: el coste de "
            "cada error lo pones tú.",
        ),
    },
    {
        "id": "serie_temporal",
        "titulo": "Prever una serie en el tiempo",
        "descripcion": (
            "Tendencia, estacionalidad, media móvil y previsión con su margen."
        ),
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "grafico",
        "familia": "Prever",
        "codigo_r_editable": True,
    },
    {
        "id": "grafico_investigacion",
        "titulo": "Dibujar un gráfico de diagnóstico",
        "descripcion": "Dispersión con recta, residuos, histograma, caja por grupo y serie con previsión.",
        "palabras_clave": (
            "violin caja histograma densidad residuos dispersion recta "
            "serie prevision distribucion grupo"
        ),
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "grafico", "tipo": "grafico"}],
        "vivo": True,
        "resultado_dashboard": "grafico",
        "familia": "Gráficos y texto",
        "codigo_r_editable": False,
    },
    {
        "id": "mi_codigo_r",
        "titulo": "Mi código R",
        "descripcion": "Paso avanzado: tu código R, datos → resultado.",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "tabla",
        "familia": "Avanzado",
        "codigo_r_editable": True,
        "avanzado": True,
    },
    {
        "id": "grafico",
        "titulo": "Dibujar un gráfico",
        "descripcion": "Barras, línea, área, dispersión, tarta y demás gráficos de presentación.",
        "palabras_clave": (
            "tarta rosquilla circular piramide area embudo cascada "
            "mapa calor horizontales apiladas agrupadas barras linea dispersion"
        ),
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "grafico", "tipo": "grafico"}],
        "vivo": True,
        "resultado_dashboard": "grafico",
        "familia": "Gráficos y texto",
        "codigo_r_editable": False,
    },
    {
        "id": "texto_huecos",
        "titulo": "Escribir texto con cifras",
        "descripcion": "Texto con huecos que se rellenan con tus cifras, como «subió un {x} %».",
        "entradas": [{"puerto": "cifra", "tipo": "cifra", "multiple": True}],
        "salidas": [{"puerto": "texto", "tipo": "texto"}],
        "vivo": True,
        "resultado_dashboard": "texto",
        "familia": "Gráficos y texto",
        "codigo_r_editable": False,
    },
    {
        "id": "salida_dashboard",
        "titulo": "Salida a Dashboard",
        "descripcion": "Conéctale los informes, gráficos y tablas que quieras ver en el Dashboard y pulsa «▶ Ejecutar banco»: al terminar ya están allí, una tarjeta por pieza. Es la única salida: desde el Dashboard se exporta a PDF, HTML o PNG.",
        "palabras_clave": "salida dashboard enviar informe entregar exportar",
        "entradas": [
            {"puerto": "tabla", "tipo": "tabla", "multiple": True},
            {"puerto": "grafico", "tipo": "grafico", "multiple": True},
            {"puerto": "texto", "tipo": "texto", "multiple": True},
            {"puerto": "cifra", "tipo": "cifra", "multiple": True},
        ],
        "salidas": [],
        "vivo": True,
        "resultado_dashboard": "informe",
        "familia": "Salida",
        "codigo_r_editable": False,
    },
    {
        "id": "repartir_total",
        "titulo": "Repartir un total",
        "descripcion": "Reparte un importe entre las filas según el peso de cada una.",
        "palabras_clave": "repartir prorrateo total peso parte",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columnas_grupo', 'Repartir por separado para cada valor de…', "columnas", (), 'Opcional. Por ejemplo el centro o el mes: cada grupo reparte su propio total entre sus filas y un peso de un grupo nunca cuenta en otro. Vacío: todas las filas reparten el mismo total.', requerido=False, minimo=0),
            _campo_banco('columna_peso', 'Peso de cada fila', "columna", None, 'Según qué se reparte: metros, horas, ventas, importe de la línea… Quien tenga el doble de peso recibe el doble de parte.', requerido=True),
            _campo_banco('origen_total', 'De dónde sale el total a repartir', "seleccion", 'fijo', 'Fijo: el mismo total para todas las filas (o para cada grupo, si agrupas). Columna: cada grupo reparte el total que traiga en esa columna, repetido en sus filas; si dentro de un grupo hay totales distintos, es un conflicto y esas filas van a error con el motivo.', requerido=True, opciones=({"valor": 'fijo', "etiqueta": 'un importe fijo que escribo'}, {"valor": 'columna', "etiqueta": 'una columna con el total de cada grupo'},)),
            _campo_banco('total_fijo', 'Importe total a repartir', "texto", None, 'Solo si el total es fijo. Por ejemplo 100, 1.234,56 o -250,00 para repartir un abono. Se reparte al céntimo: si trae más decimales, se redondea al céntimo y el aviso lo dice.', requerido=False),
            _campo_banco('columna_total', 'Columna con el total de cada grupo', "columna", None, 'Solo si el total viene en una columna. Debe traer el mismo total en todas las filas del grupo (por ejemplo, traído con «Buscar en otra tabla» desde la tabla de centros). Vacío: sin columna de total: uso el importe fijo.', requerido=False),
            _campo_banco('nombre_parte', 'Nombre de la columna con la parte', "texto", 'parte del total', 'Por ejemplo «coste repartido». A su lado salen también su porcentaje y la explicación del reparto fila a fila.', requerido=True),
        ),
    },
    {
        "id": "consumo_entre_lecturas",
        "titulo": "Calcular consumo entre lecturas",
        "descripcion": "Añade el consumo de cada periodo entre lecturas de un contador.",
        "palabras_clave": "consumo contador lecturas periodo",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columnas_grupo', 'Un contador para cada valor de…', "columnas", (), 'Opcional. Por ejemplo el contador, el punto de suministro o la máquina: cada uno lleva su propia serie y una lectura nunca resta de otro. Vacío: toda la tabla es un solo contador.', requerido=False, minimo=0),
            _campo_banco('columna_fecha', 'Columna con la fecha de la lectura', "columna", None, 'Cuándo se tomó cada lectura. La salida sale ordenada por esta fecha dentro de cada contador.', requerido=True),
            _campo_banco('columna_lectura', 'Columna con la lectura acumulada', "columna", None, 'Lo que marca el contador en total: kWh acumulados, metros cúbicos, horas… El consumo es la diferencia entre lecturas seguidas.', requerido=True),
            _campo_banco('si_baja', 'Si una lectura es menor que la anterior', "seleccion", 'error', 'Un contador no baja solo. Error es lo seguro: la fila baja no entra y la siguiente resta de la última buena. Reinicio: el consumo del periodo es la lectura nueva entera. Vuelta: se suma lo que faltaba hasta el tope más la lectura nueva.', requerido=True, opciones=({"valor": 'error', "etiqueta": 'es un error: a la salida de error con su motivo'}, {"valor": 'reinicio', "etiqueta": 'se cambió el contador: empieza de cero'}, {"valor": 'vuelta', "etiqueta": 'dio la vuelta a sus dígitos (99999 → 00010)'},)),
            _campo_banco('tope_contador', 'Tope del contador si da la vuelta', "numero", 99999, 'Solo con la vuelta de dígitos: lo máximo que marca antes de volver a cero, por ejemplo 99999 en un contador de 5 dígitos o 9999,9 si lleva un decimal.', requerido=True),
        ),
    },
    {
        "id": "coste_receta_producto",
        "titulo": "Calcular el coste de una receta o producto",
        "descripcion": "Suma todo lo que cuelga de cada plato o producto, con sub-recetas.",
        "palabras_clave": "coste receta producto ingredientes escandallo",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": True, "max_tablas": 2}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": False,
        "campos": (
            _campo_banco('columna_padre', 'Columna del producto o plato', "columna", None, '', requerido=True),
            _campo_banco('columna_hijo', 'Columna del ingrediente o componente', "columna", None, '', requerido=True),
            _campo_banco('columna_cantidad', 'Columna de la cantidad por unidad', "columna", None, 'Cuánto ingrediente lleva una unidad del plato, por ejemplo 0,12 kg de pasta por plato. Vacío: 1 por cada uso.', requerido=False),
            _campo_banco('columna_unidad', 'Columna de la unidad de esa cantidad', "columna", None, 'kg, g, l, ml… Si la receta va en gramos y el precio en kilos, se convierte; mezclar sin declarar, a error. Vacío: sin unidad declarada.', requerido=False),
            _campo_banco('columna_merma', 'Columna de la merma (%)', "columna", None, 'Lo que se pierde al preparar: con 20 % de merma, para 0,8 kg útiles hay que tener 1 kg. Declarada, nunca escondida en la cantidad. Vacío: sin merma.', requerido=False),
            _campo_banco('columna_articulo_secundaria', 'Columna del artículo en la tabla de precios', "columna", None, '', requerido=True),
            _campo_banco('columna_precio_secundaria', 'Columna del precio de compra', "columna", None, 'Precio por unidad. Vacío en un semielaborado que se fabrica con su receta. Vacío: sin precios (solo receta).', requerido=False),
            _campo_banco('columna_unidad_secundaria', 'Columna de la unidad del artículo', "columna", None, 'La unidad en la que van el precio y la salida de la receta: la salsa se hace por litro, el queso se compra por kilo. Vacío: sin unidad declarada.', requerido=False),
            _campo_banco('columna_coste_propio_secundaria', 'Columna del coste propio por unidad', "columna", None, 'Mano de obra o coste añadido de fabricar una unidad, declarado aparte de los ingredientes. Vacío: sin coste propio.', requerido=False),
            _campo_banco('que_manda', 'Si algo tiene precio y también receta, manda…', "seleccion", 'calculado', 'Sumar los dos sería contar dos veces lo mismo.', requerido=True, opciones=({"valor": 'calculado', "etiqueta": 'la receta (coste calculado)'}, {"valor": 'comprado', "etiqueta": 'el precio de compra'},)),
            _campo_banco('alcance', 'Calcular el coste de…', "seleccion", 'productos', '', requerido=True, opciones=({"valor": 'productos', "etiqueta": 'los productos finales'}, {"valor": 'todos', "etiqueta": 'todo, también las sub-recetas'},)),
            _campo_banco('profundidad_maxima', 'Profundidad máxima (niveles)', "numero", 20, '', requerido=True),
        ),
    },
    {
        "id": "necesidades_fabricar_comprar",
        "titulo": "Calcular necesidades de fabricación y compra",
        "descripcion": "Explota la lista de materiales y descuenta lo que hay en almacén.",
        "palabras_clave": "necesidades fabricar comprar materiales almacen mrp",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": True, "max_tablas": 2}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": False,
        "campos": (
            _campo_banco('producto', 'Producto del pedido', "texto", '', '', requerido=True),
            _campo_banco('cantidad_pedida', 'Cantidad pedida', "numero", 1, '', requerido=True),
            _campo_banco('unidad_pedida', 'Unidad del pedido', "texto", '', 'Vacío: la unidad del artículo. Escríbela si pides en otra, por ejemplo docenas.', requerido=False),
            _campo_banco('columna_padre', 'Columna del producto', "columna", None, '', requerido=True),
            _campo_banco('columna_hijo', 'Columna del componente', "columna", None, '', requerido=True),
            _campo_banco('columna_cantidad', 'Columna de la cantidad por unidad', "columna", None, 'Vacío: 1 por cada uso.', requerido=False),
            _campo_banco('columna_unidad', 'Columna de la unidad de esa cantidad', "columna", None, 'Vacío: sin unidad declarada.', requerido=False),
            _campo_banco('columna_merma', 'Columna de la merma o desperdicio (%)', "columna", None, 'Vacío: sin merma.', requerido=False),
            _campo_banco('columna_articulo_secundaria', 'Columna del artículo en la tabla de almacén', "columna", None, '', requerido=True),
            _campo_banco('columna_almacen_secundaria', 'Columna de existencias en almacén', "columna", None, 'Vacío: sin almacén (todo a comprar).', requerido=False),
            _campo_banco('columna_unidad_secundaria', 'Columna de la unidad del artículo', "columna", None, 'Vacío: sin unidad declarada.', requerido=False),
            _campo_banco('columna_precio_secundaria', 'Columna del precio (para valorar lo que falta)', "columna", None, 'Vacío: sin valorar.', requerido=False),
            _campo_banco('descontar_almacen', 'Descontar el almacén en cada nivel', "seleccion", 'si', '', requerido=True, opciones=({"valor": 'si', "etiqueta": 'sí: lo que ya hay no se fabrica ni se compra'}, {"valor": 'no', "etiqueta": 'no: necesidad bruta de todo'},)),
            _campo_banco('alcance', 'Enseñar…', "seleccion", 'compradas', '', requerido=True, opciones=({"valor": 'compradas', "etiqueta": 'solo las piezas a comprar'}, {"valor": 'todo', "etiqueta": 'todo, también lo que se fabrica'},)),
            _campo_banco('profundidad_maxima', 'Profundidad máxima (niveles)', "numero", 20, '', requerido=True),
        ),
    },
    {
        "id": "organigrama_categorias",
        "titulo": "Calcular niveles y totales de una jerarquía",
        "descripcion": "Saca la ruta, el nivel y los totales que cuelgan de cada persona o categoría.",
        "palabras_clave": "organigrama jerarquia niveles categorias equipo",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columna_nombre', 'Columna de la persona o categoría', "columna", None, '', requerido=True),
            _campo_banco('columna_padre', 'Columna de quién depende (jefe o categoría madre)', "columna", None, 'Vacío en quien no depende de nadie: la raíz.', requerido=True),
            _campo_banco('columna_valor', 'Columna a sumar de lo que cuelga', "columna", None, 'Coste mensual de cada persona, ventas de cada categoría… Vacío: sin suma (solo ruta y conteos).', requerido=False),
            _campo_banco('suma_incluye_propio', 'La suma incluye…', "seleccion", 'si', '', requerido=True, opciones=({"valor": 'si', "etiqueta": 'a la persona y a todo su equipo'}, {"valor": 'no', "etiqueta": 'solo a los que cuelgan de ella'},)),
            _campo_banco('profundidad_maxima', 'Profundidad máxima (niveles)', "numero", 20, '', requerido=True),
        ),
    },
    {
        "id": "acumulado_media_movil",
        "titulo": "Acumulado y media móvil",
        "descripcion": "Añade el acumulado, la media reciente y la variación de cada fila.",
        "palabras_clave": "acumulado media movil variacion serie",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Prever",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columnas_grupo', 'Calcular por separado para cada valor de…', "columnas", (), 'Opcional. Por ejemplo la tienda o el cliente: cada grupo tiene su propio acumulado y su ventana, y una fila de un grupo nunca cuenta en otro. Vacío: toda la tabla es una sola serie.', requerido=False, minimo=0),
            _campo_banco('columna_fecha', 'Columna con la fecha de cada fila', "columna", None, 'El orden de la serie: el mes de las ventas o el día de las visitas. La salida sale ordenada por esta fecha dentro de cada grupo.', requerido=True),
            _campo_banco('columna_valor', 'Columna con el valor', "columna", None, 'Lo que se acumula y se promedia: ventas, visitas, horas… El acumulado, la suma y la media conservan su tipo.', requerido=True),
            _campo_banco('ventana_tipo', 'Ventana reciente', "seleccion", 'filas', 'Filas: la fila actual y las anteriores hasta completar el número, haya huecos o no. Días y meses: ventana de calendario que incluye el día o el mes actual; si falta un periodo no se inventa una fila a cero, cuenta solo lo que hay.', requerido=True, opciones=({"valor": 'filas', "etiqueta": 'las últimas filas'}, {"valor": 'dias', "etiqueta": 'los últimos días'}, {"valor": 'meses', "etiqueta": 'los últimos meses'},)),
            _campo_banco('ventana_n', 'Cuántas filas, días o meses', "numero", 3, 'Por ejemplo 3 para la media de los últimos 3 meses o 7 para los últimos 7 días. Al principio de la serie la ventana lleva las filas que haya.', requerido=True),
        ),
    },
    {
        "id": "buscar_parecidos",
        "titulo": "Buscar parecidos en otra tabla",
        "descripcion": "Propone la pareja más parecida de cada texto, con su parecido en %.",
        "palabras_clave": "parecidos fuzzy nombres parecido cruzar",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": True, "max_tablas": 2}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": False,
        "campos": (
            _campo_banco('columna_principal', 'Nombre o texto en la tabla principal', "columna", None, 'Por ejemplo el nombre tal como viene en el banco.', requerido=True),
            _campo_banco('columna_secundaria', 'Nombre o texto en la otra tabla', "columna", None, 'Por ejemplo el nombre en tu tabla de clientes.', requerido=True),
            _campo_banco('columnas_a_traer', 'Columnas a traer solo si es seguro', "columnas", (), 'Opcional. Solo se rellenan con estado «seguro»; en «revisar» y «sin pareja» quedan vacías para que nadie dé por buena una pareja dudosa.', requerido=False, minimo=0),
            _campo_banco('umbral', 'Parecido mínimo para proponer (%)', "numero", 85, '85 es un buen punto de partida. Súbelo si propone parejas que no son; bájalo si se le escapan nombres muy abreviados. «Seguro» exige además 90 % o más y que ningún otro candidato quede cerca del mejor (a menos de 5 puntos, o por encima del 90 % a 10 puntos o menos).', requerido=True),
        ),
    },
    {
        "id": "historico_cambios",
        "titulo": "Reconstruir el histórico de cambios",
        "descripcion": "Convierte fotos repetidas en una fila por versión, con desde y hasta.",
        "palabras_clave": "historico cambios versiones fotos vigencia",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columnas_clave', 'Columnas que identifican a cada uno', "columnas", (), 'Por ejemplo el código de cliente. Cada combinación distinta tiene su propio histórico.', requerido=True, minimo=1),
            _campo_banco('columnas_vigilar', 'Columnas que vigilar', "columnas", (), 'Opcional. Solo un cambio en estas columnas abre versión nueva. Vacío: todas menos la clave y la fecha.', requerido=False, minimo=0),
            _campo_banco('columna_fecha', 'Columna con la fecha de cada foto', "columna", None, 'La fecha en la que valían esos datos: el mes de la foto apilada o la fecha del cambio.', requerido=True),
            _campo_banco('si_desaparece', 'Si una clave desaparece de una foto', "seleccion", 'mantener', 'Solo tiene sentido si cada foto trae a todos: quien no está en la foto de febrero se da de baja en febrero. Si tus filas son solo cambios sueltos, déjalo en mantener.', requerido=True, opciones=({"valor": 'mantener', "etiqueta": 'dejar su versión vigente (puede ser un hueco)'}, {"valor": 'cerrar', "etiqueta": 'cerrarla como baja en esa fecha'},)),
        ),
    },
    {
        "id": "detectar_solapes",
        "titulo": "Detectar solapes",
        "descripcion": "Encuentra filas que se pisan en el tiempo dentro del mismo grupo.",
        "palabras_clave": "solapes turnos reservas pisarse tiempo",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco('columnas_grupo', 'Grupo dentro del que comparar', "columnas", (), 'Opcional. Solo se comparan filas del mismo grupo: la persona en turnos, la sala en reservas, el cliente en contratos. Vacío: todas las filas se comparan entre sí.', requerido=False, minimo=0),
            _campo_banco('columna_inicio', 'Cuándo empieza cada fila', "columna", None, 'Fecha, fecha con hora u hora del día del inicio: por ejemplo la entrada del turno o el primer día de la reserva.', requerido=True),
            _campo_banco('columna_fin', 'Cuándo termina cada fila', "columna", None, 'El momento en que termina. Terminar justo cuando otra empieza no es solape. Con horas del día, un fin anterior al inicio es del día siguiente (turno de noche). Vacío: sin columna de fin: uso la duración.', requerido=False),
            _campo_banco('columna_duracion', 'O cuánto dura cada fila', "columna", None, 'Alternativa al fin: duración en horas:minutos («7:30») o en minutos. El fin se calcula sumándola al inicio. Elige fin o duración, no las dos. Vacío: sin duración: uso la columna de fin.', requerido=False),
            _campo_banco('como_termina', 'Cómo leer la fecha de fin', "seleccion", 'termina_en_fin', 'Solo para fines que son fechas sin hora. Si una reserva «del 1 al 3» ocupa también el día 3, elige la segunda; si el 3 es el día de salida y ya puede entrar otra, deja la primera.', requerido=True, opciones=({"valor": 'termina_en_fin', "etiqueta": 'termina en el fin (el 3 ya está libre)'}, {"valor": 'fin_incluido', "etiqueta": 'el fin es el último día incluido (el 3 también ocupa)'},)),
            _campo_banco('modo', 'Qué sacar', "seleccion", 'todas', '«Todas» conserva tus columnas y añade «nº de solapes», «solapa con» y el solape total. «Solo conflictos» saca una fila por pareja que se pisa, con desde y hasta cuándo y cuánto se pisan.', requerido=True, opciones=({"valor": 'todas', "etiqueta": 'todas las filas, marcadas con sus solapes'}, {"valor": 'solo_conflictos', "etiqueta": 'solo las parejas que se pisan'},)),
            _campo_banco('columnas_identificar', 'Columnas que identifican cada fila (solo en parejas)', "columnas", (), 'Opcional, para el modo de parejas: por ejemplo el código de reserva. Salen para las dos filas de la pareja, además del grupo y los números de fila.', requerido=False, minimo=0),
        ),
    },
    {
        "id": "ranking_top_n",
        "titulo": "Ordenar en ranking y quedarse con los primeros",
        "descripcion": "Puesto de cada fila por grupo y los primeros N, con su parte del total.",
        "palabras_clave": "ranking top primeros mejores mayores puesto",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Resumir",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columnas_grupo", "Ranking por separado para cada valor de…", "columnas", (), "Opcional. Por ejemplo la sede: cada sede tiene su propio ranking. Vacío: un solo ranking de toda la tabla.", requerido=False, minimo=0),
            _campo_banco("columna_valor", "Columna que ordena el ranking", "columna", None, "El número por el que se ordena: ventas, importe, nota…", requerido=True),
            _campo_banco("cantidad", "Cuántos primeros quedarse (N)", "numero", 10, "Se quedan las filas con puesto hasta N; si hay empate en el corte, entran todas las empatadas y el aviso lo dice.", requerido=True, minimo=1, entero=True),
            _campo_banco("sentido", "Los primeros son…", "seleccion", "mayores", "Mayores: el puesto 1 es el valor más alto. Menores: el puesto 1 es el más bajo.", requerido=True, opciones=({"valor": "mayores", "etiqueta": "los valores mayores"}, {"valor": "menores", "etiqueta": "los valores menores"},)),
        ),
    },
    {
        "id": "duplicados_estadisticos",
        "titulo": "Detectar duplicados con criterio estadístico",
        "descripcion": "Filas con la misma clave y un valor parecido: duplicados probables, sin borrar nada.",
        "palabras_clave": "duplicados probables parecidos repetidos criterio",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columnas_clave", "Columnas que identifican a cada uno", "columnas", (), "Por ejemplo el cliente o el documento: solo se comparan filas con la misma clave.", requerido=True, minimo=1),
            _campo_banco("columna_valor", "Columna del valor que se compara", "columna", None, "El importe o cantidad que, si casi coincide en la misma clave, huele a duplicado.", requerido=True),
            _campo_banco("tolerancia", "Parecido del valor: tolerancia (%)", "numero", 5, "Dos valores de la misma clave se consideran el mismo si se diferencian como mucho este porcentaje del mayor. 0: solo valores idénticos.", requerido=True, minimo=0),
        ),
    },
    {
        "id": "huecos_ausencia",
        "titulo": "Detectar huecos y patrones de ausencia",
        "descripcion": "Cuántos vacíos tiene cada columna, qué parte es y si se concentran en un grupo.",
        "palabras_clave": "huecos vacios ausencia faltan nulos patron",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columnas", "Columnas que mirar", "columnas", (), "Opcional. Vacío: se miran todas las columnas de la tabla.", requerido=False, minimo=0),
            _campo_banco("columnas_grupo", "Separar por grupo", "columnas", (), "Opcional. Por ejemplo la sede: los huecos se cuentan también dentro de cada grupo para ver si se concentran.", requerido=False, minimo=0),
        ),
    },
    {
        "id": "cambios_bruscos",
        "titulo": "Detectar cambios bruscos en una serie",
        "descripcion": "Variación de cada fila contra la anterior y aviso si el salto alcanza tu umbral.",
        "palabras_clave": "cambios bruscos saltos serie variacion subida bajada",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Detectar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columnas_grupo", "Serie por separado para cada valor de…", "columnas", (), "Opcional. Por ejemplo la tienda: cada una lleva su serie y un salto nunca se mide contra otra tienda. Vacío: toda la tabla es una sola serie.", requerido=False, minimo=0),
            _campo_banco("columna_tiempo", "Columna con la fecha de cada fila", "columna", None, "El orden de la serie: el mes de las ventas o el día de las visitas.", requerido=True),
            _campo_banco("columna_valor", "Columna con el valor", "columna", None, "Lo que puede saltar: ventas, visitas, precio…", requerido=True),
            _campo_banco("umbral", "Salto que cuenta como brusco (%)", "numero", 50, "Un cambio es brusco si la variación contra la fila anterior alcanza este porcentaje, suba o baje.", requerido=True, minimo=0),
        ),
    },
    {
        "id": "comparar_cantidades",
        "titulo": "Comparar esperado y real",
        "descripcion": "Añade la diferencia, su porcentaje y si cuadra dentro de tu tolerancia.",
        "palabras_clave": "arqueo esperado real diferencia cuadra tolerancia descuadre conciliar",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": True, "min_tablas": 1, "max_tablas": 2}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Comparar",
        "codigo_r_editable": False,
        "campos": (
            _campo_banco("columna_esperada", "Cantidad esperada", "columna", None, "Lo que debería haber: la caja según el programa, el importe de la factura, el stock teórico. Va en la primera tabla que conectes.", requerido=True),
            _campo_banco("columna_real", "Cantidad real", "columna", None, "Lo que hay de verdad: la caja contada, lo cobrado, el stock contado. Si conectas una segunda tabla, esta columna se busca en ella emparejando por la clave.", requerido=True),
            _campo_banco("columnas_clave", "Columnas que emparejan las dos tablas", "columnas", (), "Solo si conectas dos tablas: por ejemplo el concepto o el código, igual en las dos. Vacío: lo esperado y lo real están en la misma tabla.", requerido=False, minimo=0),
            _campo_banco("tolerancia_centimos", "Tolerancia de redondeo (céntimos)", "numero", 1, "Diferencias de hasta estos céntimos se dan por buenas como redondeo, pero quedan escritas en la columna de diferencia y sumadas en el aviso. 0: solo cuadra lo exacto.", requerido=True, minimo=0),
            _campo_banco("tolerancia_porcentaje", "Tolerancia en porcentaje de lo esperado", "numero", 0, "Opcional, para cantidades grandes: 0,5 perdona hasta un 0,5 % de lo esperado. Se suma a la de céntimos: basta que la diferencia entre en una de las dos. Si lo esperado es cero, esta no perdona nada.", requerido=False, minimo=0),
        ),
    },
    {
        "id": "segmentar_por_valor",
        "titulo": "Segmentar por valor",
        "descripcion": "Parte las filas en segmentos según su valor: bajo, medio y alto, o por tus cortes.",
        "palabras_clave": "segmentar valor clientes importe bajo medio alto cuantiles cortes",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}, {"puerto": "cifra", "tipo": "cifra"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Segmentar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columna_valor", "Columna con el valor", "columna", None, "El importe o cantidad que manda: lo que gasta cada cliente, las ventas de cada tienda…", requerido=True),
            _campo_banco("metodo", "Cómo partir en segmentos", "seleccion", "cuantiles", "Partes iguales: cada segmento lleva el mismo número de filas, según tus datos. Cortes que escribes: tú marcas los límites, por ejemplo clientes de más de 1.000 €.", requerido=True, opciones=({"valor": "cuantiles", "etiqueta": "en partes iguales según tus datos"}, {"valor": "cortes", "etiqueta": "por cortes que escribo"},)),
            _campo_banco("numero_segmentos", "Número de segmentos", "numero", 3, "Solo en partes iguales. 3 es lo habitual: valor bajo, medio y alto.", requerido=True, minimo=2, maximo=10, entero=True),
            _campo_banco("cortes", "Cortes que separan los segmentos", "texto", "", "Solo con tus cortes, separados por comas: «100, 500» hace tres segmentos, hasta 100, de 100 a 500 y más de 500.", requerido=False),
        ),
    },
    {
        "id": "segmentar_por_comportamiento",
        "titulo": "Segmentar por comportamiento",
        "descripcion": "Si cada cliente o grupo crece, se mantiene o cae, comparando su primera y su segunda mitad.",
        "palabras_clave": "segmentar comportamiento crece cae clientes tendencia mitad",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}, {"puerto": "cifra", "tipo": "cifra"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Segmentar",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columnas_grupo", "Un comportamiento para cada valor de…", "columnas", (), "Por ejemplo el cliente o la tienda: cada uno se compara consigo mismo, primera mitad contra segunda. Vacío: toda la tabla es un solo grupo.", requerido=False, minimo=0),
            _campo_banco("columna_fecha", "Columna con la fecha de cada fila", "columna", None, "El orden en el tiempo: el mes de las compras o el día de las visitas.", requerido=True),
            _campo_banco("columna_valor", "Columna con el valor", "columna", None, "Lo que puede crecer o caer: importe, visitas, pedidos…", requerido=True),
            _campo_banco("umbral", "Cambio que cuenta como crecer o caer (%)", "numero", 20, "Si la media de la segunda mitad supera a la de la primera en este porcentaje o más, crece; si cae en este porcentaje o más, cae; entre medias, se mantiene.", requerido=True, minimo=0),
        ),
    },
    {
        "id": "calcular_fechas",
        "titulo": "Calcular con fechas",
        "descripcion": "Suma o resta días y cuenta los días entre dos fechas.",
        "palabras_clave": "fechas dias entre sumar restar plazo vencimiento antiguedad fin de mes",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Texto y fechas",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columna", "Columna de fecha", "columna", None, "La fecha de partida: la de la factura, la del pedido, la de alta…", requerido=True),
            _campo_banco("operacion", "Qué calcular", "seleccion", "sumar_dias", "Sumar días da la fecha de vencimiento; días entre dos fechas da el plazo real; días hasta hoy dice cuánto lleva algo, por ejemplo una factura vencida.", requerido=True, opciones=({"valor": "sumar_dias", "etiqueta": "sumar días"}, {"valor": "restar_dias", "etiqueta": "restar días"}, {"valor": "dias_entre", "etiqueta": "días entre dos fechas"}, {"valor": "dias_hasta_hoy", "etiqueta": "días desde la fecha hasta hoy"}, {"valor": "fin_de_mes", "etiqueta": "último día del mes"},)),
            _campo_banco("cantidad", "Cuántos días", "numero", 30, "Solo para sumar o restar días.", requerido=False, entero=True),
            _campo_banco("columna_hasta", "Fecha hasta (días entre)", "columna", None, "Solo para días entre dos fechas: la fecha final, por ejemplo la de entrega. Vacío: sin segunda fecha.", requerido=False),
            _campo_banco("nueva_columna", "Nombre de la columna nueva", "texto", "", "Vacío: un nombre según el cálculo.", requerido=False),
        ),
    },
    {
        "id": "vencimientos_caducidades",
        "titulo": "Calcular días hasta el vencimiento",
        "descripcion": "Añade los días que quedan y el estado de cada vencimiento.",
        "palabras_clave": "vencimientos caducidades dias quedan vence renovar seguros contratos",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Texto y fechas",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columna", "Columna con la fecha de vencimiento", "columna", None, "La fecha en que caduca o vence cada fila.", requerido=True),
            _campo_banco("fecha_referencia", "Fecha de referencia (vacío: hoy)", "texto", "", "Vacío: hoy en España. O escribe una fecha, por ejemplo 31/12/2026, para ver cómo estará la lista ese día.", requerido=False),
            _campo_banco("umbral_urgente", "«Vence muy pronto» hasta (días)", "numero", 7, "Vence en estos días o menos: «vence muy pronto».", requerido=True, minimo=0, entero=True),
            _campo_banco("umbral_proximo", "«Próximo» hasta (días)", "numero", 30, "Vence en estos días o menos, sin ser muy pronto: «próximo». Más allá: «vigente».", requerido=True, minimo=0, entero=True),
            _campo_banco("ordenar_urgencia", "Ordenar por urgencia", "seleccion", "si", "Lo más vencido primero y lo sin fecha al final. Si no, se respeta el orden que traían.", requerido=True, opciones=({"valor": "si", "etiqueta": "sí, lo más vencido primero"}, {"valor": "no", "etiqueta": "no, respetar el orden que traían"},)),
        ),
    },
    {
        "id": "extraer_patrones",
        "titulo": "Extraer patrones de un texto",
        "descripcion": "Saca de cada texto el correo, el teléfono, el importe, la fecha o la referencia que lleve dentro.",
        "palabras_clave": "extraer patrones texto correo telefono importe fecha referencia codigo postal",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}, {"puerto": "cifra", "tipo": "cifra"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": "Texto y fechas",
        "codigo_r_editable": True,
        "campos": (
            _campo_banco("columna_texto", "Columna de texto", "columna", None, "La columna con los textos donde buscar: notas, correos, descripciones…", requerido=True),
            _campo_banco("patron", "Qué patrón extraer", "seleccion", "correo", "Se extrae la primera coincidencia de cada texto y se cuenta cuántas hay. Sin coincidencia, la celda queda vacía y contada.", requerido=True, opciones=({"valor": "correo", "etiqueta": "correo electrónico"}, {"valor": "telefono", "etiqueta": "teléfono"}, {"valor": "codigo_postal", "etiqueta": "código postal"}, {"valor": "importe", "etiqueta": "importe en euros"}, {"valor": "fecha", "etiqueta": "fecha (día/mes/año)"}, {"valor": "referencia", "etiqueta": "referencia (letras y números)"}, {"valor": "propio", "etiqueta": "un patrón que escribo yo"},)),
            _campo_banco("patron_propio", "Tu patrón", "texto", "", "Solo con tu patrón: una expresión regular, por ejemplo «[A-Z]{3}-\\d{4}». Si no vale, te lo digo en llano y no se extrae nada a medias.", requerido=False),
            _campo_banco("nombre_columna", "Nombre de la columna nueva", "texto", "", "Vacío: un nombre según el patrón, por ejemplo «correo extraído».", requerido=False),
        ),
    },
)

# Piezas, variantes y comodines estadísticos del catálogo.
_TODAS_PIEZAS = (
    CATALOGO_PIEZAS + CATALOGO_ESTADISTICO
    + VARIANTES_ESTADISTICAS + COMODINES_ESTADISTICOS
)
# Familias del catálogo por oficio: la entrada de la mesa
# primero, las ocho familias de cálculo en su orden y lo avanzado
# al final. Cada pieza se nombra por lo que hace, nunca como
# pregunta de negocio; las preguntas viven en el buscador.
_ORDEN_FAMILIA = {
    familia: i
    for i, familia in enumerate(
        (
            "Entrada de la mesa",
            "Resumir",
            "Detectar",
            "Relacionar",
            "Prever",
            "Comparar",
            "Segmentar",
            "Texto y fechas",
            "Gráficos y texto",
            "Salida",
            "Avanzado",
        )
    )
}
# La palabra técnica que la gente ya busca sigue encontrando su pieza
# aunque el nombre visible ahora diga lo que hace.
_PALABRAS_CLAVE_BUSQUEDA = {
    "descriptivos": "descriptivos atipicos raros cuartiles dispersion",
    "frecuencias": "frecuencias proporciones porcentaje valores",
    "contingencia": "contingencia chi cuadrado fisher categorias cruzada",
    "correlacion": "correlacion pearson spearman relacion",
    "serie_temporal": "serie temporal tendencia estacionalidad prevision",
    "clustering": "clustering segmentos parecidos grupos",
    "agrupar_densidad": "dbscan densidad ruido grupos cercanos cadena atipicos",
    "mide_bien": "fiabilidad alfa escala mide bien",
    "supervivencia": "supervivencia kaplan meier cox dura",
    "control_proceso": "control proceso estabilidad tolerancia capacidad",
    "benford": "benford digitos importes auditoria",
    "meta_analisis": "meta analisis estudios juntar",
    "mediacion": "mediacion pasa por efecto indirecto",
    "arbol_decision": "arbol decision reglas cascada probabilidad predecir clasificar",
    "pca": "pca componentes resumir columnas",
}
for _pieza_clave in _TODAS_PIEZAS:
    _extra_clave = _PALABRAS_CLAVE_BUSQUEDA.get(_pieza_clave["id"])
    if _extra_clave:
        _pieza_clave["palabras_clave"] = (
            str(_pieza_clave.get("palabras_clave") or "") + " " + _extra_clave
        ).strip()
del _pieza_clave, _extra_clave
# «Filtrar» desaparece del catálogo visible de R: filtrar es
# oficio de Trabajo. Su entrada queda como tipo interno en _POR_ID,
# igual que las demás trasladadas, para que una pieza guardada abra
# y ejecute igual que antes.
CATALOGO_PIEZAS = tuple(
    sorted(
        (p for p in _TODAS_PIEZAS if p["id"] != "filtrar"),
        key=lambda p: _ORDEN_FAMILIA[p["familia"]],
    )
)
TIPOS_ESTADISTICOS = frozenset(
    e["id"]
    for e in CATALOGO_ESTADISTICO + VARIANTES_ESTADISTICAS + COMODINES_ESTADISTICOS
)

_POR_ID = {pieza["id"]: pieza for pieza in _TODAS_PIEZAS}
# Piezas trasladadas desde Trabajo en un flujo guardado: existen como
# tipo interno con sus puertos para que una definición migrada abra,
# valide y ejecute, pero no entran en CATALOGO_PIEZAS: el catálogo
# visible no cambia hasta que cada una nazca en el banco R.
for _id_trasladada, _datos_trasladada in TRASLADADAS_A_R.items():
    if _id_trasladada in _POR_ID:
        # Ya nació en el banco R: manda su entrada visible
        # del catálogo, con sus campos y su familia.
        continue
    _POR_ID[_id_trasladada] = {
        "id": _id_trasladada,
        "titulo": _datos_trasladada["titulo"],
        "descripcion": "pieza guardada trasladada desde Trabajo",
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": True}],
        "salidas": [{"puerto": "tabla", "tipo": "tabla"}],
        "vivo": True,
        "resultado_dashboard": "tabla",
        "familia": _datos_trasladada["familia"],
        "codigo_r_editable": False,
        "trasladada": True,
    }
del _id_trasladada, _datos_trasladada

OPERADORES_FILTRO = (
    "igual",
    "distinto",
    "mayor",
    "mayor_igual",
    "menor",
    "menor_igual",
    "contiene",
    "vacio",
    "no_vacio",
)
# Todas las medidas que antes calculaba el formulario de informes
# debajo del banco: ahora son esta pieza, con el
# mismo cálculo (``informes.calcular_informe``) para que la cifra de
# la pieza y la de un informe guardado de antes coincidan. Las
# medidas viejas de la pieza («total», «cuenta») siguen valiendo en
# piezas ya guardadas y se traducen a «sumar» y «contar».
MEDIDAS_AGRUPAR = MEDIDAS_INFORME
MEDIDAS_AGRUPAR_VIEJAS = {"total": "sumar", "cuenta": "contar"}
TIPOS_GRAFICO = (
    "barras",
    "barras_horizontales",
    "barras_apiladas",
    "barras_agrupadas",
    "linea",
    "area",
    "dispersion",
    "tarta",
    "rosquilla",
    "piramide",
    "embudo",
    "cascada",
    "mapa_calor",
)
# Tipos que separan por una tercera columna de grupo («columna_grupo»):
# sin ella no hay dos series que enfrentar, apilar o cruzar.
TIPOS_GRAFICO_CON_GRUPO = ("piramide", "mapa_calor", "barras_apiladas", "barras_agrupadas")
NOMBRES_TIPO_GRAFICO = {
    "barras": "barras",
    "barras_horizontales": "barras horizontales",
    "barras_apiladas": "barras apiladas",
    "barras_agrupadas": "barras agrupadas",
    "linea": "línea",
    "area": "área",
    "dispersion": "dispersión",
    "tarta": "tarta",
    "rosquilla": "rosquilla",
    "piramide": "pirámide",
    "embudo": "embudo",
    "cascada": "cascada",
    "mapa_calor": "mapa de calor",
    "violin": "violín por grupo",
    "curva_roc": "curva ROC",
}


TIPOS_RESUMIR_DETECTAR = (
    "repartir_total",
    "consumo_entre_lecturas",
    "coste_receta_producto",
    "necesidades_fabricar_comprar",
    "organigrama_categorias",
    "acumulado_media_movil",
    "buscar_parecidos",
    "historico_cambios",
    "detectar_solapes",
    "ranking_top_n",
    "duplicados_estadisticos",
    "huecos_ausencia",
    "cambios_bruscos",
    # Comparar, segmentar y texto y fechas: piezas con campos del
    # catálogo, editor flotante genérico y código R generado propio.
    "comparar_cantidades",
    "calcular_fechas",
    "vencimientos_caducidades",
    "segmentar_por_valor",
    "segmentar_por_comportamiento",
    "extraer_patrones",
)


def _decimal_param(parametros: dict, clave: str, defecto: float) -> float:
    valor = parametros.get(clave)
    if valor in (None, ""):
        return defecto
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        return defecto


def _clave_palabra(palabra: str) -> str:
    """Palabra para contar: minúsculas y sin acentos, pero la ñ es ñ.

    «Árbol», «árbol» y «ARBOL» cuentan como la misma; «ano» y «año»
    no se funden, porque en español son palabras distintas.
    """
    protegida = palabra.casefold().replace("ñ", "\x00")
    descompuesta = unicodedata.normalize("NFD", protegida)
    sin_acentos = "".join(c for c in descompuesta if not unicodedata.combining(c))
    return sin_acentos.replace("\x00", "ñ")


_PATRON_PALABRA = re.compile(r"[^\W\d_]+", re.UNICODE)


_PATRON_HUECO = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _r_texto(valor: Any) -> str:
    """Texto como literal de R entre comillas dobles, escapado."""
    return json.dumps(str(valor), ensure_ascii=False)
