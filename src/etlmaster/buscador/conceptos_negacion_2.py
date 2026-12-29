"""Lo negado no enciende su medida: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _casa_raiz, _hay_raiz, _posiciones

__all__ = ["aplicar_negacion_2"]


def aplicar_negacion_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    hay_6 = contexto.get("hay_6")
    cerca_5 = contexto.get("cerca_5")
    # Mixtos: descontando o teniendo en cuenta que cada caso
    # pertenece, cuelga o esta anidado en un centro, planta
    # o delegacion. El efecto descontado de otra columna
    # sigue en ANCOVA.
    if (hay_6(("pertenece", "pertenecen", "cuelga",
               "cuelgan", "anidado", "anidados",
               "anidada", "anidadas", "dentro"))
            and hay_6(("planta", "plantas", "centro",
                       "centros", "delegacion",
                       "delegaciones", "sede", "sedes",
                       "tienda", "tiendas", "grupo",
                       "grupos"))
            and hay_6(("descontando", "cuenta", "sabiend",
                       "contrastar", "contrasta",
                       "compara", "comparar",
                       "productividad", "rendimiento"))):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            {"rendimiento_unidad", "calculo_fila",
             "diferencia", "rendimiento"})

    # ANCOVA: diferencia o comparacion entre grupos o
    # tratamientos una vez descontado o ajustado el efecto
    # de otra columna o del nivel inicial.
    if ("grupos_dentro" not in conceptos
            and hay_6(("diferencia", "diferencias",
                       "compara", "comparar",
                       "contrastar", "contrasta"))
            and (cerca_5(("descontado", "descontada",
                          "ajustado", "ajustada",
                          "descontando", "ajustando"),
                         ("efecto", "nivel", "edad",
                          "inicial", "columna"), 4)
                 or cerca_5(("efecto",),
                            ("descontado", "ajustado"),
                            4))):
        conceptos.add("ajustar_ancova")
        conceptos.difference_update(
            {"explicar", "diferencia", "moderacion",
             "mediacion"})

    # ANOVA: mas de dos grupos a la vez, o alguno de tres o
    # mas grupos o turnos difiere y que pares se separan.
    # Dos grupos sigue en comparar grupos y el conjunto de
    # medidas, en MANOVA.
    if ((cerca_5(("mas",), ("de",), 1)
         and cerca_5(("de",), ("dos",), 1)
         and hay_6(("grupo", "grupos")))
            or (hay_6(("alguno", "alguna", "algun"))
                and hay_6(("tres", "cuatro", "cinco",
                           "seis", "varios", "varias"))
                and hay_6(("grupo", "grupos", "turno",
                           "turnos", "centro",
                           "centros"))
                and hay_6(("difiere", "difieren",
                           "diferencia", "separa",
                           "separan", "pareja",
                           "parejas", "pares")))):
        conceptos.add("mas_de_dos_grupos")
        conceptos.difference_update(
            {"dos_grupos_distinto", "umbral",
             "comparar", "diferencia"})

    # Contra una referencia: contrastar o comparar una media
    # o un plazo contra o con un objetivo, meta o referencia
    # fijada. Dos grupos entre si sigue en comparar grupos y
    # la equivalencia dentro de tolerancia, en TOST.
    if (hay_6(("contrastar", "contrasta", "compara",
               "comparar", "comparando"))
            and hay_6(("objetivo", "meta", "referencia",
                       "fijado", "fijada", "fije",
                       "pusimos", "marcado", "marcada"))
            and not hay_6(("equivalen", "tolerancia",
                           "pactada", "pactado"))):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"repartir", "repartir_comun", "calculo",
             "comparar", "diferencia", "calidad_regla",
             "calidad_aviso"})

    # MANOVA: contrastar grupos o centros en el conjunto de
    # medidas o indicadores a la vez o simultaneamente.
    if (hay_6(("contrastar", "contrasta", "compara",
               "comparar"))
            and hay_6(("conjunto", "simultaneamente",
                       "simultanea", "simultaneo"))
            and hay_6(("medida", "medidas", "indicador",
                       "indicadores", "variable",
                       "variables"))
            or (cerca_5(("varias", "varios"),
                        ("medida", "medidas",
                         "indicador", "indicadores"), 2)
                and cerca_5(("a",), ("vez",), 1)
                and hay_6(("contrastar", "contrasta",
                           "compara", "comparar",
                           "grupo", "grupos")))):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"comparar", "diferencia", "calculo_fila",
             "mas_de_dos_grupos"})

    # McNemar: los mismos casos o personas en dos oleadas,
    # encuestas o veces, y si cambio la proporcion o el
    # porcentaje. Los mismos casos antes y despues con una
    # cantidad siguen en pareadas.
    if (hay_6(("mismo", "misma", "mismos", "mismas"))
            and (hay_6(("oleada", "oleadas", "encuesta",
                        "encuestas", "encuestado",
                        "encuestados"))
                 or cerca_5(("dos",),
                            ("veces", "oleadas",
                             "encuestas"), 2))
            and hay_6(("porcentaje", "proporcion",
                       "favorables", "favorables"))):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"proporcion_suelta", "proporcion",
             "calculo", "cada_categoria", "veces_peso"})

    # Mi codigo R: programar, escribir o teclear el codigo,
    # programa o analisis propio en R. En Python sigue en
    # mi codigo Python.
    if ("r" in tokens
            and hay_6(("programar", "programa", "escribir",
                       "escribe", "teclear", "codigo",
                       "analisis", "estudio"))
            and not hay_6(("python",))):
        conceptos.add("codigo_r")
        conceptos.difference_update(
            {"codigo_python", "texto", "redactar"})
    # -- lo negado no enciende su medida ni su
    # banco, juntar textos y las medidas de calculo por su
    # estructura, condicion y valor fijo en cualquier
    # redaccion sin caer en la calculadora, y cada pieza sin destino
    # o en la vecina contada por su oficio en llano. --
    def hay_7(raices):
        return _hay_raiz(tokens, raices)

    def cerca_6(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    def secuencia_1(*palabras):
        return any(tokens[i:i + len(palabras)] == list(palabras)
                   for i in range(len(tokens) - len(palabras) + 1))

    # Unir dos tablas multiplicando: adjuntar, pegar o
    # completar a cada fila la ficha o los datos de su dueno
    # repitiendola si compra o recibe varias veces es unir
    # tablas. Traer un dato sin duplicar o manteniendo las
    # mismas filas sigue en buscar en otra tabla.
    if (hay_7(("adjunt", "pega", "anade", "anadir", "complet",
               "incorpora"))
            and "cada" in tokens
            and hay_7(("ficha", "datos", "dato"))
            and hay_7(("repitiend", "repetir", "repita",
                       "multiplic", "varias"))
            and not hay_7(("dupliqu", "duplicar", "parecid"))
            and not secuencia_1("sin", "que", "se")
            and "parecidos_entre_listas" not in conceptos):
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update(
            {"veces_cada", "veces_peso", "cada_categoria",
             "traer_dato", "agrupacion_clasica", "cada_grupo",
             "repetido", "aparece"})

    # Generar combinaciones esperadas: el cruce, la rejilla o
    # las combinaciones completas de una dimension por otra
    # para detectar huecos o meses sin parte. Cruzar dos
    # categorias para ver si dependen sigue en contingencia y
    # rellenar huecos de una columna, en rellenar vacios.
    if (hay_7(("cruce", "combinacion", "combinaciones",
               "parrilla", "rejilla", "cuadricula", "matriz"))
            and hay_7(("completo", "completa", "entero",
                       "entera", "todas", "todos", "hueco",
                       "huecos", "faltan", "falta"))
            and hay_7(("por", "cada", "detectar", "hueco",
                       "huecos", "sin"))
            and not hay_7(("dependen", "depende", "asociac",
                           "contingencia"))):
        conceptos.add("generar_esperadas")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe", "por_grupo",
             "cada_grupo", "agrupacion_clasica",
             "calculo_grupo", "tabla_cruzada",
             "dependen_categorias", "unir_tablas_llano"})

    # Volcar en otra tabla: trasladar, pasar o llevar las
    # filas o lineas a la hoja, tabla o plantilla de otro
    # respetando o encajando que columna o campo va a cual.
    # Apilar una tabla debajo de otra sigue en apilar.
    if (hay_7(("traslad", "pasar", "pasa", "volcar", "vuelca",
               "llevar", "lleva", "meter", "mete"))
            and hay_7(("hoja", "tabla", "plantilla", "formato",
                       "fichero", "archivo"))
            and (hay_7(("respetando", "encaj", "correspondencia",
                        "mapeo", "mapear"))
                 or secuencia_1("va", "a", "cual")
                 or cerca_6(("columna", "campo"),
                            ("sitio", "hueco"), 4))):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna", "apilar",
             "unir_tablas_llano", "rellenar",
             "rellenar_escribe"})

    # Seleccionar y renombrar: conservar, dejar o quedarse
    # con unas columnas llamando a una de otro modo o
    # renombrandola. Unir columnas de la misma fila sigue en
    # unir columnas y borrar una columna, en eliminar.
    if (hay_7(("conserva", "conservar", "deja", "dejar",
               "quedate", "quedarme", "quedarse", "solo",
               "unicamente"))
            and hay_7(("llamando", "llamar", "renombr",
                       "rebautiz"))
            and not hay_7(("fundir", "fusiona", "eliminar",
                           "elimina", "borrar", "borra"))
            and "unir_textos" not in conceptos
            and "volcar_destino" not in conceptos):
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            {"total_clasico", "filtrar", "filtro_quedarse",
             "quedarse", "solo", "agrupacion_clasica",
             "por_grupo", "cada_grupo"})

    # Crear un calendario: la tabla o el listado anual de
    # dias senalando fiestas, festivos o fines de semana es
    # crear el calendario. Marcar cada fecha o fila segun el
    # calendario sigue en aplicar un calendario.
    if ((hay_7(("tabla", "listado", "calendario"))
         and hay_7(("anual", "ano", "dias"))
         and hay_7(("fiesta", "fiestas", "festivo", "festivos",
                    "laborable", "laborables", "semana"))
         and not cerca_6(("marca", "marcar", "aplicar",
                          "aplica"), ("cada",), 2))
            or (hay_7(("genera", "generar", "crear", "crea"))
                and "calendario" in tokens
                and hay_7(("ano", "festivo", "festivos",
                           "laborable", "laborables")))):
        conceptos.add("crear_calendario")
        conceptos.difference_update(
            {"generar_esperadas", "columna_condicion"})

    # Elegir tabla en R: tomar la salida o la tabla preparada
    # como punto de partida o base del analisis es la entrada
    # de la mesa. Dibujar o resumir esa tabla sigue en su
    # pieza.
    if ((secuencia_1("punto", "de", "partida")
         or secuencia_1("como", "base")
         or secuencia_1("salida", "preparada")
         or secuencia_1("tabla", "preparada"))
            and hay_7(("salida", "tabla", "resultado",
                       "preparada", "preparado", "partida",
                       "base"))
            and not hay_7(("grafico", "barras", "dibuj",
                           "media", "mediana", "porcentaje"))):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"total_clasico", "agrupacion_clasica",
             "por_grupo", "cada_grupo", "calculo_grupo"})

    # Frecuencias: la frecuencia de cada categoria, medio o
    # forma con su peso o su parte sobre el conjunto es
    # contar valores y proporciones. La frecuencia de cada
    # palabra sigue en contar palabras repetidas.
    if (hay_7(("frecuencia", "frecuencias"))
            and ("cada" in tokens
                 or hay_7(("categoria", "medio", "forma",
                           "tipo", "motivo", "estado",
                           "respuesta", "canal")))
            and not hay_7(("palabra", "palabras", "termino",
                           "terminos"))):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"calculo_grupo", "parte_cien",
             "agrupacion_clasica", "cada_grupo", "por_grupo",
             "calculo", "peso_total"})

    # Conteos Poisson: averias, incidencias, llamadas u otros
    # sucesos contables esperados o previstos segun otras
    # columnas son conteos. La probabilidad de si sigue en
    # logistica y prever una serie en el tiempo, en serie
    # temporal.
    if (hay_7(("esperad", "previst", "esperan", "espera"))
            and hay_7(("segun", "funcion"))
            and hay_7(("averia", "averias", "incidencia",
                       "incidencias", "llamada", "llamadas",
                       "visita", "visitas", "llegada",
                       "llegadas", "accidente", "accidentes",
                       "reclamacion", "reclamaciones",
                       "rotura", "roturas", "parada",
                       "paradas", "conteo", "conteos"))
            and "causa_binario" not in conceptos):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo", "prever",
             "futuro", "esperado_real", "agrupacion_clasica",
             "cada_grupo", "calculo"})

    # Mixtos: casos anidados en un nivel y ese nivel en otro
    # (alumnos en clases y clases en centros) es grupos
    # dentro de grupos aunque no se cuente el contraste. Los
    # niveles y totales de la jerarquia siguen en organigrama.
    if ((hay_7(("anidad",))
         and hay_7(("clase", "clases", "aula", "aulas",
                    "centro", "centros", "colegio",
                    "colegios", "escuela", "escuelas",
                    "hospital", "hospitales", "consulta",
                    "consultas", "planta", "plantas", "sede",
                    "sedes", "grupo", "grupos")))
            or (tokens.count("dentro") >= 2
                and hay_7(("aula", "aulas", "clase", "clases",
                           "colegio", "colegios", "centro",
                           "centros", "escuela",
                           "escuelas")))):
        if "organigrama" not in conceptos:
            conceptos.add("grupos_dentro")
            conceptos.difference_update(
                {"categoria", "nueva", "diferencia",
                 "comparar"})

    # Contra una referencia: el tiempo o la cantidad frente
    # a, contra o comparado con un objetivo, meta o
    # referencia es comparar contra una referencia aunque no
    # salga el verbo comparar. La equivalencia dentro de
    # tolerancia sigue en TOST y el arqueo, en comparar
    # esperado y real.
    if ((cerca_6(("frente", "contra", "respecto",
                  "comparado", "comparada"),
                 ("objetivo", "meta", "referencia"), 3)
         or secuencia_1("frente", "a"))
            and hay_7(("objetivo", "meta", "referencia"))
            and not hay_7(("equivalen", "tolerancia",
                           "arqueo", "caja"))):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"calidad_regla", "calidad_aviso", "comparar",
             "diferencia", "calculo", "repartir",
             "repartir_comun"})

    # Correlacion en llano: dos cantidades que se mueven en
    # el mismo sentido o direccion, van de la mano o suben y
    # bajan a la vez es medir su relacion. El centro y la
    # dispersion de una sola columna siguen en resumir una
    # columna.
    if (((hay_7(("mueven", "mueve", "mover", "suben",
                 "bajan", "crecen", "caen", "acompanan",
                 "acompana"))
          and (secuencia_1("mismo", "sentido")
               or secuencia_1("misma", "direccion")
               or secuencia_1("a", "la", "vez")
               or hay_7(("juntos", "juntas",
                         "acompanan"))))
         or secuencia_1("de", "la", "mano"))
            and not hay_7(("dispersion", "cuartil",
                           "atipic"))):
        conceptos.add("covaria_mismo_sentido")
        conceptos.add("relacion")
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "resumir_columna", "valor_central"})

    # MANOVA: la diferencia entre grupos o centros en todas
    # las medidas o indicadores juntas, o en su conjunto, es
    # comparar varias medidas a la vez. Mas de dos grupos en
    # una sola medida sigue en ANOVA.
    if (hay_7(("diferencia", "difieren", "comparar",
               "comparan", "compara", "contrastar",
               "contrasta"))
            and hay_7(("grupo", "grupos", "centro", "centros",
                       "clinica", "clinicas", "metodo",
                       "metodos", "tratamiento",
                       "tratamientos"))
            and hay_7(("medida", "medidas", "indicador",
                       "indicadores", "variable",
                       "variables"))
            and hay_7(("todas", "todos", "juntas", "juntos",
                       "conjunto", "varias", "varios",
                       "simultaneamente"))):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"relacion", "unir", "diferencia", "comparar",
             "mas_de_dos_grupos", "covaria_mismo_sentido"})

    # Bland-Altman: dos metodos, aparatos o instrumentos que
    # concuerdan o uno marca, mide o da sistematicamente mas
    # o menos es concordancia de metodos. Los jueces que
    # concuerdan siguen en acuerdo entre mediciones y
    # ordenar filas, en ordenar.
    if ((hay_7(("concuerd", "concordancia"))
         and hay_7(("sistematicamente", "metodo", "metodos",
                    "instrumento", "instrumentos", "bascula",
                    "aparato", "aparatos", "termometro"))
         or (hay_7(("sistematicamente",))
             and hay_7(("marca", "mide", "da", "mas",
                        "menos"))))
            and not hay_7(("juez", "jueces", "evaluador",
                           "evaluadores", "equivalen"))):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            {"acuerdo_jueces", "direccion_orden", "ordenar",
             "equivalencia_tost", "nueva"})

    # Necesidades de compra: que hay que comprar o reponer
    # para fabricar, montar o producir descontando el
    # almacen o las existencias es necesidades, no el coste
    # de la receta, que suma lo que cuestan los ingredientes.
    if ("necesidades_compra" in conceptos
            and hay_7(("comprar", "compra", "reponer",
                       "repon"))):
        conceptos.difference_update({"coste_receta"})
    if (hay_7(("comprar", "reponer"))
            and hay_7(("fabricar", "montar", "producir",
                       "fabricacion", "pedidos"))
            and hay_7(("descontando", "descontar", "almacen",
                       "existencias", "stock", "quedan",
                       "hay"))):
        conceptos.add("necesidades_compra")
        conceptos.add("necesidades")
        conceptos.difference_update(
            {"coste_receta", "diferencia", "comparar"})

    # Juntar textos por grupo: reunir, concentrar o poner
    # los textos, productos o nombres de cada grupo en una
    # celda o casilla, separados por comas, guiones o barras,
    # es la medida clasica de juntar textos de agrupar.
    # Unir columnas de la misma fila sigue en unir columnas.
    if (hay_7(("celda", "casilla"))
            and hay_7(("reunid", "reunir", "concentr",
                       "junt", "separad"))
            and "cada" in tokens):
        conceptos.add("juntar_en_celda")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"unir_textos", "unir_columnas", "partir_texto",
             "dividir", "calculo_grupo", "parte_cien",
             "grafico", "grafico_forma"})

    # Media ponderada por grupo: la media o el promedio de
    # cada grupo pesando o ponderando por otra cantidad es
    # agrupar con calculo; pesando no es explicar una
    # columna con otras. El peso de cada categoria sin media
    # sigue en frecuencias.
    if (cerca_6(("media", "promedio"),
                ("pesando", "ponderando", "ponderada",
                 "ponderado", "peso"), 6)
            and ("cada" in tokens or "por" in tokens
                 or hay_7(("grupo", "clase", "aula")))):
        conceptos.add("peso_total")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo", "relacion",
             "agrupacion_clasica"})

    # Porcentaje por grupo: el porcentaje de una columna
    # sobre otra, o dentro de cada grupo o categoria, es la
    # medida porcentaje de agrupar con calculo. El porcentaje
    # de la misma fila sigue en la calculadora de Trabajo y la
    # frecuencia de cada categoria, en frecuencias.
    if (hay_7(("porcentaje", "proporcion"))
            and (secuencia_1("dentro", "de", "cada")
                 or secuencia_1("en", "cada")
                 or secuencia_1("por", "cada")
                 or cerca_6(("cada",),
                            ("categoria", "clase", "grupo",
                             "familia", "local", "sede",
                             "tienda", "zona"), 2))
            and hay_7(("sobre", "es", "del", "respecto",
                       "dentro"))
            and not cerca_6(("misma", "mismo"),
                            ("fila", "linea"), 2)
            and not hay_7(("frecuencia", "frecuencias",
                           "encaja", "esperado",
                           "intervalo"))):
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("calculo")
        conceptos.difference_update(
            {"cada_categoria", "proporcion_suelta",
             "veces_peso", "cien_proporcion",
             "agrupacion_clasica"})

    # Columna segun condicion en cualquier redaccion: una
    # etiqueta cuando se supera, pasa o alcanza un umbral y
    # otra en caso contrario, si no o cuando no es condicion,
    # pieza viva que gana a la calculadora y a grafico. Avisar de la
    # regla sigue en comprobar calidad.
    if ((secuencia_1("en", "caso", "contrario")
         or secuencia_1("si", "no")
         or secuencia_1("cuando", "no"))
            and (hay_7(("cuando",))
                 or hay_7(("etiqueta", "etiquetar", "marca",
                           "marcar", "pon", "poner",
                           "columna", "campo")))
            and hay_7(("supere", "supera", "superan", "pase",
                       "pasa", "pasen", "baje", "baja",
                       "llegue", "llega", "alcance",
                       "alcanza", "sea", "quede", "exceda",
                       "menos", "mas"))
            and not hay_7(("avisa", "avisame", "avisar",
                           "fiesta", "festivo", "laborable",
                           "calendario"))):
        conceptos.add("columna_condicion")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva", "comprobar",
             "calidad_regla", "calidad_aviso", "grafico",
             "grafico_forma", "crear_calendario"})

    # Valor fijo en cualquier redaccion: una columna o campo
    # con un valor repetido de arriba abajo, igual en cada
    # fila o el mismo en todas las filas es valor fijo, pieza
    # viva que gana a la calculadora y a grafico. Rellenar huecos con
    # un valor sigue en rellenar vacios.
    if (hay_7(("columna", "campo", "casilla"))
            and hay_7(("repetido", "repetida", "igual",
                       "mismo", "misma", "constante", "fijo",
                       "fija"))
            and (secuencia_1("arriba", "abajo")
                 or secuencia_1("todas", "las", "filas")
                 or secuencia_1("todas", "las", "lineas")
                 or secuencia_1("cada", "fila")
                 or secuencia_1("cada", "linea"))
            and not hay_7(("rellenar", "rellena", "hueco",
                           "huecos", "vacio", "vacios"))
            and "columna_condicion" not in conceptos):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "numerar_filas", "grafico", "grafico_forma",
             "repetido", "repetidas_fila",
             "repetidos_deja_uno"})

    # Primero o ultimo dato de cada grupo: el primer o ultimo
    # telefono, correo, nombre o dato de cada grupo es medida
    # clasica de agrupar. Quedarse con la fila, visita o
    # compra completa de cada grupo sigue en ultima fila.
    if (any(token in ("primer", "primero", "primera",
                      "ultimo", "ultima") for token in tokens)
            and "cada" in tokens
            and not cerca_6(("primer", "primero", "primera",
                             "ultimo", "ultima"),
                            ("fila", "filas", "linea",
                             "lineas", "registro",
                             "registros", "ficha", "fichas",
                             "visita", "visitas", "compra",
                             "compras", "pedido", "pedidos"),
                            2)
            and not hay_7(("caracter", "caracteres",
                           "digito", "digitos", "letra",
                           "letras", "conserva", "conservar",
                           "unicamente", "quedate",
                           "quedarme", "ordena", "ordenar",
                           "ordenado", "ordenada"))
            and "media_movil" not in conceptos):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"ultima_ficha", "ultima_fila", "repetir_cierre",
             "filtro_quedarse", "filtrar"})

    if ((hay_7(("absoluto", "absoluta"))
         or cerca_6(("quit", "quitar", "quita",
                     "quitandole", "quitando"),
                    ("signo",), 3)
         or (cerca_6(("positivo", "positiva"),
                     ("deja", "dejar", "dejando"), 4)
             and "signo" in tokens))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and not cerca_6(("solo", "sola", "unicamente"),
                            ("negativ", "positiv"), 3)):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"arqueo", "esperado_real", "falta_cobrar",
             "filtrar", "filtro_quedarse", "quedarse",
             "calculo_grupo", "parte_cien",
             "proporcion_suelta"})

    if (hay_7(("porcentaje", "proporcion"))
            and (secuencia_1("cada", "linea")
                 or secuencia_1("cada", "fila")
                 or secuencia_1("esa", "linea")
                 or secuencia_1("esa", "fila")
                 or secuencia_1("misma", "linea")
                 or secuencia_1("misma", "fila"))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and not hay_7(("total", "grupo", "categoria",
                           "clase", "familia"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"parte_cien", "calculo_grupo", "calculo",
             "proporcion_suelta", "cada_categoria",
             "veces_peso", "agrupacion_clasica"})

    # Agrupacion clasica por cada entidad cualquiera: contar,
    # sumar o el total por cada caja, taller o entidad que
    # no este en el lexico de dimensiones sigue siendo
    # agrupar de Trabajo, como el extremo observado de cada
    # grupo. Repetir los mismos pasos por cada grupo sigue
    # en repetir por cada y la frecuencia de cada categoria
    # con su peso, en frecuencias.
    if (hay_7(("contar", "cuenta", "cuantos", "cuantas",
               "conteo", "suma", "sumar", "total"))
            and "cada" in tokens
            and not (hay_7(("contar", "cuantos", "cuantas",
                            "conteo"))
                     and any(token == "cada"
                             and i + 1 < len(tokens)
                             and tokens[i + 1] in (
                                 "una", "uno", "valor",
                                 "valores", "categoria",
                                 "categorias", "estado",
                                 "estados", "tipo", "tipos",
                                 "respuesta", "respuestas",
                                 "motivo", "motivos", "clase",
                                 "clases", "opcion",
                                 "opciones", "vez", "veces",
                                 "fila", "filas")
                             for i, token in enumerate(tokens)))
            and not hay_7(("repetir", "repite", "pasos",
                           "preparacion", "limpieza",
                           "frecuencia", "frecuencias",
                           "palabra", "palabras"))
            and "veces_peso" not in conceptos
            and "juntar_en_celda" not in conceptos
            and "calculo_grupo" not in conceptos
            and "parte_cien" not in conceptos):
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"repetir_cierre", "arqueo", "calculo",
             "calidad_regla", "calidad_aviso"})
    if (hay_7(("minimo", "maximo", "mayor", "menor"))
            or cerca_6(("mas",),
                       ("bajo", "baja", "alto", "alta",
                        "grande", "pequeno", "caro",
                        "barato"), 1)) and (
            "cada" in tokens or "por" in tokens) and not hay_7(
            ("repetir", "repite", "pasos", "ordena",
             "ordenar", "ordenado", "ordenada", "orden")):
        conceptos.add("extremo_grupo")
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"repetir_cierre", "ultima_ficha",
             "ultima_fila"})

    # Lo negado no enciende: una medida de calculo o clasica
    # bajo negacion explicita (no, sin, ni, nada de, nunca)
    # se retira del concepto; solo manda lo afirmado. Asi
    # contar por grupo sin medias ni porcentajes es agrupar
    # de Trabajo y la media sin totales ni conteos es agrupar
    # con calculo de R, con la explicacion coherente con lo
    # pedido. La negacion de repartir tampoco enciende
    # repartir, en cualquiera de sus formas.
    def posiciones_1(raices):
        return [i for i, token in enumerate(tokens)
                if any(_casa_raiz(token, raiz)
                       for raiz in raices)]

    def negada_1(posicion):
        return any(t in ("no", "sin", "ni", "nada", "nunca",
                         "tampoco")
                   for t in tokens[max(0, posicion - 4):posicion])

    calc_1 = posiciones_1(("media", "mediana", "promedio",
                           "percentil", "porcentaje",
                           "proporcion", "ponderad"))
    if calc_1 and all(negada_1(i) for i in calc_1):
        conceptos.difference_update(
            {"calculo", "calculo_grupo", "parte_cien",
             "proporcion", "proporcion_suelta",
             "valor_central_grupo", "valor_central",
             "peso_total", "cien_proporcion"})
        if hay_7(("contar", "cuenta", "cuantos", "cuantas",
                  "suma", "sumar", "total", "conteo")) and (
                "cada" in tokens or "por" in tokens):
            conceptos.add("agrupacion_clasica")
            if "cada" in tokens:
                conceptos.add("cada_grupo")
            if not hay_7(("frecuencia", "frecuencias")):
                conceptos.difference_update(
                    {"veces_peso", "cada_categoria",
                     "calidad_regla", "calidad_aviso"})
    clasicas_1 = posiciones_1(("total", "suma", "sumar",
                               "conteo", "contar", "minimo",
                               "maximo", "distintos"))
    if (clasicas_1 and all(negada_1(i) for i in clasicas_1)
            and calc_1 and not all(negada_1(i)
                                   for i in calc_1)):
        conceptos.difference_update(
            {"total_clasico", "agrupacion_clasica"})
    reparto_1 = [i for i, token in enumerate(tokens)
                 if token.startswith(
                     ("repartir", "reparte", "reparten",
                      "reparta", "repartas", "repartiendo",
                      "distribuir", "distribuye",
                      "distribuyen", "distribuya",
                      "prorrat"))]
    if reparto_1 and all(negada_1(i) for i in reparto_1):
        conceptos.difference_update(
            {"repartir", "repartir_comun"})
        if hay_7(("contar", "cuenta", "cuantos", "cuantas",
                  "suma", "sumar", "total", "conteo")) and (
                "cada" in tokens or "por" in tokens):
            conceptos.add("agrupacion_clasica")
    # -- la negacion apaga solo lo negado y
    # nunca lo pedido, unir y volcar contados en llano por su
    # estructura, mas de dos que difieren por parejas y la
    # proporcion en los mismos que cambio, el valor absoluto
    # atado a la calculadora de Trabajo y el valor fijo con palabra
    # repetida en todas las filas. --
    def hay_8(raices):
        return _hay_raiz(tokens, raices)

    def cerca_7(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    def secuencia_2(*palabras):
        return any(tokens[i:i + len(palabras)] == list(palabras)
                   for i in range(len(tokens) - len(palabras) + 1))

    # Valor fijo con palabra: repetir, poner o decir una
    # palabra, texto o valor concreto en todas las filas, en
    # cada una de las lineas o fila a fila, con o sin decir
    # columna, es anadir columna con valor fijo. Que palabras
    # se repiten en textos sigue en contar palabras, donde
    # falte un valor repetir el de arriba en rellenar vacios,
    # sustituir cada aparicion en buscar y reemplazar y la
    # condicion gana siempre.
    alcance_fijo_1 = (
        secuencia_2("todas", "las", "filas")
        or secuencia_2("todas", "las", "lineas")
        or secuencia_2("todas", "y", "cada", "una")
        or secuencia_2("cada", "una", "de", "las", "filas")
        or secuencia_2("cada", "una", "de", "las", "lineas")
        or secuencia_2("cada", "fila")
        or secuencia_2("cada", "linea")
        or secuencia_2("fila", "a", "fila")
        or secuencia_2("para", "todas")
        or secuencia_2("en", "todas"))
    if (alcance_fijo_1
            and (hay_8(("repita", "repite", "repetir",
                        "repetido", "repetida", "pon",
                        "poner", "ponga", "diga", "dice",
                        "escriba", "escribe", "anade",
                        "anadir"))
                 or (hay_8(("crea", "crear"))
                     and hay_8(("palabra", "texto",
                                "valor", "fijo", "fija",
                                "mismo", "misma", "igual"))))
            and hay_8(("palabra", "texto", "valor", "codigo",
                       "columna", "campo", "casilla"))
            and "columna_condicion" not in conceptos
            and not secuencia_2("si", "no")
            and not secuencia_2("en", "caso", "contrario")
            and not hay_8(("cuando", "sustituye", "sustituir",
                           "multiplic", "divid", "suma",
                           "sumar", "resta", "restar",
                           "formula", "opere", "operacion",
                           "calcul", "porcentaje",
                           "reemplaza", "reemplazar",
                           "aparicion", "apariciones",
                           "frecuente", "frecuentes",
                           "comentario", "comentarios",
                           "resena", "resenas", "opinion",
                           "opiniones", "vacia", "vacio",
                           "vacias", "vacios", "hueco",
                           "huecos", "falte", "falta",
                           "anterior", "arriba", "numero",
                           "correlativo", "pasos", "cierre"))
            and not cerca_7(("donde",), ("ponga", "ponga"), 2)):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"palabras", "aparece", "repetido",
             "repetidas_fila", "repetidos_deja_uno",
             "comprobar", "calculo_fila", "columna_nueva",
             "grafico", "grafico_forma", "numerar_filas"})

    # Volcar en otra tabla: volcar, trasladar o llevar las
    # filas a la plantilla, hoja o tabla de otro colocando,
    # encajando o ajustando cada dato, campo o columna en su
    # columna, hueco o sitio, con nombres distintos o que no
    # se llaman igual, es volcar en otra tabla y absorbe el
    # valor fijo espurio del «igual» negado. Apilar debajo y
    # quedarse columnas renombrando sin destino ajeno siguen
    # en sus piezas.
    if (hay_8(("vuelca", "volcar", "traslada", "trasladar",
               "pasa", "pasar", "lleva", "llevar", "mete",
               "meter"))
            and hay_8(("plantilla", "hoja", "tabla",
                       "formato", "fichero", "archivo"))
            and (cerca_7(("colocando", "coloca", "encajando",
                          "encaja", "ajustando", "ajusta",
                          "poniendo", "respetando"),
                         ("cada", "columna", "campo", "dato",
                          "datos"), 4)
                 or secuencia_2("donde", "le", "toca")
                 or secuencia_2("no", "se", "llaman", "igual")
                 or cerca_7(("nombre", "nombres"),
                            ("distinto", "distintos",
                             "diferente", "diferentes",
                             "coinciden", "igual"), 4)
                 or cerca_7(("campo", "columna"),
                            ("hueco", "sitio", "corresponde",
                             "columna"), 5))
            and not hay_8(("debajo",))):
        conceptos.add("volcar_destino")
        conceptos.difference_update(
            {"valor_fijo", "elegir_columnas",
             "renombrar_columna", "apilar",
             "unir_tablas_llano", "rellenar",
             "rellenar_escribe", "filtrar",
             "filtro_quedarse"})

    # Buscar en otra tabla manteniendo filas: anadir o traer
    # un dato de otra entidad manteniendo las mismas filas o
    # sin duplicar es buscar en otra tabla, no valor fijo ni
    # unir multiplicando.
    if (hay_8(("anade", "anadir", "trae", "traer", "busca",
               "buscar"))
            and (secuencia_2("manteniendo", "las", "mismas")
                 or secuencia_2("mismas", "filas")
                 or secuencia_2("sin", "duplicar")
                 or secuencia_2("sin", "que", "se",
                                "dupliquen")
                 or hay_8(("dupliquen", "duplicar")))):
        conceptos.add("traer_dato")
        conceptos.difference_update(
            {"valor_fijo", "unir_tablas_llano",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo", "repetido", "aparece"})

    # Unir dos tablas en llano: completar, adjuntar o
    # enriquecer una tabla con los datos o la ficha de otra
    # entidad usando o por su codigo o clave, admitiendo que
    # esa entidad salga en varias filas, es unir dos tablas,
    # que puede multiplicar. Completar huecos sigue en
    # rellenar vacios y los parecidos, en buscar parecidos.
    if (hay_8(("completa", "completar", "adjunta",
               "adjuntar", "pega", "pegar", "incorpora",
               "incorporar", "enriquece", "enriquecer",
               "anade", "anadir"))
            and hay_8(("datos", "dato", "ficha", "tabla"))
            and hay_8(("codigo", "clave", "numero",
                       "referencia", "usando"))
            and (hay_8(("aunque", "varios", "varias",
                        "muchos", "muchas", "repitiendola",
                        "repitiendo", "multiplic"))
                 or secuencia_2("completa", "la", "tabla")
                 or secuencia_2("completar", "la", "tabla"))
            and "traer_dato" not in conceptos
            and not hay_8(("hueco", "huecos", "vacio",
                           "vacios", "vacia", "blanco",
                           "parecido", "parecidos",
                           "dupliquen", "duplicar"))
            and "parecidos_entre_listas" not in conceptos):
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update(
            {"traer_dato", "agrupacion_clasica",
             "cada_grupo", "por_grupo", "veces_cada",
             "cada_categoria", "repetido", "aparece",
             "valor_fijo"})

    # MANOVA contado con el verbo comparar en cualquier
    # persona: comparar en varias medidas a la vez o
    # simultaneamente es comparar varias medidas a la vez.
    if (hay_8(("compar", "difier", "diferencia",
               "contrast"))
            and hay_8(("medida", "medidas", "indicador",
                       "indicadores", "variable",
                       "variables"))
            and hay_8(("varias", "varios", "todas", "todos",
                       "juntas", "juntos", "conjunto",
                       "simultaneamente", "simultanea"))):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"mas_de_dos_grupos", "comparar", "diferencia",
             "pareja", "relacion"})

    # Mas de dos que difieren: numero o varios de la entidad
    # comparada (grupos, tratamientos, terapias, turnos,
    # metodos, centros) que difieren, con que parejas o pares
    # difieren entre si, es comparar mas de dos grupos. Las
    # parejas que difieren no son filas sin pareja.
    valores_1 = {"tres": 3, "cuatro": 4, "cinco": 5,
                 "seis": 6, "siete": 7, "ocho": 8,
                 "nueve": 9, "diez": 10, "once": 11,
                 "doce": 12}
    numero_2 = any(valores_1.get(t, 0) >= 3
                   or (t.isdigit() and int(t) >= 3)
                   for t in tokens)
    entidad_2 = hay_8((
        "grupo", "grupos", "tratamiento", "tratamientos",
        "terapia", "terapias", "turno", "turnos", "metodo",
        "metodos", "centro", "centros", "clinica",
        "clinicas", "equipo", "equipos", "categoria",
        "categorias", "sede", "sedes", "tienda", "tiendas",
        "proveedor", "proveedores", "version", "versiones",
        "programa", "programas"))
    if ((numero_2 or hay_8(("varios", "varias"))
         or secuencia_2("mas", "de", "dos"))
            and entidad_2
            and hay_8(("difier", "diferencia", "distinto",
                       "distinta", "separa", "separan",
                       "compar", "rinden", "rinde"))
            and "varias_medidas_manova" not in conceptos
            and "grupos_dentro" not in conceptos
            and not hay_8(("ajustando", "equivalen",
                           "tolerancia", "anidad"))):
        conceptos.add("mas_de_dos_grupos")
        conceptos.difference_update(
            {"pareja", "sin_pareja_llano", "otra_tabla"})

    # McNemar en llano: la proporcion, porcentaje o fraccion
    # de si o no en los mismos casos que cambio, antes y
    # despues o tras una intervencion, es comparar
    # proporcion antes y despues y absorbe frecuencias y
    # pareadas. Los mismos casos con una cantidad siguen en
    # pareadas y la proporcion contra lo esperado, en
    # binomial.
    if (hay_8(("mismo", "misma", "mismos", "mismas"))
            and hay_8(("proporcion", "porcentaje",
                       "fraccion"))
            and hay_8(("cambio", "cambia", "cambiaron",
                       "despues", "antes", "tras"))
            and not hay_8(("esperado", "esperaba", "encaja",
                           "intervalo"))):
        conceptos.add("proporcion_antes_despues")
        conceptos.difference_update(
            {"proporcion_suelta", "proporcion", "calculo",
             "calculo_grupo", "parte_cien", "cada_categoria",
             "veces_peso", "cambio_mismos", "antes_despues",
             "convertir"})

    # Valor absoluto atado a la calculadora: valor absoluto, magnitud
    # o distancia sin signo y dejar en positivo quitando el
    # signo son la calculadora, en Trabajo,
    # y absorben la diferencia, la duda y la prevision de
    # paso. Condicion y valor fijo ganan siempre a la calculadora y
    # comparar esperado y real si cuadra dentro de una
    # tolerancia sigue en comparar esperado y real.
    if ((hay_8(("absoluto", "absoluta"))
         or cerca_7(("magnitud", "distancia"),
                    ("signo",), 8)
         or (secuencia_2("sin", "signo")
             or secuencia_2("sin", "importar", "el", "signo"))
         and hay_8(("magnitud", "distancia", "diferencia",
                    "desviacion", "valor"))
         or cerca_7(("quit", "quitar", "quita",
                     "quitandole", "quitando"),
                    ("signo",), 3)
         or (cerca_7(("positivo", "positiva"),
                     ("deja", "dejar", "dejando"), 4)
             and "signo" in tokens))
            and "columna_condicion" not in conceptos
            and "valor_fijo" not in conceptos
            and not hay_8(("tolerancia", "cuadra",
                           "cuadrando"))
            and not cerca_7(("solo", "sola", "unicamente"),
                            ("negativ", "positiv"), 3)):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"diferencia", "duda", "prever", "futuro",
             "comparar", "esperado_real", "arqueo",
             "falta_cobrar", "agrupacion_clasica",
             "calculo_grupo", "parte_cien",
             "proporcion_suelta", "atipico", "dispersion",
             "dispersion_llano", "resumir_columna",
             "valor_central", "tendencia"})

    # Negacion por medida: lo negado apaga solo lo negado y
    # nunca lo pedido. Cada familia de medida cuyas
    # menciones estan todas negadas retira solo sus
    # conceptos; la medida afirmada manda en su banco, en
    # los dos sentidos y en cualquier orden, con la
    # explicacion coherente con lo pedido.
    def posiciones_2(raices):
        return [i for i, token in enumerate(tokens)
                if any(_casa_raiz(token, raiz)
                       for raiz in raices)]

    def negada_2(posicion):
        return any(t in ("no", "sin", "ni", "nada", "nunca",
                         "tampoco")
                   for t in tokens[max(0, posicion - 4):posicion])

    def familia_1(raices):
        posiciones = posiciones_2(raices)
        afirmada = any(not negada_2(i) for i in posiciones)
        negada = bool(posiciones) and not afirmada
        return afirmada, negada

    calc_afirmada_1, calc_negada_1 = familia_1(
        ("media", "mediana", "promedio", "percentil",
         "porcentaje", "proporcion", "ponderad"))
    extremo_afirmada_1, extremo_negada_1 = familia_1(
        ("minimo", "minima", "maximo", "maxima", "mayor",
         "menor"))
    if cerca_7(("mas",), ("alto", "alta", "bajo", "baja",
                          "grande", "pequeno", "caro",
                          "barato"), 1):
        if not any(negada_2(i)
                   for i in posiciones_2(("mas",))):
            extremo_afirmada_1 = True
            extremo_negada_1 = False
    primero_afirmada_1, primero_negada_1 = familia_1(
        ("primer", "primero", "primera", "ultimo",
         "ultima"))
    juntar_afirmada_1, juntar_negada_1 = familia_1(
        ("junt", "reun", "concentr"))
    contar_afirmada_1, contar_negada_1 = familia_1(
        ("contar", "cuenta", "cuantos", "cuantas",
         "conteo"))
    total_afirmada_1, total_negada_1 = familia_1(
        ("total", "suma", "sumar", "sumado"))
    distintos_afirmada_1, distintos_negada_1 = familia_1(
        ("distintos", "distintas"))
    clasica_afirmada_1 = any((
        extremo_afirmada_1, primero_afirmada_1,
        juntar_afirmada_1, contar_afirmada_1,
        total_afirmada_1, distintos_afirmada_1))
    alguna_negada_1 = any((
        calc_negada_1, extremo_negada_1, primero_negada_1,
        juntar_negada_1, contar_negada_1, total_negada_1,
        distintos_negada_1))
    if alguna_negada_1:
        if extremo_negada_1:
            conceptos.discard("extremo_grupo")
        if primero_negada_1:
            conceptos.discard("primero_ultimo_grupo")
        if juntar_negada_1:
            conceptos.discard("juntar_en_celda")
        if (calc_afirmada_1 and not clasica_afirmada_1):
            conceptos.difference_update(
                {"agrupacion_clasica", "total_clasico",
                 "extremo_grupo", "primero_ultimo_grupo",
                 "juntar_en_celda"})
            if ("cada" in tokens or "por" in tokens
                    or "grupo" in tokens):
                conceptos.add("calculo")
                conceptos.add("calculo_grupo")
                if not hay_8(("prever", "pronostic",
                              "tendencia", "serie")):
                    conceptos.difference_update(
                        {"prever", "futuro", "tendencia"})
                if not hay_8(("tolerancia", "cuadra",
                              "arqueo")):
                    conceptos.difference_update(
                        {"arqueo", "esperado_real",
                         "falta_cobrar"})
        if (clasica_afirmada_1 and calc_negada_1
                and not calc_afirmada_1):
            conceptos.difference_update(
                {"calculo", "calculo_grupo", "parte_cien",
                 "proporcion", "proporcion_suelta",
                 "valor_central_grupo", "valor_central",
                 "peso_total", "cien_proporcion",
                 "veces_peso", "cada_categoria"})
            conceptos.add("agrupacion_clasica")
            if "cada" in tokens:
                conceptos.add("cada_grupo")
            if extremo_afirmada_1 and (
                    "cada" in tokens or "por" in tokens):
                conceptos.add("extremo_grupo")
            if primero_afirmada_1 and "cada" in tokens:
                conceptos.add("primero_ultimo_grupo")
            if juntar_afirmada_1 and hay_8(
                    ("celda", "casilla")):
                conceptos.add("juntar_en_celda")
    # -- limpieza y validacion en llano sin la
    # palabra de la pieza, vencimientos a su pieza, calculo R
    # por su estructura frente a la metafora y al conteo
    # clasico, y la negacion que apaga solo lo negado tambien
    # con el valor fijo con palabra. --
    def hay_9(raices):
        return _hay_raiz(tokens, raices)

    def cerca_8(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    def secuencia_3(*palabras):
        return any(tokens[i:i + len(palabras)] == list(palabras)
                   for i in range(len(tokens) - len(palabras) + 1))

    # Filtrar por periodo proximo: solo ver, mostrar, ensenar
    # o dejar las filas de la semana o el mes que viene, el
    # entrante o los proximos dias, con un estado (aun no, sin
    # confirmar, pendientes), es filtrar y absorbe el futuro
    # de paso. Prever con tendencia y margen sigue en serie
    # temporal y la medida por grupo, en agrupar.
    solo_ver_1 = cerca_8(
        ("solo", "sola", "solamente", "unicamente"),
        ("ver", "quiero", "mostr", "muestr", "ensen", "deja",
         "dejar", "qued"), 4)
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"hay_9", "cerca_8", "secuencia_3", "solo_ver_1"}
        }
    )
