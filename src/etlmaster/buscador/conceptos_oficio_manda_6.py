"""El oficio manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_oficio_manda_6"]


def aplicar_oficio_manda_6(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    imperativos_6 = contexto.get("imperativos_6")
    infinitivos_6 = contexto.get("infinitivos_6")
    negadas_7 = contexto.get("negadas_7")
    negadas_fuertes_2 = contexto.get("negadas_fuertes_2")
    posiciones_3 = contexto.get("posiciones_3")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_14 = contexto.get("calculadora_14")
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i >= 2 and\
                tokens[i - 1] == "o" and\
                tokens[i - 2] == "si":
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
                        imperativos_6 + infinitivos_6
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
                    for verbo in imperativos_6):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_6 and tokens[j - 1]\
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
                # corta el alcance: sin quedarte con
                # la ultima fila, cual fue su ultima
                # visita.
                break
            if j > i + 3 and tokens[j] == "con"\
                    and j + 2 < len(tokens)\
                    and tokens[j + 1] in ("la", "el")\
                    and tokens[j + 2] == "calculadora":
                break
            negadas_7.add(j)
            # Negacion de tarea (sin + infinitivo o
            # ninguna, no, ni) frente a sin
            # descriptor: solo la primera niega de
            # verdad lo que sigue.
            if token != "sin" or (
                    i + 1 < len(tokens)
                    and (tokens[i + 1] in infinitivos_6
                         or tokens[i + 1] in (
                             "ningun", "ninguna",
                             "nada", "de", "que"))):
                negadas_fuertes_2.add(j)

    def afirmado_9(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_7]

    def exacto_4(palabras):
        return [i for i, token in enumerate(tokens)
                if token in palabras
                and i not in negadas_7]

    def cerca_18(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    def solo_negado_1(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            i in negadas_fuertes_2
            for i in posiciones)

    herramienta_5 = afirmado_9(("calculadora",))

    # Escritos casi identicos que podrian ser el
    # mismo: casi junto a identico, igual,
    # parecido o semejante, o parecido afirmado,
    # con la estructura de misma entidad (podrian
    # o pueden ser el mismo), es buscar parecidos
    # de R. Quitar los repetidos exactos dejando
    # uno sigue en quitar repetidos.
    casi_3 = cerca_18(
        afirmado_9(("casi",)),
        afirmado_9(("identic", "igual",
                    "parecid", "semejant")), 3)
    parecido_2 = bool(
        afirmado_9(("parecid", "semejant")))
    mismo_6 = cerca_18(
        exacto_4(("mismo", "misma", "mismos",
                  "mismas")),
        exacto_4(("ser", "sea", "sean",
                  "podrian", "pueden", "podria",
                  "puede")), 4)
    parecidos_2 = bool(
        (casi_3 or parecido_2) and mismo_6
        and not herramienta_5)
    if parecidos_2:
        conceptos.add("casi_igual")
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetido", "repetidos_deja_uno"})
    elif solo_negado_1(("identic", "parecid"))\
            and afirmado_9(
                ("quit", "elimin", "descart")):
        # Parecidos solo negados con quitar
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"casi_igual", "parecidos_entre_listas",
             "parecido"})

    # Una unica ficha de cada repetido: repetido o
    # duplicado afirmado con quedarse con uno solo
    # (unica, unico, sola o solo junto a ficha,
    # fila, registro, copia o ejemplar, o conserva,
    # deja, quedate o manten con uno cerca) es
    # quitar repetidos, no agrupar por el cada o
    # el por de paso. Agrupar las ventas de cada
    # socio por sucursal sigue en agrupar.
    repetido_1 = afirmado_9(
        ("repetid", "duplicad"))
    uno_1 = exacto_4(
        ("unica", "unico", "sola", "solo",
         "uno", "una"))
    ficha_1 = afirmado_9(
        ("ficha", "fila", "registro", "copia",
         "ejemplar"))
    conserva_5 = afirmado_9(
        ("conserv", "quedat", "quedars",
         "manten")) + exacto_4(
        ("deja", "dejar", "dejame"))
    uno_solo_1 = cerca_18(
        exacto_4(("unica", "unico", "sola",
                  "solo")), ficha_1, 4) or cerca_18(
        conserva_5, uno_1, 4)
    if (repetido_1 and uno_solo_1
            and not parecidos_2
            and not herramienta_5):
        conceptos.add("repetidos_deja_uno")
        conceptos.add("repetidas_fila")
        conceptos.difference_update(
            agrupar_8 | {"cada_categoria",
                         "veces_cada"})
    elif solo_negado_1(("repetid", "duplicad"))\
            and afirmado_9(("agrup",)):
        # Repetidos solo negados con agrupar
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"repetidos_deja_uno", "repetidas_fila",
             "duplicado", "repetido"})

    # Descartar lo que entro con fallo en la carga:
    # verbo de quitar afirmado con fallo, error o
    # defecto en estructura de entrada (entraron o
    # llegaron con fallo, fallo en la carga o la
    # importacion, registros con fallo cerca) es
    # quitar filas con errores, no filtrar. Con
    # verbo de ver afirmado y sin quitar, es ver
    # filas con errores. Quedarse solo con los
    # pedidos de hoy sigue en filtrar.
    quitar_5 = afirmado_9(
        ("suprim", "elimin", "borr", "retir",
         "quit", "descart")) + exacto_4(
        ("aparta", "apartar", "apartando",
         "aparten"))
    fallo_1 = afirmado_9(
        ("fallo", "fallos", "error", "errores",
         "defect"))
    entrada_1 = bool(fallo_1) and (
        cerca_18(fallo_1, afirmado_9(
            ("carga", "importacion", "fichero",
             "archivo", "entrada")), 6)
        or cerca_18(fallo_1, afirmado_9(
            ("entraron", "entrado", "llegaron",
             "llegado", "vinieron", "venian")), 4)
        or cerca_18(fallo_1, afirmado_9(
            ("registro", "fila", "ficha",
             "linea")), 5))
    ver_3 = afirmado_9(
        ("ensen", "mostr")) + exacto_4(
        ("ver", "mirar", "mira"))
    # Ensenar antes de borrar, o con el motivo,
    # es ver las filas con errores: el ver manda
    # si va primero o trae el motivo.
    ver_primero_1 = bool(ver_3) and (
        not quitar_5
        or min(ver_3) < min(quitar_5)
        or bool(afirmado_9(("motivo", "antes"))))
    if (quitar_5 and entrada_1
            and not ver_primero_1
            and not herramienta_5):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "ver_errores",
             "filas_incompletas",
             "filas_en_blanco"})
    elif (ver_3 and entrada_1 and ver_primero_1
            and not herramienta_5):
        conceptos.add("ver_errores")
        conceptos.difference_update(
            {"quitar_errores"})
    elif solo_negado_1(
            ("fallo", "fallos", "error",
             "errores")) and afirmado_9(
                ("filtr",)):
        # Fallo solo negado con filtrar afirmado
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"quitar_errores"})

    # Varios ensayos o estudios en una estimacion
    # conjunta: ensayo, estudio, investigacion o
    # experimento con varios o distintos cerca,
    # resultados o efecto afirmados, y estimacion
    # conjunta, global o unica o verbo de reunir,
    # combinar o juntar, es meta-analisis, no
    # prever una serie en el tiempo. Apilar las
    # tablas de cada mes sigue en apilar.
    ensayos_1 = afirmado_9(
        ("ensayo", "estudio", "investigacion",
         "experimento"))
    varios_1 = cerca_18(
        exacto_4(("varios", "varias",
                  "distintos", "distintas",
                  "diferentes", "multiples",
                  "diversos", "diversas")),
        ensayos_1, 3)
    resultados_1 = afirmado_9(
        ("resultado", "efecto"))
    conjunta_1 = cerca_18(
        afirmado_9(("conjunta", "conjunto",
                    "global", "unica", "unico",
                    "combinada", "combinado")),
        afirmado_9(("estimacion", "resultado",
                    "efecto")), 4)
    reunir_1 = afirmado_9(
        ("reun", "combin", "junt", "integr",
         "sintetiz"))
    if (ensayos_1 and varios_1 and resultados_1
            and (conjunta_1 or reunir_1)
            and not herramienta_5):
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"prever", "futuro", "tendencia",
             "futuro_temporal", "esperar_futuro",
             "racha_agota", "futuro_estacional"})
    elif solo_negado_1(
            ("ensayo", "estudio")) and afirmado_9(
                ("prev", "pronostic")):
        # Ensayos solo negados con prever afirmado
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"estudios_varios"})

    # Reglas de si o no ramificadas: reglas
    # afirmadas con ramificadas o con la
    # estructura si o no, sin bosque afirmado, es
    # el arbol de decision, no supervivencia por
    # la palabra abandono de paso. Estimar cuanto
    # tiempo pasara hasta que abandone sigue en
    # supervivencia y el bosque en el suyo.
    reglas_1 = afirmado_9(("regla",))
    ramif_1 = afirmado_9(("ramific",))
    sino_1 = any(
        tokens[i] == "si"
        and i not in negadas_7
        and i + 2 < len(tokens)
        and tokens[i + 1] == "o"
        and tokens[i + 2] == "no"
        for i in range(len(tokens)))
    bosque_2 = afirmado_9(("bosque",))
    if (reglas_1 and (ramif_1 or sino_1)
            and not bosque_2
            and not herramienta_5):
        conceptos.add("arbol_reglas")
        conceptos.add("clasificar")
        conceptos.difference_update(
            {"supervivencia",
             "tiempo_hasta_suceso", "tarda_irse",
             "racha"})
    elif (bosque_2 and afirmado_9(
            ("pred", "clasific", "estim",
             "anticip"))
            and not herramienta_5):
        # Bosque nombrado para predecir: manda
        # sobre la supervivencia de paso por la
        # palabra abandono.
        conceptos.add("bosque_aleatorio")
        conceptos.difference_update(
            {"supervivencia",
             "tiempo_hasta_suceso", "tarda_irse",
             "racha"})
    elif solo_negado_1(("regla", "ramific"))\
            and afirmado_9(("tiempo",)):
        # Reglas solo negadas con el tiempo
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"arbol_reglas"})

    # Ultimo o primer suceso de cada grupo: ultima,
    # ultimo, primer o primera afirmado seguido de
    # un suceso o valor (visita, compra, pedido,
    # fecha, pago, cita, nota, importe...) con
    # cada en la frase, sin fila, ficha o registro
    # entero afirmado junto al ultimo ni quedarse
    # o descartar las viejas, es la medida clasica
    # de agrupar en Trabajo, no quedarse con la
    # ultima fila de cada grupo.
    suceso_3 = (
        "visita", "compra", "venta", "pedido",
        "fecha", "pago", "cita", "llamada",
        "entrega", "acceso", "conexion", "nota",
        "importe", "precio", "valor", "dato",
        "nombre", "ciudad", "producto", "hora",
        "dia", "mes")
    ultimo_1 = [
        i for i in exacto_4(
            ("ultima", "ultimo", "primer",
             "primera", "primero"))
        if i + 1 < len(tokens)
        and tokens[i + 1] in suceso_3]
    # El cada junto al ultimo afirmado cuenta
    # aunque el alcance de lo negado en contraste
    # lo toque de paso: sin quedarte con la ultima
    # fila de cada grupo, de cada socio, cual fue
    # su ultima visita.
    cada_7 = exacto_4(("cada",)) or (
        ultimo_1 and cerca_18(
            posiciones_3(("cada",)), ultimo_1, 6))
    # Quedarse, dejar solo o conservar el ultimo
    # suceso es quedarse con su fila entera, no
    # la medida clasica: deja solo la ultima
    # compra de cada cliente, quedarme con el
    # ultimo pedido. Y de la primera a la ultima
    # con un cambio afirmado es antes y despues
    # en los mismos, no el ultimo clasico suelto.
    quedarse_3 = afirmado_9(
        ("quedat", "quedarm", "quedars",
         "quedar", "conserv")) + exacto_4(
        ("deja", "dejar", "unicamente", "solo",
         "sola"))
    cambio_5 = bool(
        afirmado_9(("cambio", "diferencia",
                    "evolucion"))
        and exacto_4(("primer", "primera",
                      "primero"))
        and exacto_4(("ultima", "ultimo")))
    fila_entera_4 = cerca_18(quedarse_3, ultimo_1, 5)\
        or cambio_5 or cerca_18(
        afirmado_9(("fila", "ficha", "registro",
                    "version", "foto")),
        exacto_4(("ultima", "ultimo", "primer",
                  "primera", "primero",
                  "reciente", "recientes")), 3)\
        or bool(afirmado_9(
            ("vieja", "viejas", "anterior",
             "anteriores")))
    if (ultimo_1 and cada_7
            and not fila_entera_4
            and not herramienta_5):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"ultima_fila", "ultima_ficha",
             "filtro_quedarse", "filtrar"})
    elif solo_negado_1(suceso_3) and afirmado_9(
            ("fila",)):
        # Suceso solo negado con la fila afirmada
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"primero_ultimo_grupo"})

    # -- el oficio manda sobre la
    # palabra suelta (retirar a quienes les falta
    # un dato es quitar filas incompletas sea cual
    # sea el objeto, subir el valor existente un
    # tanto por ciento es modificar valor y no
    # crear una columna, quedarse con columnas y
    # ponerles nombres es seleccionar y renombrar
    # y no filtrar filas, calcular que se fabrica
    # y que se compra para los encargos es
    # necesidades de fabricacion y compra, elegir
    # la tabla que entra en la mesa de calculo es
    # la entrada del banco R y no filtrar, y la
    # red que forman quienes firman juntos es una
    # red de relaciones y no meta-analisis). --
    calculadora_15 = calculadora_14

    # Alcance de la negacion sobre el sintagma
    # entero, con los imperativos e infinitivos de estas
    # familias anadidos.
    imperativos_7 = imperativos_6 + (
        "retira", "sube", "baja", "ponles",
        "ponle", "selecciona", "elige", "escoge",
        "estudia", "calcula", "rellena",
        "comprueba", "anade", "crea", "quita",
        "elimina", "descarta", "preve")
    infinitivos_7 = infinitivos_6 + (
        "retirar", "subir", "bajar", "poner",
        "seleccionar", "elegir", "escoger",
        "estudiar", "calcular", "fabricar",
        "comprar", "renombrar", "quitar",
        "rellenar", "comprobar", "anadir",
        "crear", "eliminar", "descartar",
        "prever")
    negadas_8 = set()
    negadas_fuertes_3 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i >= 2 and\
                tokens[i - 1] == "o" and\
                tokens[i - 2] == "si":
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
                        imperativos_7 + infinitivos_7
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
                    for verbo in imperativos_7):
                break
            if j > i + 2 and tokens[j] in\
                    infinitivos_7 and tokens[j - 1]\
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
                break
            if j > i + 3 and tokens[j] == "con"\
                    and j + 2 < len(tokens)\
                    and tokens[j + 1] in ("la", "el")\
                    and tokens[j + 2] == "calculadora":
                break
            negadas_8.add(j)
            if token != "sin" or (
                    i + 1 < len(tokens)
                    and (tokens[i + 1] in infinitivos_7
                         or tokens[i + 1] in (
                             "ningun", "ninguna",
                             "nada", "de", "que"))):
                negadas_fuertes_3.add(j)

    def afirmado_10(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_8]

    def exacto_5(palabras):
        return [i for i, token in enumerate(tokens)
                if token in palabras
                and i not in negadas_8]

    def cerca_19(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    def solo_negado_2(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            i in negadas_fuertes_3
            for i in posiciones)

    herramienta_6 = afirmado_10(("calculadora",))

    # Retirar a quienes les falta un dato: verbo
    # de quitar afirmado con les o le falta o
    # faltan, o falta junto a un dato o campo,
    # sin la columna pegada al verbo, es quitar
    # filas incompletas sea cual sea el objeto
    # retirado. Rellenar el dato que falta sigue
    # en rellenar vacios y comprobar que no falte
    # en comprobar datos.
    quitar_6 = afirmado_10(
        ("retir", "quit", "elimin", "descart",
         "borr", "suprim", "apart", "desech"))
    falta_9 = cerca_19(
        exacto_5(("les", "le")),
        afirmado_10(("falta", "faltan", "falte",
                    "falten")), 3) or cerca_19(
        afirmado_10(("falta", "faltan", "faltando")),
        afirmado_10(
            ("telefono", "correo", "direccion",
             "nombre", "fecha", "importe", "dato",
             "campo", "nif", "dni", "pais",
             "ciudad", "precio", "saldo",
             "codigo", "cuenta")), 4)
    columna_12 = afirmado_10(("columna", "columnas"))
    if (quitar_6 and falta_9
            and not cerca_19(quitar_6, columna_12, 3)
            and not herramienta_6):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "filas_en_blanco",
             "comprobar", "comprobar_formato",
             "calidad", "calidad_regla",
             "calidad_aviso", "rellenar",
             "rellenar_escribe", "ver_errores",
             "quitar_errores", "falta"})
    elif solo_negado_2(("retir", "quit")) and\
            afirmado_10(("rellen", "comprob")):
        # Retirar solo negado con rellenar o
        # comprobar afirmado en contraste: lo
        # negado no se nombra.
        conceptos.difference_update(
            {"filas_incompletas"})

    # Subir o bajar el valor existente: verbo de
    # direccion afirmado cerca del valor, la
    # columna, el campo, el precio o el importe,
    # con la operacion afirmada (por ciento en
    # dos palabras, porcentaje, puntos, euros,
    # sumandole, restandole...) o el alcance
    # sobre todas las filas o cada registro, sin
    # columna nueva ni anadir o crear, es
    # modificar valor, no anadir una columna con
    # valor fijo. Que suban las ventas cuando
    # baja el precio sin valor ni columna que
    # tocar sigue en correlacion.
    # La rebaja, el aumento o la subida con
    # articulo delante son el nombre del calculo
    # que se pregunta, no el verbo que toca el
    # valor: que porcentaje es la rebaja sobre la
    # tarifa sigue en la calculadora.
    direccion_3 = [
        i for i in afirmado_10(
            ("sube", "subir", "subiendo", "baja",
             "bajar", "bajando", "aumenta",
             "aumentar", "reduce", "reducir",
             "incrementa", "incrementar", "rebaja",
             "rebajar", "eleva", "elevar",
             "disminuye", "disminuir"))
        if i == 0 or tokens[i - 1] not in (
            "la", "el", "una", "un", "las", "los")]
    valor_5 = afirmado_10(
        ("valor", "valores", "columna", "campo",
         "precio", "importe", "sueldo", "tarifa",
         "saldo", "cantidad"))
    por_ciento_1 = any(
        tokens[i] == "por"
        and i not in negadas_8
        and i + 1 < len(tokens)
        and tokens[i + 1] == "ciento"
        for i in range(len(tokens)))
    operacion_6 = por_ciento_1 or bool(afirmado_10(
        ("porcentaje", "puntos", "euro", "euros",
         "sumandole", "sumando", "sumarle",
         "restandole", "restando", "restarle",
         "multiplicando", "dividiendo",
         "anadiendo", "quitando")))
    alcance_2 = cerca_19(
        exacto_5(("todas", "todos", "cada")),
        afirmado_10(("fila", "filas", "registro",
                    "registros", "linea", "lineas")),
        3)
    crear_5 = afirmado_10(
        ("nueva", "nuevo", "anad", "crea",
         "crear", "agrega"))
    if (direccion_3 and valor_5
            and cerca_19(direccion_3, valor_5, 7)
            and (operacion_6 or alcance_2)
            and not crear_5
            and not herramienta_6):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            agrupar_8 | calculadora_15 | {
                "valor_fijo", "corregir_celda",
                "columna_condicion", "sube", "baja",
                "sube_baja", "relacion",
                "columna_nueva", "calculo_fila",
                "extremo_grupo", "categoria"})
    elif solo_negado_2(
            ("sube", "subir", "baja", "bajar"))\
            and afirmado_10(("anad", "crea")):
        # Subir o bajar solo negado con anadir o
        # crear afirmado en contraste: lo negado
        # no se nombra.
        conceptos.difference_update(
            {"operar_valores"})

    # Quedarse con columnas y ponerles nombres:
    # quedarse, seleccionar, elegir, conservar o
    # dejar solo afirmado con columnas afirmadas
    # y poner, dar o cambiar nombres o renombrar
    # afirmado, es seleccionar y renombrar
    # columnas, no filtrar filas. Quedarse solo
    # con los pedidos de hoy sin columnas ni
    # nombres sigue en filtrar.
    quedarse_col_1 = afirmado_10(
        ("quedat", "quedarm", "quedars", "quedar",
         "seleccion", "elig", "escog", "conserv",
         "renombr")) + exacto_5(
        ("deja", "dejar", "dejame"))
    nombres_3 = cerca_19(
        afirmado_10(
            ("pon", "poner", "ponle", "ponles",
             "dar", "dales", "cambi", "llam",
             "renombr")),
        afirmado_10(("nombre", "nombres")), 4)\
        or bool(afirmado_10(("renombr",)))
    if (quedarse_col_1 and columna_12 and nombres_3
            and not herramienta_6):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "quedarse", "solo",
             "eliminar_columna", "umbral"})
    elif solo_negado_2(("nombre", "nombres"))\
            and afirmado_10(("filtr",)):
        # Nombres solo negados con filtrar
        # afirmado en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna"})

    # Calcular que se fabrica y que se compra
    # para los encargos: fabricar, producir o
    # elaborar afirmado y comprar, adquirir o
    # pedir afirmado, con encargos, pedidos,
    # demanda o necesidades afirmados y calcular,
    # que toca, hay que, debemos, para atender o
    # cubrir, o la estructura que... y que... con
    # fuera junto a comprar, es necesidades de
    # fabricacion y compra. Prever la demanda
    # sigue en prever una serie y el coste de
    # fabricar cada plato en coste de receta.
    fabricar_1 = afirmado_10(
        ("fabric", "produc", "elabor"))
    comprar_1 = afirmado_10(
        ("compr", "adquir", "pedir", "pidiendo",
         "encargar"))
    encargos_2 = afirmado_10(
        ("encargo", "pedido", "demanda",
         "necesidad"))
    que_que_1 = len(exacto_5(("que",))) >= 2
    marco_1 = bool(afirmado_10(
        ("calcula", "calcular", "toca", "debemos",
         "deberia", "conviene", "necesitamos")))\
        or cerca_19(exacto_5(("hay", "habra")),
                   exacto_5(("que",)), 2)\
        or cerca_19(exacto_5(("para",)),
                   afirmado_10(
                       ("atender", "cubrir",
                        "cumplir", "satisfacer",
                        "servir")), 2)\
        or (que_que_1 and cerca_19(
            comprar_1, exacto_5(("fuera",)), 3))
    if (fabricar_1 and comprar_1 and encargos_2
            and marco_1
            and not herramienta_6):
        conceptos.add("necesidades")
        conceptos.add("necesidades_compra")
        conceptos.difference_update(
            agrupar_8 | calculadora_15 | {
                "prever", "futuro", "futuro_temporal",
                "esperar_futuro", "tendencia",
                "racha_agota", "futuro_estacional",
                "coste_receta", "dimension"})
    elif solo_negado_2(("fabric", "produc"))\
            and afirmado_10(("prev", "pronostic")):
        # Fabricar solo negado con prever afirmado
        # en contraste: lo negado no se nombra y lo
        # afirmado manda en prever una serie.
        conceptos.add("prever")
        conceptos.difference_update(
            {"necesidades", "necesidades_compra"})

    # Elegir la tabla que entra en la mesa de
    # calculo: seleccionar, elegir o escoger
    # afirmado con tabla afirmada y mesa de
    # calculo, mesa junto a la tabla o banco R
    # afirmados, es elegir tabla del banco R, no
    # filtrar filas. Elegir la tabla de clientes
    # para unirla con la de pedidos sin mesa ni
    # banco R sigue en unir tablas.
    elegir_1 = afirmado_10(
        ("seleccion", "elig", "escog", "elegir"))
    tabla_6 = afirmado_10(("tabla", "tablas"))
    mesa_3 = afirmado_10(("mesa",))
    banco_r_1 = cerca_19(
        afirmado_10(("banco",)),
        exacto_5(("r", "calculo")), 3)
    if (elegir_1 and tabla_6
            and (cerca_19(tabla_6, mesa_3, 8)
                 or banco_r_1)
            and not herramienta_6):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "quedarse", "solo"})
    elif solo_negado_2(("mesa",)) and\
            afirmado_10(("filtr",)):
        # Mesa solo negada con filtrar afirmado en
        # contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"elegir_tabla_r"})

    # La red que forman quienes firman o colaboran
    # juntos: red afirmada con forman, formada,
    # relaciones, conexiones, enlaces, vinculos o
    # entre cerca, o firmar, colaborar o trabajar
    # juntos o entre si afirmado, es medir una
    # red de relaciones, no combinar resultados
    # de estudios. Combinar varios estudios en
    # una estimacion conjunta sin red sigue en
    # meta-analisis y la relacion entre precio y
    # ventas en correlacion.
    red_3 = exacto_5(("red", "redes"))
    vinculo_2 = cerca_19(
        red_3,
        afirmado_10(
            ("forman", "formada", "formado",
             "relacion", "conexion", "enlace",
             "vinculo", "entre", "tejida",
             "tejen")), 6)
    juntos_1 = cerca_19(
        afirmado_10(
            ("firman", "firmar", "colabor",
             "trabajan", "publican")),
        exacto_5(("juntos", "juntas", "entre")),
        5)
    if ((red_3 and (vinculo_2 or juntos_1))
            or (juntos_1 and afirmado_10(
                ("investigador", "autor", "socio",
                 "persona", "equipo", "empresa")))
            ) and not herramienta_6:
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"estudios_varios", "estudios",
             "dimension"})
    elif solo_negado_2(("red",)) and\
            afirmado_10(("estudio", "ensayo")):
        # Red solo negada con estudios afirmados
        # en contraste: lo negado no se nombra.
        conceptos.difference_update(
            {"red_relaciones"})

    # -- el oficio manda sobre la
    # palabra suelta (retirar a quienes no les
    # consta un dato es quitar filas incompletas
    # y no filas con errores, descartar los que
    # entraron marcados con error en la ultima
    # carga es quitar filas con errores y no la
    # ultima fila de cada grupo, un diagnostico
    # general de como de limpia esta la tabla es
    # comprobar calidad en Trabajo y no elegir
    # tabla en R, comparar con alumnos agrupados
    # en aulas y centros es mixtos y no ANCOVA,
    # contrastar la media contra un valor
    # prometido es comparar contra una referencia
    # y no esperado y real, y comparar varias
    # oficinas en varias medidas a la vez es
    # MANOVA y no comparar grupos). --
    calculadora_16 = calculadora_15

    # Alcance de la negacion sobre el sintagma
    # entero, con los imperativos e infinitivos de estas
    # familias anadidos.
    imperativos_8 = imperativos_7 + (
        "haz", "revisa", "audita", "compara",
        "contrasta", "muestra", "ajusta", "mira",
        "dibuja", "quedate", "verifica")
    infinitivos_8 = infinitivos_7 + (
        "hacer", "revisar", "auditar", "comparar",
        "contrastar", "ajustar", "mirar",
        "dibujar", "quedarse", "verificar")
    negadas_9 = set()
    negadas_fuertes_4 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i >= 2 and\
                tokens[i - 1] == "o" and\
                tokens[i - 2] == "si":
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
                        imperativos_8 + infinitivos_8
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
                    for verbo in imperativos_8):
                break
            if j > i + 2 and tokens[j] in\
                    infinitivos_8 and tokens[j - 1]\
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
                break
            if j > i + 3 and tokens[j] == "con"\
                    and j + 2 < len(tokens)\
                    and tokens[j + 1] in ("la", "el")\
                    and tokens[j + 2] == "calculadora":
                break
            negadas_9.add(j)
            if token != "sin" or (
                    i + 1 < len(tokens)
                    and (tokens[i + 1] in infinitivos_8
                         or tokens[i + 1] in (
                             "ningun", "ninguna",
                             "nada", "de", "que"))):
                negadas_fuertes_4.add(j)

    def afirmado_11(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_9]

    def exacto_6(palabras):
        return [i for i, token in enumerate(tokens)
                if token in palabras
                and i not in negadas_9]

    def cerca_20(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    def solo_negado_3(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            i in negadas_fuertes_4
            for i in posiciones)

    herramienta_7 = afirmado_11(("calculadora",))
    # Apartadas o aparte describen las filas o
    # donde se muestran, no son el verbo de
    # quitar: ensenarme las filas apartadas por
    # error es verlas, no quitarlas.
    quitar_7 = [
        i for i in afirmado_11(
            ("retir", "quit", "elimin", "descart",
             "borr", "suprim", "apart", "desech"))
        if tokens[i] != "aparte"
        and not tokens[i].startswith(
            ("apartad", "apartaste"))]
    columna_13 = afirmado_11(("columna", "columnas"))

    # Retirar a quienes no les consta un dato:
    # verbo de quitar afirmado con la ausencia
    # del dato registrado (no consta, no figura,
    # no aparece, no se conoce, sin registrar,
    # desconocido) junto a un dato o campo, sin
    # la columna pegada al verbo, es quitar filas
    # incompletas, no filas con errores. Ese no
    # es la ausencia del dato, no la negacion de
    # la tarea: si el verbo de quitar va negado
    # la regla no enciende y rellenar donde no
    # consta sigue en rellenar vacios.
    ausencia_3 = []
    for i, token in enumerate(tokens):
        if token in ("no", "sin"):
            siguientes = tokens[i + 1:i + 4]
            if any(t.startswith(
                    ("consta", "conste", "figura",
                     "figuren", "aparece", "aparezca",
                     "registrad", "registrar",
                     "conoce", "conozca", "sabe",
                     "sepa"))
                   for t in siguientes):
                ausencia_3.append(i)
        if token.startswith(("desconocid",
                             "ausente")):
            ausencia_3.append(i)
    dato_3 = posiciones_3(
        ("fecha", "correo", "telefono", "importe",
         "nombre", "direccion", "dato", "campo",
         "nacimiento", "nif", "dni", "pais",
         "ciudad", "precio", "saldo", "codigo",
         "cuenta"))
    if (quitar_7 and ausencia_3
            and cerca_20(ausencia_3, dato_3, 7)
            and not cerca_20(quitar_7, columna_13, 3)
            and not herramienta_7):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja",
             "otra_tabla", "quitar_errores",
             "ver_errores",
             "filtrar", "filtro_quedarse",
             "filtro_fuerte", "filas_en_blanco",
             "rellenar", "rellenar_escribe",
             "comprobar", "calidad", "falta"})
    elif solo_negado_3(("retir", "quit",
                        "elimin", "descart")) and\
            afirmado_11(("rellen", "comprob")):
        # Quitar solo negado con rellenar o
        # comprobar afirmado en contraste: lo
        # negado no se nombra.
        conceptos.difference_update(
            {"filas_incompletas", "quitar_errores",
             "filas_en_blanco", "sin_pareja_llano",
             "pareja", "otra_tabla"})

    # Descartar los que entraron marcados con
    # error: verbo de quitar afirmado con error
    # afirmado en estructura de fila que entro
    # marcada (marcados, senalados, entraron,
    # llegaron o cargados con error, o error
    # junto a la carga o la importacion), es
    # quitar filas con errores; la ultima carga
    # es cuando entraron, no la ultima fila de
    # cada grupo. Ver las filas marcadas con
    # error sigue en ver filas con errores y
    # quedarse con la ultima fila de cada
    # cliente sin errores marcados en su pieza.
    error_3 = afirmado_11(
        ("error", "errone", "fallo", "fallos"))
    marcado_1 = afirmado_11(
        ("marcad", "senalad", "entraron",
         "entrando", "llegaron", "vinieron",
         "cargad", "importad", "detectad"))
    carga_1 = afirmado_11(
        ("carga", "importacion", "entrada",
         "llegada"))
    filas_5 = afirmado_11(
        ("registro", "fila", "linea", "ficha",
         "renglon"))
    estructura_error_1 = bool(error_3) and (
        cerca_20(error_3, marcado_1, 6)
        or cerca_20(error_3, carga_1, 6)
        or cerca_20(error_3, filas_5, 8))
    ver_4 = afirmado_11(
        ("ver", "muestra", "mostrar", "ensena",
         "ensenar"))
    # Ver primero manda: ensenarme las filas
    # apartadas por error antes de borrar nada es
    # verlas; descartarlas y luego mostrar el
    # resultado sigue siendo quitarlas.
    ver_primero_2 = bool(ver_4) and (
        not quitar_7 or min(ver_4) < min(quitar_7))
    if (quitar_7 and estructura_error_1
            and not ver_primero_2
            and not herramienta_7):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja",
             "otra_tabla", "ultima_fila",
             "ultima_ficha", "extremo_grupo",
             "primero_ultimo_grupo", "ver_errores",
             "filtrar",
             "filtro_quedarse", "filtro_fuerte"})
    elif (ver_4 and estructura_error_1
            and ver_primero_2
            and not herramienta_7):
        conceptos.add("ver_errores")
        conceptos.difference_update(
            {"ultima_fila", "ultima_ficha",
             "extremo_grupo", "primero_ultimo_grupo",
             "quitar_errores", "primeras_filas",
             "muestra", "muestra_auditoria"})
    elif solo_negado_3(("error", "errone")) and\
            afirmado_11(("ultima", "ultimo")):
        # Error solo negado con la ultima fila
        # afirmada en contraste: lo negado no se
        # nombra.
        conceptos.difference_update(
            {"quitar_errores", "ver_errores"})

    # Diagnostico general de limpieza de la
    # tabla: diagnostico, revision o auditoria
    # afirmado, o estado general afirmado, con
    # limpia, limpieza, calidad o sucia afirmada
    # y tabla, datos o fichero afirmados, es
    # comprobar calidad en Trabajo, no elegir
    # tabla en el banco R. Dibujar un grafico de
    # diagnostico de residuos sigue en grafico
    # de diagnostico y elegir la tabla que entra
    # en la mesa de calculo en elegir tabla.
    marco_2 = afirmado_11(
        ("diagnost", "revis", "audit"))
    if not marco_2 and cerca_20(
            exacto_6(("estado",)),
            exacto_6(("general",)), 3):
        marco_2 = exacto_6(("estado",))
    limpia_1 = afirmado_11(
        ("limpia", "limpio", "limpieza",
         "calidad", "sucia", "sucio", "suciedad"))
    tabla_7 = afirmado_11(
        ("tabla", "datos", "fichero", "archivo",
         "listado", "padron"))
    if (marco_2 and limpia_1 and tabla_7
            and cerca_20(marco_2, limpia_1, 8)
            and not herramienta_7):
        conceptos.add("calidad")
        conceptos.add("comprobar")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja",
             "otra_tabla", "elegir_tabla_r",
             "grafico_diagnostico",
             "dimension", "grafico", "grafico_forma"})
    elif solo_negado_3(("diagnost", "limpieza",
                        "limpia")) and\
            afirmado_11(("elig", "seleccion",
                        "mesa")):
        # Diagnostico de limpieza solo negado con
        # elegir tabla afirmado en contraste: lo
        # negado no se nombra.
        conceptos.difference_update(
            {"calidad", "comprobar",
             "calidad_aviso", "calidad_regla",
             "grafico_diagnostico"})

    # Comparar con grupos dentro de grupos en
    # dos niveles: compara o contrasta afirmado
    # con estructura anidada afirmada (agrupados
    # o anidados en un nivel y otro, o dos
    # dentro de seguidos), es mixtos; el
    # teniendo en cuenta de la estructura
    # anidada no es ajustar por otra columna.
    # Comparar teniendo en cuenta la nota
    # inicial o ajustando por la edad, sin
    # niveles anidados, sigue en ANCOVA.
    compara_7 = afirmado_11(
        ("compar", "contrast"))
    agrupado_1 = afirmado_11(
        ("agrupad", "anidad", "agrupan"))
    dentro_3 = exacto_6(("dentro",))
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {
                "i",
                "token",
                "j",
                "calculadora_16",
                "negadas_9",
                "afirmado_11",
                "exacto_6",
                "cerca_20",
                "solo_negado_3",
                "herramienta_7",
                "quitar_7",
                "columna_13",
                "compara_7",
                "agrupado_1",
                "dentro_3",
            }
        }
    )
