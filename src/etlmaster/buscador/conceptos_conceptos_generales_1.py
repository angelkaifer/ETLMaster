"""Conceptos generales por estructura: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_conceptos_generales_1"]


def aplicar_conceptos_generales_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_11 = contexto.get("afirmado_11")
    cerca_20 = contexto.get("cerca_20")
    exacto_6 = contexto.get("exacto_6")
    herramienta_7 = contexto.get("herramienta_7")
    posiciones_3 = contexto.get("posiciones_3")
    negadas_9 = contexto.get("negadas_9")
    agrupar_8 = contexto.get("agrupar_8")
    quitar_7 = contexto.get("quitar_7")
    solo_negado_3 = contexto.get("solo_negado_3")
    columna_13 = contexto.get("columna_13")
    # Unir con un hueco entre ambos no es detectar
    # huecos: une o junta afirmado con un solo campo,
    # columna o texto afirmado, y el hueco es el
    # espacio separador entre las dos partes, sin
    # cuantos huecos ni cada columna afirmados, es
    # unir columnas en Trabajo. Cuantos huecos hay en
    # cada columna sigue en el banco R.
    une_2 = afirmado_11(("une", "unir", "junta"))
    solo_campo_1 = cerca_20(
        exacto_6(("solo", "sola")),
        afirmado_11(("campo", "columna", "texto",
                    "celda")), 3)
    if (une_2 and solo_campo_1
            and "huecos_columna" in conceptos
            and not afirmado_11(("cuantos", "cuantas"))
            and not cerca_20(
                exacto_6(("cada",)),
                afirmado_11(("columna", "columnas")), 3)
            and not herramienta_7):
        conceptos.discard("huecos_columna")
        conceptos.update({"unir_textos", "unir_columnas"})

    # Juntar en un solo texto por grupo es agrupar
    # clasico: junta, unir o reunir afirmado con un
    # solo texto o celda afirmado, o separados por
    # comas afirmado, y cada o por grupo afirmado, es
    # juntar los valores de cada grupo en una celda,
    # Agrupar en Trabajo. El unir columnas y el
    # partir texto de paso (separados por comas es el
    # separador del texto junto, no partir) se
    # apagan. Juntar dos columnas de la misma fila en
    # una sola columna, sin cada ni por grupo, sigue
    # en Unir columnas.
    junta_1 = afirmado_11(
        ("junta", "unir", "une", "reune", "reunir",
         "concatena"))
    solo_texto_1 = cerca_20(
        exacto_6(("solo", "sola")),
        afirmado_11(("texto", "celda")), 3)
    comas_2 = cerca_20(
        afirmado_11(("separa",)),
        afirmado_11(("coma", "comas")), 3)
    grupo_13 = exacto_6(("cada",)) or bool(
        {"por_grupo", "cada_grupo", "segun_grupo"}
        & conceptos)
    if (junta_1 and grupo_13
            and (solo_texto_1 or comas_2)
            and (comas_2
                 or not afirmado_11(("fila", "filas")))
            and "huecos_columna" not in conceptos
            and not herramienta_7):
        conceptos.add("juntar_en_celda")
        conceptos.difference_update(
            {"unir", "unir_textos", "unir_columnas",
             "partir_texto", "separar"})

    # -- Dos colectivos que
    # gastan distinto se comparan en el banco R, la
    # parte del total por grupo es calculo de R, los
    # huecos preguntados negando rellenar delante no
    # unen columnas y el texto junto por grupo en
    # forma nominal es agrupar clasico. --

    # Dos colectivos que gastan distinto es comparar
    # grupos: distinto, diferente o difieren afirmado
    # con un verbo de gasto o rendimiento afirmado
    # (gastan, venden, facturan, rinden, compran,
    # consumen, pagan, ingresan) y dos colectivos
    # nombrados con «y» entre ellos antes del verbo,
    # sin ordenar ni mayor o menor afirmados, es
    # comparar los dos grupos en el banco R. La
    # direccion de orden y el total clasico de paso
    # se apagan. Ordenar de nuevo a antiguo o por
    # fecha, sin gasto distinto, sigue en Ordenar, y
    # segmentar en tramos por gasto sigue en
    # segmentar por valor.
    distinto_3 = afirmado_11(
        ("distinto", "distinta", "distintos",
         "distintas", "diferente", "diferentes",
         "difiere", "difieren"))
    gasto_1 = afirmado_11(
        ("gasta", "gastan", "vende", "venden",
         "factura", "facturan", "rinde", "rinden",
         "compra", "compran", "consume", "consumen",
         "paga", "pagan", "ingresa", "ingresan"))
    colectivos_1 = bool(gasto_1) and any(
        tokens[i] == "y" and i < gasto_1[0]
        for i in range(1, len(tokens)))
    if (distinto_3 and gasto_1 and colectivos_1
            and not afirmado_11(
                ("ordena", "ordenar", "ordenados",
                 "mayor", "menor", "tramo", "tramos",
                 "segmenta", "alguno", "alguna",
                 "pareja", "parejas"))
            and "mas_de_dos_grupos" not in conceptos
            and not herramienta_7):
        conceptos.add("dos_grupos_distinto")
        conceptos.difference_update(
            {"direccion_orden", "total_clasico"})

    # La parte del total que aporta cada grupo es
    # calculo del banco R: parte afirmada cerca de
    # total afirmado, con cada o por grupo afirmado
    # y aporta, corresponde, representa o supone
    # afirmado, es la parte de cada cien del total
    # por grupo, agrupar y resumir con calculo,
    # aunque no se diga porcentaje. La agrupacion
    # clasica y el total clasico de paso se apagan.
    # Cuanto se ingreso en total por cada grupo, sin
    # parte, sigue en Agrupar de Trabajo, y quedarse
    # con una parte del texto, sin total, tambien.
    parte_4 = afirmado_11(("parte", "partes"))
    total_3 = afirmado_11(("total", "totales"))
    grupo_14 = exacto_6(("cada",)) or bool(
        {"por_grupo", "cada_grupo", "segun_grupo"}
        & conceptos)
    if (parte_4 and total_3
            and cerca_20(parte_4, total_3, 5)
            and grupo_14
            and afirmado_11(
                ("aporta", "aportan", "corresponde",
                 "corresponden", "representa",
                 "representan", "supone", "suponen",
                 "ingreso", "ingresos", "venta",
                 "ventas", "facturacion"))
            and not afirmado_11(
                ("veces", "frecuencia", "frecuencias",
                 "aparicion", "apariciones"))
            and not herramienta_7):
        conceptos.update(
            {"parte_cien", "calculo", "calculo_grupo"})
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "proporcion_suelta"})

    # Los huecos preguntados negando rellenar delante
    # son detectar huecos en el banco R: huecos o
    # vacios y columna o columnas presentes en la
    # frase, con donde se juntan o se concentran, o
    # cuantos o mas, y rellenar o completar no
    # afirmado (solo negado, en cualquier orden), es
    # huecos por columna aunque el alcance de la
    # negacion se coma las palabras de la tarea. El
    # unir de paso se apaga. Rellenar los huecos de
    # una columna afirmado sigue en Rellenar vacios,
    # y el texto con huecos de cifras, sin columna
    # ni donde se juntan, sigue en su pieza.
    huecos_4 = posiciones_3(
        ("hueco", "huecos", "vacio", "vacios"))
    columnas_3 = posiciones_3(("columna", "columnas"))
    juntan_1 = posiciones_3(
        ("juntan", "junta", "concentr", "cuantos",
         "cuantas"))
    if (huecos_4 and columnas_3 and juntan_1
            and not afirmado_11(
                ("rellen", "complet", "quit",
                 "elimin", "borr", "descart"))
            and not afirmado_11(
                ("texto", "informe", "parrafo"))
            and not herramienta_7):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"filas_incompletas", "filas_en_blanco",
             "rellenar_escribe", "rellenar",
             "agrupacion_clasica", "partir_texto",
             "dividir", "parte_del_texto",
             "parte_texto", "unir", "unir_textos",
             "unir_columnas"})

    # El texto junto por grupo en forma nominal es
    # agrupar clasico: un solo texto o celda afirmado
    # y separados por comas afirmado, con cada o por
    # grupo afirmado y sin fila o filas afirmadas, es
    # juntar los valores de cada grupo en una celda,
    # Agrupar en Trabajo, aunque no haya verbo junta
    # o unir. El partir texto y el separar de paso
    # se apagan: separados por comas es el separador
    # del texto junto, no partir. Dividir una columna
    # por comas en varias columnas, sin un solo texto
    # ni cada grupo, sigue en Dividir una columna, y
    # juntar dos columnas de la misma fila sigue en
    # Unir columnas.
    if (solo_texto_1 and comas_2 and grupo_13
            and not afirmado_11(("fila", "filas"))
            and "huecos_columna" not in conceptos
            and not herramienta_7):
        conceptos.add("juntar_en_celda")
        conceptos.difference_update(
            {"unir", "unir_textos", "unir_columnas",
             "partir_texto", "separar", "dividir"})

    # -- El grafico nominal
    # negando escribir texto delante aterriza en
    # el banco R y no en Agrupar de Trabajo. --

    # Grafico en forma nominal tras negar el texto:
    # redactar, escribir o texto presentes y todos
    # bajo el alcance de la negacion, sin redactar
    # afirmado, con grafico o su forma (barras,
    # lineas, histograma) presente en la frase y
    # la agrupacion clasica de paso encendida, es
    # dibujar un grafico en el banco R: lo afirmado
    # no trae verbo que corte el alcance de la
    # negacion (ventas por mes en grafico de
    # barras), asi que se mira la presencia, como
    # la forma grafica manda sobre la agrupacion de
    # paso. Lo negado se apaga
    # y no se nombra. Escribir texto afirmado sigue
    # en su pieza, el grafico negado con la salida
    # al Dashboard afirmada tambien, el de
    # diagnostico o mapa sigue en el suyo, y sin
    # agrupacion compitiendo no se crea destino
    # nuevo: el grafico nominal sin medida clasica
    # queda como estaba.
    grafico_2 = posiciones_3(
        ("grafico", "grafica", "barras", "lineas",
         "histograma"))
    texto_negado_1 = posiciones_3(
        ("redact", "escrib", "texto"))
    if (grafico_2 and texto_negado_1
            and all(i in negadas_9
                    for i in texto_negado_1)
            and not afirmado_11(("redact", "escrib"))
            and ({"agrupacion_clasica", "por_grupo",
                  "extremo_grupo"} & conceptos)
            and not posiciones_3(
                ("residuo", "diagnost", "supuesto",
                 "mapa"))
            and "grafico_diagnostico" not in conceptos
            and not herramienta_7):
        conceptos.add("grafico")
        conceptos.add("grafico_forma")
        conceptos.difference_update(
            agrupar_8 | {
                "texto_con_cifras", "redactar",
                "texto", "cifras", "dimension",
                "extremo_grupo"})

    # -- Conceptos generales,
    # no de frase: pendiente de confirmar o pagar
    # es filtrar, quedarse solo con unas columnas
    # con nombres claros es seleccionar y renombrar,
    # y los dias que van de un hito a otro son
    # calcular con fechas. --

    # Pendiente como filtro: «siguen sin confirmar»,
    # «todavia no han pagado la senal», «aun sin
    # aprobar» cuentan filas por su estado, no una
    # serie que prever. Sin pregunta de cuanto ni
    # de total, es quedarse con las que cumplen:
    # filtrar. La racha de «siguen» se apaga si no
    # hay stock ni agotamiento de por medio.
    pendiente_a = [
        i for i in posiciones_3(
            ("confirm", "pag", "cobr", "aprob", "firm",
             "entreg", "revis", "cerr", "complet",
             "resolv", "atend", "envi", "recib"))
        if tokens[i].endswith(
            ("ar", "er", "ir", "ado", "ada", "ados",
             "adas", "ando", "iendo"))]
    sin_pendiente_a = any(
        tokens[i] in ("sin", "no", "aun", "todavia")
        and any(0 < j - i <= 3 for j in pendiente_a)
        for i in range(len(tokens)))
    if (sin_pendiente_a
            and not afirmado_11(
                ("cuanto", "cuanta", "cuantos",
                 "cuantas", "total", "media",
                 "suma", "preve", "pronostic"))
            and not herramienta_7):
        conceptos.add("filtro_fuerte")
        if not posiciones_3(
                ("stock", "almacen", "agot", "ritmo",
                 "tendencia", "genero")):
            conceptos.difference_update(
                {"racha", "racha_agota"})

    # Quedarse solo con unas columnas, con nombres
    # mas claros: las columnas afirmadas con «solo»
    # o «necesito» y los nombres afirmados junto a
    # claro, renombrar o cambiar es seleccionar y
    # renombrar columnas, aunque una columna se
    # llame vencimiento. Dividir o unir columnas
    # afirmado sigue en su pieza.
    columnas_a = afirmado_11(("columna", "columnas"))
    nombres_a = afirmado_11(("nombre", "nombres"))
    if (columnas_a and nombres_a
            and afirmado_11(
                ("solo", "necesito", "quiero",
                 "quedarme", "quedate", "deja"))
            and afirmado_11(
                ("clar", "renombr", "cambi", "mejor"))
            and not afirmado_11(
                ("divid", "part", "unir", "juntar"))
            and not herramienta_7):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.discard("vencimiento")

    # Dias que van de un hito a otro: «dias que van
    # del alta a la primera visita», «dias que
    # pasan desde el pedido hasta la entrega» es
    # calcular con fechas por fila. La primera
    # visita es un hito, no la primera fila de cada
    # grupo, y el «cada socio» no agrupa nada si no
    # hay total ni media pedidos.
    dias_a = exacto_6(("dias", "dia"))
    if (dias_a
            and exacto_6(
                ("van", "pasan", "transcurren",
                 "entre"))
            and (exacto_6(
                    ("desde", "del", "hasta", "entre"))
                 or any(tokens[i] == "de" and "a" in
                        tokens[i + 1:i + 6]
                        for i in range(len(tokens))))
            and not afirmado_11(
                ("total", "media", "suma", "cuenta",
                 "cuantos", "cuantas", "central",
                 "mediana", "calendario"))
            and not herramienta_7):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            agrupar_8 | {"primero_ultimo_grupo",
                         "extremo_grupo"})

    # -- Casos en los que la pieza correcta ni
    # puntuaba o la negada ganaba. Conceptos
    # generales por estructura, no de frase: lo
    # negado no enciende la tarea negada y la
    # calculadora nombrada sigue mandando. --

    # Duplicados aproximados sin quitar: duplicados
    # o repetidos con parecido, criterio estadistico,
    # no identicos, casi iguales o que varian un
    # poco, sin verbo de quitar afirmado, es
    # detectar duplicados con criterio estadistico
    # en el banco R. Exigir el parecido afirmado
    # hacia que el alcance de «no sean
    # identicos del todo, con parecido» se lo comia;
    # aqui la estructura se mira entera. Quitar los
    # repetidos, aunque varien, con el quitar
    # afirmado sigue en Quitar repetidos, y las
    # palabras repetidas de un texto en su pieza.
    duplicados_2 = afirmado_11(
        ("duplic", "dupliqu", "repetid"))
    aproximado_1 = posiciones_3(
        ("parecid", "estadistic", "probable",
         "casi")) or [
        i for i, token in enumerate(tokens)
        if token.startswith(("varien", "variando"))
        or (token.startswith(("identic", "exact"))
            and any(t in ("no", "sin", "ni")
                    for t in tokens[max(0, i - 3):i]))]
    if (duplicados_2 and aproximado_1
            and not quitar_7
            and not posiciones_3(("palabra",))
            and not herramienta_7):
        conceptos.add("duplicados_probables")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno",
             "duplicado", "quitar", "filas_en_blanco",
             "filas_incompletas", "agrupacion_clasica",
             "cada_grupo", "probabilidad", "parecido",
             "parecidos_entre_listas"})

    # Huecos de ausencia preguntados: donde faltan
    # datos, que dias faltan datos en cada tienda o
    # los huecos de ausencia, sin rellenar afirmado
    # ni quitar afirmado, es detectar huecos en el
    # banco R, negando rellenar delante o detras.
    # La agrupacion de paso (cada tienda), la
    # calidad de paso (faltan) y el rellenar de
    # paso (huecos) se apagan. Rellenar los huecos
    # afirmado sigue en Rellenar vacios, quitar las
    # fichas a las que les falta un dato en quitar
    # filas incompletas, las reglas de calidad en
    # comprobar calidad y el texto con huecos de
    # cifras en su pieza.
    huecos_5 = posiciones_3(
        ("hueco", "huecos", "ausencia", "ausencias"))
    faltan_1 = posiciones_3(("falt", "ausent"))
    donde_4 = posiciones_3(
        ("donde", "cuantos", "cuantas", "que"))
    if (((huecos_5 and faltan_1)
         or (donde_4 and faltan_1
             and posiciones_3(("dato", "datos"))
             and solo_negado_3(("rellen",))))
            and not afirmado_11(
                ("rellen", "complet", "escrib"))
            and not quitar_7
            and not posiciones_3(
                ("regla", "reglas", "cumpl"))
            and "texto_con_cifras" not in conceptos
            and not herramienta_7):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            agrupar_8 | {
                "calidad_aviso", "calidad_regla",
                "falta", "rellenar",
                "rellenar_escribe", "dimension",
                "filas_incompletas",
                "filas_en_blanco"})

    # Codigo a nombre con tabla de equivalencias:
    # pasar, convertir, traducir o sustituir los
    # codigos por su nombre segun la tabla de
    # equivalencias o correspondencias es volcar
    # en otra tabla en Trabajo. La equivalencia
    # entre grupos con margen sigue en TOST y
    # traer un dato de otra tabla en su pieza.
    codigo_3 = posiciones_3(("codigo", "codigos"))
    nombre_3 = posiciones_3(
        ("nombre", "nombres", "descripcion",
         "denominacion"))
    tabla_equiv_1 = posiciones_3(
        ("equivalencia", "equivalencias",
         "correspondencia", "correspondencias",
         "traduccion"))
    if (codigo_3 and nombre_3 and tabla_equiv_1
            and posiciones_3(
                ("pasa", "pasar", "conviert",
                 "convert", "traduc", "sustitu",
                 "cambia", "cambiar", "mapea",
                 "mapear"))
            and not posiciones_3(
                ("margen", "tost"))
            and not herramienta_7):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"equivalencia_tost", "clave",
             "convertir", "segun_sin_grupo",
             "dimension", "traer_dato"})

    # Calcular en cada fila es la calculadora:
    # calcula en cada fila, linea o registro con
    # una operacion (restando fechas, dividiendo,
    # un porcentaje) crea la columna nueva en
    # Trabajo, aunque la operacion sea entre
    # fechas. Calcular con fechas sin cada fila
    # sigue en el banco R, la columna segun
    # condicion en la suya y sacar parte de la
    # fecha tambien.
    cada_fila_5 = cerca_20(
        exacto_6(("cada",)),
        posiciones_3(
            ("fila", "filas", "linea", "lineas",
             "registro", "registros")), 2)
    operacion_7 = posiciones_3(
        ("calcul", "rest", "suma", "sumando",
         "multiplic", "divid", "porcentaje",
         "porcentajes"))
    if (cada_fila_5 and operacion_7
            and not posiciones_3(
                ("condicion", "cumpl", "marca",
                 "senala", "modifica", "modificar"))
            and not cerca_20(
                posiciones_3(
                    ("sube", "subir", "baja", "bajar",
                     "cambia", "cambiar", "ajusta",
                     "ajustar", "aumenta", "aumentar",
                     "incrementa", "reduce", "reducir")),
                posiciones_3(("valor", "valores")), 4)
            and not cerca_20(
                posiciones_3(("valor", "valores")),
                posiciones_3(("columna", "columnas")),
                4)
            and not herramienta_7):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "operar_valores", "dividir",
             "proporcion", "dimension",
             "cada_grupo", "agrupacion_clasica"})

    # Medida estadistica por cada grupo es agrupar
    # con calculo: desviacion tipica, dispersion,
    # varianza, media, mediana o percentil por
    # cada segmento, grupo o categoria, o por
    # segmento o grupo, es agrupar y resumir con
    # calculo en el banco R. El segmento aqui es
    # el grupo por el que se resume, no segmentar
    # filas parecidas, y la medida sin grupo sigue
    # en resumir una columna.
    medida_8 = afirmado_11(
        ("desviacion", "dispersion", "varianza",
         "mediana", "percentil", "cuartil",
         "tipica"))
    grupo_15 = posiciones_3(
        ("segmento", "segmentos", "grupo",
         "grupos", "categoria", "categorias"))
    por_grupo_5 = cerca_20(
        posiciones_3(("por", "cada")), grupo_15, 2)
    if (medida_8 and grupo_15 and por_grupo_5
            and not posiciones_3(
                ("tramo", "tramos", "parecid"))
            and not herramienta_7):
        conceptos.update(
            {"calculo", "calculo_grupo",
             "valor_central_grupo"})
        conceptos.difference_update(
            {"segmentar", "segmentar_variante",
             "atipico", "valor_central",
             "total_clasico", "agrupacion_clasica",
             "cada_grupo", "grupo", "dimension"})

    # Renglones sin nada escrito que borrar: filas,
    # renglones o lineas sin nada, en blanco, sin
    # datos o vacias del todo, con borrar o quitar
    # afirmado, es quitar filas vacias. Quitar las
    # fichas a las que les falta un dato concreto
    # sigue en quitar filas incompletas.
    renglon_1 = posiciones_3(
        ("renglon", "renglones", "fila", "filas",
         "linea", "lineas"))
    en_blanco_1 = afirmado_11(
        ("blanco", "vacia", "vacias", "vacio",
         "vacios")) or cerca_20(
        posiciones_3(("sin",)),
        posiciones_3(
            ("nada", "datos", "contenido",
             "escrito")), 2)
    if (renglon_1 and en_blanco_1 and quitar_7
            and not posiciones_3(
                ("falta", "faltan", "incomplet",
                 "celda", "celdas", "casilla",
                 "casillas"))
            and not herramienta_7):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas", "repetidas_fila",
             "duplicado"})

    # Datos fiables y completos en general:
    # fiabilidad o completitud de los datos en
    # general, sin escala de encuesta ni reglas
    # concretas, es comprobar calidad en Trabajo.
    if ((posiciones_3(
            ("fiable", "fiables", "fiabilidad"))
            or exacto_6(
                ("completo", "completos", "completa",
                 "completas")))
            and posiciones_3(("dato", "datos"))
            and not posiciones_3(
                ("cronbach", "escala", "encuesta",
                 "pregunta", "preguntas", "regla",
                 "reglas"))
            and not quitar_7
            and not afirmado_11(("rellen",))
            and not herramienta_7):
        conceptos.add("calidad_aviso")
        conceptos.difference_update(
            {"escala", "dimension"})

    # Repetir cada uno por cada otro: repite cada
    # producto una vez por cada talla es repetir
    # pasos por cada en Trabajo. Las palabras
    # repetidas y quitar repetidos siguen en las
    # suyas, sin el por cada.
    if (afirmado_11(("repite", "repetir",
                      "repitan"))
            and cerca_20(
                posiciones_3(("por",)),
                exacto_6(("cada",)), 1)
            and not posiciones_3(("palabra",))
            and not herramienta_7):
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno",
             "aparece", "repetido", "cada_grupo",
             "agrupacion_clasica"})

    # Parecidos a uno concreto: clientes parecidos
    # a este, a ese o a uno de referencia, sin
    # grupos ni segmentos, es buscar parecidos.
    # Segmentar filas parecidas en grupos sigue en
    # segmentar filas parecidas.
    parecido_3 = posiciones_3(("parecid",))
    concreto_1 = [
        i for i in parecido_3
        if any(token in ("este", "esta", "ese", "esa",
                         "concreto", "concreta")
               for token in tokens[i + 1:i + 4])]
    if (parecido_3 and concreto_1
            and not posiciones_3(
                ("grupo", "grupos", "segmento",
                 "segmentos", "tramo", "tramos"))
            and not herramienta_7):
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"segmentar", "segmentar_variante",
             "parecido_entre", "habitos"})

    # Muestra para auditar: una muestra elegida
    # para auditar, con criterio estadistico o
    # sin el, es la muestra de auditoria en el
    # banco R. Tomar una muestra al azar sin
    # auditar sigue en Trabajo.
    if (posiciones_3(("muestra", "muestras"))
            and posiciones_3(("audit",))
            and not herramienta_7):
        conceptos.add("muestra_auditoria")
        conceptos.difference_update(
            {"total_clasico", "primeras_filas",
             "dimension"})

    # Regresion logistica nombrada: logistica con
    # regresion, modelo, predecir o probabilidad
    # es estimar la probabilidad de si o no, no
    # la regresion lineal.
    if (posiciones_3(("logistica", "logistico"))
            and posiciones_3(
                ("regresion", "modelo", "predec",
                 "probabil", "predic"))
            and not herramienta_7):
        conceptos.update(
            {"causa_binario", "probabilidad"})
        conceptos.difference_update(
            {"explicar", "clasificar",
             "segun_sin_grupo", "dimension"})

    # Comparar cantidades antes y despues de un
    # cambio, sin los mismos casos medidos dos
    # veces ni proporcion de si, es comparar
    # cantidades en el banco R. Los mismos casos
    # antes y despues siguen en pareadas y la
    # proporcion en McNemar.
    if (posiciones_3(("compar",))
            and posiciones_3(
                ("cantidad", "cantidades",
                 "importe", "importes"))
            and "antes_despues" in conceptos
            and not posiciones_3(
                ("mismo", "misma", "mismos",
                 "mismas", "proporcion",
                 "proporciones", "mcnemar"))
            and not herramienta_7):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos",
             "comparar", "total_clasico"})

    # Prueba de una muestra contra lo prometido:
    # una muestra cuya media se aparta de un valor
    # de referencia, prometido u objetivo es
    # comparar contra una referencia. La muestra
    # de auditoria y comparar dos muestras siguen
    # en las suyas.
    una_muestra_1 = cerca_20(
        exacto_6(("una",)),
        posiciones_3(("muestra", "muestras")), 1)
    if (una_muestra_1
            and posiciones_3(
                ("prueba", "aparta", "apart",
                 "referencia", "prometid",
                 "objetivo"))
            and not posiciones_3(("audit",))
            and not herramienta_7):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"muestra", "calculo", "numero",
             "muestra_auditoria"})

    # McNemar nombrado es McNemar: el nombre
    # propio manda sobre el antes y despues
    # generico de pareadas.
    if (posiciones_3(("mcnemar",))
            and not herramienta_7):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos",
             "comparar"})

    # Grafico de investigacion o diagnostico:
    # grafico para explorar la relacion entre dos
    # medidas con su ajuste, o de diagnostico, es
    # el grafico de diagnostico. El grafico de
    # presentacion de barras o lineas sigue en
    # dibujar un grafico.
    if (posiciones_3(("grafico", "graficos"))
            and (afirmado_11(
                    ("investigacion", "diagnost",
                     "residuo", "residuos"))
                 or (posiciones_3(("explor",))
                     and posiciones_3(
                         ("relacion", "ajuste"))))
            and not herramienta_7):
        conceptos.add("grafico_diagnostico")
        conceptos.difference_update(
            {"grafico", "grafico_forma",
             "relacion", "dimension"})

    # -- la diferencia entre
    # dos columnas es la calculadora, la medida por
    # cada dimension agrupa con calculo y los ocho
    # menores aterrizan por su estructura. Lo negado
    # no enciende la tarea negada y la calculadora
    # nombrada sigue mandando en Trabajo. --

    # Diferencia entre dos magnitudes en una
    # columna: una columna con la diferencia, la
    # resta, la suma, el producto o el cociente
    # entre dos cantidades de la misma fila, o con
    # una menos otra, es operar entre columnas en
    # la calculadora de Trabajo, fila a fila. La
    # diferencia de paso que comparaba grupos se
    # apaga. La diferencia entre grupos o
    # colectivos, entre lo esperado y lo real,
    # entre antes y despues y la significativa
    # siguen en el banco R.
    operacion_8 = posiciones_3(
        ("diferencia", "resta", "suma", "producto",
         "cociente", "division", "multiplicacion"))
    entre_y_2 = any(
        tokens[i] == "entre" and "y" in tokens[i + 1:]
        for i in range(len(tokens)))
    menos_1 = cerca_20(
        columna_13, posiciones_3(("menos",)), 6)
    if (columna_13 and ((operacion_8 and entre_y_2)
                       or menos_1)
            and not posiciones_3(
                ("grupo", "grupos", "colectivo",
                 "colectivos", "significativ",
                 "estadistic", "muestra", "muestras",
                 "tratamiento", "control"))
            and not (posiciones_3(("esperado",))
                     and posiciones_3(("real",)))
            and "antes_despues" not in conceptos
            and not herramienta_7):
        conceptos.update(
            {"operacion_columnas", "calculo_fila"})
        conceptos.difference_update(
            {"diferencia", "total_clasico",
             "comparar", "duda", "grupo",
             "dos_grupos_distinto"})

    # Medida estadistica por cada dimension
    # cualquiera: desviacion tipica, dispersion,
    # varianza, media, mediana, percentil o
    # cuartil por cada aula, por sede o para cada
    # turno es agrupar y resumir con calculo en
    # el banco R, como la medida por segmento.
    # La dispersion de una columna
    # suelta, sin dimension, sigue en resumir una
    # columna, y la media por cada euro o por
    # persona sigue en la calculadora.
    medida_9 = afirmado_11(
        ("desviacion", "dispersion", "varianza",
         "mediana", "percentil", "cuartil",
         "tipica", "media", "promedio"))
    dimension_3 = [
        i + 2 for i in range(len(tokens) - 2)
        if tokens[i] in ("por", "para", "en")
        and tokens[i + 1] == "cada"
        and i not in negadas_9
        and len(tokens[i + 2]) >= 3
        and tokens[i + 2] not in (
            "fila", "filas", "columna", "columnas",
            "linea", "lineas", "registro",
            "registros", "celda", "celdas",
            "valor", "valores", "euro", "euros",
            "unidad", "unidades", "persona",
            "personas", "cien", "ciento",
            "muestra", "muestras")]
    if (medida_9 and dimension_3
            and not posiciones_3(
                ("tramo", "tramos", "parecid",
                 "ratio", "margen", "compar"))
            and not herramienta_7):
        conceptos.update(
            {"calculo", "calculo_grupo",
             "valor_central_grupo"})
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "atipico", "valor_central",
             "segmentar", "segmentar_variante",
             "total_clasico", "agrupacion_clasica",
             "cada_grupo", "grupo", "dimension"})

    # Sin pareja en la otra tabla: que envios no
    # tienen cliente correspondiente en la otra
    # tabla, que filas no aparecen en la otra o
    # quedan sin correspondencia, es filas sin
    # pareja en Trabajo. Unir las dos tablas
    # afirmado y traer un dato de la otra siguen
    # en las suyas: aqui la ausencia de pareja es
    # lo que se pregunta.
    otra_2 = posiciones_3(("otra", "otro"))
    tabla_8 = posiciones_3(
        ("tabla", "lista", "hoja", "fichero"))
    sin_pareja_1 = cerca_20(
        posiciones_3(("sin", "no", "nunca")),
        posiciones_3(
            ("pareja", "correspondiente",
             "correspondencia", "aparece",
             "aparecen", "consta", "constan",
             "tiene", "tienen", "hay")), 4)
    if (otra_2 and tabla_8 and sin_pareja_1
            and not posiciones_3(
                ("parecid", "trae", "traer",
                 "anade", "anadir", "une", "unir",
                 "junta", "juntar", "cruza",
                 "cruzar"))
            # Buscar las sin pareja negado no las
            # pide: «suprime la columna, sin buscar
            # filas sin pareja en la otra tabla» es
            # eliminar la columna.
            and not cerca_20(
                posiciones_3(("sin", "no", "nunca")),
                posiciones_3(
                    ("buscar", "busca", "ver",
                     "detectar", "detecta")), 2)
            and not (columna_13 and quitar_7)
            and not herramienta_7):
        conceptos.add("sin_pareja_llano")
        conceptos.difference_update(
            {"dimension", "filtrar",
             "filtro_fuerte", "filtro_quedarse"})

    # Combinaciones que deberia haber: crear o
    # generar las filas o combinaciones que
    # deberia haber para cada aula y cada dia,
    # aunque no haya clase, es generar
    # combinaciones esperadas en Trabajo. La
    # lista de dias de un periodo sin cada y cada
    # sigue en crear el calendario.
    crear_7 = posiciones_3(
        ("crea", "crear", "genera", "generar",
         "prepara", "preparar", "construy"))
    deberia_1 = posiciones_3(
        ("deberia", "deberian", "esperada",
         "esperadas", "esperado", "esperados"))
    cada_cada_1 = tokens.count("cada") >= 2
    if (crear_7
            and posiciones_3(
                ("fila", "filas", "combinacion",
                 "combinaciones", "registro",
                 "registros"))
            and (deberia_1 or cada_cada_1)
            and (cada_cada_1 or posiciones_3(
                ("combinacion", "combinaciones")))
            and not herramienta_7):
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            {"crear_calendario", "cada_grupo",
             "dimension", "categoria",
             "agrupacion_clasica", "nueva"})

    # Siglas a nombre con tabla de equivalencias:
    # convertir las siglas, abreviaturas, claves
    # o codigos en su nombre entero usando la
    # tabla de equivalencias o correspondencias
    # es volcar en otra tabla en Trabajo, como
    # pasar de codigo a nombre. La
    # equivalencia entre grupos dentro de un
    # margen sigue en TOST y sustituir un texto
    # por otro sin tabla en buscar y reemplazar:
    # los dos conceptos de paso se apagan.
    codigo_4 = posiciones_3(
        ("codigo", "codigos", "sigla", "siglas",
         "abreviatura", "abreviaturas", "clave",
         "claves"))
    if (codigo_4
            and posiciones_3(
                ("nombre", "nombres", "descripcion",
                 "denominacion"))
            and posiciones_3(
                ("equivalencia", "equivalencias",
                 "correspondencia",
                 "correspondencias", "traduccion"))
            and not posiciones_3(
                ("margen", "tost", "grupo",
                 "grupos"))
            and not herramienta_7):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"equivalencia_tost",
             "buscar_reemplazar", "conversion",
             "cada_grupo", "clave", "dimension",
             "traer_dato", "segun_sin_grupo"})

    # Quedarse solo con unos campos con nombres
    # que se entiendan: quedarse solo con dia,
    # tienda y total, con nombres claros o que se
    # entiendan, es seleccionar y renombrar
    # columnas aunque no se diga columnas. El
    # filtrar de paso se apaga. Quedarse solo con
    # las filas que cumplen, sin nombres, sigue
    # en filtrar.
    if (posiciones_3(
            ("quedate", "quedarme", "quedarse",
             "quedarte", "deja", "dejame"))
            and posiciones_3(
                ("solo", "sola", "solamente",
                 "unicamente"))
            and posiciones_3(("nombre", "nombres"))
            and posiciones_3(
                ("entiendan", "entiende", "clar",
                 "comprensib", "renombr",
                 "legib"))
            and not posiciones_3(
                ("fila", "filas", "divid", "part",
                 "unir", "juntar"))
            and not herramienta_7):
        conceptos.update(
            {"elegir_columnas",
             "renombrar_columna"})
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "filtro_quedarse", "quedarse",
             "solo", "ratio_nombre", "nombre"})

    # Cuanto hay que comprar o fabricar contando
    # lo que queda: cuanta tela hay que comprar
    # para los encargos pendientes contando la
    # que queda en el taller es calcular
    # necesidades de fabricacion y compra en el
    # banco R. El coste de fabricar con
    # materiales sigue en coste de la receta y
    # comprar sin encargos ni existencias no
    # enciende la regla.
    # El infinitivo manda: «cuantos articulos
    # compra cada socio» cuenta compras hechas,
    # no necesidades por cubrir.
    comprar_2 = posiciones_3(
        ("comprar", "fabricar", "producir",
         "reponer", "pedir", "encargar"))
    encargo_1 = posiciones_3(
        ("encargo", "encargos", "pedido",
         "pedidos", "pendiente", "pendientes",
         "demanda"))
    # Las existencias son el almacen, el taller o
    # la despensa, no el «cuanto me queda» del
    # margen de la calculadora.
    existencias_1 = posiciones_3(
        ("existencia", "existencias", "almacen",
         "taller", "stock", "inventario",
         "despensa"))
    if (comprar_2 and (encargo_1 or existencias_1)
            and posiciones_3(
                ("cuanto", "cuanta", "cuantos",
                 "cuantas", "necesidad",
                 "necesidades", "hay", "toca",
                 "falta", "faltan"))
            and not posiciones_3(
                ("coste", "costes", "escandallo",
                 "cuesta", "cuestan"))
            and "coste_receta" not in conceptos
            and not herramienta_7):
        conceptos.update(
            {"necesidades", "necesidades_compra"})
        conceptos.difference_update(
            {"total_clasico", "ratio_nombre",
             "quedarse", "dimension"})

    # Componentes principales: resumir muchas
    # medidas que van juntas en unos pocos
    # componentes principales es PCA en el banco
    # R. La relacion y el covaria de paso, que
    # robaban a la pieza, se apagan dentro de
    # esta estructura. El analisis factorial con
    # factores latentes sigue en su pieza y la
    # relacion entre dos columnas sin componentes
    # en medir la relacion.
    if (posiciones_3(("componente", "componentes"))
            and posiciones_3(
                ("principal", "principales", "pca"))
            and not posiciones_3(
                ("factorial", "latente", "latentes"))
            and not herramienta_7):
        conceptos.add("componentes_pca")
        conceptos.difference_update(
            {"relacion", "covaria_mismo_sentido",
             "cambio_cantidad", "sube_baja",
             "mas_mas", "resumir", "unir",
             "superlativo_nombre"})

    # Variando con el paso del tiempo: como ha
    # ido variando o evolucionando la cuota de
    # cada servicio con el paso de los anos, o a
    # lo largo del tiempo, es reconstruir el
    # historico de cambios en el banco R. El
    # grafico de la evolucion sigue en dibujar
    # un grafico y prever lo que viene en Prever.
    variando_2 = posiciones_3(
        ("variando", "evolucionando", "variado",
         "evolucionado", "cambiando"))
    paso_1 = cerca_20(
        posiciones_3(("paso", "largo", "curso")),
        posiciones_3(
            ("ano", "anos", "tiempo", "mes",
             "meses")), 3) or posiciones_3(
        ("historico", "historica"))
    if (variando_2 and paso_1
            and not posiciones_3(
                ("grafico", "graficos", "preve",
                 "pronostic", "predic", "acumulado",
                 "acumulada"))
            and not herramienta_7):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "cada_grupo", "dimension",
             "tendencia", "racha_agota",
             "atipico"})

    # Segmentar por la manera de hacer algo:
    # segmenta los clientes por su manera o
    # forma de comprar, gastar, usar o visitar
    # es segmentar por comportamiento en el
    # banco R, no agrupar filas parecidas.
    # Segmentar por tramos de gasto o por nivel
    # sigue en segmentar por valor.
    if (posiciones_3(("segmenta", "segmentar",
                      "segmentando"))
            and posiciones_3(
                ("manera", "forma", "modo",
                 "habito", "habitos",
                 "comportamiento"))
            and posiciones_3(
                ("comprar", "compra", "compran",
                 "gastar", "gastan", "usar",
                 "usan", "visitar", "visitan",
                 "consumir", "consumen",
                 "comportarse", "comportamiento",
                 "habito", "habitos"))
            and not posiciones_3(
                ("tramo", "tramos", "nivel",
                 "niveles", "corte", "cortes",
                 "parecid", "clustering"))
            and not herramienta_7):
        conceptos.add("segmentar_comportamiento")
        conceptos.difference_update(
            {"dimension", "parecido",
             "parecido_entre", "habitos"})

    # -- conceptos generales,
    # sin frases memorizadas. --

    # Codigo a texto con equivalencias: traducir,
    # pasar, convertir o sustituir cada codigo,
    # sigla o abreviatura a su texto, nombre o
    # descripcion completo segun la tabla o lista
    # de equivalencias o correspondencias es
    # volcar en otra tabla (mapear) en Trabajo.
    # Dos grupos equivalentes dentro de un margen
    # sigue en TOST y traer el dato de otra tabla
    # por su clave en buscar en otra tabla.
    codigo_5 = afirmado_11(
        ("codigo", "codigos", "sigla", "siglas",
         "abreviatura", "abreviaturas", "clave",
         "claves"))
    equivalencias_1 = afirmado_11(
        ("equivalencia", "equivalencias",
         "correspondencia", "correspondencias"))
    traduce_1 = afirmado_11(
        ("traduc", "pasa", "pasar", "conviert",
         "convert", "sustitu", "reemplaz", "cambi"))
    texto_nombre_1 = afirmado_11(
        ("texto", "nombre", "descripcion",
         "completo", "completa", "entero", "entera",
         "largo", "larga"))
    tost_1 = (afirmado_11(("grupo", "grupos"))
              and afirmado_11(
                  ("margen", "tolerancia", "tost")))
    traer_otra_1 = (
        afirmado_11(("trae", "traer", "busca",
                    "buscar"))
        and cerca_20(
            afirmado_11(("otra", "otro")),
            afirmado_11(("tabla", "lista", "hoja")),
            2))
    if (codigo_5 and equivalencias_1
            and (traduce_1 or texto_nombre_1)
            and not tost_1 and not traer_otra_1
            and not herramienta_7):
        conceptos.add("codigo_a_texto")
        conceptos.difference_update(
            {"equivalencia_tost", "cada_categoria",
             "segun_sin_grupo", "segun_grupo",
             "texto", "texto_tipo", "clave",
             "convertir", "categoria", "cada",
             "dimension", "buscar_reemplazar"})

    # Muestra al azar: coger, tomar, elegir, sacar
    # o seleccionar al azar o aleatoriamente un
    # numero de filas, casos o expedientes, o una
    # muestra al azar, es tomar muestra en
    # Trabajo, tambien para comprobarlos a mano.
    # La muestra de auditoria y el tamano de
    # muestra necesario siguen en el banco R, y
    # el azar como casualidad de una diferencia
    # entre grupos en comparar grupos: sin verbo
    # de coger ni muestra nombrada no enciende.
    azar_2 = afirmado_11(
        ("azar", "aleatorio", "aleatoria",
         "aleatorios", "aleatorias"))
    coge_1 = afirmado_11(
        ("coge", "coger", "coged", "toma", "tomar",
         "elige", "elegir", "elegidos", "elegidas",
         "saca", "sacar", "selecciona",
         "seleccionar", "extrae", "extraer",
         "aparta", "apartar"))
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"equivalencias_1", "azar_2", "coge_1"}
        }
    )
