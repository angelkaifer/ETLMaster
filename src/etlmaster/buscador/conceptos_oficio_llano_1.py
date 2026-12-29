"""El oficio en llano, sin nombrar la pieza: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _LEXICO_INTENCION, _cerca, _hay_raiz, _posiciones

__all__ = ["aplicar_oficio_llano_1"]


def aplicar_oficio_llano_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    hay_2 = contexto.get("hay_2")
    cerca_1 = contexto.get("cerca_1")
    # Condicion con cliticos y dos ramas segun estado: a los
    # de una clase ponles una etiqueta y a los demas otra.
    if ((hay_2(("ponl", "poned", "poner", "ponga",
                "etiquet", "marc", "clasific"))
         or "pon" in tokens)
            and hay_2(("demas", "restantes", "resto",
                       "otros", "otras"))
            and hay_2(("segun", "si", "cuando", "donde",
                       "situacion", "estado"))
            and not hay_2(("predec", "decidir", "conced",
                           "calendario", "laborable",
                           "festivo"))):
        conceptos.add("columna_condicion")

    # Valor fijo: poner o escribir la palabra, el texto o el
    # codigo en todas o en cada fila. Contar las palabras de
    # unos textos y donde ponga X que ponga Y, aparte.
    if ((hay_2(("poner", "ponl", "escrib", "apunta"))
         or "pon" in tokens)
            and hay_2(("palabra", "texto", "codigo",
                       "valor", "etiqueta"))
            and (cerca_1(("todas", "todos"),
                         ("fila", "filas", "linea",
                          "lineas", "factura",
                          "facturas"), 3)
                 or cerca_1(("cada",),
                            ("fila", "linea", "factura"),
                            2))
            and "columna_condicion" not in conceptos
            and not cerca_1(("donde",),
                            ("ponga", "pone"), 2)):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"palabras", "palabras_texto",
             "rellenar_escribe"})

    # Repetir pasos: el mismo proceso, flujo o bloque por
    # separado para cada grupo, uno tras otro. El mismo
    # valor en todas las filas es valor fijo, no repetir.
    if (hay_2(("pasos", "proceso", "flujo", "bloque",
               "caja"))
            and (hay_2(("cada", "separado", "separada"))
                 or cerca_1(("uno", "una"), ("tras",), 2))
            and not hay_2(("receta", "ingrediente"))):
        conceptos.add("repetir_cierre")
        conceptos.discard("valor_fijo")
        if not hay_2(("antes", "despues")):
            conceptos.discard("cambio_mismos")

    # Juntar textos por grupo: juntar todos los textos de
    # cada grupo en una sola casilla o celda es medida
    # clasica de agrupar; unir dos campos de la misma fila
    # en uno es unir columnas.
    if (hay_2(("junta", "juntar", "juntan", "reune",
               "reunir", "agrupa", "agrupar", "concatena"))
            and hay_2(("todos", "todas", "todo"))
            and hay_2(("casilla", "celda"))
            and ("cada" in tokens
                 or {"cada_grupo", "por_grupo",
                     "segun_grupo"} & conceptos)):
        conceptos.add("juntar_en_celda")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas"})

    # Contar por grupo con entidad abierta: numero, contar o
    # sumar cerca de cada mas una entidad que no es la fila
    # es agrupacion clasica. Media, mediana, porcentaje y
    # percentil por grupo son calculo de R; cuantas veces
    # sale cada valor, frecuencias; cuantos necesito para
    # detectar, potencia; la suma en cada fila, la calculadora.
    entidades_fila_1 = {
        "fila", "filas", "linea", "lineas", "registro",
        "registros", "pedido", "pedidos", "factura",
        "facturas", "venta", "ventas", "articulo",
        "articulos", "producto", "productos", "compra",
        "compras", "medida", "medidas", "columna",
        "columnas", "campo", "campos", "casilla", "celda",
        "una", "un", "uno", "vez", "dia", "mes", "semana",
        "ano", "trimestre", "fecha", "importe", "precio",
        "cantidad", "valor", "nombre", "codigo"}
    cada_abierta_1 = any(
        tokens[i] == "cada" and i + 1 < len(tokens)
        and tokens[i + 1] not in entidades_fila_1
        for i in range(len(tokens)))
    if (cada_abierta_1
            and hay_2(("contar", "cuenta", "cuentan",
                       "conteo", "numero", "suma", "suman",
                       "total", "cuantos", "cuantas"))
            and "calculo" not in conceptos
            and "calculo_fila" not in conceptos
            and "tamano_muestra" not in conceptos
            and "repetir_cierre" not in conceptos
            and "comprobar_formato" not in conceptos
            and "cada_categoria" not in conceptos
            and not cerca_1(("cada",),
                            ("tipo", "categoria", "estado",
                             "valor", "forma", "clase"), 2)
            and not hay_2(("formato",))
            and not hay_2(("veces", "media", "mediana",
                           "promedio", "percentil",
                           "porcentaje", "necesito",
                           "necesita", "detectar",
                           "ultima", "ultimo", "primera",
                           "primero"))):
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo")

    # Percentil en llano: el valor por debajo del cual esta
    # o queda tal por ciento, o el que solo supera tal por
    # ciento. Por grupo es agrupar con calculo de R; sin
    # grupo, resumir la columna. No es apilar tablas.
    percentil_1 = (
        (_cerca(tokens, ("debajo",), ("cual",), ventana=2)
         and hay_2(("ciento", "porcentaje", "percentil")))
        or hay_2(("percentil",))
        or (cerca_1(("solo", "unicamente"),
                    ("supera", "superan", "excede"), 3)
            and hay_2(("ciento", "porcentaje"))))
    if percentil_1:
        conceptos.discard("apilar")
        if {"cada_grupo", "por_grupo",
                "segun_grupo"} & conceptos:
            conceptos.add("calculo")
            conceptos.add("calculo_grupo")
            conceptos.discard("agrupacion_clasica")
        else:
            conceptos.add("valor_central")

    # Binomial: la fraccion esperada uno de cada N, o la
    # mitad, el tercio o el cuarto, que encaja o coincide
    # con lo que ha pasado. De cada cien sin esperado es
    # proporcion o parte del total, no contraste.
    numero_1 = hay_2(("dos", "tres", "cuatro", "cinco",
                      "seis", "siete", "ocho", "nueve",
                      "diez", "cien")) or any(
                          t.isdigit() for t in tokens)
    if (((cerca_1(("de",), ("cada",), 1) and numero_1)
         or hay_2(("mitad", "tercio", "cuarto", "quinto")))
            and hay_2(("esperaba", "esperado", "esperada",
                       "espero", "contaba", "encaja",
                       "coincide", "coinciden", "deberia",
                       "previsto"))
            and not hay_2(("intervalo", "rango"))):
        conceptos.add("proporcion_esperada")
        conceptos.difference_update(
            {"cien_proporcion", "parte_cien"})

    # Contingencia: cruzar una categoria con un si o no, o
    # con otra categoria, y si van ligados o asociados. No
    # es correlacion entre cantidades ni unir por clave.
    if (hay_2(("cruz",))
            and hay_2(("tipo", "categoria", "canal",
                       "forma", "grupo", "turno", "clase",
                       "si"))
            and hay_2(("ligad", "asociad", "asociac",
                       "relacion", "depend", "vincul",
                       "juntos"))):
        conceptos.add("tabla_cruzada")
        conceptos.discard("relacion")

    # Mediacion: el efecto pasa por ese paso intermedio, o
    # vende mas porque primero o antes hace que pase otra
    # cosa. Cuanto explica cada columna, aparte.
    if ((_cerca(tokens, ("pasa", "pasando", "pasar"),
                ("por",), ventana=1)
         and hay_2(("ese", "esa", "eso", "ahi", "medio",
                    "traves", "conocimiento", "recuerdo",
                    "paso", "intermedio", "tercera",
                    "otra"))
         and hay_2(("mide", "cuanto", "cuanta", "efecto",
                    "porque", "primero", "antes")))
            or ("porque" in tokens
                and hay_2(("primero", "antes"))
                and cerca_1(("hace", "hacen", "consigue",
                             "logra", "provoca"),
                            ("que",), 2))):
        conceptos.add("mediacion")

    # Red de relaciones: quien compra o vende a quien y
    # quien esta mas conectado o tiene mas conexiones. No
    # es ordenar de mayor a menor ni segmentar parecidos.
    if ((tokens.count("quien") + tokens.count("quienes")
         >= 2
         and hay_2(("compra", "compran", "vende",
                    "venden", "debe", "deben", "llama",
                    "escribe", "suministra", "provee"))
         and hay_2(("conectad", "conexiones", "conexion",
                    "red", "nodos", "enlaces", "entre")))
            or (hay_2(("red",))
                and hay_2(("relaciones", "contactos",
                           "proveedores", "clientes",
                           "conectad")))):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"superlativo", "unir", "repartir",
             "repartir_comun"})

    # Moderacion: el efecto depende de si, o segun sea, una
    # tercera categoria, sin exigir decir efecto o relacion.
    # Etiquetar segun una clase es condicion, no moderacion.
    if ((cerca_1(("depende", "dependen"), ("si",), 2)
         or cerca_1(("segun",), ("sea", "sean"), 2)
         or (cerca_1(("cambia", "cambian", "distinto",
                      "distinta"), ("segun",), 3)
             and hay_2(("efecto", "relacion", "funciona",
                        "mas"))))
            and hay_2(("mas", "efecto", "relacion", "vende",
                       "venden", "ventas", "sube", "suben",
                       "funciona", "empuja", "fuerza",
                       "descuento", "rebaja", "precio"))
            and "columna_condicion" not in conceptos
            and not hay_2(("etiquet", "marc", "clasific",
                           "ponl"))):
        conceptos.add("moderacion")
        conceptos.discard("explicar")

    # Supervivencia: cuanto tiempo pasa o tarda hasta que
    # deja de comprar, abandona o se da de baja, contando a
    # los que todavia siguen. No es dias entre dos fechas
    # ni la probabilidad de un si o no.
    if ("causa_binario" not in conceptos
            and "columna_condicion" not in conceptos
            and not hay_2(("probabil", "probabl"))
            and (((cerca_1(("deja", "dejan", "dejar"),
                           ("de",), 1)
                   or hay_2(("abandona", "abandonan",
                             "marcharse", "irse")))
                  and hay_2(("comprar", "seguir", "siguen",
                             "cliente", "socio",
                             "tiempo", "tarda", "tardan",
                             "pasa", "pasan", "hasta")))
                 or (cerca_1(("darse", "da", "dan"),
                             ("baja",), 2)
                     and hay_2(("tiempo", "tarda",
                                "tardan", "todavia",
                                "contando"))
                     and not hay_2(("porcentaje",
                                    "proporcion")))
                 or (hay_2(("tarda", "tardan", "tiempo",
                            "pasa", "pasan"))
                     and hay_2(("todavia", "aun"))
                     and hay_2(("siguen", "sigue",
                                "continuan", "continua",
                                "quedan"))))):
        conceptos.add("tiempo_hasta_suceso")
        conceptos.discard("dias_entre")

    # ANOVA: mas de dos tipos, clases, grupos o marcas con
    # alguno distinto o que pares difieren. Dos grupos a
    # secas es comparar; los tres que mas venden, ranking.
    numero_tres_1 = hay_2(("tres", "cuatro", "cinco",
                           "seis", "siete", "ocho",
                           "nueve", "diez")) or any(
                               t.isdigit() and int(t) >= 3
                               for t in tokens)
    if ((numero_tres_1
         and hay_2(("tipos", "tipo", "clases", "clase",
                    "grupos", "grupo", "categorias",
                    "variedades", "modelos", "marcas",
                    "marca", "envases", "tienda",
                    "tiendas", "sede", "sedes", "canal",
                    "canales", "turno", "turnos"))
         and hay_2(("distinto", "distinta", "diferencia",
                    "diferencias", "difieren", "difiere",
                    "pares", "alguno", "alguna",
                    "comparar"))
         and "superlativo" not in conceptos)
            or (hay_2(("pares",))
                and hay_2(("difieren", "diferencian")))):
        conceptos.add("mas_de_dos_grupos")
        if (not hay_2(("etiquet", "ponl", "clasific"))
                and "pon" not in tokens):
            conceptos.discard("columna_condicion")

    # ANCOVA: comparar descontando o ajustando lo que ya
    # influia o pesaba otra cantidad, como el tamano o la
    # antiguedad. Grupos dentro de grupos es mixtos; el
    # descuento de cada fila es la calculadora, no ANCOVA.
    if ((hay_2(("descontando", "ajustando", "corrigiendo",
                "controlando"))
         or _cerca(tokens, ("teniendo",), ("cuenta",),
                   ventana=2))
            and hay_2(("influy", "pesaba", "pesa",
                       "tamano", "antiguedad", "edad",
                       "ingreso", "ingresos", "nivel",
                       "partida", "inicial", "previa",
                       "columna", "variable", "peso",
                       "cartera", "nota"))
            and not _cerca(tokens, ("dentro",),
                           ("sede", "centro", "clase",
                            "escuela", "hospital",
                            "tienda", "aula", "aulas"),
                           ventana=3)):
        conceptos.add("ajustar_ancova")

    # Organigrama en llano: el nivel de cada uno y cuanta
    # gente cuelga o depende de cada jefe o responsable.
    if (hay_2(("nivel", "niveles"))
            and hay_2(("cuelga", "cuelgan", "dependen",
                       "depende", "subordinad", "jefe",
                       "jefes", "responsable",
                       "responsables"))):
        conceptos.add("organigrama")

    # Calculadora generica y valor absoluto, en Trabajo
    # en Trabajo: casilla o campo nuevo en cada fila
    # con lo que salga de operar o calcular dos cantidades,
    # aunque no se nombre la operacion, y quitar el signo
    # dejando la cantidad en positivo por fila. Condicion y
    # valor fijo, piezas vivas, nunca caen en la calculadora.
    if ("columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos):
        generica_1 = (
            hay_2(("casilla", "columna", "campo"))
            and hay_2(("nueva", "nuevo"))
            and hay_2(("operar", "operando", "calcular",
                       "calculando", "cuenta"))
            and hay_2(("cada", "fila", "linea", "pedido",
                       "albaran")))
        absoluto_1 = (
            (cerca_1(("signo",), ("menos",), 2)
             or hay_2(("absoluto", "absoluta"))
             or _cerca(tokens, ("en",), ("positivo",),
                       ventana=1)
             or _cerca(tokens, ("sin",), ("signo",),
                       ventana=1))
            and hay_2(("fila", "filas", "linea", "lineas",
                       "cada", "saldo", "saldos",
                       "cantidad", "importe", "valor",
                       "valores"))
            and not hay_2(("resum", "dispersion", "media",
                           "mediana")))
        if generica_1 or absoluto_1:
            conceptos.add("calculo_fila")

    # -- oficio en llano, sin la palabra de la
    # pieza. Agrupar sin su rasgo clasico no gana a la pieza
    # especifica; etiquetar por regla dada no es probabilidad
    # ni arbol que predice; la calculadora acoge el
    # calculo fila a fila sin tragar piezas vivas. --
    def hay_3(raices):
        return _hay_raiz(tokens, raices)

    def cerca_2(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    # Probabilidad de un si o no o de un suceso segun las
    # demas columnas es logistica: «demas datos» no es «a los
    # demas» filas, y no etiqueta ninguna fila por regla.
    # Etiquetar con si y si no explicitos sigue en condicion.
    if ("probabilidad" in conceptos
            and not (_cerca(tokens, ("si",), ("no",), ventana=2)
                     and hay_3(("etiquet", "marc", "pon",
                                "poner", "ponga")))):
        conceptos.add("causa_binario")
        conceptos.discard("columna_condicion")

    # Etiquetar filas por tramos, niveles o categorias con la
    # regla que da la persona, sin predecir ni medir acierto
    # en datos no usados, es columna segun condicion. Las
    # reglas que predicen o deciden siguen en el arbol.
    predice_1 = hay_3(("predec", "predic", "predig", "acierto",
                       "decidir", "decida", "conced", "acept",
                       "aprob", "comprara", "compraran",
                       "renovara", "marchara", "devolvera",
                       "anticip"))
    if (not predice_1
            and hay_3(("clasific", "etiquet", "marc", "ponl",
                       "poner", "ponga"))
            and (hay_3(("tramo", "tramos", "nivel", "niveles",
                        "categoria", "categorias", "clase",
                        "clases"))
                 or (hay_3(("regla", "reglas"))
                     and "si" in tokens))
            and (hay_3(("segun", "cuando", "donde"))
                 or "si" in tokens)
            and not hay_3(("calendario", "laborable",
                           "festivo", "negocio", "calidad",
                           "comprob", "comprueb", "revis"))):
        conceptos.add("columna_condicion")
    if ("columna_condicion" in conceptos
            and "arbol_reglas" in conceptos
            and not predice_1):
        conceptos.discard("arbol_reglas")

    # Percentil en llano tambien como el valor bajo el que o
    # bajo el cual queda tal por ciento. Por grupo es agrupar
    # con calculo de R; no es el extremo observado ni apilar.
    if (cerca_2(("bajo", "debajo"), ("cual", "que"), 2)
            and hay_3(("ciento", "porcentaje", "percentil"))):
        conceptos.difference_update(
            {"apilar", "extremo_grupo", "agrupacion_clasica"})
        if {"cada_grupo", "por_grupo",
                "segun_grupo"} & conceptos:
            conceptos.add("calculo")
            conceptos.add("calculo_grupo")
        else:
            conceptos.add("valor_central")

    # Extremos por grupo: el par mayor y menor, mas alto y
    # mas bajo, o maximo y minimo de cada grupo es medida
    # clasica de agrupar. Ordenar de mayor a menor y el valor
    # central «ni mayor ni menor» son otras piezas.
    par_extremos_1 = (
        (hay_3(("mayor",)) and hay_3(("menor",)))
        or (hay_3(("alto", "alta")) and hay_3(("bajo", "baja")))
        or (hay_3(("maximo",)) and hay_3(("minimo",))))
    if (par_extremos_1
            and ({"por_grupo", "cada_grupo",
                  "segun_grupo"} & conceptos
                 or cerca_2(("por", "cada"),
                            ("tienda", "sede", "sucursal",
                             "canal", "cliente", "producto",
                             "zona", "region", "departamento",
                             "comercial", "vendedor", "mes",
                             "trimestre", "semana", "grupo",
                             "ciudad", "provincia", "marca",
                             "proveedor", "empleado", "equipo",
                             "almacen", "oficina",
                             "delegacion"), 3))
            and "valor_central" not in conceptos
            and not cerca_2(("ni",), ("mayor", "menor",
                                      "alto", "bajo"), 2)
            and not hay_3(("ordena", "ordenar", "ordenados",
                           "ordenadas"))):
        conceptos.add("extremo_grupo")
        conceptos.discard("direccion_orden")

    # Girar la tabla: lo que viene en filas pasa a columnas
    # nuevas, una por valor, sumando o contando al girar; y
    # lo que ocupa columnas pasa a filas, una por valor. El
    # sumar del giro no es calculo fila a fila de la calculadora, y
    # pintar barras en columnas para ensenar es grafico.
    gira_1 = not hay_3(("pinta", "pinte", "dibuj", "barra",
                        "barras", "grafic", "plantilla",
                        "gestoria", "destino"))
    fila_por_1 = cerca_2(("fila", "filas", "linea", "lineas"),
                         ("por", "para"), 2)
    columna_por_1 = cerca_2(("columna", "columnas"),
                            ("por", "para"), 2)
    a_filas_1 = gira_1 and (
        _cerca(tokens, ("como",), ("fila", "filas"), ventana=1)
        or (_cerca(tokens, ("en",), ("fila", "filas",
                                     "linea", "lineas"),
                   ventana=2)
            and hay_3(("columna", "columnas"))
            and hay_3(("convert", "convier", "quiero",
                       "pasa", "pasar", "gir"))
            and _posiciones(tokens, ("columna",
                                     "columnas"))[0]
            < _posiciones(tokens, ("fila", "filas", "linea",
                                   "lineas"))[0])
        or (columna_por_1 and fila_por_1
            and _posiciones(tokens, ("columna", "columnas"))[0]
            < _posiciones(tokens, ("fila", "filas", "linea",
                                   "lineas"))[0])
        or (_cerca(tokens, ("una", "un"), ("fila", "linea"),
                   ventana=2)
            and hay_3(("columna", "columnas"))
            and not fila_por_1
            and not _cerca(tokens, ("como",),
                           ("columna", "columnas"),
                           ventana=1)))
    a_columnas_1 = gira_1 and not a_filas_1 and (
        (_cerca(tokens, ("en",), ("fila", "filas", "linea",
                                  "lineas"), ventana=2)
         and hay_3(("columna", "columnas"))
         and _posiciones(tokens, ("fila", "filas", "linea",
                                  "lineas"))[0]
         < _posiciones(tokens, ("columna",
                                "columnas"))[0]
         and hay_3(("convert", "convier", "pasa", "pasar",
                    "viene", "vienen", "quiero", "pon",
                    "poner", "gir", "propia", "propio")))
        or (fila_por_1 and columna_por_1
            and _posiciones(tokens, ("fila", "filas",
                                     "linea", "lineas"))[0]
            < _posiciones(tokens, ("columna",
                                   "columnas"))[0])
        or cerca_2(("columna", "columnas"),
                   ("nueva", "nuevas"), 2)
        and hay_3(("fila", "filas", "linea", "lineas"))
        and hay_3(("convert", "convier", "pasa", "pasar",
                   "viene", "vienen", "gir")))
    if a_columnas_1:
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "operacion_columnas", "agrupacion_clasica",
             "grafico_forma", "columnas_a_filas"})
    elif a_filas_1:
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            {"filas_a_columnas", "calculo_fila",
             "grafico_forma"})

    # Expresion o formula libre con parentesis que combina
    # columnas a mi manera es la calculadora, en Trabajo
    # en Trabajo. Escribir mi codigo y la frase con
    # huecos para cifras son otras piezas; condicion y valor
    # fijo nunca caen en la calculadora.
    if ("columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and hay_3(("expresion", "formula", "parentesis"))
            and hay_3(("libre", "parentesis", "combin",
                       "mezcl", "manera", "propia", "propio",
                       "junte", "junta"))
            and not hay_3(("codigo", "python", "script",
                           "frase", "hueco", "huecos",
                           "redact", "parrafo"))):
        conceptos.add("calculo_fila")

    # El porcentaje o impuesto sobre una base en cada fila
    # es calculo fila a fila de la calculadora, no la proporcion de
    # valores que cuenta frecuencias.
    if "calculo_fila" in conceptos and not hay_3(
            ("veces", "aparece", "aparecen", "sale",
             "salen")):
        conceptos.difference_update(
            {"proporcion_suelta", "cien_proporcion"})

    # Quitar filas con errores en llano: apartar o descartar
    # las lineas cuyo valor no se puede leer o interpretar
    # como numero, fecha o tipo. Ver las apartadas y su
    # motivo, y numerar las lineas, son otras piezas.
    if ("ver_errores" not in conceptos
            and hay_3(("aparta", "apartar", "descart", "quit",
                       "elimin", "borr", "fuera", "saca",
                       "sacar"))
            and hay_3(("linea", "lineas", "fila", "filas",
                       "registro", "registros"))
            and ((cerca_2(("no",), ("puede", "pueden",
                                    "encaja", "encajan"), 3)
                  and hay_3(("leer", "interpretar",
                             "entender", "numero", "fecha",
                             "tipo", "importe")))
                 or hay_3(("ilegib", "ininterpretab",
                           "imposib", "invalid")))):
        conceptos.add("quitar_errores")
        conceptos.discard("numerar_filas")

    # Dividir una columna: partir o separar dos datos que
    # vienen juntos o pegados con un separador en dos
    # columnas o campos. Pegar dos campos en uno sigue
    # uniendo columnas; quedarse con una parte, la suya.
    if (hay_3(("parte", "parten", "partir", "separa",
               "separar", "separan", "divid", "rompe",
               "romper"))
            and (cerca_2(("en",), ("dos",), 1)
                 or hay_3(("dos",)))
            and hay_3(("juntos", "juntas", "pegad", "guion",
                       "coma", "separador", "barra",
                       "columna", "columnas", "campo",
                       "campos", "espacio"))
            and not hay_3(("fecha", "fechas"))):
        conceptos.add("partir_texto")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas", "relacion"})

    # ARIMA en llano: la prevision de una serie con su
    # intervalo y el diagnostico o los residuos manda sobre
    # el grafico de diagnostico y sobre la serie base. El
    # grafico de residuos sin prevision y la prevision
    # estacional sin intervalo ni residuos, aparte.
    if (hay_3(("prevision", "prever", "pronostic", "prev",
               "arima"))
            and hay_3(("serie", "mensual", "mes", "meses",
                       "arima"))
            and hay_3(("residuo", "residuos", "diagnost",
                       "arima"))):
        conceptos.add("arima")
        conceptos.discard("grafico_diagnostico")

    # Apilar en llano: encadenar o poner los periodos o
    # listados uno tras otro, o uno debajo de otro, hasta
    # formar un unico listado. Repetir pasos por grupo y
    # unir dos tablas por clave son otras piezas.
    if ((cerca_2(("uno", "una"), ("tras",), 2)
         or cerca_2(("debajo",), ("otro", "otra"), 2)
         or hay_3(("encaden", "apil")))
            and hay_3(("listado", "tabla", "archivo",
                       "archivos", "mes", "meses",
                       "trimestre", "trimestres", "periodo",
                       "periodos", "ano", "fila", "filas"))
            and "repetir_cierre" not in conceptos
            and not hay_3(("pasos", "proceso", "bloque",
                           "clave", "codigo"))):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas"})

    # Duplicar la tabla: clonar o copiar el listado o la
    # tabla para probar otra rama dejando intacto el de
    # partida. La fila repetida que sobra es quitar
    # repetidos; el mismo valor en todas, valor fijo.
    if (hay_3(("clon", "copia", "copiar", "duplic"))
            and hay_3(("tabla", "listado", "lista",
                       "archivo", "datos"))
            and hay_3(("rama", "probar", "ensayar",
                       "intact", "original", "partida",
                       "independiente", "tocar", "otra",
                       "otro"))
            and not hay_3(("sobr", "repetid"))):
        conceptos.add("duplicar_tabla")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno"})

    # Repetir pasos: el mismo bloque, proceso o pasos de
    # grupo a grupo, o para cada grupo, sin rehacerlo. El
    # mismo valor en todas las filas es valor fijo.
    grupo_a_grupo_1 = any(
        tokens[i] == tokens[i + 2] and tokens[i + 1] == "a"
        and len(tokens[i]) >= 4
        for i in range(len(tokens) - 2))
    if (hay_3(("pasos", "proceso", "flujo", "bloque",
               "caja"))
            and hay_3(("mismo", "misma", "mismos", "mismas"))
            and (grupo_a_grupo_1
                 or hay_3(("cada", "separado", "separada",
                           "rehacer", "rehacerlo",
                           "montarlo", "volver")))
            and not hay_3(("receta", "ingrediente"))):
        conceptos.add("repetir_cierre")
        conceptos.discard("valor_fijo")

    # Elegir la tabla de partida: partir, arrancar o empezar
    # desde la salida o tabla ya limpia o preparada para el
    # analisis. Quedarse solo con columnas y quedarse con
    # una parte del texto son otras piezas.
    if (hay_3(("salida", "tabla", "resultado"))
            and hay_3(("partir", "parte", "arranc",
                       "empezar", "empiezo", "escog",
                       "eleg", "desde"))
            and hay_3(("limpia", "limpio", "preparad",
                       "guardad", "analisis", "ya"))
            and not hay_3(("columna", "columnas", "texto",
                           "duplic", "copia"))):
        conceptos.add("elegir_tabla_r")

    # Mediacion en llano: la mejora o subida del resultado
    # llega porque sube o mejora un paso intermedio, como
    # la confianza, el conocimiento o la satisfaccion. El
    # efecto que depende de una tercera clase es moderacion
    # y cuanto explica cada columna, regresion.
    if ("porque" in tokens
            and hay_3(("mejora", "mejoran", "sube", "suben",
                       "crece", "crecen", "aumenta",
                       "aumentan", "llega", "viene"))
            and hay_3(("confianza", "conocimiento",
                       "satisfaccion", "recuerdo", "marca",
                       "motivacion", "percepcion",
                       "actitud", "intermedio", "traves",
                       "primero", "antes"))
            and "moderacion" not in conceptos):
        conceptos.add("mediacion")

    # Moderacion sin decir efecto: empuja mas o menos segun
    # sea de una clase u otra. Etiquetar segun una clase es
    # condicion, no moderacion.
    if (cerca_2(("segun",), ("sea", "sean"), 4)
            and hay_3(("empuja", "efecto", "relacion",
                       "funciona", "mas", "menos", "vende",
                       "venden"))
            and "columna_condicion" not in conceptos
            and not hay_3(("etiquet", "marc", "clasific",
                           "ponl"))):
        conceptos.add("moderacion")
        conceptos.discard("explicar")

    # -- oficio en llano, sin la palabra de la
    # pieza. Cada detector es estructura u oficio abierto; la
    # vecina ladrona pierde porque el rasgo fino absorbe el
    # generico o espurio que la hacia ganar. --
    def hay_4(raices):
        return _hay_raiz(tokens, raices)

    def cerca_3(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    # Girar por estructura origen/destino: lo que esta o viene
    # como o en columnas y se quiere como o en filas, una fila
    # por valor, es columnas a filas; al reves, filas a
    # columnas. La primera mencion estructural es el origen y
    # la contraria posterior, el destino. Barras en columnas
    # para ensenar y volcar en plantilla destino, aparte.
    if ("volcar_destino" not in conceptos
            and not hay_4(("pinta", "pinte", "dibuj", "barra",
                           "barras", "grafic", "plantilla",
                           "gestoria", "combinacion",
                           "combinaciones"))):
        menciones_1 = []
        for i, token in enumerate(tokens):
            ventana_1 = tokens[i + 1:i + 3]
            if token in ("como", "en") and _hay_raiz(
                    ventana_1, ("columna", "columnas")):
                menciones_1.append((i, "columna"))
            elif token in ("como", "en") and _hay_raiz(
                    ventana_1, ("fila", "filas")):
                menciones_1.append((i, "fila"))
            elif token in ("una", "un") and _hay_raiz(
                    ventana_1, ("columna", "columnas"))\
                    and "por" in tokens[i + 1:i + 5]:
                menciones_1.append((i, "columna"))
            elif token in ("una", "un") and _hay_raiz(
                    ventana_1, ("fila", "filas"))\
                    and "por" in tokens[i + 1:i + 5]:
                menciones_1.append((i, "fila"))
            elif token in ("columna", "columnas")\
                    and tokens[i + 1:i + 2] == ["por"]:
                menciones_1.append((i, "columna"))
            elif token in ("fila", "filas")\
                    and tokens[i + 1:i + 2] == ["por"]:
                menciones_1.append((i, "fila"))
        if menciones_1:
            origen_1 = menciones_1[0][1]
            destino_1 = [tipo for _pos, tipo in menciones_1[1:]
                         if tipo != origen_1]
            if destino_1 and origen_1 == "columna":
                conceptos.add("columnas_a_filas")
                conceptos.difference_update(
                    {"filas_a_columnas", "agrupacion_clasica",
                     "calculo_fila", "grafico_forma"})
            elif destino_1 and origen_1 == "fila":
                conceptos.add("filas_a_columnas")
                conceptos.difference_update(
                    {"columnas_a_filas", "agrupacion_clasica",
                     "calculo_fila", "grafico_forma"})

    # Comprobar datos: comprobar, verificar o revisar que una
    # columna, campo o valores sean de su tipo (fecha, numero,
    # texto). Convertirlos a otro tipo y las reglas de negocio
    # son otras piezas; no se fusionan.
    if (hay_4(("comprob", "comprueb", "verific", "valid",
               "revis"))
            and hay_4(("fecha", "fechas", "numero", "numeros",
                       "texto", "textos", "decimal",
                       "decimales"))
            and (cerca_3(("sean", "sea", "contenga",
                          "contengan", "tenga", "tengan"),
                         ("fecha", "fechas", "numero",
                          "numeros", "texto", "textos"), 3)
                 or (hay_4(("columna", "campo", "valor",
                            "valores"))
                     and hay_4(("formato", "tipo"))))
            and not hay_4(("convert", "convier", "pasar",
                           "pasa", "cambi"))):
        conceptos.add("comprobar_formato")
        conceptos.difference_update({"como_texto", "a_numero"})

    # Comprobar calidad: la regla de negocio contada con
    # cuantificador universal o aviso, limite o tope fijado y
    # campo obligatorio que no puede faltar, sin decir regla.
    # Quedarse solo con los que superan es filtrar; marcar si
    # supera y si no, condicion; apartarse de un objetivo al
    # comparar, contra referencia.
    universal_1 = any(
        token in ("ninguna", "ningun", "ninguno", "nadie")
        and (i == 0 or tokens[i - 1] != "sin")
        for i, token in enumerate(tokens)) or cerca_3(
                             ("que", "todas", "todos"),
                             ("tengan", "lleven", "deben",
                              "haya"), 3)
    limite_1 = (cerca_3(("supere", "superan", "supera",
                         "sobrepas", "pase", "pasen", "pasa",
                         "exced", "rebas"),
                        ("limite", "tope", "maximo", "maxima",
                         "plazo"), 4)
                or cerca_3(("limite", "tope", "maximo",
                            "maxima"),
                           ("fijad", "marcad", "establecid",
                            "puesto"), 3))
    obligatorio_1 = (cerca_3(("sin",),
                             ("cliente", "responsable",
                              "comercial", "vendedor",
                              "proveedor", "fecha", "nombre",
                              "campo", "dato", "ciudad",
                              "provincia", "telefono",
                              "correo", "direccion"), 3)
                     and hay_4(("quede", "quedan", "quedar",
                                "ninguna", "ningun",
                                "ninguno", "avis", "falta",
                                "faltan", "obligatorio",
                                "obligatoria"))
                     or hay_4(("obligatorio", "obligatoria")))
    if ((universal_1 or hay_4(("avis", "dime", "senala")))
            and (limite_1 or obligatorio_1)
            and not (hay_4(("marc", "etiquet", "pon",
                            "poner", "ponga"))
                     and "si" in tokens)
            and not cerca_3(("qued",), ("solo", "sola"), 3)
            and not (hay_4(("quit", "elimin", "borr",
                            "descart", "fuera"))
                     and hay_4(("fila", "filas", "linea",
                                "lineas", "registro",
                                "registros")))):
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            {"contra_referencia", "agrupacion_clasica",
             "extremo_grupo", "arbol_reglas"})

    # Dividir una columna sin decir en dos: separar o partir
    # dos datos que vienen juntos, pegados o unidos con un
    # separador. Pegar dos campos en uno sigue uniendo;
    # quedarse con una parte, la suya; dos cantidades de la
    # mano, correlacion.
    if (any(token in ("separar", "separa", "separen",
                      "separarlo", "separarlos", "partir",
                      "dividir", "divide", "romper", "rompe")
             for token in tokens)
            or ("parte" in tokens
                and hay_4(("unidos", "unidas", "juntos",
                           "juntas", "pegad"))))\
            and hay_4(("juntos", "juntas", "pegad", "unidos",
                       "unidas", "guion", "coma", "barra",
                       "separador"))\
            and "parte_del_texto" not in conceptos\
            and "juntar_en_celda" not in conceptos\
            and "unir_textos" not in conceptos\
            and not cerca_3(("sin", "no"),
                            ("separar", "separa"), 2)\
            and not hay_4(("grupo", "grupos", "segment",
                           "categoria", "clase")):
        conceptos.add("partir_texto")
        conceptos.difference_update(
            {"relacion", "unir_textos", "unir_columnas"})

    # Dias entre dos momentos en llano: dias o tiempo que
    # transcurren, pasan o hay de un momento a otro o entre
    # dos momentos, con entidad abierta. El extremo y la
    # agrupacion clasica espurios de alta, baja y cuantos no
    # roban la pieza. Caducar, supervivencia y parte de la
    # fecha, aparte.
    if ("tiempo_hasta_suceso" not in conceptos
            and "vencimiento" not in conceptos
            and hay_4(("dia", "dias"))
            and (hay_4(("transcurr",))
                 or "entre" in tokens
                 or ("desde" in tokens and "hasta" in tokens)
                 or cerca_3(("del", "de"), ("a",), 6)
                 and hay_4(("pasan", "pasaron", "pasa")))):
        conceptos.add("dias_entre")
    if ("dias_entre" in conceptos
            and "calculo_grupo" not in conceptos
            and not (hay_4(("suma", "sumar", "total",
                            "contar"))
                     and {"por_grupo", "cada_grupo",
                          "segun_grupo"} & conceptos)):
        conceptos.difference_update(
            {"agrupacion_clasica", "extremo_grupo",
             "direccion_orden"})

    # Intervalo de una proporcion sin decir proporcion: el
    # intervalo creible o de confianza de una parte, tasa o
    # de quienes hacen algo, o entre que valores esta de
    # verdad esa parte. Encajar con lo esperado por azar es
    # binomial; el intervalo de una prevision, su serie.
    if ((hay_4(("intervalo",))
         and hay_4(("creible", "confianza", "plausible"))
         and not hay_4(("prevision", "prever", "pronostic",
                        "serie", "residuo", "residuos",
                        "esperada", "esperado", "encaja")))
            or (cerca_3(("entre",), ("valores",), 3)
                and hay_4(("verdad", "verdadera", "real"))
                and hay_4(("parte", "porcentaje", "tasa",
                           "proporcion")))):
        conceptos.add("intervalo_proporcion")
        conceptos.discard("proporcion_suelta")

    # Muestra de auditoria: muestra para revisar, inspeccionar
    # o auditar documentos y concluir o extrapolar fallos o
    # errores al conjunto. Cuantos necesito para detectar un
    # efecto o diferencia sigue en potencia.
    if (hay_4(("muestra", "revis", "inspeccion", "audit"))
            and hay_4(("factura", "facturas", "albaran",
                       "albaranes", "apunte", "apuntes",
                       "documento", "documentos",
                       "expediente", "expedientes",
                       "registro", "registros"))
            and hay_4(("concluir", "conclusion", "extrapol",
                       "fallo", "fallos", "error", "errores",
                       "defecto", "defectos"))
            and not (hay_4(("detectar", "notar"))
                     and hay_4(("efecto", "diferencia",
                                "mejora")))):
        conceptos.add("muestra_auditoria")
        conceptos.difference_update(
            {"tamano_muestra", "ver_errores"})

    # Mediacion con intermedio abierto: mejorar o afectar un
    # resultado pasando o a traves de un paso intermedio, sea
    # el sustantivo que sea. Depender de una tercera clase es
    # moderacion; cuanto explica cada columna, regresion.
    if ((any(token in ("pasando", "pasa", "pasar", "pase")
             and "por" in tokens[i + 1:i + 3]
             for i, token in enumerate(tokens))
         or cerca_3(("a",), ("traves",), 1))
            and hay_4(("mejora", "mejoran", "efecto",
                       "influy", "afecta", "ventas",
                       "resultado", "sube", "suben"))
            and "moderacion" not in conceptos
            and not cerca_3(("segun",), ("sea", "sean"), 2)
            and not cerca_3(("depende", "dependen"),
                            ("si",), 2)):
        conceptos.add("mediacion")

    # Mixtos: comparar teniendo en cuenta la sede, centro,
    # hospital, escuela, tienda o grupo de cada fila o
    # persona. Tener en cuenta la edad, el nivel de partida
    # u otra columna que influye sigue en ANCOVA.
    if (cerca_3(("teniendo",), ("cuenta",), 2)
            and hay_4(("sede", "sedes", "centro", "centros",
                       "hospital", "hospitales", "clinica",
                       "escuela", "aula", "aulas", "clase",
                       "tienda", "tiendas", "almacen",
                       "oficina", "delegacion"))
            and ("cada" in tokens
                 or hay_4(("compar", "grupo", "grupos")))):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo"})

    # Porcentaje del total por grupo frente a repartir: el
    # reparto o parte en porcentaje de una medida entre o por
    # grupos, sin importe que asignar segun un peso, es
    # medida de calculo de R. Repartir un gasto u objetivo
    # segun superficie, metros o peso sigue en repartir un
    # total; veces y parte de cada categoria, en frecuencias.
    asignar_1 = hay_4(("superficie", "metros", "metro",
                       "prorrat", "alquiler", "objetivo",
                       "presupuesto")) or cerca_3(
                           ("segun",),
                           ("peso", "tamano", "plantilla"), 3)
    if (hay_4(("porcentual", "porcentaje"))
            and hay_4(("facturacion", "ventas", "ingresos",
                       "gasto", "total", "importe",
                       "cobrado"))
            and ({"por_grupo", "cada_grupo",
                  "segun_grupo"} & conceptos
                 or cerca_3(("entre", "por"),
                            _LEXICO_INTENCION["dimension"], 3))
            and not asignar_1
            and "veces" not in conceptos
            and not cerca_3(("cada",),
                            ("categoria", "estado", "tipo",
                             "valor", "clase"), 2)):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"repartir", "repartir_comun",
             "proporcion_suelta", "agrupacion_clasica"})

    # Contar o totalizar por entidad abierta: numero, cantidad,
    # total, suma o cuantos de algo por una entidad que no es
    # la fila ni una unidad de ratio es agrupacion clasica de
    # Trabajo, aunque la entidad no este en la lista de
    # dimensiones. Media, mediana, porcentaje y percentil por
    # grupo son calculo de R; veces que sale cada categoria,
    # frecuencias; dividir entre horas, la calculadora.
    exclusiones_1 = {
        "unidad", "unidades", "hora", "horas", "fila", "filas",
        "linea", "lineas", "columna", "columnas", "campo",
        "campos", "valor", "valores", "categoria", "estado",
        "tipo", "clase", "forma", "vez", "veces", "euro",
        "euros", "ciento", "cien", "cada", "una", "uno",
        "dia", "dias", "semana", "semanas", "coma", "comas",
        "guion", "barra", "espacio", "separador", "punto"}
    medida_1 = _posiciones(
        tokens, ("numero", "cantidad", "total", "suma",
                 "cuantos", "cuantas", "contar", "conteo"))
    entidad_1 = any(
        tokens[i] == "por" and i + 1 < len(tokens)
        and tokens[i + 1] not in exclusiones_1
        and len(tokens[i + 1]) >= 3
        and any(pos < i and i - pos <= 6 for pos in medida_1)
        for i in range(len(tokens)))
    if (entidad_1
            and "unir_textos" not in conceptos
            and "juntar_en_celda" not in conceptos
            and "calculo" not in conceptos
            and "calculo_fila" not in conceptos
            and "veces" not in conceptos
            and "cada_categoria" not in conceptos
            and not hay_4(("media", "mediana", "promedio",
                           "percentil", "porcentaje",
                           "porcentual", "divid", "necesito",
                           "necesita", "detectar", "ultima",
                           "ultimo", "primera", "primero"))):
        conceptos.add("por_grupo")
        conceptos.add("agrupacion_clasica")

    # Descriptivos sin agrupar: media, mediana, promedio o
    # dispersion de una columna o de unos valores, sin por,
    # cada o segun grupo. Con grupo es agrupar con calculo de
    # R; la media movil de los ultimos periodos, la suya.
    centro_2 = [palabra for palabra in ("media", "mediana",
                                        "promedio",
                                        "percentil",
                                        "dispersion")
                if palabra in tokens]
    grupo_abierto_1 = any(
        token in ("por", "cada", "segun")
        and i + 1 < len(tokens)
        and tokens[i + 1] not in (
            "fila", "filas", "linea", "lineas", "columna",
            "columnas", "campo", "campos", "vez", "veces",
            "ciento", "cien", "ejemplo", "favor")
        and len(tokens[i + 1]) >= 3
        for i, token in enumerate(tokens))
    if (centro_2
            and not ({"por_grupo", "cada_grupo",
                      "segun_grupo"} & conceptos)
            and not grupo_abierto_1
            and (hay_4(("columna", "campo"))
                 or len(centro_2) >= 2
                 or "resumir" in conceptos)
            and not hay_4(("ultimo", "ultimos", "ultima",
                           "ultimas", "movil", "acumul"))):
        conceptos.add("valor_central")
        conceptos.add("resumir_columna")
        conceptos.difference_update(
            {"calculo_grupo", "relacion"})

    # Moverse a la par, a la vez o juntos es covariar entre
    # cantidades, no la dispersion de una columna.
    if (cerca_3(("mueven", "mueve", "muevan"),
                ("par", "vez", "juntos", "juntas"), 3)
            or "cambio_cantidad" in conceptos):
        conceptos.difference_update(
            {"dispersion", "dispersion_llano"})

    # Valor absoluto fila a fila, calculadora de Trabajo
    # banco: quitar o eliminar el signo negativo o el menos
    # dejando la cantidad en positivo en cada fila. Avisar de
    # importes en negativo sigue en comprobar calidad; fuera
    # las filas en negativo, en su pieza. Condicion y valor
    # fijo, piezas vivas, nunca caen en la calculadora.
    if ("columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and cerca_3(("quit", "elimin", "borr", "deja",
                         "dejar", "pon", "poner"),
                        ("signo",), 3)
            and hay_4(("negativo", "negativa", "menos",
                       "positivo", "positiva"))
            and hay_4(("fila", "filas", "linea", "lineas",
                       "cada", "importe", "importes",
                       "saldo", "saldos", "valor",
                       "valores", "columna"))
            and not hay_4(("avis", "comprob", "comprueb",
                           "ninguna", "ningun"))
            and not cerca_3(("fuera", "descart"),
                            ("fila", "filas", "linea",
                             "lineas"), 3)):
        conceptos.add("calculo_fila")
        conceptos.discard("negativo")

    # Condicion con dos polos segun haya o conste algo: marcar
    # o poner una etiqueta si o cuando hay algo y otra si o
    # cuando no. Donde falta un dato poner el anterior o uno
    # fijo, sin segundo polo, sigue en rellenar vacios;
    # predecir con reglas, en el arbol.
    polo_negativo_1 = [i for i, token in enumerate(tokens)
                       if token in ("si", "cuando")
                       and "no" in tokens[i + 1:i + 3]]
    polo_positivo_1 = any(
        token in ("si", "cuando") and i < polo_negativo_1[0]
        for i, token in enumerate(tokens))\
        if polo_negativo_1 else False
    if (hay_4(("marc", "etiquet", "clasific", "escrib"))
            or "pon" in tokens
            or hay_4(("poner", "ponga", "ponl")))\
            and ("si" in tokens or "cuando" in tokens)\
            and (polo_positivo_1
                 or cerca_3(("caso",), ("contrario",), 1)
                 or hay_4(("demas", "restantes")))\
            and hay_4(("hay", "haya", "tiene", "tenga",
                       "consta", "conste", "falta", "gasta",
                       "pasa", "supera", "fecha", "cobro",
                       "ingreso"))\
            and not hay_4(("predec", "predic", "decidir",
                           "conced", "calendario",
                           "laborable", "festivo"))\
            and "arbol_reglas" not in conceptos:
        conceptos.add("columna_condicion")
        conceptos.difference_update(
            {"rellenar_escribe", "grafico_forma"})
    # -- oficio en llano, sin la palabra de la
    # pieza. Las ocho medidas clasicas por grupo a Trabajo y
    # las ocho de calculo a R segun la tabla; el sustantivo de
    # persona, de clave o de tipo no enciende el verbo de la
    # vecina, y el rasgo fino absorbe el espurio. --
    def hay_5(raices):
        return _hay_raiz(tokens, raices)

    def cerca_4(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"i", "token", "hay_5", "cerca_4"}
        }
    )
