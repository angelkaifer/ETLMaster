"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_1"]


def aplicar_estructura_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    sin_negar_7 = contexto.get("sin_negar_7")
    posiciones_3 = contexto.get("posiciones_3")
    negado_6 = contexto.get("negado_6")
    cerca_9 = contexto.get("cerca_9")
    agrupar_6 = contexto.get("agrupar_6")
    secuencia_4 = contexto.get("secuencia_4")
    # Mis normas con su contenido: comprobar, revisar o
    # validar mis normas o reglas, con su contenido de
    # oficio (ningun valor supera un tope, todo valor debe
    # estar en la lista permitida, un maximo que no se
    # puede superar), es comprobar calidad aunque no se
    # nombre la calidad; la forma de cada codigo con las
    # normas negadas sigue en comprobar datos.
    comprueba_1 = [
        i for i in sin_negar_7(
            ("comprueba", "comprobar", "revisa",
             "revisar", "valida", "validar", "verifica",
             "verificar", "aplica", "aplicar"), 3)
        if "nada" not in tokens[max(0, i - 3):i]]
    normas_2 = [
        i for i in posiciones_3(
            ("normas", "norma", "reglas", "regla"))
        if not negado_6(i, 5)
        and "nada" not in tokens[max(0, i - 5):i]]
    contenido_1 = posiciones_3(
        ("supera", "permitida", "permitido", "maximo",
         "minimo", "tope", "limite", "limites"))
    # El verbo pegado a las normas: «no quiero comprobar
    # calidad con mis reglas, quiero comprobar si el
    # proceso esta estable» no comprueba las normas, el
    # comprobar afirmado es el del proceso.
    par_normas_1 = any(
        j < i <= j + 4
        for j in comprueba_1 for i in normas_2)
    if (par_normas_1 and normas_2
            and (contenido_1
                 or cerca_9(
                     ("normas", "norma", "reglas",
                      "regla"),
                     ("calidad",), 4))):
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"comprobar_formato", "arbol_reglas",
             "columna_condicion", "tamano_muestra",
             "muestra_auditoria", "dimension", "cada",
             "total_clasico", "clasificar"})
    elif (posiciones_3(("normas", "norma", "reglas",
                        "regla"))
            and not normas_2
            and sin_negar_7(
                ("forma", "formato", "estructura"), 4)
            and sin_negar_7(("codigo", "codigos"), 4)):
        # Las normas negadas no encienden la calidad: la
        # forma de cada codigo afirmada sigue en comprobar
        # datos.
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "reglas", "comprobar",
             "cumplen"})

    # Columna equivalente de la tabla destino: colocar,
    # volcar, pasar, llevar o meter cada dato, campo o
    # columna del fichero, archivo o tabla de origen en la
    # columna o campo equivalente o correspondiente de mi
    # tabla destino es volcar en otra tabla; comprobar si
    # dos grupos son equivalentes dentro del margen
    # tolerado sigue en equivalencia entre grupos y unir
    # dos tablas por su clave en unir.
    volcar_2 = sin_negar_7(
        ("coloca", "colocar", "vuelca", "volcar",
         "pasa", "pasar", "lleva", "llevar", "mete",
         "meter", "traslada", "trasladar"), 3)
    columna_equiv_1 = [
        i for i in posiciones_3(
            ("columna", "columnas", "campo", "campos"))
        if not negado_6(i, 5)
        and any(tokens[j].startswith(
                ("equivalente", "correspondiente"))
                for j in range(
                    i, min(len(tokens), i + 3)))]
    tabla_2 = posiciones_3(
        ("tabla", "tablas", "fichero", "ficheros",
         "archivo", "archivos"))
    equiv_1 = sin_negar_7(("equivalente",), 4)
    if volcar_2 and columna_equiv_1 and tabla_2:
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            agrupar_6 | {"equivalencia_tost", "unir",
                         "unir_tablas_llano", "conciliar",
                         "conciliar_dos", "otra_tabla",
                         "clave", "convertir",
                         "dimension"})
    elif (equiv_1 and not volcar_2
            and sin_negar_7(
                ("grupos", "grupo", "medias", "media"),
                4)
            and sin_negar_7(
                ("margen", "tolerancia", "tolerado",
                 "tolerada"), 4)):
        # Volcar negado no enciende su pieza: la
        # equivalencia entre grupos dentro del margen
        # afirmada manda.
        conceptos.add("equivalencia_tost")
        conceptos.difference_update({"volcar_destino"})

    # Fecha laborable o festivo segun el calendario:
    # senalar, marcar o etiquetar si cada fecha cae o es
    # dia laborable, habil, festivo o fiesta segun el
    # calendario es aplicar un calendario, aunque la fecha
    # sea de vencimiento o de pago; calcular los dias
    # hasta el vencimiento sigue en su pieza y generar la
    # tabla de dias del ano con los festivos en crear un
    # calendario.
    laborable_3 = sin_negar_7(
        ("laborable", "laborables", "festivo",
         "festivos", "fiesta", "fiestas", "habil",
         "habiles"), 6)
    calendario_3 = sin_negar_7(("calendario",), 4)
    marca_1 = sin_negar_7(
        ("senala", "senalar", "marca", "marcar",
         "etiqueta", "etiquetar", "cruza", "cruzar",
         "aplica", "aplicar"), 3)
    marca_negada_1 = bool(posiciones_3(
        ("senala", "senalar", "marca", "marcar",
         "etiqueta", "etiquetar"))) and not marca_1
    cada_fecha_1 = cerca_9(
        ("cada",),
        ("fecha", "fechas", "dia", "dias",
         "vencimiento", "vencimientos", "pago",
         "pagos", "entrega", "entregas"), 3)
    crear_3 = [
        i for i in sin_negar_7(
            ("crea", "crear", "genera", "generar",
             "monta", "montar"), 3)
        if any(tokens[j].startswith(
                ("calendario", "tabla", "dias"))
               for j in range(
                   i, min(len(tokens), i + 5)))]
    if (laborable_3 and calendario_3
            and (marca_1 or cada_fecha_1)
            and not marca_negada_1 and not crear_3):
        conceptos.add("calendario")
        conceptos.difference_update(
            {"vencimiento", "crear_calendario",
             "columna_condicion", "fechas_operacion",
             "dias_entre", "dimension", "cada"})
    elif (sin_negar_7(
            ("vencimiento", "vencimientos"), 4)
            and sin_negar_7(
                ("dias", "dia", "hasta", "faltan",
                 "quedan"), 4)
            and (not laborable_3 or marca_negada_1)):
        # El calendario negado no enciende su pieza: los
        # dias hasta el vencimiento afirmados mandan.
        conceptos.add("vencimiento")
        conceptos.difference_update(
            {"calendario", "crear_calendario"})

    # Previsto frente a contado: comparar o contrastar lo
    # previsto, esperado, presupuestado o teorico con lo
    # contado, real, registrado, observado o
    # inventariado, con la diferencia y si cuadra dentro
    # del margen o la tolerancia, es comparar esperado y
    # real; lo contado es el lado real, como lo gastado.
    # Unir dos tablas por su clave sigue en unir y
    # conciliar el banco con las facturas en conciliar.
    previsto_4 = sin_negar_7(
        ("previsto", "prevista", "esperado",
         "esperada", "presupuestado", "presupuestada",
         "teorico", "teorica", "planificado",
         "planificada"), 4)
    contado_1 = sin_negar_7(
        ("contado", "contada", "inventariado",
         "inventariada", "registrado", "registrada",
         "observado", "observada", "real", "reales",
         "gastado", "gastada", "realizado",
         "realizada"), 4)
    cierre_3 = sin_negar_7(
        ("compara", "comparar", "contrasta",
         "contrastar", "diferencia", "diferencias",
         "cuadra", "cuadran", "margen", "tolerancia",
         "desviacion", "descuadre"), 4)
    if previsto_4 and contado_1 and cierre_3:
        conceptos.add("esperado_real")
        conceptos.difference_update(
            agrupar_6 | {"unir", "unir_tablas_llano",
                         "conciliar", "conciliar_dos",
                         "otra_tabla", "clave",
                         "equivalencia_tost", "comparar",
                         "diferencia", "duda", "prever",
                         "grupos_dentro",
                         "generar_esperadas", "dimension",
                         "total_clasico"})
    elif (sin_negar_7(
            ("une", "unir", "junta", "juntar"), 3)
            and tabla_2
            and posiciones_3(
                ("previsto", "prevista", "contado",
                 "contada"))
            and not (previsto_4 and contado_1)):
        # Comparar previsto con contado negado no
        # enciende su pieza: unir dos tablas afirmado
        # sigue en unir.
        conceptos.add("unir")
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update({"esperado_real"})

    # Grupos a la vez en varias medidas: comparar los
    # grupos a la vez, al mismo tiempo o conjuntamente en
    # varias medidas, variables o resultados (la lista de
    # medidas tras «en», con su «y») es comparar varias
    # medidas a la vez; comparar los grupos en una sola
    # medida sigue en comparar grupos y mas de dos grupos
    # en una medida en comparar mas de dos grupos.
    grupos_1 = sin_negar_7(("grupos", "grupo"), 4)
    vez_1 = [
        i for i in posiciones_3(("vez", "tiempo"))
        if tokens[max(0, i - 2):i] in (
            ["a", "la"], ["al", "mismo"])
        and not negado_6(i, 6)] + sin_negar_7(
            ("conjuntamente",), 4)
    varias_1 = [
        i for i in sin_negar_7(
            ("varias", "varios", "diversas",
             "multiples", "distintas", "distintos"), 5)
        if any(tokens[j].startswith(
                ("medida", "variable", "resultado",
                 "indicador"))
               for j in range(
                   i, min(len(tokens), i + 3)))]
    lista_1 = False
    for i in vez_1:
        for j in range(i, min(len(tokens), i + 4)):
            if tokens[j] != "en":
                continue
            resto_2 = tokens[j + 1:j + 8]
            if "y" in resto_2 and resto_2.index("y") >= 1\
                    and len(resto_2) > resto_2.index("y") + 1:
                lista_1 = True
        ventana_2 = tokens[i:min(len(tokens), i + 9)]
        if "y" in ventana_2 and grupos_1 and any(
                k > i for k in grupos_1):
            lista_1 = True
    if grupos_1 and vez_1 and (varias_1 or lista_1):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            agrupar_6 | {"comparar",
                         "dos_grupos_distinto",
                         "diferencia", "duda",
                         "mas_de_dos_grupos", "dimension",
                         "calculo"})
    elif (grupos_1
            and sin_negar_7(
                ("compara", "comparar", "difieren",
                 "difiere"), 4)
            and not vez_1 and not varias_1
            and not cerca_9(
                ("tres", "cuatro", "cinco"),
                ("grupos", "grupo"), 3)):
        # Varias medidas a la vez negado no enciende su
        # pieza: comparar los grupos en una medida
        # afirmado sigue en comparar grupos.
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.difference_update(
            {"varias_medidas_manova"})

    # Concordancia con el de referencia: comprobar si dos
    # aparatos, metodos o instrumentos (el nuevo y el de
    # referencia, el de siempre o el habitual) concuerdan
    # o coinciden midiendo lo mismo, con la diferencia
    # frente o contra su media o promedio, es medir si
    # concuerdan dos metodos; «de referencia» ahi nombra el
    # segundo instrumento, no un valor de referencia
    # contra el que se compara una media. Comparar la
    # media de una muestra contra el valor de referencia
    # sigue en su pieza y la equivalencia dentro del
    # margen en la suya.
    concuerda_2 = sin_negar_7(
        ("concuerd", "concord", "coincid"), 6)
    mismo_3 = (
        secuencia_4("midiendo", "lo", "mismo")
        or secuencia_4("miden", "lo", "mismo")
        or secuencia_4("medir", "lo", "mismo")
        or cerca_9(
            ("diferencia",),
            ("media", "promedio"), 5))
    if (concuerda_2 and mismo_3
            and not sin_negar_7(
                ("jueces", "juez", "evaluadores"), 4)):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            {"contra_referencia", "equivalencia_tost",
             "ab_resultado", "senal_ab", "conversion",
             "version", "acuerdo_jueces", "comparar",
             "dos_grupos_distinto", "diferencia",
             "calculo", "dimension"})
    elif (sin_negar_7(("referencia",), 4)
            and sin_negar_7(
                ("media", "muestra", "promedio"), 4)
            and not concuerda_2):
        # La concordancia negada no enciende su pieza:
        # comparar contra el valor de referencia afirmado
        # manda.
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"concordancia_metodos"})

    # -- la estructura manda sobre la
    # palabra suelta (todas las parejas posibles entre
    # dos listas son combinaciones esperadas y no
    # resumir una columna, una columna nueva con el
    # mismo valor en cada fila es valor fijo y no
    # renombrar, conservar solo unos campos en ese
    # orden con titulos claros elige columnas y no
    # filtra filas, cuanto se ingreso por caja en
    # total agrupa y no es el arqueo, cuantas veces
    # aparece cada valor con su porcentaje del total
    # cuenta valores y no agrupa con calculo, y quien
    # colabora con quien en una red y con que fuerza
    # mide la red de relaciones). --
    agrupar_7 = {
        "agrupar", "agrupacion_clasica", "por_grupo",
        "cada_grupo", "total_clasico", "segun_grupo",
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total", "cada"}

    # Todas las parejas posibles: crear, generar o
    # montar todas las parejas, combinaciones o cruces
    # posibles entre dos listas o dimensiones, cada
    # color con cada talla, para saber que variantes
    # deberian existir o cuales faltan, es generar
    # combinaciones esperadas; resumir una columna con
    # su media y su dispersion sigue en resumir una
    # columna y la version A/B en su pieza.
    crear_4 = sin_negar_7(
        ("crea", "crear", "genera", "generar", "monta",
         "montar", "arma", "armar", "construye",
         "construir"), 3)
    parejas_1 = [
        i for i in sin_negar_7(
            ("parejas", "pareja", "combinaciones",
             "combinacion", "cruces", "cruce"), 4)
        if any(tokens[j] in (
                "todas", "todos", "posibles", "posible",
                "esperadas", "esperada")
               for j in range(
                   max(0, i - 3),
                   min(len(tokens), i + 4)))]
    deberian_2 = cerca_9(
        ("deberian", "deberia", "tendrian", "tendria"),
        ("existir", "estar", "haber"), 3)
    cada_con_cada_1 = any(
        tokens[i] == "cada" and tokens[j] == "cada"
        and "con" in tokens[i:j]
        for i in range(len(tokens))
        for j in range(i + 2, min(len(tokens), i + 6)))
    if crear_4 and (parejas_1 or cada_con_cada_1) and (
            parejas_1 or deberian_2 or cada_con_cada_1):
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "resumir_columna", "atipico", "fuera_normal",
             "valor_central", "version", "senal_ab",
             "ab_resultado", "conversion",
             "sin_pareja_llano", "pareja", "dimension",
             "cada"})
    elif (posiciones_3(
            ("crea", "crear", "genera", "generar",
             "combinaciones", "parejas"))
            and not crear_4 and not parejas_1
            and sin_negar_7(
                ("resume", "resumir", "resumen"), 3)
            and sin_negar_7(("columna", "columnas"), 4)):
        # Las combinaciones negadas no encienden su
        # pieza: resumir la columna afirmado manda.
        conceptos.add("resumir_columna")
        conceptos.add("dispersion_llano")
        conceptos.difference_update(
            {"generar_esperadas"})

    # Columna nueva con el mismo valor en cada fila:
    # anadir, agregar o crear una columna o campo, con
    # su nombre, con un mismo valor, texto o numero
    # escrito, puesto o repetido en cada fila, linea o
    # registro, o en todas las filas, es anadir columna
    # con valor fijo; renombrar una columna que ya
    # tengo sigue en seleccionar y renombrar y crear
    # una columna calculando cada fila con las demas
    # en la calculadora de Trabajo.
    anadir_2 = sin_negar_7(
        ("agrega", "agregar", "anade", "anadir", "crea",
         "crear", "pon", "poner", "mete", "meter"), 3)
    columna_6 = sin_negar_7(("columna", "campo"), 4)
    cada_fila_2 = (
        cerca_9(
            ("cada",),
            ("fila", "filas", "linea", "lineas",
             "registro", "registros", "renglon",
             "renglones", "ficha", "fichas"), 2)
        or secuencia_4("todas", "las", "filas")
        or secuencia_4("todos", "los", "registros")
        or secuencia_4("todas", "las", "lineas"))
    mismo_4 = sin_negar_7(
        ("mismo", "misma", "fijo", "fija", "escrito",
         "escrita", "puesto", "puesta", "repetido",
         "repetida"), 4)
    nombre_1 = cerca_9(
        ("columna", "campo"),
        ("llamada", "llamado", "nombre"), 3)
    calculo_2 = sin_negar_7(
        ("sumando", "calculando", "formula",
         "multiplicando", "dividiendo", "restando"), 4)
    if (anadir_2 and columna_6 and cada_fila_2
            and (mismo_4 or nombre_1)
            and not (calculo_2 and not mismo_4)):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna",
             "columna_condicion", "calculo_fila",
             "columna_nueva", "cada", "dimension"})
    elif (posiciones_3(
            ("agrega", "agregar", "anade", "anadir"))
            and not anadir_2
            and sin_negar_7(
                ("renombra", "renombrar", "renombre"),
                3)):
        # El valor fijo negado no enciende su pieza:
        # renombrar la columna afirmado manda.
        conceptos.add("renombrar_columna")
        conceptos.add("elegir_columnas")
        conceptos.difference_update({"valor_fijo"})

    # Solo unos campos en ese orden: conservar, dejar,
    # mostrar o quedarse solo o unicamente con unos
    # campos o columnas, en ese orden, con titulos o
    # nombres mas claros o renombrados, es seleccionar
    # y renombrar columnas; el «solo» ahi elige
    # columnas, no filas. Dejar solo las filas que
    # cumplen una condicion sigue en filtrar y ordenar
    # las filas por fecha en ordenar.
    conserva_3 = sin_negar_7(
        ("conserva", "conservar", "deja", "dejar",
         "muestra", "mostrar", "ensena", "ensenar",
         "quedate", "quedarte", "quedarse"), 3)
    solo_4 = sin_negar_7(
        ("solo", "sola", "solamente", "unicamente"), 4)
    campos_1 = sin_negar_7(
        ("columna", "columnas", "campo", "campos"), 4)
    orden_1 = cerca_9(("en",), ("orden",), 2)
    titulos_1 = (
        cerca_9(
            ("titulos", "titulo", "nombres", "nombre"),
            ("claros", "claro", "claras", "nuevos",
             "nuevo", "nuevas", "mejores"), 3)
        or sin_negar_7(
            ("renombradas", "renombrados"), 4))
    lista_campos_1 = sum(
        1 for t in tokens if t in (
            "fecha", "cliente", "importe", "nombre",
            "telefono", "correo", "precio", "cantidad",
            "producto", "ciudad", "direccion", "estado",
            "total", "codigo", "referencia"))
    if (conserva_3 and solo_4
            and (campos_1 or lista_campos_1 >= 2)
            and (orden_1 or titulos_1 or campos_1)):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "filtro_quedarse", "quedarse", "solo",
             "ordenar", "direccion_orden",
             "primeras_filas", "ultima_fila",
             "ultima_ficha", "dimension", "cada"})
    elif (posiciones_3(
            ("conserva", "conservar", "quedate",
             "quedarte", "quedarse"))
            and not conserva_3
            and sin_negar_7(("filtra", "filtrar"), 3)):
        # Las columnas negadas no encienden su pieza:
        # filtrar las filas afirmado manda.
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.add("filtro_fuerte")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna"})

    # Cuanto se ingreso por caja en total: cuanto se
    # ingreso, recaudo, cobro, vendio, facturo o gasto
    # por cada caja, mostrador, terminal, ventanilla o
    # grupo, en total, es agrupar con la medida
    # clasica; «caja» ahi es el grupo por el que se
    # suma, no el arqueo. Comparar lo esperado en caja
    # con lo contado y el descuadre sigue en comparar
    # esperado y real.
    ingreso_1 = sin_negar_7(
        ("ingreso", "ingresado", "ingresada", "ingresa",
         "ingresan", "ingresos", "recaudo", "recaudado",
         "recauda", "recaudacion", "cobro", "cobrado",
         "cobra", "cobros", "vendio", "vendido",
         "vende", "venden", "ventas", "facturo",
         "facturado", "facturacion", "gastado",
         "gasta"), 4)
    por_grupo_2 = any(
        tokens[j] == "por"
        for i in ingreso_1
        for j in range(i, min(len(tokens), i + 5))
        if j + 1 < len(tokens))
    cuanto_1 = sin_negar_7(
        ("cuanto", "cuanta", "cuantos", "cuantas"), 3)
    total_1 = sin_negar_7(
        ("total", "totales", "suma", "sumando"), 4)
    arqueo_1 = (
        bool(sin_negar_7(
            ("arqueo", "descuadre", "descuadra"), 4))
        or (bool(sin_negar_7(
                ("esperado", "esperada"), 4))
            and bool(sin_negar_7(
                ("contado", "contada"), 4))))
    # Dividir una magnitud entre las piezas de cada
    # fila para obtener el gasto por pieza es la
    # calculadora de Trabajo, no agrupar por grupo.
    divide_fila_1 = bool(sin_negar_7(
        ("divide", "dividir", "dividiendo"), 3)) and (
            cerca_9(
                ("cada",),
                ("fila", "filas", "linea", "lineas",
                 "registro", "registros"), 2))
    # El peso, el porcentaje o la media de cada grupo
    # en el total vendido es agrupar con calculo del
    # banco R, no la medida clasica de Trabajo.
    peso_1 = sin_negar_7(
        ("peso", "porcentaje", "proporcion", "media",
         "mediana", "promedio"), 4)
    if (ingreso_1 and por_grupo_2
            and (cuanto_1 or total_1)
            and not arqueo_1 and not divide_fila_1
            and not peso_1):
        conceptos.add("por_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        conceptos.difference_update(
            {"arqueo", "esperado_real", "falta_cobrar",
             "comparar", "diferencia", "calculo",
             "calculo_grupo", "parte_cien",
             "cada_categoria", "dimension"})
    elif (posiciones_3(
            ("ingreso", "ingresado", "sumar", "suma"))
            and not ingreso_1 and arqueo_1):
        # Sumar por caja negado no enciende agrupar:
        # comparar lo esperado con lo contado afirmado
        # manda.
        conceptos.add("esperado_real")
        conceptos.add("arqueo")
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo"})

    # Cuantas veces aparece cada valor: contar cuantas
    # veces aparece, sale o se repite cada valor o
    # categoria, con que porcentaje, proporcion o
    # parte del total representa, es contar valores y
    # proporciones; sumar el importe por grupo y que
    # porcentaje del total representa cada uno sigue
    # en agrupar con calculo y el porcentaje en cada
    # fila en la calculadora de Trabajo.
    veces_2 = sin_negar_7(("veces",), 5)
    aparece_1 = sin_negar_7(
        ("aparece", "aparecen", "sale", "salen",
         "repite", "repiten"), 5)
    cada_1 = sin_negar_7(("cada",), 5)
    porcentaje_1 = sin_negar_7(
        ("porcentaje", "proporcion", "tanto"), 4)
    if veces_2 and aparece_1 and cada_1 and porcentaje_1:
        conceptos.add("veces_cada")
        conceptos.add("cada_categoria")
        conceptos.add("cien_proporcion")
        conceptos.add("proporcion_suelta")
        conceptos.add("proporcion")
        conceptos.difference_update(
            agrupar_7 | {"calculo", "dimension"})
    elif (posiciones_3(("veces", "aparece", "aparecen"))
            and not (veces_2 and aparece_1)
            and sin_negar_7(
                ("suma", "sumando", "sumar"), 3)
            and porcentaje_1):
        # Contar apariciones negado no enciende su
        # pieza: sumar el importe por grupo con su
        # porcentaje afirmado sigue en agrupar con
        # calculo.
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"cien_proporcion", "veces_cada",
             "cada_categoria", "proporcion_suelta"})

    # Quien colabora con quien en la red: ensenar,
    # mostrar o medir quien colabora, conecta o se
    # relaciona con quien en la red de equipos,
    # personas o empresas, con que fuerza o
    # intensidad, o los nodos y enlaces de esa red, es
    # medir una red de relaciones; los niveles y
    # totales de una jerarquia siguen en su pieza y la
    # relacion entre dos columnas en la suya.
    red_2 = sin_negar_7(("red",), 4)
    colabora_1 = sin_negar_7(
        ("colabora", "colaboran", "colaboracion",
         "conectado", "conectada", "conectados",
         "conectadas", "conecta", "conectan",
         "relaciona", "relacionan", "enlaces",
         "enlace", "nodos", "nodo", "fuerza",
         "intensidad", "centralidad"), 5)
    quien_1 = tokens.count("quien") >= 2
    if red_2 and (colabora_1 or quien_1):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            agrupar_7 | {"organigrama", "relacion",
                         "dimension", "quedarse",
                         "mapa_zona", "explicar"})
    elif (posiciones_3(("red",)) and not red_2
            and sin_negar_7(
                ("jerarquia", "niveles", "nivel"), 4)):
        # La red negada no enciende su pieza: los
        # niveles de la jerarquia afirmados mandan.
        conceptos.add("organigrama")
        conceptos.difference_update(
            {"red_relaciones"})

    # -- la estructura manda sobre la
    # palabra suelta (descartar fichas a las que les
    # falta un dato obligatorio es quitar filas
    # incompletas y no comprobar calidad, fusionar
    # estudios en un efecto comun ponderando la
    # precision es combinar estudios y no repetir por
    # cada, diferencias entre grupos con varias
    # medidas juntas es comparar varias medidas a la
    # vez y no comparar grupos, el acuerdo entre dos
    # instrumentos midiendo lo mismo con la diferencia
    # contra su media es si concuerdan dos metodos y
    # no ordenar, la parte de cada cien euros por
    # local que se va en un gasto agrupa con calculo
    # y no cuenta valores, comprobar la forma con las
    # normas de calidad negadas es comprobar datos, y
    # calcular fila a fila anadiendo un porcentaje
    # sobre el coste es la calculadora de Trabajo). --
    agrupar_8 = {
        "agrupar", "agrupacion_clasica", "por_grupo",
        "cada_grupo", "total_clasico", "segun_grupo",
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total", "cada"}

    # Descartar fichas a las que les falta un dato:
    # descartar, eliminar, quitar o apartar las
    # fichas, filas, lineas o registros a los que les
    # falta un dato, o sin un campo obligatorio, en
    # blanco o ausente, es quitar filas incompletas;
    # aplicar mis normas sigue en comprobar calidad,
    # rellenar los huecos en rellenar vacios y retirar
    # renglones completamente en blanco en quitar
    # filas vacias.
    descarta_1 = sin_negar_7(
        ("descarta", "descartar", "elimina", "eliminar",
         "quita", "quitar", "aparta", "apartar", "tira",
         "tirar", "borra", "borrar"), 3)
    fichas_1 = sin_negar_7(
        ("ficha", "fichas", "fila", "filas", "linea",
         "lineas", "registro", "registros", "renglon",
         "renglones"), 4)
    falta_5 = (
        cerca_9(("les", "le"), ("falta", "faltan"), 3)
        or bool(posiciones_3(
            ("obligatoria", "obligatorio",
             "obligatorias", "obligatorios", "ausente",
             "ausentes")))
        or cerca_9(
            ("sin",),
            ("nif", "correo", "telefono", "direccion",
             "campo", "nombre", "apellido"), 2))
    if (descarta_1 and fichas_1 and falta_5
            and not posiciones_3(
                ("ningun", "ninguna", "ninguno"))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"calidad_regla", "calidad", "calidad_aviso",
             "comprobar", "reglas", "filtrar", "falta",
             "filas_en_blanco", "rellenar_escribe",
             "cada", "dimension"})
    elif (posiciones_3(
            ("descarta", "descartar", "elimina",
             "eliminar"))
            and not descarta_1
            and sin_negar_7(
                ("normas", "reglas", "calidad"), 4)):
        # Descartar incompletas negado no enciende su
        # pieza: aplicar mis normas afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"filas_incompletas"})

    # Fusionar estudios en un efecto comun: fusionar,
    # combinar, juntar o resumir los estudios o los
    # resultados de varios estudios en un efecto comun
    # o conjunto, ponderando la precision o el peso de
    # cada estudio, es combinar resultados de varios
    # estudios; repetir pasos por cada sede sigue en
    # repetir pasos por cada.
    fusiona_1 = sin_negar_7(
        ("fusiona", "fusionar", "combina", "combinar",
         "junta", "juntar", "resume", "resumir",
         "sintetiza", "sintetizar"), 3)
    estudios_3 = sin_negar_7(("estudios", "estudio"), 4)
    efecto_2 = sin_negar_7(
        ("efecto", "comun", "conjunto", "ponderando",
         "pondera", "ponderar", "precision", "peso"), 4)
    if fusiona_1 and estudios_3 and efecto_2:
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"repetir_cierre", "cada", "explicar",
             "mismo", "sobrante", "dimension",
             "comparar", "diferencia", "cada_categoria",
             "veces_peso", "peso", "estudios",
             "moderacion", "segun", "segun_sin_grupo",
             "unir", "proporcion_suelta",
             "cien_proporcion"})
    elif (posiciones_3(
            ("fusiona", "fusionar", "combina",
             "combinar"))
            and not fusiona_1
            and sin_negar_7(
                ("repite", "repetir", "repitiendo"), 3)):
        # Fusionar estudios negado no enciende su
        # pieza: repetir los pasos afirmado manda.
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"estudios_varios"})

    # Diferencias entre grupos con medidas juntas:
    # diferencias o comparar entre grupos considerando,
    # mirando o teniendo en cuenta varias medidas
    # juntas, a la vez o conjuntamente, es comparar
    # varias medidas a la vez; la diferencia entre
    # grupos en una sola medida sigue en comparar
    # grupos y tener en cuenta otra columna en
    # ANCOVA.
    grupos_2 = sin_negar_7(("grupos", "grupo"), 4)
    diferencia_1 = sin_negar_7(
        ("diferencias", "diferencia", "compara",
         "comparar", "comparando"), 4)
    juntas_1 = sin_negar_7(
        ("juntas", "juntos", "conjuntamente",
         "simultaneamente"), 4) or (
            secuencia_4("a", "la", "vez")
            and not negado_6(
                tokens.index("vez"), 8))
    if (grupos_2 and diferencia_1 and juntas_1
            and not cerca_9(("mas",), ("grupos",), 3)):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"comparar", "diferencia",
             "dos_grupos_distinto", "grupo", "relacion",
             "unir", "total_clasico", "ajustar_ancova",
             "cada", "dimension"})
    elif (posiciones_3(("juntas", "juntos"))
            and not juntas_1
            and grupos_2 and diferencia_1):
        # Considerarlas juntas negado no enciende su
        # pieza: comparar los grupos en una medida
        # afirmado manda.
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.add("dos_grupos_distinto")
        conceptos.difference_update(
            {"varias_medidas_manova"})

    # Acuerdo entre instrumentos midiendo lo mismo: el
    # acuerdo o la concordancia entre dos instrumentos
    # o metodos que miden lo mismo, con la diferencia
    # contra su media o promedio, es medir si
    # concuerdan dos metodos; el acuerdo entre jueces
    # sigue en su pieza y ordenar de mayor a menor en
    # ordenar.
    acuerdo_1 = sin_negar_7(
        ("acuerdo", "concordancia", "concuerdan",
         "concuerda"), 3)
    instrumento_1 = sin_negar_7(
        ("bascula", "termometro", "aparato", "aparatos",
         "instrumento", "instrumentos", "metodo",
         "metodos", "vieja", "viejo"), 5)
    mismo_5 = (
        cerca_9(("midiendo", "miden", "mide"),
                ("mismo",), 3)
        or cerca_9(("diferencia",),
                   ("media", "promedio"), 4))
    jueces_1 = sin_negar_7(
        ("jueces", "juez", "evaluadores", "evaluador"),
        4)
    if (acuerdo_1 and instrumento_1 and mismo_5
            and not jueces_1):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            {"ordenar", "direccion_orden", "diferencia",
             "calculo", "nueva", "mismo",
             "acuerdo_jueces", "equivalencia_tost",
             "comparar", "contra_referencia",
             "dimension", "cada"})
    elif (posiciones_3(("acuerdo", "concordancia"))
            and not acuerdo_1
            and sin_negar_7(
                ("ordena", "ordenar", "ordenados"), 3)):
        # El acuerdo de instrumentos negado no enciende
        # su pieza: ordenar afirmado manda.
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"concordancia_metodos"})

    # Parte de cada cien euros por grupo: en cada
    # local, sede, tienda, centro o grupo, que parte
    # de cada cien euros ingresados, vendidos o
    # ganados se va, se gasta o se destina a un gasto,
    # es agrupar con calculo; contar cuantas veces
    # aparece cada valor con su porcentaje sigue en
    # contar valores y proporciones y el porcentaje en
    # cada fila en la calculadora de Trabajo.
    cada_grupo_1 = cerca_9(
        ("cada",),
        ("local", "locales", "sede", "sedes", "tienda",
         "tiendas", "centro", "centros", "grupo",
         "grupos", "departamento", "departamentos",
         "sucursal", "sucursales"), 2)
    parte_cien_1 = any(
        not negado_6(i, 6)
        and any(abs(i - j) <= 4
                and not negado_6(j, 8)
                for j in posiciones_3(("cien",)))
        for i in posiciones_3(
            ("parte", "cuanto", "cuanta")))
    dinero_1 = sin_negar_7(
        ("euros", "ingresados", "ingresado", "ingresos",
         "vendidos", "vendido", "ganados", "ganado",
         "facturado", "recaudado"), 5)
    se_va_1 = sin_negar_7(
        ("va", "gasta", "gastado", "destina",
         "destinado", "dedica", "dedicado"), 5)
    if cada_grupo_1 and parte_cien_1 and dinero_1\
            and se_va_1:
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"cien_proporcion", "proporcion_suelta",
             "proporcion", "veces_cada",
             "cada_categoria", "total_clasico",
             "numero", "numero_palabra", "cada",
             "dimension"})
    elif (posiciones_3(("cien",)) and not parte_cien_1
            and sin_negar_7(
                ("veces", "aparece", "aparecen"), 5)):
        # La parte de cada cien negada no enciende su
        # pieza: contar apariciones afirmado manda.
        conceptos.add("veces_cada")
        conceptos.add("cada_categoria")
        conceptos.add("cien_proporcion")
        conceptos.difference_update(
            {"parte_cien", "calculo_grupo"})

    # Comprobar la forma con la calidad negada:
    # comprobar, revisar o validar la forma, el
    # formato, el patron o la estructura de cada
    # codigo o dato, con las normas o reglas de
    # calidad negadas o sin normas afirmadas, es
    # comprobar datos; aplicar mis normas de calidad
    # sigue en comprobar calidad.
    comprueba_2 = sin_negar_7(
        ("comprueba", "comprobar", "revisa", "revisar",
         "valida", "validar", "verifica", "verificar"),
        3)
    forma_2 = [
        i for i, t in enumerate(tokens)
        if t in ("forma", "formato", "patron",
                 "estructura", "digitos")
        and not negado_6(i, 4)]
    normas_pos_1 = posiciones_3(
        ("normas", "reglas", "calidad"))
    normas_negadas_2 = bool(normas_pos_1) and all(
        negado_6(i, 5) for i in normas_pos_1)
    normas_afirmadas_1 = any(
        not negado_6(i, 5) for i in normas_pos_1)
    if (comprueba_2 and forma_2
            and (normas_negadas_2
                 or not normas_pos_1)):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "reglas", "comprobar",
             "cada", "dimension"})
    elif (posiciones_3(
            ("forma", "formato", "patron"))
            and not forma_2
            and normas_afirmadas_1):
        # La forma negada no enciende su pieza: aplicar
        # mis normas de calidad afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"comprobar_formato"})

    # Calcular fila a fila con un porcentaje: calcular
    # fila a fila, en cada fila o linea, un precio o
    # importe anadiendo, sumando o restando un
    # porcentaje, recargo o descuento sobre el coste,
    # el precio o la base, es la calculadora de
    # Trabajo; el porcentaje del total por grupo sigue
    # en agrupar con calculo y el valor fijo en su
    # pieza.
    fila_a_fila_4 = (
        secuencia_4("fila", "a", "fila")
        or secuencia_4("linea", "a", "linea")
        or cerca_9(
            ("cada",),
            ("fila", "filas", "linea", "lineas",
             "registro", "registros", "renglon",
             "renglones"), 2))
    operacion_5 = sin_negar_7(
        ("anadiendo", "anadir", "anade", "sumando",
         "sumar", "suma", "restando", "restar", "resta",
         "recargo", "descuento",
         "porcentaje", "multiplicando", "dividiendo"),
        4)
    base_1 = sin_negar_7(
        ("coste", "costo", "precio", "importe", "base",
         "cantidad"), 5)
    calcula_1 = sin_negar_7(
        ("calcula", "calcular", "calculando", "saca",
         "sacar", "obten", "obtener"), 3)
    if (fila_a_fila_4 and operacion_5 and base_1
            and (calcula_1 or secuencia_4(
                "fila", "a", "fila"))
            and not (posiciones_3(
                ("calcula", "calcular", "calculando"))
                and not calcula_1)):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.add("operacion_columnas")
        conceptos.difference_update(
            agrupar_8 | {
                "valor_fijo", "ratio_nombre", "sobrante",
                "nueva", "numero", "dimension",
                "cien_proporcion", "proporcion_suelta"})
    elif (posiciones_3(("calcula", "calcular"))
            and not calcula_1
            and sin_negar_7(
                ("suma", "sumando", "sumar"), 3)
            and sin_negar_7(
                ("porcentaje", "total"), 4)):
        # El calculo fila a fila negado no enciende su
        # pieza: sumar por grupo con su porcentaje
        # afirmado sigue en agrupar con calculo.
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "operacion_columnas"})

    # -- la estructura manda sobre la
    # palabra suelta (apartar las solicitudes donde
    # falta un dato obligatorio es quitar filas
    # incompletas y no comprobar calidad, aplicar mis
    # reglas con su tope y su lista autorizada es
    # comprobar calidad y no sin destino, cuanto se
    # ingreso por cada caja es agrupar con la suma
    # clasica y no repetir pasos por cada, y el coste
    # de cada producto combinando componentes que a
    # su vez se fabrican con otros componentes es
    # coste de receta o producto y no sin destino). --

    # Apartar donde falta un dato: apartar, descartar,
    # eliminar, quitar, tirar o retirar las
    # solicitudes, pedidos, reservas, altas, clientes,
    # fichas, filas, lineas o registros donde, cuando
    # o a los que falta un dato, o sin un campo
    # obligatorio, es quitar filas incompletas;
    # aplicar mis reglas sigue en comprobar calidad,
    # rellenar los huecos en rellenar vacios y retirar
    # renglones completamente en blanco en quitar
    # filas vacias.
    descarta_2 = sin_negar_7(
        ("aparta", "apartar", "descarta", "descartar",
         "elimina", "eliminar", "quita", "quitar",
         "tira", "tirar", "borra", "borrar",
         "retira", "retirar"), 3)
    objeto_3 = sin_negar_7(
        ("solicitud", "pedido", "reserva", "alta",
         "cliente", "ficha", "fila", "linea",
         "registro", "renglon", "factura", "socio",
         "alumno", "inscripcion"), 4)
    falta_6 = [
        i for i in posiciones_3(("falta", "faltan"))
        if not negado_6(i, 4)]
    donde_falta_1 = (
        bool(falta_6)
        and (cerca_9(("donde", "cuando"),
                     ("falta", "faltan"), 3)
             or cerca_9(("les", "le"),
                        ("falta", "faltan"), 3)
             or any(abs(i - j) <= 6
                    for i in falta_6
                    for j in objeto_3)))
    sin_dato_1 = (
        cerca_9(("sin",),
                ("correo", "telefono", "direccion",
                 "nombre", "campo", "dato", "nif",
                 "apellido", "ciudad", "provincia"), 2)
        and bool(posiciones_3(
            ("obligatorio", "obligatoria",
             "obligatorios", "obligatorias"))))
    if (descarta_2 and objeto_3
            and (donde_falta_1 or sin_dato_1)
            and not posiciones_3(
                ("ningun", "ninguna", "ninguno"))
            and not cerca_9(
                ("completamente", "totalmente"),
                ("blanco", "vacio", "vacia"), 3)):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"calidad_regla", "calidad", "calidad_aviso",
             "comprobar", "reglas", "filtrar", "falta",
             "filas_en_blanco", "rellenar_escribe",
             "arbol_reglas", "cada", "dimension"})
    elif (posiciones_3(
            ("aparta", "apartar", "descarta",
             "descartar", "elimina", "eliminar"))
            and not descarta_2
            and sin_negar_7(
                ("reglas", "normas", "calidad"), 4)):
        # Apartar incompletas negado no enciende su
        # pieza: aplicar mis reglas afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"filas_incompletas"})

    # Aplicar mis reglas con su tope y su lista:
    # aplicar, comprobar o revisar mis reglas o
    # normas afirmadas, con su detalle de norma
    # (ninguno que pase, supere o exceda un tope, o
    # deber estar en mi lista autorizada, aprobada o
    # permitida), es comprobar calidad; la regla que
    # marca una columna sigue en columna segun
    # condicion, predecir con reglas si/no en arbol y
    # comprobar la forma de cada codigo en comprobar
    # datos.
    aplica_1 = sin_negar_7(
        ("aplica", "aplicar", "comprueba", "comprobar",
         "revisa", "revisar", "verifica", "verificar",
         "valida", "validar"), 3)
    mis_reglas_1 = [
        i for i in posiciones_3(("reglas", "normas"))
        if not negado_6(i, 5)
        and any(tokens[j] == "mis"
                for j in range(max(0, i - 2), i))]
    ningun_pasa_1 = cerca_9(
        ("ningun", "ninguna", "ninguno", "ningunas",
         "ningunos"),
        ("pasa", "pasan", "supera", "superan",
         "excede", "exceden", "sobrepasa",
         "sobrepasan"), 4)
    lista_2 = cerca_9(
        ("lista",),
        ("autorizada", "autorizado", "aprobada",
         "aprobado", "permitida", "permitido"), 3)
    tope_1 = sin_negar_7(
        ("tope", "limite", "maximo", "minimo"), 5)
    if (aplica_1 and mis_reglas_1
            and (ningun_pasa_1 or lista_2 or tope_1)):
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            agrupar_8 | {
                "comprobar_formato", "arbol_reglas",
                "columna_condicion", "calculo_fila",
                "columna_nueva", "operacion_columnas",
                "cien_proporcion", "proporcion_suelta",
                "proporcion", "dias_entre",
                "vencimiento", "parte_fecha",
                "calendario", "dimension", "numero",
                "numero_palabra", "filas_incompletas"})
    elif (posiciones_3(("reglas", "normas"))
            and not mis_reglas_1
            and sin_negar_7(
                ("forma", "formato", "patron"), 4)):
        # Mis reglas negadas no encienden su pieza:
        # comprobar la forma afirmado manda.
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad_regla", "calidad",
             "calidad_aviso", "reglas"})

    # Cuanto se ingreso por cada grupo: cuanto o
    # cuanta se ingreso, vendio, facturo, recaudo,
    # cobro o gano por cada caja, sede, tienda,
    # centro, canal o grupo es agrupar con la suma
    # clasica de Trabajo; repetir estos pasos por
    # cada sede sigue en repetir pasos por cada, el
    # porcentaje del total y la media por grupo en
    # agrupar con calculo y contar apariciones en
    # contar valores y proporciones.
    cuanto_2 = sin_negar_7(
        ("cuanto", "cuanta", "total"), 4)
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"i", "j", "agrupar_8", "cuanto_2"}
        }
    )
