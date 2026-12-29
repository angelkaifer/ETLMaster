"""Relaciones y oficio en llano: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _LEXICO_INTENCION, _cerca, _hay_raiz, _posiciones

__all__ = ["aplicar_relaciones_3"]


def aplicar_relaciones_3(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    dimension = contexto.get("dimension")
    # Muchos arboles votando es bosque aleatorio, tambien sin
    # decir bosque.
    if (_hay_raiz(tokens, ("arbol", "arboles"))
            and _hay_raiz(tokens, ("votando", "votan", "vota",
                                   "muchos", "muchas",
                                   "bosque"))):
        conceptos.add("bosque_aleatorio")
    # Difieren mirando a la vez una lista de medidas es MANOVA,
    # tambien sin decir conjunto ni medidas. Comparar una sola
    # medida entre varias zonas a la vez sigue en ANOVA.
    medidas_lista = ("venta", "ventas", "devolucion",
                     "devoluciones", "visita", "visitas",
                     "ingreso", "ingresos", "gasto", "gastos",
                     "cliente", "clientes", "importe",
                     "ticket", "pedido", "pedidos", "cobro",
                     "cobros", "margen")
    n_medidas = len({t for t in tokens
                     if t in medidas_lista})
    if (_cerca(tokens, ("a",), ("vez",), ventana=2)
            and n_medidas >= 3
            and _hay_raiz(tokens, ("difier", "diferencia",
                                   "compar", "distint"))):
        conceptos.add("varias_medidas_manova")
    # Jueces, evaluadores o correctores que puntuan lo mismo y
    # concuerdan o coinciden es acuerdo entre mediciones (ICC).
    if (_hay_raiz(tokens, ("juez", "jueces", "evaluador",
                           "evaluadores", "corrector",
                           "correctores", "examinador",
                           "examinadores"))
            and _hay_raiz(tokens, ("concuerdan", "coinciden",
                                   "acuerdo", "concordancia",
                                   "puntuan", "califican"))):
        conceptos.add("acuerdo_jueces")
        conceptos.discard("concordancia_metodos")
    # Dibujo o grafico para inspeccionar residuos, la
    # distribucion o el ajuste es grafico de diagnostico, no de
    # presentacion.
    if (_hay_raiz(tokens, ("residuo", "residuos"))
            and _hay_raiz(tokens, ("dibuj", "grafic",
                                   "inspeccion", "revis",
                                   "comprob", "ajuste",
                                   "distribucion",
                                   "diagnostico", "tecnico"))):
        conceptos.add("grafico_diagnostico")
    # Dos grupos, turnos o lineas que venden o producen distinto
    # es comparar grupos; la fabrica como lugar no planifica
    # necesidades.
    if ("dos" in tokens
            and _hay_raiz(tokens, ("grupo", "grupos", "turno",
                                   "turnos", "linea", "lineas",
                                   "equipo", "equipos",
                                   "tienda", "tiendas", "sede",
                                   "sedes", "zona", "zonas"))
            and _hay_raiz(tokens, ("distint", "difier",
                                   "diferencia"))):
        conceptos.add("dos_grupos_distinto")
    # Quedarse con los digitos sin las letras, o al reves, es
    # parte del texto. El codigo de barras no es un grafico de
    # barras.
    if (_cerca(tokens, ("codigo",), ("barras",), ventana=2)):
        conceptos.discard("grafico")
        conceptos.discard("grafico_forma")
    if ((_hay_raiz(tokens, ("digito", "digitos", "numero",
                            "numeros"))
         and _hay_raiz(tokens, ("letra", "letras"))
         and _hay_raiz(tokens, ("sin", "fuera", "solo",
                                "qued", "quitar", "quita")))
            and "digitos_manipulados" not in conceptos):
        conceptos.add("parte_del_texto")
    # -- Relaciones: estructura, no frases. --
    # Detectores verbo + objeto derivados de la descripcion de
    # cada pieza, con sinonimos de oficio y objetos abiertos: el
    # llano sin la palabra de la pieza tambien aterriza. El rasgo
    # de la variante fina absorbe el de la madre que la contiene.
    filas_noun_4 = ("fila", "filas", "renglon", "renglones",
                    "registro", "registros", "linea", "lineas",
                    "ficha", "fichas")
    # Solo quiero ver las que cumplen es filtrar, tambien sin
    # quedarse con: ver o querer solo un subconjunto de filas.
    # Solo columnas, solo digitos y primeras filas son otras.
    if (_cerca(tokens, ("solo", "solamente", "unicamente"),
               ("quiero", "ver", "mirar", "mostr", "ensen"),
               ventana=3)
            or _cerca(tokens, ("quiero", "ver"),
                      ("solo", "solamente", "unicamente"),
                      ventana=3))\
            and "columna" not in conceptos\
            and not _hay_raiz(tokens, ("digito", "digitos",
                                       "letra", "letras",
                                       "primera", "primeras")):
        conceptos.add("filtro_fuerte")
    # Donde alguien escribio, venga o aparezca un texto y quiero
    # que ponga, diga o se lea otro es buscar y reemplazar en
    # todo el listado, no redactar texto con cifras.
    if ("donde" in tokens
            and _cerca(tokens, ("donde",),
                       ("escrib", "veng", "aparezc", "dig",
                        "pong", "const", "ponga", "pone", "diga",
                        "dice"), ventana=5)
            and _hay_raiz(tokens, ("ponga", "diga", "lea",
                                   "conste", "poner", "decir")))\
            or (_hay_raiz(tokens, ("cambi", "sustitu"))
                and "por" in tokens
                and _cerca(tokens, ("todo", "toda", "todos",
                                    "todas"),
                           ("listado", "columna", "tabla",
                            "lista"), ventana=3)):
        conceptos.add("buscar_reemplazar")
    # Filas cuyo campo no es un numero, fecha o valor valido y
    # no las quiero en el resultado es quitar filas con errores:
    # numero como tipo esperado no numera filas.
    if (_hay_raiz(tokens, filas_noun_4)
            and _cerca(tokens, ("no",), ("es", "sea", "sean",
                                         "son"), ventana=2)
            and _hay_raiz(tokens, ("numero", "cantidad",
                                   "valor", "fecha", "importe"))
            and _hay_raiz(tokens, ("valido", "valida",
                                   "correcto", "correcta",
                                   "encaj"))
            and (_hay_raiz(tokens, ("fuera", "descart", "apart",
                                    "elimin", "quit", "borr"))
                 or _cerca(tokens, ("no",),
                           ("quiero", "queremos"), ventana=3))):
        conceptos.add("quitar_errores")
        conceptos.discard("numerar_filas")
    # Emparejar nombres o textos escritos de mil maneras con los
    # de mi lista, aunque no coincidan letra a letra, es buscar
    # parecidos, no unir dos tablas por su clave.
    if ((_hay_raiz(tokens, ("emparej", "parec"))
         or _cerca(tokens, ("casar", "casa"), ("con",),
                   ventana=3))
            and _hay_raiz(tokens, ("nombre", "texto", "calle",
                                   "proveedor", "cliente",
                                   "empresa", "direccion"))
            and (_cerca(tokens, ("mil", "varias", "distintas",
                                 "diferentes"),
                        ("maneras", "formas"), ventana=2)
                 or _cerca(tokens, ("letra",), ("letra",),
                           ventana=2)
                 or (_hay_raiz(tokens, ("emparej",))
                     and "no_coincide" in conceptos))
            and not _hay_raiz(tokens, ("segment", "grupo",
                                       "grupos", "habit",
                                       "comport"))):
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"conciliar_dos", "segmentar_variante",
             "parecido_entre", "sin_pareja_llano"})
    # Dos archivos, ficheros u hojas con las mismas columnas en
    # uno solo con todo seguido es apilar, tambien sin decir
    # debajo de otro ni apilar.
    fuentes_1 = _hay_raiz(
        tokens, ("archivo", "archivos", "fichero", "ficheros",
                 "hoja", "hojas", "tabla", "tablas"))
    dos_meses_1 = sum(1 for t in tokens
                      if _hay_raiz([t], _LEXICO_INTENCION[
                          "mes_nombre"])) >= 2
    if (fuentes_1
            and (_cerca(tokens, ("mismas", "mismos", "iguales"),
                        ("columna", "columnas"), ventana=2)
                 or dos_meses_1)
            and (_cerca(tokens, ("uno", "una"),
                        ("solo", "sola"), ventana=1)
                 or _hay_raiz(tokens, ("seguido", "seguida",
                                        "juntos", "debajo",
                                        "apil")))):
        conceptos.add("apilar")
        conceptos.discard("unir_textos")
        conceptos.discard("unir_columnas")
    # Condicion con si y si no es columna segun condicion: el
    # «ha faltado» de la condicion no es un hueco que rellenar.
    # Pero si no hay o no consta un campo y se pone un valor
    # unico, sin segundo polo, es rellenar el hueco.
    hueco_si_no_1 = (
        _cerca(tokens, ("no",),
               ("hay", "consta", "conste", "venga", "viene",
                "tenga", "traiga"), ventana=2)
        or _cerca(tokens, ("si",), ("falta", "falte"),
                  ventana=3))
    n_etiqueta_1 = sum(
        1 for tok in tokens
        if tok in ("ponga", "pone", "diga", "dice", "pon",
                   "escribe", "marca", "senale", "senal"))
    if ("columna_condicion" in conceptos and hueco_si_no_1
            and n_etiqueta_1 < 2
            and "columna" not in conceptos):
        conceptos.discard("columna_condicion")
        conceptos.add("rellenar_escribe")
    elif "columna_condicion" in conceptos:
        conceptos.discard("rellenar_escribe")
    # Todas las filas son de un sitio, campana o grupo y quiero
    # que conste asi, quede escrito igual en cada una o en una
    # columna nueva: valor fijo, pieza viva que gana al hueco.
    if ((_cerca(tokens, ("todas", "todos"),
                filas_noun_4, ventana=3)
         and _cerca(tokens, ("son", "es"), ("de", "del"),
                    ventana=2)
         and _hay_raiz(tokens, ("conste", "consta", "escrito",
                                "escrita", "igual", "columna",
                                "cada")))
            or (_hay_raiz(tokens, ("igual", "mismo", "misma"))
                and _cerca(tokens, ("cada",),
                           ("una", "uno", "fila", "linea"),
                           ventana=2)
                and _hay_raiz(tokens, ("escrito", "escrita",
                                       "conste", "quede",
                                       "qued"))))\
            and "columna_condicion" not in conceptos\
            and not _hay_raiz(
                tokens, ("multiplic", "multipliqu", "divid",
                         "sumar", "restar", "ratio", "margen")):
        conceptos.add("valor_fijo")
    if ("valor_fijo" in conceptos
            and not _hay_raiz(tokens, ("primera", "primeras",
                                       "primeros"))):
        conceptos.discard("primeras_filas")
    # Dos datos juntos en una casilla o columna con un separador
    # y separarlos o partirlos en dos es dividir una columna,
    # no relacion entre cantidades.
    if (_hay_raiz(tokens, ("separ", "part", "divid"))
            and (_cerca(tokens, ("en",), ("dos",), ventana=1)
                 or _hay_raiz(tokens, ("dos",)))
            and _hay_raiz(tokens, ("juntos", "juntas", "guion",
                                   "coma", "separador",
                                   "casilla", "columna",
                                   "espacio"))):
        conceptos.add("partir_texto")
    # Unidades de la misma familia en llano, tambien las de
    # fuera del sistema metrico que la gente cuenta: vienen en
    # una y se necesitan en otra es convertir unidades.
    unidades_2 = ("kilo", "gramo", "litro", "metro", "tonelada",
                  "centimetro", "milimetro", "kilometro",
                  "hectarea", "minuto", "hora", "segundo",
                  "milla", "yarda", "pie", "pies", "pulgada",
                  "libra", "onza", "galon", "kilovat")
    en_unidad_1 = [i for i, t in enumerate(tokens)
                   if t == "en"
                   and _hay_raiz(tokens[i + 1:i + 2],
                                 unidades_2)]
    distintas_1 = {t for t in tokens
                   if _hay_raiz([t], unidades_2)}
    de_a_1 = any(
        tokens[i] == "de"
        and _hay_raiz(tokens[i + 1:i + 2], unidades_2)
        and any(tokens[j] == "a"
                and _hay_raiz(tokens[j + 1:j + 2], unidades_2)
                for j in range(i + 2, len(tokens)))
        for i in range(len(tokens)))
    if ((len(en_unidad_1) >= 2
         and _hay_raiz(tokens, ("viene", "vienen", "pide",
                                "piden", "necesito",
                                "necesita", "quiero",
                                "pasa", "pasar", "convert",
                                "convier", "ficha",
                                "etiqueta", "necesitamos")))
            or (len(distintas_1) >= 2 and de_a_1
                and _hay_raiz(tokens, ("pasa", "pasar",
                                       "convert", "convier",
                                       "quiero", "necesito"))))\
            and "calculo_fila" not in conceptos:
        conceptos.add("convertir_unidades")
        conceptos.discard("calculo_fila")
    # Columna o campo que no debe, no quiero o no tiene que
    # salir, aparecer o verse en el archivo que mando fuera es
    # eliminar columnas, tambien sin decir quitar.
    if ("columna" in conceptos
            and _cerca(tokens, ("no",),
                       ("debe", "quiero", "queremos", "tiene",
                        "salga", "salir", "aparezca",
                        "aparecer", "vea", "verse", "conste"),
                       ventana=3)
            and _hay_raiz(tokens, ("salir", "salga", "aparecer",
                                   "aparezca", "verse",
                                   "vea", "fuera", "archivo",
                                   "export"))):
        conceptos.add("eliminar_columna")
    # Girar con linea o renglon como fila: columna por cada
    # dimension a linea por cada una, y al reves. El orden de
    # nombrar columna y linea manda el sentido.
    pos_columna_2 = _posiciones(tokens, ("columna", "columnas"))
    pos_linea_1 = _posiciones(
        tokens, ("fila", "filas", "linea", "lineas",
                 "renglon", "renglones"))
    if (pos_columna_2 and pos_linea_1
            and "combinacion" not in " ".join(tokens)
            and "combinaciones" not in tokens
            and _cerca(tokens, ("columna", "columnas"),
                       ("por", "para"), ventana=2)
            and _cerca(tokens,
                       ("fila", "filas", "linea", "lineas",
                        "renglon", "renglones"),
                       ("por", "para"), ventana=2)):
        if pos_columna_2[0] < pos_linea_1[0]:
            conceptos.add("columnas_a_filas")
        else:
            conceptos.add("filas_a_columnas")
    # Total o calculo en cada una de las dimensiones, con la
    # dimension mas lejos tras «cada una de mis tres...»: el
    # grupo es estructural aunque la ventana corta no lo vea.
    cada_una_1 = any(
        tokens[i] == "cada"
        and tokens[i + 1:i + 2] in (["una"], ["uno"])
        and tokens[i + 2:i + 3] == ["de"]
        and _hay_raiz(tokens[i + 3:i + 7], dimension)
        for i in range(len(tokens)))
    if (cada_una_1
            and ("total_clasico" in conceptos
                 or "calculo" in conceptos)):
        conceptos.add("cada_grupo")
        if "total_clasico" in conceptos:
            conceptos.add("agrupacion_clasica")
        if "calculo" in conceptos:
            conceptos.add("calculo_grupo")
    # Numero o cantidad de algo por dimension es contar por
    # grupo, agrupacion clasica de Trabajo.
    if (_hay_raiz(tokens, ("numero", "cantidad", "total",
                           "cuantos", "cuantas"))
            and "por_grupo" in conceptos):
        conceptos.add("agrupacion_clasica")
    # Para cada persona o grupo conserva unicamente su visita,
    # compra o ficha mas nueva, mas reciente o ultima: ultima
    # fila de cada grupo, sea el sustantivo que sea. Ordenar de
    # reciente a antigua sigue ordenando.
    if ("cada" in conceptos
            and _hay_raiz(tokens, ("conserva", "conservar",
                                   "qued", "unicamente",
                                   "solo", "sola", "deja"))
            and (_cerca(tokens, ("mas",),
                        ("nueva", "nuevo", "reciente",
                         "antigua", "antiguo"), ventana=1)
                 or _hay_raiz(tokens, ("ultima", "ultimo",
                                        "reciente")))
            and "direccion_orden" not in conceptos
            and "parte_del_texto" not in conceptos
            and not _hay_raiz(tokens, ("digito", "digitos",
                                       "letra", "letras",
                                       "caracter",
                                       "caracteres"))):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
    # El mismo resumen, informe o calculo por separado para
    # cada grupo es repetir pasos por cada uno, no agrupar.
    if (_hay_raiz(tokens, ("mismo", "misma"))
            and _hay_raiz(tokens, ("resumen", "informe",
                                   "calculo", "pasos",
                                   "analisis", "cierre"))
            and ("cada" in conceptos
                 or _cerca(tokens, ("por",), ("separado",),
                           ventana=1))):
        conceptos.add("repetir_cierre")
    # Muchas medidas, columnas o variables resumidas o
    # reducidas en unas pocas que recojan casi todo es PCA;
    # preguntas de una encuesta en unos pocos temas o factores
    # ocultos es analisis factorial. Agrupar filas por grupo
    # no resume columnas ni descubre temas.
    if (_hay_raiz(tokens, ("medida", "medidas", "columna",
                           "columnas", "variable",
                           "variables"))
            and _hay_raiz(tokens, ("resum", "reduc",
                                   "condens"))
            and _hay_raiz(tokens, ("pocas", "pocos",
                                   "componente",
                                   "componentes"))):
        conceptos.add("componentes_pca")
    if ((_hay_raiz(tokens, ("pregunta", "preguntas", "item",
                            "items", "respuesta",
                            "respuestas", "encuesta",
                            "cuestionario"))
         and _hay_raiz(tokens, ("tema", "temas", "factor",
                                "factores"))
         and _hay_raiz(tokens, ("oculto", "ocultos",
                                "latente", "latentes",
                                "agrupan", "descubrir",
                                "descubran")))):
        conceptos.add("factorial")
        conceptos.discard("componentes_pca")
    # Esperaba la mitad, un tercio o un porcentaje y encaja o
    # no lo observado es contrastar una proporcion con lo
    # esperado, tambien sin decir proporcion.
    if (_hay_raiz(tokens, ("esperaba", "esperado", "esperada",
                           "espero", "previsto"))
            or _cerca(tokens, ("contaba",), ("con",),
                      ventana=1))\
            and _hay_raiz(tokens, ("mitad", "tercio", "cuarto",
                                   "porcentaje",
                                   "proporcion", "ciento"))\
            and _hay_raiz(tokens, ("encaja", "observado",
                                   "observada", "verdad",
                                   "difiere"))\
            and not _hay_raiz(tokens, ("intervalo", "rango")):
        conceptos.add("proporcion_esperada")
    # Cruzar una categoria con un si o no, o con otra categoria,
    # y si estan relacionados o dependen es contingencia, no
    # correlacion entre cantidades.
    if (_hay_raiz(tokens, ("cruz",))
            and _hay_raiz(tokens, ("relacion", "depend",
                                   "asociac", "asociad"))
            and _hay_raiz(tokens, ("canal", "categoria",
                                   "forma", "tipo", "grupo",
                                   "turno", "si", "no"))):
        conceptos.add("tabla_cruzada")
    # Pasa el efecto por ahi, por medio o a traves de otra, y
    # mejorar un resultado porque antes mejora el paso intermedio
    # es mediacion, no regresion a secas.
    if ((_hay_raiz(tokens, ("pasa", "pasando"))
         and _hay_raiz(tokens, ("efecto",))
         and _cerca(tokens, ("por",),
                    ("ahi", "medio", "traves", "otra",
                     "tercera"), ventana=2))
            or ("porque" in tokens
                and "antes" in conceptos
                and sum(1 for t in tokens
                        if _hay_raiz([t], ("mejora", "mejoran",
                                           "afecta",
                                           "influye"))) >= 2)):
        conceptos.add("mediacion")
    # Reglas sencillas de si o no para decidir, conceder o
    # clasificar es arbol de decision, tambien sin predecir.
    if (_hay_raiz(tokens, ("regla", "reglas"))
            and ((_cerca(tokens, ("si",), ("no",), ventana=2)
                  and _hay_raiz(tokens, ("decidir", "decida",
                                         "conced", "acept",
                                         "aprob", "clasific",
                                         "predic", "anticip")))
                 or _hay_raiz(tokens, ("decidir", "conceder",
                                        "clasificar")))):
        conceptos.add("arbol_reglas")
    # Preguntas de un cuestionario o escala que miden bien lo
    # mismo, o cada una va por su lado, es fiabilidad de la
    # escala. Temas ocultos sigue en factorial.
    if ("factorial" not in conceptos
            and _hay_raiz(tokens, ("pregunta", "preguntas",
                                   "item", "items",
                                   "cuestionario", "escala",
                                   "encuesta"))
            and ((_hay_raiz(tokens, ("miden", "mide"))
                  and _hay_raiz(tokens, ("mismo", "misma",
                                         "bien")))
                 or _hay_raiz(tokens, ("fiabil", "coheren",
                                        "cronbach")))):
        conceptos.add("escala_mide")
    # Tardar mas de las horas o dias prometidos, o superar el
    # plazo u objetivo marcado, es comparar contra una
    # referencia, no calcular dias entre fechas.
    if ((_hay_raiz(tokens, ("prometid", "prometida",
                            "prometidas", "prometido"))
         and _hay_raiz(tokens, ("mas", "menos", "tard",
                                "hora", "horas", "dia",
                                "dias", "plazo")))
            or (_hay_raiz(tokens, ("superar", "supera",
                                   "pasar", "pasa"))
                and _hay_raiz(tokens, ("plazo", "objetivo",
                                       "meta", "limite")))):
        conceptos.add("contra_referencia")
        conceptos.discard("dias_entre")
    # Comparar grupos teniendo en cuenta el punto de partida,
    # la nota o el nivel con el que partia cada uno, o otra
    # columna que influye, es ANCOVA. Dentro de una sede, clase
    # o centro sigue en mixtos.
    if ((_cerca(tokens, ("teniendo",), ("cuenta",), ventana=2)
         or _hay_raiz(tokens, ("ajustando", "descontando",
                               "corrigiendo")))
            and _hay_raiz(tokens, ("nota", "nivel", "partida",
                                   "partia", "partian",
                                   "inicial", "previa",
                                   "previo", "cartera",
                                   "columna", "variable",
                                   "edad", "ingreso",
                                   "ingresos"))
            and not _cerca(tokens, ("dentro",),
                           ("sede", "centro", "clase",
                            "escuela", "hospital", "tienda"),
                           ventana=3)):
        conceptos.add("ajustar_ancova")
    # El aparato nuevo y el de siempre, u otro metodo, que miden
    # o pesan lo mismo o uno se desvia del otro es Bland-Altman,
    # tambien sin decir dos aparatos. Jueces y escala, aparte.
    if ((_hay_raiz(tokens, ("miden", "pesan", "marcan",
                            "dan", "mide", "pesa"))
         and _hay_raiz(tokens, ("mismo", "misma")))
            or (_hay_raiz(tokens, ("desvia", "desvian"))
                and _hay_raiz(tokens, ("otro", "otra",
                                       "siempre"))))\
            and _hay_raiz(tokens, ("nuevo", "nueva", "antiguo",
                                   "antigua", "siempre",
                                   "otro", "otra", "dos",
                                   "ambos", "ambas"))\
            and not _hay_raiz(tokens, ("juez", "jueces",
                                       "evaluador",
                                       "corrector",
                                       "pregunta",
                                       "cuestionario",
                                       "escala")):
        conceptos.add("concordancia_metodos")
        conceptos.discard("acuerdo_jueces")
    # Por ciento o proporcion antes y despues en las mismas
    # personas es McNemar: su rasgo absorbe el antes y despues
    # generico de la pieza madre.
    if ("antes" in conceptos and "despues" in conceptos
            and (_cerca(tokens, ("por",), ("ciento",),
                        ventana=1)
                 or _hay_raiz(tokens, ("porcentaje",
                                       "proporcion")))
            and _hay_raiz(tokens, ("mismo", "misma",
                                   "mismos", "mismas"))):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos"})
    # Quedarse unicamente con unas columnas y ponerles nombres
    # mas claros es seleccionar y renombrar, no filtrar filas.
    if (_cerca(tokens, ("solo", "sola", "solamente",
                        "unicamente"),
               ("columna", "columnas"), ventana=4)
            and _hay_raiz(tokens, ("qued", "deja", "dejame",
                                   "quiero", "eleg",
                                   "elig"))):
        conceptos.add("elegir_columnas")
        conceptos.discard("filtro_fuerte")
        if _hay_raiz(tokens, ("nombre", "nombres", "titulo")):
            conceptos.add("renombrar_columna")
    # Calculo fila a fila en llano: cantidad por precio o
    # tarifa, y margen o beneficio como lo cobrado o facturado
    # menos lo que costo, en cada pedido, venta o linea, es la
    # calculadora, en Trabajo. Condicion y valor fijo,
    # piezas vivas, no caen en la calculadora.
    cantidad_1 = ("kilo", "kilos", "unidad", "unidades",
                  "cantidad", "hora", "horas", "litro",
                  "litros", "metro", "metros", "caja",
                  "cajas")
    if ("columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and "convertir_unidades" not in conceptos):
        if (_cerca(tokens, cantidad_1, ("por",), ventana=2)
                and _hay_raiz(tokens, ("precio", "tarifa",
                                       "coste", "costo"))):
            conceptos.add("precio_cantidad")
            conceptos.add("calculo_fila")
        if (_hay_raiz(tokens, ("margen", "beneficio"))
                and _hay_raiz(tokens, ("cobrado", "cobrada",
                                       "facturado",
                                       "ingresado", "precio",
                                       "vendido"))
                and "menos" in tokens
                and _hay_raiz(tokens, ("coste", "costo",
                                       "gasto", "material",
                                       "mercancia"))):
            conceptos.add("margen_resta")
            conceptos.add("calculo_fila")
    # -- oficio en llano, sin la palabra de la
    # pieza. Cada detector es verbo + objeto abierto y la
    # vecina ladrona pierde por penalizacion cruzada o porque
    # el rasgo fino absorbe el generico que la hacia ganar. --
    def hay_1(raices):
        return _hay_raiz(tokens, raices)

    # Columna segun condicion sin decir columna ni condicion:
    # segun/si/donde/cuando una cantidad o categoria, etiquetar
    # o marcar en dos clases (pequena o grande, revisar y vale
    # en las demas, etiqueta distinta con mi regla o limite).
    # Predecir o decidir con reglas es arbol; rellenar un hueco
    # con un solo valor y reemplazar donde ponga X, aparte.
    etiqueta_1 = hay_1(("etiquet", "marc", "clasific", "senal",
                        "pon", "poner", "ponga", "pongan", "diga",
                        "digan", "escrib", "apunta"))
    dos_ramas_1 = sum(
        1 for token in tokens if _hay_raiz(
            [token], ("pon", "poner", "ponga", "pongan",
                      "diga", "digan", "etiquet", "marc")))
    dos_clases_1 = (
        (_cerca(tokens, ("si",), ("no",), ventana=2)
         and (dos_ramas_1 >= 2
              or hay_1(("limite", "tope", "corte",
                        "umbral"))))
        or _cerca(tokens, ("caso",), ("contrario",), ventana=1)
        or hay_1(("demas", "restantes", "distinta", "distinto",
                  "contrario"))
        or ("o" in tokens and hay_1(
            ("limite", "tope", "corte", "umbral", "regla",
             "reglas", "segun", "si"))))
    condicion_1 = (
        etiqueta_1 and dos_clases_1
        and (hay_1(("segun", "donde", "cuando", "dependiendo",
                    "limite", "tope", "corte", "umbral", "regla",
                    "reglas"))
             or "si" in tokens)
        and not hay_1(("predec", "predic", "decidir", "conced",
                       "credito", "acept", "aprob"))
        and not hay_1(("calendario", "laborable", "laborables",
                       "festivo", "festivos"))
        and "arbol_reglas" not in conceptos)
    if condicion_1:
        conceptos.add("columna_condicion")
        conceptos.discard("rellenar_escribe")
        if not hay_1(("barra", "barras", "grafic", "histogram",
                      "dibuj", "pinta", "pinte")):
            conceptos.discard("grafico_forma")

    # Valor fijo: el mismo valor repetido, igual o que conste
    # en todas las lineas, filas o facturas, tambien sin decir
    # columna nueva. El repetido que sobra y se deja uno es
    # quitar repetidos, no valor fijo.
    if ("columna_condicion" not in conceptos
            and hay_1(("mismo", "misma"))
            and hay_1(("todas", "todos", "cada"))
            and hay_1(("repetid", "igual", "conste", "aparezc",
                       "lleven", "digan", "ponga", "pon",
                       "anad", "columna", "linea", "lineas",
                       "fila", "filas", "factura", "facturas"))
            and not _cerca(tokens, ("deja", "qued", "quede"),
                           ("uno", "una", "sola", "solo"),
                           ventana=3)
            and not hay_1(("sobr", "duplic"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno"})

    # Calculo aritmetico fila a fila, calculadora de Trabajo sin
    # decidir banco: sumar, restar, multiplicar o dividir
    # entre columnas o con constante en cada linea, porcentaje
    # o impuesto sobre una columna, potencia y raiz por fila.
    # Condicion y valor fijo, piezas vivas, nunca caen aqui;
    # agrupar por grupo, redondear, numerar, convertir
    # unidades, coste de receta y fechas, aparte.
    en_cada_fila_1 = (
        _cerca(tokens, ("cada",),
               ("linea", "lineas", "fila", "filas", "pedido",
                "venta", "articulo", "producto", "compra",
                "medida", "registro", "factura"), ventana=2)
        or hay_1(("propia", "propio"))
        and hay_1(("linea", "fila")))
    operacion_1 = hay_1(("suma", "sumar", "sumando", "resta",
                         "restar", "restando", "multiplic",
                         "divid", "anade", "anadir", "anadido",
                         "descuenta", "descontando"))
    dos_objetos_1 = (
        "y" in tokens or "al" in tokens or "entre" in tokens
        or hay_1(("importe", "precio", "base", "coste",
                  "descuento", "envio", "transporte")))
    impuesto_1 = (
        hay_1(("iva", "impuesto", "impuestos"))
        and hay_1(("precio", "importe", "base", "incluido",
                   "incluida", "anadid", "cada", "sin", "con")))
    porcentaje_fila_1 = (
        (_cerca(tokens, ("por",), ("ciento",), ventana=1)
         or hay_1(("porcentaje", "comision", "recargo")))
        and hay_1(("importe", "precio", "base", "venta",
                   "factura", "comision", "recargo"))
        and en_cada_fila_1
        and not hay_1(("total", "norma", "normas", "regla",
                       "reglas", "maximo", "maxima")))
    potencia_1 = (
        (hay_1(("eleva", "elevar", "elevado", "potencia",
                "cuadrado", "cubo", "raiz"))
         and (en_cada_fila_1 or hay_1(("cada", "medida",
                                       "columna", "valor"))))
        or _cerca(tokens, ("raiz",), ("cuadrada",), ventana=1))
    if ("columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and "convertir_unidades" not in conceptos
            and "coste_receta" not in conceptos
            and "traer_dato" not in conceptos
            and not _cerca(tokens, ("sin", "no"),
                           ("multiplic", "sumar", "restar",
                            "dividir"), ventana=2)
            and not (hay_1(("fecha", "fechas"))
                     and hay_1(("dia", "dias", "mes", "meses")))
            and (impuesto_1 or porcentaje_fila_1 or potencia_1
                 or (operacion_1 and en_cada_fila_1
                     and dos_objetos_1
                     and not hay_1(("acumul", "movil"))))):
        conceptos.add("calculo_fila")
        if potencia_1 or impuesto_1:
            conceptos.discard("atipico")
            conceptos.discard("dispersion_llano")

    # Cambiar el tipo: viene como texto, cifra o fecha y tiene
    # que comportarse o pasar a ser otra clase de dato. La
    # frase escrita con huecos para cifras es otra pieza.
    if (hay_1(("como",))
            and hay_1(("texto", "cifra", "cifras", "numero",
                       "numeros", "fecha", "fechas"))
            and hay_1(("comporte", "comporta", "sea", "sean",
                       "necesito", "necesita", "quiero", "viene",
                       "vienen", "guardad", "pierdan", "cero",
                       "sumarlos", "sumarlas"))):
        conceptos.add("como_texto")
        if not hay_1(("frase", "hueco", "huecos", "redact",
                      "parrafo", "informe")):
            conceptos.discard("texto_con_cifras")

    # Quitar filas con errores: eliminar o descartar lineas
    # con valores imposibles, invalidos o que no existen para
    # su clase de dato. Ver las apartadas y su motivo, aparte.
    if ("ver_errores" not in conceptos
            and hay_1(("elimin", "descart", "quit", "sacar",
                       "saca", "fuera", "borr"))
            and hay_1(("linea", "lineas", "fila", "filas",
                       "ficha", "fichas", "registro",
                       "registros"))
            and hay_1(("imposib", "invalid", "error", "errores",
                       "clase", "tipo", "exista", "existen",
                       "valido", "valida", "correcto",
                       "correcta"))):
        conceptos.add("quitar_errores")

    # Comprobar calidad: mis normas o reglas de negocio que se
    # revisan, se cumplen o se incumplen, con maximo, plazo u
    # obligatorio. El maximo de la norma no agrupa por grupo.
    if (hay_1(("norma", "normas", "regla", "reglas"))
            and hay_1(("negocio", "revis", "cumpl", "incumpl",
                       "rompe", "rompen", "maximo", "maxima",
                       "obligatorio", "obligatoria", "nunca",
                       "siempre", "plazo"))
            and not hay_1(("predec", "decidir", "conced",
                           "credito"))):
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            {"extremo_grupo", "por_grupo", "arbol_reglas"})

    # Filas sin pareja: los de mi lista que no tienen, no han
    # hecho o no han salido en ninguna compra, venta o pedido
    # de la otra. Sin firmar o sin cobrar sigue en filtrar.
    if (hay_1(("ninguna", "ningun", "ninguno"))
            and hay_1(("compra", "compras", "venta", "ventas",
                       "pedido", "pedidos", "pareja", "salido",
                       "aparec", "cobro", "pago"))
            and hay_1(("otra", "otro", "lista", "catalogo",
                       "trimestre", "ano", "clientes",
                       "articulos"))
            and not hay_1(("firmar", "firmado", "cobrar",
                           "pagar"))):
        conceptos.add("sin_pareja_llano")

    # Generar esperadas: la rejilla o todas las combinaciones
    # de cada dimension con cada otra, aunque no haya habido
    # ventas, lo que deberia existir. Cruzar dos listas por
    # clave y cruzar categorias relacionadas, aparte.
    if (hay_1(("rejilla", "combinacion", "combinaciones"))
            or (_cerca(tokens, ("cruza", "cruzar", "cruzando"),
                       ("cada",), ventana=2)
                and tokens.count("cada") >= 2)
            or (_cerca(tokens, ("deberia", "deberian"),
                       ("existir", "estar"), ventana=2)
                and hay_1(("cada", "combinacion",
                           "rejilla")))):
        if "tabla_cruzada" not in conceptos:
            conceptos.add("generar_esperadas")

    # Volcar en destino absorbe el giro y el renombrar de
    # paso: encajar cada dato en su columna de destino aunque
    # se llamen distinto no gira la tabla ni renombra nada.
    if "volcar_destino" in conceptos:
        conceptos.difference_update(
            {"filas_a_columnas", "renombrar_columna",
             "elegir_columnas", "grafico_forma"})

    # Unir columnas frente a dividir una: juntar o pegar dos
    # campos en uno solo, separados por lo que sea, une;
    # partir o separar un campo pegado en dos, divide.
    if (hay_1(("juntar", "junta", "pega", "pegar", "unir",
               "une", "unirlos", "juntarlos"))
            and hay_1(("una", "unico", "unica", "solo", "sola"))
            and hay_1(("columna", "campo", "casilla"))
            and not hay_1(("tabla", "tablas", "lista",
                           "listas"))):
        conceptos.add("unir_textos")
        conceptos.difference_update(
            {"partir_texto", "renombrar_columna",
             "elegir_columnas"})
    if (hay_1(("partir", "partirlo", "partirla", "separar",
               "separarlos", "separarlas", "dividir"))
            and _cerca(tokens, ("en",), ("dos",), ventana=1)
            and hay_1(("pegad", "juntos", "juntas", "trae",
                       "traen", "guion", "barra", "columna",
                       "campo"))):
        conceptos.add("partir_texto")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas"})
        if not hay_1(("grafic", "dibuj")):
            conceptos.discard("grafico_forma")
            conceptos.discard("grafico")

    # Eliminar una columna que sobra, entera, sin tocar las
    # lineas. Quitar filas y quedarse solo con columnas,
    # aparte.
    if (hay_1(("columna", "campo"))
            and (hay_1(("sobr",))
                 or _cerca(tokens,
                           ("quit", "borr", "elimin", "suprim"),
                           ("columna", "campo"), ventana=3)
                 or _cerca(tokens, ("columna", "campo"),
                           ("quit", "borr", "elimin",
                            "suprim", "entera", "entero"),
                           ventana=4))
            and "columna_nueva" not in conceptos
            and "quitar_errores" not in conceptos
            and not hay_1(("anad", "nueva", "nuevo"))
            and not _cerca(tokens, ("solo", "sola"),
                           ("columna", "columnas"), ventana=3)):
        conceptos.add("eliminar_columna")

    # Filas a columnas sin decir linea por: ver los meses o
    # trimestres como columnas, una columna por cada uno,
    # viniendo cada uno en una fila. Pintar en columnas para
    # ensenar es grafico, no giro.
    if ((_cerca(tokens, ("como",), ("columna", "columnas"),
                ventana=1)
         or _cerca(tokens, ("columna", "columnas"),
                   ("por", "para"), ventana=2))
            and hay_1(("fila", "filas", "linea", "lineas",
                       "cada", "mes", "meses", "trimestre",
                       "trimestres"))
            and "columnas_a_filas" not in conceptos
            and not _cerca(tokens, ("como",),
                           ("fila", "filas"), ventana=1)
            and not hay_1(("pinta", "pinte", "dibuj", "barra",
                           "barras", "grafic"))):
        conceptos.add("filas_a_columnas")
        conceptos.discard("grafico_forma")
        conceptos.discard("agrupacion_clasica")

    # Historico de cambios: copias o fotos repetidas de una
    # tarifa y que precio tuvo cada articulo en cada tramo de
    # fechas o de vigencia. Traer el valor en vigor en una
    # fecha y buscar un dato en otra lista, aparte.
    if ((hay_1(("copias", "fotos", "historia", "historico"))
         and hay_1(("semanal", "semanales", "lunes", "tramo",
                    "tramos", "vigencia", "tuvo", "fecha",
                    "fechas", "precio", "tarifa",
                    "repetid")))
            or (hay_1(("tramo", "tramos", "vigencia"))
                and hay_1(("precio", "tarifa", "articulo",
                           "fecha", "fechas")))):
        conceptos.add("historico_cambios")
        conceptos.discard("traer_dato")

    # Elegir tabla de partida: escoger o empezar el analisis
    # desde la tabla ya preparada, limpia o guardada. Elegir
    # columnas y duplicar la tabla, aparte.
    if (hay_1(("tabla", "tablas"))
            and hay_1(("escog", "eleg", "empezar", "empiezo",
                       "partir", "partida", "preparad",
                       "limpia", "limpio", "guardad"))
            and hay_1(("analisis", "partida", "preparad",
                       "limpia", "guardad", "punto", "uso",
                       "usar"))
            and not hay_1(("columna", "columnas", "duplic",
                           "copia"))):
        conceptos.add("elegir_tabla_r")

    # Factorial frente a PCA: preguntas, respuestas o encuesta
    # resumidas en unos pocos factores es factorial aunque
    # diga resumir en pocas; muchas medidas en componentes,
    # PCA. El rasgo fino retira el de la vecina.
    if (hay_1(("pregunta", "preguntas", "respuesta",
               "respuestas", "encuesta", "cuestionario",
               "item", "items"))
            and hay_1(("factor", "factores"))):
        conceptos.add("factorial")
        conceptos.discard("componentes_pca")

    # Moderacion: la relacion o el efecto cambia, es distinto
    # o no es el mismo segun una tercera cosa o entre dos
    # contextos. Dos cantidades a la par sin tercera, aparte.
    if (hay_1(("relacion", "efecto"))
            and hay_1(("cambia", "cambian", "distinta",
                       "distinto", "depende", "misma", "mismo"))
            and (hay_1(("segun", "tercera", "canal", "zona",
                        "grupo", "edad", "tienda", "web",
                        "fisica", "nuevo", "siempre"))
                 or _cerca(tokens, ("en",), ("que",),
                           ventana=4))):
        conceptos.add("moderacion")
        conceptos.discard("relacion")

    # Mediacion: mejora o sube el resultado porque primero o
    # antes mejora el paso intermedio, o lo hace porque sube
    # otra cosa. Cuanto explica cada columna, aparte.
    if ("porque" in tokens
            and (hay_1(("primero", "antes"))
                 or _cerca(tokens, ("lo",), ("hace",),
                           ventana=1))
            and hay_1(("mejora", "mejoran", "sube", "suben",
                       "atrae", "aumenta", "crece", "influye"))):
        conceptos.add("mediacion")

    # Fiabilidad de escala: preguntas o cuestionario que
    # forman una escala fiable o miden lo mismo como conjunto.
    if (hay_1(("pregunta", "preguntas", "cuestionario",
               "escala", "encuesta", "item", "items"))
            and hay_1(("fiabl", "fiabil", "forman", "forma",
                       "coheren", "cronbach", "conjunto"))
            and "factorial" not in conceptos):
        conceptos.add("escala_mide")

    # Equivalencia TOST: dan lo mismo o son equivalentes a
    # efectos practicos dentro del margen que acepto o tolero,
    # sin dos aparatos que miden lo mismo. Eso ultimo y los
    # jueces que concuerdan, aparte.
    if (hay_1(("equivalen", "practicos", "practicas"))
            or (_cerca(tokens, ("lo",), ("mismo",), ventana=1)
                and hay_1(("margen", "acepto", "acepta",
                           "tolero", "tolera", "dentro"))))\
            and hay_1(("margen", "practicos", "practicas",
                       "acepto", "tolero", "equivalen"))\
            and not hay_1(("aparato", "aparatos", "miden",
                           "pesan", "marcan", "juez", "jueces",
                           "tensiometro", "bascula")):
        conceptos.add("equivalencia_tost")
        conceptos.discard("concordancia_metodos")

    # Potencia: cuantos clientes, personas o casos necesito o
    # hay que reclutar para detectar una mejora o diferencia.
    # Cuantas facturas revisar en la auditoria, aparte.
    if ("auditoria" not in conceptos
            and hay_1(("cuantos", "cuantas", "cuanta", "cuanto"))
            and hay_1(("necesito", "necesita", "necesitamos",
                       "reclutar", "encuest", "muestra",
                       "estudio"))
            and hay_1(("detectar", "detect", "diferencia",
                       "mejora", "efecto", "note", "notar",
                       "seguridad"))
            and not hay_1(("factura", "facturas", "revisar",
                           "auditar"))):
        conceptos.add("tamano_muestra")

    # Grafico de diagnostico: residuos del modelo o
    # diagnosticar el modelo, tambien sin decir grafico.
    if (hay_1(("residuo", "residuos"))
            and hay_1(("modelo", "diagnost", "grafico",
                       "dispersion", "recta"))):
        conceptos.add("grafico_diagnostico")

    # Comparar dos grupos: uno vende, factura o rinde distinto
    # que el otro, comprobando supuestos o si es azar. Ordenar
    # de nuevo a antiguo o de mayor a menor, aparte.
    if (hay_1(("distinto", "distinta", "diferente",
               "diferentes", "difiere", "difieren"))
            and hay_1(("que", "entre", "supuesto", "supuestos",
                       "azar", "verdad"))
            and hay_1(("vende", "venden", "factura", "facturan",
                       "gasta", "gastan", "rinde", "rinden",
                       "supuesto", "supuestos", "tienda",
                       "sede", "grupo", "grupos", "turno"))
            and "mas_de_dos_grupos" not in conceptos
            and not hay_1(("relacion", "efecto", "segun",
                           "alguno", "alguna", "parejas"))):
        conceptos.add("dos_grupos_distinto")
        if not hay_1(("ordena", "ordenar", "ordenados",
                      "mayor", "menor")):
            conceptos.discard("direccion_orden")

    # Mi codigo R: programarlo o escribirlo yo mismo en R, con
    # mi propio script. Mi codigo Python, aparte.
    if ("r" in tokens
            and hay_1(("program", "escrib", "script", "codigo"))
            and hay_1(("yo", "mismo", "misma", "propio",
                       "propia", "especial"))
            and not hay_1(("python",))):
        conceptos.add("codigo_r")

    # Descriptivos sin separar por grupo: media, mediana o
    # promedio y valor central de todo junto, sin partir por
    # sede o tienda. Con grupo es agrupar con calculo de R.
    if _cerca(tokens, ("sin",),
              ("partir", "separar", "agrupar", "dividir"),
              ventana=2):
        conceptos.add("sin_separar")
        conceptos.difference_update(
            {"por_grupo", "cada_grupo", "segun_grupo"})
    centro_1 = (
        hay_1(("media", "mediana", "promedio"))
        or _cerca(tokens, ("valor",), ("central",), ventana=1))
    if (centro_1
            and ("sin_separar" in conceptos
                 or hay_1(("juntos", "juntas", "junto", "junta",
                           "conjunto", "todos", "todas"))
                 and not ({"por_grupo", "cada_grupo",
                            "segun_grupo"} & conceptos))):
        conceptos.add("valor_central")
        conceptos.difference_update(
            {"calculo_grupo", "por_grupo", "cada_grupo",
             "segun_grupo", "relacion",
             "valor_central_grupo"})
    # -- oficio en llano, sin la palabra de la
    # pieza, y trampas de raiz retiradas por contexto. Cada
    # detector es verbo + objeto abierto; la vecina ladrona
    # pierde por penalizacion cruzada o porque el rasgo fino
    # absorbe el generico que la hacia ganar. --
    def hay_2(raices):
        return _hay_raiz(tokens, raices)

    def cerca_1(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    # Trampas de raiz: el movil que es telefono no es media
    # movil; a mano no es de la mano; por debajo del cual no
    # es apilar una tabla bajo otra.
    if hay_2(("movil",)) and not hay_2(
            ("media", "promedio", "ultimos", "ultimas",
             "acumul")):
        conceptos.difference_update(
            {"acumulado", "media_movil"})
    if (_cerca(tokens, ("a",), ("mano",), ventana=1)
            and not _cerca(tokens, ("de",), ("mano",),
                           ventana=2)
            and not hay_2(("correl", "ligad", "vincul",
                           "asociad", "relacion"))):
        conceptos.discard("relacion")
    if _cerca(tokens, ("debajo",), ("cual",), ventana=2):
        conceptos.discard("apilar")

    # Filtrar por estado en llano: solo o unicamente me
    # interesan, importan o quiero ver los que estan en un
    # estado. Quedarse solo con columnas y las primeras
    # filas, aparte.
    if (hay_2(("solo", "sola", "solamente", "unicamente"))
            and hay_2(("interes", "import", "quiero", "ver",
                       "ensen", "mostr", "qued", "deja",
                       "valen", "sirven"))
            and (_cerca(tokens, ("los", "las"), ("que",),
                        ventana=1)
                 or hay_2(("pendiente", "entregad", "cobrad",
                           "pagad", "abiert", "cerrad",
                           "vencid", "activ")))
            and not hay_2(("columna", "columnas", "campo",
                           "campos", "primeras", "primera"))
            and not _cerca(tokens, ("que",), ("mas",),
                           ventana=2)):
        conceptos.add("filtro_quedarse")
        conceptos.add("filtro_fuerte")

    # Filas incompletas: fuera o eliminar los que no tengan
    # telefono, correo u otro dato de contacto. La media
    # movil de los ultimos meses, aparte.
    datos_contacto_1 = ("movil", "telefono", "correo",
                        "direccion", "email", "contacto")
    if (hay_2(("fuera", "quit", "elimin", "descart", "borr",
               "sacar", "saca"))
            and (cerca_1(("sin",), datos_contacto_1, 3)
                 or cerca_1(("tenga", "tengan", "tiene",
                             "tienen", "falta", "falten"),
                            datos_contacto_1, 3))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"acumulado", "media_movil"})

    # Corregir la celda que se esta viendo, a mano: no es
    # relacion entre cantidades ni corregir por clave.
    if (cerca_1(("celda", "casilla"),
                ("correg", "arregl", "cambi", "mal",
                 "equivocad", "delante", "viendo", "veo",
                 "concreta", "concreto"), 3)
            or (_cerca(tokens, ("a",), ("mano",), ventana=1)
                and hay_2(("celda", "casilla", "fila",
                           "cantidad", "importe",
                           "precio")))):
        conceptos.add("corregir_celda")
        if not hay_2(("correl", "ligad", "vincul",
                      "asociad")):
            conceptos.discard("relacion")

    # Ver las filas que estan o vienen mal y su motivo, sin
    # borrarlas todavia: no es quitarlas ni comprobar.
    if (hay_2(("ensen", "mostr", "muestr", "ver", "mirar",
               "mira"))
            and hay_2(("fila", "filas", "linea", "lineas"))
            and hay_2(("mal", "error", "errores", "fallo",
                       "fallos", "motivo", "motivos",
                       "apartad"))
            and not hay_2(("elimin", "descart"))):
        conceptos.add("ver_errores")
        conceptos.difference_update(
            {"primeras_filas", "muestra", "grafico_forma"})
        if (cerca_1(("sin",), ("borr", "quit", "elimin"), 2)
                or "todavia" in tokens
                or cerca_1(("no",), ("quit", "borr"), 3)):
            conceptos.discard("quitar_errores")

    # Filas sin pareja: los de mi lista que no figuran, no
    # aparecen o no estan entre o en el otro conjunto. Sin
    # firmar o sin cobrar a secas sigue en filtrar.
    if (cerca_1(("no",),
                ("figuran", "figura", "aparecen", "aparece",
                 "estan", "salen", "constan"), 2)
            and hay_2(("entre", "en", "otra", "otro",
                       "lista", "agenda", "cartera",
                       "catalogo"))):
        conceptos.add("sin_pareja_llano")
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"hay_2", "cerca_1"}
        }
    )
