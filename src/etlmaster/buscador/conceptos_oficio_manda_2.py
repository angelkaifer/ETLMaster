"""El oficio manda sobre la palabra suelta: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_oficio_manda_2"]


def aplicar_oficio_manda_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmadas_4 = contexto.get("afirmadas_4")
    cerca_9 = contexto.get("cerca_9")
    posiciones_3 = contexto.get("posiciones_3")
    secuencia_4 = contexto.get("secuencia_4")
    # -- el oficio manda sobre la palabra
    # suelta y lo negado primero no enciende su pieza
    # (la fila sin ningun dato es vacia y no incompleta,
    # sustituir una abreviatura por la palabra entera es
    # buscar y reemplazar y no contar palabras, el
    # formato de un campo es comprobar datos y no las
    # reglas de calidad, clasificar laborables con el
    # calendario de festivos es aplicar calendario y no
    # crearlo, dejar visibles unas columnas y renombrar
    # una es seleccionar y no filtrar filas, una fila
    # por categoria a una columna por categoria es
    # filas a columnas y no unir columnas, y con lo
    # negado primero manda la tarea afirmada que viene
    # despues: colocar por fecha, agrupar sumando y
    # numerar las filas en Trabajo). --

    # Filas sin ningun dato: quitar filas, lineas o
    # registros con ausencia total de contenido (ni un
    # solo dato, sin ningun valor, nada escrito, todas
    # las celdas vacias) es quitar filas vacias; que
    # falte algun campo concreto sigue en incompletas
    # y rellenar los huecos, en su pieza.
    quitar_filas_1 = (
        afirmadas_4(("quitar", "quita", "eliminar",
                     "elimina", "borrar", "borra",
                     "descart", "fuera", "tirar", "tira"))
        and afirmadas_4(("fila", "filas", "linea",
                         "lineas", "registro",
                         "registros")))
    vacio_total_1 = (
        (cerca_9(("ni", "ningun", "ninguno", "ninguna",
                  "nada"),
                 ("dato", "datos", "valor", "valores",
                  "contenido", "escrito", "escrita"), 4)
         and posiciones_3(("solo", "unico", "unica",
                           "ningun", "ninguno",
                           "ninguna", "ni", "nada")))
        or (cerca_9(("sin", "no"),
                    ("ningun", "ninguno", "ninguna",
                     "nada"), 3)
            and afirmadas_4(("dato", "datos", "valor",
                             "valores", "contenido")))
        or cerca_9(("completamente", "totalmente",
                    "enteramente"),
                   ("vacia", "vacias", "vacio", "vacios",
                    "blanco"), 3)
        or (afirmadas_4(("todas", "todos"))
            and afirmadas_4(("celda", "celdas",
                             "casilla", "casillas",
                             "columna", "columnas"))
            and afirmadas_4(("vacia", "vacias", "vacio",
                             "vacios", "blanco"))))
    if quitar_filas_1 and vacio_total_1:
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas", "solo", "traer"})

    # Buscar y reemplazar en llano: donde dice, pone o
    # escribio una abreviatura o sigla, poner la palabra
    # entera, completa o desarrollada, o cambiar un
    # texto por otro, es buscar y reemplazar y apaga
    # contar palabras de paso; contar que palabras se
    # repiten sigue en su pieza de R y corregir una
    # casilla concreta a mano, en cambiar valores.
    abreviatura_2 = afirmadas_4(
        ("abreviatura", "abreviaturas", "abreviado",
         "abreviada", "sigla", "siglas"))
    entera_1 = afirmadas_4(
        ("entera", "entero", "completa", "completo",
         "desarrollada", "desarrollado", "extendida",
         "extendido"))
    poner_1 = afirmadas_4(
        ("pon", "poner", "escribe", "escribir",
         "sustituye", "sustituir", "cambia", "cambiar",
         "reemplaza", "reemplazar", "desarrolla",
         "desarrollar", "expande", "expandir"))
    palabra_1 = afirmadas_4(
        ("palabra", "palabras", "texto", "nombre"))
    donde_dice_1 = cerca_9(
        ("donde",),
        ("dice", "pone", "escribio", "aparece", "trae",
         "viene", "ponga"), 3)
    casilla_mano_1 = (
        afirmadas_4(("casilla", "celda"))
        and afirmadas_4(("concreta", "concreto", "mano",
                         "puntual"))
        and not abreviatura_2)
    if (not casilla_mano_1
            and ((abreviatura_2 and entera_1)
                 or (donde_dice_1 and poner_1 and palabra_1
                     and entera_1)
                 or (poner_1 and palabra_1 and entera_1)
                 or (afirmadas_4(("sustituye", "sustituir",
                                  "reemplaza",
                                  "reemplazar"))
                     and palabra_1
                     and "por" in tokens))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"palabras", "palabras_texto", "redactar",
             "aparece", "repetido", "dimension"})

    # Formato de un campo: revisar o comprobar que un
    # codigo postal, DNI, telefono, correo o IBAN tenga
    # exactamente tantos digitos o caracteres, su
    # longitud o su patron, es comprobar datos y apaga
    # las reglas de calidad de paso; las reglas de
    # negocio con obligatorios y rangos siguen en
    # comprobar calidad y los primeros digitos segun
    # Benford, en su pieza.
    comprobar_1 = afirmadas_4(
        ("revisa", "revisar", "comprueba", "comprobar",
         "valida", "validar", "verifica", "verificar",
         "mira", "mirar"))
    campo_formato_1 = (
        secuencia_4("codigo", "postal")
        or afirmadas_4(
            ("dni", "nie", "telefono", "telefonos",
             "correo", "email", "iban", "matricula",
             "postal", "cuenta")))
    medida_formato_1 = afirmadas_4(
        ("digito", "digitos", "caracter", "caracteres",
         "longitud", "formato", "patron", "letra",
         "letras"))
    exacto_1 = afirmadas_4(
        ("exactamente", "exacto", "exacta", "exactos",
         "exactas", "justo", "justa"))
    regla_negocio_1 = (
        afirmadas_4(("regla", "reglas"))
        and afirmadas_4(
            ("obligatorio", "obligatorios", "rango",
             "permitido", "permitidos", "negativo",
             "negativos", "limite", "tope")))
    if (comprobar_1 and not regla_negocio_1
            and "benford" not in tokens
            and ((campo_formato_1 and medida_formato_1)
                 or (exacto_1 and afirmadas_4(
                     ("digito", "digitos", "caracter",
                      "caracteres")))
                 or (afirmadas_4(("formato", "patron"))
                     and afirmadas_4(
                         ("columna", "campo", "fecha",
                          "fechas"))))):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad_regla", "calidad", "calidad_aviso",
             "benford", "clave", "numero_palabra",
             "numero"})

    # Aplicar calendario: marcar, senalar o decir que
    # dias o fechas son laborables, habiles o festivos
    # usando, con o segun el calendario de festivos, o
    # aplicar ese calendario, es aplicar calendario y
    # apaga crearlo de paso; generar un calendario con
    # todos los dias de un periodo sigue en crear.
    calendario_1 = afirmadas_4(("calendario",))
    laborable_1 = afirmadas_4(
        ("laborable", "laborables", "habil", "habiles"))
    festivo_1 = afirmadas_4(("festivo", "festivos"))
    clasificar_dias_1 = afirmadas_4(
        ("marca", "marcar", "senala", "senalar",
         "indica", "indicar", "aplica", "aplicar",
         "aplicando", "usando", "usar", "segun",
         "cruza", "cruzar", "clasifica", "clasificar",
         "di", "decir", "dime"))
    crear_calendario_1 = cerca_9(
        ("crea", "crear", "genera", "generar",
         "construye", "construir"),
        ("calendario",), 3)
    if (calendario_1 and clasificar_dias_1
            and (laborable_1 or festivo_1)
            and not (crear_calendario_1
                     and not laborable_1
                     and not afirmadas_4(
                         ("usando", "segun", "aplica",
                          "aplicar")))):
        conceptos.add("calendario")
        conceptos.difference_update(
            {"crear_calendario", "dimension"})

    # Seleccionar y renombrar: dejar o mostrar visibles
    # solo o unicamente unas columnas o campos, con su
    # enumeracion, y llamar o renombrar una columna es
    # seleccionar y renombrar y apaga filtrar de paso;
    # quedarse solo con las filas que cumplen una
    # condicion sigue en filtrar y quitar una columna,
    # en eliminar columnas.
    visibles_1 = afirmadas_4(
        ("visible", "visibles", "muestra", "mostrar",
         "deja", "dejar", "quedate", "conserva",
         "elige", "elegir", "selecciona",
         "seleccionar", "quedarme", "quedarse"))
    solo_2 = afirmadas_4(
        ("solo", "sola", "solamente", "unicamente"))
    renombrar_1 = (
        cerca_9(("llama", "llamar", "renombra",
                 "renombrar"),
                ("columna", "columnas"), 4)
        or afirmadas_4(("renombra", "renombrar"))
        or (cerca_9(("cambia", "cambiar", "pon",
                     "poner"),
                    ("nombre",), 3)
            and afirmadas_4(("columna", "columnas"))))
    enumeracion_1 = any(
        t in ("y", "e") for t in tokens)
    condicion_filas_1 = afirmadas_4(
        ("vencida", "vencidas", "vencido", "vencidos",
         "condicion", "cumplan", "cumplen", "superen",
         "mayores", "menores"))
    if (renombrar_1
            and (visibles_1 or solo_2
                 or afirmadas_4(("columna", "columnas")))):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte", "filtro_quedarse",
             "quedarse", "solo", "total_clasico"})
    elif (visibles_1 and solo_2 and enumeracion_1
            and afirmadas_4(("visible", "visibles"))
            and not condicion_filas_1):
        conceptos.add("elegir_columnas")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte", "filtro_quedarse",
             "quedarse", "solo", "total_clasico"})

    # Giro por categoria: una fila por categoria que
    # pasa a, o se quiere como, una columna por la
    # misma categoria, en ese orden, es filas a
    # columnas y apaga unir columnas de paso; pegar
    # dos columnas de la misma fila sigue en unir
    # columnas y las columnas que bajan a filas, en
    # columnas a filas.
    def por_categoria_1(objeto):
        return [
            i for i in range(len(tokens) - 2)
            if tokens[i] in objeto
            and tokens[i + 1] == "por"]
    filas_por_1 = por_categoria_1(
        ("fila", "filas", "registro", "registros"))
    columnas_por_1 = por_categoria_1(
        ("columna", "columnas"))
    giro_1 = any(
        i < j <= i + 14
        and tokens[i + 2] == tokens[j + 2]
        for i in filas_por_1 for j in columnas_por_1)
    if giro_1:
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"unir_columnas", "unir_textos",
             "columnas_a_filas", "unir", "cada_grupo",
             "por_grupo", "dimension", "cada", "por"})

    # Negacion con lo negado primero: la negacion abre
    # la consulta con su tarea negada y despues viene
    # la tarea afirmada con su verbo y su objeto; manda
    # lo afirmado y lo negado apaga su pieza. El verbo
    # afirmado no se juzga con el alcance de la
    # negacion, que lo cubria de paso, sino por su
    # posicion tras la tarea negada y por su objeto.
    negaciones_2 = [
        i for i, t in enumerate(tokens)
        if t in ("no", "sin", "ni", "nunca", "tampoco",
                 "jamas")]
    neg_inicio_1 = bool(
        negaciones_2 and negaciones_2[0] <= 3)

    def entre_3(raices, desde, hasta):
        return [i for i in posiciones_3(raices)
                if desde < i < hasta]

    def tras_1(raices, desde):
        return [i for i in posiciones_3(raices)
                if i > desde]

    if neg_inicio_1:
        neg_1 = negaciones_2[0]
        # Colocar u ordenar afirmado tras quitar
        # repetidos negado es ordenar; al reves, borrar
        # repetidos afirmado tras ordenar negado es
        # quitar repetidos.
        verbos_orden_1 = tras_1(
            ("coloca", "colocar", "ordena", "ordenar",
             "ordenando", "clasifica", "clasificar",
             "situa", "situar"), neg_1 + 2)
        for verbo_1 in verbos_orden_1:
            repetidos_antes_1 = entre_3(
                ("repetid", "duplicad"), neg_1, verbo_1)
            campo_despues_1 = tras_1(
                ("fecha", "importe", "nombre", "precio",
                 "antiguedad", "edad", "cantidad",
                 "menor", "mayor", "ascendente",
                 "descendente", "cronolog", "alfabetic"),
                verbo_1)
            if repetidos_antes_1 and campo_despues_1:
                conceptos.add("ordenar")
                conceptos.add("direccion_orden")
                conceptos.difference_update(
                    {"repetidas_fila", "repetido",
                     "repetidos_deja_uno", "quitar",
                     "agrupacion_clasica",
                     "extremo_grupo", "texto_tipo",
                     "total_clasico", "cada_grupo",
                     "por", "por_grupo", "duplicado"})
                break
        verbos_quitar_1 = tras_1(
            ("borrar", "borra", "quitar", "quita",
             "eliminar", "elimina"), neg_1 + 2)
        for verbo_1 in verbos_quitar_1:
            ordenar_antes_1 = entre_3(
                ("ordenar", "ordena", "ordenando",
                 "ordenarlas", "ordenarlos", "coloca",
                 "colocar", "clasifica", "clasificar"),
                neg_1, verbo_1)
            repetidos_despues_1 = tras_1(
                ("repetid", "duplicad"), verbo_1)
            if ordenar_antes_1 and repetidos_despues_1:
                conceptos.add("repetidas_fila")
                conceptos.add("repetidos_deja_uno")
                conceptos.difference_update(
                    {"ordenar", "direccion_orden",
                     "filas_incompletas",
                     "filas_en_blanco", "filtrar",
                     "filtro_fuerte", "filtro_quedarse"})
                break
        # Agrupar con medida clasica afirmado tras
        # resumir la columna entera negado es agrupar
        # de Trabajo; al reves, resumir la columna
        # entera afirmado tras agrupar negado sigue en
        # resumir una columna de R.
        verbos_agrupar_1 = tras_1(
            ("agrupa", "agrupar", "agrupando"),
            neg_1 + 2)
        for verbo_1 in verbos_agrupar_1:
            resumen_antes_1 = entre_3(
                ("resumir", "resumen", "resuma",
                 "resumirla", "resumirlo"), neg_1, verbo_1)
            medida_despues_1 = tras_1(
                ("sumando", "suma", "sumar", "contando",
                 "cuenta", "conteo", "total", "minimo",
                 "maximo", "primero", "ultimo",
                 "distintos", "distintas"), verbo_1)
            grupo_despues_1 = tras_1(
                ("por", "cada"), verbo_1)
            if (resumen_antes_1 and medida_despues_1
                    and grupo_despues_1):
                conceptos.add("agrupacion_clasica")
                conceptos.add("agrupar")
                conceptos.add("por_grupo")
                conceptos.add("total_clasico")
                conceptos.difference_update(
                    {"eliminar_columna", "resumir",
                     "resumir_columna", "calculo_fila",
                     "texto", "dispersion_llano",
                     "columna", "calculo",
                     "calculo_grupo", "dimension"})
                break
        verbos_resumir_1 = tras_1(
            ("resume", "resumir", "resumen"), neg_1 + 2)
        for verbo_1 in verbos_resumir_1:
            agrupar_antes_1 = entre_3(
                ("agrupar", "agrupa", "agrupando"),
                neg_1, verbo_1)
            columna_despues_1 = tras_1(
                ("columna", "entera", "media",
                 "cuartiles", "dispersion"), verbo_1)
            if agrupar_antes_1 and columna_despues_1:
                conceptos.add("resumir_columna")
                conceptos.add("dispersion_llano")
                conceptos.difference_update(
                    {"agrupacion_clasica", "agrupar",
                     "por_grupo", "cada_grupo",
                     "total_clasico", "eliminar_columna",
                     "calculo_fila"})
                break
        # Numerar las filas afirmado tras crear columna
        # con formula negado es numerar filas; al reves,
        # crear la columna calculada afirmado tras
        # numerar negado sigue en la calculadora.
        verbos_numerar_1 = tras_1(
            ("numera", "numerar", "numerando",
             "numeralas", "numeralos"), neg_1 + 2)
        for verbo_1 in verbos_numerar_1:
            formula_antes_1 = entre_3(
                ("formula", "formulas", "calculada",
                 "calculado"), neg_1, verbo_1)
            filas_despues_1 = tras_1(
                ("fila", "filas", "registro",
                 "registros", "orden", "correlativo",
                 "secuencial"), verbo_1)
            if formula_antes_1 and filas_despues_1:
                conceptos.add("numerar_filas")
                conceptos.difference_update(
                    {"ordenar", "direccion_orden",
                     "calculo_fila", "columna_nueva",
                     "nueva", "texto_tipo"})
                break
        verbos_crear_1 = tras_1(
            ("crea", "crear", "creando", "anade",
             "anadir", "pon", "poner"), neg_1 + 2)
        for verbo_1 in verbos_crear_1:
            numerar_antes_1 = entre_3(
                ("numerar", "numera", "numerando",
                 "numerarlas", "numerarlos"),
                neg_1, verbo_1)
            formula_despues_1 = tras_1(
                ("formula", "formulas", "calculada",
                 "calculado"), verbo_1)
            if numerar_antes_1 and formula_despues_1:
                conceptos.add("calculo_fila")
                conceptos.add("columna_nueva")
                conceptos.difference_update(
                    {"numerar_filas", "ordenar",
                     "direccion_orden"})
                break

    # -- el oficio manda sobre la palabra
    # suelta (las casillas en blanco se retiran en quitar
    # filas vacias y no en la calculadora, la abreviatura
    # a palabra entera en buscar y reemplazar y no en
    # agrupar, repetir el valor anterior donde falta un
    # campo en rellenar vacios y no en quitar repetidos,
    # las letras capitales en mayusculas, la operacion
    # dentro de la fila y la suma de sumandos de cada
    # registro en la calculadora y no en valor fijo ni
    # en agrupar, fusionar estudios en un unico efecto
    # en combinar estudios y no en regresion, la medida
    # que difiere entre dos grupos en comparar grupos y
    # no en la calculadora, el mismo sujeto al entrar y
    # al salir en comparar antes y despues, el cuartil
    # por grupo en agrupar con calculo y no en agrupar
    # clasico ni en resumir la columna, y el formato de
    # un NIF con la calidad negada en comprobar datos
    # sin nombrar lo negado). --

    # Filas sin ningun dato con cualquier verbo de
    # retirada: retirar, suprimir o quitar los registros
    # con todas las casillas en blanco es quitar filas
    # vacias y apaga el calculo por fila de paso; que
    # falte algun campo concreto sigue en incompletas.
    retirar_1 = afirmadas_4(
        ("retir", "suprim", "quit", "elimin", "borr",
         "descart", "fuera", "tir"))
    filas_2 = afirmadas_4(
        ("fila", "filas", "linea", "lineas", "registro",
         "registros", "ficha", "fichas"))
    blanco_total_1 = (
        (afirmadas_4(("todas", "todos"))
         and afirmadas_4(
             ("casilla", "casillas", "celda", "celdas",
              "columna", "columnas", "campo", "campos"))
         and afirmadas_4(
             ("blanco", "vacia", "vacias", "vacio",
              "vacios")))
        or cerca_9(
            ("completamente", "totalmente",
             "enteramente", "absolutamente"),
            ("blanco", "vacia", "vacias", "vacio",
             "vacios"), 4))
    if retirar_1 and filas_2 and blanco_total_1:
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas", "calculo_fila", "solo",
             "traer", "blanco"})

    # Abreviatura a palabra entera: donde ponga o dice
    # una forma corta, escribir la palabra con todas
    # sus letras, entera o desarrollada, o sustituir
    # una forma corta por una mas larga en contexto de
    # texto, es buscar y reemplazar y apaga agrupar de
    # paso, tambien con lo negado primero; contar que
    # palabras se repiten sigue en R y corregir una
    # casilla a mano, en cambiar valores.
    donde_1 = cerca_9(
        ("donde",),
        ("dice", "pone", "ponga", "escribio", "aparece",
         "trae", "viene"), 3)
    # El verbo afirmado tras la tarea negada no se
    # juzga con el alcance de la negacion, que lo
    # cubria de paso: manda su posicion y solo lo
    # niega la negacion pegada a el.
    def verbo_afirmado_1(raices):
        return [
            i for i in posiciones_3(raices)
            if not any(
                t in ("no", "sin", "ni", "nunca",
                      "tampoco", "jamas")
                for t in tokens[max(0, i - 2):i])]
    escribir_1 = verbo_afirmado_1(
        ("escrib", "pon", "poner",
         "sustitu", "reemplaz", "cambia", "cambiar",
         "desarroll"))
    todas_letras_1 = cerca_9(
        ("todas", "todos", "completa", "completo"),
        ("letra", "letras"), 3)
    entera_2 = afirmadas_4(
        ("entera", "entero", "completa", "completo",
         "desarrollada", "desarrollado", "extendida",
         "extendido"))
    contexto_texto_1 = posiciones_3(
        ("direccion", "direcciones", "apunte",
         "apuntes", "nombre", "nombres", "texto",
         "textos", "letra", "letras", "campo",
         "campos", "columna", "columnas", "calle",
         "calles", "nota", "notas", "listado",
         "listados", "ficha", "fichas"))
    forma_corta_1 = False
    for i_1 in verbo_afirmado_1(
            ("sustitu", "reemplaz", "cambia",
             "cambiar")):
        if (i_1 + 3 < len(tokens)
                and tokens[i_1 + 2] == "por"
                and tokens[i_1 + 1].isalpha()
                and len(tokens[i_1 + 1]) <= 4
                and len(tokens[i_1 + 3])
                > len(tokens[i_1 + 1])):
            forma_corta_1 = True
            break
    casilla_mano_2 = (
        afirmadas_4(("casilla", "celda"))
        and afirmadas_4(("concreta", "concreto",
                         "mano", "puntual"))
        and not todas_letras_1 and not entera_2)
    if (not casilla_mano_2
            and ((donde_1 and escribir_1
                  and (todas_letras_1 or entera_2))
                 or (forma_corta_1
                     and contexto_texto_1))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "cada_grupo", "por_grupo", "cada", "por",
             "palabras", "palabras_texto", "repetido",
             "redactar", "dimension"})

    # Rellenar con el valor anterior: donde falte un
    # campo, repetir, copiar o traer el de la fila
    # anterior o el de arriba es rellenar vacios y
    # apaga quitar repetidos de paso; dejar una sola
    # copia de las duplicadas sigue en quitar
    # repetidos y repetir pasos por cada grupo, en
    # repetir pasos.
    falta_2 = afirmadas_4(
        ("falte", "falta", "faltan", "vacio", "vacia",
         "vacios", "vacias", "hueco", "huecos",
         "blanco"))
    anterior_1 = afirmadas_4(
        ("anterior", "arriba", "precedente", "ultimo",
         "ultima", "conocido", "conocida"))
    repetir_valor_1 = afirmadas_4(
        ("repite", "repetir", "copia", "copiar",
         "trae", "traer", "arrastr", "rellen",
         "completa", "completar"))
    if falta_2 and anterior_1 and repetir_valor_1:
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"repetidas_fila", "repetido",
             "repetidos_deja_uno", "aparece",
             "dimension", "filas_incompletas",
             "filas_en_blanco"})

    # Caso del texto en llano: pasar a letras capitales,
    # en capitales o en caja alta o baja es poner
    # mayusculas o minusculas; quitar acentos y
    # recortar espacios siguen en sus piezas.
    caso_1 = (
        afirmadas_4(
            ("capitales", "mayuscula", "mayusculas",
             "minuscula", "minusculas"))
        or cerca_9(("caja",), ("alta", "baja"), 2)
        or cerca_9(
            ("letra", "letras"),
            ("capitales", "grande", "grandes",
             "pequena", "pequenas"), 3))
    if caso_1:
        conceptos.add("caso_mayusculas")
        conceptos.difference_update(
            {"convertir", "inicial_grande"})

    # Operacion dentro de la fila en columna nueva:
    # crear una columna con una medida mas, menos, por
    # o entre otra calculada fila a fila o en cada
    # registro, o con la suma de los sumandos
    # enumerados de cada registro, es la calculadora
    # de Trabajo y apaga valor fijo y agrupar de paso;
    # el mismo texto en todas las filas sigue en valor
    # fijo, la condicion en su pieza y sumar una
    # medida agrupando por grupo, en agrupar.
    columna_3 = afirmadas_4(("columna", "columnas"))
    operacion_3 = afirmadas_4(
        ("mas", "menos", "multiplic", "divid",
         "suma", "sumando", "resta", "restando",
         "diferencia", "cociente"))
    fila_a_fila_1 = (
        secuencia_4("fila", "a", "fila")
        or cerca_9(("por", "cada"),
                   ("fila", "filas", "registro",
                    "registros", "linea", "lineas"), 2)
        or afirmadas_4(("calculado", "calculada")))
    suma_sumandos_1 = False
    for i_1 in posiciones_3(("suma",)):
        resto_1 = tokens[i_1 + 1:i_1 + 9]
        if ("y" in resto_1 and "cada" in tokens[i_1:]
                and "por" not in tokens[i_1:]):
            suma_sumandos_1 = True
            break
    if (columna_3 and operacion_3
            and (fila_a_fila_1 or suma_sumandos_1)
            and "filas_a_columnas" not in conceptos
            and "columna_condicion" not in conceptos
            and not secuencia_4("en", "caso",
                                "contrario")):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.add("operacion_columnas")
        conceptos.difference_update(
            {"valor_fijo", "agrupacion_clasica",
             "total_clasico", "cada_grupo", "por_grupo",
             "cada", "por", "dimension"})

    # Sintesis de estudios: fusionar, combinar o
    # sintetizar lo hallado por distintos estudios o
    # ensayos en un unico efecto o resultado, con su
    # incertidumbre o margen, es combinar resultados
    # de varios estudios y apaga regresion de paso;
    # explicar una columna con otras sigue en
    # regresion y pegar columnas, en unir columnas.
    estudios_2 = afirmadas_4(
        ("estudio", "estudios", "ensayo", "ensayos",
         "investigacion", "investigaciones"))
    sintesis_2 = afirmadas_4(
        ("fusion", "combin", "sintetiz", "junt",
         "reun", "agrup"))
    unico_efecto_1 = (
        cerca_9(("unico", "unica", "solo", "sola"),
                ("efecto", "resultado", "resultados",
                 "numero", "cifra", "valor",
                 "estimacion"), 3)
        or afirmadas_4(("incertidumbre", "meta",
                        "metaanalisis"))
        or cerca_9(("margen",),
                   ("error", "incertidumbre"), 3))
    if estudios_2 and sintesis_2 and unico_efecto_1:
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"explicar", "agrupacion_clasica",
             "total_clasico", "por_grupo", "cada_grupo",
             "por", "dimension", "unir",
             "unir_columnas", "unir_textos", "apilar"})

    # Diferencia entre dos grupos: si una medida
    # difiere o hay diferencia entre dos grupos
    # nombrados, comprobando los supuestos o no, es
    # comparar grupos del banco R y apaga la
    # calculadora de paso; ajustar por una covariable
    # sigue en ANCOVA, mas de dos grupos en ANOVA,
    # grupos dentro de grupos en mixtos y la
    # diferencia dentro de cada fila, en la
    # calculadora.
    difiere_1 = afirmadas_4(
        ("difiere", "difieren", "diferencia",
         "diferencias", "distinto", "distinta"))
    entre_4 = afirmadas_4(("entre",))
    supuestos_1 = afirmadas_4(
        ("supuesto", "supuestos", "normalidad",
         "homogeneidad"))
    colectivo_1 = afirmadas_4(
        ("cliente", "clientes", "empleado",
         "empleados", "grupo", "grupos", "hombre",
         "hombres", "mujer", "mujeres", "nuevo",
         "nuevos", "veterano", "veteranos",
         "tratamiento", "control", "paciente",
         "pacientes", "alumno", "alumnos", "turno",
         "turnos", "persona", "personas"))
    dentro_fila_1 = (
        columna_3 and fila_a_fila_1)
    if (difiere_1 and entre_4
            and (supuestos_1 or colectivo_1)
            and not dentro_fila_1
            and "ajustar_ancova" not in conceptos
            and "mas_de_dos_grupos" not in conceptos
            and "varias_medidas_manova" not in conceptos
            and "manova" not in tokens
            and "grupos_dentro" not in conceptos):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.difference_update(
            {"calculo_fila", "ratio", "division_unidad",
             "rendimiento_unidad", "ratio_unidad",
             "nueva", "dimension", "comprobar",
             "columna_nueva", "operacion_columnas"})

    # Mismo sujeto en dos momentos: cada paciente,
    # persona o cliente medido al entrar y al salir,
    # al ingreso y al alta o al inicio y al final, con
    # cuanto vario, es comparar antes y despues y
    # apaga agrupar de paso; la proporcion de si que
    # cambia en los mismos casos sigue en McNemar y
    # comparar grupos distintos, en comparar grupos.
    pareja_momentos_1 = (
        (afirmadas_4(("entrar", "entrada", "ingreso",
                      "ingresar"))
         and afirmadas_4(("salir", "salida", "alta")))
        or (afirmadas_4(("inicio", "principio",
                         "antes", "primera", "primero"))
            and afirmadas_4(("fin", "final",
                             "despues", "ultima",
                             "ultimo"))))
    sujeto_1 = afirmadas_4(
        ("paciente", "pacientes", "persona",
         "personas", "cliente", "clientes", "alumno",
         "alumnos", "participante", "participantes",
         "caso", "casos", "mismo", "misma", "mismos",
         "mismas", "cada"))
    variacion_1 = afirmadas_4(
        ("vario", "varia", "variacion", "cambio",
         "cambia", "cambiaron", "diferencia",
         "cuanto", "mejora", "mejoro", "empeoro",
         "subio", "bajo", "medido", "medida",
         "medidos", "medidas"))
    proporcion_si_1 = (
        "proporcion_antes_despues" in conceptos
        or (afirmadas_4(("proporcion", "porcentaje"))
            and afirmadas_4(("si",))))
    if (pareja_momentos_1 and variacion_1
            and (sujeto_1
                 or afirmadas_4(("entrar", "ingreso")))
            and not proporcion_si_1):
        conceptos.add("antes_despues")
        conceptos.add("cambio_mismos")
        conceptos.difference_update(
            {"total_clasico", "cada", "cada_grupo",
             "agrupacion_clasica", "dos_grupos_distinto",
             "dimension"})

    # Cuartil por grupo, frontera: primer, segundo o
    # tercer cuartil, percentil o decil de una medida
    # dentro de cada grupo, en cada grupo o por grupo
    # es agrupar y resumir con calculo del banco R y
    # apaga agrupar clasico, primero/ultimo y resumir
    # la columna entera de paso; resumir la columna
    # entera con sus cuartiles sin grupo sigue en
    # resumir una columna y las medidas clasicas por
    # grupo, en agrupar de Trabajo.
    cuartil_1 = afirmadas_4(
        ("cuartil", "cuartiles", "percentil",
         "percentiles", "decil", "deciles"))
    grupo_4 = (
        afirmadas_4(("cada",))
        or cerca_9(
            ("por",),
            ("tienda", "oficina", "departamento",
             "sede", "ciudad", "comercial", "grupo",
             "categoria", "almacen", "sucursal",
             "delegacion", "centro", "zona", "mes",
             "ano"), 2))
    resumen_columna_1 = (
        cerca_9(("resume", "resumir", "resumen"),
                ("columna",), 4)
        or secuencia_4("columna", "entera"))
    if cuartil_1 and grupo_4 and not resumen_columna_1:
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "primero_ultimo_grupo", "extremo_grupo",
             "dispersion", "dispersion_llano",
             "resumir_columna", "cada_grupo",
             "por_grupo", "dimension", "cada", "por"})

    # Formato de identificacion: verificar que cada
    # NIF, CIF, DNI o NIE tenga tantos digitos y una
    # letra o su formato es comprobar datos y apaga
    # las reglas de calidad de paso, tambien cuando la
    # calidad viene negada en cualquier orden, sin
    # nombrar lo negado en el destino; las reglas de
    # negocio afirmadas siguen en comprobar calidad y
    # los primeros digitos segun Benford, en su pieza.
    ident_1 = afirmadas_4(
        ("nif", "cif", "dni", "nie", "iban",
         "matricula", "pasaporte"))
    formato_ident_1 = afirmadas_4(
        ("digito", "digitos", "letra", "letras",
         "formato", "patron", "longitud", "caracter",
         "caracteres"))
    comprobar_2 = afirmadas_4(
        ("verifica", "verificar", "comprueba",
         "comprobar", "revisa", "revisar", "valida",
         "validar", "mira", "mirar"))
    if (comprobar_2 and ident_1 and formato_ident_1
            and "benford" not in tokens):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "benford",
             "parte_del_texto", "numero",
             "numero_palabra", "reglas"})

    # -- el oficio manda sobre la palabra
    # suelta (las lineas sin contenido se retiran en
    # quitar filas vacias, la tarifa que valia en la
    # fecha en traer el valor vigente y no en el
    # historico, la parte del codigo antes del guion en
    # quedarse con una parte del texto y no en filtrar,
    # la fila por version con desde y hasta en
    # reconstruir el historico y no en conversion A/B,
    # el almanaque laboral en crear un calendario, el
    # coste con elaboraciones que cuelgan de otras en
    # coste de receta o producto, numerar las lineas
    # sin formula en numerar filas en ambos ordenes,
    # las mayusculas sin quitar acentos en poner
    # mayusculas sin nombrar lo negado y cambiar la
    # abreviatura sin contar palabras en buscar y
    # reemplazar y no en agrupar). --

    # Ausencia total en llano: retirar las filas,
    # lineas, renglones, registros o fichas sin
    # contenido, sin ningun dato o sin nada escrito
    # es quitar filas vacias y apaga incompletas de
    # paso; que falte un campo concreto, como el
    # telefono, sigue en quitar filas incompletas.
    retirar_2 = afirmadas_4(
        ("retir", "suprim", "quit", "elimin", "borr",
         "descart", "fuera", "tir", "sobr", "saca",
         "sacar"))
    registros_1 = afirmadas_4(
        ("fila", "filas", "linea", "lineas", "renglon",
         "renglones", "registro", "registros", "ficha",
         "fichas"))
    ausencia_1 = (
        cerca_9(("sin",),
                ("contenido", "nada", "dato", "datos",
                 "texto", "valor", "valores", "escrito"),
                3)
        or cerca_9(("ningun", "ninguna", "ninguno"),
                   ("dato", "datos", "contenido",
                    "valor", "valores"), 2)
        or cerca_9(("completamente", "totalmente",
                    "enteramente"),
                   ("vacia", "vacias", "vacio",
                    "vacios", "blanco", "contenido"), 4)
        or (cerca_9(("nada",), ("escrito", "dentro"), 3)
            and posiciones_3(("sin", "no"))))
    # Alguna casilla sin dato es incompleta, no
    # ausencia total: la ausencia manda solo cuando
    # es del registro entero.
    parcial_1 = cerca_9(
        ("alguna", "algun", "una", "un"),
        ("casilla", "casillas", "celda", "celdas",
         "campo", "campos", "columna", "columnas"), 2)
    if (retirar_2 and registros_1 and ausencia_1
            and not parcial_1):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas", "dimension",
             "quedarse", "filtro_quedarse", "blanco",
             "calculo_fila"})

    # Valor que regia en la fecha: traer, aplicar o
    # asignar la tarifa, el precio o el valor que
    # valia, regia o estaba en vigor en la fecha de
    # cada venta, tambien desde el historial, es
    # traer el valor vigente en la fecha y apaga el
    # historico de paso; reconstruir los cambios con
    # desde y hasta sigue en el historico y sacar el
    # mes de una fecha, en su pieza.
    valor_1 = afirmadas_4(
        ("tarifa", "tarifas", "precio", "precios",
         "valor", "valores", "tipo", "descuento",
         "importe", "cuota", "salario", "sueldo"))
    regia_1 = (
        afirmadas_4(
            ("valia", "valian", "regia", "regian",
             "vigente", "vigencia", "correspondia",
             "tocaba", "tenia", "tenian"))
        or secuencia_4("en", "vigor")
        or secuencia_4("en", "vigencia"))
    fecha_1 = afirmadas_4(("fecha", "dia", "momento"))
    if valor_1 and regia_1 and fecha_1:
        conceptos.add("vigente")
        conceptos.add("valor_vigente_llano")
        conceptos.difference_update(
            {"historico_cambios", "cada", "cada_grupo",
             "total_clasico", "agrupacion_clasica",
             "dimension", "traer"})

    # Parte de un texto por separador: quedarse con,
    # conservar o extraer la parte o el trozo de un
    # codigo o nombre que va antes o despues de un
    # guion, barra, espacio o arroba, o los primeros
    # caracteres, es quedarse con una parte del texto
    # y apaga filtrar de paso; quedarse con unas
    # filas sigue en filtrar, dividir en dos columnas
    # por el guion en dividir columna y sacar el mes
    # de la fecha, en su pieza.
    parte_2 = afirmadas_4(
        ("parte", "trozo", "fragmento", "pedazo"))
    separador_1 = afirmadas_4(
        ("guion", "barra", "arroba", "espacio",
         "punto", "coma", "parentesis", "corchete",
         "separador", "simbolo", "caracter",
         "caracteres"))
    antes_despues_1 = afirmadas_4(
        ("antes", "despues", "anterior", "posterior",
         "previo", "siguiente", "primero", "primeros",
         "ultimo", "ultimos", "inicio", "principio",
         "final"))
    quedarse_2 = afirmadas_4(
        ("quedarme", "quedarte", "quedarnos",
         "quedate", "quedarse", "quedando",
         "conserva", "conservar", "extrae", "extraer",
         "saca", "sacar", "deja", "dejar", "recorta",
         "recortar", "corta", "cortar", "toma",
         "tomar", "coge", "coger"))
    dividir_1 = (
        afirmadas_4(("divid", "partir", "separa",
                     "separar", "reparte", "repartir"))
        and afirmadas_4(("columna", "columnas",
                         "dos")))
    if (separador_1 and antes_despues_1
            and (parte_2 or quedarse_2)
            and not dividir_1):
        conceptos.add("parte_del_texto")
        conceptos.add("parte_texto")
        conceptos.difference_update(
            {"filtro_quedarse", "quedarse", "filtrar",
             "partir_texto", "grafico", "dimension",
             "clave", "antes", "calculo",
             "ratio_nombre", "ratio_unidad"})

    # Fila por version con vigencia: una fila por
    # version, estado o cambio con desde y hasta, con
    # su fecha de inicio y de fin o su vigencia, y
    # reconstruir los cambios a lo largo del tiempo,
    # es reconstruir el historico de cambios y apaga
    # la conversion A/B de paso; comparar que version
    # convierte mas sigue en A/B y el valor que regia
    # en la fecha, en traer el valor vigente.
    fila_por_2 = (
        cerca_9(("fila",), ("por",), 2)
        or cerca_9(("una", "un"), ("fila",), 2))
    version_1 = afirmadas_4(
        ("version", "versiones", "estado", "estados",
         "cambio", "cambios", "precio", "precios",
         "foto", "fotos", "tarifa", "tarifas"))
    vigencia_1 = (
        (posiciones_3(("desde",))
         and posiciones_3(("hasta",)))
        or (afirmadas_4(("inicio", "comienzo"))
            and afirmadas_4(("fin", "final")))
        or afirmadas_4(("vigencia", "vigencias")))
    reconstruir_1 = (
        afirmadas_4(("reconstru", "historico",
                     "historial"))
        and afirmadas_4(("cambio", "cambios",
                         "estado", "estados",
                         "version", "versiones"))
        and afirmadas_4(("tiempo", "fecha", "fechas",
                         "desde", "hasta",
                         "vigencia"))
        and not (valor_1 and regia_1 and fecha_1))
    if (fila_por_2 and version_1 and vigencia_1)\
            or reconstruir_1:
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"senal_ab", "version", "conversion",
             "convertir", "repetidas_fila", "repetido",
             "repetidos_deja_uno", "antes_despues",
             "cambio_mismos", "cada", "cada_grupo",
             "cada_categoria", "veces_cada",
             "total_clasico", "agrupacion_clasica",
             "vigente", "valor_vigente_llano",
             "dimension", "por"})

    # Almanaque de festivos: construir, crear,
    # generar o preparar el almanaque o calendario
    # laboral o de festivos, o necesitar el almanaque
    # de laborables, es crear un calendario y apaga
    # prever de paso; aplicar el almanaque para
    # marcar si una fecha es laborable sigue en
    # aplicar un calendario.
    almanaque_1 = afirmadas_4(
        ("almanaque", "calendario", "calendarios"))
    crear_1 = afirmadas_4(
        ("constru", "crea", "crear", "genera",
         "generar", "monta", "montar", "prepara",
         "preparar", "necesito", "necesita", "arma",
         "armar", "elabora", "elaborar", "haz"))
    festivos_1 = afirmadas_4(
        ("festivo", "festivos", "laboral",
         "laborables", "laborable", "habiles",
         "habil"))
    aplicar_1 = afirmadas_4(
        ("aplica", "aplicar", "marca", "marcar",
         "clasifica", "clasificar", "usa", "usar",
         "utiliza", "utilizar", "segun"))
    if (almanaque_1 and festivos_1
            and (crear_1
                 or afirmadas_4(("almanaque",)))
            and not (aplicar_1 and not crear_1)):
        conceptos.add("crear_calendario")
        conceptos.add("calendario")
        conceptos.difference_update(
            {"prever", "futuro", "futuro_temporal",
             "tendencia", "dimension"})

    # Coste anidado: el coste completo del menu,
    # plato, receta o producto sumando elaboraciones,
    # preparaciones o componentes que cuelgan de
    # otros, contienen otros o llevan subrecetas, es
    # calcular el coste de una receta o producto y
    # apaga agrupar de paso; sumar el coste agrupando
    # por sede sigue en agrupar, la jerarquia de
    # categorias en organigrama y los ingredientes a
    # comprar para fabricar, en necesidades.
    coste_1 = afirmadas_4(
        ("coste", "costo", "cuesta", "cuestan",
         "costar", "escandallo"))
    plato_1 = afirmadas_4(
        ("menu", "plato", "platos", "receta",
         "recetas", "producto", "productos",
         "degustacion", "fabricar", "fabricacion",
         "elaboracion", "elaboraciones",
         "preparacion", "preparaciones"))
    anidado_1 = (
        cerca_9(("cuelgan", "cuelga", "cuelguen"),
                ("otra", "otras", "otro", "otros"), 3)
        or cerca_9(
            ("contienen", "contiene", "llevan",
             "lleva", "incluyen", "incluye"),
            ("otro", "otros", "otra", "otras",
             "subreceta", "subrecetas", "elaboracion",
             "elaboraciones", "preparacion",
             "preparaciones", "componente",
             "componentes"), 4)
        or afirmadas_4(
            ("subreceta", "subrecetas",
             "subelaboracion", "subelaboraciones",
             "escandallo", "intermedia",
             "intermedias", "intermedio",
             "intermedios"))
        or cerca_9(
            ("elaboracion", "elaboraciones",
             "preparacion", "preparaciones",
             "componente", "componentes",
             "ingrediente", "ingredientes"),
            ("cuelgan", "contienen", "dentro"), 4))
    if coste_1 and plato_1 and anidado_1:
        conceptos.add("coste_receta")
        conceptos.difference_update(
            {"total_clasico", "agrupacion_clasica",
             "cada_grupo", "necesidades",
             "necesidades_compra",
             "dos_grupos_distinto", "comparar",
             "diferencia", "ratio_nombre",
             "dimension", "cada", "por"})

    # Numerar registros: numerar o enumerar las
    # filas, lineas, fichas o registros, o ponerles
    # numero correlativo, afirmado en cualquier orden
    # con la formula negada, es numerar filas y apaga
    # la columna nueva de la formula de paso; contar
    # cuantas lineas hay no es numerarlas.
    # El verbo afirmado tras la tarea negada no se
    # juzga con el alcance de la negacion, que lo
    # cubria de paso: solo lo niega la negacion
    # pegada a el.
    numerar_1 = [
        i for i in posiciones_3(
            ("numerar", "numera", "numeran",
             "numerando", "enumerar", "enumera",
             "enumeran", "correlativo",
             "correlativa"))
        if not any(
            t in ("no", "sin", "ni", "nunca",
                  "tampoco", "jamas")
            for t in tokens[max(0, i - 2):i])]
    if numerar_1 and (posiciones_3(
            ("fila", "filas", "linea", "lineas",
             "renglon", "renglones", "registro",
             "registros", "ficha", "fichas"))
            or afirmadas_4(
                ("cada", "orden", "listado",
                 "inventario"))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "operacion_columnas", "nueva",
             "dimension"})

    # Caso frente a acentos negados: pasar a
    # mayusculas o minusculas afirmado con quitar los
    # acentos o tildes negado en cualquier orden es
    # poner mayusculas o minusculas y apaga quitar
    # acentos, para que lo negado no se nombre; al
    # reves, quitar los acentos afirmado con el caso
    # negado sigue en quitar acentos. Lo negado es lo
    # que lleva la negacion pegada a su verbo, no lo
    # afirmado que viene despues en la frase.
    def negado_cerca_1(posiciones):
        return bool(posiciones) and all(
            any(t in ("no", "sin", "ni", "nunca",
                      "tampoco", "jamas")
                for t in tokens[max(0, i - 6):i])
            for i in posiciones)

    caso_pos_1 = posiciones_3(
        ("mayuscula", "mayusculas", "minuscula",
         "minusculas", "capitales"))
    acentos_pos_1 = posiciones_3(
        ("acento", "acentos", "tilde", "tildes"))
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"negado_cerca_1", "caso_pos_1", "acentos_pos_1"}
        }
    )
