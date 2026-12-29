"""La negación y el sustantivo de oficio: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _hay_raiz, _posiciones

__all__ = ["aplicar_negacion_1"]


def aplicar_negacion_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    hay_5 = contexto.get("hay_5")
    cerca_4 = contexto.get("cerca_4")
    excl_grupo_1 = {
        "fila", "filas", "linea", "lineas", "columna",
        "columnas", "campo", "campos", "valor", "valores",
        "vez", "veces", "ciento", "cien", "ejemplo", "favor",
        "coma", "comas", "guion", "guiones", "espacio",
        "separador", "una", "uno", "un", "la", "el", "los",
        "las", "su", "sus", "mi", "mis", "que", "sea",
        "sean", "si", "no", "categoria", "categorias",
        "estado", "estados", "tipo", "tipos", "clase",
        "clases", "vigencia", "fecha", "fechas", "nada",
        "ninguno", "ninguna", "nadie", "nunca", "cantidad",
        "importe", "precio", "total", "suma", "numero",
        "porcentaje", "media", "mediana", "promedio"}
    grupo_1 = bool({"por_grupo", "cada_grupo", "segun_grupo"}
                   & conceptos) or any(
        token in ("cada", "por", "segun")
        and i + 1 < len(tokens)
        and tokens[i + 1] not in excl_grupo_1
        and len(tokens[i + 1]) >= 3
        for i, token in enumerate(tokens))

    # El sustantivo de persona no es el verbo de repartir:
    # contar rutas por repartidor es agrupar, y «entregas» no
    # es «entre». Repartir exige verbo de reparto o prorrateo
    # sobre un importe, gasto, objetivo o total.
    verbo_reparto_1 = any(
        token.startswith(("repartir", "reparte", "reparten",
                          "repartiendo", "reparto", "prorrat",
                          "distribuir", "distribuye",
                          "distribuyen", "distribuyendo"))
        for token in tokens)
    if not verbo_reparto_1:
        conceptos.difference_update(
            {"repartir", "repartir_comun"})
    elif ("entre" not in tokens and "segun" not in tokens
            and not hay_5(("gasto", "coste", "alquiler",
                           "total", "objetivo",
                           "presupuesto", "comun"))):
        conceptos.discard("repartir_comun")
    # «Mayor» no es el mes de mayo.
    if "mayo" not in tokens and hay_5(("mayor", "mayores")):
        conceptos.discard("mes_nombre")
    # Numerar de verdad es verbo numerar, correlativo o
    # 1, 2, 3: «numero de pedido» es el nombre de la clave,
    # «no sea numero» es el tipo y «numero cero» un valor.
    numerar_real_1 = (
        any(token.startswith(("numera", "enumera"))
            for token in tokens)
        or hay_5(("correlativ",))
        or ("1" in tokens and "2" in tokens and "3" in tokens)
        or (cerca_4(("numero",), ("fila", "filas", "linea",
                                   "lineas"), 2)
            and hay_5(("empezando", "empieza", "desde",
                       "orden", "correlativ")))
        or (hay_5(("numero", "numeros"))
            and hay_5(("fila", "filas", "linea", "lineas"))
            and cerca_4(("empezando", "empieza"),
                        ("uno", "1", "cero"), 3)))
    if not numerar_real_1:
        conceptos.discard("numerar_filas")

    # Acumulado y media de los ultimos periodos: la media de
    # los ultimos N meses, semanas o periodos es media movil
    # aunque no se diga movil, y absorbe la ultima fila
    # espuria de «ultimos». La revision mas reciente de cada
    # grupo sigue en ultima fila de grupo.
    media_ultimos_1 = (
        cerca_4(("media", "promedio"),
                ("ultimos", "ultimas", "ultimo", "ultima"), 3)
        and hay_5(("mes", "meses", "semana", "semanas",
                   "periodo", "periodos", "dia", "dias",
                   "trimestre", "trimestres", "ano", "anos")))
    if media_ultimos_1 or "acumulado" in conceptos\
            or "media_movil" in conceptos:
        if media_ultimos_1:
            conceptos.add("media_movil")
        conceptos.difference_update(
            {"ultima_ficha", "ultima_fila",
             "agrupacion_clasica", "calculo_grupo"})

    # Juntar textos por grupo: juntar o reunir los textos de
    # cada grupo en una celda o casilla, separados por comas,
    # guiones o el separador que sea, es medida clasica de
    # agrupar. El separador con el que se junta no divide la
    # columna; partir dos datos juntos en dos columnas sigue
    # en dividir y pegar dos campos en uno, en unir columnas.
    if (("juntar_en_celda" in conceptos
         or (hay_5(("junta", "juntar", "juntan", "reune",
                    "reunir", "reunen", "agrupa", "agrupar",
                    "concatena", "concatenar"))
             and hay_5(("celda", "casilla"))))
            and (grupo_1 or "cada" in tokens)
            and not cerca_4(("en",), ("dos",), 1)):
        conceptos.add("juntar_en_celda")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"partir_texto", "dividir", "unir_textos",
             "unir_columnas"})

    # Extremo por grupo en llano: minimo, maximo, menor,
    # mayor o mas barato, caro, alto, bajo, grande o pequeno
    # de cada grupo o por grupo, tambien con entidad abierta,
    # es medida clasica de agrupar. Ordenar de mayor a menor,
    # quedarse solo con los que pasan de tanto, marcar si
    # supera y el ranking de los N mayores son otras piezas.
    extremo_1 = (
        hay_5(("minimo", "minima", "maximo", "maxima",
               "menor", "menores", "mayor", "mayores"))
        or cerca_4(("mas",),
                   ("barato", "barata", "caro", "cara",
                    "alto", "alta", "bajo", "baja",
                    "grande", "pequeno", "pequena"), 1))
    if (extremo_1 and grupo_1
            and "juntar_en_celda" not in conceptos
            and not hay_5(("ordena", "ordenar", "ordenados",
                           "ordenadas", "ranking"))
            and not cerca_4(("solo", "sola"),
                            ("con", "los", "las"), 2)
            and not (hay_5(("marca", "marcar", "etiquet",
                            "pon", "poner", "ponga"))
                     and "si" in tokens)
            and not cerca_4(("bajo", "debajo"),
                            ("cual", "que"), 2)
            and "valor_central" not in conceptos):
        conceptos.add("extremo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"direccion_orden", "umbral", "mes_nombre"})

    # Primero o ultimo valor por grupo: el primer o ultimo
    # valor, nombre o dato que aparece o consta en una
    # columna al resumir o agrupar por grupo es medida
    # clasica de agrupar, no filtrar ni quedarse con la fila
    # completa. Los primeros caracteres, en parte del texto;
    # las primeras filas, en la suya.
    primero_ultimo_1 = hay_5(
        ("primer", "primero", "primera", "ultimo", "ultima",
         "final"))
    if (primero_ultimo_1 and grupo_1
            and hay_5(("valor", "valores", "columna",
                       "columnas", "campo", "campos"))
            and not hay_5(("caracter", "caracteres",
                           "digito", "digitos", "letra",
                           "letras"))
            and not cerca_4(("primeras", "primeros"),
                            ("fila", "filas", "linea",
                             "lineas"), 2)
            and "media_movil" not in conceptos):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"filtro_quedarse", "ultima_ficha",
             "ultima_fila", "ratio_unidad",
             "resumir_columna", "filtrar"})

    # Ultima fila de cada grupo en llano: de cada entidad
    # quedarse o conservar su revision, ficha, pedido o
    # visita mas reciente o ultima, descartando las viejas o
    # anteriores. El ultimo valor de una columna al resumir
    # es medida clasica, arriba.
    if ("primero_ultimo_grupo" not in conceptos
            and grupo_1
            and (cerca_4(("mas",), ("reciente", "recientes"),
                         1)
                 or hay_5(("ultima", "ultimo")))
            and hay_5(("revision", "ficha", "fila",
                       "registro", "pedido", "visita",
                       "compra", "foto", "version"))
            and hay_5(("qued", "conserva", "conservar",
                       "deja", "descart", "unicamente"))
            and not hay_5(("ordena", "ordenar", "ordenados",
                           "ordenadas"))
            and "media_movil" not in conceptos):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse", "comprobar"})

    # Contar por grupo: conteo, recuento o cuantas de algo
    # por o de cada grupo es agrupacion clasica de Trabajo,
    # tambien con la persona o entidad abierta tras cada.
    conteo_implicito_1 = any(
        tokens[i] == "por" and tokens[i + 1:i + 2] == ["cada"]
        and i >= 1 and tokens[i - 1].endswith("s")
        and len(tokens[i - 1]) >= 4
        for i in range(len(tokens)))
    if (grupo_1
            and (hay_5(("conteo", "recuento", "contar",
                        "cuantas", "cuantos", "cantidad",
                        "numero"))
                 or conteo_implicito_1)
            and "calculo" not in conceptos
            and "veces" not in conceptos
            and "juntar_en_celda" not in conceptos
            and not ({"traer_dato", "ultima_ficha",
                       "vigente", "columna_condicion",
                       "valor_fijo", "grafico",
                       "media_movil", "acumulado",
                       "primero_ultimo_grupo",
                       "extremo_grupo", "filas_a_columnas",
                       "columnas_a_filas",
                       "rellenar_escribe", "quitar_errores",
                       "unir_tablas_llano", "calidad_regla",
                       "comprobar_formato",
                       "repetir_cierre", "calculo_fila",
                       "ratio_unidad", "division_unidad",
                       "precio_cantidad"} & conceptos)
            and not verbo_reparto_1):
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo" if "cada" in tokens
                      else "por_grupo")
        conceptos.difference_update(
            {"repartir", "repartir_comun"})

    # Medida de calculo por grupo, tambien tras cada
    # categoria: media, mediana, percentil o porcentaje por
    # grupo es agrupar con calculo de R. Cuantas veces sale
    # cada categoria y que parte es sigue en frecuencias.
    if (hay_5(("media", "mediana", "promedio", "percentil",
               "ponderad"))
            and (grupo_1 or "cada_categoria" in conceptos)
            and "sin_separar" not in conceptos
            and "media_movil" not in conceptos
            and "acumulado" not in conceptos):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"valor_central", "cada_categoria",
             "resumir_columna", "agrupacion_clasica",
             "extremo_grupo", "primero_ultimo_grupo"})
    if (hay_5(("porcentaje", "porcentual"))
            and (grupo_1
                 or cerca_4(("cada", "por"),
                            ("taller", "linea", "sede",
                             "tienda", "canal", "zona",
                             "grupo", "departamento",
                             "comercial", "cliente",
                             "producto", "region",
                             "ciudad", "marca"), 3)
                 or (cerca_4(("parte",), ("total",), 3)
                     and "cada" in tokens))
            and "veces" not in conceptos
            and "cada_categoria" not in conceptos
            and not hay_5(("misma", "mismo"))
            and "calculo_fila" not in conceptos):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.add("parte_cien")
        conceptos.difference_update(
            {"proporcion_suelta", "agrupacion_clasica",
             "repartir", "repartir_comun"})

    # Unir dos conjuntos por su clave: unir, enlazar o
    # juntar un conjunto con otro por su numero, codigo o
    # referencia, pudiendo salir una fila repetida por cada
    # detalle, es unir dos tablas. El numero de la clave no
    # numera filas; pegar dos campos en uno es unir columnas
    # y los nombres que no coinciden exactos, parecidos.
    if (hay_5(("junta", "juntar", "une", "unir", "unidos",
               "enlaza", "enlazar", "cruza", "cruzar",
               "conecta", "conectar"))
            and "con" in tokens
            and (hay_5(("veces", "repetid", "multiplic",
                        "duplic"))
                 or cerca_4(("por",),
                            ("numero", "codigo",
                             "referencia", "clave",
                             "localizador", "identificador"),
                            3))
            and "juntar_en_celda" not in conceptos
            and "unir_textos" not in conceptos
            and "parecido" not in conceptos
            and "tabla_cruzada" not in conceptos
            and not hay_5(("parec", "similar"))):
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update(
            {"numerar_filas", "veces", "veces_cada",
             "repetido"})

    # Buscar en otra tabla sin duplicar: traer un dato de
    # cada fila buscandolo en otra lista, tabla o fichero
    # sin que ninguna fila se duplique o se repita absorbe
    # la regla de calidad espuria del «sin que ninguna».
    # Avisar de que ninguna supere el limite o quede sin
    # obligatorio, sin traer nada, sigue en comprobar
    # calidad.
    if (("traer_dato" in conceptos
         or (hay_5(("trae", "traer", "traig", "busca",
                    "buscar", "buscandolo", "buscandola"))
             and hay_5(("lista", "tabla", "fichero",
                        "agenda", "catalogo", "hoja",
                        "otra", "otro"))))
            and cerca_4(("sin",),
                        ("duplic", "dupliqu", "repetid",
                         "multiplic", "multipliqu"), 6)
            and "vigente" not in conceptos):
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"calidad_regla", "calidad_aviso", "duplicado"})

    # Valor vigente en la fecha: traer a cada fila el valor,
    # precio o tarifa que valia, regia o estaba vigente en
    # su fecha desde otra tabla con vigencia. Reconstruir
    # que version valia desde cuando hasta cuando desde
    # fotos o copias repetidas sigue en historico.
    vigente_1 = any(
        token in ("vigente", "vigencia", "valia", "valian",
                  "regia", "regian")
        for token in tokens)
    historico_1 = (
        hay_5(("version", "versiones", "foto", "fotos",
               "copia", "copias", "historial",
               "reconstruir", "reconstruye"))
        and hay_5(("desde", "hasta", "cuando", "cambio",
                   "cambios")))
    if (vigente_1 and hay_5(("fecha", "fechas"))
            and hay_5(("trae", "traer", "traig", "cada",
                       "desde", "tabla", "lista"))
            and not historico_1):
        conceptos.add("vigente")
        conceptos.add("valor_vigente_llano")
        conceptos.difference_update(
            {"historico_cambios", "traer_dato"})

    # Rellenar con el anterior o el siguiente: donde o
    # cuando no hay, no consta o falta un dato, copiar o
    # poner el de la fila o linea anterior, siguiente o de
    # arriba es rellenar vacios. Dos polos de etiqueta si y
    # si no siguen en columna segun condicion.
    if (hay_5(("anterior", "siguiente", "arriba", "abajo"))
            and hay_5(("fila", "filas", "linea", "lineas",
                       "valor", "dato"))
            and hay_5(("copia", "copiar", "copie", "pon",
                       "poner", "ponga", "rellen", "deja",
                       "completa", "completar"))
            and (cerca_4(("no",),
                         ("hay", "consta", "conste",
                          "venga", "tenga"), 2)
                 or hay_5(("falta", "faltan", "vacio",
                           "vacia", "hueco", "huecos",
                           "donde", "cuando")))
            and not (hay_5(("marca", "marcar", "etiquet"))
                     and cerca_4(("si",), ("no",), 2))):
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"columna_condicion", "grafico_forma"})

    # Quitar filas con errores: descartar, quitar o fuera
    # las filas o lineas donde un valor no sea numero, fecha
    # o texto, o no encaje con su tipo. Ensenar las
    # apartadas con su motivo sigue en ver errores y
    # comprobar que cada valor sea de su tipo, en comprobar
    # datos.
    if (hay_5(("descart", "quit", "fuera", "elimin",
               "borr", "apart"))
            and hay_5(("fila", "filas", "linea", "lineas",
                       "registro", "registros"))
            and ((cerca_4(("no",), ("sea", "sean", "es",
                                     "son"), 2)
                  and hay_5(("numero", "numeros", "fecha",
                             "fechas", "texto", "importe",
                             "cantidad", "valor")))
                 or hay_5(("error", "errores", "encaj",
                           "valido", "valida")))
            and not hay_5(("ensena", "ensenar", "ver",
                           "verla", "verlas", "verlos",
                           "mirar", "muestra", "motivo",
                           "motivos"))
            and not cerca_4(("no",),
                            ("borr", "elimin", "quit",
                             "descart", "apart"), 3)):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"numerar_filas", "filtrar", "filtro_quedarse"})

    # Girar por destino en columnas: cada categoria, tipo o
    # valor que pase, quede o se convierta en una columna,
    # con su total o recuento por otra dimension, es filas a
    # columnas y absorbe la agrupacion del total de la
    # celda. Lo que ocupa columnas y se necesita en filas,
    # una por valor, es columnas a filas. Barras en
    # columnas para ensenar sigue en grafico.
    pos_columna_3 = _posiciones(tokens, ("columna",
                                         "columnas"))
    pos_fila_2 = _posiciones(tokens, ("fila", "filas"))
    if (pos_columna_3 and pos_fila_2
            and pos_columna_3[0] < pos_fila_2[0]
            and hay_5(("ocupa", "ocupan", "estan", "esta",
                       "viene", "vienen", "como", "en"))
            and hay_5(("necesito", "necesita", "quiero",
                       "pasa", "pasar", "convert",
                       "convier", "gir"))
            and not hay_5(("barra", "barras", "grafic",
                           "dibuj", "pinta", "pinte"))):
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            {"filas_a_columnas", "agrupacion_clasica",
             "calculo_fila", "grafico_forma"})
    elif (pos_columna_3
            and any(token == "cada"
                    and pos_columna_3[0] - i <= 8
                    and i < pos_columna_3[0]
                    for i, token in enumerate(tokens))
            and hay_5(("pase", "pasa", "pasar", "quede",
                       "queden", "sea", "sean", "propia",
                       "propio", "gira", "girar", "girando",
                       "convert", "convier"))
            and hay_5(("total", "recuento", "conteo",
                       "suma", "cuenta", "cuantas",
                       "cuantos", "gira", "girar",
                       "girando", "propia", "propio"))
            and not hay_5(("barra", "barras", "grafic",
                           "dibuj", "pinta", "pinte",
                           "plantilla"))
            and "columnas_a_filas" not in conceptos):
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"agrupacion_clasica", "calculo_fila",
             "como_texto", "a_numero", "girar",
             "cada_categoria"})

    # Valor fijo constante: columna con un cero, el mismo
    # valor, un texto o una fecha en todas las filas o
    # lineas es valor fijo, pieza viva que gana al hueco y a
    # numerar. La formula de cada fila sigue en la calculadora y
    # la condicion con dos polos, en la suya.
    if (hay_5(("columna", "campo"))
            and (cerca_4(("todas", "todos"),
                         ("fila", "filas", "linea",
                          "lineas"), 3)
                 or cerca_4(("cada",),
                            ("fila", "linea"), 2))
            and hay_5(("cero", "fijo", "fija", "constante",
                       "mismo", "misma"))
            and "columna_condicion" not in conceptos
            and not hay_5(("suma", "sumar", "resta",
                           "restar", "multiplic", "divid",
                           "formula", "porcentaje"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"numerar_filas", "calculo_fila", "partir_texto",
             "columna_nueva"})

    # Porcentaje fila a fila, calculadora de Trabajo
    # banco: que porcentaje o parte de una cantidad es otra
    # cantidad de la misma fila o linea, o en cada fila, es
    # calculo fila a fila. «Misma fila» no es mismo valor en
    # todas; el porcentaje del total por grupo sigue en
    # agrupar con calculo de R y condicion y valor fijo,
    # piezas vivas, nunca caen en la calculadora.
    pos_pct_1 = _posiciones(tokens, ("porcentaje",
                                     "porcentual"))
    misma_fila_1 = cerca_4(("misma", "mismo", "esa", "ese"),
                           ("fila", "linea"), 2)
    cada_fila_pct_1 = bool(pos_pct_1) and any(
        tokens[i] == "cada"
        and tokens[i + 1:i + 2] in (["fila"], ["linea"])
        and i < pos_pct_1[0]
        for i in range(len(tokens)))
    if (pos_pct_1 and "es" in tokens
            and (misma_fila_1 or cada_fila_pct_1)
            and "columna_condicion" not in conceptos
            and not hay_5(("total", "supone", "suponen",
                           "veces"))
            and not cerca_4(("todas", "todos"),
                            ("fila", "filas", "linea",
                             "lineas"), 3)):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"valor_fijo", "proporcion_suelta",
             "parte_cien", "calculo_grupo"})

    # Avisar de la regla: avisame si algo supera el limite
    # marcado o se queda sin obligatorio es comprobar
    # calidad, no etiquetar segun condicion. Marcar una
    # etiqueta si pasa y otra si no sigue en condicion.
    if (any(token.startswith(("avisa", "avisad"))
            for token in tokens)
            and (cerca_4(("supera", "superan", "supere",
                          "pasa", "pasen", "exced"),
                         ("limite", "tope", "maximo",
                          "plazo"), 4)
                 or cerca_4(("sin",),
                            ("cliente", "socio", "nombre",
                             "fecha", "responsable",
                             "comercial", "proveedor",
                             "campo", "dato"), 3))
            and "traer_dato" not in conceptos
            and not any(token in ("marca", "marcar",
                                  "etiqueta", "etiquetar")
                        for token in tokens)):
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            {"columna_condicion", "contra_referencia"})
    # -- la negacion y el sustantivo de oficio
    # no encienden la vecina, primero y ultimo valor por grupo
    # sin la palabra valor, valor absoluto a la calculadora sin
    # decidir y cada pieza contada por su estructura en
    # llano, no por su nombre. --
    def hay_6(raices):
        return _hay_raiz(tokens, raices)

    def cerca_5(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    # La negacion explicita de repartir no enciende repartir:
    # contar por grupo sin repartir nada es agrupacion
    # clasica. El sustantivo de servicio (plazo de reparto)
    # tampoco es el verbo de reparto sobre un importe.
    pos_reparto_1 = [i for i, token in enumerate(tokens)
                     if token.startswith(
                         ("repartir", "reparte", "reparten",
                          "repartiendo", "distribuir",
                          "distribuye", "distribuyen",
                          "distribuyendo", "prorrat"))]
    reparto_positivo_1 = any(
        not any(t in ("sin", "no")
                for t in tokens[max(0, i - 2):i])
        for i in pos_reparto_1)
    if pos_reparto_1 and not reparto_positivo_1:
        conceptos.difference_update(
            {"repartir", "repartir_comun"})
        if hay_6(("cuantos", "cuantas", "contar", "conteo",
                  "recuento")) and "cada" in tokens:
            conceptos.add("agrupacion_clasica")
            conceptos.add("cada_grupo")
    if ("reparto" in tokens and not reparto_positivo_1
            and hay_6(("plazo", "tiempo", "contra",
                       "objetivo", "meta"))):
        conceptos.difference_update(
            {"repartir", "repartir_comun"})

    # Contar por entidad en llano: cuantos o cuantas de algo
    # hizo o cerro cada persona o entidad es agrupacion
    # clasica, aunque el sustantivo contado (partes) encienda
    # calculo por su raiz. Con peso o parte de cada categoria
    # sigue en frecuencias y con medida de calculo, en R.
    if (hay_6(("cuantos", "cuantas", "contar", "conteo",
               "recuento"))
            and any(token == "cada" and i + 1 < len(tokens)
                    and tokens[i + 1] not in (
                        "una", "uno", "valor", "valores",
                        "categoria", "categorias", "estado",
                        "estados", "tipo", "tipos",
                        "respuesta", "respuestas",
                        "motivo", "motivos", "vez",
                        "veces", "fila", "filas")
                    for i, token in enumerate(tokens))
            and not hay_6(("palabra", "palabras"))
            and not hay_6(("media", "mediana", "promedio",
                           "percentil", "porcentaje",
                           "proporcion", "peso", "veces"))
            and not ({"traer_dato", "ultima_ficha",
                      "columna_condicion", "valor_fijo",
                      "grafico", "media_movil", "acumulado",
                      "primero_ultimo_grupo", "extremo_grupo",
                      "filas_a_columnas", "columnas_a_filas",
                      "calculo_fila", "juntar_en_celda"}
                     & conceptos)
            and not reparto_positivo_1):
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"calculo", "repartir", "repartir_comun"})

    # Primero o ultimo valor por grupo sin la palabra valor:
    # el primer o ultimo importe, precio, cantidad, nombre o
    # dato de cada grupo es medida clasica de agrupar. La
    # fila, visita o compra completa mas reciente de cada
    # grupo sigue en ultima fila de grupo.
    if (hay_6(("primer", "primero", "primera", "ultimo",
               "ultima"))
            and (cerca_5(("primer", "primero", "primera",
                          "ultimo", "ultima"),
                         ("importe", "precio", "cantidad",
                          "nombre", "telefono", "valor",
                          "dato", "saldo"), 3)
                 or (hay_6(("importe", "precio", "valor"))
                     and "cada" in tokens
                     and not hay_6(
                         ("conserva", "conservar",
                          "unicamente", "qued"))))
            and (grupo_1 or "cada" in tokens)
            and not cerca_5(("una", "un"),
                            ("fila", "linea"), 2)
            and "media_movil" not in conceptos
            and not hay_6(("caracter", "caracteres",
                           "digito", "digitos", "letra",
                           "letras", "inicial",
                           "mayuscul", "minuscul"))):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"ultima_ficha", "ultima_fila", "repetir_cierre",
             "filtro_quedarse", "filtrar", "arqueo"})
    if ("primero_ultimo_grupo" not in conceptos
            and (cerca_5(("mas",),
                         ("reciente", "recientes", "nueva",
                          "nuevo"), 1)
                 or hay_6(("ultima", "ultimo")))
            and hay_6(("visita", "compra", "ficha",
                       "revision", "fila", "pedido",
                       "registro"))
            and "cada" in tokens
            and hay_6(("conserva", "conservar", "qued",
                       "deja", "descart", "solo", "sola"))
            and not hay_6(("importe", "precio", "valor"))):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse"})

    # Valor absoluto fila a fila, calculadora de Trabajo
    # banco: quitar el signo, quedarse con el valor absoluto
    # o dejar en positivo cada fila o saldo es calculo fila a
    # fila, no filtrar. Quedarse solo con los negativos o
    # positivos, sin tocar el signo, sigue en filtrar.
    if ((hay_6(("absoluto", "absoluta"))
         or cerca_5(("quit", "quitar", "quita"),
                    ("signo",), 3)
         or (cerca_5(("positivo", "positiva"),
                     ("deja", "dejar", "dejando",
                      "quitandole", "quitando"), 4)
             and "signo" in tokens))
            and not cerca_5(("solo", "sola", "unicamente"),
                            ("negativ", "positiv"), 3)
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"filtro_quedarse", "filtrar", "quedarse",
             "proporcion_suelta", "parte_cien",
             "calculo_grupo"})
    # Porcentaje de una cantidad sobre otra de la misma fila,
    # tambien contado con supone o representa, es el mismo
    # hueco; el porcentaje del total por grupo sigue en R.
    if (hay_6(("porcentaje", "porcentual"))
            and cerca_5(("misma", "mismo", "esa", "ese"),
                        ("fila", "linea"), 2)
            and hay_6(("supone", "suponen", "representa",
                       "representan", "es", "sobre"))
            and not hay_6(("total", "veces"))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"proporcion_suelta", "parte_cien",
             "calculo_grupo", "eliminar_columna",
             "sobrante"})

    # Cambiar el tipo en llano: cantidades, importes o fechas
    # que llegan o vienen como letras, palabras o texto y no
    # se puede operar o sumar con ellas. Cambiar un texto por
    # otro sigue en buscar y reemplazar.
    if ((hay_6(("cantidad", "cantidades", "importe",
                "importes", "valor", "valores", "numero",
                "numeros", "fecha", "fechas"))
         and cerca_5(("como",),
                     ("letra", "letras", "palabra",
                      "palabras", "texto"), 2))
            or (cerca_5(("escrit", "llegan", "vienen",
                         "llega", "viene"),
                        ("letra", "letras", "palabra",
                         "palabras", "texto"), 4)
                and hay_6(("operar", "suma", "sumar",
                           "suman", "calcular",
                           "cantidad", "cantidades",
                           "importe", "importes")))):
        conceptos.add("como_texto")
        conceptos.add("a_numero")
        conceptos.difference_update(
            {"palabras", "palabras_texto", "aparece"})

    # Ver filas con errores: ensenar, mostrar o mirar las
    # apartadas por error o fallo con su motivo o razon,
    # antes de borrar nada, es verlas, no quitarlas.
    if (hay_6(("ensena", "ensenar", "ensenarme", "muestra",
               "mostrar", "mirar", "ver", "verlas"))
            and hay_6(("apartad", "error", "errores",
                       "fallo", "fallos", "rechazad"))
            and hay_6(("motivo", "motivos", "razon",
                       "causa", "fila", "filas", "linea",
                       "lineas"))):
        conceptos.add("ver_errores")
        conceptos.difference_update(
            {"quitar_errores", "quitar", "filtrar",
             "filtro_quedarse"})

    # Buscar parecidos entre dos listas: nombres o razones
    # escritas de forma distinta entre una fuente y otra,
    # proponiendo la correspondencia mas cercana y cuanto se
    # parece. Segmentar filas parecidas sin otra lista sigue
    # en clustering.
    if ((hay_6(("parec", "similar", "semejant", "cercana",
                "cercano", "correspondencia"))
         and hay_6(("lista", "listas", "fichero", "banco",
                    "otra", "otro", "entre"))
         and hay_6(("escrit", "distinta", "distinto",
                    "coincid", "denominacion",
                    "denominaciones", "razon", "razones",
                    "nombre", "nombres", "propon",
                    "propone", "proponme")))
            and not hay_6(("segment", "segmento",
                           "segmentos", "cluster"))):
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"segmentar", "segmentar_variante",
             "parecido_entre", "habitos", "grupo"})

    # Buscar en otra tabla pegando un dato: pegarle o traerle
    # a cada fila un dato buscandolo o mirandolo en otra
    # fuente, manteniendo las mismas filas o sin filas de
    # mas, absorbe el valor fijo espurio de mismas filas.
    if ("parecidos_entre_listas" not in conceptos
            and hay_6(("pega", "pegar", "pegale", "trae",
                       "traer", "anade", "anadir"))
            and (hay_6(("buscand", "mirand"))
                 or cerca_5(("manteniendo", "mismas",
                             "mismos"),
                            ("fila", "filas"), 3)
                 or cerca_5(("sin",),
                            ("duplic", "dupliqu",
                             "repetid", "mas"), 5))
            and hay_6(("agenda", "callejero", "lista",
                       "tabla", "fichero", "catalogo",
                       "otra", "otro", "buscand",
                       "mirand"))
            and "vigente" not in conceptos
            and "juntar_en_celda" not in conceptos
            and "unir_textos" not in conceptos):
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"valor_fijo", "calidad_regla",
             "calidad_aviso", "duplicado"})

    # Generar combinaciones esperadas: la parrilla, rejilla o
    # cuadricula completa de una dimension por otra para ver
    # huecos o combinaciones sin parte. Rellenar huecos de
    # una columna sigue en rellenar vacios.
    if ((hay_6(("parrilla", "rejilla", "cuadricula",
                "matriz"))
         and hay_6(("completa", "entera", "todas",
                    "todos", "hueco", "huecos",
                    "combinacion", "combinaciones",
                    "por", "cada")))
            or cerca_5(("combinacion", "combinaciones"),
                       ("esperada", "esperadas", "falta",
                        "faltan", "hueco", "huecos",
                        "sin"), 4)):
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "calculo",
             "calculo_grupo", "por_grupo",
             "agrupacion_clasica"})

    # Volcar en otra tabla: pasar o volcar el listado al
    # formato o plantilla que pide o exige otro, encajando o
    # poniendo cada campo o dato en su sitio o hueco. El
    # formato de un tipo de valor sigue en cambiar el tipo.
    if ((hay_6(("formato", "plantilla"))
         and hay_6(("pide", "exige", "exigen", "piden",
                    "encaj", "sitio", "hueco", "huecos",
                    "toca", "destino"))
         and hay_6(("campo", "campos", "dato", "datos",
                    "listado", "columna", "columnas")))
            or (hay_6(("volcar", "vuelca", "vuelco"))
                and hay_6(("plantilla", "tabla", "formato",
                           "destino", "otra", "otro")))):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "convertir",
             "como_texto", "a_numero"})

    # Aplicar un calendario: etiquetar o marcar cada jornada
    # o dia segun se trabaja o es fiesta, laborable o
    # festivo. Dos polos de etiqueta si y si no sin
    # calendario siguen en columna segun condicion, y crear
    # la tabla de calendario, en crear calendario.
    if (hay_6(("etiquet", "marca", "marcar", "clasific",
               "aplicar", "aplica"))
            and hay_6(("jornada", "jornadas", "dia",
                       "dias", "fecha", "fechas",
                       "cuadrante", "parte"))
            and hay_6(("fiesta", "festivo", "festivos",
                       "laborable", "laborables",
                       "trabaja", "trabajan",
                       "calendario"))
            and not hay_6(("crear", "crea", "generar",
                           "genera"))):
        conceptos.add("calendario")
        conceptos.difference_update(
            {"columna_condicion", "crear_calendario"})

    # Valor fijo que nace: casilla o columna nueva que se
    # inicializa, nace o empieza a cero o con un valor fijo
    # es valor fijo, pieza viva que gana a la calculadora.
    if (hay_6(("casilla", "columna", "campo"))
            and (cerca_5(("inicializ", "nazca", "nace",
                          "nacer", "empiece", "empieza",
                          "parta", "parte"),
                         ("cero", "fijo", "fija",
                          "valor"), 3)
                 or cerca_5(("nueva", "nuevo"),
                            ("cero",), 4))
            and "columna_condicion" not in conceptos):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"numerar_filas", "calculo_fila",
             "calidad_aviso", "calidad_regla", "calculo"})

    # Unir columnas fundiendo: fundir o fusionar dos campos
    # en un unico o solo campo es unir columnas. Juntar los
    # textos de cada grupo en una celda sigue en agrupar y
    # separar dos datos juntos, en dividir.
    if (hay_6(("fundir", "funde", "fusiona", "fusionar",
               "fusionan"))
            and hay_6(("campo", "campos", "columna",
                       "columnas", "texto"))
            and "juntar_en_celda" not in conceptos):
        conceptos.add("unir_textos")
        conceptos.difference_update(
            {"texto", "partir_texto", "dividir",
             "texto_con_cifras"})

    # Sacar parte de la fecha: extraer o sacar a que mes,
    # trimestre o ano pertenece cada fila, o la parte de su
    # fecha, aunque despues se agrupe por esa parte.
    if ((cerca_5(("extraer", "extrae", "sacar", "saca",
                  "obtener", "obten"),
                 ("mes", "meses", "trimestre",
                  "trimestres", "ano", "anos", "dia",
                  "dias", "semana", "semanas",
                  "fecha", "fechas"), 4)
         or (cerca_5(("que",),
                     ("mes", "trimestre", "ano"), 2)
             and hay_6(("pertenece", "pertenecen"))))
            and not hay_6(("consumo", "lectura",
                           "lecturas", "contador"))):
        if not hay_6(("dias", "dia")) or hay_6(
                ("mes", "trimestre", "ano", "pertenece",
                 "fecha", "fechas")):
            conceptos.add("parte_fecha")
            conceptos.difference_update(
                {"agrupar", "por_grupo", "cada_grupo",
                 "agrupacion_clasica", "calculo_grupo",
                 "dias_entre"})

    # Modificar valor por clave: cambiar o corregir un dato
    # buscandolo o localizandolo por su codigo, clave o
    # numero estable o fijo, no por la celda que se ve. La
    # celda concreta vista sin clave sigue en cambiar
    # valores y el proceso estable, en control de proceso.
    if (hay_6(("cambiar", "cambia", "corregir", "corrige",
               "modificar", "modifica"))
            and (cerca_5(("buscand", "localizand",
                          "buscado", "localizado"),
                         ("codigo", "clave", "numero",
                          "referencia", "identificador"),
                         5)
                 or cerca_5(("codigo", "clave"),
                            ("estable", "fijo", "fija"),
                            2))):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            {"corregir_celda", "control", "buscar"})

    # Seleccionar y renombrar: conservar o dejar unicamente
    # o solo unas columnas, rebautizandolas o llamandolas
    # con otros nombres. Quedarse solo con filas que cumplen
    # sigue en filtrar y borrar una columna, en eliminar.
    if ((hay_6(("rebautiz", "renombr", "llamandol",
                "llamarl"))
         or cerca_5(("nombres",),
                    ("siempre", "casa", "nuevos",
                     "nuevas"), 3))
            and hay_6(("unicamente", "solo", "sola",
                       "conservar", "conserva", "deja",
                       "dejar", "qued"))
            and not hay_6(("eliminar", "elimina",
                           "borrar", "borra", "quitar",
                           "quita"))
            and "unir_textos" not in conceptos):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse", "quedarse",
             "solo"})

    # Ordenar empezando por un extremo: colocar o poner las
    # filas empezando por el ultimo, el primero o el mas
    # reciente o antiguo es ordenar. Quedarse con las
    # primeras filas sigue en la suya.
    if (cerca_5(("empezando", "empieza", "empezar"),
                ("ultimo", "ultima", "primero",
                 "primera", "reciente", "antiguo",
                 "antigua", "nuevo", "nueva"), 4)
            and hay_6(("colocar", "coloca", "poner",
                       "pon", "ordenar", "ordena",
                       "encargo", "encargos",
                       "incidencia", "incidencias",
                       "fila", "filas", "listado"))
            and not cerca_5(("solo", "sola"),
                            ("primeras", "primeros"), 3)):
        conceptos.add("direccion_orden")
        conceptos.add("ordenar")
        conceptos.difference_update(
            {"ultima_ficha", "ultima_fila",
             "primero_ultimo_grupo",
             "agrupacion_clasica"})

    # Repetir pasos por cada grupo: aplicar la misma o
    # identica preparacion, limpieza o pasos a cada grupo
    # por separado. Las filas identicas repetidas siguen en
    # quitar repetidos.
    if (hay_6(("identica", "identico", "misma", "mismo",
               "igual", "iguales"))
            and hay_6(("preparacion", "limpieza", "pasos",
                       "proceso", "tratamiento",
                       "repite", "repetir", "aplicar",
                       "aplica"))
            and "cada" in tokens
            and not hay_6(("fila", "filas", "registro",
                           "registros", "ficha",
                           "fichas"))):
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno", "escala"})

    # Acumulado y media movil en llano: ir sumando lo que
    # llevamos del ejercicio o del ano, ve acumulando mes a
    # mes, y promediar el periodo movil. Prever lo que viene
    # sigue en serie temporal.
    if ((cerca_5(("ir", "ve", "voy", "vamos"),
                 ("sumando", "acumulando"), 2)
         or cerca_5(("sumando", "acumulando"),
                    ("ejercicio", "llevamos",
                     "llevan", "acumulado"), 5)
         or cerca_5(("promediar", "promedia", "media"),
                    ("movil",), 4))
            and not hay_6(("prever", "prevision",
                           "pronostic", "futuro"))):
        conceptos.add("acumulado")
        if hay_6(("movil", "promediar", "promedia",
                  "media")):
            conceptos.add("media_movil")
        conceptos.difference_update(
            {"agrupacion_clasica", "calculo_grupo",
             "calculo", "total_clasico", "por_grupo",
             "cada_grupo", "ultima_ficha",
             "ultima_fila"})

    # Frecuencias por categoria: contar cuantos van en cada
    # categoria, via o canal y el peso, la parte o la
    # proporcion de cada una es contar valores y
    # proporciones, no agrupar por entidad. Contar por
    # persona o sede sin peso sigue en agrupar de Trabajo y
    # el porcentaje del total por grupo, en agrupar con
    # calculo de R.
    if (hay_6(("contar", "cuantos", "cuantas", "recuento",
               "cuenta"))
            and hay_6(("peso", "parte", "proporcion",
                       "porcentaje"))
            and "cada" in tokens
            and hay_6(("via", "vias", "canal", "canales",
                       "estado", "estados", "tipo",
                       "tipos", "categoria",
                       "categorias", "motivo", "motivos",
                       "respuesta", "respuestas",
                       "efectivo", "tarjeta", "bizum",
                       "telefono", "web", "mostrador",
                       "entrada"))
            and not hay_6(("total", "sede", "sedes",
                           "tienda", "tiendas"))):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "por_grupo", "total_clasico", "calculo",
             "calculo_grupo"})

    # Resumir muchas columnas en componentes: condensar o
    # reducir muchas variables o indicadores en pocos ejes o
    # componentes que expliquen o recojan casi todo. Los
    # items de una encuesta en factores siguen en factorial.
    if (hay_6(("condensar", "condensa", "reducir",
               "reduce", "resumir", "resume"))
            and hay_6(("indicador", "indicadores",
                       "variable", "variables",
                       "columna", "columnas"))
            and hay_6(("eje", "ejes", "componente",
                       "componentes", "dimension",
                       "dimensiones"))):
        conceptos.add("componentes_pca")
        conceptos.difference_update(
            {"calidad", "calidad_regla", "factorial",
             "comprobar"})

    # Combinar estudios: sintetizar o combinar varios
    # estudios o ensayos en una estimacion unica o sola
    # cifra, ponderando su precision o dando mas peso a los
    # mas precisos.
    if (hay_6(("estudio", "estudios", "ensayo",
               "ensayos"))
            and hay_6(("sintetiz", "combin", "juntar",
                       "junta", "unica", "unico", "sola",
                       "solo", "ponderand", "precis"))
            and hay_6(("estimacion", "cifra", "resultado",
                       "resultados", "hallaron",
                       "hallazgo", "hallazgos"))):
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"prever", "diferencia", "futuro",
             "futuro_temporal"})

    # Mediacion: influir o afectar por medio de o a traves
    # de una tercera columna. Que la relacion dependa de
    # otra sigue en moderacion.
    if (hay_6(("influy", "influye", "afecta", "afectar",
               "efecto"))
            and (cerca_5(("por",), ("medio",), 1)
                 or cerca_5(("a",), ("traves",), 1)
                 or hay_6(("mediacion", "mediador",
                           "mediadora")))):
        conceptos.add("mediacion")
        conceptos.difference_update(
            {"causa_binario", "calculo", "calculo_grupo",
             "valor_central", "explicar", "probabilidad",
             "moderacion"})

    # Probabilidad de si: riesgo o probabilidad de abandono,
    # de baja o de marcharse segun otras columnas es
    # logistica. Cuanto tarda hasta que pasa, contando a
    # quien sigue, sigue en supervivencia.
    if ((cerca_5(("riesgo", "probabilidad"),
                 ("abandono", "abandonar", "baja",
                  "marcharse", "irse", "impago",
                  "impagar", "que"), 4)
         or cerca_5(("probabilidad",),
                    ("tiene", "tienen"), 2))
            and hay_6(("segun", "atendiendo", "consume",
                       "consumo", "antiguedad", "tiempo",
                       "cada"))
            and not hay_6(("tarda", "tardan", "cuanto",
                           "siguen", "sigue"))):
        conceptos.add("causa_binario")
        conceptos.add("probabilidad")
        conceptos.difference_update(
            {"supervivencia", "tiempo_hasta_suceso",
             "tarda_irse", "consumo", "segun_sin_grupo"})

    # Conteos en funcion de: modelar o explicar el numero de
    # sucesos, cuantas veces pasa algo o una tasa en funcion
    # de otras columnas es Poisson. Explicar una cantidad
    # continua en funcion de sigue en regresion.
    if ((cerca_5(("numero",), ("de",), 1)
         or hay_6(("cuantas", "cuantos", "conteo",
                   "conteos", "tasa", "tasas"))
         or hay_6(("poisson",)))
            and hay_6(("modelar", "modela", "explicar",
                       "explica", "predecir", "predice",
                       "funcion"))
            and cerca_5(("en",), ("funcion",), 1)
            and "causa_binario" not in conceptos):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            {"explicar", "agrupacion_clasica",
             "cada_grupo", "calculo"})

    # Curva ROC: score, puntuacion o nota de riesgo que
    # discrimina, separa o distingue, con umbral, corte o
    # donde poner el limite.
    if (hay_6(("score", "puntuacion", "nota", "roc",
               "auc"))
            and hay_6(("discrimin", "separa", "separar",
                       "distingu", "umbral", "corte",
                       "cortar", "corto", "limite"))):
        conceptos.add("curva_roc")
        conceptos.difference_update(
            {"buscar_reemplazar", "total_clasico",
             "buscar"})

    # Bosque aleatorio: el voto de muchos, cientos o
    # quinientos arboles combinados. Un arbol de reglas
    # solo sigue en arbol de decision.
    if ((hay_6(("voto", "votos", "votando", "bosque",
                "forest"))
         and hay_6(("arbol", "arboles")))
            or cerca_5(("cientos", "muchos", "muchas",
                        "quinientos", "varios", "varias"),
                       ("arbol", "arboles"), 3)):
        conceptos.add("bosque_aleatorio")
        conceptos.difference_update(
            {"arbol_reglas", "clasificar", "prever"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"hay_6", "cerca_5"}
        }
    )
