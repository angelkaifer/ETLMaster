"""El banco correcto manda: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_banco_correcto"]


def aplicar_banco_correcto(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    exacto_6 = contexto.get("exacto_6")
    agrupado_1 = contexto.get("agrupado_1")
    cerca_20 = contexto.get("cerca_20")
    dentro_3 = contexto.get("dentro_3")
    compara_7 = contexto.get("compara_7")
    herramienta_7 = contexto.get("herramienta_7")
    agrupar_8 = contexto.get("agrupar_8")
    solo_negado_3 = contexto.get("solo_negado_3")
    afirmado_11 = contexto.get("afirmado_11")
    negadas_9 = contexto.get("negadas_9")
    calculadora_16 = contexto.get("calculadora_16")
    quitar_7 = contexto.get("quitar_7")
    posiciones_3 = contexto.get("posiciones_3")
    columna_13 = contexto.get("columna_13")
    y_1 = exacto_6(("y",))
    anidado_3 = (
        (agrupado_1 and cerca_20(agrupado_1, y_1, 6))
        or len(dentro_3) >= 2
        or (dentro_3 and cerca_20(dentro_3, y_1, 6)))
    if (compara_7 and anidado_3
            and not herramienta_7):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            agrupar_8 | {"sin_pareja_llano", "pareja",
                         "otra_tabla",
                         "ajustar_ancova",
                         "dimension", "comparar"})
    elif solo_negado_3(("agrup", "anidad")) and\
            afirmado_11(("ajust",)):
        # Agrupar solo negado con ajustar afirmado
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"grupos_dentro"})

    # Contrastar la media contra un valor
    # prometido: contrasta, comprueba o mira si
    # afirmado con media, promedio o valor medio
    # afirmado y coincidencia afirmada (coincide,
    # iguala, alcanza) contra un valor afirmado
    # (numero, unidad o prometido, anunciado,
    # objetivo, fijado, de referencia), es
    # comparar contra una referencia, no
    # comparar esperado y real de caja. Sin
    # media no enciende: la proporcion contra lo
    # esperado sigue en su variante.
    media_3 = afirmado_11(
        ("media", "medio", "promedio"))
    coincide_1 = afirmado_11(
        ("coincid", "iguala", "igual", "alcanza",
         "alcanzan", "llega", "llegan"))
    valor_6 = afirmado_11(
        ("prometid", "anunciad", "objetivo",
         "fijad", "establecid", "referencia",
         "kilo", "kilos", "minuto", "minutos",
         "mililitro", "mililitros", "gramo",
         "gramos", "euro", "euros", "litro",
         "litros", "metro", "metros", "segundo",
         "segundos", "hora", "horas", "grado",
         "grados", "diez", "cinco", "cuatro",
         "tres", "dos", "seis", "siete", "ocho",
         "nueve", "once", "doce", "veinte",
         "treinta", "cuarenta", "cincuenta",
         "cien", "quinientos", "mil")) + [
        i for i, token in enumerate(tokens)
        if token.isdigit() and i not in negadas_9]
    if (compara_7 or afirmado_11(
            ("comprueba", "comprobar", "mira",
             "mirar", "verifica", "verificar")))\
            and media_3 and coincide_1 and valor_6\
            and cerca_20(media_3, coincide_1, 8)\
            and cerca_20(coincide_1, valor_6, 8)\
            and not herramienta_7:
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja",
             "otra_tabla", "arqueo",
             "esperado_real",
             "falta_cobrar", "esperado", "calculo",
             "comparar", "dimension"})
    elif solo_negado_3(("media", "medio",
                        "promedio")) and\
            afirmado_11(("esperado", "real",
                        "caja")):
        # Media solo negada con esperado y real
        # afirmados en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"contra_referencia"})

    # Comparar varios grupos en varias medidas a
    # la vez: compara o contrasta afirmado con
    # pluralidad de grupos afirmada y enumeracion
    # de medidas afirmada (en medida y medida,
    # con y entre ellas) cerrada por a la vez,
    # conjuntamente, en conjunto o
    # simultaneamente, es MANOVA, no comparar
    # grupos en una sola medida. Una sola medida
    # sin enumeracion no enciende.
    plural_1 = afirmado_11(
        ("varias", "varios", "distintas",
         "distintos", "diferentes", "multiples",
         "diversas", "diversos", "dos", "tres",
         "cuatro"))
    vez_2 = [i for i in exacto_6(("vez",))
             if i >= 2 and tokens[i - 1] == "la"
             and tokens[i - 2] == "a"]
    conjunto_1 = afirmado_11(
        ("conjuntamente", "simultaneamente"))
    if not conjunto_1 and cerca_20(
            exacto_6(("en",)),
            exacto_6(("conjunto",)), 2):
        conjunto_1 = exacto_6(("conjunto",))
    cierre_4 = vez_2 + list(conjunto_1)
    en_2 = exacto_6(("en",))
    enumeracion_2 = any(
        any(e < j and j - e <= 6 for e in en_2)
        and any(j < c and c - j <= 6
                for c in cierre_4)
        for j in y_1)
    articulo_1 = [i for i in exacto_6(("las", "los"))
                  if en_2 and i < en_2[0]]
    if (compara_7 and enumeracion_2
            and (plural_1 or articulo_1)
            and not afirmado_11(("antes", "despues"))
            and not herramienta_7):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            agrupar_8 | {"sin_pareja_llano", "pareja",
                         "otra_tabla", "comparar",
                         "dimension",
                         "diferencia",
                         "dos_grupos_distinto",
                         "mas_de_dos_grupos"})
    elif solo_negado_3(("vez", "conjuntamente"))\
            and exacto_6(("solo",)):
        # A la vez solo negado con una sola medida
        # afirmada en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"varias_medidas_manova"})

    # -- el banco correcto manda
    # sobre la palabra suelta (que tamano por
    # grupo hace falta para tener potencia
    # suficiente para detectar la diferencia
    # buscada es calcular el tamano de muestra
    # necesario en el banco R y no comprobar
    # calidad en Trabajo, y haz un grafico de
    # barras con los pedidos por dia, sin
    # redactar ningun texto con cifras, en ambos
    # ordenes, es dibujar un grafico en el banco
    # R y no la calculadora de Trabajo). --
    calculadora_17 = calculadora_16

    # Tamano por grupo con potencia para detectar:
    # tamano afirmado junto a grupo, muestra o
    # participantes, o cuantos por grupo afirmado,
    # con potencia afirmada y detectar afirmado
    # junto a la diferencia, el efecto o el
    # cambio buscado, es calcular el tamano de
    # muestra necesario. El hace falta de la
    # frase no es un aviso de calidad: sus
    # conceptos de paso se apagan. Tamano de
    # muestra para auditar buscando errores, sin
    # potencia, sigue en muestra de auditoria, y
    # elevar a una potencia fila a fila sigue en
    # la calculadora de Trabajo.
    tamano_1 = afirmado_11(("tamano",))
    grupo_10 = afirmado_11(
        ("grupo", "muestra", "participante",
         "persona", "caso"))
    cuantos_3 = afirmado_11(
        ("cuantos", "cuantas", "cuanto", "cuanta"))
    potencia_3 = afirmado_11(("potencia",))
    detectar_6 = afirmado_11(
        ("detectar", "detecte", "detectando"))
    buscado_1 = afirmado_11(
        ("diferencia", "efecto", "cambio"))
    estructura_potencia_1 = bool(potencia_3) and (
        cerca_20(tamano_1, grupo_10, 4)
        or cerca_20(cuantos_3, grupo_10, 4)) and (
        cerca_20(detectar_6, buscado_1, 5)
        or cerca_20(potencia_3, buscado_1, 8))
    if (estructura_potencia_1
            and not herramienta_7):
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            agrupar_8 | calculadora_17 | {
                "sin_pareja_llano", "pareja",
                "otra_tabla", "calidad_aviso",
                "calidad_regla", "calidad",
                "comprobar", "falta", "reglas",
                "dimension", "muestra_auditoria",
                "comparar", "diferencia"})
    elif solo_negado_3(("potencia",)) and\
            afirmado_11(("calidad", "comprob")):
        # Potencia solo negada con comprobar la
        # calidad afirmado en contraste: lo negado
        # no se nombra.
        conceptos.difference_update(
            {"tamano_muestra"})

    # Grafico afirmado sobre el ratio de paso:
    # grafico afirmado con su forma afirmada
    # (barras, lineas o columnas junto al
    # grafico) o con su verbo afirmado (haz,
    # dibuja, muestra, ensena, pinta), es dibujar
    # un grafico; el por dia de los pedidos no
    # es un ratio fila a fila y los conceptos de
    # paso de la calculadora se apagan cuando no
    # hay calculo fila a fila afirmado de verdad
    # (calcular, dividir, cada fila, columna
    # nueva) ni herramienta nombrada. Redactar
    # texto con cifras solo negado, en cualquier
    # orden, apaga lo negado y no se nombra. El
    # grafico de residuos o de diagnostico sigue
    # en grafico de diagnostico, redactar
    # afirmado sigue en escribir texto con
    # cifras y el ratio por dia sin grafico
    # sigue en la calculadora de Trabajo.
    grafico_1 = afirmado_11(("grafico", "grafica"))
    forma_3 = afirmado_11(
        ("barras", "lineas", "columnas"))
    verbo_grafico_1 = afirmado_11(
        ("haz", "dibuj", "muestra", "mostrar",
         "ensena", "ensenar", "pinta", "pintar"))
    diagnostico_2 = afirmado_11(
        ("residuo", "diagnost", "supuesto"))
    calculo_explicito_1 = afirmado_11(
        ("calcul", "divid", "multiplic")) or\
        cerca_20(exacto_6(("cada",)),
                exacto_6(("fila", "filas")), 2) or\
        cerca_20(afirmado_11(("columna",)),
                afirmado_11(("nueva",)), 2)
    if (grafico_1
            and (cerca_20(grafico_1, forma_3, 4)
                 or cerca_20(grafico_1,
                            verbo_grafico_1, 5))
            and not diagnostico_2
            and "grafico_diagnostico" not in conceptos
            and not calculo_explicito_1
            and not herramienta_7):
        conceptos.add("grafico")
        conceptos.add("grafico_forma")
        conceptos.difference_update(
            agrupar_8 | calculadora_17 | {
                "sin_pareja_llano", "pareja",
                "otra_tabla", "dimension"})
        if solo_negado_3(
                ("redact", "escrib", "texto",
                 "cifras")):
            conceptos.difference_update(
                {"texto_con_cifras", "redactar",
                 "texto", "cifras"})
    elif solo_negado_3(("grafico", "grafica")) and\
            afirmado_11(("redact", "escrib")):
        # Grafico solo negado con redactar afirmado
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"grafico", "grafico_forma"})

    # -- lo afirmado manda sobre lo
    # negado y sobre la palabra suelta (redacta el
    # resumen mensual rellenando los huecos con las
    # cifras de ventas es escribir texto con cifras
    # en el banco R y no rellenar vacios en Trabajo,
    # sin juntar ninguna columna, separa el nombre
    # completo en nombre y apellidos es dividir una
    # columna y no unir columnas, y comprueba los
    # datos fila a fila contra mis reglas, sin
    # valorar la calidad general de la tabla, en
    # ambos ordenes, es comprobar datos y no
    # comprobar calidad). --

    # Redactar con huecos y cifras: redactar o
    # escribir afirmado, con huecos afirmados y
    # cifras afirmadas, es escribir un texto
    # rellenando los huecos con las cifras, en el
    # banco R. El rellenando de la frase no es
    # rellenar casillas vacias de una tabla: sus
    # conceptos de paso se apagan. Rellenar vacios
    # sin redactar ni cifras sigue en Trabajo, y
    # redactar solo negado no enciende esta regla.
    redactar_1 = afirmado_11(("redact", "escrib"))
    huecos_2 = afirmado_11(("hueco", "huecos"))
    cifras_2 = afirmado_11(("cifra", "cifras"))
    if (redactar_1 and huecos_2 and cifras_2
            and not herramienta_7):
        conceptos.add("texto_con_cifras")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # Separar sin juntar: separar, partir o dividir
    # afirmado junto a nombre, apellidos o columna
    # afirmados, con juntar o unir no afirmado
    # (solo negado o ausente), es dividir una
    # columna. Los conceptos de paso de lo negado
    # se apagan para que no mande sobre lo afirmado,
    # y con ellos el aviso de calidad que esa
    # estructura enciende de paso. Juntar nombre y
    # apellidos afirmado sigue en unir columnas,
    # tambien con el separador en participio
    # (separados por un espacio), que no es el
    # verbo de la tarea.
    # A partir de no es partir una columna, la
    # parte del nombre es un nombre y no el verbo,
    # y dividir entre mil los valores de una
    # columna es una cuenta, no dividirla en dos.
    nombre_2 = afirmado_11(("nombre", "apellido"))
    dividir_2 = [
        i for i in afirmado_11(
            ("dividir", "divide", "dividiendo"))
        if not tokens[i].startswith("dividid")
        and (cerca_20([i], nombre_2, 8)
             or not cerca_20(
                 [i], exacto_6(("entre",)), 3))]
    separar_1 = [
        i for i in afirmado_11(
            ("separa", "separar", "separando",
             "separe", "partir", "partiendo"))
        if not tokens[i].startswith(
            ("separad", "partid"))
        and not (tokens[i].startswith("partir")
                 and i > 0 and tokens[i - 1] == "a")
        ] + dividir_2
    objeto_10 = afirmado_11(
        ("nombre", "apellido", "columna"))
    juntar_2 = afirmado_11(
        ("junta", "juntar", "juntando", "junte",
         "unir", "une", "uniendo"))
    if (separar_1
            and cerca_20(separar_1, objeto_10, 8)
            and not juntar_2
            and not herramienta_7):
        conceptos.add("partir_texto")
        conceptos.difference_update(
            {"unir", "unir_textos", "unir_columnas",
             "calidad_regla"})

    # Comprobar fila a fila contra las reglas:
    # comprobar, revisar o verificar afirmado, con
    # fila a fila afirmado y reglas afirmadas, es
    # comprobar los datos contra las reglas, en
    # Trabajo, y no valorar la calidad general de
    # la tabla, que no se fusionan. Los conceptos
    # de paso de la calidad general se apagan
    # dentro de esta estructura, en ambos ordenes
    # de la negacion. Valorar la calidad general
    # sin fila a fila contra reglas sigue en
    # comprobar calidad, y un arbol de reglas sin
    # fila a fila sigue en su pieza del banco R.
    comprobar_3 = afirmado_11(
        ("comprueba", "comprobar", "comprobando",
         "revisa", "revisar", "revisando",
         "verifica", "verificar", "verificando"))
    filas_6 = exacto_6(("fila", "filas", "registro",
                        "registros"))
    fila_a_fila_5 = any(
        abs(i - j) <= 2
        for i in filas_6 for j in filas_6 if i != j)\
        or cerca_20(exacto_6(("cada",)), filas_6, 2)
    reglas_2 = afirmado_11(("regla", "reglas"))
    if (comprobar_3 and fila_a_fila_5 and reglas_2
            and not herramienta_7):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad", "calidad_aviso",
             "calidad_regla", "comprobar", "reglas",
             "cumplen"})

    # -- el banco correcto y lo
    # afirmado mandan sobre la palabra suelta
    # (encontrar en el censo nombres casi
    # identicos a los de mi lista aunque cambie
    # alguna letra es buscar parecidos en el
    # banco R y no quitar repetidos en Trabajo,
    # prever los pedidos de los proximos meses a
    # partir de la serie de los ultimos anos es
    # prever una serie en el banco R y no
    # quedarse con la ultima fila de cada grupo,
    # y ordenar las facturas por importe, sin
    # quedarte solo con las de este mes, en
    # ambos ordenes, es ordenar y no filtrar). --

    # Nombres casi identicos entre listas:
    # buscar o encontrar afirmado, o la
    # estructura casi identico a secas, con
    # nombres o textos afirmados y lista, tabla,
    # censo o padron afirmado, o con diferencia
    # de letra afirmada, es buscar parecidos en
    # el banco R. El identicos de paso no es el
    # duplicado exacto: sus conceptos se apagan.
    # Quitar repetidos exactos con el mismo
    # codigo, sin casi ni diferencia de letra,
    # sigue en Trabajo, y segmentar o agrupar
    # grupos parecidos sigue en segmentar.
    buscar_1 = afirmado_11(
        ("busc", "encuentr", "encontr", "localiz",
         "detect", "emparej"))
    casi_4 = exacto_6(("casi",))
    identico_2 = afirmado_11(
        ("identic", "igual", "parecid", "similar",
         "semejant"))
    letra_2 = afirmado_11(
        ("letra", "letras", "caracter"))
    cambio_letra_1 = cerca_20(
        afirmado_11(("cambi", "difier", "diferenc",
                    "distint")),
        letra_2, 4)
    objeto_11 = afirmado_11(
        ("nombre", "texto", "lista", "tabla",
         "censo", "padron"))
    casi_identico_1 = cerca_20(casi_4, identico_2, 3)
    if ((buscar_1 or casi_identico_1)
            and (casi_identico_1
                 or (identico_2 and cambio_letra_1))
            and objeto_11
            and not quitar_7
            and "repetidos_deja_uno" not in conceptos
            and not afirmado_11(("segment", "agrup"))
            and not herramienta_7):
        conceptos.add("casi_igual")
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno"})

    # Prever desde la serie de los ultimos anos:
    # prever, prevision, pronosticar o anticipar
    # afirmado, con serie o historico afirmado, o
    # periodo futuro afirmado, o el ultimos
    # pegado a un periodo, es prever una serie en
    # el tiempo en el banco R. Los ultimos anos
    # son el historico de la serie, no la ultima
    # fila de cada grupo: esos conceptos de paso
    # se apagan dentro de esta estructura.
    # Quedarse con la ultima fila, ficha o apunte
    # de cada grupo sin prever sigue en Trabajo,
    # y predecir con un arbol de reglas sin serie
    # ni periodo sigue en su pieza.
    prever_2 = afirmado_11(
        ("preve", "prevision", "pronostic",
         "anticip"))
    serie_2 = afirmado_11(
        ("serie", "historico", "historica"))
    periodo_4 = afirmado_11(
        ("mes", "meses", "ano", "anos", "semana",
         "semanas", "trimestre", "trimestres",
         "dia", "dias"))
    futuro_1 = afirmado_11(
        ("proxim", "siguient", "futuro", "viene",
         "vienen"))
    ultimo_2 = afirmado_11(
        ("ultimo", "ultimos", "ultima", "ultimas"))
    ultimo_periodo_1 = cerca_20(
        ultimo_2, periodo_4, 2)
    ultima_fila_cada_1 = cerca_20(
        ultimo_2,
        afirmado_11(("fila", "ficha", "registro",
                    "apunte")),
        3) and exacto_6(("cada",))
    if (prever_2
            and (serie_2
                 or cerca_20(futuro_1, periodo_4, 3)
                 or ultimo_periodo_1)
            and not ultima_fila_cada_1
            and not herramienta_7):
        conceptos.add("prever")
        conceptos.add("futuro_temporal")
        conceptos.difference_update(
            {"ultima_fila", "ultima_ficha",
             "extremo_grupo",
             "primero_ultimo_grupo"})

    # Ordenar sin quedarte solo con una parte:
    # ordenar afirmado, con quedarse solo, dejar
    # solo o filtrar solo negado en cualquier
    # orden y sin filtrar afirmado, es ordenar en
    # Trabajo. Los conceptos de paso de lo negado
    # se apagan para que no mande sobre lo
    # afirmado ni se nombre. Dejar solo afirmado
    # con ordenar solo negado sigue en filtrar, y
    # ordenar y dejar solo, los dos afirmados, no
    # enciende esta regla.
    ordenar_5 = afirmado_11(("orden",))
    quedarse_4 = posiciones_3(
        ("quedarte", "quedarse", "quedarme",
         "quedate", "quedarse", "deja", "dejar",
         "dejame", "filtr"))
    solo_6 = posiciones_3(
        ("solo", "sola", "solamente",
         "unicamente"))
    filtrar_negado_1 = any(
        i in negadas_9 for i in quedarse_4) and any(
        i in negadas_9 for i in solo_6) or any(
        i in negadas_9
        for i in posiciones_3(("filtr",)))
    filtrar_afirmado_1 = bool(
        afirmado_11(("filtr",))) or cerca_20(
        afirmado_11(("quedarte", "quedarse",
                    "quedarme", "quedate", "deja",
                    "dejar", "dejame")),
        exacto_6(("solo", "sola", "solamente",
                   "unicamente")), 3)
    if (ordenar_5 and filtrar_negado_1
            and not filtrar_afirmado_1
            and not herramienta_7):
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "filtro_quedarse", "quedarse", "solo"})

    # -- la frontera de agrupar
    # manda sobre la palabra suelta (cuanto del
    # total de ventas de la cadena sale de cada
    # tienda es la parte del total por grupo,
    # medida de calculo del banco R, y no la
    # suma clasica de Trabajo, y concatena los
    # articulos de cada pedido separados por
    # comas por grupo es concatenar textos por
    # grupo, medida clasica de Trabajo). --

    # Parte del total sin la palabra parte:
    # cuanto o cuanta afirmado pegado a del
    # total (que parte, proporcion y porcentaje
    # del total ya los resuelven las capas
    # anteriores: con conteo de valores es
    # frecuencias),
    # con verbo de origen afirmado (sale,
    # viene, aporta, corresponde, procede,
    # representa, supone) o con cada o por
    # grupo afirmado, es la parte del total
    # por grupo en el banco R. La suma clasica
    # de paso se apaga. Sumar el total por
    # cada tienda y cuanto se ha facturado en
    # total por cada delegacion, sin del total
    # con origen, siguen en Trabajo, y repartir
    # un total sigue en su pieza. Contar
    # cuantas veces aparece cada valor y que
    # porcentaje del total representa es
    # frecuencias: con veces afirmado no
    # enciende.
    del_total_1 = [
        i for i in exacto_6(("total", "totales"))
        if i > 0 and tokens[i - 1] in ("del", "de")]
    cuanto_parte_1 = exacto_6(
        ("cuanto", "cuanta"))
    origen_3 = afirmado_11(
        ("sale", "salen", "viene", "vienen",
         "aport", "correspond", "proced",
         "represent", "supon", "toca"))
    grupo_11 = exacto_6(("grupo", "grupos")) or\
        {"cada_grupo", "por_grupo",
         "segun_grupo"} & conceptos
    if (del_total_1
            and cerca_20(cuanto_parte_1, del_total_1, 3)
            and (origen_3 or grupo_11)
            and not exacto_6(("veces",))
            and not afirmado_11(("repart", "prorrat"))
            and not herramienta_7):
        conceptos.add("peso_total")
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "proporcion_suelta"})

    # Concatenar por grupo sin nombrar la
    # celda: concatena, concatenar o
    # concatenacion afirmado, con por grupo,
    # cada grupo o cada con separador afirmado
    # (separados por comas, guiones o punto y
    # coma), es concatenar los textos de cada
    # grupo en una sola casilla, medida clasica
    # de agrupar en Trabajo. El separador con
    # el que se junta no divide la columna:
    # esos conceptos de paso se apagan, y los
    # de unir columnas tambien. Concatenar dos
    # columnas de la misma fila en una, sin
    # grupo, sigue en unir columnas, y partir
    # un texto por un separador sigue en
    # dividir.
    concatenar_1 = afirmado_11(("concaten",))
    separador_2 = cerca_20(
        afirmado_11(("separad", "separador")),
        exacto_6(("coma", "comas", "guion",
                  "guiones", "punto", "barra",
                  "espacio", "espacios")), 3)
    columna_junto_1 = cerca_20(
        concatenar_1, columna_13, 3)
    if (concatenar_1
            and (exacto_6(("grupo", "grupos"))
                 or (exacto_6(("cada",))
                     and separador_2))
            and not (columna_junto_1
                     and not exacto_6(
                         ("grupo", "grupos")))
            and not herramienta_7):
        conceptos.add("juntar_en_celda")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"separar", "partir_texto", "dividir",
             "unir_textos", "unir_columnas"})

    # -- el banco correcto manda
    # sobre la palabra suelta (pasa a filas las
    # columnas de los tres primeros meses es
    # columnas a filas en Trabajo, y no el
    # ranking del banco R, y elige al azar una
    # muestra de ochenta socios es tomar la
    # muestra en Trabajo, y no comparar grupos
    # en el banco R). --

    # Dar forma afirmado manda sobre el
    # primeros de paso: a filas afirmado con
    # columnas afirmadas es pasar las columnas
    # a filas, y a columnas afirmado con filas
    # afirmadas es la forma espejo, las dos en
    # Trabajo. El primeros que califica a lo
    # que se da forma (los tres primeros
    # meses) no pide ranking ni la primera
    # fila de cada grupo: esos conceptos de
    # paso se apagan, y el espejo tambien.
    # Ordenar de verdad, con su verbo
    # afirmado, no enciende la regla, y lo
    # negado tampoco.
    a_filas_3 = [
        i for i in exacto_6(("fila", "filas"))
        if i > 0 and tokens[i - 1] == "a"]
    a_columnas_3 = [
        i for i in exacto_6(("columna", "columnas"))
        if i > 0 and tokens[i - 1] == "a"]
    filas_7 = afirmado_11(("fila", "filas"))
    if (not afirmado_11(("orden",))
            and not herramienta_7):
        if a_filas_3 and columna_13:
            conceptos.add("columnas_a_filas")
            conceptos.difference_update(
                {"filas_a_columnas", "numero_mas",
                 "superlativo", "superlativo_nombre",
                 "primero_ultimo_grupo"})
        elif a_columnas_3 and filas_7:
            conceptos.add("filas_a_columnas")
            conceptos.difference_update(
                {"columnas_a_filas", "numero_mas",
                 "superlativo", "superlativo_nombre",
                 "primero_ultimo_grupo"})

    # Muestra al azar afirmada es tomar la
    # muestra en Trabajo: azar o aleatorio
    # afirmado pegado a la muestra afirmada, o
    # a un verbo de tomar, elegir, sacar o
    # seleccionar afirmado, es quedarse con
    # una muestra de las filas. La duda de
    # paso de elige, que es la senal de
    # comparar grupos, se apaga. La muestra
    # de auditoria y el tamano de muestra
    # siguen en el banco R, contrastar con
    # una muestra contra una referencia
    # tambien, y el bosque aleatorio es
    # predecir, no tomar filas.
    azar_1 = afirmado_11(("azar", "aleatori"))
    muestra_4 = afirmado_11(("muestra", "muestras"))
    tomar_1 = afirmado_11(
        ("toma", "elig", "eleg", "saca", "saqu",
         "seleccion", "escog", "qued"))
    if (azar_1
            and (cerca_20(azar_1, muestra_4, 4)
                 or cerca_20(azar_1, tomar_1, 4))
            and not afirmado_11(
                ("auditor", "compar", "contrast",
                 "bosque", "tamano"))
            and "tamano_muestra" not in conceptos
            and "muestra_auditoria" not in conceptos
            and not herramienta_7):
        conceptos.add("primeras_filas")
        conceptos.discard("duda")

    # -- Las piezas del banco R aterrizan en su banco
    # por oficio. Estructura
    # afirmada, no frases:
    # lo negado no enciende ninguna regla y la calculadora
    # nombrada sigue mandando en Trabajo. --

    # Coste de fabricar algo segun lo que lleva: coste,
    # cuesta o escandallo afirmado con fabricar, producir
    # o elaborar cerca, o con materiales, componentes,
    # ingredientes, subrecetas o cantidades afirmados, es
    # el coste de la receta o producto en el banco R. La
    # agrupacion clasica de paso (cada mueble segun sus
    # materiales) y las necesidades de fabricar de paso
    # (fabricar suelto) se apagan. Que hay que fabricar y
    # comprar o reponer descontando el almacen, sin coste
    # afirmado, sigue en necesidades; repartir un coste
    # comun entre filas sigue en repartir, y el coste por
    # unidad sin materiales sigue en la calculadora.
    coste_5 = afirmado_11(
        ("coste", "costes", "costo", "cuesta", "cuestan",
         "escandallo"))
    fabricar_2 = afirmado_11(
        ("fabric", "produc", "elabor"))
    lleva_2 = afirmado_11(
        ("material", "componente", "ingrediente",
         "subreceta", "receta", "plato", "cantidad",
         "cantidades"))
    if (coste_5 and (cerca_20(coste_5, fabricar_2, 5)
                     or lleva_2)
            and not herramienta_7):
        conceptos.add("coste_receta")
        conceptos.difference_update(
            {"agrupacion_clasica", "necesidades",
             "necesidades_compra", "dimension"})

    # El porcentaje que queda o permanece tras descontar
    # el coste es el margen de la calculadora en Trabajo,
    # no el coste de la receta.
    if (afirmado_11(("porcentaje", "permanece",
                    "permanezca"))
            and afirmado_11(("queda", "quedan",
                            "permanece", "margen"))
            and not herramienta_7):
        conceptos.discard("coste_receta")

    # Texto con huecos que se completan con cifras: texto,
    # informe, parrafo o frase afirmado, o redactar o
    # escribir afirmado, con huecos afirmados y cifras,
    # resultados, totales o importes afirmados, es
    # escribir texto con cifras en el banco R. El buscar
    # y reemplazar de paso (se completan leido como
    # sustituir texto) y el rellenar de paso se apagan.
    # Sustituir una palabra por otra en una columna, sin
    # huecos de cifras, sigue en Trabajo, y rellenar las
    # celdas vacias de una columna tambien.
    huecos_3 = afirmado_11(("hueco", "huecos"))
    cifras_3 = afirmado_11(
        ("cifr", "resultado", "total", "totales",
         "importe", "porcentaje"))
    texto_1 = afirmado_11(
        ("texto", "informe", "parrafo", "frase",
         "redact", "escrib"))
    if (huecos_3 and cifras_3 and texto_1
            and not herramienta_7):
        conceptos.add("texto_con_cifras")
        conceptos.difference_update(
            {"buscar_reemplazar", "rellenar_escribe",
             "rellenar"})

    # Ranking afirmado: ranking, top con numero, o el
    # puesto o la posicion de cada fila, es ordenar en
    # ranking y quedarse con los primeros en el banco R.
    # Ordenar a secas, sin ranking ni primeros, sigue en
    # Trabajo, y las primeras filas sin ranking tambien.
    ranking_1 = afirmado_11(("ranking",)) or cerca_20(
        exacto_6(("top",)),
        afirmado_11(
            ("uno", "dos", "tres", "cuatro", "cinco",
             "seis", "siete", "ocho", "nueve", "diez",
             "veinte", "cien")) +
        [i for i, token in enumerate(tokens)
         if token.isdigit()], 3) or cerca_20(
        afirmado_11(("puesto", "posicion")),
        afirmado_11(("ranking", "clasificacion")), 4)
    if ranking_1 and not herramienta_7:
        conceptos.add("ranking_top")

    # Duplicados probables sin borrar: duplicados o
    # repetidos afirmados con probable, estadistico,
    # parecido o casi igual afirmado, o la misma clave
    # con un valor parecido, y sin verbo de quitar
    # afirmado, es detectar duplicados con criterio
    # estadistico en el banco R. Quitar los repetidos
    # exactos sigue en Trabajo y contar palabras
    # repetidas en un texto sigue en su pieza.
    duplicados_1 = afirmado_11(
        ("duplic", "dupliqu", "repetid"))
    probable_1 = afirmado_11(
        ("probable", "estadistic", "parecid",
         "casi"))
    misma_clave_1 = cerca_20(
        exacto_6(("misma", "mismo")),
        afirmado_11(("clave", "codigo", "referencia")),
        3)
    if (((duplicados_1 and probable_1)
         or (misma_clave_1 and probable_1))
            and not quitar_7
            and not herramienta_7):
        conceptos.add("duplicados_probables")
        conceptos.difference_update(
            {"repetidas_fila", "probabilidad",
             "causa_binario", "agrupacion_clasica"})

    # Huecos por columna sin tocarlos: huecos, vacios o
    # ausencia afirmados con columna, campo, patron,
    # concentrarse o grupo afirmado, y sin rellenar,
    # completar ni quitar afirmado, es detectar huecos
    # y patrones de ausencia en el banco R. Rellenar
    # los vacios y quitar las filas incompletas siguen
    # en Trabajo.
    ausencia_4 = afirmado_11(
        ("hueco", "huecos", "vacio", "vacios",
         "ausencia", "ausencias"))
    donde_3 = afirmado_11(
        ("columna", "campo", "patron", "patrones",
         "concentr", "grupo", "grupos"))
    if (ausencia_4 and donde_3
            and not afirmado_11(
                ("rellen", "complet", "quit",
                 "elimin", "borr", "descart",
                 "plantilla", "encaj", "mape"))
            and not cerca_20(
                afirmado_11(("fuera",)),
                afirmado_11(("fila", "filas",
                            "registro", "registros")), 3)
            and not texto_1
            and not herramienta_7):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"filas_incompletas", "filas_en_blanco",
             "rellenar_escribe", "rellenar",
             "agrupacion_clasica", "partir_texto",
             "dividir", "parte_del_texto",
             "parte_texto", "unir", "unir_textos",
             "unir_columnas"})

    # Saltos de una serie: cambio brusco, salto, subida
    # o caida fuerte, disparo o desplome afirmado con
    # serie, mes, dia, semana o la fila anterior
    # afirmada, es detectar cambios bruscos en el banco
    # R. Prever la serie que viene sigue en Prever y un
    # valor raro suelto sigue en resumir una columna.
    salto_1 = afirmado_11(
        ("brusc", "salto", "saltos", "dispar",
         "desplom")) or cerca_20(
        afirmado_11(("subida", "caida", "cambio",
                    "cambios")),
        afirmado_11(("fuerte", "fuertes", "grande",
                    "grandes", "repentin")), 3)
    serie_3 = afirmado_11(
        ("serie", "mes", "meses", "dia", "dias",
         "semana", "anterior", "ventas", "ingresos"))
    if salto_1 and serie_3 and not herramienta_7:
        conceptos.add("salto_serie")
        conceptos.difference_update(
            {"atipico", "agrupacion_clasica"})

    # Segmentar por valor o por comportamiento: el verbo
    # segmentar, partir, dividir o clasificar afirmado
    # con valor, importe, gasto, nivel, cortes, tramos o
    # bajo, medio y alto afirmado es segmentar por valor;
    # con comportamiento, crecer, mantenerse, caer o la
    # primera y la segunda mitad afirmada es segmentar
    # por comportamiento, las dos en el banco R.
    # Segmentar filas parecidas sin cortes ni mitades
    # sigue en segmentar filas parecidas, y que el efecto
    # dependa del segmento sigue en moderacion: el
    # segmento nombrado sin verbo de segmentar no
    # enciende ninguna de las dos.
    segmenta_1 = afirmado_11(
        ("segmenta", "segmentar", "segmentando",
         "divid", "clasific")) or cerca_20(
        exacto_6(("parte", "parten", "partir",
                  "partiendo")),
        afirmado_11(("segmento", "segmentos",
                    "grupo", "grupos", "cliente",
                    "clientes")), 4)
    valor_7 = afirmado_11(
        ("valor", "importe", "gasto", "gastan",
         "gasta", "nivel", "corte", "cortes",
         "tramo", "tramos", "ticket")) or (
        afirmado_11(("bajo", "baja"))
        and afirmado_11(("medio", "media"))
        and afirmado_11(("alto", "alta")))
    comportamiento_1 = afirmado_11(
        ("comportamiento", "habito", "habitos")) or (
        afirmado_11(("crec", "sube", "suben"))
        and afirmado_11(("cae", "caen", "baja",
                        "bajan", "mantien"))) or cerca_20(
        afirmado_11(("primera", "primer")),
        afirmado_11(("segunda", "segundo")), 6)
    if (segmenta_1 and not herramienta_7
            and not afirmado_11(
                ("clustering", "cluster", "parecid"))):
        if comportamiento_1 and not valor_7:
            conceptos.add("segmentar_comportamiento")
        elif valor_7:
            conceptos.add("segmentar_valor")
        elif comportamiento_1:
            conceptos.add("segmentar_comportamiento")

    # Extraer un patron de un texto: extraer, sacar o
    # recuperar afirmado con correo, telefono, importe,
    # fecha, referencia, codigo postal, dni o iban
    # afirmado, o patron afirmado con texto afirmado, es
    # extraer patrones en el banco R. Quedarse con un
    # trozo por su posicion, como el dominio del correo,
    # sigue en Trabajo, y comprobar el formato de un
    # correo sigue en comprobar datos.
    extrae_2 = afirmado_11(
        ("extra", "saca", "sacar", "recuper"))
    patron_2 = afirmado_11(
        ("correo", "email", "telefono", "importe",
         "fecha", "referencia", "postal", "dni",
         "iban", "patron", "patrones"))
    # La parte o la posicion negadas en su sintagma
    # (sin quedarte con una parte del texto por
    # posicion) no son el trozo afirmado que bloquea
    # extraer: el alcance de la negacion se corta en
    # «parte», leido como imperativo de partir, asi
    # que se mira el negador que va delante. El trozo
    # afirmado sin negacion sigue bloqueando.
    negadores_1 = [
        i for i, token in enumerate(tokens)
        if token in ("sin", "no", "ni", "nunca",
                     "tampoco")]
    trozo_1 = [
        i for i in afirmado_11(("parte", "posicion"))
        if not any(0 < i - j <= 9
                   for j in negadores_1)]
    if ((extrae_2 and patron_2)
            or (afirmado_11(("patron", "patrones"))
                and texto_1))\
            and not trozo_1\
            and not afirmado_11(
                ("dominio", "letra", "letras",
                 "caracter", "caracteres",
                 "primeras", "ultimas", "arroba"))\
            and not herramienta_7:
        conceptos.add("extraer_patron")
        conceptos.difference_update(
            {"parte_del_texto", "partir_texto",
             "comprobar_formato", "filtro_quedarse",
             "quedarse", "calculo", "calculo_grupo",
             "ratio_nombre"})

    # El dominio del correo es un trozo por su posicion:
    # parte del texto en Trabajo, no extraer un patron.
    if (afirmado_11(("dominio",))
            and afirmado_11(("correo", "email"))
            and not herramienta_7):
        conceptos.add("parte_del_texto")
        conceptos.discard("extraer_patron")

    # Mandar al Dashboard: dashboard o panel afirmado
    # con mandar, enviar, llevar, poner, subir o salida
    # afirmada, es la pieza Salida a Dashboard del banco
    # R, no dibujar el grafico. Ver un grafico en el
    # Dashboard, sin mandarlo, sigue en dibujar.
    panel_1 = afirmado_11(("dashboard", "panel"))
    manda_1 = afirmado_11(
        ("manda", "mandar", "envia", "enviar",
         "lleva", "llevar", "pon", "poner", "sube",
         "subir", "publica", "publicar", "salida"))
    if panel_1 and manda_1 and not herramienta_7:
        conceptos.add("salida_dashboard_llano")
        conceptos.difference_update(
            {"grafico", "grafico_forma"})

    # Grafico de control: control afirmado con
    # estadistico, proceso, grafico o limites afirmado
    # es comprobar la estabilidad de un proceso en el
    # banco R, no dibujar un grafico de presentacion.
    control_2 = afirmado_11(("control", "controla",
                            "controlar"))
    if (control_2 and afirmado_11(
            ("estadistic", "proceso", "grafico",
             "limite", "limites"))
            and not herramienta_7):
        conceptos.add("control_estadistico")
        conceptos.difference_update(
            {"grafico", "grafico_forma"})

    # Arbol de categorias: arbol afirmado con familia,
    # subfamilia, categoria o jerarquia afirmada es
    # calcular niveles y totales de una jerarquia en el
    # banco R. El arbol que predice con reglas si o no,
    # sin categorias, sigue en predecir.
    if (afirmado_11(("arbol",))
            and afirmado_11(
                ("familia", "familias", "subfamilia",
                 "subfamilias", "categoria",
                 "categorias", "jerarquia"))
            and not afirmado_11(
                ("predic", "predec", "clasific"))
            and not herramienta_7):
        conceptos.add("organigrama")
        conceptos.difference_update(
            {"arbol_reglas", "clasificar"})

    # -- El cuartil por grupo es agrupar con calculo
    # en el banco R. --

    # Cuartil, percentil, decil, quintil o mediana
    # afirmados con por, cada o segun y una dimension
    # afirmada (area, seccion, equipo, oficina,
    # delegacion, almacen, categoria, tipo, familia,
    # marca, proveedor o empleado, ademas de las del
    # lexico) es el valor central de cada grupo:
    # agrupar y resumir con calculo en el banco R,
    # como la media por grupo. La dispersion de paso
    # se apaga. El cuartil o la mediana de una columna
    # sin grupo sigue en resumir una columna, y el
    # total clasico por grupo sigue en Trabajo.
    medida_central_1 = afirmado_11(
        ("cuartil", "percentil", "decil", "quintil",
         "mediana"))
    dimension_2 = afirmado_11(
        ("sede", "tienda", "sucursal", "canal",
         "client", "product", "zona", "region",
         "departament", "comercial", "vendedor",
         "mes", "meses", "trimestr", "semana", "ano",
         "grupo", "grupos", "hogar", "ciudad", "pais",
         "area", "seccion", "equipo", "oficina",
         "delegacion", "almacen", "categoria",
         "tipo", "familia", "marca", "proveedor",
         "empleado", "empleados"))
    grupo_12 = cerca_20(
        exacto_6(("por", "cada", "segun", "entre")),
        dimension_2, 3) or bool(
        {"por_grupo", "cada_grupo", "segun_grupo"}
        & conceptos)
    if (medida_central_1 and grupo_12
            and not herramienta_7):
        conceptos.update(
            {"calculo", "calculo_grupo",
             "valor_central", "valor_central_grupo"})
        conceptos.discard("dispersion_llano")

    # -- Los dias del ano son
    # calendario, el historico no duplica, los huecos
    # que se juntan no unen columnas, separar en tramos
    # es segmentar por valor y el texto junto por grupo
    # es agrupar clasico. --

    # La lista de dias de un periodo es crear el
    # calendario: crear, generar, hacer o preparar
    # afirmado con lista, tabla o todos afirmado, y
    # dias o fechas afirmados de un ano, mes,
    # trimestre, semana o ejercicio afirmado, es
    # crear un calendario en Trabajo, aunque no se
    # nombre el calendario. El futuro de paso (el ano
    # que viene) se apaga. Prever ventas o reservas
    # de los proximos meses, sin lista de dias, sigue
    # en Prever, y generar combinaciones esperadas
    # sigue en su pieza.
    crear_6 = afirmado_11(
        ("crea", "genera", "prepara", "construy",
         "hacer", "haz"))
    dias_4 = afirmado_11(
        ("dias", "dia", "fechas", "fecha"))
    periodo_5 = afirmado_11(
        ("ano", "anos", "mes", "meses", "trimestr",
         "semana", "semanas", "ejercicio"))
    lista_5 = afirmado_11(
        ("lista", "tabla", "todos", "todas",
         "calendario"))
    if (crear_6 and dias_4 and periodo_5 and lista_5
            and not afirmado_11(
                ("preve", "pronostic", "predic",
                 "venta", "reserva", "demanda",
                 "ingreso", "combinacion"))
            and not herramienta_7):
        conceptos.add("crear_calendario")
        conceptos.difference_update(
            {"futuro", "futuro_temporal", "prever",
             "dimension"})

    # El historico desde copias repetidas no es
    # duplicar la tabla: con el historico de cambios
    # encendido y sin verbo duplicar afirmado, las
    # copias repetidas son la fuente de la que se
    # reconstruye, no la tarea, y el duplicar tabla
    # de paso se apaga. Haz una copia entera de la
    # tabla para trabajar sobre la copia, sin
    # historico, sigue en Duplicar tabla.
    if ("historico_cambios" in conceptos
            and not afirmado_11(("duplic", "dupliqu"))
            and not herramienta_7):
        conceptos.discard("duplicar_tabla")

    # Separar en tramos por un valor es segmentar por
    # valor: separa o separar afirmado con tramo,
    # nivel o bajo, medio y alto afirmados, y gasto,
    # importe o valor afirmado, sin filas parecidas
    # afirmadas (las negadas no cuentan, en ambos
    # ordenes), es segmentar por valor en el banco R.
    # Agrupar clientes parecidos en segmentos, sin
    # tramos ni valor, sigue en segmentar filas
    # parecidas, y separar una columna en dos sigue
    # en Trabajo.
    separa_1 = afirmado_11(("separa",))
    tramo_1 = afirmado_11(
        ("tramo", "tramos", "nivel", "niveles")) or (
        afirmado_11(("bajo", "baja"))
        and afirmado_11(("medio", "media"))
        and afirmado_11(("alto", "alta")))
    valor_8 = afirmado_11(
        ("gasto", "gastan", "gasta", "importe",
         "valor", "ticket", "nivel", "niveles"))
    if (separa_1 and tramo_1 and valor_8
            and not afirmado_11(
                ("clustering", "cluster", "parecid"))
            and not herramienta_7):
        conceptos.add("segmentar_valor")
        conceptos.difference_update(
            {"habitos", "parecido", "parecido_entre",
             "sin_separar"})
