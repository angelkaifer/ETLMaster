"""Catálogo de piezas estadísticas: entradas, variantes y comodines."""

from typing import Any

SEMILLA_DEFECTO_ESTADISTICA = 20261213

# -- Campos configurables genéricos --------------------------------------
# tipo: columna | columnas | numero | texto | seleccion. «rol» guía la
# validación de la columna elegida (numerica, conteo, categorica,
# binaria, cualquiera) sin que la interfaz tenga que saber estadística.


def _campo(clave, etiqueta, tipo, defecto, ayuda, **extra):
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


def _col(clave, etiqueta, ayuda, rol="cualquiera", requerido=True):
    return _campo(clave, etiqueta, "columna", None, ayuda, rol=rol, requerido=requerido)


def _cols(clave, etiqueta, ayuda, rol="cualquiera", minimo=1, requerido=True):
    return _campo(
        clave, etiqueta, "columnas", (), ayuda, rol=rol, minimo=minimo, requerido=requerido
    )


def _num(clave, etiqueta, defecto, ayuda, **extra):
    return _campo(clave, etiqueta, "numero", defecto, ayuda, **extra)


def _txt(clave, etiqueta, defecto, ayuda, requerido=True):
    return _campo(clave, etiqueta, "texto", defecto, ayuda, requerido=requerido)


def _sel(clave, etiqueta, opciones, defecto, ayuda):
    return _campo(clave, etiqueta, "seleccion", defecto, ayuda, opciones=tuple(opciones))


_ALFA = _num(
    "alfa",
    "Riesgo de equivocarse (alfa)",
    0.05,
    "Probabilidad aceptada de dar por real una diferencia que no lo es.",
    minimo=0.001,
    maximo=0.2,
)
_NIVEL = _num(
    "nivel_confianza",
    "Nivel de confianza",
    0.95,
    "0,95 es lo habitual: el intervalo acierta 95 de cada 100 veces.",
    minimo=0.5,
    maximo=0.999,
)
_VALOR = _col("columna_valor", "Columna de valores", "La cantidad que se compara.", "numerica")
_GRUPO = _col("columna_grupo", "Columna de grupo", "Qué separa los grupos.", "categorica")
_PREDICTORAS = _cols(
    "columnas_predictoras",
    "Columnas que explican",
    "Una o varias; las de texto se tratan como categorías.",
)
_PREDICTORAS_OPC = _cols(
    "columnas_predictoras",
    "Columnas que explican (opcional)",
    "Déjalas vacías si no quieres ajustar por nada más.",
    minimo=0,
    requerido=False,
)


def _entrada(
    id_,
    titulo,
    descripcion,
    familia,
    paquete,
    origen,
    tanda,
    campos,
    avisos,
    forma="pieza",
    variante_de=None,
    llamada_r="",
):
    estado = "cubierta"
    if forma == "comodin":
        estado = "comodin_declarado"
    elif origen == "cran_cerrado":
        # Sin versión ni huella fijadas en el catálogo cerrado no se
        # promete la pieza: se declara no disponible, no se finge.
        estado = "no_disponible_hasta_fijar"
    return {
        "id": id_,
        "titulo": titulo,
        "descripcion": descripcion,
        "entradas": [{"puerto": "tabla", "tipo": "tabla", "multiple": False}],
        "salidas": [
            {"puerto": "tabla", "tipo": "tabla"},
            {"puerto": "cifra", "tipo": "cifra"},
        ],
        "vivo": False,
        "resultado_dashboard": "tabla",
        "familia": familia,
        "codigo_r_editable": True,
        "campos": tuple(campos),
        "paquete": paquete,
        "origen_paquete": origen,  # base | recomendado | cran_cerrado | comodin_cran
        "version_paquete": None,  # se fija con el binario CRAN, nunca inventada
        "sha256_paquete": None,
        "estado_cobertura": estado,
        "tanda": tanda,
        "forma": forma,  # pieza | variante | comodin
        "variante_de": variante_de,
        "avisos_interpretacion": tuple(avisos),
        "llamada_r": llamada_r,
    }


# -- 12 piezas nuevas -----------------------------------------------------

CATALOGO_ESTADISTICO: tuple[dict[str, Any], ...] = (
    _entrada(
        "mixtos",
        "Comparar grupos dentro de grupos (mixtos)",
        "Comparar teniendo en cuenta la sede, tienda o centro de cada fila.",
        "Comparar",
        "nlme (viaja con R)",
        "recomendado",
        2,
        [
            _col("columna_respuesta", "Columna a explicar", "La cantidad de interés.", "numerica"),
            _col(
                "columna_grupo",
                "Columna de grupo (sede, tienda…)",
                "Cada grupo tiene su propio nivel de partida.",
                "categorica",
            ),
            _PREDICTORAS_OPC,
        ],
        [
            "Solo se guía el nivel propio de cada grupo (intercepto aleatorio); "
            "pendientes por grupo quedan para «Mi código R».",
            "Si el modelo no converge o sale singular, se declara: no se fuerza "
            "ni se esconde, y el modelo simple sigue disponible.",
        ],
        llamada_r="nlme::lme(",
    ),
    _entrada(
        "mediacion",
        "Medir el efecto a través de otra columna (mediación)",
        "Si el efecto de una columna sobre otra pasa por una tercera.",
        "Relacionar",
        "stats + boot",
        "recomendado",
        2,
        [
            _col("columna_x", "Columna de partida (X)", "La que podría influir.", "numerica"),
            _col(
                "columna_mediadora",
                "Columna puente (M)",
                "Por la que pasaría el efecto.",
                "numerica",
            ),
            _col("columna_y", "Columna final (Y)", "El resultado que importa.", "numerica"),
            _num(
                "repeticiones",
                "Repeticiones bootstrap",
                2000,
                "Más repeticiones, intervalo más estable; la semilla lo repite igual.",
                minimo=200,
                maximo=20000,
                entero=True,
            ),
        ],
        [
            "Sin un diseño que lo respalde, la mediación no prueba causalidad: "
            "el resultado es «compatible con que pase por M», nunca «demuestra que causa».",
            "El efecto indirecto se lee con su intervalo bootstrap, no solo con el valor p.",
        ],
        llamada_r="boot::boot(",
    ),
    _entrada(
        "clustering",
        "Segmentar filas parecidas",
        "Agrupa filas parecidas en segmentos, sin ponerles nombre automático.",
        "Segmentar",
        "stats + cluster",
        "recomendado",
        1,
        [
            _cols(
                "columnas",
                "Columnas para parecerse",
                "Cantidades comparables; se escalan antes de agrupar.",
                "numerica",
                minimo=2,
            ),
            _num(
                "numero_segmentos",
                "Número de segmentos",
                3,
                "Pruébalo con la silueta: cerca de 1 separa bien, cerca de 0 mezcla.",
                minimo=2,
                maximo=50,
                entero=True,
            ),
            _sel(
                "metodo",
                "Método",
                ("kmeans", "pam"),
                "kmeans",
                "k-means es rápido; PAM aguanta mejor los extremos.",
            ),
        ],
        [
            "Los segmentos no tienen nombre automático: los nombras tú o quedan "
            "«Segmento 1», «Segmento 2»…",
            "Cambiar columnas o número de segmentos cambia los segmentos: "
            "la silueta declara lo estables que son.",
        ],
        llamada_r="kmeans(",
    ),
    _entrada(
        "agrupar_densidad",
        "Agrupar por densidad (DBSCAN)",
        "Grupos de filas cercanas en cadena, con el ruido marcado como ruido.",
        "Segmentar",
        "stats",
        "base",
        1,
        [
            _cols(
                "columnas",
                "Columnas para agrupar",
                "Solo cantidades. Las filas cercanas en estas columnas forman grupo.",
                "numerica",
                minimo=2,
            ),
            _num(
                "distancia_maxima",
                "Distancia máxima entre vecinos",
                0.65,
                "Más distancia, grupos más grandes y menos ruido. "
                "Si todo sale ruido, súbela; si sale un solo grupo, bájala.",
                minimo=0,
                minimo_exclusivo=True,
            ),
            _num(
                "minimo_vecinos",
                "Mínimo de vecinos para formar grupo",
                4,
                "Vecinos contando la propia fila. Más vecinos exigidos, "
                "grupos más sólidos y más ruido.",
                minimo=2,
                maximo=1000,
                entero=True,
            ),
            _sel(
                "igualar_escalas",
                "Igualar escalas antes de agrupar",
                ("si", "no"),
                "si",
                "Sí: cada columna pesa lo mismo aunque una vaya en euros "
                "y otra en unidades. Sin igualar, la columna de cifras "
                "grandes manda en la distancia.",
            ),
        ],
        [
            "El ruido no es un error: son filas reales que no se parecen "
            "a nadie; salen marcadas «Ruido» y se pueden filtrar como un grupo más.",
            "La distancia manda: con una distancia mal puesta sale todo "
            "ruido o un solo grupo, y la pieza lo avisa en llano en vez de callar.",
            "Admite hasta 3.000 filas completas: las distancias se calculan "
            "por parejas y con más filas tardaría demasiado; filtra o agrupa antes.",
            "La tabla lleva el grupo primero, tras la fila y el "
            "identificador que llegue (id_alumno y afines se conservan), "
            "para ver el resultado sin desplazarla de lado.",
        ],
        llamada_r="distancias <- as.matrix(dist(",
    ),
    _entrada(
        "arbol_decision",
        "Predecir con reglas sí/no (árbol de decisión)",
        "Reglas en cascada que predicen, con la probabilidad de cada fila "
        "y su acierto en datos no usados.",
        "Prever",
        "stats",
        "base",
        1,
        [
            _col(
                "columna_respuesta",
                "Columna a predecir",
                "Categoría (clasificar) o cantidad (predecir).",
            ),
            _PREDICTORAS,
            _sel(
                "tarea",
                "Tarea",
                ("clasificacion", "regresion"),
                "clasificacion",
                "Clasificar una categoría o predecir una cantidad.",
            ),
            _num(
                "proporcion_prueba",
                "Parte guardada para comprobar",
                0.3,
                "Filas que el árbol de medición no ve; ahí se mide el acierto.",
                minimo=0.1,
                maximo=0.5,
            ),
            _txt(
                "valor_probabilidad",
                "Valor del que quieres la probabilidad (opcional)",
                "",
                "Solo al clasificar. Vacío: «sí» si la columna lo trae; "
                "si no, la categoría más frecuente. La columna de salida "
                "lleva ese valor en el nombre y significa lo mismo en "
                "todas las filas.",
                requerido=False,
            ),
        ],
        [
            "El acierto que vale es el de las filas guardadas, no el de las usadas "
            "para construir el árbol; las reglas y la probabilidad de cada fila "
            "salen del árbol con todas las filas completas, y así se dice en el resultado.",
            "Máximo cuatro preguntas seguidas y hojas con un mínimo de filas: "
            "un árbol enorme memoriza, no predice. En regresión no hay "
            "probabilidad: cada hoja dice su media.",
            "Admite hasta 20.000 filas completas; con más, filtra o agrupa antes.",
            "El resultado dice la importancia de cada variable: cuánto de "
            "lo que el árbol separa viene de cada una, en porcentaje.",
            "Una fila con la columna a predecir vacía y las demás "
            "completas es un caso nuevo: se predice y sale en la tabla, "
            "sin entrenar con ella. El identificador que llegue "
            "(id_alumno y afines) se conserva en la tabla.",
        ],
        llamada_r="arbol <- .construir_arbol(",
    ),
    _entrada(
        "pca",
        "Resumir muchas columnas en componentes (PCA)",
        "Pocas componentes que recogen la mayor parte de la variación.",
        "Resumir",
        "stats",
        "base",
        1,
        [
            _cols(
                "columnas",
                "Columnas a resumir",
                "Cantidades; dos como mínimo.",
                "numerica",
                minimo=2,
            ),
            _sel(
                "escalar",
                "Escalar columnas",
                ("si", "no"),
                "si",
                "Sí si las columnas van en unidades o tamaños muy distintos.",
            ),
        ],
        [
            "Las componentes no tienen nombre inventado: se lee qué columnas pesan en cada una.",
            "Resumir pierde información: la varianza explicada dice cuánta queda dentro.",
        ],
        llamada_r="prcomp(",
    ),
    _entrada(
        "mide_bien",
        "Medir la fiabilidad de una escala",
        "Si las preguntas de una escala miden lo mismo.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _cols(
                "columnas_items",
                "Preguntas de la escala",
                "Una columna por pregunta, todas en la misma dirección.",
                "numerica",
                minimo=2,
            ),
        ],
        [
            "Un alfa alto no valida la escala: solo dice que las preguntas van juntas.",
            "Si una pregunta puntúa al revés, hay que invertirla antes; si no, el alfa se hunde.",
        ],
        llamada_r="alfa <-",
    ),
    _entrada(
        "supervivencia",
        "Estimar el tiempo hasta un suceso",
        "Cuánto dura hasta que pasa algo, contando a quien sigue activo.",
        "Prever",
        "survival",
        "recomendado",
        1,
        [
            _col(
                "columna_tiempo",
                "Columna de tiempo",
                "Cuánto ha durado cada fila hasta el suceso o hasta hoy.",
                "numerica",
            ),
            _col(
                "columna_evento",
                "Columna del suceso",
                "Qué marca que el suceso ya ocurrió.",
                "binaria",
            ),
            _txt(
                "valor_evento",
                "Valor que marca el suceso",
                "sí",
                "Tal cual aparece en la columna, por ejemplo «sí» o «1».",
            ),
            _col(
                "columna_grupo",
                "Comparar por grupo (opcional)",
                "Déjala vacía para una sola curva.",
                "categorica",
                requerido=False,
            ),
            _cols(
                "columnas_predictoras",
                "Columnas que explican el riesgo (opcional, Cox)",
                "Con alguna elegida se ajusta un modelo de Cox.",
                minimo=0,
                requerido=False,
            ),
        ],
        [
            "«Sigue activo al cerrar los datos» no es un hueco: esa fila aporta "
            "hasta donde se la vio (censura).",
            "Cox supone que el riesgo relativo se mantiene en el tiempo; "
            "si no, su cifra resume mal.",
        ],
        llamada_r="survival::survfit(",
    ),
    _entrada(
        "control_proceso",
        "Comprobar la estabilidad de un proceso",
        "Si el proceso está estable y si cabe en la tolerancia.",
        "Detectar",
        "stats",
        "base",
        1,
        [
            _VALOR,
            _num(
                "tamano_subgrupo",
                "Filas por subgrupo",
                1,
                "1 = medidas sueltas; más = subgrupos seguidos de ese tamaño.",
                minimo=1,
                maximo=10,
                entero=True,
            ),
            _num(
                "limite_inferior",
                "Tolerancia inferior del cliente (opcional)",
                None,
                "Lo que pide el cliente, no lo que el proceso hace.",
                requerido=False,
            ),
            _num(
                "limite_superior",
                "Tolerancia superior del cliente (opcional)",
                None,
                "Con las dos tolerancias se calcula la capacidad (Cp/Cpk).",
                requerido=False,
            ),
        ],
        [
            "Los límites de control salen del proceso; la tolerancia la pone el "
            "cliente: son cosas distintas y salen separadas.",
            "Un punto fuera de límites pide mirar esa fila, no reajustar el proceso a ciegas.",
        ],
        llamada_r="limite_superior_control <-",
    ),
    _entrada(
        "benford",
        "Comprobar los dígitos de los importes (Benford)",
        "Si el primer dígito de los importes sigue el patrón natural.",
        "Detectar",
        "stats",
        "base",
        1,
        [
            _col(
                "columna_valor",
                "Columna de importes",
                "Importes naturales, con varios órdenes de magnitud.",
                "numerica",
            ),
        ],
        [
            "Solo aplica a importes naturales que abarcan varios órdenes de "
            "magnitud: precios fijos, códigos o topes lo rompen sin que pase nada.",
            "La salida es «revisar», nunca «fraude»: Benford señala dónde mirar.",
        ],
        llamada_r="pchisq(",
    ),
    _entrada(
        "muestra_auditoria",
        "Calcular una muestra de auditoría",
        "Cuántos revisar y qué concluir de los errores encontrados.",
        "Detectar",
        "stats",
        "base",
        2,
        [
            _num(
                "poblacion",
                "Tamaño de la población (opcional)",
                None,
                "Vacío = las filas de la tabla que llega.",
                minimo=1,
                requerido=False,
                entero=True,
            ),
            _num(
                "error_tolerable",
                "Error tolerable (proporción)",
                0.05,
                "El mayor porcentaje de errores que aceptarías sin actuar.",
                minimo=0.001,
                maximo=0.9,
            ),
            _num(
                "riesgo",
                "Riesgo de concluir mal",
                0.05,
                "Probabilidad aceptada de dar por bueno lo que no lo es.",
                minimo=0.001,
                maximo=0.5,
            ),
            _num(
                "errores_encontrados",
                "Errores encontrados al revisar",
                0,
                "0 para planificar; después, los que salgan en la muestra.",
                minimo=0,
                entero=True,
            ),
            _num(
                "tamano_muestra",
                "Muestra ya revisada (opcional)",
                None,
                "Si ya revisaste, cuántos fueron; vacío = la calculada.",
                minimo=1,
                requerido=False,
                entero=True,
            ),
        ],
        [
            "La conclusión es un límite superior de error («como mucho un X %»), "
            "no una certeza de que no hay errores.",
            "Riesgo y error tolerable son decisiones tuyas: salen declarados y editables.",
        ],
        llamada_r="qbeta(",
    ),
    _entrada(
        "meta_analisis",
        "Combinar resultados de varios estudios",
        "Una cifra común desde varios resultados con su error.",
        "Resumir",
        "stats (R base)",
        "base",
        1,
        [
            _col(
                "columna_efecto",
                "Columna del efecto",
                "El resultado de cada estudio, en la misma medida.",
                "numerica",
            ),
            _col(
                "columna_error_estandar",
                "Columna del error estándar",
                "La precisión de cada efecto; sin ella no se puede juntar.",
                "numerica",
            ),
            _col(
                "columna_estudio",
                "Columna del estudio (opcional)",
                "Nombre de cada fila para la tabla de pesos.",
                "categorica",
                requerido=False,
            ),
            _sel(
                "metodo",
                "Método",
                ("REML", "DL", "FE"),
                "REML",
                "REML deja que los estudios difieran; FE supone que miden lo mismo.",
            ),
        ],
        [
            "Si los estudios difieren mucho entre sí (heterogeneidad), la cifra "
            "única se lee con ese aviso delante, no sola.",
            "Juntar solo estudios publicados puede sesgar: lo no publicado no está en la tabla.",
            "Cálculo propio en R base (REML/DL/FE), sin paquete metafor: "
            "mismo modelo, implementación declarada y código editable.",
        ],
        llamada_r="optimize(neg_reml",
    ),
    _entrada(
        "red_relaciones",
        "Medir una red de relaciones",
        "Quién se relaciona con quién y cuánto, según los datos.",
        "Relacionar",
        "base (R base)",
        "base",
        1,
        [
            _col("columna_origen", "Columna de origen", "Quién o qué sale.", "categorica"),
            _col("columna_destino", "Columna de destino", "Quién o qué recibe.", "categorica"),
            _col(
                "columna_peso",
                "Columna de peso (opcional)",
                "Cuánto vale cada relación; vacío = contar relaciones.",
                "numerica",
                requerido=False,
            ),
            _sel(
                "dirigido",
                "Relaciones con dirección",
                ("si", "no"),
                "si",
                "Sí si importa quién va hacia quién.",
            ),
        ],
        [
            "Solo salen relaciones que constan en los datos: el dibujo no prueba influencia.",
            "Estar en el centro de la red no significa mandar: significa conectar mucho.",
        ],
        llamada_r="adyacencia <- matrix(",
    ),
)


# -- 18 variantes de piezas existentes (tipos propios variante_<id>) ------


def _variante(
    hueco,
    titulo,
    descripcion,
    familia,
    paquete,
    origen,
    tanda,
    campos,
    avisos,
    variante_de,
    llamada_r,
):
    return _entrada(
        f"variante_{hueco}",
        titulo,
        descripcion,
        familia,
        paquete,
        origen,
        tanda,
        campos,
        avisos,
        forma="variante",
        variante_de=variante_de,
        llamada_r=llamada_r,
    )


VARIANTES_ESTADISTICAS: tuple[dict[str, Any], ...] = (
    _variante(
        "anova",
        "Comparar más de dos grupos (ANOVA)",
        "Si algún grupo difiere y qué pares difieren.",
        "Comparar",
        "stats",
        "base",
        1,
        [_VALOR, _GRUPO, _ALFA],
        [
            "El resultado global dice si algún grupo difiere; qué pares difieren "
            "lo dice el post-hoc de Tukey, ya corregido por mirar muchos pares.",
            "Si la forma no es de campana, Kruskal-Wallis va al lado como alternativa.",
        ],
        "comparar_grupos",
        "aov(",
    ),
    _variante(
        "pareadas",
        "Comparar antes y después",
        "Los mismos casos medidos dos veces: cuánto cambiaron.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _col("columna_antes", "Columna de antes", "La primera medida.", "numerica"),
            _col(
                "columna_despues",
                "Columna de después",
                "La segunda medida, misma fila.",
                "numerica",
            ),
            _col(
                "columna_clave",
                "Columna clave (opcional)",
                "Identifica a cada uno; sin repetir.",
                "categorica",
                requerido=False,
            ),
        ],
        [
            "Cada fila es el mismo caso antes y después: lo que se contrasta es "
            "su cambio, no dos grupos sueltos.",
            "Sin pareja completa, la fila queda fuera y se cuenta como ausente.",
        ],
        "comparar_grupos",
        "t.test(despues, antes, paired = TRUE)",
    ),
    _variante(
        "una_muestra",
        "Comparar contra una referencia",
        "Si tus valores se apartan de un valor de referencia tuyo.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _VALOR,
            _num(
                "referencia",
                "Valor de referencia",
                None,
                "En tus unidades; lo escribes tú, no hay valor inventado.",
            ),
        ],
        [
            "La referencia es tuya: si la eliges después de ver los datos, "
            "el contraste pierde sentido.",
        ],
        "comparar_grupos",
        "t.test(valores, mu = referencia)",
    ),
    _variante(
        "tost",
        "Comprobar equivalencia entre grupos (TOST)",
        "Si dos grupos son iguales a efectos prácticos, dentro de tu margen.",
        "Comparar",
        "stats",
        "base",
        2,
        [
            _VALOR,
            _GRUPO,
            _num(
                "margen",
                "Diferencia que te da igual",
                None,
                "En tus unidades: por debajo de eso, los grupos te valen igual. "
                "Sin margen no hay resultado.",
                minimo=0,
                minimo_exclusivo=True,
            ),
            _ALFA,
        ],
        [
            "«No hay diferencia significativa» no es equivalencia: TOST contrasta "
            "que la diferencia cabe dentro de tu margen.",
            "El margen lo pones tú antes de mirar: un margen enorme siempre «equivale».",
        ],
        "comparar_grupos",
        "p_tost <-",
    ),
    _variante(
        "ancova",
        "Comparar grupos teniendo en cuenta otra columna (ANCOVA)",
        "Compara grupos ajustando por otra columna que también influye.",
        "Comparar",
        "stats",
        "base",
        2,
        [
            _VALOR,
            _GRUPO,
            _col(
                "columna_covariable",
                "Teniendo en cuenta…",
                "La columna que podría explicar parte de la diferencia.",
                "numerica",
            ),
        ],
        [
            "Se enseña con y sin ajuste: si el ajuste cambia la conclusión, "
            "hay que entender por qué, no quedarse con la que gusta.",
            "Ajustar por algo que el propio grupo causó puede esconder el efecto.",
        ],
        "comparar_grupos",
        "lm(y ~ grupo + covariable",
    ),
    _variante(
        "manova",
        "Comparar varias medidas a la vez (MANOVA)",
        "Si los grupos difieren en el conjunto de medidas.",
        "Comparar",
        "stats",
        "base",
        2,
        [
            _cols(
                "columnas_respuesta",
                "Columnas de medidas",
                "Dos o más cantidades medidas a la vez.",
                "numerica",
                minimo=2,
            ),
            _GRUPO,
        ],
        [
            "Primero el resultado global y después medida a medida: el global "
            "no dice cuál difiere.",
        ],
        "comparar_grupos",
        "manova(",
    ),
    _variante(
        "logistica",
        "Estimar la probabilidad de sí o no (logística)",
        "Qué hace probable que sí, según las demás columnas.",
        "Relacionar",
        "stats",
        "base",
        1,
        [
            _col(
                "columna_respuesta", "Columna sí/no", "El suceso que se quiere explicar.", "binaria"
            ),
            _txt(
                "valor_exito", "Valor que cuenta como sí", "sí", "Tal cual aparece en la columna."
            ),
            _PREDICTORAS,
        ],
        [
            "Los coeficientes se leen como razón de probabilidades (odds ratio), "
            "no como puntos de probabilidad.",
            "Si una columna separa perfecto el sí del no, se avisa: no hay "
            "probabilidad del 100 % fingida.",
        ],
        "regresion",
        "glm(y ~ ., data = marco, family = binomial())",
    ),
    _variante(
        "poisson",
        "Explicar conteos y tasas (Poisson)",
        "Cuántas veces pasa algo, según las demás columnas.",
        "Relacionar",
        "stats + MASS",
        "recomendado",
        1,
        [
            _col(
                "columna_respuesta",
                "Columna de conteo",
                "Veces que pasa: 0, 1, 2… sin decimales.",
                "conteo",
            ),
            _PREDICTORAS,
            _col(
                "columna_exposicion",
                "Columna de exposición (opcional)",
                "Sobre cuánto se cuenta (días, clientes…): convierte el conteo en tasa.",
                "numerica",
                requerido=False,
            ),
            _sel(
                "metodo",
                "Si el conteo varía más de lo esperado",
                ("auto", "poisson", "binomial_negativa"),
                "auto",
                "Automático comprueba la sobredispersión y declara el cambio.",
            ),
        ],
        [
            "Si hay sobredispersión y se ignora, los intervalos salen demasiado estrechos.",
            "Con exposición, lo que se explica es la tasa, no el conteo bruto.",
        ],
        "regresion",
        "glm(formula_modelo, data = marco, family = poisson())",
    ),
    _variante(
        "moderacion",
        "Medir si una relación depende de otra columna (moderación)",
        "Si la relación entre dos columnas cambia según una tercera.",
        "Relacionar",
        "stats",
        "base",
        1,
        [
            _col("columna_y", "Columna final (Y)", "El resultado.", "numerica"),
            _col("columna_x", "Columna de partida (X)", "La que influye.", "numerica"),
            _col(
                "columna_moderadora", "Depende de…", "La columna según la cual cambia la relación."
            ),
        ],
        [
            "La interacción se lee en el gráfico de la relación por niveles de "
            "la moderadora; el coeficiente solo no se interpreta a ciegas.",
        ],
        "regresion",
        "lm(y ~ x * moderadora",
    ),
    _variante(
        "random_forest",
        "Predecir con bosque aleatorio",
        "Muchos árboles votando, con acierto fuera de muestra.",
        "Prever",
        "rpart (viaja con R)",
        "recomendado",
        2,
        [
            _col(
                "columna_respuesta",
                "Columna a predecir",
                "Categoría (clasificar) o cantidad (predecir).",
            ),
            _PREDICTORAS,
            _sel(
                "tarea",
                "Tarea",
                ("clasificacion", "regresion"),
                "clasificacion",
                "Clasificar una categoría o predecir una cantidad.",
            ),
            _num(
                "numero_arboles",
                "Número de árboles",
                500,
                "Más árboles, voto más estable.",
                minimo=50,
                maximo=5000,
                entero=True,
            ),
            _num(
                "proporcion_prueba",
                "Parte guardada para comprobar",
                0.3,
                "Filas que el bosque no ve al construirse.",
                minimo=0.1,
                maximo=0.5,
            ),
        ],
        [
            "«Importante» no es «causa»: la importancia dice qué columnas usa "
            "el bosque, no qué provoca qué.",
            "El acierto que vale es el de las filas guardadas, siempre visible.",
            "Bosque construido remuestreando árboles rpart (viaja con R), "
            "sin paquete ranger: aproximación declarada, código editable.",
        ],
        "arbol_decision",
        "rpart::rpart(",
    ),
    _variante(
        "icc",
        "Medir el acuerdo entre mediciones (ICC)",
        "Si jueces o mediciones repetidas concuerdan.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _cols(
                "columnas_mediciones",
                "Columnas de medición",
                "Una por juez o por repetición, sobre los mismos casos.",
                "numerica",
                minimo=2,
            ),
            _sel(
                "tipo_icc",
                "¿Quién mide?",
                ("mismos_jueces", "jueces_distintos"),
                "mismos_jueces",
                "Los mismos jueces siempre, o jueces distintos cada vez.",
            ),
        ],
        [
            "El ICC depende de cuánto varían los casos entre sí: con casos muy "
            "parecidos sale bajo aunque se mida fino.",
        ],
        "mide_bien",
        "icc <-",
    ),
    _variante(
        "bland_altman",
        "Medir si concuerdan dos métodos (Bland-Altman)",
        "Diferencia entre dos métodos contra su media.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _col("columna_metodo_a", "Método A", "Primera medición.", "numerica"),
            _col("columna_metodo_b", "Método B", "Segunda medición, misma fila.", "numerica"),
        ],
        [
            "Que correlacionen no es que concuerden: importa el sesgo medio y "
            "los límites donde cae casi toda diferencia.",
        ],
        "mide_bien",
        "limite_inferior <- sesgo",
    ),
    _variante(
        "binomial",
        "Contrastar una proporción con lo esperado",
        "Si la proporción observada encaja con la que esperabas.",
        "Resumir",
        "stats",
        "base",
        1,
        [
            _col("columna", "Columna sí/no", "Cada fila, un caso.", "binaria"),
            _txt(
                "valor_exito", "Valor que cuenta como sí", "sí", "Tal cual aparece en la columna."
            ),
            _num(
                "proporcion_esperada",
                "Proporción esperada",
                None,
                "Entre 0 y 1; la escribes tú antes de ver el resultado.",
                minimo=0,
                maximo=1,
                minimo_exclusivo=True,
                maximo_exclusivo=True,
            ),
            _NIVEL,
        ],
        [
            "Lo esperado se escribe antes: elegirlo después convierte el contraste en un espejo.",
        ],
        "frecuencias",
        "binom.test(exitos, n, p = proporcion_esperada",
    ),
    _variante(
        "ab",
        "Comparar conversión A/B",
        "Diferencia de proporciones entre dos versiones.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _col("columna_grupo", "Columna de versión", "A o B, dos valores.", "categorica"),
            _col("columna_resultado", "Columna de resultado", "Convertió o no.", "binaria"),
            _txt(
                "valor_exito",
                "Valor que cuenta como conversión",
                "sí",
                "Tal cual aparece en la columna.",
            ),
            _NIVEL,
        ],
        [
            "Mirar el resultado cada día y parar cuando gusta infla el error: "
            "decide el tamaño antes.",
            "Con muestras pequeñas el intervalo manda: la diferencia sola engaña.",
        ],
        "contingencia",
        "prop.test(",
    ),
    _variante(
        "mcnemar",
        "Comparar proporción antes y después (McNemar)",
        "Si la proporción de sí cambió en los mismos casos.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _col("columna_antes", "Columna de antes", "Sí/no la primera vez.", "binaria"),
            _col(
                "columna_despues", "Columna de después", "Sí/no la segunda, misma fila.", "binaria"
            ),
            _txt(
                "valor_exito", "Valor que cuenta como sí", "sí", "Tal cual aparece en las columnas."
            ),
        ],
        [
            "Solo cuentan los que cambian: quien era sí y sigue sí no mueve el contraste.",
        ],
        "comparar_grupos",
        "mcnemar.test(",
    ),
    _variante(
        "intervalo_proporcion",
        "Calcular el intervalo de una proporción",
        "Entre qué valores está la proporción de verdad.",
        "Resumir",
        "stats",
        "base",
        1,
        [
            _col("columna", "Columna sí/no", "Cada fila, un caso.", "binaria"),
            _txt(
                "valor_exito", "Valor que cuenta como sí", "sí", "Tal cual aparece en la columna."
            ),
            _NIVEL,
        ],
        [
            "El intervalo se estrecha con más filas: con pocas, la proporción "
            "observada es solo una pista.",
        ],
        "frecuencias",
        "binom.test(exitos, n, conf.level = nivel",
    ),
    _variante(
        "arima",
        "Prever una serie (ARIMA)",
        "Previsión con intervalo y diagnóstico de residuos.",
        "Prever",
        "stats",
        "base",
        2,
        [
            _col("columna_valor", "Columna de valores", "La serie, en orden.", "numerica"),
            _col(
                "columna_tiempo",
                "Columna de tiempo (opcional)",
                "Para ordenar la serie; vacío = orden de las filas.",
                "categorica",
                requerido=False,
            ),
            _num(
                "periodo_estacional",
                "Periodo estacional",
                0,
                "12 mensual, 7 semanal, 0 sin estacionalidad.",
                minimo=0,
                maximo=366,
                entero=True,
            ),
            _num(
                "pasos_prevision",
                "Pasos a prever",
                3,
                "Cuántos pasos hacia adelante.",
                minimo=1,
                maximo=120,
                entero=True,
            ),
        ],
        [
            "La previsión va siempre con intervalo: una cifra única sin "
            "intervalo promete lo que el método no da.",
            "El orden (p, d, q) se busca en un rango acotado y declarado, "
            "y los residuos se diagnostican antes de fiarse.",
        ],
        "serie_temporal",
        "arima(",
    ),
    _variante(
        "potencia",
        "Calcular el tamaño de muestra necesario",
        "Cuántos casos necesitas para detectar un efecto que te importa.",
        "Comparar",
        "stats",
        "base",
        1,
        [
            _sel(
                "diseno",
                "Diseño",
                ("dos_grupos", "pareado", "una_muestra", "proporciones"),
                "dos_grupos",
                "Cómo se va a comparar cuando tengas los datos.",
            ),
            _num(
                "efecto",
                "Efecto a detectar",
                None,
                "En tus unidades (o puntos de proporción): la menor diferencia "
                "que te importa no perderte.",
            ),
            _num(
                "desviacion",
                "Dispersión esperada",
                1,
                "Desviación típica esperada, en las mismas unidades.",
                minimo=0,
                minimo_exclusivo=True,
            ),
            _num(
                "proporcion_base",
                "Proporción de partida (solo proporciones)",
                0.5,
                "La proporción actual, entre 0 y 1.",
                minimo=0,
                maximo=1,
                minimo_exclusivo=True,
                maximo_exclusivo=True,
            ),
            _num(
                "potencia_deseada",
                "Potencia deseada",
                0.8,
                "Probabilidad de detectar el efecto si existe; 0,8 es lo habitual.",
                minimo=0.5,
                maximo=0.999,
            ),
            _ALFA,
        ],
        [
            "Planificar con un efecto inventado da un número inventado: el "
            "efecto sale de lo que te importa, no de lo que salga barato.",
        ],
        "comparar_grupos",
        "power.t.test(",
    ),
)

# -- 3 comodines declarados: caso muy específico, «Mi código R» -----------

COMODINES_ESTADISTICOS: tuple[dict[str, Any], ...] = (
    _entrada(
        "comodin_factorial",
        "Resumir ítems en factores (análisis factorial)",
        "Caso muy específico: se abre «Mi código R» con ejemplo comentado.",
        "Resumir",
        "psych",
        "comodin_cran",
        None,
        [
            _cols(
                "columnas_items",
                "Columnas de ítems",
                "Las preguntas a factorizar.",
                "numerica",
                minimo=3,
            )
        ],
        [
            "La rotación y el número de factores son el constructo mismo: "
            "guiarlo escondería la decisión que crea el resultado.",
        ],
        forma="comodin",
        variante_de="mi_codigo_r",
        llamada_r="psych::fa(",
    ),
    _entrada(
        "comodin_bayes",
        "Contrastar con factor de Bayes",
        "Caso muy específico: se abre «Mi código R» con ejemplo comentado.",
        "Comparar",
        "BayesFactor",
        "comodin_cran",
        None,
        [_VALOR, _GRUPO],
        [
            "La distribución previa (prior) es la decisión y no hay una segura "
            "que esconder tras un valor por defecto.",
        ],
        forma="comodin",
        variante_de="mi_codigo_r",
        llamada_r="BayesFactor::ttestBF(",
    ),
    _entrada(
        "comodin_mapa",
        "Dibujar un mapa por zona",
        "Caso muy específico: falta cartografía con licencia, no estadística.",
        "Gráficos y texto",
        "sf + leaflet",
        "comodin_cran",
        None,
        [
            _col(
                "columna_zona", "Columna de zona", "El código de zona de cada fila.", "categorica"
            ),
            _VALOR,
        ],
        [
            "Depende de cartografía y licencias que hoy no tenemos: no se "
            "promete mapa sin fuente geográfica. Agregar por zona sí se "
            "cubre con «Agrupar y resumir».",
        ],
        forma="comodin",
        variante_de="mi_codigo_r",
        llamada_r="leaflet::leaflet(",
    ),
)
