"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_7"]


def aplicar_estructura_7(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_6 = contexto.get("afirmado_6")
    negadas_4 = contexto.get("negadas_4")
    cerca_15 = contexto.get("cerca_15")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_11 = contexto.get("calculadora_11")
    posiciones_3 = contexto.get("posiciones_3")
    imperativos_3 = contexto.get("imperativos_3")
    infinitivos_3 = contexto.get("infinitivos_3")
    # Pegar o anadir una tabla a otra: pegar,
    # anadir, agregar, adjuntar, juntar, unir o
    # cruzar la tabla de una cosa a o con la de
    # otra (la segunda tabla puede venir elidida),
    # por su clave (numero, codigo, clave o
    # referencia de) o trayendo las columnas de
    # las dos o de ambas, es unir dos tablas;
    # pegar dos textos en una sola columna sigue
    # en unir columnas, apilar una debajo de otra
    # en apilar y anadir una columna nueva en la
    # calculadora.
    verbo_pegar_1 = afirmado_6(
        ("pega", "pegar", "pegando", "anade",
         "anadir", "anadiendo", "agrega",
         "agregar", "adjunta", "adjuntar",
         "incorpora", "incorporar", "acopla",
         "junta", "juntar", "une", "unir",
         "cruza", "cruzar", "enlaza", "enlazar"))
    tabla_5 = afirmado_6(
        ("tabla", "tablas", "listado", "listados"))
    clave_6 = [
        i for i in afirmado_6(
            ("numero", "codigo", "clave",
             "referencia", "identificador"))
        if i + 1 < len(tokens)
        and tokens[i + 1] in ("de", "del")]
    elidida_1 = any(
        tokens[j] in ("a", "con")
        and tokens[j + 1] in ("la", "el", "los",
                              "las")
        and tokens[j + 2] in ("de", "del")
        for j in range(len(tokens) - 2)
        if tabla_5 and 0 < j - tabla_5[0] <= 8
        and j not in negadas_4)
    las_dos_1 = any(
        tokens[j] in ("las", "los")
        and tokens[j + 1] == "dos"
        and j not in negadas_4
        for j in range(len(tokens) - 1)) or\
        bool(afirmado_6(("ambas", "ambos", "otra",
                         "segunda", "segundo")))
    if (verbo_pegar_1 and tabla_5
            and cerca_15(verbo_pegar_1, tabla_5, 6)
            and (len(tabla_5) >= 2 or clave_6
                 or elidida_1 or las_dos_1)
            and not afirmado_6(
                ("debajo", "apila", "apilar",
                 "encima", "detras"))):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.add("otra_tabla")
        if clave_6:
            conceptos.add("clave")
        conceptos.difference_update(
            agrupar_8 | calculadora_11 | {
                "unir_textos", "unir_columnas",
                "juntar_en_celda", "apilar",
                "traer_dato", "buscar_otra",
                "traer_otra", "columna", "parecido",
                "casi_igual", "segmentar_variante",
                "tabla_cruzada"})

    # Curva ROC manda sobre supervivencia: la curva
    # ROC nombrada afirmada, o una puntuacion que
    # acierta distinguiendo dos clases (que
    # cancelan y que continuan, que se van y que
    # se quedan), es medir el acierto de una
    # puntuacion y no estimar el tiempo hasta que
    # cancelan; cuanto tardan en cancelar sin
    # puntuacion ni ROC sigue en supervivencia y
    # la ROC negada no enciende su pieza.
    roc_2 = afirmado_6(("roc",))
    puntuacion_2 = afirmado_6(
        ("puntuacion", "score", "marcador"))
    acierta_2 = afirmado_6(
        ("acierta", "aciertan", "acierto",
         "distingue", "distinguiendo", "discrimina",
         "discriminando", "separa", "separando"))
    if roc_2 or (
            puntuacion_2 and acierta_2
            and cerca_15(puntuacion_2, acierta_2, 6)):
        conceptos.add("curva_roc")
        conceptos.difference_update(
            agrupar_8 | calculadora_11 | {
                "supervivencia", "tarda_irse",
                "tiempo_hasta_suceso", "filtrar",
                "filtro_quedarse", "quedarse",
                "solo", "umbral", "probabilidad",
                "causa_binario", "dimension",
                "ratio_nombre"})
    elif posiciones_3(("roc",)) and not roc_2:
        conceptos.difference_update({"curva_roc"})

    # Cuantos hacen falta por grupo para detectar
    # un efecto: cuantos o cuantas personas hacen
    # falta o se necesitan en cada grupo o por
    # grupo para detectar una mejora, diferencia
    # o efecto de un tamano, o con la potencia
    # nombrada, es el tamano de muestra de la
    # potencia (banco R); cuantos hay en cada
    # grupo sigue en agrupar, cuanta muestra para
    # auditar en auditoria y cuantos faltan para
    # completar un pedido en su pieza.
    cuantos_1 = afirmado_6(
        ("cuantos", "cuantas", "cuanta",
         "cuanto"))
    hacen_falta_3 = cerca_15(
        afirmado_6(("hacen", "hace")),
        afirmado_6(("falta",)), 2) or\
        bool(afirmado_6(
            ("necesito", "necesitan", "necesita",
             "necesitamos", "reclutar",
             "reclutamos")))
    grupo_9 = afirmado_6(("grupo", "grupos"))
    detectar_5 = afirmado_6(
        ("detectar", "detecta", "ver",
         "comprobar", "observar"))
    efecto_5 = afirmado_6(
        ("mejora", "diferencia", "efecto",
         "cambio", "potencia"))
    if (cuantos_1 and hacen_falta_3
            and (grupo_9 or afirmado_6(("potencia",)))
            and ((detectar_5 and efecto_5
                  and cerca_15(detectar_5,
                              efecto_5, 6))
                 or afirmado_6(("potencia",)))
            and not afirmado_6(
                ("auditar", "auditoria", "pedido",
                 "completar"))):
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            agrupar_8 | calculadora_11 | {
                "muestra_auditoria", "falta",
                "falta_cobrar", "dimension",
                "grupo", "mejor", "nueva",
                "comprobar", "calidad"})

    # Negacion de rellenar sin la palabra vacios:
    # rellenar solo dentro del alcance negado (sin
    # rellenar los huecos o los blancos, no
    # rellenes) y sin rellenar afirmado fuera no
    # enciende rellenar vacios, para que lo
    # afirmado mande en ambos ordenes y lo negado
    # no se nombre. Simetrico: quitar duplicados
    # o repetidos solo negado y sin afirmarlo no
    # enciende quitar duplicados. Rellenar los
    # huecos afirmado sigue en rellenar vacios y
    # dejar una sola copia de cada repetida
    # afirmado en quitar duplicados.
    # La negacion de tarea es sin o no rellenar los
    # huecos, los blancos o los vacios; las
    # casillas o los huecos sin rellenar son el
    # hueco descrito, no la tarea negada, y
    # completarlas o escribir en ellos afirmado
    # sigue en rellenar vacios.
    rellenar_negado_1 = any(
        tokens[i] in ("rellenar", "rellena",
                      "rellenes", "rellene")
        and i > 0
        and tokens[i - 1] in ("sin", "no", "ni")
        and i + 2 < len(tokens)
        and tokens[i + 1] in ("los", "las", "el",
                              "la", "ningun",
                              "ninguna", "nada")
        and tokens[i + 2] in ("huecos", "hueco",
                              "blancos", "blanco",
                              "vacios", "vacio",
                              "vacias", "celdas",
                              "casillas")
        for i in range(len(tokens)))
    if rellenar_negado_1 and not afirmado_6(
            ("rellenar", "rellena", "rellenando",
             "rellenes", "rellene")):
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})
    # Rellenar los huecos afirmado: los huecos que
    # se rellenan no son espacios sobrantes del
    # texto, aunque quitar duplicados venga negado
    # delante; los huecos que faltan por rellenar
    # entre combinaciones siguen en generar las
    # combinaciones esperadas.
    if afirmado_6(("rellenar", "rellena",
                   "rellenando")) and afirmado_6(
            ("huecos", "hueco", "blancos",
             "vacios", "vacio", "vacias"))\
            and not afirmado_6(
                ("combinaciones", "esperadas",
                 "esperados")):
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"espacios_sobrantes"})
    duplicado_pos_1 = posiciones_3(
        ("duplicado", "duplicados", "repetida",
         "repetidas", "repetido", "repetidos"))
    if duplicado_pos_1 and not afirmado_6(
            ("duplicado", "duplicados", "repetida",
             "repetidas", "repetido",
             "repetidos")):
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno", "repetido"})

    # -- la estructura manda sobre la
    # palabra suelta (los dias exactos entre la
    # fecha de alta y la de baja son calcular con
    # fechas y no estimar el tiempo hasta un
    # suceso por la palabra baja, pasar a litros
    # las cantidades que vienen en galones es
    # convertir unidades aunque no se nombre la
    # pieza, y cuantas hay que revisar en la
    # muestra de auditoria para detectar errores
    # es la muestra de auditoria y no ver las
    # filas con errores por la palabra errores).
    # --
    calculadora_12 = calculadora_11

    # Alcance de la negacion sobre el sintagma
    # entero, con los imperativos de estas familias
    # anadidos para que lo afirmado en contraste
    # corte el alcance en ambos ordenes (sin
    # convertir ninguna unidad, usa la
    # calculadora; sin ver las filas con errores,
    # calcula la muestra).
    imperativos_4 = imperativos_3 + (
        "pasa", "pasame", "convierte", "expresa",
        "transforma", "calcula", "estima", "revisa",
        "ensename", "muestrame", "mira", "audita",
        "resta", "saca")
    infinitivos_4 = infinitivos_3 + (
        "pasar", "convertir", "expresar",
        "transformar", "calcular", "estimar",
        "revisar", "auditar", "mostrar", "ensenar",
        "mirar", "ver", "restar")
    negadas_5 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        if token == "no" and i > 0 and\
                tokens[i - 1] == "que" and not (
                    i + 1 < len(tokens)
                    and tokens[i + 1] in (
                        imperativos_4 + infinitivos_4
                        + ("se", "hay", "toca", "me",
                           "lo", "la", "los", "las",
                           "le", "les", "nos", "de",
                           "a", "para"))):
            continue
        for j in range(i + 1,
                       min(len(tokens), i + 15)):
            if j > i + 1 and any(
                    tokens[j] == verbo
                    or (tokens[j].startswith(verbo)
                        and tokens[j][len(verbo):] in (
                            "me", "lo", "la", "los",
                            "las", "le", "les", "nos"))
                    for verbo in imperativos_4):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_4 and tokens[j - 1]\
                    not in ("quiero", "busco",
                            "necesito", "prefiero",
                            "sin", "no", "ni", "de",
                            "a", "para", "que", "si",
                            "toca", "hay"):
                break
            if j > i + 2 and tokens[j] in (
                    "cuantos", "cuantas", "cuanto",
                    "cuanta"):
                # La pregunta afirmada en contraste
                # corta el alcance: sin ver las
                # filas con errores, cuantas hay que
                # revisar en la muestra.
                break
            if j > i + 3 and tokens[j] == "con"\
                    and j + 2 < len(tokens)\
                    and tokens[j + 1] in ("la", "el")\
                    and tokens[j + 2] == "calculadora":
                # La herramienta afirmada en
                # contraste corta el alcance: sin
                # convertir ninguna unidad, con la
                # calculadora calcula el consumo.
                break
            negadas_5.add(j)

    def afirmado_7(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_5]

    def exacto_2(palabras):
        return [i for i, token in enumerate(tokens)
                if token in palabras
                and i not in negadas_5]

    def cerca_16(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    herramienta_3 = afirmado_7(("calculadora",))

    # La calculadora nombrada afirmada manda en
    # la suya, tambien en contraste tras una
    # negacion (sin convertir ninguna unidad,
    # con la calculadora calcula el precio): lo
    # negado delante no la apaga ni se nombra.
    if herramienta_3:
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            agrupar_8 | {
                "convertir_unidades", "conversion",
                "senal_ab", "ab_resultado",
                "convertir", "operar_valores",
                "corregir_celda"})

    # Dias exactos entre dos fechas: dias con
    # entre y dos fechas nombradas (la segunda
    # puede venir elidida, la fecha de alta y la
    # de baja) o dos hitos de fecha, o la
    # diferencia o resta de dos fechas, sin
    # estimacion afirmada del tiempo hasta un
    # suceso, es calcular con fechas; cuanto
    # tardan en darse de baja contando a los que
    # siguen sigue en supervivencia y los dias
    # que quedan hasta el vencimiento en
    # vencimientos.
    dias_3 = exacto_2(("dia", "dias"))
    entre_5 = exacto_2(("entre",))
    fecha_5 = afirmado_7(("fecha", "fechas"))
    hitos_1 = afirmado_7(
        ("alta", "baja", "entrada", "salida",
         "pedido", "entrega", "inicio", "fin",
         "apertura", "cierre", "compra", "venta",
         "ingreso", "egreso", "emision",
         "vencimiento", "nacimiento", "defuncion",
         "contratacion", "despido", "llegada",
         "partida", "reserva", "cancelacion"))
    elidida_2 = any(
        tokens[j] in ("la", "el")
        and tokens[j + 1] in ("de", "del")
        and j not in negadas_5
        and fecha_5 and 0 < j - fecha_5[0] <= 8
        for j in range(len(tokens) - 1))
    dos_fechas_1 = (len(fecha_5) >= 2
                    or (fecha_5 and elidida_2)
                    or (fecha_5 and len(hitos_1) >= 2)
                    or len(hitos_1) >= 2)
    diferencia_2 = afirmado_7(
        ("diferencia", "resta", "restar",
         "restando", "transcurridos",
         "transcurridas", "transcurrido"))
    estimacion_1 = afirmado_7(
        ("estima", "estimar", "estimando",
         "probabilidad", "supervivencia")) or\
        cerca_16(afirmado_7(("contando",)),
                afirmado_7(("siguen", "quedan",
                            "activos", "activas")), 5)
    if ((dias_3 and entre_5 and dos_fechas_1)
            or (diferencia_2 and fecha_5
                and dos_fechas_1
                and cerca_16(diferencia_2, fecha_5,
                            8)))\
            and not estimacion_1\
            and not herramienta_3:
        conceptos.add("dias_entre")
        conceptos.add("fechas_operacion")
        conceptos.difference_update(
            agrupar_8 | calculadora_12 | {
                "supervivencia", "tarda_irse",
                "tiempo_hasta_suceso", "tarda",
                "vencimiento", "baja", "parte_fecha",
                "columna_condicion"})
    elif (dias_3 or fecha_5) and estimacion_1:
        # Dias entre fechas solo de paso o negados
        # con la estimacion afirmada: manda
        # supervivencia y lo negado no se nombra.
        if not (dias_3 and entre_5 and dos_fechas_1):
            conceptos.difference_update(
                {"dias_entre", "fechas_operacion"})

    # Convertir unidades sin nombrar la pieza:
    # dos unidades distintas afirmadas de un
    # lexico amplio de oficio (volumen incluido
    # galones y barriles, masa, longitud,
    # superficie, tiempo, energia, temperatura
    # y moneda) con verbo de conversion
    # afirmado o con el patron de o en unidad a
    # o en unidad, o vienen en una y se necesitan
    # en otra; tambien el destino unico con la
    # cantidad o medida afirmada. Pasar a
    # mayusculas o texto a numero sigue en
    # cambiar el tipo, una cantidad por unidad
    # sin conversion en la calculadora y la
    # calculadora nombrada manda en la suya.
    unidades_7 = {
        "litro", "litros", "mililitro",
        "mililitros", "centilitro", "centilitros",
        "galon", "galones", "barril", "barriles",
        "kilo", "kilos", "kilogramo", "kilogramos",
        "gramo", "gramos", "miligramo",
        "miligramos", "tonelada", "toneladas",
        "libra", "libras", "onza", "onzas",
        "quintal", "quintales", "metro", "metros",
        "centimetro", "centimetros", "milimetro",
        "milimetros", "kilometro", "kilometros",
        "milla", "millas", "yarda", "yardas",
        "pie", "pies", "pulgada", "pulgadas",
        "legua", "leguas", "hectarea", "hectareas",
        "acre", "acres", "hora", "horas",
        "minuto", "minutos", "segundo",
        "segundos", "kilovatio", "kilovatios",
        "vatio", "vatios", "julio", "julios",
        "caloria", "calorias", "euro", "euros",
        "dolar", "dolares", "yen", "yenes"}
    pos_unidades_2 = [
        i for i, token in enumerate(tokens)
        if token in unidades_7
        and i not in negadas_5]
    distintas_2 = {
        tokens[i].rstrip("s") for i in pos_unidades_2}
    verbo_unidades_2 = [
        i for i in afirmado_7(
            ("convierte", "convertir",
             "convirtiendo", "expresa", "expresar",
             "transforma", "transformar", "cambia",
             "cambiar"))
        ] + exacto_2(
            ("pasa", "pasar", "pasame", "pasalos",
             "pasalas", "pasarlo", "pasarla",
             "pasarlos", "pasarlas"))
    patron_1 = any(
        tokens[i - 1] in ("de", "en", "a", "desde")
        and any(tokens[j - 1] in ("a", "en")
                for j in pos_unidades_2 if j > i)
        for i in pos_unidades_2 if i > 0)
    vienen_1 = afirmado_7(
        ("vienen", "viene", "estan", "esta",
         "expresadas", "expresados", "llegan",
         "llega")) and afirmado_7(
        ("necesito", "necesita", "necesitamos",
         "quiero", "queremos", "pide", "piden",
         "pedimos"))
    destino_unico_1 = any(
        tokens[i - 1] in ("a", "en")
        for i in pos_unidades_2 if i > 0) and\
        bool(afirmado_7(
            ("cantidad", "cantidades", "medida",
             "medidas", "valor", "valores", "peso",
             "pesos", "volumen", "distancia",
             "distancias", "importe", "importes",
             "consumo", "capacidad")))
    if (pos_unidades_2
            and verbo_unidades_2
            and cerca_16(verbo_unidades_2,
                        pos_unidades_2, 8)
            and (len(distintas_2) >= 2
                 or destino_unico_1)
            and not herramienta_3
            and not afirmado_7(
                ("mayusculas", "minusculas",
                 "texto", "numero", "numeros",
                 "fecha", "fechas")))\
            or (len(distintas_2) >= 2
                and (patron_1 or vienen_1)
                and not herramienta_3
                and not afirmado_7(
                    ("mayusculas", "minusculas",
                     "texto", "numero", "numeros"))):
        conceptos.add("convertir_unidades")
        conceptos.difference_update(
            agrupar_8 | calculadora_12 | {
                "conversion", "convertir",
                "como_texto", "a_numero",
                "cambiado_desde", "peso",
                "total_clasico"})
    elif pos_unidades_2 == []\
            and any(token in unidades_7
                    for token in tokens):
        # Unidades solo negadas con lo afirmado en
        # contraste: lo negado no se nombra, y el
        # convertir negado no es la conversion de
        # una variante A/B.
        conceptos.difference_update(
            {"convertir_unidades", "conversion",
             "senal_ab", "ab_resultado",
             "convertir"})

    # Tamano de la muestra de auditoria:
    # auditoria afirmada con cuantos o cuantas
    # hay que, tengo que o debo revisar, mostrar
    # o examinar, con la muestra nombrada o para
    # auditar, detectar errores o concluir, es
    # calcular la muestra de auditoria y no ver
    # las filas con errores por la palabra
    # errores. Ensenar las filas con errores sin
    # auditoria ni tamano sigue en ver filas con
    # errores y cuantos hacen falta por grupo
    # para detectar una mejora en la potencia.
    auditoria_1 = afirmado_7(
        ("auditoria", "auditar", "auditor",
         "auditora", "auditores"))
    muestra_3 = afirmado_7(("muestra", "muestras"))
    cuantos_2 = exacto_2(
        ("cuantos", "cuantas", "cuanto",
         "cuanta"))
    revisar_2 = afirmado_7(
        ("revisar", "revisa", "mostrar",
         "muestro", "mostramos", "examinar",
         "inspeccionar", "comprobar",
         "compruebo"))
    obligacion_1 = cerca_16(
        afirmado_7(("hay", "tengo", "tenemos",
                    "debo", "debemos", "toca",
                    "necesito", "necesitamos")),
        exacto_2(("que",)), 2) or\
        bool(exacto_2(("debo", "debemos", "toca")))
    if (auditoria_1 and cuantos_2 and revisar_2
            and (muestra_3 or obligacion_1
                 or afirmado_7(
                     ("errores", "error",
                      "concluir", "concluyo",
                      "conclusion")))):
        conceptos.add("muestra_auditoria")
        conceptos.difference_update(
            agrupar_8 | calculadora_12 | {
                "ver_errores", "quitar_errores",
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "tamano_muestra",
                "muestra", "buscar", "dimension"})
    elif (not auditoria_1 and not muestra_3
            and posiciones_3(
                ("auditoria", "auditar",
                 "muestra"))):
        # Muestra de auditoria solo negada con lo
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"muestra_auditoria"})

    # -- la estructura manda sobre la
    # palabra suelta (suprimir los renglones en
    # blanco es quitar filas vacias aunque no se
    # diga filas ni vacias, escribir un valor en
    # las celdas sin un campo es rellenar vacios y
    # no redactar, el bosque aleatorio nombrado
    # para predecir manda sobre el de cada cliente
    # que agrupa de paso, comparar una medida
    # central entre dos grupos definidos es
    # comparar grupos y no resumir una columna,
    # que un aparato concuerde con el de
    # referencia midiendo a las mismas personas es
    # si concuerdan dos metodos y no comparar
    # contra una referencia, y la nota mas pequena
    # de cada clase es el minimo clasico de
    # agrupar en Trabajo y no contar valores en
    # R). --
    calculadora_13 = calculadora_12

    # Alcance de la negacion sobre el sintagma
    # entero, con los imperativos de estas familias
    # anadidos y la pregunta afirmada en contraste
    # cortando el alcance (sin contar valores,
    # cual es la nota mas pequena de cada clase).
    # El sin descriptor (celdas sin provincia,
    # clientes sin tarjeta) no niega la tarea: esas
    # estructuras se leen por su forma.
    imperativos_5 = imperativos_4 + (
        "suprime", "elimina", "borra", "retira",
        "quita", "rellena", "escribe", "pon",
        "anota", "completa", "redacta", "predice",
        "agrupa", "compara", "resume", "mide",
        "cuenta", "busca", "deja", "descarta",
        "aparta", "clasifica", "pronostica")
    infinitivos_5 = infinitivos_4 + (
        "suprimir", "eliminar", "borrar", "retirar",
        "quitar", "rellenar", "escribir", "poner",
        "anotar", "completar", "redactar", "predecir",
        "agrupar", "comparar", "resumir", "medir",
        "contar", "buscar", "concordar", "descartar",
        "apartar", "clasificar", "pronosticar")
    negadas_6 = set()
    negadas_fuertes_1 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        if token == "no" and i > 0 and\
                tokens[i - 1] == "que" and not (
                    i + 1 < len(tokens)
                    and tokens[i + 1] in (
                        imperativos_5 + infinitivos_5
                        + ("se", "hay", "toca", "me",
                           "lo", "la", "los", "las",
                           "le", "les", "nos", "de",
                           "a", "para"))):
            continue
        for j in range(i + 1,
                       min(len(tokens), i + 15)):
            if j > i + 1 and any(
                    tokens[j] == verbo
                    or (tokens[j].startswith(verbo)
                        and tokens[j][len(verbo):] in (
                            "me", "lo", "la", "los",
                            "las", "le", "les", "nos"))
                    for verbo in imperativos_5):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_5 and tokens[j - 1]\
                    not in ("quiero", "busco",
                            "necesito", "prefiero",
                            "sin", "no", "ni", "de",
                            "a", "para", "que", "si",
                            "toca", "hay"):
                break
            if j > i + 2 and tokens[j] in (
                    "cuantos", "cuantas", "cuanto",
                    "cuanta", "cual", "cuales",
                    "donde", "cuando", "quien",
                    "quienes"):
                # La pregunta afirmada en contraste
                # corta el alcance: sin contar
                # valores, cual es la nota mas
                # pequena de cada clase.
                break
            if j > i + 3 and tokens[j] == "con"\
                    and j + 2 < len(tokens)\
                    and tokens[j + 1] in ("la", "el")\
                    and tokens[j + 2] == "calculadora":
                break
            negadas_6.add(j)
            # Negacion de tarea (sin + infinitivo o
            # ninguna, no, ni) frente a sin
            # descriptor (sin provincia, sin
            # tarjeta): solo la primera niega de
            # verdad lo que sigue.
            if token != "sin" or (
                    i + 1 < len(tokens)
                    and (tokens[i + 1] in infinitivos_5
                         or tokens[i + 1] in (
                             "ningun", "ninguna",
                             "nada", "de", "que"))):
                negadas_fuertes_1.add(j)

    def afirmado_8(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_6]

    def exacto_3(palabras):
        return [i for i, token in enumerate(tokens)
                if token in palabras
                and i not in negadas_6]

    def cerca_17(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    herramienta_4 = afirmado_8(("calculadora",))
    if herramienta_4:
        # La calculadora nombrada afirmada manda
        # en la suya, tambien en contraste.
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            agrupar_8 | {
                "convertir_unidades", "conversion",
                "senal_ab", "ab_resultado",
                "convertir", "operar_valores",
                "corregir_celda", "extremo_grupo",
                "rellenar_escribe"})

    # Quitar renglones o filas en blanco: verbo de
    # quitar afirmado con sustantivo de fila y en
    # blanco, vacias o sin nada junto a el, sin
    # estructura de fila incompleta afirmada, es
    # quitar filas vacias. Descartar fichas a las
    # que les falta un dato sigue en quitar filas
    # incompletas y rellenar los huecos en
    # rellenar vacios.
    verbo_quitar_1 = afirmado_8(
        ("suprim", "elimin", "borr", "retir",
         "quit", "descart")) + exacto_3(
        ("aparta", "apartar", "apartando",
         "aparten"))
    fila_7 = afirmado_8(
        ("renglon", "fila", "linea", "registro"))
    blanco_2 = afirmado_8(("blanc", "vaci"))
    sin_nada_1 = any(
        tokens[i] == "sin"
        and i + 1 < len(tokens)
        and tokens[i + 1] in (
            "nada", "contenido", "escribir",
            "ningun", "ninguna")
        and cerca_17([i], fila_7, 4)
        for i in range(len(tokens)))
    incompleta_1 = bool(
        afirmado_8(("falta", "faltan", "falte",
                    "obligatori", "ausente",
                    "incomplet"))) or bool(
        cerca_17(afirmado_8(("celda", "casilla")),
                afirmado_8(("blanc", "vaci")), 3)
        and not afirmado_8(
            ("completamente", "totalmente",
             "enteras", "enteros")))
    if (verbo_quitar_1 and fila_7
            and cerca_17(verbo_quitar_1, fila_7, 6)
            and ((blanco_2
                  and cerca_17(blanco_2, fila_7, 4))
                 or sin_nada_1)
            and not incompleta_1
            and not herramienta_4):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"rellenar_escribe", "filas_incompletas",
             "blanco"})
    elif (posiciones_3(("renglon", "fila", "linea",
                         "registro"))
            and posiciones_3(("blanc", "vaci"))
            and not verbo_quitar_1
            and all(i in negadas_fuertes_1
                    for i in posiciones_3(
                        ("renglon", "fila", "linea",
                         "registro", "blanc",
                         "vaci")))):
        # Filas en blanco solo negadas con lo
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"filas_en_blanco"})

    # Escribir un valor en las celdas sin un
    # campo: celda o casilla sin un campo, vacia
    # o en blanco, con verbo de escribir afirmado
    # y un valor que poner, es rellenar vacios.
    # Escribir un informe con las cifras sigue en
    # escribir texto con cifras y corregir solo
    # un dato concreto en cambiar un unico valor.
    celda_2 = posiciones_3(("celda", "casilla"))
    sin_campo_1 = any(
        tokens[i] == "sin"
        and i + 1 < len(tokens)
        and tokens[i + 1] not in (
            "rellenar", "escribir", "ningun",
            "ninguna", "nada", "de", "que", "la",
            "el", "los", "las", "un", "una")
        and any(0 <= i - j <= 4
                and j not in negadas_fuertes_1
                for j in celda_2)
        for i in range(len(tokens)))
    celda_vacia_1 = bool(
        celda_2 and cerca_17(
            [j for j in celda_2
             if j not in negadas_fuertes_1],
            posiciones_3(("blanc", "vaci")),
            4))
    verbo_escribe_1 = afirmado_8(
        ("escrib", "anot", "registr",
         "rellen")) + exacto_3(
        ("pon", "pone", "ponle", "ponme",
         "completa", "completar", "completando",
         "completen"))
    informe_1 = afirmado_8(
        ("informe", "informes", "parrafo",
         "texto", "redacta", "redactar",
         "redactando"))
    if (celda_2 and (sin_campo_1 or celda_vacia_1)
            and verbo_escribe_1
            and not informe_1
            and not herramienta_4):
        conceptos.add("rellenar_escribe")
        conceptos.add("rellenar")
        conceptos.difference_update(
            {"redactar", "texto", "texto_con_cifras",
             "filas_en_blanco", "blanco"})
    elif (celda_2 and informe_1
            and not verbo_escribe_1):
        # Celdas vacias solo negadas con el informe
        # afirmado: lo negado no se nombra.
        conceptos.difference_update(
            {"rellenar_escribe", "rellenar"})

    # Metodo de prevision nombrado manda sobre
    # agrupar de paso: bosque aleatorio afirmado
    # para predecir, estimar o clasificar es
    # predecir con bosque aleatorio, aunque se
    # nombre de cada cliente. Agrupar el gasto de
    # cada cliente por sucursal sigue en agrupar
    # y predecir con una regresion en regresion.
    bosque_1 = afirmado_8(("bosque", "bosques")) or\
        cerca_17(afirmado_8(("random",)),
                afirmado_8(("forest",)), 1)
    prever_1 = afirmado_8(
        ("predic", "predec", "pronostic", "estim",
         "clasific", "prever", "prev"))
    if bosque_1 and (prever_1 or cerca_17(
            exacto_3(("con",)), bosque_1, 3)
            or afirmado_8(("arbol",))):
        conceptos.add("bosque_aleatorio")
        conceptos.difference_update(
            agrupar_8 | calculadora_13 | {
                "arbol_reglas", "clasificar",
                "calculo", "valor_central"})
    elif (posiciones_3(("bosque", "bosques"))
            and not bosque_1
            and all(i in negadas_fuertes_1
                    for i in posiciones_3(
                        ("bosque", "bosques")))):
        # Bosque solo negado con lo afirmado en
        # contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"bosque_aleatorio"})

    # Comparar una medida entre dos grupos
    # definidos: comparar afirmado con entre y
    # dos grupos en la frase (con X y sin X, X y
    # Y tras entre, las dos sucursales), aunque la
    # medida sea central, es comparar grupos.
    # Resumir el gasto medio sin entre ni dos
    # grupos sigue en resumir una columna, mas de
    # dos grupos en ANOVA y antes y despues en
    # los mismos en pareadas.
    comparar_2 = afirmado_8(
        ("compar", "diferenci", "difier"))
    entre_6 = exacto_3(("entre",))
    con_sin_2 = any(
        tokens[i] == "con"
        and i + 1 < len(tokens)
        and any(tokens[j] == "sin"
                and j + 1 < len(tokens)
                and tokens[j + 1] == tokens[i + 1]
                for j in range(i + 2, len(tokens)))
        for i in range(len(tokens)))
    colectivo_5 = afirmado_8(
        ("hombres", "mujeres", "ninos", "ninas",
         "adultos", "clientes", "socios",
         "pacientes", "alumnos", "empleados",
         "proveedores", "tiendas", "sucursales",
         "equipos", "grupos", "turnos", "zonas",
         "canales", "marcas", "regiones",
         "ciudades", "clases", "cursos",
         "departamentos", "comerciales",
         "vendedores", "almacenes", "oficinas",
         "delegaciones", "familias", "productos",
         "centros", "plantas", "lineas", "sedes",
         "paises", "personas", "hogares"))
    entre_y_1 = any(
        any(tokens[j] == "y"
            for j in range(i + 2,
                           min(len(tokens), i + 8)))
        and cerca_17([i], colectivo_5, 8)
        for i in entre_6)
    dos_colectivo_1 = cerca_17(
        exacto_3(("dos",)),
        afirmado_8(
            ("sucursal", "tienda", "grupo", "equipo",
             "turno", "linea", "zona", "sede",
             "departament", "canal", "marca",
             "region", "ciudad", "pais", "clase",
             "curso", "proveedor", "comercial",
             "vendedor", "almacen", "oficina",
             "delegacion", "familia", "producto",
             "cliente", "centro", "planta")),
        3)
    antes_despues_2 = bool(
        exacto_3(("antes",))
        and exacto_3(("despues",)))
    mas_de_dos_1 = bool(
        (afirmado_8(("tres", "cuatro", "cinco",
                     "varios", "varias"))
         and (afirmado_8(("grupo", "grupos"))
              or colectivo_5))
        or afirmado_8(("anova",))
        or any(tokens[i:i + 3] == ["mas", "de", "dos"]
               and i not in negadas_6
               for i in range(len(tokens) - 2)))
    if (comparar_2 and entre_6
            and (con_sin_2 or entre_y_1
                 or dos_colectivo_1)
            and not antes_despues_2
            and not mas_de_dos_1
            and not afirmado_8(
                ("concuerd", "concord"))):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.difference_update(
            {"valor_central", "resumir_columna",
             "calculo"})
    elif (posiciones_3(("compar",))
            and not comparar_2
            and all(i in negadas_fuertes_1
                    for i in posiciones_3(
                        ("compar",)))):
        # Comparar solo negado con lo afirmado en
        # contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"dos_grupos_distinto", "comparar"})

    # Concordancia entre dos aparatos o metodos
    # en los mismos: que uno concuerde con el de
    # referencia o con el antiguo midiendo a las
    # mismas personas o muestras es si concuerdan
    # dos metodos. Comparar la media contra el
    # valor de referencia sin concordancia sigue
    # en comparar contra una referencia y el
    # acuerdo entre jueces en su pieza.
    concuerda_3 = afirmado_8(
        ("concuerd", "concord", "acuerdo"))
    mismos_3 = exacto_3(
        ("mismo", "misma", "mismos", "mismas"))
    midiendo_2 = afirmado_8(
        ("midiendo", "medir", "mide", "miden",
         "pesando", "pesar"))
    otro_1 = afirmado_8(
        ("referencia", "antiguo", "antigua",
         "nuevo", "nueva", "otro", "otra",
         "aparato", "metodo", "instrumento",
         "dispositivo"))
    jueces_2 = afirmado_8(
        ("juez", "jueces", "evaluador",
         "corrector"))
    if (concuerda_3 and otro_1
            and (mismos_3 or midiendo_2)
            and not jueces_2):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            {"contra_referencia", "clave"})
    elif (posiciones_3(("concuerd", "concord"))
            and not concuerda_3
            and all(i in negadas_fuertes_1
                    for i in posiciones_3(
                        ("concuerd", "concord")))):
        # Concordancia solo negada con lo afirmado
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"concordancia_metodos"})

    # Extremo clasico por grupo: mas pequena o
    # mas grande, minima o maxima, de cada o por
    # cada grupo o categoria, sin medida de
    # calculo afirmada, es el minimo o maximo
    # clasico de agrupar en Trabajo. La media de
    # cada clase sigue en agrupar con calculo de
    # R y el porcentaje de cada clase en R.
    extremo_3 = cerca_17(
        exacto_3(("mas",)),
        afirmado_8(
            ("pequena", "pequeno", "menor", "baja",
             "bajo", "grande", "mayor", "alta",
             "alto")),
        2) or bool(afirmado_8(
            ("minimo", "minima", "maximo",
             "maxima")))
    cada_6 = exacto_3(("cada",))
    por_grupo_4 = any(
        tokens[i] == "por"
        and i not in negadas_6
        and i + 1 < len(tokens)
        and tokens[i + 1] not in (
            "cada", "que", "la", "el", "los",
            "las", "un", "una", "de", "en")
        and cerca_17([i], afirmado_8(
            ("pequena", "pequeno", "menor", "baja",
             "bajo", "grande", "mayor", "alta",
             "alto", "minimo", "minima", "maximo",
             "maxima")), 6)
        for i in range(len(tokens)))
    calculo_4 = afirmado_8(
        ("media", "mediana", "promedio",
         "porcentaje", "percentil", "proporcion",
         "ponderada", "ponderado"))
    if (extremo_3 and (cada_6 or por_grupo_4)
            and not calculo_4
            and not herramienta_4):
        conceptos.add("extremo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"cada_categoria", "veces_cada",
             "calculo", "valor_central",
             "proporcion_suelta"})
    elif (posiciones_3(
            ("pequena", "pequeno", "minimo",
             "minima", "maximo", "maxima"))
            and not extremo_3
            and all(i in negadas_fuertes_1
                    for i in posiciones_3(
                        ("pequena", "pequeno", "minimo",
                         "minima", "maximo",
                         "maxima")))):
        # Extremo solo negado con lo afirmado en
        # contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"extremo_grupo"})

    # -- la estructura manda sobre la
    # palabra suelta (conservar una unica ficha de
    # cada repetido es quitar repetidos y no
    # agrupar por el cada de paso, descartar lo que
    # entro con fallo en la carga es quitar filas
    # con errores y no filtrar, los escritos casi
    # identicos que podrian ser el mismo son buscar
    # parecidos en R y no quitar repetidos exactos,
    # reunir varios ensayos en una estimacion
    # conjunta es meta-analisis y no prever una
    # serie, anticipar un abandono siguiendo reglas
    # de si o no ramificadas es el arbol y no
    # supervivencia por la palabra abandono, y la
    # ultima visita de cada socio es el ultimo
    # clasico de agrupar en Trabajo y no quedarse
    # con la ultima fila de cada grupo). --
    calculadora_14 = calculadora_13

    # Alcance de la negacion sobre el sintagma
    # entero, con los imperativos e infinitivos de estas
    # familias anadidos. El no de si o no no es
    # negacion de tarea: no abre alcance.
    imperativos_6 = imperativos_5 + (
        "conserva", "quedate", "dime", "reune",
        "combina", "junta", "anticipa", "preve",
        "estima", "filtra", "ensename", "di",
        "manten", "sigue")
    infinitivos_6 = infinitivos_5 + (
        "conservar", "quedarse", "reunir",
        "combinar", "juntar", "anticipar",
        "prever", "estimar", "filtrar", "decir",
        "seguir", "mantener", "ensenar",
        "mostrar")
    negadas_7 = set()
    negadas_fuertes_2 = set()
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {
                "i",
                "token",
                "j",
                "calculadora_14",
                "imperativos_6",
                "infinitivos_6",
                "negadas_7",
                "negadas_fuertes_2",
            }
        }
    )
