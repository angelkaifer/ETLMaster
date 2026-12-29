"""El oficio manda sobre la palabra suelta: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _hay_raiz

__all__ = ["aplicar_oficio_manda_4"]


def aplicar_oficio_manda_4(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    apilar_2 = contexto.get("apilar_2")
    sin_negar_3 = contexto.get("sin_negar_3")
    afirmadas_4 = contexto.get("afirmadas_4")
    cerca_9 = contexto.get("cerca_9")
    quitar_3 = contexto.get("quitar_3")
    posiciones_3 = contexto.get("posiciones_3")
    negado_2 = contexto.get("negado_2")
    tras_por = contexto.get("tras_por")
    secuencia_4 = contexto.get("secuencia_4")
    if apilar_2:
        conceptos.add("apilar")
        conceptos.difference_update(
            {"calculo_grupo", "calculo", "dimension",
             "segun", "segun_grupo", "segun_sin_grupo",
             "cada_grupo", "por_grupo",
             "agrupacion_clasica", "total_clasico",
             "tabla_cruzada", "contingencia",
             "categoria", "cada"})

    # Volcar en la plantilla final: volcar o pasar estas
    # lineas o datos en la plantilla, formato o tabla de
    # destino colocando cada dato en el campo que le
    # corresponde es volcar en otra tabla, y el final de
    # la plantilla no es la medida ultimo de agrupar;
    # cada categoria a su propio campo sigue en filas a
    # columnas.
    volcar_1 = sin_negar_3(
        ("volc", "vuelc", "traslad", "pasando", "pasar",
         "pasa"))
    plantilla_1 = (
        afirmadas_4(("plantilla", "formato", "estructura"))
        or cerca_9(("tabla", "hoja"),
                   ("final", "destino", "definitiva"), 3))
    corresponde_1 = (
        afirmadas_4(("corresponde", "corresponden",
                     "corresponda", "pertenece"))
        or cerca_9(("cada",), ("dato", "campo", "columna"),
                   3))
    if volcar_1 and plantilla_1 and corresponde_1:
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"agrupacion_clasica", "primero_ultimo_grupo",
             "extremo_grupo", "cada_grupo", "por_grupo",
             "cada", "columna", "categoria", "dimension",
             "total_clasico", "calculo_grupo", "calculo",
             "filas_a_columnas", "columnas_a_filas",
             "girar"})

    # Dias entre la fecha de entrada y la de salida:
    # cuantos dias o cuanto tiempo transcurren, pasan o
    # median entre la fecha de entrada y la de salida, o
    # de inicio y fin, de cada estancia o caso es calcular
    # con fechas; medir el cambio de una medida de la
    # primera a la ultima visita, sin dias entre fechas,
    # sigue en antes y despues.
    dias_2 = afirmadas_4(("dia", "dias", "tiempo", "plazo",
                          "noche"))
    fecha_3 = afirmadas_4(
        ("fecha", "entrada", "salida", "inicio", "fin",
         "comienzo", "recogida", "entrega", "llegada",
         "partida"))
    transcurren_1 = afirmadas_4(
        ("transcurr", "pasan", "pasaron", "median"))
    if (dias_2 and "entre" in tokens
            and (fecha_3 or transcurren_1)
            and not afirmadas_4(
                ("abandon", "supervivencia", "vencimient",
                 "caduc"))):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos", "comparar",
             "diferencia", "cada_grupo", "por_grupo",
             "cada", "dimension", "categoria",
             "texto_tipo", "duda"})

    # Borrar el campo sin tocar lineas: borrar, eliminar
    # o quitar el campo o columna afirmado, con no tocar
    # ni borrar ninguna linea o fila negado en cualquier
    # orden, es eliminar columnas y apaga filas vacias
    # para que lo negado no se nombre; borrar las lineas
    # en blanco afirmado sigue en quitar filas vacias.
    borrar_campo_1 = any(
        any(0 < j - i <= 4
            for j in posiciones_3(("campo", "columna")))
        for i in quitar_3)
    linea_negada_1 = any(
        negado_2(i, 4)
        for i in posiciones_3(
            ("linea", "fila", "renglon", "registro",
             "ficha")))
    if borrar_campo_1 and linea_negada_1:
        conceptos.add("eliminar_columna")
        conceptos.difference_update(
            {"filas_en_blanco", "filas_incompletas",
             "quitar", "blanco", "columna"})

    # Lo presupuestado frente a lo gastado: comparar o
    # contrastar lo presupuestado, previsto o esperado
    # con lo gastado, real, realizado o ejecutado, con la
    # diferencia o desviacion y si entra en la tolerancia
    # o el margen, es comparar esperado y real; sumar lo
    # gastado por tienda sigue en agrupar y comparar dos
    # grupos de personas en comparar grupos.
    previsto_2 = afirmadas_4(
        ("previst", "presupuest", "esperad", "planificad",
         "teoric"))
    real_2 = afirmadas_4(
        ("gastad", "real", "realizad", "ejecutad",
         "incurrid", "ocurrid", "efectiv"))
    cierre_2 = afirmadas_4(
        ("diferencia", "desviacion", "tolerancia",
         "margen", "compar", "contrast", "cuadra",
         "descuadre"))
    if previsto_2 and real_2 and cierre_2:
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "cada_grupo", "por_grupo", "segun_grupo",
             "cada", "dimension", "comparar",
             "diferencia", "conciliar", "conciliar_dos",
             "prever", "categoria"})

    # Vinculo distinto segun tipo: si el vinculo, la
    # relacion o el efecto entre dos cantidades es
    # distinto o cambia segun el tipo, categoria, canal o
    # grupo es moderacion y apaga la red de relaciones;
    # dibujar la red de quien se relaciona con quien
    # sigue en red, la relacion a secas en correlacion y
    # el efecto a traves de otra variable en mediacion.
    relacion_5 = afirmadas_4(
        ("vinculo", "relacion", "efecto", "dependencia",
         "asociacion", "influye", "influencia"))
    distinto_2 = afirmadas_4(
        ("distint", "diferente", "cambia", "cambian",
         "varia", "depende", "mayor", "menor", "fuerte",
         "debil"))
    segun_categoria_2 = cerca_9(
        ("segun",),
        tras_por + ("canal", "grupo", "segmento", "zona",
                    "tienda", "clase"), 4)
    mediacion_2 = afirmadas_4(
        ("traves", "intermedia", "intermedio"))
    if (relacion_5 and distinto_2 and segun_categoria_2
            and not mediacion_2):
        conceptos.add("moderacion")
        conceptos.difference_update(
            {"red_relaciones", "relacion",
             "agrupacion_clasica", "segun_grupo",
             "segun_sin_grupo", "segun", "cada_grupo",
             "total_clasico", "categoria", "dimension",
             "diferencia", "comprobar", "cada", "por"})

    # Mediciones contra el valor patron: contrastar o
    # comparar las mediciones, lecturas o valores de una
    # muestra con el valor patron, de referencia o fijo
    # que yo indique es comparar contra una referencia;
    # comparar dos metodos entre si sigue en concordancia
    # y contrastar una proporcion con lo esperado en su
    # pieza.
    referencia_1 = (
        cerca_9(("valor",),
                ("patron", "referencia", "fijo", "fija",
                 "objetivo", "teorico"), 2)
        or afirmadas_4(("patron",)))
    mediciones_1 = afirmadas_4(
        ("medicion", "lectura", "muestra", "observacion",
         "valor"))
    contrastar_1 = afirmadas_4(
        ("contrast", "compar", "comprob", "comprueb"))
    indique_1 = afirmadas_4(
        ("indique", "indica", "indicad", "senalad",
         "fijad", "definid", "conocid"))
    if (referencia_1 and contrastar_1
            and (mediciones_1 or indique_1)
            and not afirmadas_4(("proporcion",))):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"categoria", "dimension", "comparar",
             "diferencia", "cada_grupo", "por_grupo",
             "cada", "texto_tipo"})

    # Estado final al agrupar por clave: quedarse con el
    # estado o valor final, ultimo o primero de cada
    # pedido, cliente o grupo al agrupar por su clave es
    # la medida primero o ultimo de agrupar de Trabajo y
    # apaga filtrar; dejar una sola linea por cliente, la
    # mas reciente de cada uno, sin agrupar, sigue en
    # ultima fila de cada grupo y quedarse solo con las
    # filas que cumplen en filtrar.
    agrupar_3 = (
        afirmadas_4(("agrup",)) and "por" in tokens)
    extremo_2 = afirmadas_4(
        ("final", "ultim", "primer", "reciente"))
    estado_valor_1 = afirmadas_4(
        ("estado", "valor", "dato", "situacion"))
    if (agrupar_3 and extremo_2 and estado_valor_1
            and not afirmadas_4(
                ("media", "mediana", "percentil",
                 "promedio"))):
        conceptos.add("agrupacion_clasica")
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupar")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse", "filtro_fuerte",
             "quedarse", "solo", "ratio_nombre",
             "ratio_unidad", "texto_tipo", "categoria",
             "ultima_fila", "ultima_ficha", "calculo",
             "calculo_grupo", "dimension"})

    # Sustituir la abreviatura por la palabra completa:
    # sustituir, reemplazar o cambiar la abreviatura o el
    # texto por la palabra completa u otro texto en cada
    # casilla o celda afirmado, con contar palabras
    # repetidas negado en cualquier orden, es buscar y
    # reemplazar y apaga rellenar vacios y contar palabras
    # para que lo negado no se nombre; completar los
    # huecos con un texto sigue en rellenar y contar las
    # palabras mas repetidas afirmado en contar palabras.
    sustituir_2 = sin_negar_3(
        ("sustitu", "reempla", "cambiar", "cambia"))
    abreviatura_3 = afirmadas_4(
        ("abreviatur", "casilla", "celda"))
    completa_1 = [
        i for i, t in enumerate(tokens)
        if t in ("completa", "completo", "completas",
                 "completos") and not negado_2(i)]
    por_texto_1 = cerca_9(
        ("por",),
        ("palabra", "texto", "termino", "otro", "otra",
         "nuevo", "nueva", "completa", "completo"), 3)
    if (sustituir_2
            and (abreviatura_3 or completa_1)
            and (por_texto_1 or abreviatura_3)
            and not afirmadas_4(("tipo", "tipos"))
            and not afirmadas_4(("hueco", "huecos"))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "blanco",
             "palabras", "palabras_texto", "repetido",
             "repetidas_fila", "aparece", "cada",
             "categoria", "columna"})

    # -- el oficio manda sobre la palabra
    # suelta (todas las parejas que deberian existir en
    # generar combinaciones esperadas y no en filas sin
    # pareja, nivel y ruta y descendientes del arbol en
    # niveles y totales de una jerarquia y no en arbol de
    # decision, la medida del grupo con frente al grupo
    # sin o que no lo tiene en comparar grupos y no en
    # resumir una columna, la proporcion de sies en las
    # mismas personas antes y despues en su pieza y no
    # en el cambio de una medida, y el tanto por ciento
    # de una cantidad que se lleva otra en cada grupo
    # en agrupar con calculo y no en frecuencias). --
    def negado_3(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_4(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_3(i, ventana)]

    def verbo_afirmado_2(raices):
        # El negador pegado al verbo lo niega, y tambien
        # con quiero o me entre medias; «sin pareja;
        # genera» no niega generar, el sin es de pareja.
        afirmados = []
        for i in posiciones_3(raices):
            if i and tokens[i - 1] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas"):
                continue
            if (i >= 2 and tokens[i - 2] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas")
                    and tokens[i - 1] in (
                        "quiero", "quieres", "me", "lo",
                        "la", "los", "las")):
                continue
            afirmados.append(i)
        return afirmados

    # Todas las combinaciones que deberian existir:
    # generar, crear o montar todas las combinaciones,
    # parejas, cruces o la rejilla completa de dos
    # dimensiones que deberian existir, son posibles o
    # esperadas, tambien para ver cuales faltan, es
    # generar combinaciones esperadas; buscar las filas
    # sin pareja en la otra tabla sin generar sigue en
    # filas sin pareja y emparejar con la mas parecida
    # de otra lista en buscar parecidos.
    generar_1 = verbo_afirmado_2(
        ("gener", "crea", "constru", "monta", "arma"))
    combinaciones_1 = posiciones_3(
        ("combinacion", "pareja", "cruce", "rejilla",
         "matriz"))
    todas_1 = posiciones_3(
        ("toda", "todas", "todo", "todos", "completa",
         "completo", "posible", "posibles", "esperada",
         "esperadas", "esperado", "esperados"))
    deberian_1 = posiciones_3(
        ("deberia", "deberian", "existir", "existan",
         "faltan", "falta", "hueco", "huecos"))
    if (generar_1 and combinaciones_1
            and (todas_1 or deberian_1)
            and ("y" in tokens or deberian_1)
            and not afirmadas_4(
                ("calendario", "segment", "cluster"))):
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            {"pareja", "sin_pareja_llano", "falta",
             "otra_tabla", "unir", "unir_tablas_llano",
             "conciliar", "conciliar_dos", "parecido",
             "parecidos_entre_listas", "cada",
             "cada_grupo", "por_grupo", "por",
             "dimension", "categoria", "total_clasico",
             "calculo", "calculo_grupo",
             "agrupacion_clasica"})

    # Nivel, ruta y descendientes del arbol: obtener o
    # calcular el nivel, la ruta, los descendientes,
    # hijos, padre o subcategorias de cada categoria o
    # nodo del arbol o la jerarquia, con sus totales
    # acumulados o no, es niveles y totales de una
    # jerarquia; predecir con un arbol de reglas si/no
    # sigue en arbol de decision y sumar por categoria
    # en agrupar.
    arbol_1 = sin_negar_4(
        ("arbol", "jerarquia", "organigrama"))
    senal_1 = sin_negar_4(
        ("nivel", "ruta", "descendiente", "hijo", "hija",
         "padre", "madre", "subcategoria", "nodo",
         "rama"))
    descendientes_1 = sin_negar_4(
        ("descendiente", "subcategoria"))
    nivel_ruta_1 = sin_negar_4(("nivel", "ruta"))
    if ((arbol_1 and senal_1
            or descendientes_1 and nivel_ruta_1)
            and not verbo_afirmado_2(
                ("predec", "clasific"))):
        conceptos.add("organigrama")
        conceptos.difference_update(
            {"arbol_reglas", "clasificar", "reglas",
             "agrupacion_clasica", "cada_grupo",
             "cada_categoria", "categoria", "dimension",
             "cada", "por", "total_clasico", "calculo",
             "calculo_grupo", "red_relaciones",
             "relacion"})

    # Proporcion de sies en las mismas personas: si
    # cambio, subio o bajo la proporcion o el
    # porcentaje de sies, respuestas afirmativas,
    # aprobados o casos en las mismas personas,
    # pacientes, alumnos o clientes entre antes y
    # despues, o de antes a despues, es comparar
    # proporcion antes y despues; el cambio de una
    # medida en los mismos antes y despues sin
    # proporcion sigue en antes y despues y contrastar
    # una proporcion con lo esperado en su pieza.
    proporcion_1 = sin_negar_4(
        ("proporcion", "porcentaje", "ciento"))
    mismos_2 = afirmadas_4(
        ("misma", "mismas", "mismo", "mismos"))
    if (not proporcion_1
            and posiciones_3(
                ("proporcion", "porcentaje", "ciento"))
            and mismos_2 and "antes" in tokens
            and "despues" in tokens):
        # La proporcion negada no nombra su pieza: el
        # cambio de la medida en los mismos antes y
        # despues sigue en antes y despues.
        conceptos.discard("proporcion_antes_despues")
        conceptos.add("antes_despues")
        conceptos.add("cambio_mismos")
    if (proporcion_1 and mismos_2
            and "antes" in tokens
            and "despues" in tokens):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos", "comparar",
             "diferencia", "proporcion",
             "proporcion_suelta", "cien_proporcion",
             "cada_categoria", "cada_grupo", "por_grupo",
             "cada", "por", "dimension", "categoria",
             "duda"})

    # Grupo con frente al grupo sin: la medida del
    # grupo o colectivo con algo frente a, contra o
    # versus el grupo o colectivo sin ello o que no lo
    # tiene o recibio es comparar grupos, tambien sin
    # verbo comparar; la media por grupo sin frente
    # sigue en agrupar con calculo, resumir la columna
    # con media y mediana en descriptivos, que version
    # convierte mas en conversion A/B y antes y
    # despues en los mismos en su pieza.
    frente_1 = posiciones_3(("frente", "contra", "versus"))
    colectivo_3 = posiciones_3(
        ("grupo", "grupos", "cliente", "clientes",
         "usuario", "usuarios", "persona", "personas",
         "tienda", "tiendas", "socio", "socios",
         "paciente", "pacientes", "alumno", "alumnos"))
    que_no_1 = (secuencia_4("que", "no")
                or secuencia_4("no", "la", "tiene")
                or secuencia_4("no", "lo", "tiene")
                or secuencia_4("no", "la", "recibio")
                or secuencia_4("no", "lo", "recibio"))
    previsto_3 = afirmadas_4(
        ("previst", "presupuest", "esperad", "planificad"))
    real_3 = afirmadas_4(
        ("gastad", "real", "realizad", "ejecutad",
         "ocurrid"))
    recibio_1 = afirmadas_4(
        ("recibio", "recibieron", "tiene", "tienen",
         "hizo", "hicieron", "uso", "usaron", "tomo",
         "tomaron"))
    if (frente_1 and colectivo_3
            and (("con" in tokens
                  and ("sin" in tokens or que_no_1))
                 or (que_no_1 and len(colectivo_3) >= 2
                     and recibio_1))
            and "proporcion_antes_despues" not in conceptos
            and not afirmadas_4(
                ("conversion", "convierte", "version",
                 "pagina"))
            and not ("antes" in tokens
                     and "despues" in tokens)
            and not (previsto_3 and real_3)):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.add("grupo")
        conceptos.difference_update(
            {"valor_central", "valor_central_grupo",
             "dispersion", "dispersion_llano",
             "resumir_columna", "calculo",
             "calculo_grupo", "cada_grupo", "por_grupo",
             "segun_grupo", "agrupacion_clasica",
             "total_clasico", "dimension", "categoria",
             "cada", "por", "atipico", "fuera_normal",
             "no_encaja_resto", "columna"})

    # Tanto por ciento que se lleva otra cantidad en
    # cada grupo: que tanto por ciento o porcentaje de
    # una cantidad total se lleva, se queda, consume,
    # absorbe, corresponde a, representa, supone o es
    # otra cantidad nombrada en o por cada grupo o
    # dimension es la parte de cien de agrupar con
    # calculo; que porcentaje de pedidos es de cada
    # estado y contar apariciones con el tanto por
    # ciento sobre el total siguen en frecuencias y el
    # porcentaje fila a fila en la calculadora.
    pct_pos_2 = [
        i for i, t in enumerate(tokens)
        if t in ("porcentaje", "porcentajes", "ciento")
        and not negado_3(i)]
    def verbo_parte_afirmado_1(posicion):
        # Negado si el negador va pegado al verbo sin
        # tanto por ciento entre medias: «no que parte
        # se lleva» niega, «no contar apariciones; que
        # tanto por ciento se lleva» afirma.
        return not any(
            tokens[k] in ("no", "sin", "ni", "nunca",
                          "tampoco", "jamas")
            and not any(k < j < posicion
                        for j in pct_pos_2)
            for k in range(max(0, posicion - 5),
                           posicion))

    verbo_parte_todos_1 = posiciones_3(
            ("lleva", "llevan", "lleve", "lleven",
             "queda", "quedan", "quede", "queden",
             "consume", "consumen", "consuma", "consuman",
             "absorbe", "absorben", "absorba", "absorban",
             "corresponde", "corresponden", "corresponda",
             "representa", "representan", "represente",
             "supone", "suponen", "suponga",
             "equivale", "equivalen", "equivalga",
             "toca", "tocan", "toque", "toquen"))
    verbo_parte_1 = [
        i for i in verbo_parte_todos_1
        if verbo_parte_afirmado_1(i)
        and any(j < i for j in pct_pos_2)]
    verbo_parte_1 += [
        i for i, t in enumerate(tokens)
        if t == "es" and verbo_parte_afirmado_1(i)
        and any(j < i for j in pct_pos_2)]
    de_total_1 = any(
        tokens[k] in ("de", "del")
        for j in pct_pos_2 for i in verbo_parte_1
        for k in range(j + 1, i))
    cada_dimension_2 = [
        j for j in range(len(tokens))
        if tokens[j] in ("cada", "por")
        and any(i < j for i in verbo_parte_1)
        and j + 1 < len(tokens)
        and tokens[j + 1] not in (
            "fila", "filas", "linea", "lineas", "registro",
            "registros", "campo", "campos", "columna",
            "columnas", "ciento")
        and _hay_raiz(tokens[j + 1:j + 3], tras_por)]
    parte_nombrada_1 = any(
        len(tokens[k]) >= 4
        and tokens[k] not in ("cada", "familia", "sede")
        for i in verbo_parte_1
        for j in cada_dimension_2
        for k in range(i + 1, j))
    if (pct_pos_2 and verbo_parte_1 and de_total_1
            and cada_dimension_2 and parte_nombrada_1
            and not secuencia_4("es", "de", "cada")
            and not secuencia_4("fila", "a", "fila")):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"cien_proporcion", "cada_categoria",
             "proporcion_suelta", "proporcion", "numero",
             "numero_palabra", "ratio_nombre",
             "ratio_unidad", "cada", "por", "dimension",
             "categoria", "total_clasico", "repartir",
             "repartir_comun"})
    elif (pct_pos_2 and not verbo_parte_1
            and any(not verbo_parte_afirmado_1(i)
                    and any(j < i for j in pct_pos_2)
                    for i in verbo_parte_todos_1)
            and ("cada_categoria" in conceptos
                 or "total_clasico" in conceptos)):
        # La parte que se lleva negada no nombra agrupar
        # con calculo: contar apariciones de cada valor
        # con el tanto por ciento sobre el total sigue
        # en frecuencias.
        conceptos.difference_update(
            {"parte_cien", "calculo", "calculo_grupo",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo"})
        conceptos.add("cien_proporcion")

    # -- el oficio manda sobre la palabra
    # suelta (quedarme con un ejemplar de lo calcado en
    # quitar repetidos y no en filtrar, la fecha de
    # reparto laborable o festiva con calendario en
    # aplicar un calendario y no en repartir, la columna
    # que pone etiqueta si y otra si no en columna segun
    # condicion y no en sacar parte de la fecha, la
    # columna llamada con texto en todas las filas en
    # valor fijo y no en seleccionar, ordenar los
    # repartos por criterio en ordenar y no en repartir,
    # las personas que hacen falta en la muestra para
    # detectar el efecto en tamano de muestra y no en
    # comprobar calidad, y colocar por hora sin borrar
    # repetidas en ordenar y no en la calculadora). --
    def negado_4(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_5(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_4(i, ventana)]

    def verbo_afirmado_3(raices):
        afirmados = []
        for i in posiciones_3(raices):
            if i and tokens[i - 1] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas"):
                continue
            if (i >= 2 and tokens[i - 2] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas")
                    and tokens[i - 1] in (
                        "quiero", "quieres", "me", "lo",
                        "la", "los", "las")):
                continue
            if any(tokens[k] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas")
                    and all(t in (
                        "quiero", "quieres", "solo",
                        "sola", "solamente", "me")
                        for t in tokens[k + 1:i])
                    for k in range(max(0, i - 3), i)):
                continue
            afirmados.append(i)
        return afirmados

    # Columna segun condicion: anadir o crear una
    # columna o campo que ponga, diga o marque una
    # etiqueta si se cumple una condicion y otra si no
    # o en caso contrario es columna segun condicion,
    # aunque la condicion nombre una fecha; sacar el
    # mes de la fecha sigue en sacar parte de la fecha
    # y la columna que suma fila a fila en la
    # calculadora de Trabajo.
    columna_5 = sin_negar_5(("columna", "campo"))
    anadir_1 = verbo_afirmado_3(
        ("anade", "anadir", "anadiendo", "crea", "crear",
         "creando", "nueva", "nuevo"))
    etiqueta_2 = sin_negar_5(
        ("ponga", "diga", "dice", "marque", "etiquete",
         "escriba", "muestre"))
    si_no_1 = (secuencia_4("si", "no")
               or secuencia_4("caso", "contrario")
               or tokens.count("si") >= 2)
    if (columna_5 and (anadir_1 or etiqueta_2)
            and "si" in tokens and si_no_1):
        conceptos.add("columna_condicion")
        conceptos.difference_update(
            {"parte_fecha", "fechas_operacion",
             "vencimiento", "columna_nueva",
             "calculo_fila", "ratio", "ratio_unidad",
             "division_unidad", "clasificar",
             "arbol_reglas", "reglas", "texto_tipo",
             "detras", "columna", "cada", "por"})

    # Columna con valor fijo: anadir o crear una
    # columna o campo llamado como sea con un texto o
    # valor en todas o cada una de las filas, lineas o
    # fichas es valor fijo; renombrar una columna sigue
    # en seleccionar y renombrar y completar las
    # casillas en blanco con un texto en rellenar.
    llamada_1 = sin_negar_5(
        ("llamada", "llamado", "llamadas", "llamados"))
    con_texto_1 = cerca_9(
        ("con",), ("texto", "valor"), 2)
    todas_filas_2 = cerca_9(
        ("todas", "todos", "cada"),
        ("fila", "filas", "linea", "lineas", "ficha",
         "fichas", "registro", "registros", "renglon",
         "renglones"), 3)
    if (anadir_1 and columna_5 and llamada_1
            and con_texto_1 and todas_filas_2
            and not verbo_afirmado_3(
                ("renombr", "renombra", "renombrar"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"renombrar_columna", "elegir_columnas",
             "columna_nueva", "calculo_fila", "texto",
             "texto_tipo", "rellenar",
             "rellenar_escribe", "blanco", "columna",
             "cada", "por", "total_clasico"})

    # Aplicar un calendario: clasificar, marcar o
    # etiquetar cada fecha o dia como laborable,
    # festivo o habil con o segun el calendario de
    # festivos es aplicar un calendario; crear un
    # calendario sigue en su pieza, repartir un total
    # en repartir y clasificar con reglas en arbol.
    clasificar_1 = verbo_afirmado_3(
        ("clasific", "marca", "marcar", "etiqueta",
         "etiquetar", "senala", "senalar"))
    fecha_dia_1 = sin_negar_5(
        ("fecha", "fechas", "dia", "dias"))
    laborable_2 = sin_negar_5(
        ("laborable", "laborables", "festiv", "habil",
         "habiles"))
    calendario_2 = sin_negar_5(("calendario",))
    crear_calendario_2 = bool(
        verbo_afirmado_3(
            ("crear", "crea", "generar", "genera",
             "construir", "montar"))
        and cerca_9(
            ("crear", "crea", "generar", "genera",
             "construir", "montar"),
            ("calendario",), 3)
        and not clasificar_1)
    if (clasificar_1 and fecha_dia_1 and laborable_2
            and calendario_2
            and not crear_calendario_2):
        conceptos.add("calendario")
        conceptos.difference_update(
            {"repartir", "repartir_comun", "clasificar",
             "crear_calendario", "reglas",
             "arbol_reglas", "cada", "por",
             "texto_tipo"})

    # Quitar repetidos: la misma cosa que aparece o se
    # repite varias veces calcada, identica, repetida o
    # duplicada y quedarse, dejar o conservar un solo
    # ejemplar o copia es quitar repetidos; quedarse
    # solo con las filas vencidas sigue en filtrar,
    # contar palabras repetidas en su pieza y la ultima
    # fila de cada grupo en la suya.
    misma_1 = sin_negar_5(
        ("misma", "mismo", "mismas", "mismos"))
    calcado_1 = sin_negar_5(
        ("calcad", "identic", "repetid", "duplicad"))
    veces_1 = posiciones_3(("veces",))
    conservar_1 = verbo_afirmado_3(
        ("quedarme", "quedarse", "quedarnos", "dejar",
         "deja", "conservar", "conserva", "mantener",
         "mantenga"))
    ejemplar_1 = sin_negar_5(
        ("ejemplar", "copia", "uno", "una", "solo",
         "sola"))
    if (((misma_1 and (veces_1 or calcado_1))
            or (veces_1 and calcado_1))
            and conservar_1 and ejemplar_1
            and not sin_negar_5(
                ("palabra", "palabras", "comentario",
                 "comentarios", "ultima", "ultimo"))):
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "quedarse", "solo",
             "aparece", "veces", "total_clasico",
             "ratio_nombre", "palabras",
             "palabras_texto", "ultima_fila",
             "ultima_ficha", "cada_grupo", "por_grupo",
             "cada", "por"})

    # Tamano de muestra: cuantas personas, casos o
    # pacientes hacen falta, se necesitan o hay que
    # reclutar en la muestra, el estudio o el ensayo
    # para detectar el efecto, la diferencia o el
    # cambio buscado es calcular el tamano de muestra;
    # la muestra de auditoria sigue en su pieza y
    # comprobar reglas o que no falten datos en
    # comprobar calidad.
    cuantas_1 = sin_negar_5(
        ("cuantas", "cuantos", "cuanta", "cuanto"))
    personas_1 = sin_negar_5(
        ("persona", "personas", "paciente", "pacientes",
         "caso", "casos", "participante",
         "participantes", "alumno", "alumnos",
         "sujeto", "sujetos"))
    hacen_falta_1 = (
        secuencia_4("hacen", "falta")
        or secuencia_4("hace", "falta")
        or sin_negar_5(
            ("necesitan", "necesita", "necesario",
             "necesaria", "necesarios", "necesarias",
             "reclutar", "recluta")))
    muestra_1 = sin_negar_5(
        ("muestra", "estudio", "ensayo", "experimento"))
    detectar_1 = sin_negar_5(
        ("detectar", "efecto", "diferencia", "cambio",
         "potencia", "significativ"))
    if (personas_1 and muestra_1
            and (hacen_falta_1 or detectar_1)
            and (cuantas_1 or hacen_falta_1)
            and not sin_negar_5(("auditoria",))):
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            {"falta", "calidad", "calidad_aviso",
             "calidad_regla", "comprobar", "explicar",
             "buscar", "muestra", "muestra_auditoria",
             "total_clasico", "nueva", "cumplen",
             "reglas"})

    # Ordenar por criterio: ordenar, colocar, poner o
    # situar las cosas, tambien los repartos, entregas
    # o visitas, por hora, dia, fecha, momento, nombre
    # u otro criterio afirmado es ordenar, con borrar
    # las repetidas negado en cualquier orden; el
    # sustantivo reparto no enciende repartir un total
    # ni por hora el ratio de la calculadora sin verbo
    # de colocar, y repartir un total afirmado o el
    # ratio afirmado sin colocar siguen en su pieza.
    ordenar_4 = verbo_afirmado_3(
        ("ordena", "ordenar", "ordenando", "coloca",
         "colocar", "colocando", "situar", "situa",
         "poner", "poniendo")) or [
        i for i, t in enumerate(tokens)
        if t == "pon" and not negado_4(i)]
    por_criterio_2 = cerca_9(
        ("por",),
        ("hora", "dia", "fecha", "momento", "nombre",
         "importe", "precio", "cantidad", "edad",
         "antiguedad", "apellido", "apellidos",
         "ciudad", "mes", "ano", "peso", "alfabetic",
         "cronolog"), 2)
    borrar_repetidas_2 = bool(
        verbo_afirmado_3(
            ("borrar", "borra", "quitar", "quita",
             "eliminar", "elimina"))
        and sin_negar_5(
            ("repetida", "repetidas", "repetido",
             "repetidos", "duplicada", "duplicadas"), 4))
    primeros_numero_1 = bool(
        sin_negar_5(("primeros", "primeras"))
        and any(t.isdigit() for t in tokens))
    if (ordenar_4 and por_criterio_2
            and not borrar_repetidas_2
            and not verbo_afirmado_3(
                ("sumar", "suma", "sumando", "agrupar",
                 "agrupa"))
            and not primeros_numero_1
            and not sin_negar_5(("plantilla",))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos):
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"repartir", "repartir_comun", "ratio",
             "ratio_unidad", "division_unidad",
             "rendimiento_unidad", "calculo_fila",
             "por", "cada_grupo", "por_grupo",
             "agrupacion_clasica", "total_clasico",
             "repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar",
             "extremo_grupo", "primero_ultimo_grupo",
             "dimension", "cada", "clasificar"})

    # Lo negado no nombra su pieza en ningun orden:
    # quitar repetidos negado con quedarse solo con
    # unas filas afirmado es filtrar; la columna segun
    # condicion negada con sacar el mes o el ano de la
    # fecha afirmado es sacar parte de la fecha; y
    # repartir un total afirmado con ordenar negado es
    # repartir, tambien con lo negado primero.
    repetidos_neg_2 = [
        i for i in posiciones_3(("repetid", "duplicad"))
        if negado_4(i, 4)]
    if (repetidos_neg_2
            and len(repetidos_neg_2) == len(
                posiciones_3(("repetid", "duplicad")))
            and sin_negar_5(
                ("quedarme", "quedarse", "quedarnos",
                 "solo", "sola"))
            and not misma_1 and not veces_1):
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar"})
    condicion_neg_1 = [
        i for i in posiciones_3(("condicion",))
        if negado_4(i, 4)]
    if (condicion_neg_1
            and verbo_afirmado_3(
                ("sacar", "saca", "extraer", "extrae",
                 "obtener", "obten"))
            and sin_negar_5(
                ("mes", "ano", "dia", "semana",
                 "trimestre"))
            and sin_negar_5(("fecha", "fechas"))):
        conceptos.add("parte_fecha")
        conceptos.difference_update(
            {"columna_condicion", "columna", "segun",
             "segun_sin_grupo", "dimension"})
    repartir_verbo_1 = [
        i for i, t in enumerate(tokens)
        if t in ("repartir", "reparte", "repartiendo",
                 "reparta", "reparten")
        and not (i and tokens[i - 1] in (
            "no", "sin", "ni", "nunca", "tampoco",
            "jamas"))]
    if (repartir_verbo_1 and not ordenar_4
            and cerca_9(
                ("repartir", "reparte", "repartiendo",
                 "reparta", "reparten"),
                ("total",), 3)):
        conceptos.add("repartir")
        conceptos.add("repartir_comun")
        conceptos.difference_update(
            {"ordenar", "direccion_orden",
             "total_clasico", "dimension", "cada",
             "por"})

    # -- el oficio manda sobre la palabra
    # suelta (conserva solo lo que cumple en filtrar, los
    # huecos en blanco que se eliminan en quitar filas
    # vacias y no en rellenar, el codigo con sus cifras en
    # comprobar datos y no en calidad, los que no tienen
    # correspondencia en la otra fuente en filas sin
    # pareja y no en filtrar, actualizar un dato localizado
    # por su codigo en modificar valor y no en agrupar, dos
    # cosas que se mueven a la par en correlacion y no en
    # consumo entre lecturas, y el coste medio ponderado
    # por las unidades en agrupar con calculo y no en la
    # calculadora). --
    def negado_5(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_6(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_5(i, ventana)]

    def verbo_afirmado_4(raices):
        afirmados = []
        for i in posiciones_3(raices):
            if i and tokens[i - 1] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas"):
                continue
            if (i >= 2 and tokens[i - 2] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas")
                    and tokens[i - 1] in (
                        "quiero", "quieres", "me", "lo",
                        "la", "los", "las")):
                continue
            if any(tokens[k] in (
                    "no", "sin", "ni", "nunca", "tampoco",
                    "jamas")
                    and all(t in (
                        "quiero", "quieres", "solo",
                        "sola", "solamente", "me")
                        for t in tokens[k + 1:i])
                    for k in range(max(0, i - 3), i)):
                continue
            afirmados.append(i)
        return afirmados

    # Comprobar datos: revisar, comprobar o verificar si
    # cada codigo, telefono, matricula o referencia tiene
    # o tenga un numero de cifras, digitos o caracteres es
    # el formato de cada valor; las reglas propias, que no
    # falten datos o que no haya negativos sigue en
    # comprobar calidad, sin fusionarlas.
    revisar_1 = verbo_afirmado_4(
        ("revisa", "revisar", "revisando", "comprueba",
         "comprobar", "comprobando", "verifica",
         "verificar", "verificando", "mira", "mirar"))
    cifras_1 = [
        i for i in posiciones_3(
            ("cifra", "cifras", "digito", "digitos",
             "caracter", "caracteres"))
        if not negado_5(i, 4)]
    numero_3 = (
        any(t.isdigit() for t in tokens)
        or sin_negar_6(
            ("uno", "una", "dos", "tres", "cuatro",
             "cinco", "seis", "siete", "ocho", "nueve",
             "diez", "once", "doce", "trece", "catorce",
             "quince", "dieciseis", "diecisiete",
             "dieciocho", "diecinueve", "veinte")))
    objeto_formato_1 = sin_negar_6(
        ("codigo", "telefono", "matricula", "referencia",
         "iban", "cuenta", "postal", "barras",
         "identificador", "clave"))
    tiene_1 = sin_negar_6(
        ("tiene", "tenga", "tienen", "tengan",
         "contenga", "contiene", "mida", "mide",
         "longitud"))
    if (revisar_1 and cifras_1
            and (numero_3 or objeto_formato_1)
            and (tiene_1 or objeto_formato_1)):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"comprobar", "calidad", "calidad_aviso",
             "calidad_regla", "reglas", "cumplen",
             "falta", "blanco", "clave", "cada",
             "cifras", "texto", "texto_con_cifras",
             "numero", "numero_palabra"})

    # Quitar filas vacias: eliminar, borrar, quitar o
    # retirar los huecos completamente o totalmente en
    # blanco o vacios entre registros es quitar las filas
    # vacias; rellenar o completar los huecos en blanco
    # con un valor sigue en rellenar vacios y limpiar los
    # espacios de mas en limpiar espacios.
    eliminar_1 = verbo_afirmado_4(
        ("elimina", "eliminar", "eliminando", "borra",
         "borrar", "borrando", "quita", "quitar",
         "quitando", "retira", "retirar", "suprime",
         "suprimir"))
    huecos_1 = sin_negar_6(("hueco", "huecos"), 4)
    hueco_blanco_1 = cerca_9(
        ("hueco", "huecos"),
        ("blanco", "blancos", "vacio", "vacia", "vacios",
         "vacias", "completamente", "totalmente"), 4)
    # «Completa» exacto: la raiz casaria tambien con
    # «completamente», que aqui es el hueco en blanco.
    rellenar_2 = verbo_afirmado_4(
        ("rellena", "rellenar", "rellenando",
         "completar", "completando")) or [
        i for i, t in enumerate(tokens)
        if t == "completa" and not negado_5(i)]
    if (eliminar_1 and huecos_1 and hueco_blanco_1
            and not rellenar_2):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "blanco",
             "filas_incompletas", "quitar",
             "repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno"})

    # Modificar valor: actualizar, cambiar o modificar un
    # dato de alguien buscandolo, localizado o
    # identificado por su codigo, clave o referencia
    # unica es modificar valor; sumar o agrupar por codigo
    # sigue en agrupar, buscar el dato en otra tabla en
    # buscar en otra tabla y la casilla concreta mal
    # tecleada en cambiar valores.
    actualizar_1 = verbo_afirmado_4(
        ("actualiza", "actualizar", "actualizando",
         "cambia", "cambiar", "modifica", "modificar",
         "corrige", "corregir"))
    poner_2 = verbo_afirmado_4(("pon", "poner"))
    localiza_1 = (
        cerca_9(
            ("buscand", "localizad", "identificad",
             "buscado", "localizado", "identificado"),
            ("codigo", "clave", "referencia",
             "identificador", "numero"), 5)
        or cerca_9(
            ("codigo", "clave", "referencia"),
            ("unico", "unica", "estable", "fijo",
             "fija"), 3)
        or cerca_9(
            ("por", "con"),
            ("codigo", "clave", "referencia"), 2))
    localiza_fuerte_1 = (
        cerca_9(
            ("buscand", "localizad", "identificad",
             "buscado", "localizado", "identificado"),
            ("codigo", "clave", "referencia",
             "identificador", "numero"), 5)
        or cerca_9(
            ("codigo", "clave", "referencia"),
            ("unico", "unica", "estable", "fijo",
             "fija"), 3))
    if (((actualizar_1 and localiza_1)
            or (poner_2 and localiza_fuerte_1))
            and "apilar" not in conceptos
            and not sin_negar_6(
                ("casilla", "celda", "debajo", "apila",
                 "apilar"))
            and not secuencia_4("otra", "tabla")
            and not verbo_afirmado_4(
                ("sumar", "suma", "agrupar", "agrupa"))):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            {"agrupar", "agrupacion_clasica", "por_grupo",
             "cada_grupo", "segun_grupo", "por",
             "dimension", "clave", "buscar",
             "valores_concretos_clave", "total_clasico",
             "calculo_grupo", "calculo",
             "corregir_celda", "convertir", "cada",
             "categoria"})

    # Correlacion: que dos cosas se muevan a la par, de la
    # mano, juntas o al mismo ritmo, con o sin intensidad
    # o fuerza, es medir la relacion entre las dos; el
    # consumo entre lecturas del contador sigue en su
    # pieza y el sustantivo consumo no la enciende.
    mueven_1 = [
        i for i in posiciones_3(
            ("mueven", "mueve", "muevan", "moviendo",
             "van", "va"))
        if not negado_5(i, 5)]
    a_la_par_1 = (
        secuencia_4("a", "la", "par")
        or secuencia_4("de", "la", "mano")
        or secuencia_4("al", "mismo", "ritmo")
        or secuencia_4("mismo", "sentido")
        or cerca_9(
            ("mueven", "mueve", "van", "va"),
            ("juntos", "juntas", "unisono"), 3))
    if (mueven_1 and a_la_par_1
            and "factorial" not in conceptos
            and not sin_negar_6(
                ("factores", "encuesta", "preguntas",
                 "items", "explica", "explicar",
                 "influye", "influir"))):
        conceptos.add("relacion")
        conceptos.add("covaria_mismo_sentido")
        conceptos.difference_update(
            {"consumo", "lectura", "lecturas",
             "contador", "total_clasico", "cada", "por",
             "dimension", "explicar", "comparar",
             "diferencia"})

    # Media ponderada: el coste, precio o importe medio,
    # la media o el promedio ponderado por las unidades,
    # cantidades, kilos u otra cantidad que pesa es la
    # media ponderada de agrupar con calculo; el precio
    # por unidad de cada articulo sin ponderar sigue en
    # la calculadora de Trabajo, tambien con la media
    # ponderada negada, y el coste de una receta segun
    # sus ingredientes en su pieza.
    medio_1 = [
        i for i in posiciones_3(
            ("media", "medio", "promedio"))
        if not negado_5(i, 4)]
    ponderado_1 = [
        i for i in posiciones_3(
            ("ponderada", "ponderado", "ponderadas",
             "ponderados", "ponderando"))
        if not negado_5(i, 4)]
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"sin_negar_6", "verbo_afirmado_4", "medio_1", "ponderado_1"}
        }
    )
