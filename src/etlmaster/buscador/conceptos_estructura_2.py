"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_2"]


def aplicar_estructura_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    sin_negar_7 = contexto.get("sin_negar_7")
    negado_6 = contexto.get("negado_6")
    cerca_9 = contexto.get("cerca_9")
    cuanto_2 = contexto.get("cuanto_2")
    posiciones_3 = contexto.get("posiciones_3")
    secuencia_4 = contexto.get("secuencia_4")
    agrupar_8 = contexto.get("agrupar_8")
    ingreso_2 = sin_negar_7(
        ("ingres", "vend", "factur", "recaud",
         "cobr", "ganado", "ganada"), 5)
    por_cada_1 = [
        i for i in range(len(tokens) - 1)
        if tokens[i] == "por"
        and tokens[i + 1] == "cada"
        and not negado_6(i + 1, 5)]
    calculo_3 = sin_negar_7(
        ("porcentaje", "porcentajes", "media",
         "promedio", "mediana", "percentil",
         "desviacion", "veces"), 6)
    unidad_1 = cerca_9(
        ("cada",),
        ("euro", "euros", "unidad", "unidades",
         "kilo", "kilos", "litro", "litros"), 2)
    if (cuanto_2 and ingreso_2 and por_cada_1
            and not calculo_3 and not unidad_1):
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            {"repetir_cierre", "calculo_grupo",
             "calculo", "parte_cien",
             "valor_central_grupo", "peso_total",
             "cada_categoria", "veces_cada",
             "cien_proporcion", "proporcion_suelta",
             "proporcion", "dimension"})
    elif (posiciones_3(("ingres", "vend", "factur"))
            and not ingreso_2
            and sin_negar_7(
                ("repite", "repetir", "repitiendo"),
                3)):
        # Sumar lo ingresado por cada grupo negado no
        # enciende su pieza: repetir los pasos
        # afirmado manda.
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "calculo_grupo", "parte_cien"})

    # Coste con componentes anidados: calcular el
    # coste de cada producto, plato, receta o menu
    # combinando, sumando o juntando componentes,
    # ingredientes o elaboraciones que a su vez se
    # fabrican, elaboran o componen con otros
    # componentes, o que llevan otros dentro, es
    # coste de receta o producto; resumir columnas
    # en componentes sigue en PCA, los niveles de la
    # jerarquia en organigrama, que comprar para
    # fabricar en necesidades y sumar el coste por
    # sede en agrupar.
    coste_2 = sin_negar_7(
        ("coste", "costo", "cuesta", "cuestan",
         "escandallo"), 4)
    producto_1 = sin_negar_7(
        ("producto", "plato", "receta", "menu"), 4)
    componentes_1 = sin_negar_7(
        ("componente", "ingrediente", "elaboracion",
         "preparacion", "subreceta"), 5)
    anidado_2 = (
        (secuencia_4("a", "su", "vez")
         and not negado_6(tokens.index("vez"), 6))
        or cerca_9(
            ("fabric", "elabor", "componen",
             "compone", "hacen", "hace"),
            ("otro", "otros", "otra", "otras"), 4)
        or cerca_9(
            ("llevan", "lleva", "contienen",
             "contiene", "incluyen", "incluye"),
            ("otro", "otros", "otra", "otras",
             "componente", "ingrediente",
             "subreceta"), 4))
    if (coste_2 and producto_1 and componentes_1
            and anidado_2):
        conceptos.add("coste_receta")
        conceptos.difference_update(
            agrupar_8 | {
                "componentes_pca", "factorial",
                "organigrama", "necesidades",
                "necesidades_compra", "calculo_fila",
                "columna_nueva", "operacion_columnas",
                "dimension", "numero",
                "repetir_cierre"})
    elif (posiciones_3(("coste", "costo"))
            and not coste_2
            and sin_negar_7(
                ("columnas", "columna", "variables"),
                5)
            and componentes_1):
        # El coste anidado negado no enciende su
        # pieza: resumir columnas en componentes
        # afirmado manda.
        conceptos.add("componentes_pca")
        conceptos.difference_update(
            {"coste_receta"})

    # -- la estructura manda sobre la
    # palabra suelta (retirar formularios a los que
    # les falta un dato obligatorio es quitar filas
    # incompletas y no comprobar calidad, que pedidos
    # no tienen su factura en la otra tabla es filas
    # sin pareja y no sin destino, pasar cada dato a
    # la columna equivalente de la plantilla segun la
    # correspondencia es volcar en otra tabla y no
    # equivalencia TOST, multiplicar los valores en
    # la misma columna es modificar valor y no sin
    # destino, repartir el gasto total segun el peso
    # de cada uno es repartir un total y no contar
    # valores, comparar lo que deberia haber con lo
    # contado es esperado y real y no comparar
    # grupos, traer la tabla a la mesa para calcular
    # es elegir tabla y no sin destino, el factor de
    # Bayes afirmado es su pieza y no comparar
    # grupos, y sustituir un texto por otro sin
    # contar palabras que se repiten es buscar y
    # reemplazar y no agrupar). --

    # Retirar formularios a los que les falta un
    # dato: retirar, apartar, descartar, eliminar,
    # quitar o tirar los formularios, expedientes,
    # solicitudes, pedidos, fichas, filas, lineas o
    # registros a los que les falta, donde falta o
    # cuando falta un dato, o sin un campo
    # obligatorio, es quitar filas incompletas;
    # aplicar mis reglas sigue en comprobar calidad,
    # rellenar los huecos en rellenar vacios y
    # retirar renglones completamente en blanco en
    # quitar filas vacias.
    descarta_3 = sin_negar_7(
        ("retira", "retirar", "aparta", "apartar",
         "descarta", "descartar", "elimina", "eliminar",
         "quita", "quitar", "tira", "tirar",
         "borra", "borrar"), 3)
    objeto_4 = sin_negar_7(
        ("formulario", "expediente", "solicitud",
         "pedido", "reserva", "alta", "cliente",
         "ficha", "fila", "linea", "registro",
         "renglon", "factura", "socio", "alumno",
         "inscripcion", "documento"), 4)
    falta_7 = [
        i for i in posiciones_3(("falta", "faltan"))
        if not negado_6(i, 4)]
    donde_falta_2 = (
        bool(falta_7)
        and (cerca_9(("donde", "cuando"),
                     ("falta", "faltan"), 3)
             or cerca_9(("les", "le"),
                        ("falta", "faltan"), 3)
             or any(abs(i - j) <= 6
                    for i in falta_7
                    for j in objeto_4)))
    sin_dato_2 = (
        cerca_9(("sin",),
                ("correo", "telefono", "direccion",
                 "nombre", "campo", "dato", "nif", "dni",
                 "cuenta", "apellido", "ciudad",
                 "provincia"), 2)
        and bool(posiciones_3(
            ("obligatorio", "obligatoria",
             "obligatorios", "obligatorias"))))
    if (descarta_3 and objeto_4
            and (donde_falta_2 or sin_dato_2)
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
            ("retira", "retirar", "aparta", "apartar",
             "descarta", "descartar", "elimina",
             "eliminar"))
            and not descarta_3
            and sin_negar_7(
                ("reglas", "normas", "calidad"), 4)):
        # Retirar incompletos negado no enciende su
        # pieza: aplicar mis reglas afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"filas_incompletas"})

    # Sin su correspondiente en la otra tabla: que,
    # cuales o quienes, con un objeto que no tiene,
    # no aparece, falta o queda sin su pareja, su
    # factura, su pago o su correspondiente en la
    # otra tabla, lista u hoja, es filas sin pareja;
    # traer un dato desde la otra tabla sigue en
    # buscar en otra tabla y unir dos tablas por su
    # clave en unir tablas.
    pregunta_1 = [
        i for i in posiciones_3(
            ("que", "cuales", "cual", "quienes",
             "quien"))
        if not negado_6(i, 4)]
    otra_1 = cerca_9(
        ("otra", "otro", "segunda", "segundo"),
        ("tabla", "lista", "hoja", "fichero",
         "archivo"), 2)
    no_tiene_1 = (
        cerca_9(("no",),
                ("tienen", "tiene", "aparece",
                 "aparecen", "esta", "estan", "hay",
                 "figura", "figuran"), 2)
        or cerca_9(("sin",),
                   ("pareja", "correspondiente",
                    "factura", "pago", "registro",
                    "albaran"), 2)
        or bool(falta_7))
    documento_1 = sin_negar_7(
        ("correspondiente", "pareja", "factura",
         "pago", "registro", "albaran", "pedido",
         "cliente"), 5)
    if pregunta_1 and otra_1 and no_tiene_1\
            and documento_1:
        conceptos.add("sin_pareja_llano")
        conceptos.add("pareja")
        conceptos.add("otra_tabla")
        conceptos.difference_update(
            agrupar_8 | {
                "traer_dato", "buscar_otra", "traer_otra",
                "buscar", "unir", "conciliar_dos",
                "parecido", "casi_igual", "filtrar",
                "filtro_quedarse", "falta", "dimension"})
    elif (otra_1 and not pregunta_1
            and cerca_9(("sin", "no"),
                        ("buscar", "busca"), 2)
            and posiciones_3(("pareja", "factura"))
            and sin_negar_7(
                ("trae", "traer", "busca", "buscar"),
                3)):
        # Los sin pareja negados no encienden su
        # pieza: traer el dato afirmado manda.
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja"})

    # Pasar a la columna equivalente de la
    # plantilla: pasar, volcar, trasladar o llevar
    # cada dato, campo, columna o fila a la columna
    # o campo equivalente o correspondiente de mi
    # plantilla, tabla o formato destino, segun la
    # correspondencia o el mapa que te doy, es
    # volcar en otra tabla; dos grupos equivalentes
    # dentro de un margen sigue en TOST y renombrar
    # las columnas en seleccionar y renombrar.
    pasa_1 = sin_negar_7(
        ("pasa", "pasar", "volca", "volcar",
         "traslada", "trasladar", "lleva", "llevar",
         "copia", "copiar", "vuelca"), 3)
    columna_equivalente_1 = cerca_9(
        ("columna", "campo"),
        ("equivalente", "correspondiente"), 3)
    destino_2 = sin_negar_7(
        ("plantilla", "destino", "formato",
         "correspondencia", "mapa"), 5)
    if pasa_1 and columna_equivalente_1\
            and destino_2:
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            agrupar_8 | {
                "equivalencia_tost", "comparar",
                "diferencia", "grupo",
                "dos_grupos_distinto",
                "columnas_a_filas", "filas_a_columnas",
                "elegir_columnas", "renombrar_columna",
                "apilar", "unir", "mapa", "mapa_zona",
                "dimension"})
    elif (posiciones_3(
            ("pasa", "pasar", "volca", "volcar",
             "traslada", "trasladar"))
            and not pasa_1
            and sin_negar_7(
                ("equivalente", "equivalentes",
                 "margen", "tost"), 5)):
        # Volcar en la plantilla negado no enciende
        # su pieza: la equivalencia afirmada manda.
        conceptos.add("equivalencia_tost")
        conceptos.difference_update(
            {"volcar_destino"})

    # Operar los valores en la misma columna:
    # multiplicar, dividir, sumar o restar un
    # numero a los valores de una columna o campo,
    # dejandolos o guardandolos en la misma columna
    # o sobre ella, es modificar valor; crear una
    # columna nueva calculando cada fila sigue en
    # la calculadora de Trabajo, convertir
    # kilometros a millas en convertir unidades y
    # corregir una celda concreta en cambiar
    # valores.
    opera_1 = sin_negar_7(
        ("multiplica", "multiplicar", "multiplicando",
         "divide", "dividir", "dividiendo",
         "suma", "sumar", "sumando",
         "resta", "restar", "restando"), 3)
    valores_2 = sin_negar_7(
        ("valores", "valor", "columna", "campo"), 5)
    misma_2 = cerca_9(
        ("misma", "mismo"),
        ("columna", "campo"), 3)
    unidades_6 = sin_negar_7(
        ("kilometros", "millas", "litros", "galones",
         "kilos", "libras", "metros", "pies"), 5)
    crea_nueva_1 = any(
        not negado_6(i, 2)
        and any(tokens[j] in ("columna", "campo")
                for j in range(i, min(len(tokens),
                                      i + 4)))
        for i in posiciones_3(("crea", "crear")))
    if opera_1 and valores_2 and misma_2\
            and not unidades_6 and not crea_nueva_1:
        conceptos.add("operar_valores")
        conceptos.difference_update(
            agrupar_8 | {
                "calculo_fila", "columna_nueva",
                "operacion_columnas", "ratio",
                "ratio_unidad", "multiplicar",
                "convertir_unidades", "redondear",
                "corregir_celda", "proporcion",
                "proporcion_suelta", "cien_proporcion",
                "cada_categoria", "veces_cada",
                "valor_fijo", "dimension", "numero",
                "numero_palabra"})
    elif (posiciones_3(
            ("multiplica", "multiplicar", "divide",
             "dividir"))
            and not opera_1
            and sin_negar_7(
                ("crea", "crear", "nueva", "nuevo",
                 "calculando", "calcula"), 4)):
        # Modificar la misma columna negado no
        # enciende su pieza: la columna nueva
        # afirmada manda.
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.add("operacion_columnas")
        conceptos.difference_update(
            {"operar_valores"})

    # Repartir el total segun el peso de cada uno:
    # repartir, distribuir o prorratear el gasto,
    # importe, coste o total comun entre los
    # pedidos, clientes, centros o filas segun, en
    # proporcion a o en funcion del peso, tamano,
    # ventas o importe de cada uno, es repartir un
    # total; contar apariciones con su porcentaje
    # sigue en contar valores y proporciones y
    # segmentar segun el parecido en segmentar.
    reparte_1 = sin_negar_7(
        ("reparte", "repartir", "repartiendo",
         "distribuye", "distribuir", "prorratea",
         "prorratear"), 3)
    total_2 = sin_negar_7(
        ("total", "gasto", "importe", "coste",
         "costo", "comun"), 5)
    segun_peso_1 = (
        cerca_9(("segun", "proporcion", "funcion"),
                ("peso", "tamano", "ventas", "importe",
                 "superficie", "horas", "unidades"), 4)
        or cerca_9(("peso", "tamano"),
                   ("cada",), 4))
    if reparte_1 and total_2 and segun_peso_1:
        conceptos.add("repartir_comun")
        conceptos.add("repartir")
        conceptos.difference_update(
            agrupar_8 | {
                "cada_categoria", "veces_cada",
                "proporcion_suelta", "proporcion",
                "cien_proporcion", "veces_peso",
                "segmentar", "segmentar_variante",
                "parte_cien", "calculo_grupo",
                "calculo", "total_clasico",
                "dimension", "peso_total"})
    elif (posiciones_3(
            ("reparte", "repartir", "distribuye",
             "distribuir", "prorratea", "prorratear"))
            and not reparte_1
            and sin_negar_7(
                ("veces", "aparece", "aparecen",
                 "porcentaje"), 5)):
        # Repartir el total negado no enciende su
        # pieza: contar apariciones afirmado manda.
        conceptos.add("veces_cada")
        conceptos.add("cada_categoria")
        conceptos.add("cien_proporcion")
        conceptos.difference_update(
            {"repartir_comun", "repartir"})

    # Lo que deberia haber frente a lo contado:
    # comparar o contrastar lo que deberia haber,
    # lo esperado o lo que dice el sistema con lo
    # contado, lo real o lo observado es comparar
    # esperado y real; comparar las ventas entre
    # dos sedes o grupos sigue en comparar grupos.
    compara_2 = sin_negar_7(
        ("compara", "comparar", "comparando",
         "contrasta", "contrastar", "diferencia"), 3)
    esperado_1 = [
        i for i in posiciones_3(
            ("deberia", "deberian", "esperad",
             "previst", "presupuesto", "sistema",
             "teoric"))
        if not negado_6(i, 5)]
    real_4 = [
        i for i in posiciones_3(
            ("contad", "real", "observad",
             "registrad", "inventariad", "gastad",
             "arqueo"))
        if not negado_6(i, 5)]
    if compara_2 and esperado_1 and real_4:
        conceptos.add("esperado_real")
        conceptos.difference_update(
            agrupar_8 | {
                "comparar", "diferencia", "grupo",
                "dos_grupos_distinto",
                "mas_de_dos_grupos", "dimension",
                "conciliar_dos", "unir"})
    elif (posiciones_3(("esperad", "contad"))
            and cerca_9(("sin", "no"),
                        ("comparar", "contrastar"), 2)
            and not (esperado_1 and real_4)
            and compara_2
            and sin_negar_7(
                ("ventas", "grupos", "grupo", "sedes",
                 "sede"), 5)):
        # El esperado y real negado no enciende su
        # pieza: comparar grupos afirmado manda.
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.add("dos_grupos_distinto")
        conceptos.difference_update(
            {"esperado_real", "falta_cobrar",
             "esperado", "arqueo"})

    # Traer la tabla a la mesa para calcular:
    # traer, llevar, poner, cargar o elegir la
    # tabla o lista de pedidos, ventas o clientes
    # a la mesa, al banco R o para empezar a
    # calcular, con el verbo junto a la tabla y la
    # mesa junto a ella, es elegir tabla; traer un
    # dato desde la otra tabla sigue en buscar en
    # otra tabla y unir dos tablas en unir tablas.
    trae_1 = [
        i for i in posiciones_3(
            ("trae", "traer", "lleva", "llevar",
             "pon", "poner", "carga", "cargar",
             "elige", "elegir", "selecciona",
             "seleccionar"))
        if not negado_6(i, 3)]
    tabla_3 = posiciones_3(("tabla", "lista"))
    mesa_2 = posiciones_3(("mesa",)) + [
        i for i in posiciones_3(("calcular", "calculo"))
        if any(tokens[j] in ("para", "empezar",
                             "empieza", "banco")
               for j in range(max(0, i - 4), i + 1))]
    a_la_mesa_1 = any(
        abs(i - j) <= 4 and abs(j - k) <= 6
        for i in trae_1
        for j in tabla_3
        for k in mesa_2)
    if a_la_mesa_1:
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            agrupar_8 | {
                "traer_dato", "buscar_otra", "traer_otra",
                "otra_tabla", "buscar", "unir",
                "conciliar_dos", "calculo",
                "calculo_grupo", "dimension"})
    elif (posiciones_3(("mesa",))
            and cerca_9(("sin", "no"),
                        ("traer", "trae", "elegir",
                         "elige"), 2)
            and not a_la_mesa_1
            and sin_negar_7(
                ("trae", "traer", "busca", "buscar"), 3)
            and otra_1):
        # Elegir tabla negado no enciende su pieza:
        # traer el dato de la otra tabla afirmado
        # manda.
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"elegir_tabla_r"})

    # Factor de Bayes afirmado: contrastar,
    # comparar o medir la diferencia o el efecto
    # entre grupos con un factor de Bayes o con
    # criterio bayesiano afirmado es contrastar con
    # factor de Bayes; la diferencia entre grupos
    # sin factor de Bayes sigue en comparar grupos.
    bayes_1 = [
        i for i in posiciones_3(("bayes", "bayesiano",
                                "bayesiana"))
        if not negado_6(i, 5)]
    if bayes_1:
        conceptos.add("factor_bayes")
        conceptos.difference_update(
            agrupar_8 | {
                "comparar", "diferencia", "grupo",
                "dos_grupos_distinto",
                "mas_de_dos_grupos", "dimension"})
    elif (posiciones_3(("bayes", "bayesiano",
                        "bayesiana"))
            and not bayes_1
            and sin_negar_7(
                ("diferencia", "compara", "comparar",
                 "grupos", "grupo"), 5)):
        # El factor de Bayes negado no enciende su
        # pieza: comparar grupos afirmado manda.
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.add("dos_grupos_distinto")
        conceptos.difference_update(
            {"factor_bayes"})

    # Sustituir un texto por otro: sustituir,
    # reemplazar o cambiar un texto, abreviatura o
    # valor por otro afirmado, con el por entre lo
    # que sale y lo que entra, es buscar y
    # reemplazar; contar que palabras se repiten
    # afirmado sigue en contar palabras repetidas,
    # rellenar donde falte en rellenar vacios y
    # agrupar por grupo en agrupar.
    sustituye_1 = [
        i for i in posiciones_3(
            ("sustituye", "sustituir", "sustituyendo",
             "reemplaza", "reemplazar", "reemplazando",
             "cambia", "cambiar", "cambiando"))
        if not negado_6(i, 2)]
    por_1 = any(
        tokens[j] == "por"
        for i in sustituye_1
        for j in range(i + 1,
                       min(len(tokens), i + 7)))
    tipo_2 = cerca_9(
        ("tipo",), ("columna", "campo", "numero",
                    "fecha", "texto"), 3)
    localiza_2 = (
        cerca_9(("por",),
                ("codigo", "numero", "referencia",
                 "clave"), 3)
        or sin_negar_7(
            ("buscand", "localizand", "codigo",
             "referencia"), 5))
    if sustituye_1 and por_1 and not tipo_2\
            and not localiza_2:
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            agrupar_8 | {
                "palabras", "palabras_texto", "aparece",
                "repetido", "repetidas_fila",
                "repetidos_deja_uno", "total_clasico",
                "dimension", "cada_categoria",
                "veces_cada"})
    elif (posiciones_3(
            ("sustituye", "sustituir", "reemplaza",
             "reemplazar"))
            and not sustituye_1
            and sin_negar_7(
                ("palabras", "palabra"), 5)
            and sin_negar_7(
                ("repiten", "repetidas", "repetidos",
                 "cuenta", "contar"), 5)):
        # Sustituir negado no enciende su pieza:
        # contar las palabras afirmado manda.
        conceptos.add("palabras")
        conceptos.add("palabras_texto")
        conceptos.difference_update(
            {"buscar_reemplazar"})

    # -- la estructura manda sobre la
    # palabra suelta (repetidos con todos los datos
    # iguales dejando una unica ficha es quitar
    # repetidos y no agrupar, ensenar aparte las
    # filas con datos erroneos para revisarlas sin
    # eliminarlas es ver filas con errores y no sin
    # destino, unir con los datos de la otra usando
    # el codigo que comparten es unir dos tablas y
    # no agrupar, cuanto cuesta fabricar cada
    # producto sumando el coste de sus piezas es
    # coste de receta o producto y no agrupar, las
    # preguntas de la encuesta en factores latentes
    # es analisis factorial y no red de relaciones,
    # y el efecto con mediciones que se repiten
    # dentro de cada grupo es mixtos y no
    # regresion). --

    # Repetidos iguales dejando una unica ficha:
    # repetidos o duplicados con todos los datos
    # iguales o identicos, dejando o quedandose con
    # una unica o una sola ficha, fila o copia de
    # cada uno, es quitar repetidos; cuanto se
    # vendio por sede sigue en agrupar, la fila mas
    # reciente de cada grupo en ultima fila y contar
    # palabras que se repiten en su pieza.
    repet_1 = sin_negar_7(
        ("repetid", "duplicad"), 5)
    iguales_1 = (
        cerca_9(("datos", "ficha", "filas", "registros",
                 "todos", "todas"),
                ("iguales", "igual", "identic",
                 "mismos", "mismas"), 4))
    unica_1 = cerca_9(
        ("una", "un"), ("unica", "unico", "sola", "solo"),
        2)
    deja_1 = sin_negar_7(
        ("deja", "dejar", "dejes", "queda", "quedarse",
         "conserva", "conservar", "mantiene",
         "mantener"), 3)
    if repet_1 and iguales_1 and unica_1 and deja_1:
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.difference_update(
            agrupar_8 | {
                "ultima_fila", "palabras",
                "palabras_texto", "veces_cada",
                "cada_categoria", "dimension",
                "filtrar", "filtro_quedarse"})
    elif (posiciones_3(("repetid", "duplicad"))
            and not deja_1
            and sin_negar_7(
                ("cuanto", "cuanta", "vend", "ingres",
                 "factur", "suma", "total"), 5)
            and cerca_9(("por", "cada"),
                        ("sede", "tienda", "centro",
                         "canal", "grupo", "local"), 3)):
        # Dejar una unica ficha negado no enciende
        # su pieza: agrupar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno",
             "duplicado"})

    # Ensenar aparte las filas con datos erroneos:
    # ensenar, mostrar, ver o apartar las filas,
    # lineas o registros que traen datos erroneos,
    # errores o valores invalidos, para revisarlos
    # o sin eliminarlos, es ver filas con errores;
    # eliminarlas afirmado sigue en quitar filas
    # con errores y comprobar la forma en comprobar
    # datos.
    ver_2 = sin_negar_7(
        ("ensen", "muestr", "mostr", "ver", "verlas",
         "verlos", "aparta", "apartar", "separa",
         "separar"), 3)
    filas_3 = sin_negar_7(
        ("fila", "filas", "linea", "lineas", "registro",
         "registros", "renglon", "renglones", "ficha",
         "fichas"), 3)
    errone_1 = sin_negar_7(
        ("errone", "error", "invalid"), 5)
    revisa_1 = (
        sin_negar_7(("revis", "mirar", "mirarlas"), 5)
        or sin_negar_7(("aparte", "separadas",
                        "separados"), 4)
        or cerca_9(("sin",),
                   ("eliminar", "eliminarlas", "borrar",
                    "borrarlas", "quitar", "quitarlas",
                    "descartar", "descartarlas"), 3))
    if ver_2 and filas_3 and errone_1 and revisa_1:
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | {
                "quitar_errores", "comprobar_formato",
                "comprobar", "calidad", "calidad_regla",
                "calidad_aviso", "reglas", "filtrar",
                "dimension"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ver_2
            and sin_negar_7(
                ("elimina", "eliminar", "borra",
                 "borrar", "quita", "quitar", "descarta",
                 "descartar"), 3)
            and errone_1):
        # Ensenarlas negado no enciende su pieza:
        # eliminarlas afirmado manda.
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"ver_errores"})

    # Unir con los datos de la otra por el codigo
    # que comparten: unir, juntar o cruzar una tabla
    # o unos datos con los datos, la tabla o la
    # lista de la otra, usando, por o mediante el
    # codigo, la clave o el campo que comparten,
    # comun o compartido, es unir dos tablas; cuanto
    # se vendio por codigo sigue en agrupar y traer
    # un dato desde la otra tabla en buscar en otra
    # tabla.
    une_1 = sin_negar_7(
        ("une", "unir", "junta", "juntar", "cruza",
         "cruzar", "pega", "pegar"), 3)
    con_datos_1 = cerca_9(
        ("con",),
        ("datos", "tabla", "lista", "ficha",
         "informacion"), 4)
    clave_2 = (
        cerca_9(("usando", "por", "mediante", "con"),
                ("codigo", "clave", "campo",
                 "identificador"), 4)
        and cerca_9(("codigo", "clave", "campo",
                     "identificador"),
                    ("comparten", "comparte",
                     "compartido", "compartida",
                     "comun", "mismo", "misma"), 5))
    if une_1 and con_datos_1 and clave_2:
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.add("clave")
        conceptos.difference_update(
            agrupar_8 | {
                "traer_dato", "buscar_otra",
                "traer_otra", "buscar", "unir_columnas",
                "unir_textos", "juntar_en_celda",
                "dimension", "sin_pareja_llano",
                "pareja"})
    elif (posiciones_3(
            ("une", "unir", "junta", "juntar", "cruza",
             "cruzar"))
            and not une_1
            and sin_negar_7(
                ("cuanto", "cuanta", "vend", "ingres",
                 "factur", "suma", "total"), 5)):
        # Unir con la otra negado no enciende su
        # pieza: agrupar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            {"unir_tablas_llano", "unir"})

    # Coste de fabricar sumando sus piezas: calcular
    # cuanto cuesta o el coste de fabricar, hacer,
    # elaborar o preparar cada producto, mueble o
    # plato sumando, juntando o combinando el coste
    # de sus piezas, partes, componentes,
    # ingredientes o materiales es coste de receta o
    # producto; sumar el coste por sede sigue en
    # agrupar, que comprar para fabricar en
    # necesidades y la columna nueva en la
    # calculadora de Trabajo.
    coste_3 = sin_negar_7(
        ("coste", "costo", "cuesta", "cuestan",
         "escandallo"), 4)
    fabric_1 = sin_negar_7(
        ("fabric", "elabor", "prepar", "cocina",
         "cocinar", "produc"), 6)
    piezas_1 = sin_negar_7(
        ("pieza", "parte", "componente",
         "ingrediente", "material"), 8)
    sumando_2 = sin_negar_7(
        ("sumando", "suma", "sumar", "juntando",
         "juntar", "combinando", "combinar"), 5)
    if coste_3 and fabric_1 and piezas_1\
            and sumando_2:
        conceptos.add("coste_receta")
        conceptos.difference_update(
            agrupar_8 | {
                "calculo_fila", "columna_nueva",
                "operacion_columnas", "necesidades",
                "necesidades_compra", "dimension",
                "componentes_pca", "factorial"})
    elif (posiciones_3(("fabric", "elabor", "prepar"))
            and not (fabric_1 and piezas_1)
            and coste_3
            and sin_negar_7(("suma", "sumar", "total"),
                            4)
            and cerca_9(("por",),
                        ("sede", "tienda", "centro",
                         "almacen", "local", "grupo"),
                        3)):
        # El coste de fabricar negado no enciende su
        # pieza: sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            {"coste_receta"})

    # Preguntas en factores latentes: agrupar,
    # resumir o reducir las preguntas, items o
    # variables de una encuesta o cuestionario en
    # factores latentes, o los factores latentes
    # detras de las preguntas, es analisis
    # factorial; quien colabora con quien sigue en
    # red de relaciones, resumir columnas en
    # componentes en PCA y el factor de Bayes en su
    # pieza.
    factores_1 = [
        i for i in posiciones_3(("factor", "factores"))
        if not negado_6(i, 8)]
    latentes_1 = cerca_9(
        ("factor", "factores"),
        ("latente", "latentes", "oculto", "ocultos",
         "subyacente", "subyacentes"), 3)
    preguntas_1 = sin_negar_7(
        ("pregunta", "item", "encuesta",
         "cuestionario", "variable"), 8)
    if factores_1 and latentes_1 and preguntas_1:
        conceptos.add("factorial")
        conceptos.difference_update(
            agrupar_8 | {
                "red_relaciones", "relacion",
                "componentes_pca", "factor_bayes",
                "dimension"})
    elif (posiciones_3(("factor", "factores"))
            and not factores_1
            and sin_negar_7(
                ("colabora", "colaboran", "relaciones",
                 "red", "nodo", "nodos"), 5)):
        # El factorial negado no enciende su pieza:
        # la red afirmada manda.
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"factorial"})

    # Mediciones que se repiten dentro de cada
    # grupo: comparar o medir el efecto de algo
    # teniendo en cuenta que las mediciones,
    # observaciones o medidas se repiten, son
    # repetidas o se toman varias veces dentro de
    # cada fabrica, centro, persona, aula o grupo es
    # comparar grupos dentro de grupos (mixtos);
    # explicar una columna con otras sigue en
    # regresion y comparar grupos teniendo en
    # cuenta otra columna en ANCOVA.
    efecto_3 = sin_negar_7(
        ("efecto", "compara", "comparar",
         "diferencia", "influye", "afecta"), 5)
    mediciones_2 = sin_negar_7(
        ("medicion", "observacion", "medida"), 9)
    repiten_2 = [
        i for i in posiciones_3(
            ("repiten", "repite", "repetid", "varias",
             "multiples"))
        if not negado_6(i, 9)]
    dentro_1 = (
        cerca_9(("dentro",), ("cada",), 3)
        or cerca_9(("dentro",),
                   ("fabrica", "centro", "persona",
                    "aula", "grupo", "hospital",
                    "escuela", "tienda", "sede",
                    "paciente", "alumno"), 4))
    grupo_7 = sin_negar_7(
        ("fabrica", "centro", "persona", "aula",
         "grupo", "hospital", "escuela", "paciente",
         "alumno", "sede", "tienda"), 9)
    if (efecto_3 and mediciones_2 and repiten_2
            and dentro_1 and grupo_7):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            agrupar_8 | {
                "explicar", "ajustar_ancova",
                "comparar", "diferencia",
                "dos_grupos_distinto", "moderacion",
                "mediacion", "relacion", "dimension",
                "segun_sin_grupo"})
    elif (posiciones_3(
            ("repiten", "repite", "repetid"))
            and not repiten_2
            and sin_negar_7(
                ("explica", "explicar", "ventas",
                 "columna", "columnas"), 5)):
        # Lo repetido dentro negado no enciende su
        # pieza: explicar con otras afirmado manda.
        conceptos.add("explicar")
        conceptos.difference_update(
            {"grupos_dentro"})

    # -- la estructura manda sobre la
    # palabra suelta (fichas repetidas identicas en
    # todos sus campos conservando solo una copia es
    # quitar repetidos y no seleccionar columnas,
    # nombres casi identicos con pequenas diferencias
    # para comprobar si son la misma empresa es buscar
    # parecidos y no quitar repetidos, conservar solo
    # los dos primeros caracteres de un codigo en una
    # columna aparte es parte del texto y no
    # seleccionar columnas, comparar los equipos
    # considerando juntas varias medidas es comparar
    # varias medidas a la vez y no correlacion, y el
    # acumulado y su media movil sin pronosticar es
    # acumulado y media movil y no quitar filas
    # incompletas). --

    # Repetidas identicas en todos sus campos: repetidas
    # o duplicadas identicas o iguales en todos sus
    # campos o datos, conservando, dejando o quedandose
    # con solo una copia, ficha, fila o registro de cada
    # una, es quitar repetidos; conservar solo unas
    # columnas con titulos claros sigue en seleccionar y
    # renombrar columnas, la fila mas reciente de cada
    # grupo en ultima fila y contar palabras que se
    # repiten en su pieza.
    repet_2 = sin_negar_7(
        ("repetid", "duplicad"), 5)
    ident_2 = cerca_9(
        ("todos", "todas", "campo", "campos", "dato",
         "datos", "ficha", "fichas", "fila", "filas",
         "registro", "registros"),
        ("identic", "iguales", "igual", "mismos",
         "mismas"), 5)
    casi_1 = [
        i for i in sin_negar_7(("casi",), 6)
        if any(abs(i - j) <= 2
               for j in posiciones_3(
                   ("identic", "igual", "iguales")))]
    # Ninguna de las cinco estructuras es la
    # calculadora de Trabajo: sus conceptos de paso no
    # se quedan con la frase afirmada ni con la vecina.
    calculadora_1 = {
        "calculo_fila", "columna_nueva",
        "operacion_columnas", "ratio", "ratio_unidad",
        "rendimiento_unidad", "division_unidad",
        "precio_cantidad", "multiplicar",
        "margen_diferencia", "margen_queda",
        "margen_resta"}
    deja_una_1 = [
        i for i in sin_negar_7(
            ("conserva", "conservar", "deja", "dejar",
             "dejes", "queda", "quedarse", "quedate",
             "mantiene", "mantener", "guarda",
             "guardar"), 3)
        if any(0 < j - i <= 5
               for j in posiciones_3(
                   ("copia", "copias", "ficha", "fichas",
                    "fila", "filas", "registro",
                    "registros", "ejemplar",
                    "ejemplares")))
        and any(tokens[j] in ("solo", "sola", "solamente",
                              "unicamente", "una", "un",
                              "unica", "unico")
                for j in range(i, min(len(tokens),
                                      i + 6)))]
    sel_1 = (
        sin_negar_7(
            ("selecciona", "seleccionar", "elige",
             "elegir", "escoge", "escoger", "renombra",
             "renombrar"), 3)
        or (cerca_9(("conserva", "conservar", "deja",
                     "dejar", "queda", "quedarse"),
                    ("solo", "solamente", "unicamente"),
                    3)
            and sin_negar_7(
                ("columnas", "titulos", "titulo"), 6)))
    if repet_2 and ident_2 and deja_una_1\
            and not casi_1:
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.difference_update(
            agrupar_8 | calculadora_1 | {
                "elegir_columnas", "renombrar_columna",
                "columna", "traer", "ultima_fila",
                "ultima_ficha", "palabras",
                "palabras_texto", "veces_cada",
                "cada_categoria", "dimension",
                "filtrar", "filtro_quedarse",
                "parecido", "casi_igual",
                "parecidos_entre_listas"})
    elif (posiciones_3(
            ("conserva", "conservar", "deja", "dejar",
             "queda", "quedarse"))
            and not deja_una_1 and sel_1):
        # Dejar una copia negado no enciende su pieza:
        # conservar solo unas columnas afirmado manda.
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            calculadora_1 | {
                "repetidas_fila", "repetidos_deja_uno",
                "duplicado", "repetido"})

    # Nombres casi identicos con pequenas diferencias:
    # localizar, buscar, detectar o comprobar nombres
    # de empresa, cliente, proveedor o persona casi
    # identicos o casi iguales, escritos con pequenas o
    # leves diferencias o variantes de grafia, para ver
    # si son la misma empresa, persona o entidad, es
    # buscar parecidos; las fichas repetidas identicas
    # en todos sus campos dejando una sola copia siguen
    # en quitar repetidos y segmentar clientes parecidos
    # por sus habitos en segmentar.
    localiza_3 = sin_negar_7(
        ("localiza", "localizar", "busca", "buscar",
         "encuentra", "encontrar", "detecta", "detectar",
         "comprobar", "comprueba", "revisa", "revisar",
         "identifica", "identificar"), 4)
    nombres_1 = sin_negar_7(
        ("nombre", "nombres", "empresa", "empresas",
         "cliente", "clientes", "proveedor",
         "proveedores", "persona", "personas",
         "entidad", "entidades", "denominacion"), 6)
    parecidos_1 = (
        cerca_9(("casi",),
                ("identic", "igual", "iguales", "mismo",
                 "misma"), 3)
        or sin_negar_7(
            ("parecid", "similar", "semejant"), 5))
    diferencias_1 = (
        cerca_9(("pequena", "pequenas", "pequeno",
                 "pequenos", "leve", "leves", "ligera",
                 "ligeras", "minima", "minimas"),
                ("diferencia", "diferencias", "variacion",
                 "variaciones", "cambio", "cambios"), 3)
        or cerca_9(("escrito", "escritos", "escrita",
                    "escritas", "escribe", "escriben"),
                   ("distinto", "distinta", "distintos",
                    "distintas", "diferente",
                    "diferentes"), 4)
        or sin_negar_7(
            ("variante", "variantes", "grafia",
             "grafias", "ortografia"), 5))
    misma_3 = (
        cerca_9(("misma", "mismo"),
                ("empresa", "persona", "cliente",
                 "proveedor", "entidad", "socio",
                 "socia"), 3)
        or cerca_9(("son", "sea", "sean", "es"),
                   ("misma", "mismo"), 3))
    if (localiza_3 and nombres_1 and parecidos_1
            and diferencias_1 and misma_3):
        conceptos.add("parecido")
        conceptos.add("casi_igual")
        conceptos.add("parecidos_entre_listas")
        conceptos.add("nombre")
        conceptos.add("buscar")
        conceptos.difference_update(
            agrupar_8 | calculadora_1 | {
                "repetidas_fila", "repetidos_deja_uno",
                "duplicado", "repetido", "diferencia",
                "comparar", "comprobar", "mismo",
                "segmentar", "segmentar_variante",
                "parecido_entre", "traer_dato",
                "buscar_otra", "traer_otra",
                "dimension"})
    elif (posiciones_3(
            ("localiza", "localizar", "busca", "buscar",
             "detecta", "detectar"))
            and not localiza_3
            and repet_2 and ident_2 and deja_una_1):
        # Localizar parecidos negado no enciende su
        # pieza: quitar las repetidas identicas afirmado
        # manda.
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.add("duplicado")
        conceptos.difference_update(
            calculadora_1 | {
                "parecido", "casi_igual",
                "parecidos_entre_listas",
                "elegir_columnas", "renombrar_columna",
                "columna"})

    # Primeros caracteres en una columna aparte:
    # conservar, quedarse, extraer o sacar solo los
    # primeros o ultimos caracteres, letras o digitos
    # de un codigo, texto o columna, en una columna
    # aparte o nueva, es quedarse con una parte del
    # texto; conservar solo unas columnas con titulos
    # claros sigue en seleccionar y renombrar columnas,
    # quedarse con las primeras filas en su pieza y
    # sacar el ano de la fecha en sacar parte de la
    # fecha.
    caracteres_1 = posiciones_3(
        ("caracter", "caracteres", "letra", "letras",
         "digito", "digitos", "cifra", "cifras"))
    posicion_1 = cerca_9(
        ("primer", "primera", "primeros", "primeras",
         "ultimo", "ultima", "ultimos", "ultimas",
         "inicial", "iniciales", "final", "finales",
         "dos", "tres", "cuatro", "cinco", "seis",
         "siete", "ocho", "nueve", "diez"),
        ("caracter", "caracteres", "letra", "letras",
         "digito", "digitos", "cifra", "cifras"), 3)
    queda_parte_1 = [
        i for i in sin_negar_7(
            ("conserva", "conservar", "queda",
             "quedarse", "quedate", "deja", "dejar",
             "extrae", "extraer", "saca", "sacar",
             "toma", "tomar", "recorta", "recortar",
             "separa", "separar"), 3)
        if any(0 < j - i <= 8 for j in caracteres_1)]
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {
                "calculadora_1",
                "sel_1",
                "caracteres_1",
                "posicion_1",
                "queda_parte_1",
            }
        }
    )
