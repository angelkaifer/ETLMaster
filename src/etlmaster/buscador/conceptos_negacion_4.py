"""La negación aterriza en lo afirmado: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _LEXICO_INTENCION

__all__ = ["aplicar_negacion_4"]


def aplicar_negacion_4(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    negadas_1 = contexto.get("negadas_1")
    posiciones_3 = contexto.get("posiciones_3")
    hay_10 = contexto.get("hay_10")
    cerca_9 = contexto.get("cerca_9")
    secuencia_4 = contexto.get("secuencia_4")
    valor_fijo_explicito_1 = contexto.get("valor_fijo_explicito_1")
    # -- la negacion apaga el sintagma con
    # calificador aunque el generico vuelva afirmado
    # (grafico de diagnostico frente a barras, codigo
    # Python frente a codigo R, ratio negado frente a lo
    # afirmado), la preparacion en llano nace en su oficio
    # (sin pareja, volcar en plantilla, columna constante,
    # parte del texto, distintos por grupo), el destino
    # equivocado se corrige por oficio (cambiar el tipo,
    # unir aunque multiplique, unir columnas, dividir lo
    # que viene junto, jerarquia) y los solapes de forma y
    # de R se resuelven sin mover la frontera (filas a
    # columnas frente a la calculadora, frecuencias frente a
    # agrupar con calculo, moderacion frente a regresion,
    # cociente de cada fila a la calculadora de Trabajo). --
    def negada_pos_1(posicion):
        return posicion in negadas_1 or (
            posicion + 2 >= len(tokens)
            and posicion + 1 < len(tokens)
            and tokens[posicion + 1] == "no")

    def afirmada_2(raices):
        return any(not negada_pos_1(i)
                   for i in posiciones_3(raices))

    def todas_negadas_1(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            negada_pos_1(i) for i in posiciones)

    # Grafico de diagnostico frente a grafico de
    # presentacion: el calificador negado se apaga aunque
    # grafico o dibujo vuelvan afirmados para el otro, y
    # al reves. Los residuos son complemento del
    # diagnostico negado, no una tarea afirmada aparte.
    diagnostico_1 = ("diagnostico", "diagnostica",
                     "diagnosticar")
    presentacion_1 = ("barras", "barra", "presentar",
                      "presentacion")
    if (todas_negadas_1(diagnostico_1)
            or todas_negadas_1(("residuos", "residuo")))\
            and afirmada_2(presentacion_1 + (
                "grafico", "graficos", "dibujo", "dibujar")):
        conceptos.add("grafico")
        if afirmada_2(presentacion_1):
            conceptos.add("grafico_forma")
        conceptos.discard("grafico_diagnostico")
    elif afirmada_2(diagnostico_1) and\
            todas_negadas_1(presentacion_1):
        conceptos.add("grafico_diagnostico")
        conceptos.difference_update(
            {"grafico", "grafico_forma"})
    elif todas_negadas_1(diagnostico_1):
        conceptos.discard("grafico_diagnostico")

    # Codigo propio en un lenguaje frente al otro: el
    # lenguaje negado se apaga y el afirmado manda, en
    # cualquier orden y tambien con el no detras.
    python_pos_1 = posiciones_3(("python",))
    r_pos_1 = [i for i, token in enumerate(tokens)
               if token == "r"]
    python_negado_1 = bool(python_pos_1) and all(
        negada_pos_1(i) for i in python_pos_1)
    r_negado_1 = bool(r_pos_1) and all(
        negada_pos_1(i) for i in r_pos_1)
    python_afirmado_1 = any(
        not negada_pos_1(i) for i in python_pos_1)
    r_afirmado_1 = any(
        not negada_pos_1(i) for i in r_pos_1)
    if python_negado_1 and r_afirmado_1:
        conceptos.add("codigo_r")
        conceptos.discard("codigo_python")
    elif r_negado_1 and python_afirmado_1:
        conceptos.add("codigo_python")
        conceptos.discard("codigo_r")
    elif python_negado_1:
        conceptos.discard("codigo_python")
    elif r_negado_1 and python_pos_1:
        conceptos.discard("codigo_r")

    # Ratio negado frente a lo afirmado: negar el ratio o
    # el cociente apaga la calculadora y lo afirmado en
    # contraste aterriza en su pieza.
    if todas_negadas_1(("ratio", "cociente")):
        conceptos.difference_update(
            {"ratio", "ratio_unidad", "division_unidad"})

    # Cociente de cada fila: una columna con el cociente
    # o el ratio aplicado en cada fila o registro es la
    # calculadora, calculadora de Trabajo, y absorbe redondear
    # y partir texto de paso. La condicion y el valor
    # fijo afirmados ganan siempre a la calculadora.
    if (afirmada_2(("cociente", "ratio"))
            and (hay_10(("columna",))
                 or cerca_9(("cada",),
                            ("fila", "filas", "registro",
                             "registros", "linea",
                             "lineas"), 2)
                 or secuencia_4("fila", "a", "fila"))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and not valor_fijo_explicito_1
            and not secuencia_4("en", "caso", "contrario")):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.add("ratio")
        conceptos.difference_update(
            {"redondear", "partir_texto", "dividir",
             "parte_texto", "parte_del_texto", "calculo",
             "calculo_grupo", "valor_central",
             "valor_central_grupo", "resumir_columna",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo", "grafico", "grafico_forma"})

    # Filas sin pareja: ausente, no figura o no aparece
    # en el registro, la lista o la tabla de otra cosa es
    # quedarse con las filas sin pareja, no filtrar ni
    # agrupar el total de paso.
    ausente_1 = (
        hay_10(("ausente", "ausentes", "ausencia"))
        or cerca_9(("no",),
                   ("figuran", "figura", "aparecen",
                    "aparece", "estan", "salen", "constan",
                    "consta"), 3)
        or cerca_9(("sin",),
                   ("pareja", "correspondencia"), 2))
    if (ausente_1
            and cerca_9(("ausente", "ausentes", "ausencia",
                         "figuran", "figura", "aparecen",
                         "aparece", "estan", "salen",
                         "constan", "consta", "pareja",
                         "correspondencia"),
                        ("registro", "registros", "lista",
                         "listado", "tabla", "archivo",
                         "padron", "fichero"), 5)
            and not hay_10(("combinaciones", "esperadas",
                           "deberia", "deberian"))):
        conceptos.add("sin_pareja_llano")
        conceptos.add("pareja")
        conceptos.difference_update(
            {"total_clasico", "agrupacion_clasica",
             "cada_grupo", "por_grupo", "falta_cobrar"})

    # Volcar en otra tabla: trasladar, volcar o pasar
    # filas o datos a una plantilla o formato poniendo
    # cada dato en su casilla o campo es volcar, no
    # apilar ni unir. Escribir un texto con huecos sigue
    # en texto con cifras.
    if (hay_10(("plantilla", "formato"))
            and hay_10(("traslad", "vuelc", "volcar",
                       "pasa", "pasar", "pasame",
                       "mueve", "meter", "mete",
                       "encaj", "poniendo"))
            and hay_10(("casilla", "casillas", "campo",
                       "campos", "correspondiente",
                       "corresponde", "encaj", "dato",
                       "datos", "fila", "filas",
                       "linea", "lineas"))
            and not (hay_10(("huecos",))
                     and hay_10(("redact", "escrib",
                                "frase")))):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"apilar", "unir", "unir_tablas_llano",
             "columnas_a_filas", "girar"})

    # Columna constante: una columna constante o fija,
    # con el mismo valor repetido, es valor fijo y
    # absorbe agrupar y la calculadora de paso.
    if (cerca_9(("columna", "columnas"),
                ("constante", "constantes", "fijo",
                 "fija"), 3)
            and afirmada_2(("constante", "constantes",
                            "fijo", "fija"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"total_clasico", "agrupacion_clasica",
             "cada_grupo", "por_grupo", "calculo_fila",
             "columna_nueva", "operacion_columnas"})

    # Parte del texto: recortar o quedarse con las
    # letras, caracteres o digitos iniciales o finales
    # es quedarse con una parte del texto. El primer
    # digito de Benford no es recortar nada.
    if (hay_10(("letra", "letras", "caracter",
               "caracteres", "digito", "digitos"))
            and hay_10(("inicial", "iniciales", "primera",
                       "primeras", "primeros", "ultima",
                       "ultimas", "ultimos", "final",
                       "finales", "principio"))
            and hay_10(("recort", "qued", "extra", "sac",
                       "conserv", "deja", "solo",
                       "unicamente"))
            and not hay_10(("grande", "grandes",
                           "mayuscul", "minuscul"))):
        conceptos.add("parte_del_texto")
        conceptos.add("parte_texto")
        conceptos.difference_update(
            {"clave", "unir", "unir_tablas_llano",
             "espacios", "espacios_sobrantes",
             "partir_texto", "dividir"})

    # Distintos por grupo: unicos o distintos en cada o
    # por grupo es contar distintos, medida clasica de
    # Trabajo segun la tabla. Valores distintos de una
    # columna y grupos que difieren son otra cosa.
    if (hay_10(("unico", "unicos", "unica", "unicas",
               "distinto", "distintos", "distinta",
               "distintas", "diferente", "diferentes"))
            and cerca_9(("cada", "por"),
                        _LEXICO_INTENCION["dimension"], 3)
            and not hay_10(("columna", "columnas",
                           "valores", "difier", "difer",
                           "compar"))):
        conceptos.add("agrupacion_clasica")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"diferencia", "calculo", "calculo_grupo"})

    # Cambiar el tipo: lo que viene como texto y se
    # convierte o pasa a cifras, numeros o fechas es
    # cambiar el tipo, no escribir texto con huecos.
    if (cerca_9(("como",), ("texto",), 2)
            and hay_10(("convert", "conviert", "pasa",
                       "pasar", "pasalos", "trat",
                       "oper", "cambi"))
            and hay_10(("cifra", "cifras", "numero",
                       "numeros", "fecha", "fechas",
                       "numerico", "numerica"))):
        conceptos.add("como_texto")
        conceptos.add("a_numero")
        conceptos.difference_update(
            {"texto_con_cifras", "texto", "cifras",
             "redactar"})

    # Unir dos tablas aunque multiplique: completar con
    # la ficha o los datos de otra tabla por el codigo o
    # la clave es unir, aunque salgan filas repetidas o
    # se dupliquen; la consecuencia aceptada no es la
    # tarea de quitar repetidos.
    completar_1 = (
        hay_10(("complet", "junta", "juntar", "une",
               "unir", "cruza", "cruzar"))
        and hay_10(("ficha", "datos", "tabla", "registro",
                   "cliente", "clientes", "proveedor",
                   "proveedores"))
        and cerca_9(("por",),
                    ("codigo", "clave", "comun",
                     "compartido", "compartida",
                     "identificador"), 3))
    aunque_repet_1 = (
        hay_10(("aunque",))
        and hay_10(("repet", "duplic", "multiplic")))
    if completar_1 or (
            "unir_tablas_llano" in conceptos
            and aunque_repet_1):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.add("clave")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno",
             "duplicado", "repetido"})

    # Unir columnas: fusionar, pegar o juntar nombre y
    # apellidos, o dos textos con espacio o separador
    # entre ellos, es unir columnas; el separador no es
    # un espacio sobrante ni un hueco que rellenar.
    # Juntar textos por grupo en una celda sigue en
    # agrupar.
    verbos_unir_1 = {
        "fusiona", "fusionar", "pega", "pegar", "pegame",
        "junta", "juntar", "juntame", "une", "unir",
        "uneme", "combina", "combinar"}
    if (verbos_unir_1 & set(tokens)
            and hay_10(("apellidos", "apellido"))
            and not ({"separa", "separar", "divide",
                      "dividir", "parte", "partir"}
                     & set(tokens))
            and not hay_10(("tabla", "tablas", "estudio",
                           "estudios", "grupo",
                           "grupos", "celda"))):
        conceptos.add("unir_textos")
        conceptos.add("unir_columnas")
        conceptos.difference_update(
            {"espacios", "espacios_sobrantes",
             "rellenar", "blanco", "filas_en_blanco",
             "filas_incompletas", "partir_texto"})

    # Dividir una columna: separar o dividir lo que
    # viene junto o pegado en columnas distintas o en
    # dos columnas es dividir, no unir. Las columnas
    # que se convierten en filas siguen en su pieza.
    verbos_dividir_1 = {
        "separa", "separame", "separar", "divide",
        "dividir", "parte", "partir", "trocea",
        "trocear"}
    if (verbos_dividir_1 & set(tokens)
            and hay_10(("columna", "columnas"))
            and hay_10(("distinta", "distintas", "dos",
                       "separada", "separadas", "junto",
                       "juntos", "pegado", "pegados",
                       "viene", "vienen"))
            and "columnas_a_filas" not in conceptos
            and not secuencia_4("una", "fila")):
        conceptos.add("partir_texto")
        conceptos.add("dividir")
        conceptos.add("columna")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas", "relacion",
             "juntar_en_celda"})

    # Jerarquia: camino o ruta, profundidad o nivel y
    # lo que suma o cuelga por debajo, dos de las tres
    # senales, es niveles y totales de una jerarquia,
    # en el banco R; el debajo de paso no es apilar.
    senales_jerarquia_1 = sum((
        hay_10(("camino", "ruta", "rutas")),
        hay_10(("profundidad", "nivel", "niveles")),
        hay_10(("debajo", "cuelga", "cuelgan",
               "subordinado", "subordinados",
               "subordinada", "subordinadas"))))
    if senales_jerarquia_1 >= 2 and not hay_10(
            ("tabla", "tablas", "archivo", "archivos")):
        conceptos.add("organigrama")
        conceptos.difference_update(
            {"apilar", "agrupacion_clasica",
             "cada_grupo", "por_grupo", "cada_categoria",
             "total_clasico"})

    # Filas a columnas frente a la calculadora: convertir cada
    # categoria o dimension en columna nueva sumando o
    # contando es dar forma en Trabajo y absorbe la
    # columna calculada de paso. Multiplicar o dividir
    # cantidades en cada fila sigue en la calculadora.
    forma_columnas_2 = (
        cerca_9(("convierte", "convertir", "pasa",
                 "pasar", "gira", "girar"),
                ("columna", "columnas", "cada"), 4)
        or (cerca_9(("columna", "columnas"),
                    ("por", "para"), 2)
            and cerca_9(("por", "para", "cada"),
                        _LEXICO_INTENCION["dimension"]
                        + ("categoria", "categorias",
                           "estado", "tipo"), 3))
        or cerca_9(("como",), ("columnas",), 2))
    if ("filas_a_columnas" in conceptos
            and forma_columnas_2
            and not hay_10(("multiplic", "multipliqu",
                           "dividiendo", "restando",
                           "calculada", "calculado",
                           "calculadora", "expresion",
                           "formula"))):
        conceptos.difference_update(
            {"columna_nueva", "operacion_columnas",
             "calculo_fila", "ratio", "ratio_unidad",
             "division_unidad"})
    elif (hay_10(("convierte", "convertir", "pasa",
                 "pasar", "gira", "girar"))
            and "cada" in tokens
            and cerca_9(("columna", "columnas"),
                        ("nueva", "nuevas"), 3)
            and hay_10(("sumando", "contando", "total",
                       "suma", "cuenta"))
            and not hay_10(("multiplic", "multipliqu",
                           "dividiendo", "restando"))):
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"columna_nueva", "operacion_columnas",
             "calculo_fila", "ratio", "ratio_unidad",
             "division_unidad", "agrupacion_clasica",
             "cada_grupo", "total_clasico"})

    # Frecuencias frente a agrupar con calculo: numero
    # de casos y peso o proporcion de cada categoria
    # sobre el conjunto o el total es contar valores y
    # proporciones. El porcentaje del total de una
    # medida por grupo sigue en agrupar R, frontera de
    # la tabla, y repartir segun el peso sigue en
    # repartir.
    if (hay_10(("peso", "proporcion"))
            and "cada" in tokens
            and hay_10(("conjunto", "total"))
            and hay_10(("numero", "cuantas", "cuantos",
                       "veces", "conteo", "cantidad"))
            and not hay_10(("porcentaje", "porcentajes"))
            and afirmada_2(("peso", "proporcion"))):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"calculo", "calculo_grupo", "peso_total",
             "parte_cien", "agrupacion_clasica",
             "cada_grupo", "por_grupo"})

    # Moderacion frente a regresion: que una relacion o
    # un efecto dependa de otra columna, o cambie segun
    # ella, es moderacion. Pasar a traves de otra es
    # mediacion y que dos categorias dependan, tabla
    # cruzada.
    if ((cerca_9(("depende", "dependen"),
                 ("afect", "influy", "relacion",
                  "efecto", "cambia"), 6)
            or (cerca_9(("cambia", "varia", "cambie"),
                        ("segun",), 3)
                and hay_10(("influy", "afect",
                           "relacion", "efecto"))))
            and not hay_10(("traves", "indirecto",
                           "indirecta", "mediacion",
                           "categorias", "categoria"))):
        conceptos.add("moderacion")
        conceptos.discard("mediacion")

    # -- la negacion apaga el sintagma
    # nombrado entero (traer sin duplicar frente a unir
    # aunque multiplique, frecuencias frente a contar por
    # grupo, a traves frente a cambia segun, columna con
    # formula frente a lo afirmado), la preparacion en
    # llano nace en su oficio (misma cosa dos veces y una
    # sola copia, quedarse con columnas renombrando,
    # duplicar la hoja), el calculo R en llano aterriza
    # (aguantar antes de cancelar con los que continuan,
    # mismos al empezar y al terminar, varias medidas en
    # conjunto), distintos por grupo con el grupo en llano
    # es medida clasica de Trabajo y el calculo aritmetico
    # fila a fila declara la calculadora de Trabajo. --
    def afirmadas_2(raices):
        return [i for i in posiciones_3(raices)
                if not negada_pos_1(i)]

    # Traer sin duplicar frente a unir aunque multiplique:
    # traer o buscar en otra negado apaga traer y unir,
    # juntar, cruzar o completar afirmado manda, aunque se
    # multipliquen o repitan las filas. Al reves, unir
    # negado y traer afirmado sin duplicar es buscar en
    # otra tabla. Unir columnas no es unir tablas.
    traer_pos_1 = posiciones_3(
        ("traer", "trae", "traig", "traiga", "traigan"))
    buscar_otra_1 = [
        i for i in posiciones_3(("buscar", "busca", "buscame"))
        if any(abs(i - j) <= 4 for j in posiciones_3(
            ("otra", "otro", "tabla", "lista", "agenda",
             "registro")))]
    unir_pos_1 = [
        i for i in posiciones_3(
            ("unir", "une", "unen", "juntar", "junta",
             "juntan", "cruzar", "cruza", "completar",
             "completa", "completan"))
        if not any(abs(i - j) <= 3 for j in posiciones_3(
            ("columna", "columnas", "apellidos", "apellido")))]
    traer_negado_1 = bool(traer_pos_1 or buscar_otra_1) and all(
        negada_pos_1(i) for i in traer_pos_1 + buscar_otra_1)
    unir_afirmado_1 = any(not negada_pos_1(i)
                          for i in unir_pos_1)
    unir_negado_1 = bool(unir_pos_1) and all(
        negada_pos_1(i) for i in unir_pos_1)
    traer_afirmado_1 = any(
        not negada_pos_1(i)
        for i in traer_pos_1 + buscar_otra_1)
    if traer_negado_1 and unir_afirmado_1:
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.difference_update(
            {"traer_dato", "traer_otra", "buscar_otra",
             "traer", "buscar", "repetidas_fila",
             "repetidos_deja_uno", "duplicado", "repetido",
             "multiplicar"})
    elif unir_negado_1 and traer_afirmado_1:
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano"})

    # Frecuencias frente a contar por grupo: frecuencias o
    # proporciones todas negadas apagan veces y peso y
    # cada categoria nacidos de lo negado, y contar o
    # sumar por grupo afirmado manda en Trabajo. Veces y
    # proporcion afirmadas son contar valores y
    # proporciones y absorben la agrupacion de paso.
    frec_pos_1 = posiciones_3(("frecuencia", "proporcion"))
    if frec_pos_1 and all(negada_pos_1(i)
                          for i in frec_pos_1):
        conceptos.difference_update(
            {"veces_peso", "cada_categoria", "proporcion",
             "proporcion_suelta", "cien_proporcion",
             "peso_total"})
        if afirmadas_2(("contar", "cuenta", "cuantos",
                        "cuantas", "sumar", "suma", "sumando"))\
                and ("cada" in tokens or "por" in tokens):
            conceptos.add("agrupacion_clasica")
            if "cada" in tokens:
                conceptos.add("cada_grupo")
            if "por" in tokens:
                conceptos.add("por_grupo")
    elif (afirmadas_2(("proporcion",))
            and afirmadas_2(("veces",))
            and "cada" in tokens):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"calculo", "calculo_grupo",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo", "total_clasico"})

    # A traves frente a cambia segun: pasar a traves o la
    # mediacion negados apagan mediacion y la relacion o
    # el efecto que cambia segun, varia segun o depende de
    # otra cosa afirmado es moderacion. Moderacion negada
    # o descartada con a traves afirmado es mediacion.
    traves_pos_1 = posiciones_3(("traves", "mediacion"))
    moderacion_palabra_1 = posiciones_3(("moderacion",))
    moderacion_negada_1 = bool(moderacion_palabra_1) and all(
        negada_pos_1(i)
        or any(0 < i - j <= 3 for j in posiciones_3(
            ("descarta", "descartar", "olvida", "olvidar",
             "deja", "dejar", "nada")))
        for i in moderacion_palabra_1)
    cambia_segun_1 = (
        any(not negada_pos_1(i) for i in posiciones_3(
            ("cambia", "cambie", "varia", "varie",
             "depende", "dependen")))
        and hay_10(("segun", "relacion", "efecto",
                   "influy", "afect")))
    if traves_pos_1 and all(negada_pos_1(i)
                            for i in traves_pos_1)\
            and cambia_segun_1:
        conceptos.add("moderacion")
        conceptos.discard("mediacion")
    elif moderacion_negada_1 and afirmadas_2(("traves",)):
        conceptos.add("mediacion")
        conceptos.discard("moderacion")

    # Columna con formula negada: la formula, expresion o
    # columna calculada dentro del sintagma negado, sin
    # mencion afirmada fuera de lo negado, apaga la calculadora
    # y lo afirmado en contraste manda. Formula afirmada
    # sigue en la calculadora de Trabajo.
    formula_pos_1 = posiciones_3(
        ("formula", "formulas", "expresion", "expresiones",
         "calculada", "calculado", "calculadora"))

    def formula_negada_1(posicion):
        if negada_pos_1(posicion):
            return True
        for i, token in enumerate(tokens):
            if token not in ("no", "sin", "nada", "nunca",
                             "tampoco") or i >= posicion:
                continue
            if posicion - i > 7:
                continue
            entre_1 = tokens[i + 1:posicion]
            if any(t in ("quiero", "busco", "sino", "pero")
                   for t in entre_1[1:]):
                continue
            if any(t in ("columna", "columnas", "crear",
                         "crea", "hacer", "haz", "anadir",
                         "anade", "ninguna", "ningun")
                   for t in entre_1):
                return True
        return False

    if formula_pos_1 and all(formula_negada_1(i)
                             for i in formula_pos_1):
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "operacion_columnas", "ratio", "ratio_unidad",
             "division_unidad", "rendimiento_unidad"})

    # Misma cosa dos veces y una sola copia: la misma
    # factura, albaran o fila que sale o aparece dos o
    # mas veces pidiendo una sola copia, una unica vez o
    # dejar una es quitar repetidos, no valor fijo ni
    # frecuencias. El mismo valor en todas las filas
    # sigue en valor fijo.
    una_sola_1 = (
        cerca_9(("una", "uno"),
                ("sola", "solo", "unica", "unico"), 1)
        and hay_10(("copia", "vez", "veces", "deja",
                   "dejame", "qued", "quiero")))
    if (hay_10(("mismo", "misma", "mismos", "mismas"))
            and "veces" in tokens
            and una_sola_1
            and hay_10(("sale", "salen", "aparece",
                       "aparecen", "repetid", "duplicad",
                       "dos", "tres", "cuatro"))
            and not hay_10(("pasos", "proceso", "flujo",
                           "bloque", "caja"))):
        conceptos.add("repetidos_deja_uno")
        conceptos.add("repetidas_fila")
        conceptos.difference_update(
            {"valor_fijo", "veces_cada", "veces_peso",
             "cada_categoria", "total_clasico"})

    # Quedarse con columnas renombrando: quedarse,
    # conservar o elegir unas columnas o campos
    # cambiandoles, poniendoles o dejandoles el nombre, o
    # llamandolas como uno las llama, es seleccionar y
    # renombrar columnas, no filtrar filas ni cambiar el
    # tipo. Quedarse solo con filas por una condicion
    # sigue en filtrar.
    nombre_cambio_1 = (
        cerca_9(("cambi", "poner", "pone", "dejar",
                 "deja", "llamo", "llamas", "llaman",
                 "renombr", "rebautiz"),
                ("nombre", "nombres"), 4)
        or hay_10(("renombr", "rebautiz")))
    elegir_campos_1 = hay_10(
        ("quedarme", "quedate", "quedarnos", "conserv",
         "eleg", "escog", "seleccion", "columna",
         "columnas", "campo", "campos"))
    if (nombre_cambio_1 and elegir_campos_1
            and not hay_10(("apellidos", "apellido",
                           "proyecto"))
            and not cerca_9(("qued", "dej"),
                            ("fila", "filas", "linea",
                             "lineas"), 3)):
        conceptos.add("renombrar_columna")
        conceptos.add("elegir_columnas")
        conceptos.difference_update(
            {"filtro_quedarse", "filtrar", "filtro_fuerte",
             "como_texto", "convertir", "texto_tipo",
             "a_numero"})

    # Duplicar la hoja: duplicar, copiar, clonar o hacer
    # una copia de la hoja, tabla, listado o archivo para
    # ensayar, probar otra rama o sin estropear la buena
    # es duplicar tabla, no quitar repetidos. Las filas
    # duplicadas que sobran siguen en quitar repetidos.
    duplicar_verbo_1 = afirmadas_2(
        ("duplicar", "duplica", "copiar", "copia",
         "clonar", "clona"))
    duplicar_objeto_1 = posiciones_3(
        ("hoja", "tabla", "listado", "lista", "archivo",
         "fichero"))
    duplicar_fin_1 = hay_10(
        ("rama", "ensayar", "ensaya", "probar", "prueba",
         "estropear", "tocar", "original", "partida",
         "independiente", "buena", "bueno"))
    if (duplicar_verbo_1 and duplicar_objeto_1
            and (duplicar_fin_1
                 or any(abs(i - j) <= 3
                        for i in duplicar_verbo_1
                        for j in duplicar_objeto_1))
            and not hay_10(("sobr", "quitar", "quita",
                           "eliminar", "elimina"))):
        conceptos.add("duplicar_tabla")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno", "repetido"})

    # Tiempo hasta un suceso en llano: lo que aguanta,
    # dura o tarda alguien o algo antes de cancelar,
    # darse de baja, irse, abandonar o fallar, contando a
    # los que continuan, siguen o estan activos, es
    # estimar el tiempo hasta un suceso. Dias entre dos
    # fechas y dias que quedan para vencer son otras
    # piezas; la probabilidad de baja, logistica.
    suceso_1 = hay_10(
        ("cancelar", "cancela", "cancelan", "baja",
         "irse", "abandon", "fallar", "falla", "averiar",
         "romperse", "morir", "muere"))
    aguanta_1 = hay_10(
        ("aguanta", "aguantan", "dura", "duran", "tarda",
         "tardan", "permanece", "permanecen"))
    continua_1 = hay_10(
        ("continuan", "continua", "siguen", "sigue",
         "activos", "activas", "contando"))
    if (suceso_1 and aguanta_1
            and hay_10(("tiempo", "cuanto", "cuantos",
                       "cuantas", "meses", "dias", "anos",
                       "antes", "hasta"))
            and not hay_10(("probabilidad", "probable"))):
        conceptos.add("tiempo_hasta_suceso")
        conceptos.add("supervivencia")
        conceptos.difference_update(
            {"dias_entre", "tarda", "vencimiento",
             "antes_despues"})
    elif suceso_1 and continua_1 and hay_10(
            ("tiempo", "cuanto", "cuantos", "meses",
             "dias", "anos"))\
            and not hay_10(("probabilidad", "probable")):
        conceptos.add("tiempo_hasta_suceso")
        conceptos.add("supervivencia")
        conceptos.difference_update(
            {"dias_entre", "vencimiento"})

    # Mismos medidos en dos momentos: las mismas
    # personas, clientes o casos al empezar y al
    # terminar, al principio y al final o antes y
    # despues, con cuanto cambiaron, mejoraron o
    # empeoraron, es comparar antes y despues. La
    # proporcion de si que se movio en los mismos es
    # McNemar; las palabras que se repiten, otra pieza.
    dos_momentos_1 = (
        hay_10(("empezar", "empieza", "inicio",
               "principio", "comienzo", "antes"))
        and hay_10(("terminar", "termina", "final",
                   "cierre", "despues", "fin")))
    if (hay_10(("mismo", "misma", "mismos", "mismas"))
            and dos_momentos_1
            and (cerca_9(("proporcion",), ("si",), 3)
                 or (secuencia_4("por", "ciento")
                     and cerca_9(("si",),
                                 ("decia", "decian", "dice",
                                  "dicen", "dijo"), 3)))):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"cambio_mismos", "antes_despues", "palabras",
             "palabras_texto"})
    elif (hay_10(("mismo", "misma", "mismos", "mismas"))
            and dos_momentos_1
            and hay_10(("cuanto", "cuanta", "cambiaron",
                       "cambio", "mejoraron", "mejora",
                       "empeoraron", "medi", "medidos",
                       "medidas", "medir", "medimos"))):
        conceptos.add("cambio_mismos")
        conceptos.add("antes_despues")
        conceptos.difference_update(
            {"palabras", "palabras_texto", "total_clasico",
             "aparece", "veces_cada", "veces_peso",
             "cada_categoria"})

    # Varias medidas en conjunto: contrastar o comparar
    # tratamientos o grupos en una lista de medidas
    # tomadas en conjunto, a la vez o juntas es comparar
    # varias medidas a la vez. Mas de dos grupos en una
    # medida sigue en ANOVA y ajustar por otra columna,
    # en ANCOVA.
    medidas_1 = (
        "peso", "tension", "colesterol", "dolor",
        "movilidad", "sueno", "altura", "presion",
        "glucosa", "temperatura", "nota", "notas",
        "puntuacion", "velocidad", "distancia", "fuerza",
        "resistencia", "memoria", "atencion")
    lista_medidas_1 = sum(
        1 for raiz in medidas_1 if hay_10((raiz,)))
    if (hay_10(("contrastar", "contrasta", "comparar",
               "compara", "comparan"))
            and (hay_10(("conjunto", "simultaneamente",
                        "simultanea"))
                 or (hay_10(("juntas", "juntos"))
                     and lista_medidas_1 >= 2))
            and (hay_10(("tratamiento", "tratamientos",
                        "dieta", "dietas", "grupo",
                        "grupos", "tres", "cuatro",
                        "cinco"))
                 or lista_medidas_1 >= 2)
            and not hay_10(("ajustando", "ajustar",
                           "ancova", "dentro"))):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"diferencia", "comparar", "mas_de_dos_grupos",
             "anova", "peso"})

    # Distintos por grupo con el grupo en llano: unicos,
    # distintos o diferentes contados en cada o por un
    # grupo nombrado en llano es contar distintos, medida
    # clasica de Trabajo segun la tabla. Que dos grupos
    # difieran de verdad sigue en comparar grupos y la
    # media por grupo, en el banco R.
    distintos_pos_1 = afirmadas_2(
        ("unico", "unicos", "unica", "unicas", "distinto",
         "distintos", "distinta", "distintas", "diferente",
         "diferentes"))
    no_grupo_1 = {
        "fila", "filas", "linea", "lineas", "registro",
        "registros", "valor", "valores", "categoria",
        "categorias", "columna", "columnas", "resultado",
        "resultados", "respuesta", "respuestas",
        "pregunta", "preguntas", "palabra", "palabras",
        "vez", "veces", "ciento", "dato", "datos",
        "campo", "campos", "coma", "celda", "que", "de",
        "la",
        "el", "los", "las", "una", "un", "su", "sus",
        "cada", "por", "para", "con", "sin", "en", "a",
        "y", "o", "se", "es", "son", "ha", "han"}
    grupo_llano_1 = any(
        tokens[i] in ("cada", "por")
        and i + 1 < len(tokens)
        and len(tokens[i + 1]) >= 3
        and tokens[i + 1] not in no_grupo_1
        and not negada_pos_1(i + 1)
        for i in range(len(tokens)))
    if (distintos_pos_1 and grupo_llano_1
            and "volcar_destino" not in conceptos
            and "unir_textos" not in conceptos
            and not cerca_9(("llamen", "llaman", "llama",
                             "nombre", "nombres"),
                            ("distinto", "distintos",
                             "distinta", "distintas",
                             "diferente", "diferentes"), 3)
            and not cerca_9(("unico", "unica", "unicos",
                             "unicas"),
                            ("campo", "columna", "celda"), 3)
            and not hay_10(("difieren", "difiera", "difieran",
                           "contrastar", "contrasta"))
            and not cerca_9(("comparar", "compara"),
                            ("grupo", "grupos", "dos",
                             "difieren"), 4)):
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"diferencia", "calculo", "calculo_grupo",
             "comparar"})

    # Calculo aritmetico fila a fila, calculadora de Trabajo:
    # una cantidad por unidad de superficie, tiempo,
    # persona o cosa, y una cantidad entre otra cantidad
    # afirmadas, es la calculadora de Trabajo. La
    # condicion y el valor fijo afirmados ganan siempre
    # a la calculadora; total o suma por grupo agrupa en Trabajo,
    # la media y el porcentaje por grupo son calculo del
    # banco R, convertir unidades y dias entre fechas
    # siguen en sus piezas.
    unidades_3 = (
        "hectarea", "hectareas", "kilometro",
        "kilometros", "litro", "litros", "metro",
        "metros", "kilo", "kilos", "gramo", "gramos",
        "tonelada", "toneladas", "hora", "horas",
        "empleado", "empleados", "trabajador",
        "trabajadores", "persona", "personas", "unidad",
        "unidades", "visita", "visitas", "cliente",
        "clientes", "pedido", "pedidos", "envio",
        "envios", "articulo", "articulos", "maquina",
        "maquinas", "turno", "turnos", "plantilla",
        "dia", "dias")
    cantidades_1 = (
        "rendimiento", "produccion", "kilos", "ventas",
        "ingresos", "coste", "costo", "gasto", "gastos",
        "beneficio", "margen", "precio", "importe",
        "litros", "horas", "pedidos", "visitas",
        "cosecha", "facturacion", "recaudacion")
    por_unidad_1 = any(
        tokens[i] == "por"
        and i + 1 < len(tokens)
        and tokens[i + 1] in unidades_3
        and not negada_pos_1(i + 1)
        and any(not negada_pos_1(j)
                for j in posiciones_3(cantidades_1)
                if j < i)
        for i in range(len(tokens)))
    entre_cantidades_1 = any(
        tokens[i] == "entre"
        and i + 1 < len(tokens)
        and tokens[i + 1] in unidades_3 + cantidades_1
        and not negada_pos_1(i + 1)
        and any(not negada_pos_1(j)
                for j in posiciones_3(cantidades_1)
                if j < i)
        for i in range(len(tokens)))
    if ((por_unidad_1 or entre_cantidades_1)
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and not valor_fijo_explicito_1
            and not secuencia_4("en", "caso", "contrario")
            and not hay_10(("media", "medio", "mediana",
                           "promedio", "porcentaje",
                           "percentil", "ponderada",
                           "ponderado"))
            and "conteos_poisson" not in conceptos
            and not cerca_9(("total", "suma", "sumar",
                             "contar", "contando", "cuenta",
                             "cuantos", "cuantas"),
                            ("por", "cada"), 4)
            and not hay_10(("convertir", "convierte",
                           "conversion", "repartir",
                           "reparte", "fecha", "fechas",
                           "metodo", "metodos"))):
        conceptos.add("calculo_fila")
        conceptos.add("ratio")
        conceptos.add("rendimiento_unidad")
        conceptos.add("division_unidad")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "por_grupo", "calculo", "calculo_grupo",
             "comparar", "diferencia", "total_clasico",
             "grafico", "grafico_forma"})

    # Festivo o laborable suelto, sin aplicar, marcar,
    # crear ni generar un calendario, no es una tarea de
    # calendario: no se inventa destino.
    if (hay_10(("festivo", "festivos", "laborable",
               "laborables"))
            and not hay_10(("calendario", "aplicar",
                           "aplica", "marcar", "marca",
                           "crear", "crea", "generar",
                           "genera", "dia", "dias", "fecha",
                           "fechas", "segun"))):
        conceptos.difference_update(
            {"calendario", "crear_calendario"})
    # -- la negacion aterriza en lo afirmado
    # (parte del total de cada categoria frente a contar por
    # grupo, codigo del otro lenguaje, apilar frente a
    # cruzar, explicar frente a van de la mano), la frontera
    # clasica con vocabulario de acumulado y primero por
    # grupo, el calculo aritmetico fila a fila a la calculadora sin
    # decidir y el llano de preparacion y de calculo R en su
    # oficio. --
    def negada_3(posicion):
        # El contraste afirmado corta el alcance aunque la
        # negacion corta lo cubriera de paso: «no quiero
        # codigo R, dejame programar en Python» no niega
        # Python. El «no» final tras la tarea si la niega.
        if (posicion + 1 < len(tokens)
                and tokens[posicion + 1] == "no"
                and posicion + 2 >= len(tokens)):
            return True
        for i, token in enumerate(tokens):
            if token not in ("no", "sin", "ni", "nada",
                             "nunca", "tampoco", "jamas"):
                continue
            if i >= posicion or posicion - i > 12:
                continue
            if token == "no" and i + 1 < len(tokens) and\
                    tokens[i + 1] in ("solo", "sola",
                                      "solamente"):
                continue
            if token == "nada" and not (
                    i + 1 < len(tokens)
                    and tokens[i + 1] == "de"):
                continue
            entre_2 = tokens[i + 1:posicion]
            if any(t in ("quiero", "busco", "prefiero",
                         "necesito", "sino", "pero",
                         "dejame", "deja", "dime",
                         "ensename", "muestra", "pon",
                         "haz", "dame", "apila", "cruza",
                         "une", "junta", "cuenta", "suma",
                         "agrupa", "compara", "preve",
                         "filtra", "ordena", "dibuja",
                         "segmenta", "pega", "anade",
                         "crea", "calcula")
                   for t in entre_2[1:]):
                continue
            return True
        return False

    def afirmadas_3(raices):
        return [i for i in posiciones_3(raices)
                if not negada_3(i)]

    def todas_negadas_2(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            negada_3(i) for i in posiciones)

    # Parte del total de cada categoria frente a contar por
    # grupo: la parte, el peso o la proporcion de cada
    # forma, modo, estado o tipo afirmados es contar valores
    # y proporciones, aunque contar por grupo venga negado.
    # La parte del total de cada dimension sigue en agrupar
    # con calculo y contar por grupo afirmado, en Trabajo.
    categoria_1 = any(
        tokens[i] == "cada" and i + 1 < len(tokens)
        and tokens[i + 1] in ("forma", "modo", "estado",
                              "tipo", "categoria", "clase",
                              "respuesta", "opcion", "valor")
        and not negada_3(i + 1)
        for i in range(len(tokens)))
    parte_1 = afirmadas_3(("parte", "peso", "proporcion"))
    if categoria_1 and parte_1 and (
            cerca_9(("parte", "peso", "proporcion"),
                    ("total", "conjunto", "cada"), 4)
            or afirmadas_3(("proporcion",))) and not (
            secuencia_4("por", "grupo")
            and afirmadas_3(("grupo",))):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo", "por_grupo",
             "calculo_grupo", "total_clasico", "calculo",
             "peso_total", "parte_cien", "proporcion_suelta"})

    # Codigo del otro lenguaje: el lenguaje negado se apaga
    # y el afirmado con programar, escribir o codigo manda
    # en su banco, en cualquier orden. Programar en un
    # lenguaje sin decir codigo tambien es su pieza.
    python_1 = posiciones_3(("python",))
    r_1 = [i for i, t in enumerate(tokens) if t == "r"]
    codigo_cerca_1 = bool(afirmadas_3(
        ("programar", "programa", "escribir", "escribe",
         "codigo", "paso", "manera", "aire", "cero")))
    if (any(not negada_3(i) for i in python_1)
            and codigo_cerca_1
            and (not r_1 or all(negada_3(i) for i in r_1))):
        conceptos.add("codigo_python")
        conceptos.discard("codigo_r")
    elif (any(not negada_3(i) for i in r_1)
            and codigo_cerca_1
            and python_1
            and all(negada_3(i) for i in python_1)):
        conceptos.add("codigo_r")
        conceptos.discard("codigo_python")

    # Apilar frente a cruzar: apilar o uno debajo de otro
    # afirmado con cruzar o mezclar por clave negado es
    # apilar y apaga unir; al reves, apilar negado y cruzar
    # afirmado es unir dos tablas.
    apilar_afirmado_1 = bool(afirmadas_3(("apil", "debajo")))
    cruzar_1 = ("cruzar", "cruza", "cruzarlos", "cruzarlas",
                "mezclar", "mezcla", "mezclarlos",
                "mezclarlas", "completar", "completa")
    if apilar_afirmado_1 and todas_negadas_2(cruzar_1):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "clave",
             "conciliar", "conciliar_dos"})
    elif todas_negadas_2(("apil",)) and afirmadas_3(cruzar_1):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.discard("apilar")

    # Explicar frente a van de la mano: la relacion dentro
    # del sintagma negado con explicar afirmado en contraste
    # es regresion y apaga la relacion; al reves, relacion
    # afirmada y explicar negado es correlacion.
    relacion_1 = ("mano", "juntos", "juntas", "relacion",
                  "relacionan", "relaciona", "mueven",
                  "mueve", "muevan")
    explicar_1 = ("explica", "explican", "explicar",
                  "influye", "influyen")
    if todas_negadas_2(relacion_1) and afirmadas_3(explicar_1):
        conceptos.add("explicar")
        conceptos.difference_update(
            {"relacion", "covaria_mismo_sentido",
             "sube_baja", "mas_mas", "cambio_cantidad"})
    elif todas_negadas_2(explicar_1) and afirmadas_3(relacion_1):
        conceptos.add("relacion")
        conceptos.add("covaria_mismo_sentido")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo"})

    # Frontera clasica con vocabulario de acumulado:
    # acumula o acumulado con contar, sumar, total o importe
    # vendido por cada grupo que no es tiempo, sin serie mes
    # a mes ni media de los ultimos meses, es agrupacion
    # clasica de Trabajo. El acumulado de serie con
    # su media sigue en su pieza del banco R y la
    # media por grupo, en el banco R.
    tiempo_1 = {"mes", "meses", "semana", "semanas", "ano",
                "anos", "dia", "dias", "trimestre",
                "trimestres", "periodo", "periodos"}
    no_grupo_2 = tiempo_1 | {
        "fila", "filas", "linea", "lineas", "registro",
        "registros", "valor", "valores", "categoria",
        "categorias", "columna", "columnas", "resultado",
        "resultados", "respuesta", "respuestas", "vez",
        "veces", "ciento", "dato", "datos", "campo",
        "campos", "celda", "que", "de", "la", "el", "los",
        "las", "una", "un", "su", "sus", "cada", "por",
        "para", "con", "sin", "en", "a", "y", "o", "se",
        "es", "son", "ha", "han", "total", "conjunto"}
    grupo_llano_2 = any(
        tokens[i] in ("cada", "por")
        and i + 1 < len(tokens)
        and len(tokens[i + 1]) >= 3
        and tokens[i + 1] not in no_grupo_2
        and not negada_3(i + 1)
        for i in range(len(tokens)))
    serie_1 = (
        secuencia_4("mes", "a", "mes")
        or afirmadas_3(("movil", "reciente", "variacion",
                        "corrida", "mensual", "mensualmente"))
        or cerca_9(("ultimos", "ultimas", "ultimo",
                    "ultima"), ("meses", "mes"), 3)
        or any(tokens[i] in ("cada", "por")
               and i + 1 < len(tokens)
               and tokens[i + 1] in tiempo_1
               for i in range(len(tokens))))
    if (afirmadas_3(("acumula", "acumulan", "acumulado",
                     "acumulada", "acumulados",
                     "acumuladas"))
            and grupo_llano_2 and not serie_1
            and afirmadas_3(
                ("contar", "cuenta", "cuantos", "cuantas",
                 "sumar", "suma", "total", "importe",
                 "vendido", "vendida", "ventas", "compras",
                 "visitas", "pedidos", "ingresos"))
            and not afirmadas_3(
                ("media", "medio", "mediana", "promedio",
                 "porcentaje", "percentil", "ponderada",
                 "ponderado"))):
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"acumulado", "media_movil", "calculo",
             "calculo_grupo", "futuro", "futuro_temporal"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"negada_3", "afirmadas_3", "grupo_llano_2"}
        }
    )
