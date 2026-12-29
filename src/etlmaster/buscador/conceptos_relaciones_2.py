"""Relaciones por estructura: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _cerca, _hay_raiz, _posiciones

__all__ = ["aplicar_relaciones_2"]


def aplicar_relaciones_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    dimension = contexto.get("dimension")
    filas_noun_1 = contexto.get("filas_noun_1")
    if (_hay_raiz(tokens, ("repart", "prorrat", "distribu"))
            and _hay_raiz(tokens, ("gasto", "coste", "alquiler",
                                   "total", "objetivo",
                                   "presupuesto", "comun",
                                   "entre", "segun"))):
        conceptos.add("repartir_comun")
    if ((_cerca(tokens, ("falta", "faltan"), ("cobrar", "pagar"),
                ventana=2)
         and _hay_raiz(tokens, ("cobrar", "esperad", "factura")))
            or ("esperado" in conceptos
                and _hay_raiz(tokens, ("pagado", "cobrado",
                                       "real", "contado")))
            or _hay_raiz(tokens, ("arqueo",))):
        conceptos.add("falta_cobrar")
    # Arbol, ROC y Poisson: reglas que predicen, puntuacion
    # que separa el si del no con su corte, y conteos o tasas
    # segun otras columnas.
    if (_hay_raiz(tokens, ("arbol",))
            or (_hay_raiz(tokens, ("regla", "reglas"))
                and _hay_raiz(tokens, ("predic", "predig",
                                       "predec", "anticip",
                                       "clasific", "acierto",
                                       "comprara", "compraran")))):
        conceptos.add("arbol_reglas")
    if ("roc" in tokens or "auc" in tokens
            or _hay_raiz(tokens, ("sensibilidad",
                                  "especificidad"))
            or (_hay_raiz(tokens, ("puntuacion", "puntaje"))
                and _hay_raiz(tokens, ("separa", "corte",
                                       "acierto", "umbral")))):
        conceptos.add("curva_roc")
    if (_hay_raiz(tokens, ("poisson",))
            or (_hay_raiz(tokens, ("conteo", "conteos", "tasa",
                                   "tasas"))
                and _hay_raiz(tokens, ("segun", "explic",
                                       "llamada", "llegan",
                                       "dia")))):
        conceptos.add("conteos_poisson")
    # Acuerdo entre jueces es ICC; concordancia entre metodos
    # o aparatos de medicion es Bland-Altman.
    if ("icc" in tokens
            or (_hay_raiz(tokens, ("acuerdo", "concordancia",
                                   "concuerdan"))
                and _hay_raiz(tokens, ("juez", "jueces",
                                       "evaluador",
                                       "mediciones")))):
        conceptos.add("acuerdo_jueces")
    if (_hay_raiz(tokens, ("bland", "altman"))
            or (_hay_raiz(tokens, ("concuerdan", "concordancia",
                                   "acuerdo"))
                and _hay_raiz(tokens, ("metodo", "aparato",
                                       "instrumento",
                                       "dispositivo"))
                and not _hay_raiz(tokens, ("juez", "jueces",
                                           "evaluador",
                                           "corrector")))):
        conceptos.add("concordancia_metodos")
    # Mapa por zona, relacion que cambia segun una tercera,
    # efecto a traves de otra y red de relaciones.
    if _hay_raiz(tokens, ("mapa",)):
        conceptos.add("mapa_zona")
    if ((_hay_raiz(tokens, ("relacion", "efecto"))
         and _hay_raiz(tokens, ("cambia", "cambian", "distinta",
                                "distinto", "depende",
                                "moderacion"))
         and _hay_raiz(tokens, ("segun", "zona", "canal",
                                "tercera", "grupo")))
            or _hay_raiz(tokens, ("moderacion",))):
        conceptos.add("moderacion")
    if (_hay_raiz(tokens, ("mediacion", "mediador"))
            or _cerca(tokens, ("a",), ("traves",), ventana=1)
            or (_hay_raiz(tokens, ("pasando", "pasa"))
                and _cerca(tokens, ("por",),
                           ("visita", "otra", "tercera"),
                           ventana=3)
                and _hay_raiz(tokens, ("efecto", "ventas",
                                       "publicidad")))):
        conceptos.add("mediacion")
    if ((_hay_raiz(tokens, ("red",))
         and _hay_raiz(tokens, ("relacion", "contacto",
                                "persona", "variable")))
            or _cerca(tokens, ("quien",), ("relaciona",),
                      ventana=3)
            or _hay_raiz(tokens, ("centralidad", "arista"))):
        conceptos.add("red_relaciones")
    # Potencia contada como cuanta gente hace falta encuestar
    # para que una diferencia se note o se detecte.
    if ("auditoria" not in conceptos
            and _hay_raiz(tokens, ("necesito", "necesita",
                                   "necesitamos", "cuanta",
                                   "cuantas", "cuantos"))
            and _hay_raiz(tokens, ("encuest", "entrevist",
                                   "gente", "persona", "casos"))
            and _hay_raiz(tokens, ("diferencia", "efecto",
                                   "note", "notar", "detect"))):
        conceptos.add("tamano_muestra")
    # Margen restando el coste al precio en una columna es la
    # calculadora, en Trabajo, como el coste por unidad.
    if (_hay_raiz(tokens, ("margen", "beneficio"))
            and _hay_raiz(tokens, ("restando", "resta",
                                   "descontando", "descuenta"))
            and _hay_raiz(tokens, ("coste", "costo", "gasto"))
            and _hay_raiz(tokens, ("precio", "columna",
                                   "producto"))):
        conceptos.add("margen_resta")
    if (_cerca(tokens, ("lista",), ("materiales",), ventana=2)
            or _hay_raiz(tokens, ("explota", "explotar",
                                  "explosion"))
            or (_hay_raiz(tokens, ("falta", "faltan", "que"))
                and _hay_raiz(tokens, ("comprar", "compra"))
                and _hay_raiz(tokens, ("almacen", "existencia",
                                       "fabricar", "material")))):
        conceptos.add("necesidades_compra")
    if (_hay_raiz(tokens, ("suma", "sumar", "resta", "restar",
                           "anade", "anadir"))
            and _hay_raiz(tokens, ("dia", "dias"))
            and _hay_raiz(tokens, ("fecha",))):
        conceptos.add("fechas_operacion")
    # Resto de piezas vivas de Trabajo, por su oficio.
    if (_hay_raiz(tokens, ("correg", "corrige", "editar",
                           "edita"))
            and _hay_raiz(tokens, ("celda", "dato", "concreta",
                                   "concreto", "mano"))):
        conceptos.add("corregir_celda")
    if ((_hay_raiz(tokens, ("genera", "generar", "combinacion"))
         and _hay_raiz(tokens, ("esperada", "esperadas",
                                "deberian", "cada", "combinacion")))
            or _cerca(tokens, ("cada",), dimension, ventana=2)
            and _cerca(tokens, ("con", "cada"), dimension,
                       ventana=3)
            and _hay_raiz(tokens, ("deberian", "esperada",
                                   "esperadas", "llegar"))):
        conceptos.add("generar_esperadas")
    if (_cerca(tokens, ("valor",), ("fijo", "fija"), ventana=1)
            or (_hay_raiz(tokens, ("mismo", "misma", "constante"))
                and _cerca(tokens, ("todas", "todos"),
                           ("fila", "filas"), ventana=2))):
        conceptos.add("valor_fijo")
    if ((_hay_raiz(tokens, ("opera", "operar"))
         and _hay_raiz(tokens, ("valor", "celda", "clave")))
            or _cerca(tokens, ("celda",), ("destino",),
                      ventana=1)):
        conceptos.add("operar_valores")
    if (_hay_raiz(tokens, ("historico", "versiones"))
            or _cerca(tokens, ("valido",), ("desde", "hasta"),
                      ventana=1)
            or (_hay_raiz(tokens, ("foto", "fotos"))
                and _hay_raiz(tokens, ("valia", "cambio",
                                       "cambios", "mes")))):
        conceptos.add("historico_cambios")
    if (_hay_raiz(tokens, ("crea", "crear", "genera",
                           "generar"))
            and "calendario" in conceptos):
        conceptos.add("crear_calendario")
    if (_hay_raiz(tokens, ("organigrama", "jerarquia"))
            or (_hay_raiz(tokens, ("jefe", "jefes"))
                and _hay_raiz(tokens, ("dependen", "ruta",
                                       "nivel", "direccion")))):
        conceptos.add("organigrama")
    if _hay_raiz(tokens, ("python", "pandas")):
        conceptos.add("codigo_python")
    # Resto de piezas vivas del banco R, por su oficio.
    if (_hay_raiz(tokens, ("carga", "cargar", "elegir",
                            "elige"))
         and _hay_raiz(tokens, ("tabla", "salida"))
         and _hay_raiz(tokens, ("mesa", "banco", "trabajo"))):
        conceptos.add("elegir_tabla_r")
    if (_hay_raiz(tokens, ("binomial",))
            or (_hay_raiz(tokens, ("proporcion",))
                and _hay_raiz(tokens, ("esperada", "esperado",
                                       "encaja", "difiere")))):
        conceptos.add("proporcion_esperada")
    if (_hay_raiz(tokens, ("intervalo",))
            and _hay_raiz(tokens, ("proporcion", "valores",
                                   "verdad"))):
        conceptos.add("intervalo_proporcion")
    if (_hay_raiz(tokens, ("factorial",))
            or (_hay_raiz(tokens, ("item", "items"))
                and _hay_raiz(tokens, ("factor", "factores")))):
        conceptos.add("factorial")
    if (_hay_raiz(tokens, ("bosque",))
            or _cerca(tokens, ("random",), ("forest",),
                      ventana=1)):
        conceptos.add("bosque_aleatorio")
    if (_hay_raiz(tokens, ("arima", "estacionariedad",
                           "espectral"))):
        conceptos.add("arima")
    if ((_cerca(tokens, ("dentro",),
                ("centro", "centros", "sede", "persona",
                 "tienda", "grupo", "grupos"), ventana=2)
         and _hay_raiz(tokens, ("grupo", "grupos")))
            or _hay_raiz(tokens, ("mixto", "mixtos"))
            or (_cerca(tokens, ("teniendo",), ("cuenta",),
                       ventana=1)
                and _hay_raiz(tokens, ("sede", "centro",
                                       "persona", "tienda"))
                and _hay_raiz(tokens, ("cada", "fila",
                                       "filas")))):
        conceptos.add("grupos_dentro")
    if (_cerca(tokens, ("valor",), ("referencia",), ventana=2)
            or _cerca(tokens, ("contra",), ("referencia",),
                      ventana=2)):
        conceptos.add("contra_referencia")
    if (_hay_raiz(tokens, ("tost", "equivalencia"))
            or (_hay_raiz(tokens, ("equivalente", "equivalentes",
                                   "iguales"))
                and _hay_raiz(tokens, ("margen", "practicos",
                                       "practicas")))):
        conceptos.add("equivalencia_tost")
    if (_hay_raiz(tokens, ("ancova",))
            or _cerca(tokens, ("ajustando", "ajustar"),
                      ("por",), ventana=1)
            or (_cerca(tokens, ("teniendo",), ("cuenta",),
                       ventana=1)
                and _hay_raiz(tokens, ("columna", "variable"))
                and _hay_raiz(tokens, ("influye", "influyen",
                                       "otra")))):
        conceptos.add("ajustar_ancova")
    if (_hay_raiz(tokens, ("manova",))
            or (_hay_raiz(tokens, ("varias", "varios"))
                and _hay_raiz(tokens, ("medida", "medidas",
                                       "respuesta",
                                       "respuestas"))
                and _hay_raiz(tokens, ("vez", "conjunto")))):
        conceptos.add("varias_medidas_manova")
    if (_hay_raiz(tokens, ("mcnemar",))
            or (_hay_raiz(tokens, ("proporcion",))
                and "antes" in conceptos
                and "despues" in conceptos)):
        conceptos.add("proporcion_antes_despues")
    if _hay_raiz(tokens, ("bayes", "bayesiana", "bayesiano")):
        conceptos.add("factor_bayes")
    if (_hay_raiz(tokens, ("diagnostico",))
            or (_hay_raiz(tokens, ("residuo", "residuos"))
                and _hay_raiz(tokens, ("grafico", "caja",
                                       "dispersion")))):
        conceptos.add("grafico_diagnostico")
    if (_cerca(tokens, ("codigo",), ("r",), ventana=1)
            or _cerca(tokens, ("mi",), ("codigo",), ventana=1)
            and "r" in tokens):
        conceptos.add("codigo_r")
    # -- Relaciones: estructura, no frases. --
    # Misma cosa N veces y una sola es quitar repetidos, tambien
    # sin decir repetidos. Cuantas veces sale cada valor sigue
    # en contar valores: alli no hay misma cosa ni una sola.
    if ("veces" in conceptos
            and ("mismo" in conceptos
                 or _hay_raiz(tokens, ("aparec", "sale", "salen")))
            and (_cerca(tokens, ("una", "uno"), ("sola", "solo"),
                        ventana=1)
                 or _cerca(tokens, ("deja", "qued", "quiero"),
                           ("uno", "una"), ventana=3))):
        conceptos.add("repetidos_deja_uno")
        conceptos.add("repetidas_fila")
    # Rellenar con la de arriba: ponle/ponme y el valor anterior
    # completan el hueco. Avisar de la falta es calidad y
    # rechazar la fila, incompletas: ninguna de las dos escribe.
    hueco_dato_1 = _hay_raiz(
        tokens, ("falt", "vaci", "blanc", "huec"))
    if hueco_dato_1 and (
            _hay_raiz(tokens, ("ponle", "ponme", "poniendo",
                               "escribele", "complet", "rellen"))
            or _hay_raiz(tokens, ("arriba", "anterior",
                                  "encima"))):
        conceptos.add("rellenar_escribe")
    # Falta un campo y la fila se rechaza: filas incompletas,
    # tambien sin verbo de fuera («esa fila no me sirve»).
    campos_dato = ("telefono", "correo", "direccion", "ciudad",
                   "provincia", "nombre", "fecha", "campo",
                   "dato", "importe", "cliente")
    if ((_cerca(tokens, ("falta", "falte", "faltan", "sin"),
                campos_dato, ventana=4))
            and _hay_raiz(tokens, ("fuera", "descart", "quit",
                                   "elimin", "borr"))
            or (_cerca(tokens, ("falta", "falte", "faltan"),
                       campos_dato, ventana=4)
                and _cerca(tokens, ("no",),
                           ("sirve", "vale", "valen", "sirven"),
                           ventana=3))):
        if ("rellenar_escribe" not in conceptos
                and "filas_en_blanco" not in conceptos
                and not _hay_raiz(tokens, ("avis", "dime"))):
            conceptos.add("filas_incompletas")
    # Huecos que sobran en el texto: de mas, al principio, al
    # final o entre palabras es limpiar espacios, no rellenar
    # una celda vacia.
    if (_hay_raiz(tokens, ("huec", "espaci", "blanc"))
            and (_cerca(tokens, ("de",), ("mas",), ventana=1)
                 or "sobrante" in conceptos
                 or _hay_raiz(tokens, ("principio", "final"))
                 or _cerca(tokens, ("entre",), ("palabra",),
                           ventana=1))):
        conceptos.add("espacios_sobrantes")
        if not _hay_raiz(tokens, ("rellen", "complet")):
            conceptos.discard("rellenar_escribe")
    # Donde ponga/diga X tiene que poner/decir Y: buscar y
    # reemplazar sin decir reemplazar. Una columna que ponga un
    # valor en todas las filas, sin donde, es valor fijo.
    if ((_cerca(tokens, ("donde",),
                ("ponga", "pone", "diga", "dice", "ponia"),
                ventana=2)
         and _hay_raiz(tokens, ("poner", "decir", "debe",
                                "tiene", "ponle")))
            or (_hay_raiz(tokens, ("cambi", "sustitu"))
                and "por" in tokens
                and _cerca(tokens, ("toda", "todas"),
                           ("columna",), ventana=2))):
        conceptos.add("buscar_reemplazar")
    # Ver las filas malas sin borrarlas: la negacion cerca del
    # verbo de fuera niega quitar errores y ver confirma ver.
    negacion_fuera = _cerca(
        tokens, ("no", "sin", "nunca"),
        ("borr", "elimin", "quit", "descart"), ventana=3)
    filas_malas = (
        _cerca(tokens, filas_noun_1, ("mala", "malas", "malo",
                                     "malos"), ventana=2)
        or (_hay_raiz(tokens, ("fall",))
            and _hay_raiz(tokens, filas_noun_1 + ("aparte",)))
        or _hay_raiz(tokens, ("error", "apartad")))
    if ((_hay_raiz(tokens, ("ver", "ensen", "mostr", "muestr",
                            "aparte"))
         and filas_malas)
            or (negacion_fuera and filas_malas
                and _hay_raiz(tokens, ("ver", "ensen", "mostr",
                                       "aparte", "solo")))):
        conceptos.add("ver_errores")
    if negacion_fuera and filas_malas:
        conceptos.discard("quitar_errores")
    # Regla de negocio que marca o senala: comprobar calidad,
    # tambien sin decir comprobar. Formato es comprobar datos.
    if (_hay_raiz(tokens, ("regla", "reglas"))
            and _hay_raiz(tokens, ("negocio", "marca", "senala",
                                   "avisa", "detecta", "rompen",
                                   "rompe"))
            and _hay_raiz(tokens, ("marca", "senala", "avisa",
                                   "detecta", "comprueb",
                                   "comprob", "rompen",
                                   "rompe"))):
        conceptos.add("calidad_regla")
    # Parecidos entre listas con pareja propuesta: buscar
    # parecidos, no segmentar entre si ni filas sin pareja.
    if (_hay_raiz(tokens, ("parec",))
            and (_cerca(tokens, ("entre",),
                        ("lista", "listas", "tabla", "tablas"),
                        ventana=3)
                 or "otra_tabla" in conceptos
                 or "no_coincide" in conceptos)
            and not _hay_raiz(tokens, ("segment",))):
        conceptos.add("parecidos_entre_listas")
        conceptos.difference_update(
            {"segmentar_variante", "parecido_entre",
             "sin_pareja_llano"})
    # Una fila por cada dia es crear un calendario, no generar
    # combinaciones esperadas de cada dimension con cada una.
    if (_cerca(tokens, ("fila", "filas"), ("dia", "dias"),
               ventana=4)
            and _hay_raiz(tokens, ("genera", "generar", "crea",
                                   "crear", "tabla",
                                   "calendario", "ano", "mes"))
            and "combinacion" not in " ".join(tokens)):
        conceptos.add("crear_calendario")
        conceptos.discard("generar_esperadas")
    # Columna que diga/ponga X si pasa algo y Y si no: columna
    # segun condicion, no la calculadora. Y columna que ponga
    # o lleve un valor en todas las filas, sin operacion entre
    # columnas, es columna con valor fijo.
    if ("columna" in conceptos and "si" in tokens
            and (_cerca(tokens, ("si",), ("no",), ventana=1)
                 or _cerca(tokens, ("caso",), ("contrario",),
                           ventana=1)
                 or _hay_raiz(tokens, ("diga", "dice", "ponga",
                                        "marca", "etiqueta")))):
        conceptos.add("columna_condicion")
    if ("columna" in conceptos
            and _cerca(tokens, ("todas", "todos"),
                       ("fila", "filas"), ventana=2)
            and _hay_raiz(tokens, ("ponga", "lleve", "diga",
                                   "tenga", "mismo", "misma",
                                   "fijo", "fija", "constante"))
            and "columna_condicion" not in conceptos
            and not _hay_raiz(
                tokens, ("multiplic", "divid", "sumar", "restar",
                         "ratio", "margen", "redonde", "numer",
                         "correlativ"))):
        conceptos.add("valor_fijo")
    # Valores concretos localizados por su clave: modificar
    # valor, no cambiar el tipo ni corregir una celda a mano.
    if (_hay_raiz(tokens, ("concreto", "concretos", "concreta",
                           "concretas"))
            and _hay_raiz(tokens, ("busc", "localiz", "clave",
                                   "codigo", "numero",
                                   "referencia"))
            and _hay_raiz(tokens, ("cambi", "modific",
                                   "actualiz", "opera"))):
        conceptos.add("operar_valores")
        conceptos.add("valores_concretos_clave")
    # Renombrar un campo a otro nombre, sin decir columna y sin
    # ser el proyecto: seleccionar y renombrar.
    if (_hay_raiz(tokens, ("renombr", "rebautiz"))
            and not _hay_raiz(tokens, ("proyecto",))
            and (_cerca(tokens, ("renombr", "rebautiz"),
                        ("a",), ventana=4)
                 or "columna" in conceptos)):
        conceptos.add("renombrar_columna")
        if _hay_raiz(tokens, ("solo", "sola", "qued")):
            conceptos.add("elegir_columnas")
    # Media de los ultimos meses/dias/semanas y acumulado con
    # por mes de paso: acumulado y media movil, no agrupar.
    if ((_hay_raiz(tokens, ("media", "promedio"))
         and _cerca(tokens, ("ultimo", "ultimos", "ultima",
                             "ultimas"),
                    ("mes", "meses", "dia", "dias", "semana",
                     "semanas", "fila", "filas"), ventana=3))
            or ("acumulado" in conceptos
                and _hay_raiz(tokens, ("ultimo", "ultimos",
                                       "ultima", "ultimas")))):
        conceptos.add("media_movil")
        conceptos.add("acumulado")
    # Ultima compra/venta/factura de cada grupo: ultima fila de
    # cada grupo. Reciente frente a antigua sigue ordenando.
    if ("cada" in conceptos
            and _hay_raiz(tokens, ("compra", "venta", "factura",
                                   "visita", "pago", "recibo",
                                   "albaran", "entrega", "cobro",
                                   "apunte", "lectura",
                                   "movimiento", "pedido",
                                   "ficha", "fila", "registro"))
            and (_hay_raiz(tokens, ("reciente", "ultima",
                                    "ultimo"))
                 )
            and "direccion_orden" not in conceptos):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
    # Caduque/venza cambian la raiz; dias que faltan o quedan
    # para que caduque o venza son vencimientos.
    if (_hay_raiz(tokens, ("caduq", "venz"))
            or (_hay_raiz(tokens, ("dia", "dias"))
                and _hay_raiz(tokens, ("falta", "faltan",
                                       "queda", "quedan"))
                and _hay_raiz(tokens, ("caduc", "venc",
                                       "expir")))):
        conceptos.add("vencimiento")
    # Partir de o usar la salida de Trabajo preparada para
    # analizarla es elegir la tabla de entrada del banco R.
    if (_hay_raiz(tokens, ("salida",))
            and _hay_raiz(tokens, ("trabajo", "preparada",
                                   "preparado"))
            and _hay_raiz(tokens, ("analiz", "entrada", "mesa",
                                   "banco", "parte", "usa",
                                   "usar", "carga", "cargar",
                                   "elegir", "elige",
                                   "empieza", "partir"))):
        conceptos.add("elegir_tabla_r")
    # Entre que valores o en que rango estara de verdad la
    # proporcion: intervalo de una proporcion, no contar
    # valores ni contrastarla con la esperada.
    if (_hay_raiz(tokens, ("proporcion", "porcentaje"))
            and (_hay_raiz(tokens, ("intervalo",))
                 or (_hay_raiz(tokens, ("verdad", "verdadera",
                                         "verdadero", "real"))
                     and _hay_raiz(tokens, ("entre", "rango",
                                            "valores",
                                            "margen"))))
            and not _hay_raiz(tokens, ("esperada", "esperado",
                                       "encaja"))):
        conceptos.add("intervalo_proporcion")
        conceptos.discard("proporcion_suelta")
    # Cada uno dentro de un centro/clase/escuela al comparar:
    # grupos dentro de grupos (mixtos), teniendo en cuenta la
    # anidacion. Ajustar por una columna sigue en ANCOVA.
    if (_cerca(tokens, ("dentro",),
               ("centro", "centros", "sede", "sedes", "escuela",
                "clase", "hospital", "clinica", "tienda",
                "grupo", "grupos", "persona"), ventana=3)
            and ("cada" in conceptos
                 or _cerca(tokens, ("teniendo",), ("cuenta",),
                           ventana=2)
                 or _hay_raiz(tokens, ("grupo", "grupos",
                                        "paciente", "alumno",
                                        "persona")))):
        conceptos.add("grupos_dentro")
    # -- Relaciones: estructura, no frases. --
    filas_noun_2 = ("fila", "filas", "renglon", "renglones",
                    "registro", "registros", "linea", "lineas")
    # Donde ponga/diga X, que ponga/diga Y: el segundo verbo en
    # cualquier forma tambien reemplaza, no solo el infinitivo.
    formas_poner_decir = (
        "ponga", "pone", "ponen", "ponia", "poner", "pongan",
        "diga", "dice", "dicen", "decia", "decir", "digan")
    if ("donde" in tokens
            and sum(1 for t in tokens
                    if t in formas_poner_decir) >= 2):
        conceptos.add("buscar_reemplazar")
    # Fuera las filas que no encajan con lo que deberia ser cada
    # columna o campo: quitar filas con errores, tambien sin
    # decir tipo. Verlas sin borrarlas sigue en ver errores.
    if (_hay_raiz(tokens, ("fuera", "descart", "elimin", "quit",
                           "borr"))
            and _hay_raiz(tokens, filas_noun_2)
            and (_hay_raiz(tokens, ("error",))
                 or _cerca(tokens, ("no",),
                           ("encaj", "cuadr"), ventana=2)
                 or _hay_raiz(tokens, ("invalid", "errone")))
            and not _hay_raiz(tokens, ("ver", "verlas", "verlos",
                                       "ensen", "mostr"))
            and not _cerca(tokens, ("no", "sin", "nunca"),
                           ("borr", "elimin", "quit",
                            "descart"), ventana=3)):
        conceptos.add("quitar_errores")
    # Traer o copiar un dato desde una fuente o por su clave sin
    # multiplicar filas es buscar en otra tabla. Pegar o cruzar
    # dos tablas sigue en unir; parecidos, en buscar parecidos.
    if ("parecido" not in conceptos
            and "vigente" not in conceptos
            and _hay_raiz(tokens, ("trae", "traer", "traiga",
                                   "copia", "copiar", "copiame",
                                   "pasame"))
            and _hay_raiz(tokens, ("precio", "telefono",
                                   "direccion", "correo",
                                   "nombre", "dato", "columna"))
            and (_hay_raiz(tokens, ("tarifa", "listin",
                                    "catalogo", "agenda",
                                    "lista", "tabla", "hoja",
                                    "fichero", "archivo"))
                 or _cerca(tokens, ("por",),
                           ("referencia", "codigo", "clave"),
                           ventana=3)
                 or (_hay_raiz(tokens, ("sin",))
                     and _hay_raiz(tokens, ("duplic", "dupliqu",
                                            "multiplic",
                                            "multipliqu"))))):
        conceptos.add("traer_dato")
    # Precio, tarifa o valor que estaba en vigor, vigente, valia
    # o regia el dia o la fecha de cada fila: valor vigente.
    if (_hay_raiz(tokens, ("precio", "tarifa", "valor"))
            and (_cerca(tokens, ("en",), ("vigor",), ventana=1)
                 or _hay_raiz(tokens, ("vigente", "valia",
                                       "regia", "regian")))
            and _hay_raiz(tokens, ("dia", "fecha", "cuando",
                                   "cada", "entonces"))):
        conceptos.add("vigente")
    # Cambiar un campo de la fila identificada por su codigo,
    # numero, referencia o clave es modificar valor, tambien sin
    # decir concretos. Celda a mano y cambiar el tipo, aparte.
    if (_hay_raiz(tokens, ("cambi", "modific", "actualiz",
                           "correg", "corrig"))
            and (_cerca(tokens, ("con",),
                        ("codigo", "numero", "referencia",
                         "clave"), ventana=2)
                 or _cerca(tokens, ("por",),
                           ("codigo", "numero", "referencia",
                            "clave"), ventana=3))
            and _hay_raiz(tokens, ("busc", "localiz", "con",
                                   "correo", "telefono",
                                   "direccion", "precio",
                                   "nombre", "campo", "dato"))):
        conceptos.add("operar_valores")
        conceptos.add("valores_concretos_clave")
    # Quitar la columna aunque se nombren las filas que se dejan
    # igual: eliminar columnas manda el objeto quitado.
    if (_cerca(tokens, ("elimin", "borr", "quit", "suprim"),
               ("columna", "campo"), ventana=3)
            and "columna_nueva" not in conceptos):
        conceptos.add("eliminar_columna")
    # Elegir, eligiendo o llevarse la tabla o salida limpia o
    # preparada al banco, la mesa o el analisis es elegir la
    # tabla de entrada de R. Elegir columnas es otra pieza.
    if ((_cerca(tokens, ("eleg", "elig", "escog"),
                ("tabla", "salida"), ventana=3)
         or _cerca(tokens, ("llevar", "llevate", "llevarme",
                            "empieza", "empezar", "partir",
                            "usa", "usar", "carga", "cargar"),
                   ("tabla", "salida"), ventana=4))
            and _hay_raiz(tokens, ("analisis", "analiz",
                                   "banco", "mesa", "limpia",
                                   "limpio", "preparada",
                                   "preparado", "salida"))):
        conceptos.add("elegir_tabla_r")
    # Columna con un valor igual, el mismo o fijo para todas las
    # filas, sin operacion ni condicion: valor fijo, no un hueco.
    if ("columna" in conceptos
            and _cerca(tokens, ("todas", "todos"),
                       ("fila", "filas"), ventana=2)
            and _hay_raiz(tokens, ("igual", "mismo", "misma",
                                   "fijo", "fija",
                                   "constante"))
            and "columna_condicion" not in conceptos
            and not _hay_raiz(
                tokens, ("multiplic", "multipliqu", "divid",
                         "sumar", "restar", "ratio", "margen"))):
        conceptos.add("valor_fijo")
    # Vacio que se quita no se rellena: filas totalmente en
    # blanco que estorban o sobran, y filas a las que les falte
    # un campo y se apartan o descartan. «Completamente» y
    # «relleno» como estado no son la orden de completar.
    if (_hay_raiz(tokens, filas_noun_2)
            and _hay_raiz(tokens, ("totalmente", "completamente",
                                   "enteras", "enteros"))
            and _hay_raiz(tokens, ("blanc", "vaci"))
            and _hay_raiz(tokens, ("estorban", "sobran",
                                   "fuera", "quit", "elimin",
                                   "hay", "salen", "descart"))
            and not _hay_raiz(tokens, ("ver", "verlas",
                                       "verlos", "ensen",
                                       "mostr"))):
        conceptos.add("filas_en_blanco")
    campos_dato_1 = ("telefono", "correo", "direccion",
                     "ciudad", "provincia", "nombre", "fecha",
                     "campo", "dato", "importe", "cliente")
    # Sin ningun dato es fila vacia, no incompleta: incompleta
    # es que falte un campo concreto y el resto este.
    if (_hay_raiz(tokens, ("fuera", "descart", "apart",
                           "elimin", "quit", "borr"))
            and _hay_raiz(tokens, filas_noun_2)
            and _cerca(tokens, ("sin",),
                       ("ningun", "ninguna"), ventana=2)):
        conceptos.add("filas_en_blanco")
    if (_hay_raiz(tokens, ("fuera", "descart", "apart",
                           "elimin", "quit", "borr"))
            and _cerca(tokens, ("falta", "falte", "faltan",
                                "sin"), campos_dato_1,
                       ventana=4)
            and not _cerca(tokens, ("sin",),
                           ("ningun", "ninguna"), ventana=2)):
        conceptos.add("filas_incompletas")
    # Texto o informe con huecos para las cifras presenta, no
    # completa celdas: escribir texto con cifras en R.
    if (_hay_raiz(tokens, ("texto", "informe", "parrafo"))
            and _hay_raiz(tokens, ("huec",))
            and _hay_raiz(tokens, ("cifr", "numero", "numeros",
                                   "porcentaje", "ciento"))):
        conceptos.add("texto_con_cifras")
    if ({"filas_en_blanco", "filas_incompletas",
         "texto_con_cifras"} & conceptos
            and not any(t in ("rellenar", "rellena", "rellene",
                              "completar", "completa",
                              "complete", "ponle", "ponme")
                        for t in tokens)):
        conceptos.discard("rellenar_escribe")
    if "texto_con_cifras" in conceptos:
        conceptos.discard("rellenar_escribe")
    # Ver solo o unicamente las que cumplen es filtrar, tambien
    # con plazo: sin cobrar o entregar pasados N dias filtra,
    # no calcula dias entre fechas.
    if (_cerca(tokens, ("ver", "mostr", "muestr", "ensen"),
               ("solo", "sola", "solamente", "unicamente"),
               ventana=3)):
        conceptos.add("filtro_fuerte")
    if (_cerca(tokens, ("sin",),
               ("cobrar", "pagar", "entregar", "cobrado",
                "pagado"), ventana=2)
            and _hay_raiz(tokens, ("pasados", "pasadas",
                                   "pasado", "pasada"))
            and _hay_raiz(tokens, ("dia", "dias"))):
        conceptos.add("filtro_fuerte")
        conceptos.discard("dias_entre")
    # Apartarse o desviarse del objetivo, la meta o la
    # referencia marcada es comparar contra una referencia.
    if (_hay_raiz(tokens, ("apart", "desvia", "desvian",
                           "difier", "difiere"))
            and _hay_raiz(tokens, ("objetivo", "meta",
                                   "referencia", "marcado",
                                   "marcada", "fijado",
                                   "fijada"))):
        conceptos.add("contra_referencia")
        conceptos.discard("dias_entre")
    # Quedarse con digitos o letras de un texto, del principio o
    # del final, es parte del texto, no filtrar filas.
    if (_cerca(tokens, ("primeros", "primeras", "ultimos",
                         "ultimas"),
                ("digito", "digitos", "letra", "letras",
                 "caracter", "caracteres"), ventana=3)
         or _cerca(tokens, ("parte",),
                   ("letra", "letras", "digito", "digitos",
                    "texto"), ventana=3)
         or _cerca(tokens, ("letra", "letras", "digito",
                            "digitos"),
                   ("principio", "final", "comienzo"),
                   ventana=3)):
        conceptos.add("parte_del_texto")
    # Primeros digitos de importes o facturas que parecen
    # manipulados es Benford, no quedarse con parte del texto.
    if "digitos_manipulados" in conceptos:
        conceptos.discard("parte_del_texto")
    # Quedarse o dejarse solo con N columnas y cambiarles el
    # titulo o el nombre es seleccionar y renombrar columnas.
    if (_cerca(tokens, ("solo", "sola", "solamente"),
               ("columna", "columnas"), ventana=4)
            and _hay_raiz(tokens, ("qued", "deja", "dejame",
                                   "quiero", "eleg", "elig"))):
        conceptos.add("elegir_columnas")
    if ("columna" in conceptos
            and _cerca(tokens, ("cambi",),
                       ("titulo", "nombre"), ventana=3)):
        conceptos.add("renombrar_columna")
        if _hay_raiz(tokens, ("solo", "sola", "qued", "deja")):
            conceptos.add("elegir_columnas")
    # Girar la tabla: columna por dimension a fila por cada una
    # y al reves; el orden de nombrar columna y fila manda el
    # sentido. Combinaciones cada con cada es otra pieza.
    pos_columna_1 = _posiciones(tokens, ("columna", "columnas"))
    pos_fila_1 = _posiciones(tokens, ("fila", "filas"))
    if (pos_columna_1 and pos_fila_1
            and "combinacion" not in " ".join(tokens)
            and "combinaciones" not in tokens
            and _cerca(tokens, ("columna", "columnas"),
                       ("por", "para"), ventana=2)
            and _cerca(tokens, ("fila", "filas"),
                       ("por", "para"), ventana=2)):
        if pos_columna_1[0] < pos_fila_1[0]:
            conceptos.add("columnas_a_filas")
        else:
            conceptos.add("filas_a_columnas")
    # Apilar archivos, tablas o ficheros uno debajo de otro en
    # una sola tabla no une columnas de la misma fila.
    if (_hay_raiz(tokens, ("archivo", "archivos", "tabla",
                           "tablas", "fichero", "ficheros",
                           "hoja", "hojas"))
            and _hay_raiz(tokens, ("debajo",))
            and _hay_raiz(tokens, ("junt", "pon", "une",
                                   "unir", "apil", "coloc"))):
        conceptos.add("apilar")
        conceptos.discard("unir_textos")
        conceptos.discard("unir_columnas")
    # Arqueo: lo que deberia haber o lo esperado frente a lo
    # contado o real, y si cuadra dentro de una tolerancia.
    if ((_hay_raiz(tokens, ("deberia", "esperado", "esperada",
                            "teorico"))
         and _hay_raiz(tokens, ("contad", "contarlo", "real",
                                "caja"))
         and _hay_raiz(tokens, ("cuadr", "diferencia",
                                "dentro", "tolerancia",
                                "falta")))
            or (_hay_raiz(tokens, ("caja",))
                and _hay_raiz(tokens, ("contad", "contarlo"))
                and _hay_raiz(tokens, ("cuadr",)))):
        conceptos.add("falta_cobrar")
        conceptos.discard("conciliar_dos")
    # Comprobar o revisar si cada valor viene como fecha, numero
    # o texto es comprobar datos. Venir como texto y quererlo
    # como numero, sin comprobar, sigue en cambiar el tipo.
    if (_hay_raiz(tokens, ("comprob", "comprueb", "revis",
                           "verific", "valid"))
            and _cerca(tokens, ("como",),
                       ("fecha", "numero", "numeros",
                        "texto"), ventana=2)):
        conceptos.add("comprobar_formato")
    # Foto repetida cada semana o mes y desde cuando vale cada
    # precio o tarifa: reconstruir el historico de cambios.
    if ((_hay_raiz(tokens, ("foto", "fotos", "instantanea"))
         and _hay_raiz(tokens, ("semana", "mes", "meses",
                                "cada")))
            or (_cerca(tokens, ("desde",), ("cuando",),
                       ventana=1)
                and _hay_raiz(tokens, ("vale", "valia",
                                       "cambio", "cambios")))):
        conceptos.add("historico_cambios")
    # Porcentaje o proporcion que se esperaba y encaja o no lo
    # observado es binomial, no comparar generico ni intervalo.
    if ((_hay_raiz(tokens, ("porcentaje", "proporcion"))
         or _cerca(tokens, ("por",), ("ciento",), ventana=1))
            and (_hay_raiz(tokens, ("esperaba", "esperado",
                                    "esperada", "espero",
                                    "previsto", "encaja"))
                 or _cerca(tokens, ("contaba",), ("con",),
                           ventana=1))
            and not _hay_raiz(tokens, ("intervalo", "rango"))):
        conceptos.add("proporcion_esperada")
    # Conjunto de medidas o respuestas a la vez es MANOVA,
    # tambien sin decir varias.
    if ((_cerca(tokens, ("conjunto",),
                ("medida", "medidas", "respuesta",
                 "respuestas", "variable", "variables"),
                ventana=3)
         and _hay_raiz(tokens, ("vez", "juntas", "juntos")))
            or _cerca(tokens, ("medida", "medidas",
                               "respuesta", "respuestas"),
                      ("vez",), ventana=3)):
        conceptos.add("varias_medidas_manova")
    # Dos aparatos, metodos o instrumentos que miden la misma
    # cosa o uno se desvia del otro: Bland-Altman. Dos jueces
    # que puntuan lo mismo siguen en ICC.
    if (_hay_raiz(tokens, ("dos", "ambos", "ambas"))
            and _hay_raiz(tokens, ("aparato", "aparatos",
                                   "metodo", "metodos",
                                   "instrumento",
                                   "instrumentos",
                                   "dispositivo",
                                   "termometro", "bascula",
                                   "medidor"))
            and _hay_raiz(tokens, ("miden", "mide", "misma",
                                   "mismo", "desvia",
                                   "concuerdan", "dan"))):
        conceptos.add("concordancia_metodos")
    # Margen como precio menos coste en una columna es la
    # calculadora, en Trabajo, tambien sin decir restando.
    if (_hay_raiz(tokens, ("margen", "beneficio"))
            and _hay_raiz(tokens, ("precio",))
            and _hay_raiz(tokens, ("coste", "costo", "gasto"))
            and _hay_raiz(tokens, ("menos", "restando",
                                   "resta", "descontando"))):
        conceptos.add("margen_resta")
    # Codigo propio en R, con palabras entre codigo y R, es mi
    # codigo R, no escribir texto con cifras.
    if (_cerca(tokens, ("codigo",), ("r",), ventana=3)
            or (_hay_raiz(tokens, ("programar", "escribir",
                                   "escrib"))
                and _hay_raiz(tokens, ("codigo",))
                and "r" in tokens)):
        conceptos.add("codigo_r")
    # -- Relaciones: estructura, no frases. --
    filas_noun_3 = ("fila", "filas", "renglon", "renglones",
                    "registro", "registros", "linea", "lineas",
                    "ficha", "fichas")
    # Condicion sin decir columna: si pasa algo que ponga, diga o
    # marque una cosa y si no (o en caso contrario) otra. Donde
    # ponga X que ponga Y sin condicion sigue en reemplazar, y
    # predecir con reglas, en el arbol.
    verbo_etiqueta = _hay_raiz(
        tokens, ("ponga", "pone", "diga", "dice", "marc",
                 "etiquet", "senal", "escrib"))
    polo_contrario_1 = (
        _cerca(tokens, ("si",), ("no",), ventana=1)
        or _cerca(tokens, ("caso",), ("contrario",), ventana=1)
        or _cerca(tokens, ("cuando",), ("no",), ventana=1))
    if (verbo_etiqueta and polo_contrario_1
            and ("si" in tokens or "cuando" in tokens
                 or _cerca(tokens, ("caso",), ("contrario",),
                           ventana=1))):
        conceptos.add("columna_condicion")
    # Valor fijo sin decir todas las filas: el mismo valor en una
    # columna nueva, a cada pedido o en todas las lineas, sin
    # operacion ni condicion. Gana al hueco y al grafico: las lineas
    # del pedido no son forma grafica.
    mismo_valor = any(t in ("mismo", "misma", "igual",
                            "constante", "fijo", "fija")
                      for t in tokens)
    if (mismo_valor
            and ("columna" in conceptos
                 or _cerca(tokens, ("todas", "todos"),
                           ("fila", "filas", "linea", "lineas"),
                           ventana=2)
                 or _cerca(tokens, ("a", "en"),
                           ("cada",), ventana=1))
            and "columna_condicion" not in conceptos
            and "eliminar_columna" not in conceptos
            and "precio_cantidad" not in conceptos
            and not (_cerca(tokens, ("igual",), ("a",),
                            ventana=1)
                     and _hay_raiz(tokens, ("por", "entre",
                                            "menos")))
            and not _hay_raiz(
                tokens, ("multiplic", "multipliqu", "divid",
                         "sumar", "restar", "ratio", "margen",
                         "repet", "repit", "cierre", "pasos"))):
        conceptos.add("valor_fijo")
    # Calculo fila a fila aritmetico entre cantidades: dividir o
    # multiplicar una entre o por otra es la calculadora, hueco
    # declarado, tambien sin decir columna nueva. Convertir
    # unidades es otra pieza: misma familia, origen y destino.
    if ((_hay_raiz(tokens, ("divid", "multiplic", "multipliqu"))
         and _hay_raiz(tokens, ("entre", "por"))
         and not _cerca(tokens, ("sin",),
                        ("multiplic", "multipliqu", "divid"),
                        ventana=3))
            or (_hay_raiz(tokens, ("sumar", "sumando", "restar",
                                   "restando"))
                and "columna" in conceptos)):
        conceptos.add("calculo_fila")
    unidades_1 = ("kilo", "gramo", "litro", "metro", "tonelada",
                  "centimetro", "milimetro", "kilometro",
                  "hectarea", "minuto", "hora", "segundo")
    en_unidad = [i for i, t in enumerate(tokens)
                 if t == "en"
                 and _hay_raiz(tokens[i + 1:i + 2], unidades_1)]
    if (len(en_unidad) >= 2
            and _hay_raiz(tokens, ("viene", "vienen", "pide",
                                   "piden", "necesito",
                                   "necesita", "quiero",
                                   "pasa", "pasar", "convert",
                                   "convier", "ficha",
                                   "etiqueta"))):
        conceptos.add("convertir_unidades")
        conceptos.discard("calculo_fila")
    # No consta y que se escriba un valor es rellenar vacios, no
    # texto con cifras. Fuera las filas sin un campo, tambien
    # diciendo que no se quieren rellenar, es quitar incompletas:
    # el verbo de rellenar negado no enciende rellenar.
    if ((_cerca(tokens, ("no",),
                ("conste", "consta", "venga", "viene", "haya",
                 "tenga", "traiga", "este"), ventana=2)
         or _hay_raiz(tokens, ("falt",)))
            and _hay_raiz(tokens, ("escrib", "ponga", "pon",
                                   "deja", "rellen", "complet"))):
        conceptos.add("rellenar_escribe")
    campos_dato_2 = ("telefono", "correo", "direccion",
                     "ciudad", "provincia", "nombre", "fecha",
                     "campo", "dato", "importe", "precio",
                     "cliente", "pais")
    if (_hay_raiz(tokens, ("fuera", "descart", "apart",
                           "elimin", "quit", "borr"))
            and _hay_raiz(tokens, filas_noun_3)
            and not _cerca(tokens, ("sin",),
                           ("ningun", "ninguna"), ventana=2)
            and (_cerca(tokens, ("sin",), campos_dato_2,
                        ventana=2)
                 or _cerca(tokens, ("no",),
                           ("tienen", "tiene", "traen", "trae",
                            "vienen", "viene"), ventana=2)
                 and _hay_raiz(tokens, campos_dato_2))):
        conceptos.add("filas_incompletas")
    if _cerca(tokens, ("no",), ("rellen", "complet"),
              ventana=3):
        conceptos.discard("rellenar_escribe")
        conceptos.discard("rellenar")
    # Texto, informe o parrafo con huecos para las cifras, los
    # totales o los resultados presenta: escribir texto con
    # cifras en R, no completar celdas de Trabajo.
    if (_hay_raiz(tokens, ("texto", "informe", "parrafo",
                           "frase", "memoria"))
            and _hay_raiz(tokens, ("huec", "cifr"))
            and _hay_raiz(tokens, ("cifr", "numero", "numeros",
                                   "porcentaje", "ciento",
                                   "total", "totales",
                                   "importe", "resultado",
                                   "actualic", "actualiz"))):
        conceptos.add("texto_con_cifras")
        conceptos.discard("rellenar_escribe")
    # Girar sin decir por: como columnas a como filas, y que cada
    # dimension sea una columna con su total o importe. Agrupar y
    # prever penalizan los dos giros en sus perfiles.
    if (_cerca(tokens, ("como",), ("columna", "columnas"),
               ventana=2)
            and _cerca(tokens, ("como",), ("fila", "filas"),
                       ventana=2)):
        conceptos.add("columnas_a_filas")
    if ((_cerca(tokens, ("cada",), dimension, ventana=2)
         and _cerca(tokens, ("sea", "es", "seauna"),
                    ("columna",), ventana=2))
            or (_hay_raiz(tokens, ("gir", "transpon"))
                and _cerca(tokens, ("cada",), dimension,
                           ventana=2)
                and "columna" in conceptos)):
        conceptos.add("filas_a_columnas")
    # Quedarse solo con una lista de campos y cambiar uno por
    # otro nombre es seleccionar y renombrar, sin decir columnas.
    campos_lista = ("nombre", "telefono", "ciudad", "codigo",
                    "precio", "importe", "fecha", "cliente",
                    "correo", "direccion", "provincia",
                    "cantidad", "total", "poblacion")
    n_campos = sum(1 for t in tokens
                   if _hay_raiz([t], campos_lista))
    if ("solo" in conceptos or "sola" in tokens) and (
            _hay_raiz(tokens, ("qued", "deja", "quiero"))) and (
            n_campos >= 3
            or (n_campos >= 2
                and _hay_raiz(tokens, ("cambi", "renombr")))):
        conceptos.add("elegir_columnas")
        if _hay_raiz(tokens, ("cambi", "renombr")):
            conceptos.add("renombrar_columna")
    # Traer un dato por su clave sin multiplicar ni duplicar
    # filas es buscar en otra tabla, sea el dato que sea: el
    # comercial, la zona o el responsable tambien se traen.
    if ("parecido" not in conceptos
            and "vigente" not in conceptos
            and _hay_raiz(tokens, ("trae", "traer", "traiga",
                                   "copia", "copiar"))
            and _cerca(tokens, ("por",),
                       ("codigo", "clave", "referencia"),
                       ventana=3)
            and _hay_raiz(tokens, ("sin",))
            and _hay_raiz(tokens, ("multiplic", "multipliqu",
                                   "duplic", "dupliqu"))):
        conceptos.add("traer_dato")
    # Fotos o instantaneas repetidas cada periodo con desde y
    # hasta o una fila por version: reconstruir el historico.
    # Repetidas son las fotos, no filas a deduplicar.
    if (_hay_raiz(tokens, ("foto", "fotos", "instantanea",
                           "instantaneas"))
            and _hay_raiz(tokens, ("repet", "repit", "cada",
                                   "mes", "semana"))
            and _hay_raiz(tokens, ("desde", "hasta",
                                   "version", "versiones",
                                   "historico", "cambio",
                                   "cambios"))):
        conceptos.add("historico_cambios")
    # Encargos o pedidos con stock o almacen y que producir y
    # que pedir, comprar o encargar fuera: necesidades de
    # fabricacion y compra. Dos grupos que producen distinto
    # comparan, no planifican.
    if (_hay_raiz(tokens, ("encargo", "encargos", "pedido",
                           "pedidos", "cartera"))
            and _hay_raiz(tokens, ("stock", "existencia",
                                   "existencias", "almacen"))
            and _hay_raiz(tokens, ("producir", "fabricar",
                                   "fabricacion"))
            and _hay_raiz(tokens, ("pedir", "comprar",
                                   "encargar", "compra"))):
        conceptos.add("necesidades_compra")
    # Renglones en blanco del todo que estorban o molestan son
    # quitar filas vacias, tambien sin verbo de fuera.
    if (_hay_raiz(tokens, filas_noun_3)
            and _hay_raiz(tokens, ("blanc", "vaci"))
            and (_cerca(tokens, ("del",), ("todo",), ventana=1)
                 or _hay_raiz(tokens, ("totalmente",
                                       "completamente",
                                       "enteras", "enteros")))
            and _hay_raiz(tokens, ("estorban", "molestan",
                                   "sobran", "hay", "salen",
                                   "fuera", "quit", "elimin",
                                   "descart"))):
        conceptos.add("filas_en_blanco")
        conceptos.discard("rellenar_escribe")
    # Donde venga abreviado como un codigo y que se lea entero
    # es buscar y reemplazar, sin decir reemplazar.
    if (_hay_raiz(tokens, ("abreviad", "abreviatura",
                           "abreviaturas"))
            and _hay_raiz(tokens, ("lea", "entero", "entera",
                                   "completo", "completa",
                                   "expand", "donde", "como"))):
        conceptos.add("buscar_reemplazar")
    # Letras grandes y letras pequenas son mayusculas y
    # minusculas, sin decir esas palabras.
    if _cerca(tokens, ("letra", "letras"),
              ("grande", "grandes", "pequena", "pequenas"),
              ventana=2):
        conceptos.add("caso_mayusculas")
    # Columna solo con el ano, mes, trimestre o dia de una fecha
    # es sacar parte de la fecha, tambien sin decir sacar.
    if (_hay_raiz(tokens, ("fecha",))
            and _hay_raiz(tokens, ("ano", "mes", "meses", "dia",
                                   "dias", "trimestre",
                                   "semestre"))
            and ("solo" in conceptos
                 or "columna" in conceptos)
            and not _hay_raiz(tokens, ("total", "suma"))):
        conceptos.add("parte_fecha")
    # Fuera las filas cuyo campo no sea un numero o valor valido
    # es quitar filas con errores: numero como tipo esperado no
    # numera filas.
    if (_hay_raiz(tokens, ("fuera", "descart", "apart",
                           "elimin", "quit", "borr"))
            and _hay_raiz(tokens, filas_noun_3)
            and _cerca(tokens, ("no",), ("sea", "sean"),
                       ventana=2)
            and _hay_raiz(tokens, ("numero", "cantidad",
                                   "valor", "fecha", "importe"))
            and _hay_raiz(tokens, ("valido", "valida",
                                   "correcto", "correcta"))):
        conceptos.add("quitar_errores")
    # Recuento y peso de cada categoria sobre el conjunto es
    # contar valores y proporciones, no agrupar con calculo.
    if (("cada" in conceptos)
            and (_hay_raiz(tokens, ("recuento", "recuentos"))
                 or _cerca(tokens, ("cuantas", "cuantos"),
                           ("hay",), ventana=2))
            and _hay_raiz(tokens, ("peso", "parte", "proporcion",
                                   "porcentaje", "conjunto",
                                   "total"))):
        conceptos.add("veces_peso")
    # Margen de duda o incertidumbre de un porcentaje o
    # proporcion es su intervalo, no contar valores.
    if ((_cerca(tokens, ("margen",), ("duda",), ventana=2)
         or _hay_raiz(tokens, ("incertidumbre",)))
            and _hay_raiz(tokens, ("porcentaje", "proporcion"))
            and not _hay_raiz(tokens, ("esperada", "esperado",
                                       "encaja"))):
        conceptos.add("intervalo_proporcion")
        conceptos.discard("proporcion_suelta")
    # Factores latentes u ocultos de un cuestionario o encuesta
    # es analisis factorial, sin decir factorial ni items.
    if (_hay_raiz(tokens, ("factor", "factores"))
            and _hay_raiz(tokens, ("latente", "latentes",
                                   "oculto", "ocultos",
                                   "cuestionario", "encuesta",
                                   "respuesta", "respuestas",
                                   "pregunta", "preguntas",
                                   "item", "items"))):
        conceptos.add("factorial")
    # Cuantas veces pasa un suceso por periodo segun otra
    # columna es conteos Poisson, no regresion de una cantidad.
    sucesos = ("averia", "averias", "visita", "visitas",
               "llamada", "llamadas", "incidencia",
               "incidencias", "llegada", "llegadas",
               "reclamacion", "reclamaciones", "queja",
               "quejas", "accidente", "accidentes", "defecto",
               "defectos")
    if (_hay_raiz(tokens, ("cuantas", "cuantos"))
            and _hay_raiz(tokens, sucesos)
            and _hay_raiz(tokens, ("dia", "dias", "mes",
                                   "meses", "semana",
                                   "semanas", "hora", "horas"))
            and _hay_raiz(tokens, ("segun", "explic",
                                   "depend", "antiguedad"))):
        conceptos.add("conteos_poisson")
