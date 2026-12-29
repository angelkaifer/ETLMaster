"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_3"]


def aplicar_estructura_3(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    caracteres_1 = contexto.get("caracteres_1")
    posicion_1 = contexto.get("posicion_1")
    queda_parte_1 = contexto.get("queda_parte_1")
    sin_negar_7 = contexto.get("sin_negar_7")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_1 = contexto.get("calculadora_1")
    sel_1 = contexto.get("sel_1")
    secuencia_4 = contexto.get("secuencia_4")
    negado_6 = contexto.get("negado_6")
    cerca_9 = contexto.get("cerca_9")
    posiciones_3 = contexto.get("posiciones_3")
    if (caracteres_1 and posicion_1 and queda_parte_1
            and sin_negar_7(("columna",), 6)
            and not sin_negar_7(
                ("grande", "mayuscula", "mayusculas",
                 "capital", "redondea", "redondear",
                 "redondeados", "redondeadas",
                 "decimales"), 6)):
        conceptos.add("parte_del_texto")
        conceptos.add("parte_texto")
        conceptos.difference_update(
            agrupar_8 | calculadora_1 | {
                "elegir_columnas", "renombrar_columna",
                "columna", "numero_mas",
                "superlativo_nombre", "primeras_filas",
                "ultima_fila", "ultima_ficha", "filtrar",
                "filtro_quedarse", "partir_texto",
                "dividir", "parte_fecha", "dimension"})
    elif caracteres_1 and not queda_parte_1 and sel_1:
        # Quedarse con los primeros caracteres negado no
        # enciende su pieza: conservar solo unas columnas
        # afirmado manda.
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            calculadora_1 | {
                "parte_del_texto", "parte_texto"})

    # Equipos considerando juntas varias medidas:
    # comparar o contrastar equipos, grupos, sedes,
    # centros o departamentos considerando, mirando o
    # tomando juntas, a la vez o conjuntamente varias
    # medidas, con la lista de medidas y su «y» o
    # varias medidas, variables o indicadores
    # nombrados, es comparar varias medidas a la vez;
    # la relacion entre dos columnas sigue en
    # correlacion, comparar los equipos en una medida
    # en comparar grupos y tener en cuenta otra columna
    # en ANCOVA.
    compara_3 = sin_negar_7(
        ("compara", "comparar", "comparando",
         "contrasta", "contrastar", "diferencia",
         "diferencias", "difieren", "difiere"), 4)
    grupos_3 = sin_negar_7(
        ("equipo", "equipos", "grupo", "grupos", "sede",
         "sedes", "centro", "centros", "tienda",
         "tiendas", "departamento", "departamentos",
         "clase", "clases", "aula", "aulas",
         "sucursal", "sucursales", "zona", "zonas",
         "region", "regiones", "fabrica", "fabricas",
         "almacen", "almacenes"), 6)
    juntas_2 = sin_negar_7(
        ("juntas", "juntos", "conjuntamente",
         "simultaneamente"), 8)
    if secuencia_4("a", "la", "vez") and not negado_6(
            tokens.index("vez"), 8):
        juntas_2 = juntas_2 + [tokens.index("vez")]
    lista_3 = False
    for i in juntas_2:
        ventana_3 = tokens[i + 1:i + 9]
        if "y" in ventana_3\
                and ventana_3.index("y") >= 2\
                and len(ventana_3)\
                > ventana_3.index("y") + 1:
            lista_3 = True
    varias_2 = cerca_9(
        ("varias", "varios", "diversas", "multiples",
         "distintas", "distintos"),
        ("medida", "medidas", "variable", "variables",
         "indicador", "indicadores", "resultado",
         "resultados"), 3)
    if (compara_3 and grupos_3 and juntas_2
            and (lista_3 or varias_2)
            and not cerca_9(
                ("mas", "tres", "cuatro", "cinco",
                 "seis", "siete", "ocho"),
                ("grupo", "grupos", "zona", "zonas",
                 "equipo", "equipos", "sede", "sedes",
                 "centro", "centros"), 4)
            and not sin_negar_7(("pares",), 5)):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            agrupar_8 | calculadora_1 | {
                "relacion", "sube_baja", "mas_mas",
                "cambio_cantidad",
                "covaria_mismo_sentido", "comparar",
                "diferencia", "dos_grupos_distinto",
                "grupo", "dimension", "unir",
                "total_clasico", "ajustar_ancova",
                "explicar"})
    elif (posiciones_3(
            ("juntas", "juntos", "conjuntamente"))
            and not juntas_2
            and sin_negar_7(
                ("relacion", "relaciones",
                 "correlacion"), 5)):
        # Considerarlas juntas negado no enciende su
        # pieza: la relacion entre dos columnas afirmada
        # manda.
        conceptos.add("relacion")
        conceptos.difference_update(
            calculadora_1 | {"varias_medidas_manova"})

    # Acumulado y media movil sin pronosticar: sacar,
    # calcular o pedir el acumulado o la suma acumulada
    # de una medida y su media o promedio movil,
    # tambien sin pronosticar ni prever los meses
    # siguientes, es acumulado y media movil; retirar
    # las inscripciones a las que les falta un dato
    # obligatorio sigue en quitar filas incompletas y
    # prever los proximos meses en prever una serie.
    acum_1 = sin_negar_7(
        ("acumulado", "acumulada", "acumulados",
         "acumuladas", "acumulando"), 6)
    movil_1 = [
        i for i in posiciones_3(("media", "promedio"))
        if not negado_6(i, 6)
        and any(abs(i - j) <= 2
                for j in posiciones_3(
                    ("movil", "moviles")))]
    if acum_1 and movil_1:
        conceptos.add("acumulado")
        conceptos.add("media_movil")
        conceptos.add("suma_corrida")
        conceptos.difference_update(
            agrupar_8 | calculadora_1 | {
                "filas_incompletas", "filas_en_blanco",
                "prever", "futuro", "futuro_temporal",
                "futuro_estacional", "tendencia",
                "esperar_futuro", "total_clasico",
                "dimension", "calculo", "filtrar"})
    elif (posiciones_3(
            ("acumulado", "acumulada", "movil"))
            and not (acum_1 and movil_1)
            and sin_negar_7(
                ("falta", "faltan", "obligatorio",
                 "obligatoria", "incompleta",
                 "incompletas"), 6)
            and sin_negar_7(
                ("quita", "quitar", "retira", "retirar",
                 "aparta", "apartar", "elimina",
                 "eliminar", "descarta", "descartar"),
                4)):
        # El acumulado y la media movil negados no
        # encienden su pieza: retirar las incompletas
        # afirmado manda.
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            calculadora_1 | {
                "acumulado", "media_movil",
                "suma_corrida"})


    # -- la estructura manda sobre la
    # palabra suelta (una sola casilla escrita mal es
    # cambiar ese valor, filas que no se pueden
    # interpretar se quitan o se ensenan aparte segun
    # el verbo, un mes debajo de otro en una sola tabla
    # es apilar y no quitar repetidos, duplicar cada
    # valor en su misma columna es modificar el valor,
    # un conteo por periodo segun otra columna es
    # Poisson, delegaciones considerando juntas varias
    # medidas es comparar varias medidas a la vez, dos
    # instrumentos midiendo lo mismo con la diferencia
    # frente a su media es si concuerdan dos metodos,
    # participantes que hacen falta con potencia es
    # tamano de muestra, el articulo mas reciente de
    # cada comprador es la medida clasica ultimo, el
    # cuartil segun el canal agrupa con calculo de R, y
    # el formato negando las reglas internas es
    # comprobar datos en ambos ordenes). --

    # Ninguna de las doce estructuras es la
    # calculadora de Trabajo: sus conceptos de paso no
    # se quedan con la frase afirmada ni con la vecina.
    calculadora_2 = {
        "calculo_fila", "columna_nueva",
        "operacion_columnas", "ratio", "ratio_unidad",
        "rendimiento_unidad", "division_unidad",
        "precio_cantidad", "multiplicar",
        "margen_diferencia", "margen_queda",
        "margen_resta"}

    # Una sola casilla escrita mal: rectificar,
    # corregir, arreglar o cambiar unicamente, solo o
    # una sola casilla, celda o valor de un documento,
    # escrito mal, erroneo o equivocado, es cambiar
    # ese valor; sustituir en todas las apariciones
    # sigue en buscar y reemplazar y crear una columna
    # nueva en la calculadora de Trabajo.
    rectifica_1 = sin_negar_7(
        ("rectific", "corrig", "correccion", "arregl",
         "cambia", "cambiar", "modifica", "modificar"), 3)
    casilla_1 = sin_negar_7(
        ("casilla", "celda", "valor", "dato", "campo"), 5)
    unica_2 = sin_negar_7(
        ("unicamente", "solamente", "solo", "sola",
         "unica", "unico", "una", "un"), 5)
    mal_1 = sin_negar_7(
        ("mal", "errone", "equivocad", "incorrect",
         "error"), 7)
    if rectifica_1 and casilla_1 and unica_2 and mal_1:
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "buscar_reemplazar", "operar_valores",
                "valor_fijo", "dimension", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas"})
    elif (posiciones_3(
            ("rectific", "corrig", "arregl"))
            and not sin_negar_7(
                ("rectific", "corrig", "arregl"), 3)
            and sin_negar_7(
                ("sustituye", "sustituir", "reemplaza",
                 "reemplazar"), 3)):
        # La casilla negada no enciende su pieza:
        # sustituir en todas afirmado manda.
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            calculadora_2 | {"corregir_celda"})

    # Filas que no se pueden interpretar: eliminar,
    # descartar, quitar o borrar las filas, lineas,
    # albaranes, partes o registros cuyo valor trae
    # letras, no se puede interpretar, es imposible,
    # invalido o erroneo, es quitar filas con errores;
    # ensenarlas aparte sigue en ver filas con errores
    # y pasar texto a numero en cambiar el tipo.
    elimina_1 = [
        i for i in sin_negar_7(
            ("elimina", "eliminar", "descarta",
             "descartar", "quita", "quitar", "borra",
             "borrar", "retira", "retirar"), 3)
        if not (i >= 2
                and tokens[i - 2:i] == ["antes", "de"])
        and not (i >= 1 and tokens[i - 1] == "antes")]
    objeto_5 = sin_negar_7(
        ("fila", "filas", "linea", "lineas", "albaran",
         "albaranes", "parte", "partes", "registro",
         "registros", "ficha", "fichas", "renglon",
         "renglones", "pedido", "pedidos", "factura",
         "facturas", "formulario", "formularios"), 6)
    no_interpreta_1 = (
        cerca_9(("no",), ("puede", "pueden", "se"), 3)
        and sin_negar_7(
            ("interpret", "lee", "leer", "entiende",
             "entender"), 8))
    error_2 = (
        no_interpreta_1
        or sin_negar_7(
            ("imposible", "imposibles", "invalid",
             "errone", "error", "errores", "letras"), 8))
    if elimina_1 and objeto_5 and error_2:
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "ver_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "como_texto", "a_numero",
                "convertir", "filas_incompletas",
                "filas_en_blanco", "dimension",
                "filtrar"})
    elif (posiciones_3(
            ("elimina", "eliminar", "descarta",
             "descartar"))
            and not elimina_1
            and sin_negar_7(
                ("ensen", "muestr", "mostr", "aparta",
                 "apartar"), 3)
            and error_2):
        # Eliminarlas negado no enciende su pieza:
        # ensenarlas aparte afirmado manda.
        conceptos.add("ver_errores")
        conceptos.difference_update(
            calculadora_2 | {"quitar_errores"})

    # Ensenar aparte valores imposibles: ensenar,
    # mostrar o apartar aparte las lineas, filas o
    # registros con valores imposibles, invalidos o
    # erroneos, para inspeccionarlos, revisarlos o
    # conservandolos en la tabla, es ver filas con
    # errores; eliminarlas afirmado sigue en quitar
    # filas con errores y comprobar la forma en
    # comprobar datos.
    ensena_1 = sin_negar_7(
        ("ensen", "muestr", "mostr", "aparta",
         "apartar", "separa", "separar", "ver",
         "verlas", "verlos"), 3)
    aparte_1 = (
        sin_negar_7(
            ("aparte", "apartadas", "apartados",
             "separadas", "separados", "motivo",
             "inspeccion", "revis", "mirar",
             "mirarlas", "conservand", "conservarlas",
             "manteniend"), 8)
        or cerca_9(("sin",),
                   ("eliminar", "eliminarlas", "borrar",
                    "borrarlas", "quitar", "quitarlas",
                    "descartar", "descartarlas"), 3))
    if ensena_1 and objeto_5 and error_2 and aparte_1:
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "quitar_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "dimension", "filtrar"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ensena_1
            and elimina_1 and error_2):
        # Ensenarlas negado no enciende su pieza:
        # eliminarlas afirmado manda.
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            calculadora_2 | {"ver_errores"})

    # Un conjunto debajo de otro en una sola tabla:
    # poner, colocar, apilar o anadir un conjunto
    # debajo, encima o tras otro, en una sola tabla o
    # con las mismas o identicas columnas, es apilar;
    # las fichas repetidas identicas dejando una sola
    # copia siguen en quitar repetidos y unir por la
    # clave que comparten en unir dos tablas.
    pon_1 = sin_negar_7(
        ("pon", "poner", "coloca", "colocar", "apila",
         "apilar", "anade", "anadir", "agrega",
         "agregar", "junta", "juntar"), 3)
    debajo_2 = sin_negar_7(
        ("debajo", "encima", "bajo", "tras", "despues"),
        6)
    una_tabla_1 = (
        cerca_9(("una", "un"),
                ("sola", "solo", "unica", "unico"), 3)
        and sin_negar_7(("tabla",), 6))
    mismas_columnas_1 = cerca_9(
        ("mismas", "mismos", "identicas", "identicos",
         "iguales"),
        ("columnas", "columna", "campos", "campo"), 3)
    if pon_1 and debajo_2 and (una_tabla_1
                                or mismas_columnas_1):
        conceptos.add("apilar")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "repetidas_fila", "repetidos_deja_uno",
                "duplicado", "repetido", "unir",
                "unir_tablas_llano", "clave",
                "volcar_destino", "dimension",
                "elegir_columnas", "renombrar_columna",
                "eliminar_columna", "duplicar_tabla",
                "traer_dato", "buscar_otra",
                "traer_otra", "otra_tabla", "buscar",
                "explicar", "calculo", "mes_nombre",
                "quedarse", "quitar", "columna"})
    elif (posiciones_3(
            ("pon", "poner", "coloca", "colocar",
             "apila", "apilar"))
            and not sin_negar_7(
                ("pon", "poner", "coloca", "colocar",
                 "apila", "apilar"), 3)
            and sin_negar_7(
                ("repetid", "duplicad"), 5)
            and sin_negar_7(
                ("copia", "ficha", "fila", "registro"),
                6)):
        # Apilar negado no enciende su pieza: quitar
        # las repetidas afirmado manda.
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.difference_update(
            calculadora_2 | {"apilar"})

    # Duplicar cada valor en su misma columna:
    # duplicar, triplicar, multiplicar o dividir cada
    # valor de una columna dejandolo en la misma
    # columna o en su columna, sin crear otra, es
    # modificar el valor; anadir una columna con un
    # valor fijo sigue en su pieza y crear una columna
    # nueva multiplicando en la calculadora de
    # Trabajo.
    duplica_1 = sin_negar_7(
        ("duplica", "duplicar", "triplica", "triplicar",
         "multiplica", "multiplicar", "divide",
         "dividir"), 3)
    cada_valor_1 = (
        cerca_9(("cada",),
                ("valor", "valores", "importe",
                 "cantidad", "punto", "puntos"), 3)
        or sin_negar_7(("valores", "valor"), 6))
    misma_columna_1 = (
        cerca_9(("misma", "mismo", "propia", "propio"),
                ("columna", "campo", "casilla"), 3)
        or cerca_9(("en", "sobre"),
                   ("columna", "campo"), 4)
        and sin_negar_7(("misma", "mismo"), 6))
    if (duplica_1 and cada_valor_1 and misma_columna_1
            and not cerca_9(
                ("columna", "campo"),
                ("nueva", "nuevo", "aparte", "otra",
                 "otro"), 3)):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "valor_fijo", "duplicar_tabla",
                "corregir_celda", "dimension",
                "repetidas_fila",
                "repetidos_deja_uno", "duplicado"})
    elif (posiciones_3(
            ("duplica", "duplicar", "triplica",
             "triplicar"))
            and not duplica_1
            and sin_negar_7(
                ("fijo", "fija", "constante"), 6)
            and sin_negar_7(("columna",), 6)):
        # Duplicar en la misma negado no enciende su
        # pieza: la columna con valor fijo afirmada
        # manda.
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            calculadora_2 | {"operar_valores"})

    # Conteo por periodo segun otra columna: modelar,
    # explicar o estimar el numero, la cantidad o el
    # conteo de averias, llamadas, visitas o
    # incidencias por semana, dia o mes, segun o en
    # funcion de otra columna, como conteo o tasa, es
    # explicar conteos y tasas; cuanto se tarda hasta
    # la averia sigue en supervivencia y explicar las
    # ventas con el precio en regresion.
    modela_1 = sin_negar_7(
        ("modela", "modelar", "explica", "explicar",
         "estima", "estimar", "ajusta", "ajustar"), 3)
    conteo_2 = sin_negar_7(
        ("conteo", "conteos", "tasa", "tasas"), 8)
    numero_4 = cerca_9(
        ("numero", "cantidad", "cuantas", "cuantos"),
        ("averia", "averias", "llamada", "llamadas",
         "visita", "visitas", "incidencia",
         "incidencias", "fallo", "fallos", "suceso",
         "sucesos", "caso", "casos", "pedido",
         "pedidos", "reclamacion", "reclamaciones"), 4)
    por_periodo_1 = cerca_9(
        ("por", "cada"),
        ("semana", "dia", "mes", "hora", "turno",
         "trimestre", "ano"), 3)
    segun_1 = (
        sin_negar_7(("segun",), 8)
        or cerca_9(("funcion",), ("de",), 2)
        or cerca_9(("depende", "dependen", "influye",
                    "influyen"),
                   ("de", "en"), 3))
    if (modela_1 and segun_1
            and (conteo_2 or (numero_4
                               and por_periodo_1))):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "supervivencia", "tarda_irse",
                "tiempo_hasta_suceso", "explicar",
                "prever", "futuro", "futuro_temporal",
                "dimension", "relacion"})
    elif (posiciones_3(("modela", "modelar", "conteo"))
            and not (modela_1 and conteo_2)
            and sin_negar_7(
                ("tarda", "tardar", "tiempo", "hasta",
                 "supervivencia"), 6)):
        # El conteo negado no enciende su pieza: el
        # tiempo hasta el suceso afirmado manda.
        conceptos.add("supervivencia")
        conceptos.add("tiempo_hasta_suceso")
        conceptos.difference_update(
            calculadora_2 | {"conteos_poisson"})

    # Delegaciones considerando juntas varias medidas:
    # comparar o contrastar delegaciones, oficinas,
    # areas, unidades o plantas, como equipos, grupos,
    # sedes o centros, considerando, mirando o tomando
    # juntas, a la vez o conjuntamente varias medidas,
    # con la lista de medidas y su «y» o varias
    # medidas nombradas, es comparar varias medidas a
    # la vez; la relacion entre dos columnas sigue en
    # correlacion y comparar solo en una medida en
    # comparar grupos.
    compara_4 = sin_negar_7(
        ("compara", "comparar", "comparando",
         "contrasta", "contrastar", "diferencia",
         "diferencias", "difieren", "difiere"), 4)
    grupos_4 = sin_negar_7(
        ("delegacion", "delegaciones", "oficina",
         "oficinas", "area", "areas", "unidad",
         "unidades", "planta", "plantas", "equipo",
         "equipos", "grupo", "grupos", "sede", "sedes",
         "centro", "centros", "tienda", "tiendas",
         "departamento", "departamentos", "clase",
         "clases", "aula", "aulas", "sucursal",
         "sucursales", "zona", "zonas", "region",
         "regiones", "fabrica", "fabricas", "almacen",
         "almacenes", "establecimiento",
         "establecimientos", "local", "locales",
         "colegio", "colegios", "hospital",
         "hospitales"), 6)
    juntas_3 = sin_negar_7(
        ("juntas", "juntos", "conjuntamente",
         "simultaneamente"), 8)
    if secuencia_4("a", "la", "vez") and not negado_6(
            tokens.index("vez"), 8):
        juntas_3 = juntas_3 + [tokens.index("vez")]
    lista_4 = False
    for i in juntas_3:
        ventana_4 = tokens[i + 1:i + 9]
        if "y" in ventana_4\
                and ventana_4.index("y") >= 2\
                and len(ventana_4)\
                > ventana_4.index("y") + 1:
            lista_4 = True
    varias_3 = cerca_9(
        ("varias", "varios", "diversas", "multiples",
         "distintas", "distintos"),
        ("medida", "medidas", "variable", "variables",
         "indicador", "indicadores", "resultado",
         "resultados"), 3)
    if (compara_4 and grupos_4 and juntas_3
            and (lista_4 or varias_3)
            and not cerca_9(
                ("mas", "tres", "cuatro", "cinco",
                 "seis", "siete", "ocho"),
                ("grupo", "grupos", "zona", "zonas",
                 "equipo", "equipos", "sede", "sedes",
                 "centro", "centros", "delegacion",
                 "delegaciones"), 4)
            and not sin_negar_7(("pares",), 5)):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "relacion", "sube_baja", "mas_mas",
                "cambio_cantidad",
                "covaria_mismo_sentido", "comparar",
                "diferencia", "dos_grupos_distinto",
                "grupo", "dimension", "unir",
                "total_clasico", "ajustar_ancova",
                "explicar"})
    elif (posiciones_3(
            ("juntas", "juntos", "conjuntamente"))
            and not juntas_3
            and sin_negar_7(
                ("relacion", "relaciones",
                 "correlacion"), 5)):
        # Considerarlas juntas negado no enciende su
        # pieza: la relacion entre dos columnas
        # afirmada manda.
        conceptos.add("relacion")
        conceptos.difference_update(
            calculadora_2 | {"varias_medidas_manova"})

    # Dos instrumentos midiendo lo mismo: el acuerdo o
    # la concordancia entre dos instrumentos, metodos
    # o aparatos, la bascula, la balanza o el
    # termometro nuevo y el antiguo, midiendo lo mismo
    # o la misma magnitud, con la diferencia frente,
    # contra o respecto a su media o promedio, es si
    # concuerdan dos metodos; la conversion de la
    # version nueva frente a la antigua sigue en A/B y
    # el acuerdo entre jueces en ICC.
    acuerdo_2 = sin_negar_7(
        ("acuerdo", "concordancia", "concuerdan",
         "concuerda"), 4)
    instrumento_2 = sin_negar_7(
        ("instrumento", "instrumentos", "metodo",
         "metodos", "aparato", "aparatos", "bascula",
         "basculas", "balanza", "balanzas",
         "termometro", "termometros", "medidor",
         "medidores", "sensor", "sensores"), 7)
    midiendo_1 = (
        cerca_9(("midiendo", "mide", "miden", "medir",
                 "miden", "pesando", "pesa", "pesan"),
                ("mismo", "misma", "magnitud", "peso",
                 "temperatura", "cantidad"), 4)
        or cerca_9(("mismo", "misma"),
                   ("magnitud", "peso", "temperatura",
                    "cantidad", "medida"), 3))
    diferencia_media_1 = (
        sin_negar_7(("diferencia", "diferencias"), 8)
        and cerca_9(("frente", "contra", "respecto",
                     "versus", "vs"),
                    ("media", "promedio"), 4))
    if (acuerdo_2 and instrumento_2 and midiendo_1
            and diferencia_media_1):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "conversion", "senal_ab", "version",
                "ab_resultado", "mejor_que",
                "superlativo", "acuerdo_jueces",
                "equivalencia_tost", "comparar",
                "diferencia", "dimension", "relacion"})
    elif (posiciones_3(("acuerdo", "concordancia"))
            and not acuerdo_2
            and sin_negar_7(
                ("conversion", "convierte", "convierten",
                 "version"), 6)):
        # El acuerdo negado no enciende su pieza: la
        # conversion afirmada manda.
        conceptos.add("conversion")
        conceptos.add("ab_resultado")
        conceptos.difference_update(
            calculadora_2 | {"concordancia_metodos"})

    # Participantes que hacen falta con potencia:
    # cuantos participantes, personas o casos hacen
    # falta, se necesitan o requiere detectar el
    # efecto o la diferencia buscada con potencia
    # suficiente o una potencia dada, es calcular el
    # tamano de muestra necesario; aplicar mis reglas
    # de calidad sigue en comprobar calidad y la
    # muestra de auditoria en su pieza.
    potencia_2 = sin_negar_7(("potencia",), 6)
    participantes_1 = sin_negar_7(
        ("participante", "participantes", "persona",
         "personas", "caso", "casos", "muestra",
         "sujeto", "sujetos", "paciente", "pacientes",
         "alumno", "alumnos", "cliente", "clientes"), 3)
    hacen_falta_2 = (
        cerca_9(("hacen", "hace"), ("falta",), 3)
        or sin_negar_7(
            ("necesita", "necesitan", "necesito",
             "necesario", "necesaria", "requiere",
             "requieren", "cuantos", "cuantas"), 4))
    detectar_4 = sin_negar_7(
        ("detectar", "detecta", "efecto", "diferencia",
         "cambio"), 4)
    if (potencia_2 and participantes_1
            and hacen_falta_2 and detectar_4):
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "reglas", "falta",
                "blanco", "cumplen",
                "muestra_auditoria", "dimension",
                "comparar", "diferencia"})
    elif (posiciones_3(("potencia",))
            and not potencia_2
            and sin_negar_7(
                ("reglas", "normas", "calidad"), 6)
            and sin_negar_7(
                ("aplica", "aplicar", "cumplen",
                 "comprobar", "comprueba"), 6)):
        # La potencia negada no enciende su pieza:
        # aplicar las reglas afirmado manda.
        conceptos.add("calidad")
        conceptos.add("calidad_regla")
        conceptos.add("reglas")
        conceptos.difference_update(
            calculadora_2 | {"tamano_muestra"})

    # El articulo mas reciente de cada comprador: para
    # cada o por cada comprador, cliente o grupo,
    # indicar, decir o preguntar cual fue el articulo,
    # producto o valor adquirido, comprado o
    # registrado mas recientemente, el ultimo o el
    # primero, es agrupar con la medida clasica
    # primero/ultimo; quedarse con la fila entera mas
    # reciente de cada grupo sigue en su pieza.
    cada_2 = (
        cerca_9(("para", "por", "en"), ("cada",), 3)
        or sin_negar_7(("cada",), 6))
    indica_1 = sin_negar_7(
        ("indica", "indicar", "dime", "di", "cual",
         "que", "muestra", "ensena"), 6)
    valor_grupo_1 = sin_negar_7(
        ("articulo", "articulos", "producto",
         "productos", "compra", "compras", "valor",
         "valores", "pedido", "pedidos", "precio",
         "importe", "fecha"), 7)
    reciente_2 = (
        cerca_9(("mas",),
                ("recientemente", "reciente"), 3)
        or sin_negar_7(
            ("recientemente", "ultimo", "ultima",
             "primero", "primera", "reciente"), 7))
    fila_entera_2 = (
        sin_negar_7(
            ("fila", "filas", "ficha", "fichas",
             "linea", "lineas", "registro",
             "registros", "renglon", "renglones"), 6)
        and sin_negar_7(
            ("queda", "quedarse", "quedate", "conserva",
             "conservar", "deja", "dejar"), 5))
    if (cada_2 and indica_1 and valor_grupo_1
            and reciente_2 and not fila_entera_2):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("extremo_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("por_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_2 | {
                "ultima_fila", "ultima_ficha",
                "primeras_filas", "calculo_grupo",
                "valor_central_grupo", "calculo",
                "dimension", "filtrar",
                "filtro_quedarse"})
    elif (posiciones_3(
            ("indica", "indicar", "recientemente"))
            and not (indica_1 and reciente_2)
            and fila_entera_2):
        # Indicar el ultimo negado no enciende su
        # pieza: quedarse con la fila afirmado manda.
        conceptos.add("ultima_fila")
        conceptos.add("ultima_ficha")
        conceptos.difference_update(
            calculadora_2 | {
                "primero_ultimo_grupo", "extremo_grupo"})

    # Cuartil segun el canal: el cuartil inferior o
    # superior, un percentil o un decil de una medida
    # segun, por o en cada canal, grupo o categoria,
    # es agrupar con calculo de R; el cuartil sin
    # grupo sigue en resumir una columna y cuanto
    # suman las ventas de cada tienda en agrupar de
    # Trabajo.
    cuartil_2 = sin_negar_7(
        ("cuartil", "cuartiles", "percentil",
         "percentiles", "decil", "deciles", "mediana",
         "medianas"), 4)
    segun_grupo_1 = (
        any(not negado_6(i, 6)
            for i in posiciones_3(("segun", "por", "cada")))
        and cerca_9(("segun", "por"),
                ("canal", "canales", "grupo", "grupos",
                 "categoria", "categorias", "sede",
                 "sedes", "tienda", "tiendas", "centro",
                 "centros", "departamento",
                 "departamentos", "aula", "aulas",
                 "oficina", "oficinas", "delegacion",
                 "delegaciones", "zona", "zonas",
                 "region", "regiones", "cliente",
                 "clientes", "producto", "productos",
                 "comercial", "comerciales", "venta",
                 "ventas", "transportista",
                 "transportistas", "distrito",
                 "distritos", "equipo", "equipos",
                 "clinica", "clinicas", "ruta", "rutas",
                 "tipo", "tipos", "hogar", "hogares",
                 "barrio", "barrios", "municipio",
                 "municipios", "provincia",
                 "provincias", "pais", "paises"), 5)
        or cerca_9(("cada",),
                   ("canal", "grupo", "categoria",
                    "sede", "tienda", "centro",
                    "departamento", "aula", "oficina",
                    "delegacion", "zona", "region"), 4))
    if cuartil_2 and segun_grupo_1:
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        conceptos.add("calculo")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_2 | {
                "valor_central", "resumir_columna",
                "dispersion", "dispersion_llano",
                "atipico", "fuera_normal",
                "no_encaja_resto", "total_clasico",
                "agrupacion_clasica", "por_grupo",
                "cada_grupo", "segun_grupo",
                "primero_ultimo_grupo", "extremo_grupo",
                "dimension"})
    elif (posiciones_3(
            ("cuartil", "percentil", "decil"))
            and cuartil_2 and not segun_grupo_1
            and any(negado_6(i, 6)
                    for i in posiciones_3(
                        ("segun", "por")))):
        # El segun el grupo negado o ausente no agrupa:
        # resumir la columna afirmado manda.
        conceptos.add("valor_central")
        conceptos.add("resumir_columna")
        conceptos.difference_update(
            calculadora_2 | {
                "calculo_grupo", "valor_central_grupo"})

    # Formato negando las reglas internas: revisar o
    # comprobar el formato de cada correo, que lleve
    # arroba, cada movil con nueve cifras o digitos,
    # la matricula o el codigo, tambien sin aplicar
    # las reglas internas, normas o reglas de calidad,
    # en ambos ordenes, es comprobar datos; aplicar
    # mis reglas afirmado sigue en comprobar calidad.
    revisa_2 = sin_negar_7(
        ("revisa", "revisar", "comprueba", "comprobar",
         "verifica", "verificar", "valida", "validar"),
        3)
    formato_1 = (
        sin_negar_7(("arroba",), 7)
        or cerca_9(("movil", "telefono", "celular"),
                   ("nueve", "cifras", "digitos",
                    "digito"), 5)
        or cerca_9(("correo", "email", "mail"),
                   ("arroba", "formato", "forma"), 5)
        or cerca_9(("matricula", "codigo", "postal",
                    "dni", "nif", "iban"),
                   ("forma", "formato", "cifras",
                    "digitos", "letras"), 5)
        or sin_negar_7(("formato",), 7))
    calidad_afirmada_1 = (
        sin_negar_7(("reglas", "normas", "calidad"), 4)
        and sin_negar_7(
            ("aplica", "aplicar", "comprobar",
             "comprueba", "cumplen"), 3))
    formato_negado_1 = any(
        negado_6(i, 3)
        for i in posiciones_3(
            ("revisar", "revisa", "mirar", "mira",
             "verificar", "verifica")))
    if (revisa_2 and formato_1
            and not (calidad_afirmada_1
                     and formato_negado_1)):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            agrupar_8 | calculadora_2 | {
                "comprobar", "calidad", "calidad_regla",
                "calidad_aviso", "reglas", "falta",
                "blanco", "cumplen", "negativo",
                "dimension", "ver_errores",
                "quitar_errores"})
    elif (calidad_afirmada_1
            and (formato_negado_1 or not revisa_2)):
        # El formato negado no enciende su pieza:
        # aplicar las reglas afirmado manda.
        conceptos.add("calidad")
        conceptos.add("calidad_regla")
        conceptos.add("reglas")
        conceptos.difference_update(
            calculadora_2 | {"comprobar_formato"})

    # -- la estructura manda sobre la
    # palabra suelta (la misma persona repetida con
    # todos sus datos iguales conservando una sola
    # copia es quitar repetidos y no valor fijo,
    # ensenar aparte las filas con valores que no
    # cuadran sin borrarlas es ver filas con errores
    # y no unir dos tablas, numerar las filas desde
    # la primera hasta la ultima es numerar filas y
    # no la ultima de cada grupo, reconstruir como
    # ha cambiado el sueldo de cada trabajador con
    # las nominas de cada mes es el historico de
    # cambios, y vigilar si una maquina se mantiene
    # bajo control o se va desviando con el tiempo
    # es la estabilidad de un proceso y no el tiempo
    # hasta un suceso). --

    # Ninguna de las cinco estructuras es la
    # calculadora de Trabajo: sus conceptos de paso
    # no se quedan con la frase afirmada ni con la
    # vecina.
    calculadora_3 = calculadora_2

    # Repetido con todos los datos iguales y una
    # sola copia: una persona, cliente, socio, ficha
    # o registro repetido o duplicado, con todos sus
    # datos, campos o valores iguales o identicos,
    # conservando, dejando o quedandose con una sola
    # o unica copia, ficha o ejemplar de cada una,
    # es quitar repetidos; anadir una columna con
    # valor fijo sigue en su pieza, traer el nombre
    # de la otra tabla en buscar en otra y contar
    # palabras repetidas en su pieza.
    repetida_1 = sin_negar_7(
        ("repetid", "duplicad"), 9)
    todos_iguales_1 = (
        cerca_9(("todos", "todas", "todo"),
                ("datos", "campos", "valores",
                 "iguales", "identic", "mismos",
                 "mismas"), 4)
        or cerca_9(("datos", "campos", "valores"),
                   ("iguales", "identic", "mismos",
                    "mismas"), 3)
        or sin_negar_7(("identic",), 9))
    una_copia_1 = (
        cerca_9(("una", "un", "solo", "sola",
                 "unica", "unico"),
                ("copia", "copias", "ficha", "fichas",
                 "ejemplar", "ejemplares", "registro",
                 "registros", "fila", "filas"), 3)
        and sin_negar_7(
            ("copia", "copias", "ficha", "fichas",
             "ejemplar", "ejemplares"), 9))
    conserva_4 = sin_negar_7(
        ("conserva", "conservar", "deja", "dejar",
         "quedate", "quedar", "queda", "mantiene",
         "mantener", "elimina", "eliminar", "quita",
         "quitar", "borra", "borrar"), 4)
    if (repetida_1 and todos_iguales_1
            and una_copia_1 and conserva_4):
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.add("quitar")
        conceptos.difference_update(
            agrupar_8 | calculadora_3 | {
                "valor_fijo", "traer_dato", "traer",
                "buscar_otra", "traer_otra",
                "otra_tabla", "elegir_columnas",
                "renombrar_columna", "ultima_fila",
                "ultima_ficha", "palabras",
                "palabras_texto", "parecido",
                "casi_igual", "dimension", "cada"})
    elif (posiciones_3(("repetid", "duplicad"))
            and not repetida_1
            and sin_negar_7(
                ("anade", "anadir", "agrega",
                 "agregar", "pon", "poner", "crea",
                 "crear"), 3)
            and sin_negar_7(("columna", "columnas"), 6)
            and sin_negar_7(("fijo", "fija"), 6)):
        # Lo repetido negado no enciende su pieza:
        # anadir la columna con valor fijo afirmado
        # manda.
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            calculadora_3 | {
                "repetidas_fila", "repetidos_deja_uno",
                "duplicado", "repetido"})

    # Ensenar aparte valores que no cuadran:
    # ensenar, mostrar o apartar aparte las filas,
    # lineas o registros con valores que no cuadran,
    # no encajan, no concuerdan o estan descuadrados,
    # imposibles, invalidos o erroneos, para
    # revisarlos o inspeccionarlos sin borrarlos, es
    # ver filas con errores; unir o conciliar dos
    # tablas afirmado sigue en unir dos tablas y
    # eliminarlas en quitar filas con errores.
    ensena_2 = sin_negar_7(
        ("ensen", "muestr", "mostr", "aparta",
         "apartar", "separa", "separar", "verlas",
         "verlos"), 3)
    objeto_6 = sin_negar_7(
        ("fila", "filas", "linea", "lineas",
         "registro", "registros", "ficha", "fichas",
         "renglon", "renglones", "pedido", "pedidos",
         "factura", "facturas", "formulario",
         "formularios"), 6)
    no_cuadra_1 = (
        cerca_9(("no",),
                ("cuadra", "cuadran", "encaja",
                 "encajan", "concuerda", "concuerdan",
                 "coincide", "coinciden", "cierra",
                 "cierran"), 3)
        or sin_negar_7(
            ("descuadrad", "imposible", "imposibles",
             "invalid", "errone", "error", "errores"),
            9))
    aparte_2 = (
        sin_negar_7(
            ("aparte", "apartadas", "apartados",
             "separadas", "separados", "revis",
             "inspeccion", "mirar", "mirarlas",
             "conservand", "conservarlas",
             "manteniend"), 4)
        or cerca_9(("sin",),
                   ("borrar", "borrarlas", "eliminar",
                    "eliminarlas", "quitar",
                    "quitarlas", "descartar",
                    "descartarlas"), 2))
    elimina_2 = [
        i for i in sin_negar_7(
            ("elimina", "eliminar", "descarta",
             "descartar", "quita", "quitar", "borra",
             "borrar", "retira", "retirar"), 3)
        if not (i >= 1 and tokens[i - 1] == "sin")]
    if ensena_2 and objeto_6 and no_cuadra_1\
            and aparte_2:
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_3 | {
                "quitar_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "conciliar", "conciliar_dos",
                "unir", "unir_tablas_llano", "clave",
                "otra_tabla", "traer_dato", "filtrar",
                "primeras_filas", "dimension"})
    elif (not ensena_2 and elimina_2 and objeto_6
            and no_cuadra_1):
        # Ensenarlas aparte negado no enciende su
        # pieza: eliminarlas afirmado manda.
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            calculadora_3 | {
                "ver_errores", "conciliar",
                "conciliar_dos", "unir",
                "unir_tablas_llano", "clave"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ensena_2
            and sin_negar_7(
                ("une", "unir", "junta", "juntar",
                 "cruza", "cruzar", "concilia",
                 "conciliar", "cuadra", "cuadrar"), 3)
            and sin_negar_7(
                ("tabla", "tablas", "lista", "listas",
                 "fichero", "archivo"), 6)):
        # Ensenarlas aparte negado no enciende su
        # pieza: unir o conciliar las dos tablas
        # afirmado manda.
        conceptos.add("unir")
        conceptos.add("unir_tablas_llano")
        conceptos.add("conciliar_dos")
        conceptos.difference_update(
            calculadora_3 | {
                "ver_errores", "quitar_errores"})

    # Numerar desde la primera hasta la ultima:
    # numerar o enumerar las filas, lineas, registros
    # o renglones de la lista o tabla desde la
    # primera hasta la ultima, de principio a fin o
    # con un numero correlativo, es numerar filas;
    # quedarse con la ultima o la mas reciente de
    # cada grupo sigue en ultima fila de cada grupo
    # y quedarse con las primeras diez en primeras
    # filas.
    numera_1 = sin_negar_7(
        ("numera", "numerar", "enumera", "enumerar",
         "numerando"), 3)
    filas_4 = sin_negar_7(
        ("fila", "filas", "linea", "lineas",
         "registro", "registros", "renglon",
         "renglones"), 5)
    recorrido_1 = (
        cerca_9(("desde", "de"),
                ("primera", "primero", "principio",
                 "inicio"), 3)
        or cerca_9(("hasta",),
                   ("ultima", "ultimo", "final", "fin"),
                   3)
        or sin_negar_7(
            ("correlativ", "secuencial",
             "consecutiv"), 8)
        or cerca_9(("cada",),
                   ("fila", "linea", "registro"), 3)
        or sin_negar_7(("lista", "tabla"), 6))
    if numera_1 and filas_4 and recorrido_1:
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            agrupar_8 | calculadora_3 | {
                "ultima_fila", "ultima_ficha",
                "primeras_filas", "ordenar",
                "direccion_orden", "dimension",
                "texto_tipo", "cada"})
    elif (posiciones_3(
            ("numera", "numerar", "enumera",
             "enumerar"))
            and not numera_1
            and cerca_9(
                ("ultima", "ultimo", "reciente",
                 "recientes"),
                ("fila", "ficha", "registro",
                 "linea", "nomina"), 3)
            and sin_negar_7(
                ("cada", "grupo", "grupos"), 8)):
        # Numerar negado no enciende su pieza:
        # quedarse con la ultima de cada grupo
        # afirmado manda.
        conceptos.add("ultima_fila")
        conceptos.add("ultima_ficha")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            calculadora_3 | {"numerar_filas"})
    elif (posiciones_3(
            ("numera", "numerar", "enumera",
             "enumerar"))
            and not numera_1
            and cerca_9(
                ("primeras", "primeros"),
                ("fila", "filas", "linea", "lineas",
                 "registro", "registros"), 3)):
        # Numerar negado no enciende su pieza:
        # quedarse con las primeras filas afirmado
        # manda.
        conceptos.add("primeras_filas")
        conceptos.difference_update(
            calculadora_3 | {
                "numerar_filas", "ultima_fila",
                "ultima_ficha"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"i", "calculadora_2", "calculadora_3"}
        }
    )
