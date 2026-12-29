"""La misma tarea contada con otros sinónimos: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _LEXICO_INTENCION, _casa_raiz, _cerca, _hay_raiz

__all__ = ["aplicar_sinonimos_1"]


def aplicar_sinonimos_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    posiciones_3 = contexto.get("posiciones_3")
    medida_negada_1 = contexto.get("medida_negada_1")
    sin_calcular_1 = contexto.get("sin_calcular_1")
    herramienta_7 = contexto.get("herramienta_7")
    afirmado_11 = contexto.get("afirmado_11")
    cerca_9 = contexto.get("cerca_9")
    secuencia_4 = contexto.get("secuencia_4")
    # Calculo afirmado tras la medida negada:
    # sin calcular la media, que porcentaje del
    # total representa cada provincia, es
    # agrupar con calculo en el banco R; el
    # alcance de la negacion apagaba el
    # porcentaje afirmado que va detras. La suma
    # clasica sin porcentaje ni mediana detras
    # sigue en Trabajo.
    calculo_afirmado_1 = [
        j for j in posiciones_3(
            ("porcentaje", "proporcion",
             "percentil", "mediana", "promedio"))
        if medida_negada_1
        and j > medida_negada_1[0]
        and not any(
            token in ("ni", "no", "sin")
            for token in tokens[max(0, j - 2):j])]
    if (sin_calcular_1 and medida_negada_1
            and calculo_afirmado_1
            and any(
                tokens[j] in ("por", "cada", "segun")
                and _hay_raiz(
                    tokens[j + 1:j + 3],
                    _LEXICO_INTENCION["dimension"])
                for j in range(len(tokens))
                if j > calculo_afirmado_1[0])
            and not herramienta_7):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        if posiciones_3(
                ("porcentaje", "proporcion")):
            conceptos.add("parte_cien")
        else:
            conceptos.add("valor_central_grupo")
        conceptos.difference_update(
            {"agrupacion_clasica"})

    # Lectura sin consumo: quitar o ver las
    # filas con errores de lectura no es el
    # consumo entre lecturas; sin consumo,
    # contador ni suministro afirmado, la raiz
    # de lectura no enciende su pieza. El
    # consumo entre lecturas del contador sigue
    # en la suya.
    if ({"quitar_errores", "ver_errores"}
            & conceptos
            and not afirmado_11(
                ("consum", "contador", "kwh",
                 "suministro", "electricidad"))
            and not herramienta_7):
        conceptos.discard("consumo")

    # Parte de la fecha sin patron de texto:
    # sacar el mes o el dia de la fecha en una
    # columna aparte no es extraer patrones de
    # un texto; sin texto, patron, correo o
    # telefono afirmado, la fecha no enciende
    # extraer patrones. Extraer los codigos del
    # texto de las direcciones sigue en su pieza.
    if ("parte_fecha" in conceptos
            and not afirmado_11(
                ("texto", "patron", "patrones",
                 "correo", "email", "telefono",
                 "postal", "dni", "iban",
                 "comentario", "comentarios",
                 "notas"))
            and not herramienta_7):
        conceptos.discard("extraer_patron")

    # -- La tarea contada con
    # otros sinonimos de la misma pieza. Cada regla lee
    # la estructura (accion + condicion), no la frase, y
    # el negador pegado al verbo de accion no la
    # enciende: lo negado no se propone.
    def afirmado_13(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Quitar filas incompletas: separar, apartar o
    # aislar a quienes les falta un dato de contacto o
    # de ficha (correo, telefono, direccion...) es la
    # misma pieza que quitar las incompletas, aunque no
    # se diga fila ni quitar. Rellenar o completar el
    # hueco es otra pieza y no la enciende.
    campos_2 = ("correo", "email", "telefono", "movil",
                "direccion", "nombre", "fecha", "dni",
                "ciudad", "provincia", "campo", "dato",
                "importe", "cliente", "contacto")
    if (afirmado_13(("separ", "apart", "aisl", "quit",
                    "elimin", "descart", "exclu", "retir"))
            and (_cerca(tokens, ("falta", "faltan", "falte",
                                 "faltando"), campos_2,
                        ventana=4)
                 # «Sin ningun dato» es la fila vacia,
                 # no la incompleta: tras «sin» solo
                 # cuentan los campos de ficha.
                 or _cerca(tokens, ("sin",),
                           tuple(c for c in campos_2
                                 if c not in ("dato",
                                              "campo",
                                              "importe")),
                           ventana=2))
            and not _hay_raiz(tokens, ("rellen", "complet"))
            and not _hay_raiz(tokens, ("cobr", "pag"))):
        conceptos.add("filas_incompletas")

    # Quitar filas con errores: excluir, quitar o
    # descartar lo que no tiene un formato valido, esta
    # mal formado o trae el formato erroneo es quitar
    # las filas con errores; comprobar o validar el
    # formato sin sacarlas sigue en comprobar datos, y
    # verlas o mostrarlas, en ver filas con errores.
    formato_malo_1 = (
        _cerca(tokens, ("formato",),
               ("invalid", "errone", "incorrect", "malo",
                "mala"), ventana=2)
        or _cerca(tokens, ("no", "sin"), ("formato",),
                  ventana=4)
        or _cerca(tokens, ("mal",),
                  ("formad", "formatead", "escrit"),
                  ventana=2)
        or _hay_raiz(tokens, ("malformad",)))
    if (formato_malo_1
            and afirmado_13(("exclu", "quit", "elimin",
                            "descart", "borr", "suprim",
                            "retir", "apart", "separ",
                            "fuera"))
            and not _hay_raiz(tokens, ("ver", "mostr",
                                       "ensen"))):
        conceptos.add("quitar_errores")

    # Unir dos tablas: combinar o fusionar dos listas
    # por su codigo o clave, o en una sola tabla, es
    # unir tablas. Las formas exactas dejan fuera las
    # combinaciones esperadas y combinar estudios.
    combina_1 = any(
        token in ("combina", "combinan", "combinar",
                  "combinando", "combine", "combines",
                  "fusiona", "fusionan", "fusionar",
                  "fusionando", "mezcla", "mezclan",
                  "mezclar", "mezclando")
        and not any(
            previo in ("no", "sin", "nunca", "ni")
            for previo in tokens[max(0, i - 2):i])
        for i, token in enumerate(tokens))
    if (combina_1
            and ("clave" in conceptos
                 or _cerca(tokens, ("una", "un"),
                           ("sola", "solo"), ventana=2)
                 or _hay_raiz(tokens, ("tabla", "tablas",
                                       "lista", "listas",
                                       "fichero",
                                       "archivo")))
            and not _hay_raiz(tokens, ("estudi", "columna",
                                       "texto"))):
        conceptos.add("unir_tablas_llano")
        conceptos.discard("agrupacion_clasica")

    # Comparar contra una referencia: contrastar si la
    # media o el promedio difiere del valor numerico
    # anunciado, de la etiqueta o prometido es una sola
    # muestra contra su referencia, no dos grupos entre
    # si. Sin valor de referencia, la media entre
    # grupos sigue en comparar grupos.
    referencia_4 = _hay_raiz(
        tokens, ("anunciad", "etiqueta", "prometid",
                 "objetivo", "esperad", "declarad",
                 "nominal", "envase", "folleto",
                 "referencia", "fijad", "marcad"))\
        or "meta" in tokens
    if (afirmado_13(("contrast", "compar", "difier",
                    "difer", "apart", "desvia"))
            and _hay_raiz(tokens, ("media", "promedio",
                                   "mediana", "medio"))
            and any(t.isdigit() for t in tokens)
            and referencia_4
            and not _hay_raiz(tokens, ("equivalen",
                                       "tolerancia"))):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"calculo", "calculo_grupo", "diferencia",
             "comparar"})

    # Segmentar por comportamiento: segmentar o agrupar
    # clientes o usuarios por su frecuencia de compra,
    # su recencia, su ultima visita o compra o sus
    # habitos es segmentar por comportamiento; por
    # parecido entre si sigue en clustering y por
    # tramos de importe, en segmentar por valor.
    conducta_1 = (
        afirmado_13(("recencia", "habit",
                    "comportamient"), ventana=4)
        or (afirmado_13(("frecuencia",), ventana=4)
            and _cerca(tokens, ("frecuencia",),
                       ("compra", "visita", "pedido",
                        "cliente"), ventana=3))
        or (afirmado_13(("ultima", "ultimo"), ventana=4)
            and _cerca(tokens, ("ultima", "ultimo"),
                       ("visita", "compra", "pedido",
                        "vez"), ventana=3))
        or _cerca(tokens, ("hace",), ("cuanto",),
                  ventana=2))
    if (afirmado_13(("segment", "agrup"))
            and conducta_1
            and not _hay_raiz(tokens, ("parec", "similar",
                                       "semejant"))):
        conceptos.add("segmentar_comportamiento")
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo",
             "cada_grupo", "segun_grupo"})

    # Agrupar clasico por caja: la caja registradora es
    # una dimension como la sede o la tienda; cuanto se
    # ha ingresado, vendido o cobrado en cada caja es
    # agrupar en Trabajo. Repetir pasos exige pasos,
    # proceso, flujo, bloque o el mismo resumen: sin
    # eso, «cada caja» no repite ningun cierre.
    if ("agrupacion_clasica" in conceptos
            and "total_clasico" in conceptos
            and not _hay_raiz(
                tokens, ("pasos", "proceso", "flujo",
                         "bloque", "resumen", "informe",
                         "cierre", "preparacion",
                         "limpieza", "repet", "repit",
                         "mismo", "misma"))):
        conceptos.discard("repetir_cierre")

    # Resta en cada fila o caja: restar una cantidad de
    # otra en cada unidad (el embalaje del peso total,
    # el descuento del precio) es calculo fila a fila
    # de la calculadora, no el peso total agrupado ni
    # un calculo por grupo del banco R.
    # Formas exactas: «restaurante» no es restar.
    resta_1 = any(
        token in ("resta", "restar", "restando", "reste",
                  "resten", "restas", "restamos",
                  "descuenta", "descontar", "descontando",
                  "descuente", "descuenten")
        and not any(
            previo in ("no", "sin", "nunca", "ni")
            for previo in tokens[max(0, i - 2):i])
        for i, token in enumerate(tokens))
    if resta_1 and "cada" in tokens:
        conceptos.difference_update(
            {"peso_total", "calculo_grupo",
             "veces_peso"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    # Cada regla lee la estructura (accion + condicion),
    # no la frase, y el negador pegado al verbo de accion
    # no la enciende: lo negado no se propone.
    def afirmado_14(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Apilar: unir o poner las listas una tras otra o
    # una debajo de otra es apilar filas en vertical, no
    # unir columnas en horizontal. Unir nombre y
    # apellidos en una columna sigue en unir columnas.
    vertical_1 = (
        cerca_9(("tras",), ("otra", "otro"), 1)
        or cerca_9(("debajo",), ("otra", "otro"), 2)
        or "vertical" in tokens)
    if (vertical_1
            and afirmado_14(("une", "unir", "junta",
                            "juntar", "pon", "poner",
                            "anade", "anadir", "pega",
                            "pegar", "apila", "apilar"))
            and _hay_raiz(tokens, ("lista", "tabla",
                                   "hoja", "fichero",
                                   "archivo", "fila",
                                   "filas", "registro",
                                   "registros"))
            and not _hay_raiz(tokens, ("columna",
                                       "columnas"))):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"unir_columnas", "unir_textos"})

    # Crear un calendario: crear o generar una tabla
    # con un dia, una semana o un mes por fila, dia a
    # dia o cada dia, entre dos fechas o meses, es
    # crear el calendario; el rango no es una resta de
    # fechas. Los dias entre dos fechas sin crear tabla
    # siguen en calcular con fechas y las combinaciones
    # esperadas, en su pieza.
    unidad_fila_1 = (
        cerca_9(("dia", "dias", "semana", "semanas",
                 "mes", "meses"), ("fila", "filas"), 3)
        or secuencia_4("dia", "a", "dia")
        or secuencia_4("mes", "a", "mes")
        or cerca_9(("cada",), ("dia", "semana", "mes"),
                   2))
    rango_2 = ("entre" in tokens
               or ("desde" in tokens
                   and "hasta" in tokens)
               or "mes_nombre" in conceptos)
    if (afirmado_14(("crea", "crear", "creando",
                    "genera", "generar", "generando",
                    "monta", "montar"))
            and unidad_fila_1 and rango_2
            and _hay_raiz(tokens, ("tabla", "lista",
                                   "calendario", "fila",
                                   "filas"))):
        conceptos.add("crear_calendario")
        conceptos.discard("dias_entre")

    # Quedarse con una parte del texto: crear o sacar
    # una columna con el prefijo o el sufijo, o con las
    # primeras o ultimas letras, caracteres o digitos
    # de un codigo o referencia, es quedarse con una
    # parte del texto; la columna nueva trae un trozo
    # de texto, no un calculo de la calculadora. El
    # patron con expresion regular sigue en extraer
    # patron y las primeras filas, en su pieza.
    trozo_2 = (
        _hay_raiz(tokens, ("prefijo", "sufijo"))
        or cerca_9(("primeras", "primeros", "ultimas",
                    "ultimos"),
                   ("letra", "letras", "caracter",
                    "caracteres", "digito", "digitos"),
                   4))
    if (trozo_2
            and afirmado_14(("crea", "crear", "saca",
                            "sacar", "extrae", "extraer",
                            "quedate", "quedarse",
                            "obten", "obtener", "pon",
                            "poner", "deja", "dejar"))
            and not _hay_raiz(tokens, ("patron",
                                       "expresion",
                                       "regular"))):
        conceptos.add("parte_del_texto")
        conceptos.add("parte_texto")
        conceptos.discard("columna_nueva")

    # Comparar varias medidas a la vez: comparar o
    # contrastar a la vez, al mismo tiempo o
    # conjuntamente una enumeracion de medidas entre
    # grupos es la variante de varias medidas, no
    # comparar grupos de una en una. Una sola medida
    # entre dos grupos sigue en comparar grupos y dos
    # series a la vez en un grafico, en grafico.
    simultaneo_1 = (
        secuencia_4("a", "la", "vez")
        or secuencia_4("al", "mismo", "tiempo")
        or _hay_raiz(tokens, ("conjuntamente",
                              "simultaneamente")))
    # La enumeracion de medidas va entre el «a la vez»
    # y el «entre» de los grupos: «a la vez y dime que
    # pares difieren entre si» es una sola medida entre
    # varias zonas (ANOVA), no varias medidas.
    fin_simultaneo_1 = max(
        (i + 3 for i in range(len(tokens) - 2)
         if tokens[i:i + 3] in (["a", "la", "vez"],
                                ["al", "mismo",
                                 "tiempo"])),
        default=0)
    enumeracion_3 = any(
        token == "entre" and i + 1 < len(tokens)
        and tokens[i + 1] != "si"
        and "y" in tokens[fin_simultaneo_1 + 1:i]
        and i - fin_simultaneo_1 >= 3
        for i, token in enumerate(tokens))
    if (afirmado_14(("compara", "comparar", "comparando",
                    "difier", "contrasta", "contrastar"))
            and simultaneo_1 and enumeracion_3):
        conceptos.add("varias_medidas_manova")

    # Peso total fisico por grupo: el peso total
    # entregado, cargado o transportado por cada
    # furgoneta, camion o reparto, en kilos o
    # toneladas, es la suma clasica por grupo de
    # Trabajo, no el peso de cada grupo en el total.
    # El peso de cada canal en o sobre el total, el
    # peso relativo y la media ponderada siguen en el
    # banco R.
    fisico_1 = _hay_raiz(
        tokens, ("entregad", "cargad", "transportad",
                 "recogid", "enviad", "descargad",
                 "kg", "kilo", "kilos", "tonelada",
                 "toneladas", "gramo", "gramos",
                 "furgoneta", "furgonetas", "camion",
                 "camiones", "vehiculo", "vehiculos",
                 "reparto", "paquete", "paquetes",
                 "saco", "sacos", "palet", "palets"))
    cuota_1 = (
        cerca_9(("en", "sobre"), ("total",), 2)
        or _hay_raiz(tokens, ("relativo", "relativa",
                              "representa", "supone",
                              "porcentaje", "ponderad")))
    if ("peso_total" in conceptos and fisico_1
            and not cuota_1
            and not _hay_raiz(tokens, ("media",
                                       "promedio"))):
        conceptos.difference_update(
            {"peso_total", "calculo", "calculo_grupo"})
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")

    # Importe clasico en cada grupo: cuanto se gasto,
    # ingreso, vendio, facturo o cobro en o por cada
    # obra, proyecto o tienda es agrupar en Trabajo,
    # aunque el sustantivo no este en el lexico de
    # dimensiones. La media o el porcentaje por grupo
    # siguen en el banco R, lo que falta por cobrar en
    # su pieza y el precio por hora o unidad, en la
    # calculadora.
    importe_1 = afirmado_14(
        ("gast", "ingres", "vend", "factur", "cobr",
         "recaud", "pagad", "pagaron", "pagando"))
    cada_grupo_2 = any(
        token == "cada" and i + 1 < len(tokens)
        and tokens[i + 1] not in (
            "vez", "dia", "semana", "mes", "ano",
            "hora", "fila", "columna", "euro", "euros",
            "unidad", "unidades", "kilo", "kilos")
        # «En cada obra» o «por cada proyecto»: el
        # «cada cosa por su lado» de una regresion o el
        # «cada modo» de la parte del total no agrupan
        # un importe clasico.
        and i > 0 and tokens[i - 1] in ("en", "por")
        for i, token in enumerate(tokens))
    if (importe_1 and cada_grupo_2
            and not _hay_raiz(
                tokens, ("media", "mediana", "promedio",
                         "porcentaje", "percentil",
                         "dispersion", "falta", "faltan",
                         "pendiente", "debe", "deben",
                         # Comparar lo presupuestado o
                         # esperado con lo gastado o
                         # vendido en cada grupo es
                         # comparar cantidades, y el
                         # margen por cada euro vendido
                         # es ratio de la calculadora.
                         "compara", "comparar",
                         "contrasta", "contrastar",
                         "presupuest", "esperad",
                         "desviacion", "margen",
                         "benefici", "rentabil",
                         "ratio"))
            and not cerca_9(("por",),
                            ("hora", "unidad", "kilo",
                             "litro", "metro"), 2)):
        conceptos.add("cada_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")

    # Quitar acentos conservando el caso: dejar los
    # nombres o el texto sin tildes o sin acentos
    # manteniendo o conservando las mayusculas o
    # minusculas como estan es quitar acentos con el
    # caso conservado, no poner mayusculas. Pasar a
    # mayusculas conservando las tildes sigue en su
    # pieza y sin quitar los acentos niega la accion:
    # no enciende ninguna de las dos.
    sin_tildes_1 = (
        cerca_9(("sin",), ("tildes", "acentos",
                           "tilde", "acento"), 2)
        and not cerca_9(("sin",),
                        ("quitar", "quita", "eliminar",
                         "elimina", "borrar", "borra"),
                        2))
    conserva_caso_1 = (
        cerca_9(("manteniendo", "mantiene",
                 "conservando", "conserva",
                 "respetando", "respeta", "dejando"),
                ("mayusculas", "minusculas",
                 "mayuscula", "minuscula"), 4)
        or cerca_9(("mayusculas", "minusculas"),
                   ("como",), 2))
    if sin_tildes_1 and conserva_caso_1:
        conceptos.add("quitar_acentos")
        conceptos.difference_update(
            {"caso_mayusculas", "caso", "quitar"})
    elif (sin_tildes_1
            and afirmado_14(("deja", "dejar", "pon",
                            "poner"))
            and not _hay_raiz(tokens, ("mayusculas",
                                       "minusculas"))):
        conceptos.add("quitar_acentos")
        conceptos.difference_update(
            {"caso_mayusculas", "caso", "quitar"})

    # Recorte negado: sin o no recortar, limitar o
    # cortar a los diez primeros, a los mejores o al
    # top veta el ranking; manda el ordenar afirmado y
    # lo negado no se propone. Quedarse con los diez
    # primeros afirmado sigue en ranking.
    recorte_negado_1 = any(
        tokens[i] in ("sin", "no", "nunca", "ni")
        and any(_casa_raiz(tokens[j], raiz)
                for j in range(i + 1,
                               min(len(tokens), i + 3))
                for raiz in ("recort", "limit",
                             "cort", "reduc"))
        and any(
            _casa_raiz(token, raiz)
            or token.isdigit()
            or any(_casa_raiz(token, numero)
                   for numero in
                   _LEXICO_INTENCION["numero_palabra"])
            for token in tokens[i:i + 9]
            for raiz in ("primeros", "primeras",
                         "mejores", "peores", "top"))
        for i in range(len(tokens)))
    if recorte_negado_1:
        conceptos.difference_update(
            {"numero_mas", "superlativo",
             "superlativo_nombre", "ranking_top"})

    # Calculadora sin verbo aritmetico explicito: en
    # cada fila, el neto quitando o descontando la
    # tara o el embalaje del bruto, la formula «neto
    # igual a bruto menos retenciones» y la duracion
    # en noches o dias entre la llegada y la salida de
    # cada estancia son calculo fila a fila de Trabajo.
    # Los dias entre dos fechas sin cada siguen en
    # calcular con fechas, la duracion media por grupo
    # en el banco R y la equivalencia con margen en su
    # pieza.
    if ("cada" in tokens
            and afirmado_14(("quitando", "descontando",
                            "restando", "sumando",
                            "anadiendo", "agregando"))
            and cerca_9(("quitando", "descontando",
                         "restando", "sumando",
                         "anadiendo", "agregando"),
                        ("del", "de", "al", "a"), 5)
            and _hay_raiz(tokens, ("neto", "neta",
                                   "bruto", "bruta",
                                   "tara", "embalaje",
                                   "descuento",
                                   "retencion",
                                   "retenciones"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"peso_total", "calculo_grupo",
             "veces_peso"})
    if ("cada" in tokens
            and secuencia_4("igual", "a")
            and cerca_9(("igual",), ("menos", "mas"), 6)
            and not _hay_raiz(tokens, ("margen",
                                       "tolerancia",
                                       "equivalen"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"calculo_grupo", "agrupacion_clasica",
             "valor_fijo"})
    if ("cada" in tokens
            and _hay_raiz(tokens, ("duracion", "noches",
                                   "noche"))
            and "entre" in tokens
            and _hay_raiz(tokens, ("llegada", "salida",
                                   "entrada", "inicio",
                                   "fin", "comienzo",
                                   "termino", "check"))
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "promedio"))):
        conceptos.add("calculo_fila")
        conceptos.discard("dias_entre")

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    # Cada regla lee la estructura (accion + condicion),
    # no la frase, y el negador pegado al verbo de accion
    # no la enciende: lo negado no se propone.
    def afirmado_15(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Comprobar con mis normas: comprobar, verificar o
    # validar con o segun mis normas, reglas o criterios
    # es comprobar calidad en Trabajo, aunque la norma
    # hable de solapes, duplicados o huecos: eso es el
    # contenido de la regla, no la tarea. Que citas se
    # pisan sin normas sigue en detectar solapes y
    # comprobar el formato, en su pieza.
    # El verbo y la norma van pegados: «comprobar si la
    # linea esta estable, no quiero comprobar la calidad
    # con reglas» es control de proceso; las reglas de
    # la segunda parte estan negadas y lejos del primer
    # comprobar.
    def _negado_1(i: int) -> bool:
        return any(
            previo in ("no", "sin", "nunca", "ni")
            for previo in tokens[max(0, i - 2):i])

    # Y la norma no cuelga de un comprobar negado:
    # «no quiero comprobar calidad con mis reglas,
    # quiero comprobar si el proceso esta estable» es
    # control de proceso, no calidad.
    normas_3 = any(
        _casa_raiz(token, raiz) and not _negado_1(i)
        and not any(
            _casa_raiz(otro, verbo) and _negado_1(j)
            and 0 < i - j <= 6
            for j, otro in enumerate(tokens)
            for verbo in ("comprueb", "comprob",
                          "verific", "valid"))
        and any(
            _casa_raiz(otro, verbo)
            and not _negado_1(j) and abs(i - j) <= 6
            for j, otro in enumerate(tokens)
            for verbo in ("comprueb", "comprob",
                          "verific", "valid"))
        for i, token in enumerate(tokens)
        for raiz in ("norma", "normas", "regla",
                     "reglas", "criterio", "criterios"))
    if (normas_3
            and not _hay_raiz(tokens, ("formato",
                                       "formatos"))):
        conceptos.update(
            {"calidad_regla", "calidad", "reglas"})
        conceptos.difference_update(
            {"solape", "coinciden_horario"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_16(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Contar valores y proporciones: cuantas reservas
    # entran por cada canal y que porcentaje o
    # proporcion representa o supone cada uno es contar
    # valores con su parte del total, no agrupar una
    # medida por grupo. El porcentaje o la media por
    # grupo sin conteo sigue en agrupar en R.
    # «Que parte es» a secas no basta: cuantos huecos
    # tiene cada columna y que parte es sigue en huecos
    # de ausencia; hace falta porcentaje, proporcion o
    # parte del total.
    if (_hay_raiz(tokens, ("cuantos", "cuantas"))
            and (afirmado_16(("porcentaje",
                             "proporcion"))
                 or secuencia_4("parte", "del",
                                "total"))
            and _hay_raiz(tokens, ("representa",
                                   "representan",
                                   "supone", "suponen",
                                   "es", "son"))
            and "cada" in tokens):
        conceptos.update(
            {"veces_peso", "cien_proporcion"})
        conceptos.difference_update(
            {"cada_grupo", "por_grupo"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_17(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas a columnas: cada tienda en su columna con
    # los meses en filas es girar la tabla a ancho, no
    # pasar columnas a filas. Pasar las columnas de
    # meses a filas sigue en columnas a filas.
    # La columna en singular y suya: «las notas de cada
    # trimestre vienen en columnas y las quiero en
    # filas» es el giro contrario, columnas a filas.
    if ((secuencia_4("en", "su", "columna")
            or cerca_9(("columna",), ("por",), 2))
            and "filas" in tokens
            and "columnas" not in tokens
            and not _hay_raiz(tokens, ("pasar", "pasarlas",
                                       "pasarlas",
                                       "convertir",
                                       "convertirlas"))
            and afirmado_17(("columna",))):
        conceptos.add("filas_a_columnas")
        conceptos.discard("columnas_a_filas")

    # Comparar contra una referencia: si el llenado
    # medio difiere del litro prometido, anunciado u
    # objetivo es una muestra contra su referencia, no
    # dos grupos entre si. La media entre dos grupos
    # sigue en comparar grupos.
    # Lo esperado contra lo ocurrido es comparar
    # cantidades y concordar con el de referencia
    # midiendo a las mismas personas es Bland-Altman:
    # hace falta la media o el difiere contra lo
    # prometido, anunciado u objetivo.
    if (afirmado_17(("prometido", "prometida",
                    "anunciado", "anunciada",
                    "objetivo", "nominal",
                    "comprometido"))
            and _hay_raiz(tokens, ("difiere", "media",
                                   "medio",
                                   "promedio"))
            and not _hay_raiz(tokens, ("concuerda",
                                       "concordancia",
                                       "acuerdo"))):
        conceptos.add("contra_referencia")

    # Comparacion A/B: A/B entre dos asuntos o versiones,
    # cual abre o convierte mas y si la diferencia es
    # real, es la variante A/B, no comparar grupos en
    # general.
    if (secuencia_4("a", "b")
            and not any(
                tokens[i - 1] in ("sin", "no")
                for i in range(1, len(tokens) - 1)
                if tokens[i:i + 2] == ["a", "b"])
            and _hay_raiz(tokens, ("diferencia", "abre",
                                   "abren", "conversion",
                                   "convierte", "clica",
                                   "clican", "compra",
                                   "compran", "real",
                                   "asunto", "version",
                                   "variante"))):
        conceptos.update({"ab_resultado", "senal_ab"})

    # Necesidades de fabricacion y compra: necesidades
    # de compra o fabricacion segun stock, pedidos o
    # produccion es calcular necesidades, no prever una
    # serie. Prever las ventas del mes que viene sigue
    # en serie temporal.
    if (afirmado_17(("necesidades", "necesidad"))
            and _hay_raiz(tokens, ("compra", "comprar",
                                   "fabricar",
                                   "fabricacion",
                                   "stock", "pedidos",
                                   "produccion",
                                   "piezas",
                                   "material"))):
        conceptos.update(
            {"necesidades_compra", "necesidades"})
        conceptos.discard("prever")

    # Segmentar por valor: segmentos por tramos de
    # cuota, gasto o importe, baja, media y alta, es
    # segmentar por valor, no agrupar. Segmentar por
    # frecuencia o recencia sigue en comportamiento.
    if (afirmado_17(("segmento", "segmentos",
                    "segmentar", "segmenta"))
            and (_hay_raiz(tokens, ("tramo", "tramos"))
                 or secuencia_4("por", "valor")
                 or ("baja" in tokens
                     and "alta" in tokens))
            and not _hay_raiz(tokens, ("frecuencia",
                                       "recencia",
                                       "comportamiento"))):
        conceptos.update(
            {"segmentar_valor", "segmentar"})
        conceptos.difference_update(
            {"por_grupo", "calculo_grupo",
             "valor_central_grupo"})

    # Texto con cifras: escribir o redactar el resumen,
    # informe o texto con los huecos rellenados o con
    # las cifras es texto con huecos en R, no rellenar
    # celdas vacias en Trabajo. Rellenar los huecos de
    # la tabla sigue en rellenar vacios.
    if (afirmado_17(("escribe", "escribir", "redacta",
                    "redactar", "prepara", "preparar"))
            and _hay_raiz(tokens, ("resumen", "informe",
                                   "texto", "carta",
                                   "parrafo"))
            and _hay_raiz(tokens, ("hueco", "huecos",
                                   "cifra", "cifras"))):
        conceptos.add("texto_con_cifras")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # Calculadora, dias entre hitos de la fila: en cada
    # factura, dias de retraso entre vencimiento y cobro
    # es calculo fila a fila, no vencimientos ni dias
    # entre fechas en R. Que facturas vencen esta semana
    # sigue en vencimientos.
    # El «cada» manda antes de los dias: «dias
    # transcurridos entre la solicitud y la resolucion
    # de cada expediente» sigue en calcular con fechas.
    if ("cada" in tokens
            and _hay_raiz(tokens, ("dias", "noches"))
            and tokens.index("cada") < min(
                i for i, token in enumerate(tokens)
                if _casa_raiz(token, "dias")
                or _casa_raiz(token, "noches"))
            and "entre" in tokens
            and min(
                i for i, token in enumerate(tokens)
                if _casa_raiz(token, "dias")
                or _casa_raiz(token, "noches"))
            < tokens.index("entre")
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "promedio"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"dias_entre", "vencimiento",
             "cada_grupo", "agrupacion_clasica"})

    # Calculadora, formula mas y menos: en cada
    # producto, existencias al cierre igual a inicial
    # mas compras menos ventas es calculo fila a fila.
    # «Mas o menos» no es una formula.
    if ("cada" in tokens
            and "mas" in tokens and "menos" in tokens
            and not secuencia_4("mas", "o", "menos")):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "calculo_grupo"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_18(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas incompletas: apartar o separar a los que van
    # sin numero de cuenta, telefono, correo o dato es
    # quedarse con las filas incompletas. Sin ordenar
    # es una negacion, no un dato que falta.
    # «Listado» no es el verbo listar y sin ningun dato
    # es fila vacia, no incompleta.
    if ((afirmado_18(("aparta", "apartar", "separa",
                     "separar", "ensena", "muestra",
                     "mostrar"))
            or "lista" in tokens
            or "listar" in tokens)
            and not _hay_raiz(tokens, ("ningun",
                                       "ninguno",
                                       "ninguna"))
            and any(
                token == "sin"
                and any(
                    _casa_raiz(otro, raiz)
                    for otro in tokens[i + 1:i + 4]
                    for raiz in ("numero", "telefono",
                                 "correo", "cuenta",
                                 "dato", "datos",
                                 "direccion", "dni",
                                 "nombre", "fecha"))
                for i, token in enumerate(tokens))):
        conceptos.add("filas_incompletas")

    # Filas sin pareja: los envios cuya ruta no existe o
    # no esta en la tabla de rutas son filas sin pareja
    # en la otra tabla, no un filtro por condicion
    # propia.
    # «Aun no estan confirmadas» es un filtro: hace
    # falta el no existe o no esta en la otra tabla.
    if (any(
            tokens[i] == "no"
            and tokens[i + 1] in ("existe", "esta",
                                  "estan", "aparece",
                                  "aparecen", "figura",
                                  "figuran")
            and "en" in tokens[i + 2:i + 4]
            and _hay_raiz(tokens[i + 2:i + 7],
                          ("tabla", "lista",
                           "otra", "otro"))
            for i in range(len(tokens) - 1))):
        conceptos.add("sin_pareja_llano")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte"})

    # Apilar: juntar en una sola tabla una lista tras
    # otra es apilar, no unir tablas por clave.
    if (cerca_9(("tras",), ("otra", "otro"), 1)
            and afirmado_18(("junta", "juntar", "une",
                            "unir", "pon", "poner",
                            "apila", "apilar"))):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"unir_tablas_llano", "unir_columnas",
             "unir_textos"})

    # Volcar en otra tabla: dejar el listado con las
    # columnas que exige o pide la federacion, la
    # plantilla o el formato, en su orden, es volcar a
    # la plantilla, no ordenar filas. Seleccionar
    # columnas sin exigencia sigue en su pieza.
    if ("columnas" in tokens
            and afirmado_18(("exige", "exigen", "pide",
                            "piden", "requiere",
                            "requieren", "plantilla",
                            "formato"))):
        conceptos.add("volcar_destino")
        conceptos.discard("ordenar")

    # Duplicar tabla: duplicar la hoja o la tabla y
    # trabajar sobre la copia es duplicar la tabla, no
    # quitar filas duplicadas.
    # «Deja una sola copia» es quitar repetidos: el
    # verbo es duplicar o clonar la hoja o la tabla.
    if (afirmado_18(("duplica", "duplicar", "clona",
                    "clonar"))
            and _hay_raiz(tokens, ("hoja", "tabla",
                                   "lista"))
            and not _hay_raiz(tokens, ("filas", "fila",
                                       "repetidos",
                                       "repetidas"))):
        conceptos.add("duplicar_tabla")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno", "sobrante"})

    # Sacar parte de la fecha: extraer o sacar el dia de
    # la semana, el mes, el ano o la hora de cada fecha
    # o cita en una columna nueva es sacar parte de la
    # fecha, no un calculo de la calculadora. Extraer
    # un patron de un texto sigue en su pieza.
    if (afirmado_18(("extrae", "extraer", "saca",
                    "sacar", "obten", "obtener"))
            and (secuencia_4("dia", "de", "la",
                             "semana")
                 or cerca_9(("mes", "ano", "hora",
                             "trimestre", "dia"),
                            ("fecha", "fechas",
                             "cita", "citas"), 4))
            and not _hay_raiz(tokens, ("patron",
                                       "texto"))):
        conceptos.add("parte_fecha")
        conceptos.discard("columna_nueva")

    # Ranking: las tres tiendas con mayor o menor
    # facturacion, en orden, es quedarse con las
    # primeras del ranking, no ordenar todas las filas
    # en Trabajo. Ordenar todas sin numero ni mayor
    # sigue en ordenar.
    if (_hay_raiz(tokens, ("mayor", "menor", "mayores",
                           "menores"))
            and ("numero_palabra" in conceptos
                 or "numero" in conceptos)
            and not _hay_raiz(tokens, ("todas",
                                       "todos"))
            and not cerca_9(("menor", "mayor"),
                            ("de",), 1)):
        conceptos.update({"ranking_top", "numero_mas"})
        conceptos.discard("ordenar")

    # Comparacion A/B, mas sinonimos: experimento o
    # prueba A/B, cual vende, abre o convierte mas y su
    # significacion, es la variante A/B.
    if (secuencia_4("a", "b")
            and not any(
                tokens[i - 1] in ("sin", "no")
                for i in range(1, len(tokens) - 1)
                if tokens[i:i + 2] == ["a", "b"])
            and _hay_raiz(tokens, ("vende", "venden",
                                   "significacion",
                                   "significativo",
                                   "experimento",
                                   "prueba"))):
        conceptos.update({"ab_resultado", "senal_ab"})

    # Historico de cambios: los cambios de cuota de
    # cada socio a lo largo del tiempo, con desde y
    # hasta, es reconstruir el historico, no dias entre
    # dos fechas.
    # Traer el valor que valia desde el historico es
    # valor vigente: hacen falta los cambios a lo largo
    # del tiempo o con desde y hasta.
    if ("cambios" in tokens
            and (secuencia_4("a", "lo", "largo")
                 or ("desde" in tokens
                     and "hasta" in tokens))):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"dias_entre", "cambiado_desde"})

    # Cambios bruscos: detectar saltos repentinos o
    # cambios bruscos en la ocupacion o en una serie es
    # detectar cambios bruscos.
    if (afirmado_18(("detecta", "detectar", "busca",
                    "buscar", "encuentra"))
            and _hay_raiz(tokens, ("saltos", "salto",
                                   "bruscos", "brusco",
                                   "repentinos",
                                   "repentino",
                                   "repentinas"))):
        conceptos.add("salto_serie")

    # Elegir tabla: que tabla conviene usar segun su
    # calidad y cobertura es elegir tabla en R, no
    # comprobar calidad con normas en Trabajo.
    if (cerca_9(("que", "cual"), ("tabla",), 2)
            and _hay_raiz(tokens, ("conviene", "elegir",
                                   "usar", "quedarse",
                                   "mejor"))
            and _hay_raiz(tokens, ("calidad",
                                   "cobertura",
                                   "completa",
                                   "completo"))):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"calidad", "calidad_aviso",
             "calidad_regla"})

    # Segmentar por valor, por nivel: segmentos por
    # nivel de cuota, gasto o importe es segmentar por
    # valor; el clustering de uso negado no se propone.
    if (afirmado_18(("segmento", "segmentos",
                    "segmentar", "segmenta"))
            and cerca_9(("nivel",),
                        ("cuota", "gasto",
                         "importe", "valor",
                         "ingresos"), 3)
            and not _hay_raiz(tokens, ("frecuencia",
                                       "recencia",
                                       "comportamiento"))):
        conceptos.update(
            {"segmentar_valor", "segmentar"})
        conceptos.discard("segmentar_variante")

    # Recorte negado con quedarse: sin quedarte con los
    # cinco primeros veta el ranking igual que sin
    # recortar; manda el ordenar afirmado y lo negado
    # no se propone.
    if (cerca_9(("sin", "no"),
                ("quedarte", "quedarse", "quedarme",
                 "quede", "quedes"), 2)
            and _hay_raiz(tokens, ("primeros",
                                   "primeras", "top",
                                   "mejores"))):
        conceptos.difference_update(
            {"numero_mas", "superlativo",
             "ranking_top", "filtro_quedarse",
             "quedarse"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_19(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Valor vigente en la fecha: que importe tocaba ese
    # mes segun el historico de cuotas es traer el valor
    # vigente, no reconstruir el historico de cambios.
    if (_hay_raiz(tokens, ("historico",))
            and _hay_raiz(tokens, ("tocaba", "valia",
                                   "vigente",
                                   "correspondia",
                                   "aplicaba"))
            and not secuencia_4("a", "lo", "largo")):
        conceptos.add("valor_vigente_llano")
        conceptos.discard("historico_cambios")

    # Comprobar datos: comprobar que la hoja trae las
    # columnas con su tipo correcto es comprobar la
    # estructura de llegada, no buscar en otra tabla.
    if (afirmado_19(("comprueb", "comprob", "verific",
                    "revis"))
            and _hay_raiz(tokens, ("tipo", "tipos",
                                   "formato",
                                   "estructura"))
            and _hay_raiz(tokens, ("trae", "traiga",
                                   "columnas",
                                   "columna",
                                   "hoja"))):
        conceptos.add("comprobar_formato")
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"afirmado_19"}
        }
    )
