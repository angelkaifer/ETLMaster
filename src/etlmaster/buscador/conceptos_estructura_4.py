"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_4"]


def aplicar_estructura_4(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    sin_negar_7 = contexto.get("sin_negar_7")
    cerca_9 = contexto.get("cerca_9")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_3 = contexto.get("calculadora_3")
    posiciones_3 = contexto.get("posiciones_3")
    calculadora_2 = contexto.get("calculadora_2")
    negado_6 = contexto.get("negado_6")
    # Historico de cambios de cada uno: reconstruir,
    # rehacer o seguir como ha cambiado, como ha ido
    # cambiando o la evolucion de un valor de cada
    # trabajador, empleado, cliente o persona con
    # los registros, nominas o fotos de cada mes,
    # periodo o fecha, es reconstruir el historico
    # de cambios; el total por grupo sigue en
    # agrupar, el valor vigente en una fecha en su
    # pieza y la mas reciente de cada uno en ultima
    # fila de cada grupo.
    reconstruye_1 = sin_negar_7(
        ("reconstru", "rehac", "sigue", "seguir",
         "siguiendo"), 4)
    cambio_3 = (
        cerca_9(("como",),
                ("cambiado", "cambia", "cambio",
                 "cambios", "evolucionado"), 4)
        or cerca_9(("ha", "han", "ido"),
                   ("cambiando", "cambiado",
                    "variando", "evolucionando"), 3)
        or sin_negar_7(
            ("cambiado", "cambios", "cambio",
             "evolucion", "historico"), 9))
    cada_uno_1 = (
        cerca_9(("cada",),
                ("trabajador", "empleado", "cliente",
                 "persona", "socio", "proveedor",
                 "alumno", "paciente", "cuenta",
                 "producto", "articulo"), 3)
        or sin_negar_7(
            ("trabajador", "empleado", "cliente"), 9))
    periodo_1 = sin_negar_7(
        ("mes", "meses", "mensual", "periodo",
         "nomina", "nominas", "fecha", "ano",
         "trimestre", "semana"), 9)
    if (reconstruye_1 and cambio_3 and cada_uno_1
            and periodo_1):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            agrupar_8 | calculadora_3 | {
                "ultima_fila", "ultima_ficha",
                "vigente", "valor_vigente_llano",
                "prever", "futuro", "futuro_temporal",
                "tendencia", "convertir", "dimension",
                "cada", "total_clasico"})
    elif (posiciones_3(
            ("reconstru", "historico", "evolucion"))
            and not sin_negar_7(
                ("reconstru", "historico",
                 "evolucion"), 4)
            and sin_negar_7(("vigente",), 6)):
        # El historico negado no enciende su pieza:
        # traer el valor vigente afirmado manda.
        conceptos.add("vigente")
        conceptos.add("valor_vigente_llano")
        conceptos.difference_update(
            calculadora_3 | {
                "historico_cambios", "ultima_fila",
                "ultima_ficha"})
    elif (posiciones_3(
            ("reconstru", "historico", "evolucion"))
            and not sin_negar_7(
                ("reconstru", "historico",
                 "evolucion"), 4)
            and cerca_9(
                ("ultima", "ultimo", "reciente",
                 "recientes"),
                ("fila", "ficha", "registro",
                 "linea", "nomina"), 3)
            and sin_negar_7(
                ("cada", "grupo", "grupos"), 8)):
        # El historico negado no enciende su pieza:
        # quedarse con la mas reciente de cada uno
        # afirmado manda.
        conceptos.add("ultima_fila")
        conceptos.add("ultima_ficha")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            calculadora_3 | {"historico_cambios"})
    elif (posiciones_3(
            ("reconstru", "historico", "evolucion"))
            and not sin_negar_7(
                ("reconstru", "historico",
                 "evolucion"), 4)
            and sin_negar_7(
                ("suma", "suman", "sumar", "total",
                 "cuanto", "cuanta"), 5)
            and sin_negar_7(
                ("cada", "por", "grupo", "grupos"), 8)):
        # El historico negado no enciende su pieza:
        # sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_3 | {"historico_cambios"})

    # Estabilidad de un proceso: vigilar, supervisar,
    # comprobar o revisar si una maquina, llenadora,
    # proceso o linea se mantiene bajo control,
    # estable o dentro de sus limites, o se va
    # desviando, descontrolando o saliendo de
    # control con el tiempo, es comprobar la
    # estabilidad de un proceso; cuanto se tarda
    # hasta la averia sigue en supervivencia y los
    # valores fuera de lo normal en resumir una
    # columna.
    vigila_1 = sin_negar_7(
        ("vigil", "supervis", "comprob", "comprueb",
         "revis", "sigue", "seguir", "siguiendo"), 3)
    proceso_3 = sin_negar_7(
        ("llenadora", "maquina", "proceso", "linea",
         "produccion", "equipo", "horno", "prensa",
         "envasadora", "fabricacion"), 9)
    control_1 = (
        cerca_9(("bajo", "fuera", "dentro"),
                ("control",), 3)
        or sin_negar_7(
            ("estable", "estabilidad", "desviand",
             "desvia", "desviacion", "descontrol",
             "limites", "limite"), 9))
    if vigila_1 and proceso_3 and control_1:
        conceptos.add("control")
        conceptos.difference_update(
            agrupar_8 | calculadora_3 | {
                "supervivencia", "tiempo_hasta_suceso",
                "tarda_irse", "tarda", "atipico",
                "fuera_normal", "prever", "futuro",
                "futuro_temporal", "tendencia",
                "dimension"})
    elif (posiciones_3(("vigil", "supervis"))
            and not sin_negar_7(
                ("vigil", "supervis"), 3)
            and (sin_negar_7(
                ("tarda", "tardara", "tardar"), 6)
                 or cerca_9(
                     ("tiempo",),
                     ("hasta", "averia", "fallo"), 3))):
        # Vigilar el control negado no enciende su
        # pieza: cuanto se tarda hasta el suceso
        # afirmado manda.
        conceptos.add("supervivencia")
        conceptos.add("tiempo_hasta_suceso")
        conceptos.difference_update(
            calculadora_3 | {"control", "atipico"})

    # -- la estructura manda sobre la
    # palabra suelta (echar fuera las lineas cuyo
    # sueldo trae letras y no se lee como cantidad es
    # quitar filas con errores, ensenar en un listado
    # aparte las entregas cuyos kilos no cuadran sin
    # eliminarlas es ver filas con errores, si el
    # curso eleva las ventas por medio de la seguridad
    # es mediacion y no agrupar, el servicio que cada
    # socio contrato mas recientemente es agrupar con
    # la medida clasica ultimo en Trabajo, y anadir en
    # cada linea las horas de manana y de tarde en una
    # columna es la calculadora de Trabajo y no valor
    # fijo). --

    calculadora_4 = calculadora_2

    # Filas que no se leen, ensenadas o echadas fuera:
    # ensenar en un listado aparte las entregas,
    # pedidos, filas o registros cuyos valores no
    # cuadran o no se leen, para mirarlos sin
    # eliminarlos, es ver filas con errores; echar
    # fuera, eliminar o descartar las lineas cuyo
    # campo trae letras y no se lee como cantidad,
    # numero o fecha, es quitar filas con errores.
    # Pasar lo escrito como palabras a numero sigue
    # en cambiar el tipo, quitar las vacias o
    # incompletas en sus piezas y unir dos tablas en
    # la suya.
    ensena_3 = sin_negar_7(
        ("ensen", "muestr", "mostr", "aparta",
         "apartar", "separa", "separar", "verlas",
         "verlos", "verla", "verlo"), 2)
    echa_1 = sin_negar_7(
        ("fuera", "elimina", "eliminar", "descarta",
         "descartar", "tira", "tirar", "quita",
         "quitar", "borra", "borrar", "retira",
         "retirar"), 3)
    objeto_7 = sin_negar_7(
        ("fila", "filas", "linea", "lineas",
         "registro", "registros", "ficha", "fichas",
         "renglon", "renglones", "entrega",
         "entregas", "pedido", "pedidos", "factura",
         "facturas", "albaran", "albaranes", "envio",
         "envios", "recibo", "recibos", "formulario",
         "formularios", "inscripcion",
         "inscripciones"), 3)
    no_lee_1 = (
        cerca_9(("trae", "traen", "viene", "vienen",
                 "escrito", "escrita", "escritos",
                 "escritas"),
                ("letras", "texto", "palabras"), 4)
        or cerca_9(("no",),
                   ("lee", "leen", "leerse", "leer",
                    "interpreta", "interpretar",
                    "interpretarse", "entiende",
                    "entender", "entenderse"), 4)
        or sin_negar_7(
            ("ilegible", "ilegibles", "imposible",
             "imposibles", "invalid", "errone"), 9))
    no_cuadra_2 = (
        cerca_9(("no",),
                ("cuadra", "cuadran", "encaja",
                 "encajan", "concuerda", "concuerdan",
                 "coincide", "coinciden", "cierra",
                 "cierran"), 3)
        or sin_negar_7(
            ("descuadrad", "imposible", "imposibles",
             "invalid", "errone", "error", "errores"),
            9))
    aparte_3 = (
        sin_negar_7(
            ("aparte", "apartadas", "apartados",
             "separadas", "separados", "listado",
             "lista", "revis", "inspeccion", "mirar",
             "mirarlas", "mirarlos", "conservand",
             "conservarlas", "manteniend"), 4)
        or cerca_9(("sin",),
                   ("borrar", "borrarlas", "eliminar",
                    "eliminarlas", "quitar",
                    "quitarlas", "descartar",
                    "descartarlas", "echar"), 2))
    if (ensena_3 and objeto_7
            and (no_cuadra_2 or no_lee_1) and aparte_3):
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_4 | {
                "quitar_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "conciliar", "conciliar_dos",
                "unir", "unir_tablas_llano", "clave",
                "otra_tabla", "traer_dato", "filtrar",
                "primeras_filas", "dimension",
                "convertir", "texto_tipo", "a_numero",
                "como_texto"})
    elif (echa_1 and objeto_7
            and (no_lee_1 or no_cuadra_2)):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_4 | {
                "ver_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "conciliar", "conciliar_dos",
                "unir", "unir_tablas_llano", "clave",
                "filtrar", "primeras_filas", "dimension",
                "convertir", "texto_tipo", "a_numero",
                "como_texto", "filas_en_blanco", "filas_incompletas"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ensena_3
            and sin_negar_7(
                ("une", "unir", "junta", "juntar",
                 "cruza", "cruzar", "concilia",
                 "conciliar", "cuadra", "cuadrar"), 3)
            and sin_negar_7(
                ("tabla", "tablas", "lista", "listas",
                 "fichero", "archivo", "producto",
                 "productos", "cliente", "clientes"), 6)):
        # Ensenarlas aparte negado no enciende su
        # pieza: unir o conciliar afirmado manda.
        conceptos.add("unir")
        conceptos.add("unir_tablas_llano")
        conceptos.add("conciliar_dos")
        conceptos.difference_update(
            calculadora_4 | {
                "ver_errores", "quitar_errores"})
    elif (posiciones_3(
            ("fuera", "elimina", "eliminar",
             "descarta", "descartar", "tira", "tirar"))
            and not echa_1
            and sin_negar_7(
                ("pasa", "pasar", "pasalos", "convierte",
                 "convertir"), 3)
            and sin_negar_7(
                ("numero", "numerico", "fecha"), 6)):
        # Echarlas fuera negado no enciende su pieza:
        # pasarlas a numero afirmado manda.
        conceptos.add("convertir")
        conceptos.add("texto_tipo")
        conceptos.difference_update(
            calculadora_4 | {
                "quitar_errores", "ver_errores"})

    # Efecto por medio de un puente: si una cosa
    # eleva, aumenta, mejora, reduce o influye en un
    # resultado por medio de, a traves de o mediante
    # una tercera que hace de puente, es mediacion;
    # cuanto suman las ventas por curso sigue en
    # agrupar, si el efecto depende de la estacion
    # en moderacion y la relacion entre dos columnas
    # en correlacion.
    puente_1 = (
        (cerca_9(("por",), ("medio",), 2)
         or cerca_9(("a",), ("traves",), 2)
         or bool(posiciones_3(("mediante",))))
        and bool(sin_negar_7(
            ("medio", "traves", "mediante"), 10)))
    verbo_efecto_1 = sin_negar_7(
        ("eleva", "elevan", "aumenta", "aumentan",
         "mejora", "mejoran", "reduce", "reducen",
         "influye", "influyen", "afecta", "afectan",
         "sube", "suben", "baja", "bajan", "empeora",
         "impulsa", "favorece", "incrementa",
         "disminuye"), 8)
    efecto_puente_1 = (
        cerca_9(("efecto", "impacto"),
                ("medio", "traves", "mediante"), 7)
        and sin_negar_7(("efecto", "impacto"), 4))
    if puente_1 and (verbo_efecto_1
                     or efecto_puente_1):
        conceptos.add("mediacion")
        conceptos.difference_update(
            agrupar_8 | calculadora_4 | {
                "moderacion", "relacion", "explicar",
                "calculo", "calculo_grupo",
                "valor_central_grupo", "dimension",
                "comparar", "diferencia",
                "dos_grupos_distinto", "total_clasico",
                "conversion", "senal_ab",
                "ver_errores", "quitar_errores"})
    elif (puente_1 and not verbo_efecto_1
            and sin_negar_7(
                ("suma", "suman", "sumar", "total",
                 "cuanto", "cuanta", "cuantos"), 5)
            and sin_negar_7(
                ("por", "cada", "grupo", "grupos"), 8)):
        # El efecto por medio de negado no enciende su
        # pieza: sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_4 | {
                "mediacion", "calculo_grupo",
                "valor_central_grupo", "calculo"})
    elif (puente_1 and not verbo_efecto_1
            and sin_negar_7(("depende", "dependen"), 5)
            and sin_negar_7(("efecto",), 5)):
        # El efecto por medio de negado no enciende su
        # pieza: si depende de otra afirmado manda.
        conceptos.add("moderacion")
        conceptos.difference_update(
            calculadora_4 | {"mediacion"})

    # El servicio contratado mas recientemente: para
    # cada socio, cliente o comprador, indicar cual
    # fue el servicio, plan, tarifa, producto o valor
    # contratado, comprado o adquirido mas
    # recientemente, el ultimo o el primero, es
    # agrupar con la medida clasica primero/ultimo en
    # Trabajo; quedarse con la ficha mas reciente de
    # cada uno sigue en ultima fila de cada grupo y
    # el cuartil segun el canal en agrupar con
    # calculo de R.
    cada_3 = (
        cerca_9(("para", "por", "en"), ("cada",), 3)
        or sin_negar_7(("cada",), 6))
    indica_2 = sin_negar_7(
        ("indica", "indicar", "dime", "di", "cual",
         "que", "muestra", "ensena", "senala"), 7)
    valor_2 = sin_negar_7(
        ("servicio", "servicios", "plan", "planes",
         "tarifa", "tarifas", "suscripcion",
         "suscripciones", "curso", "cursos",
         "articulo", "articulos", "producto",
         "productos", "compra", "compras", "valor",
         "valores", "pedido", "pedidos", "precio",
         "importe", "fecha", "proveedor",
         "proveedores", "marca", "marcas"), 7)
    contrato_1 = sin_negar_7(
        ("contrat", "compr", "adquir", "elig",
         "escog", "registr"), 7)
    reciente_3 = (
        cerca_9(("mas",),
                ("recientemente", "reciente"), 3)
        or sin_negar_7(
            ("recientemente", "ultimo", "ultima",
             "primero", "primera", "reciente"), 7))
    fila_entera_3 = (
        sin_negar_7(
            ("fila", "filas", "ficha", "fichas",
             "linea", "lineas", "registro",
             "registros", "renglon", "renglones"), 6)
        and sin_negar_7(
            ("queda", "quedarse", "quedate", "conserva",
             "conservar", "deja", "dejar"), 5))
    if (cada_3 and indica_2
            and (valor_2 or contrato_1)
            and reciente_3 and not fila_entera_3):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("extremo_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("por_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_4 | {
                "ultima_fila", "ultima_ficha",
                "primeras_filas", "calculo_grupo",
                "valor_central_grupo", "calculo",
                "dimension", "filtrar",
                "filtro_quedarse", "mediacion",
                "moderacion"})
    elif (posiciones_3(
            ("indica", "indicar", "recientemente"))
            and not (indica_2 and reciente_3
                     and (valor_2 or contrato_1))
            and fila_entera_3):
        # Indicar el ultimo negado no enciende su
        # pieza: quedarse con la fila afirmado manda.
        conceptos.add("ultima_fila")
        conceptos.add("ultima_ficha")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            calculadora_4 | {
                "primero_ultimo_grupo", "extremo_grupo"})
    elif (posiciones_3(
            ("indica", "indicar", "recientemente"))
            and not indica_2
            and sin_negar_7(
                ("suma", "suman", "sumar", "total",
                 "cuanto", "cuanta"), 5)
            and sin_negar_7(("cada", "por"), 8)):
        # Indicar el ultimo negado no enciende su
        # pieza: sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_4 | {
                "primero_ultimo_grupo", "extremo_grupo",
                "calculo_grupo", "valor_central_grupo",
                "calculo"})

    # Sumar dos medidas en cada linea: anadir, sumar
    # o juntar en cada linea o fila dos cantidades de
    # la misma fila (las horas de manana y de tarde,
    # el importe y el descuento) en una columna, es
    # la calculadora de Trabajo; anadir una columna
    # con valor fijo o el mismo valor para todas
    # sigue en valor fijo, duplicar cada valor en su
    # misma columna en modificar el valor y cuanto
    # suman las horas de cada trabajador en agrupar.
    anade_1 = sin_negar_7(
        ("anad", "suma", "sumar", "sumando", "junta",
         "juntar", "agrega", "agregar"), 3)
    cada_linea_1 = (
        cerca_9(("cada",),
                ("linea", "fila", "registro",
                 "renglon"), 3)
        or cerca_9(("linea", "fila"), ("linea", "fila"),
                   3))
    medida_5 = sin_negar_7(
        ("hora", "horas", "importe", "importes",
         "cantidad", "cantidades", "unidad",
         "unidades", "kilo", "kilos", "precio",
         "precios", "coste", "costes", "venta",
         "ventas", "minuto", "minutos", "dia",
         "dias", "punto", "puntos", "euro", "euros",
         "descuento", "descuentos", "cuota",
         "cuotas"), 9)
    columna_7 = sin_negar_7(("columna", "columnas"), 6)
    columna_nueva_1 = cerca_9(
        ("columna",), ("nueva", "nuevo"), 3)
    fijo_1 = sin_negar_7(
        ("fijo", "fija", "fijos", "fijas"), 6)
    if (anade_1 and medida_5 and columna_7
            and "y" in tokens
            and (cada_linea_1 or columna_nueva_1)
            and not fijo_1):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.add("operacion_columnas")
        conceptos.difference_update(
            agrupar_8 | {
                "valor_fijo", "unir_textos",
                "unir_columnas", "operar_valores",
                "dimension", "cada", "total_clasico",
                "mediacion", "moderacion"})
    elif fijo_1 and columna_7:
        # Sumar en cada linea negado no enciende la
        # calculadora: la columna con valor fijo
        # afirmada manda.
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            calculadora_4 | {
                "operar_valores", "unir_textos",
                "unir_columnas"})

    # -- la estructura manda sobre la
    # palabra suelta (mostrar aparte sin borrarlas las
    # lecturas que no cuadran es ver filas con errores
    # y no consumo entre lecturas, traer un dato por su
    # referencia en una tarifa es buscar en otra tabla
    # y no generar combinaciones esperadas, escribir
    # una etiqueta cuando se cumple una condicion y
    # otra en el resto es columna segun condicion y no
    # comprobar calidad, comparar lo esperado con lo
    # vendido de verdad es comparar esperado y real y
    # no agrupar, explicar una columna a partir de
    # otras dos es regresion y no resumir una columna,
    # predecir con reglas de si o no es arbol de
    # decision y no comprobar calidad, pronosticar con
    # ARIMA nombrado es la pieza ARIMA y no agrupar,
    # comparar la media de dos colectivos frente a
    # frente es comparar grupos y no resumir una
    # columna, comparar la media contra la referencia
    # de la etiqueta es comparar contra una referencia
    # y no comparar grupos, eliminar repetidas sin
    # quitar vacias y pasar meses a columnas sin pasar
    # columnas a filas mandan lo afirmado en ambos
    # ordenes sin nombrar lo negado, y que porcentaje
    # de una medida es otra en cada articulo es la
    # calculadora de Trabajo y no agrupar con calculo).
    # --

    calculadora_5 = calculadora_2

    def sin_sin_1(raices, ventana=3):
        # Como sin_negar41 pero sin contar el «no» de
        # «si o no» como negacion de lo que sigue.
        return [i for i in posiciones_3(raices)
                if not any(
                    t in ("sin", "ni", "nunca",
                          "tampoco", "jamas")
                    for t in tokens[
                        max(0, i - ventana):i])]

    # Lecturas que no cuadran, ensenadas aparte:
    # mostrar, ensenar o apartar aparte, sin borrarlas
    # ni eliminarlas, las lecturas, mediciones, filas o
    # registros que no cuadran o no encajan, para
    # revisarlos o inspeccionarlos, es ver filas con
    # errores; calcular el consumo entre lecturas
    # afirmado sigue en su pieza y eliminarlas en
    # quitar filas con errores.
    ensena_4 = sin_negar_7(
        ("ensen", "muestr", "mostr", "aparta",
         "apartar", "separa", "separar", "verlas",
         "verlos", "verla", "verlo"), 3)
    objeto_8 = sin_negar_7(
        ("lectura", "lecturas", "medicion",
         "mediciones", "contador", "contadores",
         "fila", "filas", "linea", "lineas",
         "registro", "registros", "ficha", "fichas",
         "renglon", "renglones", "entrega",
         "entregas", "pedido", "pedidos", "factura",
         "facturas"), 2)
    no_cuadra_3 = (
        cerca_9(("no",),
                ("cuadra", "cuadran", "encaja",
                 "encajan", "concuerda", "concuerdan",
                 "coincide", "coinciden", "cierra",
                 "cierran"), 3)
        or sin_negar_7(
            ("descuadrad", "imposible", "imposibles",
             "invalid", "errone", "error", "errores"),
            9))
    aparte_4 = (
        sin_negar_7(
            ("aparte", "apartadas", "apartados",
             "separadas", "separados", "listado",
             "lista", "revis", "inspeccion", "mirar",
             "mirarlas", "mirarlos", "conservand",
             "conservarlas", "manteniend"), 6)
        or cerca_9(("sin",),
                   ("borrar", "borrarlas", "eliminar",
                    "eliminarlas", "quitar",
                    "quitarlas", "descartar",
                    "descartarlas", "echar"), 2))
    consumo_1 = sin_negar_7(("consumo",), 6)
    if ensena_4 and objeto_8 and no_cuadra_3\
            and aparte_4:
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "consumo", "quitar_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "reglas", "conciliar", "conciliar_dos",
                "unir", "unir_tablas_llano", "clave",
                "otra_tabla", "traer_dato", "filtrar",
                "primeras_filas", "dimension"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ensena_4 and consumo_1
            and sin_negar_7(
                ("lectura", "lecturas", "contador",
                 "contadores"), 6)):
        # Ensenarlas aparte negado no enciende su
        # pieza: calcular el consumo entre lecturas
        # afirmado manda.
        conceptos.add("consumo")
        conceptos.difference_update(
            calculadora_5 | {
                "ver_errores", "quitar_errores"})
    elif (posiciones_3(("ensen", "muestr", "mostr"))
            and not ensena_4
            and sin_negar_7(
                ("elimina", "eliminar", "descarta",
                 "descartar", "quita", "quitar",
                 "borra", "borrar"), 3)
            and objeto_8 and no_cuadra_3):
        # Ensenarlas aparte negado no enciende su
        # pieza: eliminarlas afirmado manda.
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            calculadora_5 | {
                "ver_errores", "consumo"})

    # Traer un dato por su referencia: traer, buscar,
    # consultar o recoger un dato buscandolo por su
    # referencia, codigo o clave en una tarifa,
    # catalogo, lista o tabla, es buscar en otra tabla;
    # generar todas las combinaciones esperadas
    # afirmado sigue en su pieza y unir dos tablas por
    # la clave que comparten en unir dos tablas.
    trae_2 = sin_negar_7(
        ("trae", "traer", "traeme", "busca", "buscar",
         "buscandolo", "buscandola", "consulta",
         "consultar", "recoge", "recoger", "consigue",
         "conseguir", "saca", "sacar"), 3)
    clave_3 = (
        cerca_9(("por", "con", "segun"),
                ("referencia", "referencias", "codigo",
                 "codigos", "clave", "claves",
                 "identificador"), 3)
        and bool(sin_negar_7(
            ("referencia", "referencias", "codigo",
             "codigos", "clave", "claves",
             "identificador"), 6)))
    fuente_2 = sin_negar_7(
        ("tarifa", "tarifas", "catalogo", "catalogos",
         "lista", "listas", "tabla", "tablas", "hoja",
         "hojas", "fichero", "archivo", "maestra",
         "maestro", "general"), 6)
    dato_1 = sin_negar_7(
        ("precio", "precios", "coste", "costes",
         "nombre", "nombres", "descripcion",
         "proveedor", "proveedores", "importe",
         "importes", "dato", "datos", "valor",
         "valores", "tarifa", "tarifas"), 9)
    genera_1 = sin_negar_7(
        ("genera", "generar", "crea", "crear"), 3)
    esperadas_1 = sin_negar_7(
        ("combinacion", "combinaciones", "esperada",
         "esperadas", "esperado", "esperados"), 6)
    if trae_2 and clave_3 and fuente_2 and dato_1:
        conceptos.add("traer_dato")
        conceptos.add("traer_otra")
        conceptos.add("buscar_otra")
        conceptos.add("otra_tabla")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "generar_esperadas", "unir",
                "unir_tablas_llano", "conciliar",
                "conciliar_dos", "parecido",
                "casi_igual", "no_coincide",
                "dimension", "cada"})
    elif (posiciones_3(
            ("trae", "traer", "busca", "buscar",
             "consulta", "consultar"))
            and not trae_2
            and genera_1 and esperadas_1):
        # Traer el dato negado no enciende su pieza:
        # generar las combinaciones esperadas
        # afirmado manda.
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            calculadora_5 | {
                "traer_dato", "traer_otra",
                "buscar_otra", "otra_tabla"})

    # Etiqueta segun condicion: escribir, poner,
    # marcar o etiquetar un valor cuando o si se cumple
    # una condicion y otro valor en el resto, en los
    # demas casos o en caso contrario, es columna
    # segun condicion; aplicar mis reglas de calidad
    # afirmado sigue en comprobar calidad y predecir
    # con reglas de si o no en arbol de decision.
    escribe_1 = sin_negar_7(
        ("escribe", "escribir", "escribeme", "pon",
         "poner", "ponme", "marca", "marcar",
         "etiqueta", "etiquetar", "rotula",
         "rotular"), 3)
    condicion_4 = (
        cerca_9(("cuando", "si"),
                ("sea", "es", "supere", "supera",
                 "pase", "pasa", "menor", "mayor",
                 "menos", "mas", "falta", "faltan",
                 "llega", "llegue", "tiene", "tenga"),
                6)
        or sin_negar_7(("cuando",), 6))
    resto_3 = (
        cerca_9(("en",),
                ("resto", "demas", "otros", "otras"),
                3)
        or cerca_9(("caso",), ("contrario",), 2)
        or sin_negar_7(
            ("resto", "demas", "contrario"), 9))
    umbral_1 = sin_negar_7(
        ("menor", "mayor", "menos", "supere",
         "supera", "superior", "inferior", "pase",
         "pasa", "pasen", "llegue", "alcance"), 9)
    if (escribe_1 and condicion_4 and resto_3
            and umbral_1):
        conceptos.add("columna_condicion")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "reglas",
                "arbol_reglas", "clasificar",
                "valor_fijo", "filtrar",
                "filtro_quedarse", "dimension",
                "cada"})
    elif (posiciones_3(
            ("escribe", "escribir", "pon", "poner",
             "marca", "marcar", "etiqueta",
             "etiquetar"))
            and not escribe_1
            and sin_negar_7(
                ("regla", "reglas", "calidad",
                 "norma", "normas"), 6)
            and sin_negar_7(
                ("aplica", "aplicar", "comprueba",
                 "comprobar", "revisa", "revisar"), 3)):
        # Escribir la etiqueta negado no enciende su
        # pieza: aplicar mis reglas afirmado manda.
        conceptos.add("calidad")
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            calculadora_5 | {"columna_condicion"})

    # Esperado contra real: comparar o contrastar lo
    # esperado, previsto, presupuestado o planificado
    # con lo real, lo vendido de verdad o lo ocurrido,
    # por tienda o sucursal, es comparar esperado y
    # real; cuanto se vendio en total en cada tienda
    # afirmado sigue en agrupar de Trabajo.
    compara_5 = sin_negar_7(
        ("compara", "comparar", "contrasta",
         "contrastar", "coteja", "cotejar"), 3)
    esperado_2 = sin_negar_7(
        ("esperado", "esperada", "esperados",
         "esperadas", "esperabamos", "esperaba",
         "previsto", "prevista", "presupuesto",
         "presupuestado", "planificado",
         "planificada", "objetivo", "objetivos"), 6)
    real_5 = (
        cerca_9(("de",), ("verdad",), 2)
        or sin_negar_7(
            ("real", "reales", "verdad", "ocurrido",
             "efectivo", "efectiva", "vendido",
             "vendida", "vendieron", "vendio"), 9))
    if compara_5 and esperado_2 and real_5:
        conceptos.add("esperado_real")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "comparar", "diferencia",
                "dos_grupos_distinto",
                "valor_central", "resumir_columna",
                "dispersion", "dimension", "cada",
                "total_clasico", "conciliar",
                "conciliar_dos"})
    elif (any(
            negado_6(i, 6)
            for i in posiciones_3(
                ("esperado", "esperada", "esperados",
                 "esperadas", "esperabamos", "previsto",
                 "prevista", "presupuesto",
                 "presupuestado", "planificado",
                 "planificada")))
            and not (compara_5 and esperado_2)
            and sin_negar_7(
                ("total", "totales", "suma", "suman",
                 "sumar", "cuanto", "cuanta"), 6)
            and sin_negar_7(
                ("cada", "por", "tienda", "tiendas",
                 "sucursal", "sucursales", "grupo",
                 "grupos"), 9)):
        # Comparar lo esperado negado no enciende su
        # pieza: sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_5 | {
                "esperado_real", "calculo_grupo",
                "valor_central_grupo", "calculo"})

    # Explicar una columna con otras dos: explicar una
    # columna a partir de, o con, otras dos columnas,
    # es regresion; resumir una columna afirmado sigue
    # en resumir una columna y la relacion entre dos
    # en correlacion.
    explica_1 = sin_negar_7(
        ("explica", "explicar", "explicame",
         "explican"), 3)
    origen_2 = (
        cerca_9(("a",), ("partir",), 2)
        or cerca_9(("explica", "explicar"),
                   ("con", "desde", "segun"), 6))
    if explica_1 and origen_2 and "y" in tokens:
        conceptos.add("explicar")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "valor_central", "resumir_columna",
                "dispersion", "dispersion_llano",
                "atipico", "fuera_normal",
                "no_encaja_resto", "relacion",
                "mediacion", "moderacion",
                "dimension", "cada"})
    elif (posiciones_3(("explica", "explicar"))
            and not explica_1
            and sin_negar_7(
                ("resume", "resumir", "resumen"), 3)
            and sin_negar_7(
                ("columna", "columnas"), 6)):
        # Explicarla a partir de otras negado no
        # enciende su pieza: resumir una columna
        # afirmado manda.
        conceptos.add("resumir_columna")
        conceptos.add("valor_central")
        conceptos.difference_update(
            calculadora_5 | {"explicar"})

    # Predecir con reglas de si o no: predecir,
    # anticipar o clasificar si algo pasara con reglas
    # de si o no o un arbol de reglas sobre unas
    # columnas, es arbol de decision; aplicar mis
    # reglas de calidad afirmado sigue en comprobar
    # calidad y escribir una etiqueta segun la
    # condicion en columna segun condicion.
    predice_2 = sin_negar_7(
        ("predice", "predecir", "anticipa",
         "anticipar", "clasifica", "clasificar"), 3)
    # Solo las reglas de si o no (o el arbol de reglas
    # de si o no): muchos arboles votando es el bosque
    # y clasificar por tramos con reglas si entonces es
    # columna segun condicion, no esta pieza.
    reglas_si_no_1 = any(
        tokens[i:i + 3] == ["si", "o", "no"]
        and any(tokens[j].startswith(("regla", "arbol"))
                for j in range(max(0, i - 4), i))
        for i in range(len(tokens) - 2))
    if predice_2 and reglas_si_no_1:
        conceptos.add("arbol_reglas")
        conceptos.add("clasificar")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "reglas",
                "columna_condicion", "bosque_aleatorio",
                "probabilidad", "causa_binario",
                "dimension", "cada"})
    elif (posiciones_3(
            ("predice", "predecir", "anticipa",
             "anticipar", "clasifica", "clasificar"))
            and not predice_2
            and sin_sin_1(
                ("regla", "reglas", "calidad",
                 "norma", "normas"), 6)
            and sin_sin_1(
                ("aplica", "aplicar", "comprueba",
                 "comprobar", "revisa", "revisar"), 3)):
        # Predecir con reglas negado no enciende su
        # pieza: aplicar mis reglas afirmado manda.
        conceptos.add("calidad")
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            calculadora_5 | {
                "arbol_reglas", "clasificar"})

    # ARIMA nombrado: pronosticar o prever una serie
    # con ARIMA nombrado, con o sin temporada, es la
    # pieza ARIMA; cuanto suma la demanda de cada
    # semana afirmado sigue en agrupar de Trabajo y
    # prever sin metodo nombrado en serie temporal.
    arima_1 = sin_negar_7(("arima",), 6)
    pronostica_1 = sin_negar_7(
        ("pronostica", "pronosticar", "pronosticala",
         "pronosticalo", "preve", "prever", "predice",
         "predecir", "estima", "estimar"), 6)
    if arima_1 and pronostica_1:
        conceptos.add("arima")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "valor_central", "resumir_columna",
                "dispersion", "mediacion",
                "moderacion", "prever", "futuro",
                "futuro_temporal", "futuro_estacional",
                "esperar_futuro", "tendencia",
                "dimension", "cada", "total_clasico"})
    elif (posiciones_3(("arima",)) and not arima_1
            and sin_negar_7(
                ("suma", "suman", "sumar", "total",
                 "cuanto", "cuanta"), 6)
            and sin_negar_7(
                ("cada", "por", "semana", "semanas",
                 "mes", "meses", "grupo", "grupos"), 9)):
        # Pronosticar con ARIMA negado no enciende su
        # pieza: sumar por grupo afirmado manda.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("total_clasico")
        conceptos.add("agrupar")
        conceptos.difference_update(
            calculadora_5 | {
                "arima", "calculo_grupo",
                "valor_central_grupo", "calculo"})

    # Media contra una referencia: comparar o
    # contrastar la media o el promedio de una medida
    # contra una referencia unica (la etiqueta, el
    # objetivo, el valor nominal), es comparar contra
    # una referencia; comparar dos colectivos frente a
    # frente afirmado sigue en comparar grupos, con la
    # referencia negada sin nombrar.
    media_2 = sin_negar_7(
        ("media", "medias", "medio", "medios",
         "promedio", "promedios"), 6)
    contra_1 = [
        i for i, token in enumerate(tokens)
        if token in ("contra", "frente")
        and not negado_6(i, 6)]
    referencia_2 = sin_negar_7(
        ("etiqueta", "etiquetas", "referencia",
         "referencias", "objetivo", "objetivos",
         "meta", "metas", "nominal", "teorico",
         "teorica", "prescrito", "prescrita",
         "marcado", "marcada", "marca"), 6)
    referencia_cerca_1 = any(
        any(tokens[j].startswith(
                ("etiqueta", "referencia", "objetivo",
                 "meta", "nominal", "teorico",
                 "teorica", "prescrito", "prescrita",
                 "marcado", "marcada", "marca"))
            for j in range(i + 1,
                           min(len(tokens), i + 7)))
        for i in contra_1)
    if compara_5 and media_2 and contra_1\
            and referencia_cerca_1:
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "dos_grupos_distinto", "valor_central",
                "resumir_columna", "dispersion",
                "dimension", "cada"})
    elif (posiciones_3(
            ("contra", "etiqueta", "referencia",
             "objetivo"))
            and not referencia_cerca_1
            and compara_5
            and contra_1
            and sin_negar_7(
                ("cliente", "clientes", "socio",
                 "socios", "socia", "socias",
                 "comprador", "compradores", "tienda",
                 "tiendas", "nuevo", "nuevos",
                 "nueva", "nuevas", "veterano",
                 "veteranos", "veterana", "veteranas",
                 "siempre"), 9)):
        # La referencia negada no enciende su pieza:
        # comparar dos colectivos afirmado manda.
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.difference_update(
            calculadora_5 | {
                "contra_referencia", "valor_central",
                "resumir_columna"})

    # Media de dos colectivos: comparar o contrastar
    # la media, el promedio o el gasto de dos
    # colectivos frente a frente o contra el otro, es
    # comparar grupos; resumir una columna afirmado
    # sigue en resumir una columna y la media contra
    # la etiqueta en comparar contra una referencia.
    colectivo_4 = sin_negar_7(
        ("cliente", "clientes", "socio", "socios",
         "socia", "socias", "comprador",
         "compradores", "tienda", "tiendas",
         "sucursal", "sucursales", "hombre",
         "hombres", "mujer", "mujeres", "nuevo",
         "nuevos", "nueva", "nuevas", "veterano",
         "veteranos", "veterana", "veteranas",
         "siempre", "norte", "sur", "grupo",
         "grupos"), 6)
    medida_6 = sin_negar_7(
        ("media", "medias", "medio", "medios",
         "promedio", "promedios", "gasto", "gastos",
         "importe", "importes", "venta", "ventas",
         "precio", "precios", "coste", "costes"), 6)
    if (compara_5 and medida_6 and contra_1
            and colectivo_4
            and not referencia_cerca_1):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.add("diferencia")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "contra_referencia", "valor_central",
                "resumir_columna", "dispersion",
                "atipico", "fuera_normal",
                "dimension", "cada"})
    elif (posiciones_3(
            ("compara", "comparar", "contrasta",
             "contrastar", "frente"))
            and not compara_5
            and sin_negar_7(
                ("resume", "resumir", "resumen"), 3)
            and sin_negar_7(
                ("columna", "columnas"), 6)):
        # Comparar los dos colectivos negado no
        # enciende su pieza: resumir una columna
        # afirmado manda.
        conceptos.add("resumir_columna")
        conceptos.add("valor_central")
        conceptos.difference_update(
            calculadora_5 | {
                "dos_grupos_distinto", "comparar",
                "diferencia"})

    # Repetidas afirmadas, vacias negadas: eliminar,
    # borrar o quitar las fichas, registros o lineas
    # repetidas o duplicadas afirmado, con el quitar
    # las vacias o en blanco negado en cualquier orden,
    # es quitar repetidos; quitar las vacias afirmado
    # sigue en quitar filas vacias, con las repetidas
    # negadas sin nombrar.
    # «Nada de borrar duplicados» tambien niega: lo
    # negado asi no enciende quitar repetidos y manda
    # lo afirmado que viene despues.
    elimina_3 = [
        i for i in sin_negar_7(
            ("elimina", "eliminar", "borra", "borrar",
             "quita", "quitar", "descarta", "descartar",
             "retira", "retirar", "tira", "tirar"), 3)
        if tokens[max(0, i - 2):i] != ["nada", "de"]]
    repetidas_1 = [
        i for i in sin_negar_7(
            ("repetida", "repetidas", "repetido",
             "repetidos", "duplicada", "duplicadas",
             "duplicado", "duplicados"), 6)
        if not any(
            tokens[j:j + 2] == ["nada", "de"]
            for j in range(max(0, i - 4), i))]
    vacias_1 = (
        sin_negar_7(
            ("vacia", "vacias", "vacio", "vacios"), 6)
        or cerca_9(("en",), ("blanco",), 2))
    if elimina_3 and repetidas_1:
        conceptos.add("repetidas_fila")
        conceptos.add("duplicado")
        conceptos.add("quitar")
        conceptos.add("repetidos_deja_uno")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "filas_en_blanco", "filas_incompletas",
                "dimension", "cada", "palabras",
                "palabras_texto"})
    elif (posiciones_3(
            ("repetida", "repetidas", "repetido",
             "repetidos", "duplicada", "duplicadas",
             "duplicado", "duplicados"))
            and not repetidas_1
            and elimina_3 and vacias_1):
        # Eliminar las repetidas negado no enciende su
        # pieza: quitar las vacias afirmado manda.
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            calculadora_5 | {
                "repetidas_fila", "duplicado",
                "repetidos_deja_uno",
                "filas_incompletas"})

    # Direccion afirmada a columnas o a filas: pasar o
    # convertir los meses o categorias a columnas, una
    # por mes, afirmado en esa direccion, con el pasar
    # columnas a filas negado en cualquier orden, es
    # filas a columnas; pasar las columnas a filas
    # afirmado sigue en columnas a filas, con la otra
    # direccion negada sin nombrar.
    def direccion_1(destino):
        return any(
            i >= 1 and tokens[i - 1] in ("a", "en")
            and any(
                tokens[j].startswith(
                    ("pasa", "pasar", "convierte",
                     "convertir", "gira", "girar"))
                for j in range(max(0, i - 5), i))
            and not negado_6(i, 6)
            for i in posiciones_3((destino,)))

    a_columnas_2 = direccion_1("columnas")
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"calculadora_5", "direccion_1", "a_columnas_2"}
        }
    )
