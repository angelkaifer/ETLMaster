"""El oficio manda sobre la palabra suelta: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _hay_raiz

__all__ = ["aplicar_oficio_manda_3"]


def aplicar_oficio_manda_3(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    caso_pos_1 = contexto.get("caso_pos_1")
    negado_cerca_1 = contexto.get("negado_cerca_1")
    acentos_pos_1 = contexto.get("acentos_pos_1")
    posiciones_3 = contexto.get("posiciones_3")
    afirmadas_4 = contexto.get("afirmadas_4")
    cerca_9 = contexto.get("cerca_9")
    secuencia_4 = contexto.get("secuencia_4")
    tras_por = contexto.get("tras_por")
    if (caso_pos_1 and not negado_cerca_1(caso_pos_1)
            and negado_cerca_1(acentos_pos_1)):
        conceptos.add("caso_mayusculas")
        conceptos.add("caso")
        conceptos.difference_update(
            {"quitar_acentos", "quitar"})
    elif (acentos_pos_1
            and not negado_cerca_1(acentos_pos_1)
            and negado_cerca_1(caso_pos_1)):
        conceptos.add("quitar_acentos")
        conceptos.difference_update(
            {"caso_mayusculas", "caso"})
    elif (negado_cerca_1(acentos_pos_1)
            and negado_cerca_1(caso_pos_1)):
        # Los dos negados: ninguno enciende su pieza;
        # manda lo afirmado que venga despues.
        conceptos.difference_update(
            {"quitar_acentos", "caso_mayusculas",
             "caso", "quitar"})

    # Sustituir la abreviatura: cambiar, sustituir o
    # reemplazar cada aparicion, la abreviatura o la
    # sigla por su texto, palabra o nombre nuevo, con
    # contar palabras repetidas negado en cualquier
    # orden, es buscar y reemplazar y apaga agrupar
    # de paso; contar que palabras se repiten
    # afirmado sigue en el banco R y corregir una
    # casilla a mano, en cambiar valores.
    sustituir_1 = [
        i for i in posiciones_3(
            ("cambia", "cambiar", "sustitu",
             "reemplaz", "modifica", "modificar"))
        if not any(
            t in ("no", "sin", "ni", "nunca",
                  "tampoco", "jamas")
            for t in tokens[max(0, i - 2):i])]
    objeto_1 = (
        afirmadas_4(
            ("abreviatura", "abreviaturas", "sigla",
             "siglas", "aparicion", "apariciones",
             "ocurrencia", "ocurrencias"))
        or cerca_9(("cada", "todas", "toda"),
                   ("vez", "veces", "aparicion",
                    "apariciones"), 3)
        or cerca_9(("forma",), ("corta", "breve"), 2)
        or cerca_9(
            ("texto", "palabra", "nombre",
             "abreviatura", "sigla"),
            ("viejo", "vieja", "antiguo", "antigua",
             "anterior"), 3))
    texto_nuevo_1 = afirmadas_4(
        ("texto", "palabra", "palabras", "nombre",
         "nombres", "nuevo", "nueva", "actual",
         "completo", "completa", "entera", "entero"))
    if (sustituir_1 and objeto_1 and texto_nuevo_1
            and posiciones_3(("por",))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "cada_grupo", "por_grupo", "cada", "por",
             "repetido", "palabras", "palabras_texto",
             "dimension", "convertir", "nueva",
             "direccion_orden", "como_texto",
             "texto_tipo"})

    # -- el oficio manda sobre la palabra
    # suelta (columna llamada con el mismo texto en todas
    # las filas en valor fijo y no en seleccionar, ultimo
    # estado al agrupar en agrupar y no en ultima fila,
    # sumar por grupo sin resumir la columna entera en
    # agrupar y no en eliminar, cada categoria a su
    # propia columna sin bajar columnas a filas en filas
    # a columnas, limpiar espacios sin borrar filas en
    # blanco en limpiar espacios sin nombrar lo negado, y
    # columna que sume dos cantidades fila a fila en la
    # calculadora de Trabajo y no en valor fijo). --
    def negado_pegado_1(posicion, ventana=3):
        # La negacion pegada al verbo niega esa tarea; lo
        # afirmado que viene despues, tras la coma o el
        # quiero, no lleva la negacion pegada.
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_1(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_pegado_1(i, ventana)]

    # Columna con el mismo texto en todas las filas:
    # crear o anadir una columna, llamada como se llame,
    # con el mismo o igual texto, valor, palabra o
    # etiqueta, o un valor fijo o constante, en todas
    # las filas o en cada registro, es valor fijo y
    # apaga seleccionar y renombrar de paso; renombrar
    # una columna que ya existe, quedarse solo con unas
    # columnas y la columna segun condicion siguen en
    # su pieza.
    crear_2 = sin_negar_1(
        ("anad", "crea", "agreg", "incorpor", "nueva",
         "nuevo", "poner", "pon"))
    columna_4 = sin_negar_1(
        ("columna", "columnas", "campo", "campos"))
    mismo_1 = (
        cerca_9(("mismo", "misma", "igual", "iguales",
                 "constante", "fijo", "fija", "repetid"),
                ("texto", "valor", "palabra", "etiqueta",
                 "nombre"), 4)
        and afirmadas_4(
            ("mismo", "misma", "igual", "constante",
             "fijo", "fija", "repetida", "repetido")))
    todas_filas_1 = cerca_9(
        ("todas", "todos", "cada"),
        ("filas", "fila", "registros", "registro",
         "lineas", "linea", "fichas", "ficha"), 3)
    condicion_3 = (
        "columna_condicion" in conceptos
        or secuencia_4("en", "caso", "contrario")
        or any(t == "si" for t in tokens))
    if (crear_2 and columna_4 and mismo_1
            and todas_filas_1 and not condicion_3):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"renombrar_columna", "elegir_columnas",
             "columna_nueva", "calculo_fila",
             "operacion_columnas", "dimension",
             "cada_grupo", "texto_tipo", "convertir",
             "filas_a_columnas", "columnas_a_filas"})

    # Ultimo estado al agrupar: agrupar afirmado por o
    # cada dimension con la medida primero o ultimo
    # sobre un campo, estado, valor, importe o fecha es
    # agrupar de Trabajo, su medida clasica, y apaga
    # ultima fila de paso;
    # quedarse con la ultima fila o ficha de cada grupo
    # sin agrupar, o con la fila entera al agrupar,
    # sigue en su pieza, y la media o el cuartil por
    # grupo, en el banco R.
    agrupar_2 = afirmadas_4(
        ("agrupar", "agrupa", "agrupando", "agrupen",
         "agrupado", "agrupada"))
    extremo_campo_1 = cerca_9(
        ("ultimo", "ultima", "primer", "primera",
         "primero"),
        ("estado", "valor", "campo", "columna",
         "importe", "precio", "fecha", "nombre",
         "categoria", "tipo", "resultado", "situacion",
         "venta", "compra", "pedido"), 3)
    dimension_1 = cerca_9(
        ("por", "cada", "segun"),
        tras_por + ("pedido", "pedidos", "cliente",
                    "clientes", "factura", "facturas",
                    "encargo", "encargos", "alumno",
                    "alumnos", "paciente", "pacientes",
                    "trabajador", "trabajadores",
                    "maquina", "maquinas", "centro",
                    "centros", "articulo", "articulos"), 2)
    fila_entera_1 = (
        cerca_9(("ultimo", "ultima", "primer",
                 "primera", "primero"),
                ("fila", "filas", "ficha", "fichas",
                 "registro", "registros", "linea",
                 "lineas"), 2)
        or cerca_9(("fila", "ficha", "registro"),
                   ("entera", "entero", "completa",
                    "completo", "toda", "todo"), 3))
    if (agrupar_2 and extremo_campo_1 and dimension_1
            and not fila_entera_1):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("agrupar")
        if "por" in tokens:
            conceptos.add("por_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"ultima_fila", "ultima_ficha",
             "ratio_nombre", "ratio_unidad", "quedarse",
             "dimension", "cada", "por", "categoria",
             "calculo", "calculo_grupo"})

    # Sumar por grupo frente a resumir la columna
    # entera: la agrupacion clasica afirmada, sumar,
    # contar o el total por o cada dimension, con
    # resumir la columna o el campo entero, completo o
    # general negado en cualquier orden, es agrupar de
    # Trabajo y apaga eliminar columna de paso; al
    # reves, resumir la columna entera afirmado con
    # sumar o agrupar por grupo negado es resumir una
    # columna del banco R. Eliminar columnas afirmado
    # sigue en su pieza.
    resumir_pos_1 = posiciones_3(
        ("resumir", "resume", "resumas", "resumen",
         "resumiendo", "resumida", "resumido"))
    entera_3 = (
        cerca_9(("columna", "campo"),
                ("entera", "entero", "completa",
                 "completo", "toda", "todo", "general"),
                4)
        or cerca_9(("resumen", "resumir", "resume"),
                   ("general", "entera", "entero",
                    "completa", "completo"), 4))
    resumir_negado_1 = bool(entera_3) and any(
        negado_pegado_1(i) for i in resumir_pos_1)
    resumir_afirmado_1 = bool(entera_3) and any(
        not negado_pegado_1(i) for i in resumir_pos_1)
    agrupar_verbo_1 = posiciones_3(
        ("sumar", "suma", "sumando", "contar", "cuenta",
         "contando", "total", "agrupar", "agrupa",
         "agrupando"))
    agrupacion_afirmada_1 = bool(
        [i for i in agrupar_verbo_1
         if not negado_pegado_1(i)]) and dimension_1
    agrupacion_negada_1 = bool(
        [i for i in agrupar_verbo_1
         if negado_pegado_1(i)]) and dimension_1
    if resumir_negado_1 and agrupacion_afirmada_1:
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "por" in tokens:
            conceptos.add("por_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"eliminar_columna", "resumir_columna",
             "resumir", "calculo_fila", "columna",
             "dimension", "texto", "convertir",
             "columna_nueva", "operacion_columnas"})
    elif resumir_afirmado_1 and agrupacion_negada_1:
        conceptos.add("resumir_columna")
        conceptos.difference_update(
            {"eliminar_columna", "agrupacion_clasica",
             "total_clasico", "por_grupo", "cada_grupo",
             "calculo_fila", "columna_nueva",
             "operacion_columnas", "dimension",
             "agrupar"})

    # Cada categoria a su propia columna frente a bajar
    # las columnas a filas: cada categoria, estado,
    # tipo, mes o valor a su propia columna, o una
    # columna por cada uno, afirmado, con bajar, pasar
    # o convertir las columnas a filas negado en
    # cualquier orden, es filas a columnas y apaga su
    # contrario y la agrupacion de paso; al reves,
    # bajar las columnas a filas afirmado con lo otro
    # negado sigue en columnas a filas.
    categoria_pos_1 = posiciones_3(
        ("categoria", "categorias", "estado", "estados",
         "tipo", "tipos", "mes", "meses", "trimestre",
         "trimestres", "ano", "anos", "valor", "valores",
         "clase", "clases"))
    cada_categoria_1 = any(
        tokens[i] == "cada"
        and any(0 < j - i <= 2 for j in categoria_pos_1)
        for i in range(len(tokens)))
    propia_columna_1 = (
        cerca_9(("propia", "propias", "propio",
                 "propios"),
                ("columna", "columnas"), 3)
        or cerca_9(("columna", "columnas"),
                   ("por", "cada"), 3))
    forma_afirmada_1 = (
        cada_categoria_1 and propia_columna_1
        and any(not negado_pegado_1(j)
                for j in categoria_pos_1))
    forma_negada_1 = (
        cada_categoria_1 and propia_columna_1
        and bool(categoria_pos_1)
        and all(negado_pegado_1(j)
                for j in categoria_pos_1))
    contrario_pos_1 = [
        i for i in posiciones_3(
            ("bajar", "baja", "bajando", "pasar",
             "pasa", "pasando", "convertir", "convierte",
             "llevar", "lleva", "poner", "pon"))
        if any(abs(i - j) <= 5 for j in posiciones_3(
            ("fila", "filas")))
        and (posiciones_3(("columna", "columnas"))
             or any(abs(i - j) <= 4
                    for j in categoria_pos_1))]
    contrario_negado_1 = any(
        negado_pegado_1(i) for i in contrario_pos_1)
    contrario_afirmado_1 = any(
        not negado_pegado_1(i) for i in contrario_pos_1)
    if forma_afirmada_1 and contrario_negado_1:
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"columnas_a_filas", "girar",
             "agrupacion_clasica", "cada_grupo",
             "cada_categoria", "total_clasico",
             "extremo_grupo", "convertir", "categoria",
             "columna", "dimension", "calculo_fila",
             "columna_nueva", "baja", "cada", "por"})
    elif forma_negada_1 and contrario_afirmado_1:
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            {"filas_a_columnas", "agrupacion_clasica",
             "cada_grupo", "cada_categoria",
             "total_clasico", "extremo_grupo"})

    # Limpiar espacios frente a borrar filas en blanco:
    # los espacios afirmados, sobrantes o dobles, con
    # borrar, quitar o eliminar las filas, lineas o
    # renglones en blanco o vacios negado en cualquier
    # orden, es limpiar espacios y apaga filas en
    # blanco para que lo negado no se nombre; al reves,
    # borrar las filas en blanco afirmado con limpiar
    # los espacios negado sigue en quitar filas vacias,
    # y quitar las filas donde falta una casilla, en
    # incompletas.
    espacios_pos_1 = posiciones_3(
        ("espacio", "espacios"))
    espacios_afirmados_1 = bool(
        afirmadas_4(("espacio", "espacios"))
        or [i for i in espacios_pos_1
            if not negado_pegado_1(i, ventana=4)
            and any(abs(i - j) <= 4
                    for j in sin_negar_1(
                        ("limpiar", "limpia", "recortar",
                         "recorta", "quitar", "quita",
                         "eliminar", "elimina", "dejar",
                         "deja", "sobrante", "sobrantes",
                         "doble", "dobles")))])
    espacios_negados_1 = bool(espacios_pos_1) and all(
        negado_pegado_1(i, ventana=4)
        for i in espacios_pos_1)
    borrar_blanco_pos_1 = [
        i for i in posiciones_3(
            ("borrar", "borra", "borrando", "quitar",
             "quita", "quitando", "eliminar", "elimina",
             "eliminando", "suprimir", "suprime",
             "descartar", "descarta"))
        if any(abs(i - j) <= 4 for j in posiciones_3(
            ("fila", "filas", "linea", "lineas",
             "registro", "registros", "renglon",
             "renglones", "ficha", "fichas")))
        and any(abs(i - j) <= 6 for j in posiciones_3(
            ("blanco", "blanca", "blancos", "blancas",
             "vacia", "vacias", "vacio", "vacios")))]
    blanco_negado_1 = any(
        negado_pegado_1(i) for i in borrar_blanco_pos_1)
    blanco_afirmado_1 = any(
        not negado_pegado_1(i)
        for i in borrar_blanco_pos_1)
    if espacios_afirmados_1 and blanco_negado_1:
        conceptos.add("espacios")
        conceptos.add("espacios_sobrantes")
        conceptos.difference_update(
            {"filas_en_blanco", "quitar", "blanco",
             "filas_incompletas"})
    elif espacios_negados_1 and blanco_afirmado_1:
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"espacios", "espacios_sobrantes",
             "sobrante"})

    # Columna que suma dos cantidades fila a fila: crear
    # o anadir una columna que sume, reste, multiplique
    # o divida dos cantidades, fila a fila, en cada
    # fila o registro, o de cada persona, es la
    # calculadora de Trabajo, tambien sin decir formula,
    # y apaga el valor fijo y la agrupacion de paso; el
    # mismo texto en todas las filas sigue en valor
    # fijo, sumar por sede en agrupar y numerar las
    # filas en numerar.
    operacion_4 = afirmadas_4(
        ("sume", "sumar", "suma", "sumando", "reste",
         "restar", "resta", "restando", "multiplique",
         "multiplicar", "multiplica", "multiplicando",
         "divida", "dividir", "divide", "dividiendo"))
    fila_a_fila_2 = (
        secuencia_4("fila", "a", "fila")
        or secuencia_4("registro", "a", "registro")
        or secuencia_4("linea", "a", "linea")
        or cerca_9(("cada",),
                   ("fila", "filas", "registro",
                    "registros", "linea", "lineas"), 1))
    dos_cantidades_1 = any(
        tokens[j] in ("y", "e", "con", "entre", "por",
                      "del")
        for i in operacion_4
        for j in range(i + 1, min(len(tokens), i + 7)))
    cada_persona_2 = cerca_9(
        ("cada",),
        tras_por + ("empleado", "empleados",
                    "trabajador", "trabajadores",
                    "cliente", "clientes", "pedido",
                    "pedidos", "persona", "personas"), 2)
    if ((crear_2 or columna_4)
            and afirmadas_4(
                ("sume", "sumar", "suma", "sumando",
                 "contar", "cuenta", "contando", "total"))
            and not fila_a_fila_2
            and not (dos_cantidades_1 and cada_persona_2)
            and cerca_9(("por",), tras_por, 2)
            and not afirmadas_4(
                ("media", "mediana", "cuartil",
                 "percentil", "promedio"))):
        # Sumar por sede aunque se diga crear una
        # columna es agrupar: la columna resultante es
        # una por grupo, no un calculo fila a fila.
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "por" in tokens:
            conceptos.add("por_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila",
             "operacion_columnas", "nueva", "dimension",
             "valor_fijo"})
    elif ((crear_2 or columna_4) and operacion_4
            and (fila_a_fila_2
                 or (dos_cantidades_1 and cada_persona_2))
            and not condicion_3
            and not (cada_categoria_1 and columna_4
                     and not secuencia_4(
                         "fila", "a", "fila"))
            and "numerar_filas" not in conceptos):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            {"valor_fijo", "agrupacion_clasica",
             "total_clasico", "cada_grupo", "por_grupo",
             "dimension", "cada", "categoria",
             "renombrar_columna", "elegir_columnas",
             "filas_a_columnas", "columnas_a_filas"})

    # -- el oficio manda sobre la palabra
    # suelta y campo es columna y linea es fila (dias
    # entre recogida y reparto en calcular fechas y no en
    # repartir, campos de meses a lineas en columnas a
    # filas, cada tipo a su propio campo en filas a
    # columnas y no en la calculadora ni en agrupar, una
    # linea por version con desde y hasta en historico y
    # no en conversion A/B, fechas que se cruzan del
    # mismo recurso en solapes y no en unir tablas,
    # previsto frente a real con tolerancia en comparar
    # cantidades, proceso estable en control y no en
    # necesidades, vinculo distinto segun categoria en
    # moderacion, tiempo hasta irse contando a los que
    # siguen en supervivencia, grupo con frente a grupo
    # sin en comparar grupos, tanto por ciento de una
    # cantidad que es otra en cada grupo en agrupar con
    # calculo y no en frecuencias, colocar las lineas
    # por dia sin borrar repetidas en ordenar sin
    # nombrar lo negado, y pegar textos en un campo sin
    # partir en unir columnas y no en unir tablas). --
    def negado_1(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_2(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_1(i, ventana)]

    # Dias entre dos fechas: contar los dias o el tiempo
    # que pasan entre la fecha de una cosa y la de otra,
    # o desde un momento hasta otro, es calcular con
    # fechas; reparto ahi nombra la entrega, no repartir
    # un total entre sedes, que sigue en su pieza.
    dias_1 = afirmadas_4(("dia", "dias", "tiempo", "plazo"))
    pasan_1 = any(t in ("pasan", "pasaron", "transcurren",
                        "transcurre", "median", "hay")
                  for t in tokens)
    fecha_2 = afirmadas_4(
        ("fecha", "fechas", "momento", "momentos"))
    desde_hasta_1 = "desde" in tokens and "hasta" in tokens
    reparto_total_1 = cerca_9(
        ("repart", "prorrat", "distribu"),
        ("total", "importe", "importes", "gasto", "gastos",
         "coste", "costes", "beneficio", "cantidad",
         "euros", "ventas", "ingresos"), 5)
    if (dias_1
            and (("entre" in tokens and (fecha_2 or pasan_1))
                 or desde_hasta_1)
            and not reparto_total_1
            and not afirmadas_4(
                ("repartir", "reparte", "prorrat"))):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            {"repartir", "repartir_comun", "total_clasico",
             "convertir", "como_texto", "texto_tipo",
             "cada_grupo", "por_grupo"})

    # Giro con campo y linea: cada tipo, categoria,
    # estado o mes a su propio campo o columna, sumando
    # o sin medida y con bajar los campos a lineas
    # negado en cualquier orden, es filas a columnas y
    # apaga la calculadora y agrupar; al reves, pasar o
    # bajar los campos o columnas a lineas, filas o
    # renglones, una por cada mes o categoria, es
    # columnas a filas. La columna que calcula fila a
    # fila sigue en la calculadora de Trabajo.
    campo_pos_1 = posiciones_3(
        ("columna", "columnas", "campo", "campos"))
    linea_pos_1 = posiciones_3(
        ("fila", "filas", "linea", "lineas", "renglon",
         "renglones", "registro", "registros", "ficha",
         "fichas"))
    categoria_pos_2 = posiciones_3(
        ("categoria", "categorias", "estado", "estados",
         "tipo", "tipos", "mes", "meses", "trimestre",
         "trimestres", "ano", "anos", "valor", "valores",
         "clase", "clases", "canal", "canales", "grupo",
         "grupos"))
    cada_categoria_2 = any(
        tokens[i] == "cada"
        and any(0 < j - i <= 2 for j in categoria_pos_2)
        for i in range(len(tokens)))
    propia_1 = any(
        (any(k < j and tokens[k] in (
            "propia", "propias", "propio", "propios",
            "su", "sus") and j - k <= 3
            for k in range(len(tokens)))
         and any(k < j for k in categoria_pos_2))
        or (any(k < j and tokens[k] in ("un", "una")
                and j - k <= 2
                for k in range(len(tokens)))
            and any(k < j for k in categoria_pos_2))
        or (j + 2 < len(tokens) and tokens[j + 1] == "por"
            and (j + 2 in categoria_pos_2
                 or (tokens[j + 2] == "cada"
                     and j + 3 in categoria_pos_2)))
        for j in campo_pos_1)
    propia_afirmada_1 = bool(
        cada_categoria_2 and propia_1 and campo_pos_1
        and sin_negar_2(
            ("categoria", "categorias", "estado", "estados",
             "tipo", "tipos", "mes", "meses", "trimestre",
             "trimestres", "ano", "anos", "valor", "valores",
             "clase", "clases", "canal", "canales", "grupo",
             "grupos")))
    meses_nombre_1 = sum(
        1 for t in tokens
        if t in ("enero", "febrero", "marzo", "abril",
                 "mayo", "junio", "julio", "agosto",
                 "septiembre", "octubre", "noviembre",
                 "diciembre"))
    giro_pos_1 = [
        i for i in posiciones_3(
            ("bajar", "baja", "bajando", "pasar", "pasa",
             "pasando", "convertir", "convierte",
             "convirtiendo", "llevar", "lleva", "poner",
             "pon", "girar", "gira", "volcar",
             "transformar", "transforma"))
        if any(j > 0 and i < j
               and (tokens[j - 1] in ("a", "en")
                    or (j > 1 and tokens[j - 1] in (
                        "una", "un")
                        and tokens[j - 2] in ("a", "en")))
               and (any(k < j for k in campo_pos_1)
                    or meses_nombre_1 >= 2)
               and (j - i <= 4
                    or any(i < k < j and k - i <= 3
                           for k in campo_pos_1))
               for j in linea_pos_1)]
    giro_nominal_1 = bool(
        any(j > 0
            and tokens[j - 1] in ("a", "en", "una", "un",
                                  "como")
            and not negado_1(j)
            and any(k < j and not negado_1(k)
                    for k in campo_pos_1)
            for j in linea_pos_1)
        and (meses_nombre_1 >= 2
             or secuencia_4("una", "por", "cada")
             or secuencia_4("uno", "por", "cada")
             or any(j + 2 < len(tokens)
                    and tokens[j + 1] == "por"
                    and (j + 2 in categoria_pos_2
                         or tokens[j + 2] == "cada")
                    for j in linea_pos_1)
             or any(j + 3 < len(tokens)
                    and tokens[j + 1] in ("una", "uno")
                    and tokens[j + 2] == "por"
                    and j + 3 in categoria_pos_2
                    for j in linea_pos_1)))
    giro_afirmado_1 = (
        any(not negado_1(i) for i in giro_pos_1)
        or giro_nominal_1)
    destino_fila_2 = bool(
        giro_afirmado_1
        or (any(j > 0 and tokens[j - 1] in ("una", "un")
                and not negado_1(j)
                for j in linea_pos_1)
            and afirmadas_4(
                ("quiero", "querer", "debe", "deben",
                 "convertir", "pasar", "bajar"))))
    fila_a_fila_3 = (
        secuencia_4("fila", "a", "fila")
        or secuencia_4("linea", "a", "linea")
        or secuencia_4("registro", "a", "registro"))
    if (propia_afirmada_1 and not fila_a_fila_3
            and not destino_fila_2):
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"columnas_a_filas", "girar", "calculo_fila",
             "columna_nueva", "operacion_columnas",
             "agrupacion_clasica", "total_clasico",
             "cada_grupo", "cada_categoria", "extremo_grupo",
             "convertir", "como_texto", "texto_tipo",
             "categoria", "columna", "dimension", "cada",
             "por", "baja"})
    elif giro_afirmado_1 and linea_pos_1:
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            {"filas_a_columnas", "agrupacion_clasica",
             "cada_grupo", "cada_categoria", "total_clasico",
             "calculo_fila", "columna_nueva",
             "operacion_columnas", "convertir", "como_texto",
             "texto_tipo", "categoria", "columna",
             "dimension", "cada", "por", "baja",
             "extremo_grupo"})

    # Una linea por version con desde y hasta: convertir
    # o compactar las fotos, copias o versiones
    # repetidas de cada entidad en una linea o registro
    # por version o cambio con su desde y hasta, o con
    # inicio y fin, es reconstruir el historico; que
    # version convierte mas sigue en conversion A/B.
    inicio_fin_2 = (
        afirmadas_4(("inicio", "comienzo", "principio"))
        and afirmadas_4(("fin", "final")))
    una_linea_version_1 = cerca_9(
        ("fila", "filas", "linea", "lineas", "registro",
         "registros", "renglon", "renglones"),
        ("version", "versiones", "cambio", "cambios",
         "estado", "estados"), 3)
    fotos_1 = afirmadas_4(
        ("foto", "fotos", "copia", "copias",
         "instantanea", "instantaneas", "captura",
         "capturas"))
    if ((desde_hasta_1 or inicio_fin_2
            or afirmadas_4(("vigencia", "vigencias")))
            and (una_linea_version_1 or fotos_1
                 or afirmadas_4(
                     ("reconstru", "historico", "compacta",
                      "condensa")))):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"conversion", "senal_ab", "version",
             "repetidas_fila", "repetidos_deja_uno",
             "repetido", "duplicado", "cada_grupo",
             "dimension", "convertir", "como_texto",
             "texto_tipo", "cada", "por", "quitar",
             "antes_despues", "cambio_mismos"})

    # Fechas que se cruzan del mismo recurso: encontrar
    # reservas, turnos o citas del mismo furgon, sala o
    # persona cuyas fechas u horas se cruzan, solapan o
    # pisan entre si es detectar solapes; cruzar dos
    # tablas por su codigo comun sigue en unir tablas.
    cruce_1 = afirmadas_4(
        ("cruzan", "cruza", "solap", "pisan", "pisa",
         "superpon", "chocan", "choca"))
    fecha_hora_1 = afirmadas_4(
        ("fecha", "fechas", "hora", "horas", "horario",
         "horarios"))
    recurso_1 = (
        afirmadas_4(
            ("mismo", "misma", "reserva", "reservas",
             "turno", "turnos", "cita", "citas", "sala",
             "salas", "furgon", "vehiculo", "maquina",
             "recurso", "recursos"))
        or secuencia_4("entre", "si")
        or secuencia_4("entre", "ellos")
        or secuencia_4("entre", "ellas"))
    if (cruce_1 and fecha_hora_1 and recurso_1
            and not afirmadas_4(
                ("tabla", "tablas", "codigo", "clave"))):
        conceptos.add("solape")
        conceptos.add("coinciden_horario")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "otra_tabla",
             "clave", "conciliar", "conciliar_dos",
             "texto_tipo", "mismo"})

    # Previsto frente a real: comparar lo previsto,
    # esperado o presupuestado con lo real u ocurrido,
    # con la diferencia y si cuadra dentro de la
    # tolerancia, es comparar cantidades; comparar dos
    # grupos de personas sigue en comparar grupos.
    previsto_1 = afirmadas_4(
        ("previsto", "prevista", "esperado", "esperada",
         "presupuestado", "presupuestada", "presupuesto",
         "planificado", "planificada", "teorico",
         "teorica"))
    real_1 = (
        afirmadas_4(("real", "reales", "ocurrido",
                     "ocurrida", "efectivo", "efectiva"))
        or secuencia_4("de", "verdad"))
    cierre_1 = afirmadas_4(
        ("diferencia", "diferencias", "desviacion",
         "tolerancia", "margen", "cuadra", "cuadran",
         "descuadre", "comparar", "compara", "contrastar",
         "contrasta"))
    if previsto_1 and real_1 and cierre_1:
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"comparar", "diferencia", "duda", "conciliar",
             "conciliar_dos", "cada_grupo", "por_grupo",
             "segun_grupo", "agrupacion_clasica", "prever",
             "dimension", "cada", "total_clasico"})

    # Proceso estable: vigilar o comprobar si el proceso
    # o la produccion se mantiene estable, bajo control
    # o dentro de la tolerancia o los limites es control
    # de proceso; que hace falta fabricar o comprar
    # sigue en necesidades.
    proceso_2 = afirmadas_4(
        ("proceso", "procesos", "produccion", "maquina",
         "maquinas"))
    estable_2 = afirmadas_4(
        ("estable", "estabilidad", "tolerancia", "limite",
         "limites", "control"))
    if proceso_2 and estable_2:
        conceptos.add("control")
        conceptos.difference_update(
            {"necesidades", "necesidades_compra"})

    # Vinculo distinto segun categoria: si el vinculo, la
    # relacion o el efecto entre dos cantidades es
    # distinto o cambia segun el tipo, canal o grupo es
    # moderacion; la relacion a secas sigue en
    # correlacion, sumar por tipo en agrupar y el efecto
    # a traves de otra variable en mediacion.
    relacion_4 = afirmadas_4(
        ("vinculo", "relacion", "efecto", "dependencia",
         "asociacion", "influye", "influencia"))
    distinto_1 = afirmadas_4(
        ("distinto", "distinta", "diferente", "cambia",
         "cambian", "varia", "varian", "depende", "mayor",
         "menor", "fuerte", "debil"))
    segun_categoria_1 = (
        cerca_9(("segun",),
                tras_por + ("canal", "canales", "segmento",
                            "segmentos", "zona", "zonas",
                            "tienda", "tiendas"), 3)
        or (afirmadas_4(("fuerte", "debil"))
            and cerca_9(("en",),
                        ("zona", "zonas", "tienda",
                         "tiendas", "canal", "canales",
                         "tipo", "tipos", "categoria",
                         "categorias"), 2)))
    mediacion_1 = (
        afirmadas_4(("traves", "intermedia", "intermedio"))
        or secuencia_4("a", "traves"))
    if (relacion_4 and distinto_1 and segun_categoria_1
            and not mediacion_1):
        conceptos.add("moderacion")
        conceptos.difference_update(
            {"relacion", "agrupacion_clasica", "segun_grupo",
             "segun_sin_grupo", "segun", "cada_grupo",
             "total_clasico", "categoria", "dimension",
             "diferencia", "comprobar", "texto_tipo",
             "como_texto", "explicar", "cada", "por"})

    # Tiempo hasta irse: estimar el tiempo hasta que un
    # cliente se va, abandona o se da de baja, o una
    # maquina falla, contando a los que siguen o
    # continuan, es supervivencia; los dias entre dos
    # fechas siguen en calcular con fechas.
    suceso_2 = (
        afirmadas_4(
            ("abandona", "abandonan", "abandono", "falla",
             "fallan", "averia", "averias", "muere",
             "mueren", "cancela", "cancelan", "irse"))
        or secuencia_4("se", "va")
        or secuencia_4("se", "van")
        or secuencia_4("se", "vaya")
        or secuencia_4("deja", "de")
        or secuencia_4("dejan", "de")
        or secuencia_4("de", "baja")
        or secuencia_4("se", "marcha")
        or secuencia_4("se", "marchan"))
    siguen_1 = afirmadas_4(
        ("siguen", "sigue", "continuan", "continua",
         "todavia", "funcionando", "funciona"))
    tiempo_hasta_1 = (
        afirmadas_4(("tiempo", "tarda", "tardan", "tardar"))
        or "hasta" in tokens)
    if (suceso_2 and (tiempo_hasta_1 or siguen_1)
            and (siguen_1 or tiempo_hasta_1)
            and not afirmadas_4(
                ("vacaciones", "riesgo", "probabilidad"))):
        conceptos.add("supervivencia")
        conceptos.add("tiempo_hasta_suceso")
        conceptos.add("tarda_irse")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion", "prever",
             "racha", "dimension", "cada_grupo",
             "total_clasico", "antiguedad", "tarda"})

    # Grupo con frente a grupo sin: contrastar o
    # comparar la medida del grupo con algo frente al
    # grupo sin ello, o los clientes con descuento
    # frente a los sin descuento, es comparar grupos;
    # que version convierte mas sigue en conversion A/B
    # y antes y despues en los mismos, en su pieza.
    contraste_1 = afirmadas_4(
        ("contrastar", "contrasta", "comparar", "compara",
         "comparando", "enfrentar", "enfrenta"))
    con_sin_1 = (
        "con" in tokens and "sin" in tokens
        and afirmadas_4(("frente", "contra", "versus")))
    colectivo_2 = afirmadas_4(
        ("grupo", "grupos", "cliente", "clientes",
         "usuario", "usuarios", "persona", "personas",
         "tienda", "tiendas", "socio", "socios",
         "paciente", "pacientes", "alumno", "alumnos"))
    if (contraste_1 and con_sin_1 and colectivo_2
            and not (previsto_1 and real_1)
            and not afirmadas_4(
                ("conversion", "convierte", "version",
                 "pagina"))
            and not ("antes" in tokens
                     and "despues" in tokens)):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.add("grupo")
        conceptos.difference_update(
            {"total_clasico", "nueva", "dimension",
             "agrupacion_clasica", "cada_grupo", "por_grupo",
             "segun_grupo", "convertir", "como_texto",
             "texto_tipo"})

    # Tanto por ciento de una cantidad que es otra en
    # cada grupo: que tanto por ciento del precio es el
    # coste en cada familia, o que porcentaje de las
    # ventas es beneficio en cada sede, es agrupar con
    # calculo del banco R; que porcentaje de cada
    # categoria aparece sigue en frecuencias y el
    # porcentaje fila a fila en la calculadora.
    pct_pos_1 = [
        i for i, t in enumerate(tokens)
        if t in ("porcentaje", "porcentajes", "ciento")]
    es_pos_1 = [
        i for i, t in enumerate(tokens)
        if t in ("es", "representa", "supone", "equivale")
        and any(j < i for j in pct_pos_1)]
    cada_dimension_1 = [
        j for j in range(len(tokens))
        if tokens[j] in ("cada", "por")
        and any(i < j for i in es_pos_1)
        and j + 1 < len(tokens)
        and tokens[j + 1] not in (
            "fila", "filas", "linea", "lineas", "registro",
            "registros", "campo", "campos", "columna",
            "columnas", "ciento")
        and _hay_raiz(tokens[j + 1:j + 3], tras_por)]
    medida_3 = any(
        len(tokens[k]) >= 4
        and tokens[k] not in ("cada", "familia", "sede")
        for i in es_pos_1
        for j in cada_dimension_1
        for k in range(i + 1, j))
    es_de_cada_1 = secuencia_4("es", "de", "cada")
    if (pct_pos_1 and es_pos_1 and cada_dimension_1
            and medida_3 and not es_de_cada_1
            and not fila_a_fila_3):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"cien_proporcion", "cada_categoria",
             "proporcion_suelta", "proporcion", "numero",
             "numero_palabra", "ratio_nombre",
             "ratio_unidad", "cada", "por", "dimension",
             "categoria", "total_clasico"})

    # Colocar las lineas por un criterio: colocar, poner
    # u ordenar las lineas, filas o pedidos por dia,
    # fecha o nombre afirmado, con borrar las repetidas
    # negado en cualquier orden, es ordenar y apaga
    # repetidos para que lo negado no se nombre; borrar
    # las repetidas afirmado sigue en quitar repetidos
    # y sumar por dia en agrupar.
    colocar_2 = sin_negar_2(
        ("colocar", "coloca", "colocando", "poner", "pon",
         "poniendo", "situar", "situa", "ordenar",
         "ordena", "ordenando"))
    objeto_2 = afirmadas_4(
        ("linea", "lineas", "fila", "filas", "registro",
         "registros", "ficha", "fichas", "renglon",
         "renglones", "pedido", "pedidos", "cliente",
         "clientes", "factura", "facturas", "articulo",
         "articulos"))
    por_criterio_1 = cerca_9(
        ("por",),
        ("dia", "fecha", "nombre", "importe", "precio",
         "ciudad", "provincia", "cliente", "apellido",
         "apellidos", "edad", "mes", "ano", "cantidad",
         "peso", "alfabetico"), 2)
    borrar_repetidas_1 = bool(
        sin_negar_2(("borrar", "borra", "quitar", "quita",
                     "eliminar", "elimina"))
        and sin_negar_2(("repetida", "repetidas",
                         "repetido", "repetidos",
                         "duplicada", "duplicadas"), 4))
    sumar_por_1 = bool(
        afirmadas_4(("sumar", "suma", "sumando", "total",
                     "contar", "cuenta"))
        and por_criterio_1)
    if (colocar_2 and objeto_2 and por_criterio_1
            and not borrar_repetidas_1 and not sumar_por_1):
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar", "por",
             "cada_grupo", "por_grupo", "agrupacion_clasica",
             "total_clasico", "dimension", "cada"})

    # Pegar textos en un campo: pegar, juntar o unir dos
    # textos o campos, nombre y apellidos o calle y
    # numero, en un campo o columna afirmado, con partir
    # o separar campos negado en cualquier orden, es
    # unir columnas y apaga unir tablas y partir texto;
    # partir un campo en dos afirmado sigue en su pieza
    # y unir dos tablas por codigo en unir tablas.
    pegar_2 = sin_negar_2(
        ("pegar", "pega", "pegando", "juntar", "junta",
         "juntando", "unir", "une", "uniendo", "combinar",
         "combina"))
    destino_campo_1 = cerca_9(
        ("en",), ("campo", "campos", "columna", "columnas",
                  "texto"), 3)
    dos_textos_1 = (
        "y" in tokens
        or afirmadas_4(("campos", "columnas", "textos")))
    partir_afirmado_1 = bool(
        sin_negar_2(("partir", "parte", "separar", "separa",
                     "dividir", "divide"))
        and afirmadas_4(("campo", "campos", "columna",
                         "columnas", "texto", "dos")))
    if (pegar_2 and destino_campo_1 and dos_textos_1
            and not partir_afirmado_1
            and not afirmadas_4(
                ("tabla", "tablas", "archivo", "fichero"))):
        conceptos.add("unir_textos")
        conceptos.add("unir_columnas")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "otra_tabla",
             "clave", "nombre", "columna", "partir_texto",
             "separar", "categoria", "dimension"})

    # -- el oficio manda sobre la palabra
    # suelta (renglones en blanco que se retiran en quitar
    # filas vacias, fichas a las que les falte un campo en
    # quitar incompletas y no en comprobar calidad,
    # emparejar con la mas parecida de otra lista en buscar
    # parecidos y no en agrupar, apilar partes uno debajo
    # de otro, volcar en la plantilla final cada dato en
    # su campo en mapear y no en agrupar, dias entre la
    # fecha de entrada y la de salida en calcular fechas y
    # no en antes y despues, borrar el campo sin tocar
    # lineas en eliminar columnas, lo presupuestado frente
    # a lo gastado con tolerancia en comparar cantidades,
    # vinculo distinto segun tipo en moderacion y no en
    # red de relaciones, mediciones contra el valor patron
    # en comparar contra una referencia, estado final al
    # agrupar por clave en agrupar y no en filtrar, y
    # sustituir la abreviatura por la palabra completa sin
    # contar palabras en buscar y reemplazar y no en
    # rellenar vacios). --
    def negado_2(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_3(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_2(i, ventana)]

    quitar_3 = sin_negar_3(
        ("retir", "quit", "elimin", "borr", "descart",
         "saca"))
    fila_3 = posiciones_3(
        ("renglon", "linea", "fila", "registro", "ficha"))

    # Renglones en blanco que se retiran: retirar, quitar
    # o borrar los renglones, lineas, filas o registros en
    # blanco o vacios, intercalados o sueltos, es quitar
    # filas vacias; limpiar los espacios de los nombres,
    # tambien con borrar lineas en blanco negado, sigue en
    # limpiar espacios y completar huecos en rellenar.
    blanca_1 = cerca_9(
        ("renglon", "linea", "fila", "registro", "ficha"),
        ("blanco", "blanca", "vacia", "vacio"), 3)
    limpiar_espacios_1 = bool(
        afirmadas_4(("limpiar", "limpia", "limpiando"))
        and afirmadas_4(("espacio", "hueco")))
    todas_celdas_1 = cerca_9(
        ("toda", "todas", "todo", "todos"),
        ("celda", "casilla", "campo"), 3)
    fila_afirmada_1 = any(
        not negado_2(i, 4) for i in fila_3)
    if (quitar_3 and fila_afirmada_1 and blanca_1
            and not limpiar_espacios_1
            and (not afirmadas_4(("celda", "casilla"))
                 or todas_celdas_1)):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"blanco", "espacios", "espacios_sobrantes",
             "rellenar", "rellenar_escribe",
             "filas_incompletas", "quitar",
             "eliminar_columna", "columna"})

    # Fichas a las que les falte un campo: eliminar,
    # quitar o descartar las fichas, filas, lineas o
    # registros a los que les falte un dato o que vengan
    # sin el en los campos senalados, o con celdas vacias,
    # es quitar filas incompletas; aplicar reglas de
    # campos obligatorios sin eliminar sigue en comprobar
    # calidad y completar los huecos en rellenar vacios.
    falta_3 = (
        cerca_9(("falte", "falta", "faltan", "ausente"),
                ("correo", "campo", "dato", "telefono",
                 "municipio", "nombre", "direccion",
                 "fecha", "importe", "valor"), 4)
        or cerca_9(("campo", "celda", "casilla"),
                   ("senalado", "marcado", "obligatorio",
                    "vacia", "vacio"), 3)
        or afirmadas_4(("incompleta", "incompleto")))
    completar_2 = afirmadas_4(
        ("completar", "completa", "rellenar", "rellena"))
    if (quitar_3 and fila_3 and falta_3
            and not todas_celdas_1
            and not (completar_2
                     and afirmadas_4(("hueco", "vacio")))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"calidad_aviso", "calidad_regla", "calidad",
             "comprobar", "falta", "blanco",
             "filas_en_blanco", "rellenar",
             "rellenar_escribe", "quitar", "columna"})

    # Emparejar con la mas parecida de otra lista:
    # emparejar o casar cada texto escrito a mano con el
    # mas parecido del callejero, catalogo u otra lista,
    # diciendo el parecido o la similitud en porcentaje o
    # sin el, es buscar parecidos; que tanto por ciento de
    # una cantidad es otra en cada grupo sigue en agrupar
    # con calculo y segmentar parecidos en segmentar.
    parecido_1 = afirmadas_4(
        ("parecid", "similitud", "semejanza"))
    emparejar_1 = afirmadas_4(
        ("emparej", "casando", "casar"))
    otra_lista_1 = afirmadas_4(
        ("callejero", "catalogo", "lista", "tabla",
         "padron", "directorio"))
    mas_parecido_1 = cerca_9(
        ("mas",), ("parecid", "similitud"), 2)
    if (parecido_1
            and (emparejar_1 or mas_parecido_1
                 or otra_lista_1)
            and not afirmadas_4(
                ("segment", "cluster"))):
        conceptos.add("parecidos_entre_listas")
        conceptos.add("parecido")
        conceptos.difference_update(
            {"parte_cien", "calculo", "calculo_grupo",
             "proporcion", "proporcion_suelta",
             "conciliar", "conciliar_dos", "cada",
             "cada_grupo", "agrupacion_clasica",
             "total_clasico", "segmentar",
             "segmentar_variante", "parecido_entre"})

    # Apilar partes uno debajo de otro: apilar o poner
    # uno debajo de otro los partes, archivos, tablas o
    # listados de varias semanas, meses o tandas es
    # apilar, y la segunda de la serie no es segun grupo;
    # sumar por semana sigue en agrupar y cruzar
    # categorias en tabla cruzada.
    debajo_1 = [
        i for i, t in enumerate(tokens)
        if t == "debajo" and not negado_2(i, 4)
        and any(tokens[j] in ("uno", "una")
                for j in range(max(0, i - 2), i))
        and any(tokens[j] in ("otro", "otra")
                for j in range(i + 1,
                               min(len(tokens), i + 4)))]
    apilar_2 = (
        sin_negar_3(("apil",))
        or (debajo_1 and afirmadas_4(
            ("parte", "archivo", "tabla", "listado",
             "semana", "mes", "tanda", "hoja"))))
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"negado_2", "sin_negar_3", "quitar_3", "apilar_2"}
        }
    )
