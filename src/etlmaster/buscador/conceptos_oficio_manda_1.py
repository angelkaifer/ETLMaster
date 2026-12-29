"""El oficio manda sobre la palabra suelta: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_oficio_manda_1"]


def aplicar_oficio_manda_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmadas_4 = contexto.get("afirmadas_4")
    grupo_llano_2 = contexto.get("grupo_llano_2")
    secuencia_4 = contexto.get("secuencia_4")
    cerca_9 = contexto.get("cerca_9")
    todas_negadas_3 = contexto.get("todas_negadas_3")
    afirmada_3 = contexto.get("afirmada_3")
    posiciones_3 = contexto.get("posiciones_3")
    # Primero por grupo en llano: el estado, valor, dato
    # o prioridad con el que nacio, arranco, entro o se
    # abrio cada expediente o grupo es la medida primero
    # de la agrupacion clasica de Trabajo; quedarse con
    # la ultima fila de cada grupo sigue en su pieza.
    if (afirmadas_4(("nacio", "arranco", "entro",
                     "abrirse", "abrio", "crearse",
                     "registrarse", "inicial", "inicio",
                     "primero", "primera", "primer"))
            and grupo_llano_2
            and afirmadas_4(("estado", "valor", "dato",
                             "prioridad", "comentario",
                             "situacion", "categoria",
                             "tipo"))
            and not afirmadas_4(("ultima", "ultimo",
                                 "ultimas", "ultimos",
                                 "filas", "fila"))):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"ultima_ficha", "extremo_grupo", "calculo",
             "calculo_grupo", "valor_central_grupo",
             "valor_central", "primeras_filas"})

    # Percentil en llano por grupo: por debajo de que
    # importe o valor queda el N por ciento, o tres de
    # cada cuatro, de una medida por cada grupo es el
    # percentil de agrupar con calculo de R y apaga el
    # cociente por unidad y filtrar de paso; la parte del
    # total sigue en agrupar con calculo y la proporcion
    # suelta, en frecuencias.
    if (secuencia_4("por", "debajo")
            and (secuencia_4("por", "ciento")
                 or secuencia_4("tres", "de", "cada",
                                "cuatro")
                 or afirmadas_4(("porcentaje",
                                 "percentil")))
            and grupo_llano_2):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"ratio_unidad", "ratio", "division_unidad",
             "rendimiento_unidad", "calculo_fila",
             "filtrar", "filtro_quedarse",
             "filtro_fuerte", "quedarse", "solo",
             "agrupacion_clasica", "total_clasico",
             "proporcion_suelta", "veces_peso",
             "cada_categoria", "dimension", "apilar",
             "ratio_nombre"})

    # Porcentaje de margen a la calculadora: porcentaje de
    # margen o beneficio de cada producto o plato sobre
    # o respecto a su precio es el ratio fila a fila de
    # la calculadora de Trabajo y apaga el calculo por
    # grupo de paso; porcentaje del total por grupo sigue
    # en agrupar con calculo y condicion y valor fijo
    # ganan siempre a la calculadora.
    if (afirmadas_4(("porcentaje",))
            and afirmadas_4(("margen", "beneficio",
                             "ganancia"))
            and (afirmadas_4(("cada", "precio"))
                 or cerca_9(("sobre", "respecto"),
                            ("precio",), 3))
            and not secuencia_4("del", "total")
            and not afirmadas_4(("grupo", "grupos",
                                 "sede", "sedes",
                                 "region", "canal",
                                 "tienda", "tiendas",
                                 "departamento",
                                 "departamentos"))):
        conceptos.add("calculo_fila")
        conceptos.add("ratio_unidad")
        conceptos.difference_update(
            {"calculo_grupo", "calculo",
             "valor_central_grupo", "valor_central",
             "parte_cien", "peso_total", "cada_grupo",
             "por_grupo", "segun_grupo",
             "agrupacion_clasica", "total_clasico",
             "dimension", "grupo"})

    # Casillas sin rellenar a su contrario correcto:
    # descartar, tirar, apartar o quitar filas o fichas
    # donde alguna casilla, campo o celda viene sin
    # rellenar, sin dato o en blanco es quitar filas
    # incompletas y apaga rellenar vacios; completar las
    # celdas sin dato sigue en rellenar vacios y filas
    # totalmente en blanco, en quitar filas vacias.
    if (afirmadas_4(("descarta", "descartar", "tira",
                     "tirar", "aparta", "apartar",
                     "quita", "quitar", "borra",
                     "borrar", "elimina", "eliminar"))
            and afirmadas_4(("casilla", "casillas",
                             "campo", "campos",
                             "celda", "celdas"))
            and (cerca_9(("sin",),
                         ("rellenar", "dato", "datos",
                          "relleno"), 2)
                 or afirmadas_4(("blanco", "vacia",
                                 "vacias", "vacio",
                                 "vacios", "falta",
                                 "faltan")))
            and not afirmadas_4(("rellena", "rellenar",
                                 "completa",
                                 "completar"))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "blanco",
             "filas_en_blanco", "filtrar",
             "filtro_quedarse", "filtro_fuerte",
             "quitar", "futuro", "calidad_regla",
             "comprobar"})

    # Completar celdas sin dato copiando el valor de
    # arriba, el anterior o el ultimo conocido es
    # rellenar vacios, el contrario de descartarlas.
    if (afirmadas_4(("completa", "completar", "rellena",
                     "rellenar"))
            and afirmadas_4(("celda", "celdas",
                             "casilla", "casillas",
                             "hueco", "huecos"))
            and (cerca_9(("sin",), ("dato", "datos"), 2)
                 or afirmadas_4(("blanco", "vacia",
                                 "vacias", "vacio",
                                 "vacios", "copiando",
                                 "anterior", "arriba",
                                 "ultimo", "ultima")))):
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"filas_incompletas", "filas_en_blanco",
             "filtrar", "filtro_quedarse"})

    # Numerar 1, 2, 3: asignar o poner la secuencia 1, 2,
    # 3, o numeros seguidos o correlativos, en el orden
    # en que estan o tal como vienen es numerar filas y
    # apaga ordenar; ordenar por una columna sigue en
    # ordenar y primeras filas, en tomar muestra.
    if ((secuencia_4("1", "2", "3")
            and afirmadas_4(("asigna", "asignar", "pon",
                             "poner", "numera",
                             "numerar", "enumera",
                             "enumerar", "anade",
                             "anadir")))
            or (cerca_9(("numeros", "numero"),
                        ("seguidos", "seguidas",
                         "correlativo", "correlativa",
                         "correlativos"), 2)
                and afirmadas_4(("asigna", "asignar",
                                 "pon", "poner",
                                 "cada", "vienen",
                                 "estan", "orden")))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"ordenar", "direccion_orden",
             "primeras_filas", "numero_mas",
             "superlativo", "superlativo_nombre",
             "numero", "filtro_quedarse", "filtrar",
             "solo"})

    # Intervalo de proporcion: intervalo, horquilla o
    # rango creible o de verdad de la parte, proporcion
    # o porcentaje que hace algo es intervalo de
    # proporcion y apaga agrupar con calculo de paso;
    # proporcion que encaja con lo esperado sigue en
    # binomial y parte del total por grupo, en agrupar
    # con calculo.
    if ((afirmadas_4(("intervalo", "horquilla",
                      "rango"))
            and afirmadas_4(("parte", "proporcion",
                             "porcentaje")))
            or (cerca_9(("entre",), ("valores",), 3)
                and afirmadas_4(("parte",
                                 "proporcion")))):
        conceptos.add("intervalo_proporcion")
        conceptos.difference_update(
            {"calculo", "calculo_grupo", "cada_grupo",
             "por_grupo", "segun_grupo",
             "agrupacion_clasica", "total_clasico",
             "proporcion_esperada", "proporcion_suelta",
             "veces_peso", "cada_categoria",
             "dimension", "grupo"})

    # A/B cual logra mas: cual de dos portadas, carteles,
    # versiones o disenios, la primera o la segunda,
    # logra, consigue o convierte mas altas, compras o
    # inscripciones es A/B y apaga ranking y ordenar de
    # paso; los N que mas venden sigue en ordenar y
    # comparar dos grupos que difieren, en comparar
    # grupos.
    if (afirmadas_4(("cual", "cuales"))
            and afirmadas_4(("dos",))
            and afirmadas_4(("mas",))
            and afirmadas_4(("logra", "logran",
                             "consigue", "consiguen",
                             "convierte",
                             "convierten", "altas",
                             "compras",
                             "inscripciones",
                             "conversion", "ventas"))
            and not afirmadas_4(("hipotesis",
                                 "hipotesis"))):
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
        conceptos.add("version")
        conceptos.difference_update(
            {"numero_mas", "superlativo",
             "superlativo_nombre", "numero", "ordenar",
             "direccion_orden", "primeras_filas",
             "comparar", "diferencia"})

    # Media por segmento: media, promedio, ticket medio
    # o gasto medio por segmento es agrupar con calculo
    # de R segun la tabla aunque se diga segmento, y
    # apaga segmentar de paso; descubrir segmentos de
    # parecidos sigue en clustering y las clasicas por
    # segmento, en Trabajo.
    if (afirmadas_4(("media", "medio", "mediana",
                     "promedio", "percentil",
                     "ponderada", "ponderado"))
            and afirmadas_4(("segmento", "segmentos"))
            and any(t in tokens
                    for t in ("por", "segun", "cada"))
            and not afirmadas_4(("parecidos",
                                 "parecidas",
                                 "descubre",
                                 "descubrir",
                                 "clustering"))):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"segmentar", "segmentar_variante",
             "parecido_entre", "parecido", "grupo",
             "habitos", "agrupacion_clasica",
             "total_clasico"})

    # Quitar repetidos frente a ordenar: ordenar afirmado
    # con quitar repetidos o duplicados negado es
    # ordenar y apaga repetidos, en ambos ordenes; al
    # reves, ordenar negado y quitar repetidos afirmado
    # sigue en quitar repetidos.
    ordenar_2 = afirmadas_4(
        ("ordenar", "ordena", "ordenados", "ordenadas",
         "ordenado", "ordenada"))
    repetidos_2 = ("repetidos", "repetidas", "repetido",
                   "duplicados", "duplicadas",
                   "duplicado")
    if ordenar_2 and todas_negadas_3(repetidos_2):
        conceptos.add("ordenar")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar", "aparece",
             "filtrar", "filtro_quedarse"})
    elif (todas_negadas_3(("ordenar", "ordena",
                           "ordenados", "ordenadas"))
            and afirmadas_4(repetidos_2)
            and afirmadas_4(("quitar", "quita",
                             "borrar", "borra",
                             "eliminar", "elimina"))):
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.difference_update(
            {"ordenar", "direccion_orden"})

    # Clasica frente a calculo por grupo: medida clasica
    # afirmada por grupo con medida de calculo negada por
    # el mismo grupo es agrupar clasico de Trabajo y
    # apaga el calculo por grupo; al reves, clasica
    # negada y calculo afirmado sigue en el banco R.
    clasica_1 = ("total", "suma", "sumar", "contar",
                 "cuenta", "cuantos", "cuantas")
    calculo_1 = ("media", "medio", "mediana",
                 "promedio", "percentil", "ponderada",
                 "ponderado")
    if grupo_llano_2 and afirmadas_4(clasica_1)\
            and todas_negadas_3(calculo_1):
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"calculo", "calculo_grupo",
             "valor_central_grupo", "valor_central",
             "parte_cien", "peso_total", "segmentar",
             "segmentar_variante"})
    elif grupo_llano_2 and afirmadas_4(calculo_1)\
            and todas_negadas_3(clasica_1):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "segmentar", "segmentar_variante",
             "grupo"})

    # Resumen de columna entera frente a agrupar: resumir
    # la columna entera o completa afirmado, con agrupar
    # negado o sin el, es resumir una columna y apaga
    # eliminar columnas y la agrupacion; al reves,
    # resumen de una columna negado y media por grupo
    # afirmado sigue en agrupar con calculo.
    columna_2 = [i for i, t in enumerate(tokens)
                 if t == "columna" and afirmada_3(i)]
    if (columna_2
            and afirmadas_4(("resumir", "resumen",
                             "resume", "resumido"))
            and (afirmadas_4(("entera", "completa",
                              "toda", "sola",
                              "unica"))
                 or todas_negadas_3(("agrupar",
                                     "agrupa",
                                     "agruparlos",
                                     "agruparlas")))
            and not afirmadas_4(("renombr", "nombres",
                                 "nombre", "factores",
                                 "ejes"))):
        conceptos.add("resumir_columna")
        conceptos.add("dispersion_llano")
        conceptos.difference_update(
            {"eliminar_columna", "elegir_columnas",
             "renombrar_columna", "calculo_grupo",
             "por_grupo", "cada_grupo", "segun_grupo",
             "agrupacion_clasica", "agrupar", "texto",
             "cifras", "texto_con_cifras", "grupo",
             "solo", "filtrar", "filtro_quedarse",
             "filtro_fuerte", "columna"})

    # Explicar frente a se mueven juntas: explicar una
    # medida con o a partir de otras columnas afirmado
    # con la relacion negada, tambien «no solo ver si se
    # mueven juntas», es regresion y apaga unir columnas
    # y la relacion; al reves, explicar negado y relacion
    # afirmada sigue en correlacion.
    relacion_2 = ("mueven", "mueve", "muevan", "juntas",
                  "juntos", "mano", "relacion",
                  "relacionan", "relaciona")
    explicar_2 = ("explicar", "explica", "explican",
                  "explicando")
    relacion_negada_1 = todas_negadas_3(relacion_2) or any(
        tokens[i] == "no" and i + 1 < len(tokens)
        and tokens[i + 1] in ("solo", "sola",
                              "solamente")
        and any(i + 1 < j <= i + 8
                for j in posiciones_3(relacion_2))
        for i in range(len(tokens)))
    if afirmadas_4(explicar_2) and relacion_negada_1\
            and posiciones_3(relacion_2):
        conceptos.add("explicar")
        conceptos.difference_update(
            {"relacion", "covaria_mismo_sentido",
             "sube_baja", "mas_mas", "cambio_cantidad",
             "unir", "unir_columnas", "unir_textos",
             "columna", "solo", "partir_texto"})
    elif todas_negadas_3(explicar_2)\
            and afirmadas_4(relacion_2):
        conceptos.add("relacion")
        conceptos.add("covaria_mismo_sentido")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo",
             "unir_columnas", "unir_textos"})

    # -- el oficio manda sobre la palabra
    # suelta (sustituir una palabra por otra es buscar y
    # reemplazar aunque se diga palabra, pegar un listado
    # a continuacion de otro es apilar y no unir por
    # clave, la primera cifra con su reparto esperado o
    # su manipulacion es Benford, la media ponderada por
    # grupo es agrupar con calculo de R segun la frontera
    # y no contar valores, y rellenar los huecos afirmado
    # no lo arrastra la negacion de quitar las filas a
    # limpiar espacios). --

    # Sustituir una palabra por otra: cambiar, sustituir
    # o reemplazar una palabra, termino o expresion por
    # otra cosa, o pasarla a su abreviatura o forma
    # corta, es buscar y reemplazar en Trabajo y apaga
    # contar palabras repetidas de paso; contar que
    # palabras se repiten sin sustituir nada sigue en
    # palabras repetidas, cambiar el tipo o el nombre
    # de una columna, en sus piezas.
    cambio_1 = afirmadas_4(("cambi", "sustitu", "reemplaz"))
    objeto_texto_1 = afirmadas_4(
        ("palabra", "palabras", "termino", "terminos",
         "expresion", "expresiones", "vocablo", "vocablos"))
    abreviatura_1 = (
        afirmadas_4(("abreviatura", "abreviada", "abreviado",
                     "abreviadas", "abreviados"))
        or cerca_9(("forma",), ("corta", "abreviada"), 2))
    if ((objeto_texto_1 and cambio_1 and "por" in tokens)
            or (objeto_texto_1 and abreviatura_1
                and afirmadas_4(
                    ("cambi", "sustitu", "reemplaz", "pasar",
                     "pasa", "convertir", "convierte")))
            or (cambio_1
                and any(i < j for i in cambio_1
                        for j, t in enumerate(tokens)
                        if t == "por")
                and afirmadas_4(
                    ("todas", "todos", "textos", "direcciones",
                     "nombres", "listado", "listados"))
                and not afirmadas_4(
                    ("columna", "columnas", "celda", "celdas",
                     "tipo", "formato", "fecha", "fechas",
                     "codigo", "clave", "precio", "precios",
                     "valor", "valores")))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"palabras", "palabras_texto", "aparece",
             "repetido", "como_texto", "a_numero",
             "convertir", "texto_tipo", "extremo_grupo",
             "direccion_orden", "agrupacion_clasica",
             "primero_ultimo_grupo"})

    # Pegar un listado a continuacion de otro: pegar,
    # anadir, anexar, agregar, juntar o sumar un listado,
    # tabla, fichero, hoja o parte a continuacion, detras,
    # debajo o al final de otro, o formando un unico
    # listado, es apilar y apaga unir por clave de paso;
    # pegar a cada fila los datos de su dueno por su
    # codigo sigue en unir dos tablas.
    pegar_1 = afirmadas_4(
        ("pega", "pegar", "pegando", "anad", "anex",
         "agreg", "incorpora", "incorporar", "juntar",
         "junta", "juntan", "sumar", "suma", "apil")) or (
        afirmadas_4(("debajo", "detras"))
        and afirmadas_4(("otro", "otra", "otros", "otras")))
    listado_1 = afirmadas_4(
        ("listado", "listados", "tabla", "tablas",
         "fichero", "ficheros", "archivo", "archivos",
         "hoja", "hojas", "parte", "partes", "filas",
         "exportacion", "exportaciones", "registro",
         "registros"))
    continuacion_1 = (
        secuencia_4("a", "continuacion")
        or afirmadas_4(("continuacion", "detras", "debajo"))
        or secuencia_4("al", "final")
        or cerca_9(("despues",), ("de", "del"), 2)
        or (afirmadas_4(("unico", "unica"))
            and listado_1)
        or cerca_9(("una", "un"), ("sola", "solo"), 2))
    clave_1 = afirmadas_4(
        ("codigo", "clave", "identificador", "referencia"))
    if (pegar_1 and listado_1 and continuacion_1
            and not (clave_1 and not (
                secuencia_4("a", "continuacion")
                or afirmadas_4(("detras", "debajo"))
                or secuencia_4("al", "final")))
            and not (afirmadas_4(("datos", "ficha", "fichas"))
                     and afirmadas_4(
                         ("cliente", "clientes", "dueno"))
                     and not (
                         secuencia_4("a", "continuacion")
                         or afirmadas_4(("detras", "debajo"))
                         or secuencia_4("al", "final")))):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "otra_tabla",
             "clave", "calculo", "total_clasico",
             "agrupacion_clasica", "cada_grupo", "por_grupo",
             "segun_grupo", "traer_dato", "traer_otra",
             "buscar_otra", "conciliar", "conciliar_dos"})

    # Primera cifra con su reparto: la primera cifra,
    # digito o numero, o la cifra inicial, con su
    # reparto, distribucion, frecuencia, lo esperado o
    # la manipulacion, invencion o truco es Benford en
    # el banco R y apaga la agrupacion clasica y
    # repartir de paso; quedarse con la primera cifra
    # del codigo sin reparto sigue en parte del texto.
    # La senal se mira en crudo: «sin manipulacion» o
    # «sin trucos» es justo lo que se comprueba.
    primera_cifra_1 = cerca_9(
        ("primera", "primer", "inicial"),
        ("cifra", "cifras", "digito", "digitos", "numero",
         "numeros"), 2)
    senal_benford_1 = posiciones_3(
        ("repart", "distribu", "esperad", "manipul",
         "inventad", "maquill", "trucad", "trucos", "natural",
         "frecuencia", "frecuencias", "patron", "auditori",
         "benford"))
    manipulacion_1 = posiciones_3(
        ("manipul", "inventad", "maquill", "trucad"))
    if ((primera_cifra_1 and senal_benford_1)
            or (manipulacion_1 and afirmadas_4(
                ("importe", "importes", "factura", "facturas",
                 "cifra", "cifras", "digito", "digitos",
                 "numero", "numeros", "recibo", "recibos",
                 "ticket", "tickets")))):
        conceptos.add("digitos_manipulados")
        conceptos.add("benford")
        conceptos.difference_update(
            {"agrupacion_clasica", "primero_ultimo_grupo",
             "extremo_grupo", "repartir", "repartir_comun",
             "total_clasico", "cada_grupo", "por_grupo",
             "segun_grupo", "calculo", "calculo_grupo",
             "parte_del_texto", "parte_texto", "veces_peso",
             "cada_categoria", "proporcion_suelta",
             "comprobar", "calidad", "cifras", "texto",
             "texto_con_cifras"})

    # Media ponderada por grupo: la media o el promedio
    # ponderado, pesando o segun el peso de cada cosa,
    # por cada grupo, clase o categoria es agrupar con
    # calculo de R segun la frontera y apaga contar
    # valores y proporciones de paso; el peso de cada
    # categoria sin media ponderada sigue en frecuencias
    # y la suma o el conteo por grupo, en Trabajo.
    media_1 = afirmadas_4(("media", "promedio"))
    ponderada_1 = afirmadas_4(
        ("ponderada", "ponderado", "ponderadas",
         "ponderados", "pesando", "ponderando"))
    media_ponderada_1 = any(
        abs(i - j) <= 3 for i in media_1 for j in ponderada_1)
    media_peso_1 = (
        media_1 and afirmadas_4(("peso", "pesos"))
        and cerca_9(("segun", "con"), ("peso", "pesos"), 3))
    grupo_2 = (
        grupo_llano_2
        or (afirmadas_4(
            ("clase", "clases", "grupo", "grupos", "aula",
             "aulas", "categoria", "categorias", "segmento",
             "segmentos"))
            and any(t in tokens
                    for t in ("por", "cada", "segun"))))
    if (media_ponderada_1 or media_peso_1) and grupo_2:
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.add("peso_total")
        conceptos.add("valor_central_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"veces_peso", "cada_categoria",
             "proporcion_suelta", "cien_proporcion",
             "agrupacion_clasica", "total_clasico",
             "segmentar", "segmentar_variante", "grupo"})

    # Rellenar huecos frente a quitar filas y a limpiar
    # espacios: rellenar o completar los huecos, vacios,
    # casillas o celdas afirmado, con el valor anterior,
    # de arriba o ultimo conocido, o con quitar las
    # filas negado, es rellenar vacios y la negacion no
    # enciende limpiar espacios; al reves, quitar las
    # filas con huecos afirmado con rellenar negado es
    # quitar filas incompletas. Quitar los espacios de
    # mas sin rellenar sigue en limpiar espacios y el
    # texto con huecos, en escribir texto con cifras.
    # Solo el verbo: «completamente en blanco» y «la
    # parrilla completa» no completan ningun hueco.
    rellenar_1 = [
        i for i, t in enumerate(tokens)
        if t.startswith("rellen")
        or t in ("completan", "completame", "completale")
        or (t == "completa" and any(
            u.startswith(("hueco", "casilla", "celda",
                          "vacio", "vacia"))
            for u in tokens[i + 1:i + 4]))
        or t.startswith(("completar", "completando",
                         "completado", "completada"))]
    rellenar_afirmado_1 = [
        i for i in rellenar_1 if afirmada_3(i)]
    rellenar_negado_directo_1 = bool(rellenar_1) and all(
        any(t in ("no", "sin", "ni", "nunca")
            for t in tokens[max(0, i - 3):i])
        for i in rellenar_1)
    hueco_1 = posiciones_3(
        ("hueco", "huecos", "vacio", "vacios", "vacia",
         "vacias", "casilla", "casillas", "celda", "celdas",
         "blanco", "blancos"))
    quitar_2 = ("quitar", "quita", "borrar", "borra",
                "eliminar", "elimina", "descartar",
                "descarta")
    quitar_negado_1 = todas_negadas_3(quitar_2)
    espacios_propio_1 = afirmadas_4(("espacios", "espacio"))
    if (rellenar_1 and hueco_1
            and "texto_con_cifras" not in conceptos
            and "generar_esperadas" not in conceptos
            and not espacios_propio_1
            and (rellenar_afirmado_1
                 or (quitar_negado_1
                     and not rellenar_negado_directo_1))):
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"espacios_sobrantes", "espacios",
             "filas_en_blanco", "filas_incompletas",
             "ultima_fila", "ultima_ficha", "quitar",
             "filtrar", "filtro_quedarse"})
    elif (afirmadas_4(quitar_2) and hueco_1
            and posiciones_3(("fila", "filas", "ficha",
                              "fichas"))
            and rellenar_1
            and not rellenar_afirmado_1
            and (all(not afirmada_3(i) for i in rellenar_1)
                 or rellenar_negado_directo_1)):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"espacios_sobrantes", "espacios", "rellenar",
             "rellenar_escribe", "filas_en_blanco"})

    # -- el oficio manda sobre la palabra
    # suelta y lo negado no enciende su pieza (convertir
    # una medida de una unidad a otra no es conversion
    # A/B, la direccion del giro columnas/filas contada
    # manda sobre su contrario, el mapa de relaciones
    # entre variables es red y no mapa por zona, la
    # diferencia entre grupos ajustando por una
    # covariable es ANCOVA y no agrupar clasico, la
    # prueba A/B con resultado y el si/no de las mismas
    # personas que cambia tienen destino en llano,
    # juntar los textos de cada grupo en un solo texto
    # es agrupar y no unir columnas, colocar por fecha
    # con borrar repetidas negado es ordenar, agrupar
    # sumando con el resumen de columna entera negado es
    # agrupar y no eliminar columna, y la columna
    # calculada por fila o el porcentaje aplicado a cada
    # fila con formula es la calculadora de Trabajo). --

    # Convertir unidades: convertir, pasar o expresar
    # una medida de una unidad a otra, abreviada o
    # deletreada, es convertir unidades en Trabajo y
    # apaga la conversion A/B de paso; que version
    # convierte mas visitas sin unidad de medida sigue
    # en A/B y pasar un texto a numero, en cambiar tipo.
    unidades_5 = {
        "kg", "g", "gr", "mg", "t", "km", "m", "cm",
        "mm",
        "ml", "cl", "dl", "l", "ha", "min", "h", "s",
        "kw", "kwh", "lb", "oz", "kilo", "kilos",
        "gramo", "gramos", "tonelada", "toneladas",
        "litro", "litros", "mililitro", "mililitros",
        "metro", "metros", "kilometro", "kilometros",
        "centimetro", "centimetros", "milimetro",
        "milimetros", "hora", "horas", "minuto",
        "minutos", "segundo", "segundos", "milla",
        "millas", "yarda", "yardas", "libra", "libras",
        "hectarea", "hectareas", "kilovatio",
        "kilovatios"}
    pos_unidades_1 = [
        i for i, t in enumerate(tokens)
        if t in unidades_5 and afirmada_3(i)]
    verbo_unidades_1 = afirmadas_4(
        ("convert", "convier", "pasar", "cambi",
         "expresa", "expresar", "transforma",
         "transformar")) or [
        i for i, t in enumerate(tokens)
        if t in ("pasa", "pasame", "pasalos", "pasalas")
        and afirmada_3(i)]
    patron_unidades_1 = any(
        any(tokens[k] in ("a", "en")
            for k in range(i + 1, j))
        for i in pos_unidades_1 for j in pos_unidades_1
        if 0 < j - i <= 5)
    medida_2 = afirmadas_4(
        ("peso", "pesos", "longitud", "volumen",
         "distancia", "distancias", "duracion",
         "temperatura", "superficie", "medida",
         "medidas", "unidad", "unidades"))
    if ((verbo_unidades_1
            or afirmadas_4(("necesito", "quiero", "pide",
                            "piden", "vienen", "viene")))
            and len(pos_unidades_1) >= 2
            and patron_unidades_1
            and not afirmadas_4(
                ("version", "versiones", "variante",
                 "variantes", "experimento", "prueba"))):
        conceptos.add("convertir_unidades")
        conceptos.difference_update(
            {"conversion", "senal_ab", "ab_resultado",
             "calculo_fila", "ratio_unidad", "cada",
             "peso", "total_clasico", "agrupacion_clasica"})
    elif (verbo_unidades_1 and medida_2
            and afirmadas_4(("unidad", "unidades",
                             "escala"))
            and afirmadas_4(("otra", "otro", "distinta",
                             "distinto"))):
        conceptos.add("convertir_unidades")
        conceptos.difference_update(
            {"conversion", "senal_ab", "ab_resultado",
             "calculo_fila", "ratio_unidad"})

    # Direccion del giro: las columnas de origen que
    # bajan, pasan o se despliegan a filas, o una
    # columna por categoria que pasa a una fila por
    # categoria, es columnas a filas y apaga su
    # contrario; las filas o valores que pasan a
    # columnas es filas a columnas. Una columna
    # calculada por fila sin verbo de giro no gira:
    # es la calculadora, mas abajo.
    col_1 = afirmadas_4(("columna", "columnas"))
    fila_2 = afirmadas_4(("fila", "filas"))
    verbo_giro_1 = afirmadas_4(
        ("bajar", "baja", "bajen", "pasar", "convert",
         "convier", "transform", "despleg", "despliega",
         "aplan", "girar", "gira")) or [
        i for i, t in enumerate(tokens)
        if t in ("pasa", "pasen")
        and afirmada_3(i)] or secuencia_4(
            "una", "fila", "por")
    contrario_1 = any(
        i < j and any(tokens[k] in ("a", "en")
                      for k in range(i + 1, j))
        for i in fila_2 for j in col_1 if j - i <= 4)
    if (col_1 and fila_2 and verbo_giro_1
            and min(col_1) < max(fila_2)
            and not contrario_1
            and "calculada" not in tokens
            and "calculado" not in tokens):
        conceptos.add("columnas_a_filas")
        conceptos.discard("filas_a_columnas")
    elif (fila_2 and col_1 and verbo_giro_1
            and contrario_1):
        conceptos.add("filas_a_columnas")
        conceptos.discard("columnas_a_filas")

    # Red de relaciones: el mapa, red, diagrama o
    # esquema de como se relacionan, conectan o
    # enlazan entre si las variables, columnas o
    # factores es red de relaciones y apaga el mapa
    # por zona de paso; el mapa coloreado por
    # provincia o municipio sigue en su pieza y la
    # relacion entre dos columnas, en correlacion.
    red_1 = afirmadas_4(
        ("red", "mapa", "diagrama", "esquema", "grafo"))
    relacion_3 = afirmadas_4(
        ("relacion", "relaciones", "relacionan",
         "relaciona", "conect", "enlaz", "vincul"))
    objeto_red_1 = afirmadas_4(
        ("variable", "variables", "columna", "columnas",
         "factor", "factores", "item", "items",
         "pregunta", "preguntas", "indicador",
         "indicadores"))
    if (relacion_3 and objeto_red_1
            and (red_1 or secuencia_4("entre", "si")
                 or afirmadas_4(("todas", "todos")))
            and not afirmadas_4(
                ("coloreado", "coloreada", "coropleta",
                 "geografico", "geografica"))):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"mapa", "mapa_zona", "relacion", "factorial",
             "componentes_pca", "estudios", "dimension",
             "por_grupo", "grafico", "grafico_forma"})

    # ANCOVA en llano: la diferencia o comparacion
    # entre grupos, tratamientos o metodos teniendo en
    # cuenta, ajustando, descontando, corrigiendo o
    # controlando una covariable (la edad, los anos,
    # el nivel inicial, la antiguedad) es ANCOVA y
    # apaga la agrupacion clasica de paso; los grupos
    # dentro de grupos siguen en mixtos, el efecto que
    # depende de otro factor en moderacion y explicar
    # una columna con otras en regresion.
    comparar_1 = afirmadas_4(
        ("diferencia", "diferencias", "comparar",
         "compara", "comparando", "difier"))
    grupo_3 = afirmadas_4(
        ("grupo", "grupos", "tratamiento",
         "tratamientos", "metodo", "metodos", "turno",
         "turnos", "tienda", "tiendas", "clase",
         "clases", "sede", "sedes", "centro", "centros"))
    ajuste_1 = (
        cerca_9(("teniendo",), ("cuenta",), 2)
        or afirmadas_4(
            ("ajust", "descont", "corrig", "control",
             "igualdad")))
    covariable_1 = afirmadas_4(
        ("edad", "anos", "ano", "antiguedad", "nivel",
         "inicial", "ingreso", "ingresos",
         "experiencia", "peso", "altura", "nota",
         "puntuacion", "tamano", "superficie",
         "distancia", "variable", "variables",
         "columna", "covariable"))
    mixtos_1 = (
        secuencia_4("dentro", "de")
        and afirmadas_4(
            ("aula", "aulas", "centro", "centros",
             "grupo", "grupos", "clase", "clases")))
    if (comparar_1 and grupo_3 and ajuste_1
            and covariable_1 and not mixtos_1
            and not afirmadas_4(("depend", "explicar",
                                 "explica"))):
        conceptos.add("ajustar_ancova")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "cada_grupo", "por_grupo", "grupo", "cada",
             "dimension", "calculo_grupo", "calculo",
             "antiguedad", "dias_entre", "grupos_dentro",
             "comparar", "diferencia"})

    # A/B en llano: la prueba, test o experimento A/B,
    # o dos versiones, variantes o disenos, con su
    # resultado (cual logra, consigue, gana, convierte
    # o registra mas) es comparar conversion A/B;
    # convertir una unidad en otra ya quedo en su
    # pieza y no entra aqui.
    experimento_1 = afirmadas_4(
        ("prueba", "test", "experimento", "ensayo",
         "version", "versiones", "variante",
         "variantes"))
    etiquetas_ab_1 = (
        any(tokens[i] == "a" and tokens[i + 1] == "b"
            for i in range(len(tokens) - 1))
        or ("a" in tokens and "b" in tokens
            and experimento_1))
    dos_versiones_1 = (
        afirmadas_4(("dos",))
        and afirmadas_4(
            ("version", "versiones", "variante",
             "variantes", "diseno", "disenos", "portada",
             "portadas", "pagina", "paginas", "anuncio",
             "anuncios", "correo", "correos")))
    resultado_ab_1 = afirmadas_4(
        ("logra", "logran", "consigue", "consiguen",
         "gana", "ganan", "convierte", "convierten",
         "conversion", "registr", "alta", "altas",
         "compra", "compras", "clic", "clics", "venta",
         "ventas", "suscri", "apunt", "cliente",
         "clientes", "visita", "visitas", "mejor"))
    if (((etiquetas_ab_1 and experimento_1)
            or dos_versiones_1)
            and resultado_ab_1
            and ("cual" in tokens or "mas" in tokens
                 or afirmadas_4(("gana", "ganan",
                                 "mejor")))
            and "convertir_unidades" not in conceptos):
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
        conceptos.discard("direccion_orden")

    # McNemar en llano: en las mismas personas,
    # pacientes o sujetos, la respuesta si/no que pasa
    # de un valor al otro entre dos momentos, o que
    # dejaron de hacer algo o empezaron a hacerlo, es
    # comparar proporcion antes y despues; la medicion
    # continua repetida en las mismas personas sin
    # respuesta si/no sigue en antes y despues.
    mismos_1 = afirmadas_4(
        ("mismos", "mismas", "mismo", "misma"))
    binario_1 = (
        secuencia_4("de", "si", "a", "no")
        or secuencia_4("de", "no", "a", "si")
        or secuencia_4("si", "a", "no")
        or secuencia_4("no", "a", "si")
        or any(
            tokens[i] in ("si", "no")
            and tokens[j] in ("si", "no")
            and tokens[i] != tokens[j]
            and any(t.startswith(("paso", "pasa",
                                  "cambi"))
                    for t in tokens[i + 1:j])
            for i in range(len(tokens))
            for j in range(i + 1,
                           min(len(tokens), i + 6)))
        or (afirmadas_4(("paso", "pasaron", "pasa",
                         "cambio", "cambiaron"))
            and any(
                afirmadas_4((a,)) and afirmadas_4((b,))
                for a, b in (
                    ("aprobado", "suspenso"),
                    ("aprobada", "suspensa"),
                    ("apto", "no"),
                    ("compra", "no"),
                    ("fumador", "no"))))
        or (afirmadas_4(("dejaron", "dejo", "empezaron",
                         "empezo"))
            and afirmadas_4(
                ("antes", "despues", "tras", "luego"))))
    if mismos_1 and binario_1:
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos", "comparar",
             "duda", "diferencia"})

    # Juntar textos por grupo: unir, juntar o
    # concatenar los articulos, productos, nombres o
    # textos de cada grupo, encargo o cesta en un solo
    # texto, cadena o celda es medida clasica de
    # agrupar y apaga unir columnas de paso; juntar
    # dos columnas de la misma fila en una sola sigue
    # en unir columnas.
    juntar_1 = afirmadas_4(
        ("unir", "une", "unen", "juntar", "junta",
         "juntan", "concaten", "pegar", "pega"))
    grupo_ref_1 = cerca_9(
        ("cada", "por"),
        ("grupo", "grupos", "encargo", "encargos",
         "pedido", "pedidos", "cliente", "clientes",
         "cesta", "cestas", "tienda", "tiendas",
         "proveedor", "proveedores", "alumno",
         "alumnos", "persona", "personas", "sede",
         "sedes", "centro", "centros", "categoria",
         "categorias", "familia", "familias",
         "departamento", "departamentos", "comercial",
         "comerciales", "socio", "socios", "comprador",
         "compradores", "expediente", "expedientes",
         "factura", "facturas", "receta", "recetas",
         "plato", "platos", "proyecto", "proyectos",
         "curso", "cursos", "clase", "clases", "zona",
         "zonas", "almacen", "almacenes", "ruta",
         "rutas"), 2)
    destino_texto_1 = (
        cerca_9(("solo", "sola"), ("texto", "cadena",
                                   "celda"), 2)
        or cerca_9(("un", "una"), ("texto", "cadena",
                                   "celda"), 2)
        or afirmadas_4(("cadena", "celda")))
    objeto_juntar_1 = afirmadas_4(
        ("articulo", "articulos", "producto",
         "productos", "nombre", "nombres", "texto",
         "textos", "referencia", "referencias", "valor",
         "valores", "etiqueta", "etiquetas",
         "ingrediente", "ingredientes"))
    if (juntar_1 and grupo_ref_1 and destino_texto_1
            and objeto_juntar_1):
        conceptos.add("juntar_en_celda")
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"unir_columnas", "unir_textos", "unir",
             "texto", "texto_tipo", "solo", "cada",
             "dimension", "grupo", "coste_receta",
             "por"})

    # Ordenar frente a quitar repetidos: colocar,
    # situar u ordenar las filas por un campo o con
    # direccion afirmado, con borrar o quitar las
    # repetidas negado, es ordenar y lo negado no
    # enciende su pieza; al reves, borrar las
    # repetidas afirmado con ordenar negado sigue en
    # quitar repetidos. Colocar cada dato en su
    # columna de la plantilla sigue en volcar.
    ordenar_3 = afirmadas_4(
        ("ordenar", "ordena", "ordenando", "coloca",
         "colocar", "situa", "situar", "clasifica",
         "clasificar", "poner", "poniendo")) or [
        i for i, t in enumerate(tokens)
        if t == "pon" and afirmada_3(i)]
    campo_orden_1 = (
        cerca_9(("por",),
                ("fecha", "importe", "nombre", "precio",
                 "antiguedad", "edad", "cantidad",
                 "alfabetic", "cronolog"), 2)
        or cerca_9(("menor",), ("mayor",), 3)
        or cerca_9(("mayor",), ("menor",), 3)
        or afirmadas_4(("ascendente", "descendente",
                        "cronologico", "cronologica",
                        "alfabetico", "alfabetica")))
    objeto_orden_1 = afirmadas_4(
        ("fila", "filas", "registro", "registros",
         "listado", "factura", "facturas", "pedido",
         "pedidos", "linea", "lineas")) or campo_orden_1
    repetidos_neg_1 = (
        todas_negadas_3(("repetid", "duplicad"))
        or (posiciones_3(("repetid", "duplicad"))
            and todas_negadas_3(
                ("borrar", "borra", "quitar", "quita",
                 "eliminar", "elimina"))))
    colocar_1 = afirmadas_4(
        ("coloca", "colocar", "situa", "situar",
         "clasifica", "clasificar"))
    if (ordenar_3 and campo_orden_1 and objeto_orden_1
            and (repetidos_neg_1 or colocar_1)
            and not afirmadas_4(
                ("plantilla", "mayusculas",
                 "minusculas"))):
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"repetidas_fila", "repetido",
             "repetidos_deja_uno", "quitar",
             "agrupacion_clasica", "extremo_grupo",
             "primero_ultimo_grupo", "texto_tipo",
             "por", "cada_grupo", "total_clasico"})

    # Agrupar frente a resumir la columna entera:
    # agrupar con medida clasica por grupo afirmado,
    # con resumir la columna entera negado, es agrupar
    # de Trabajo y apaga eliminar columna y el resumen
    # negado de paso; al reves, el resumen de la
    # columna entera afirmado sin agrupar sigue en
    # resumir una columna.
    agrupar_1 = afirmadas_4(
        ("agrupar", "agrupa", "agrupando", "agrupado",
         "agrupada"))
    medida_clasica_1 = afirmadas_4(
        ("sumando", "suma", "sumar", "contando",
         "cuenta", "conteo", "total", "minimo",
         "maximo", "primero", "ultimo", "distintos",
         "distintas"))
    resumen_neg_1 = (
        todas_negadas_3(("resumir", "resumen", "resuma"))
        or (posiciones_3(("resumir", "resumen"))
            and todas_negadas_3(("resumir", "resumen"))))
    if (agrupar_1 and medida_clasica_1 and resumen_neg_1
            and ("por" in tokens or "cada" in tokens)):
        conceptos.add("agrupacion_clasica")
        conceptos.add("agrupar")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.difference_update(
            {"eliminar_columna", "resumir",
             "resumir_columna", "calculo_fila", "texto",
             "dispersion_llano", "valor_central",
             "columna", "calculo", "calculo_grupo"})

    # Calculadora: la columna calculada o nueva con
    # operacion por fila, la formula aplicada a cada
    # fila y el porcentaje de recargo, descuento o IVA
    # aplicado a cada importe o precio es la
    # calculadora de Trabajo y apaga el giro
    # columnas/filas de paso; el porcentaje del total
    # o por grupo sin formula por fila sigue en
    # agrupar con calculo segun la frontera y agrupar
    # sumando por grupo sin columna calculada, en
    # agrupar de Trabajo.
    col_calc_1 = (
        cerca_9(("columna",),
                ("calculada", "calculado", "nueva",
                 "nuevo", "creada"), 3)
        or afirmadas_4(("formula", "formulas")))
    operacion_2 = afirmadas_4(
        ("suma", "sumar", "sumando", "resta", "restar",
         "multiplica", "multiplicar", "divide",
         "dividir", "porcentaje", "recargo",
         "descuento", "iva", "interes", "formula",
         "calculada", "calculado", "anade", "anadir",
         "aplica", "aplicar", "rebaja", "incremento",
         "mas", "menos"))
    por_fila_1 = (
        secuencia_4("por", "fila")
        or secuencia_4("cada", "fila")
        or secuencia_4("fila", "a", "fila")
        or cerca_9(("cada",),
                   ("importe", "precio", "producto",
                    "linea", "registro", "fila",
                    "articulo", "unidad", "saldo",
                    "factura", "pedido", "venta",
                    "compra", "cuota", "alquiler"), 2))
    porcentaje_aplicado_1 = (
        (secuencia_4("por", "ciento")
         or afirmadas_4(("porcentaje",)))
        and afirmadas_4(
            ("recargo", "descuento", "iva", "interes",
             "incremento", "rebaja"))
        and por_fila_1
        and afirmadas_4(
            ("aplica", "aplicar", "anade", "anadir",
             "rebaja", "rebajar", "suma", "sumar",
             "formula", "formulas", "columna")))
    formula_fila_1 = (
        afirmadas_4(("formula", "formulas"))
        and (por_fila_1 or afirmadas_4(("columna",)))
        and not (afirmadas_4(("total",))
                 and not por_fila_1))
    calc_negada_2 = (
        posiciones_3(("calculada", "calculado",
                      "formula", "formulas"))
        and not afirmadas_4(
            ("calculada", "calculado", "formula",
             "formulas")))
    if (not calc_negada_2
            and ((col_calc_1 and operacion_2
                  and por_fila_1)
                 or porcentaje_aplicado_1
                 or formula_fila_1)):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            {"columnas_a_filas", "filas_a_columnas",
             "total_clasico", "agrupacion_clasica",
             "por_grupo", "cada_grupo", "parte_cien",
             "calculo_grupo", "valor_central_grupo",
             "columna", "cada", "por", "numero",
             "numero_palabra", "girar"})
