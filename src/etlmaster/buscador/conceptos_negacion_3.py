"""La negación apaga la pieza nombrada: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _casa_raiz, _hay_raiz, _posiciones

__all__ = ["aplicar_negacion_3"]


def aplicar_negacion_3(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    cerca_8 = contexto.get("cerca_8")
    hay_9 = contexto.get("hay_9")
    secuencia_3 = contexto.get("secuencia_3")
    solo_ver_1 = contexto.get("solo_ver_1")
    periodo_proximo_1 = (
        cerca_8(("semana", "mes", "trimestre", "ano", "dias",
                 "dia"),
                ("viene", "entrante", "siguiente", "proximo",
                 "proxima", "proximos", "proximas"), 3)
        or cerca_8(("proximo", "proxima", "proximos",
                    "proximas", "siguiente", "entrante"),
                   ("semana", "mes", "trimestre", "ano", "dias",
                    "dia"), 3))
    estado_filtro_1 = (
        hay_9(("pendiente", "pendientes"))
        or cerca_8(("sin",),
                   ("confirmar", "pagar", "cobrar", "repartir",
                    "entregar", "enviar"), 2)
        or cerca_8(("aun", "todavia"), ("no",), 2)
        or secuencia_3("siguen", "sin")
        or secuencia_3("no", "estan"))
    if (solo_ver_1
            and (periodo_proximo_1 or estado_filtro_1)
            and not hay_9(("prever", "previst", "pronostic",
                           "tendencia", "estim"))
            and not (hay_9(("total", "media", "mediana",
                            "promedio", "percentil"))
                     and hay_9(("por", "cada")))):
        conceptos.add("filtro_fuerte")
        conceptos.add("filtro_quedarse")
        conceptos.difference_update(
            {"futuro", "futuro_temporal", "esperar_futuro",
             "sin_pareja_llano", "prever", "tendencia"})

    # Comprobar datos en llano: comprobar, revisar, validar o
    # verificar que una columna o campo traiga, contenga o
    # venga con su tipo (fechas, numeros, codigos, telefonos)
    # de verdad, real o no como texto suelto o libre es
    # comprobar datos y absorbe la duda del «de verdad». Las
    # reglas con limite y obligatorio siguen en comprobar
    # calidad, el primer digito natural en Benford y
    # convertir a otro tipo en cambiar el tipo.
    verbo_comprobar_1 = (
        hay_9(("comprob", "comprueb", "revis", "valid",
               "verific"))
        or cerca_8(("mira", "mirar"), ("que",), 1))
    tipo_dato_1 = hay_9(
        ("fecha", "fechas", "numero", "numeros", "numerica",
         "numericas", "codigo", "codigos", "telefono",
         "telefonos", "correo", "correos", "importe",
         "importes", "cantidad", "cantidades"))
    estructura_tipo_1 = (
        cerca_8(("traiga", "traigan", "contenga", "contengan",
                 "venga", "vengan", "vienen", "sea", "sean",
                 "tenga", "tengan"),
                ("fecha", "fechas", "numero", "numeros",
                 "numerica", "numericas", "codigo", "codigos",
                 "telefono", "telefonos", "correo", "cantidad",
                 "cantidades"), 4)
        or hay_9(("de verdad",))
        or secuencia_3("de", "verdad")
        or cerca_8(("texto",),
                   ("suelto", "libre", "escrito"), 2)
        or cerca_8(("no",),
                   ("texto", "letras", "palabras", "anotaciones"),
                   2)
        or cerca_8(("columna", "campo"),
                   ("fecha", "fechas", "numero", "numeros",
                    "telefono", "telefonos", "codigo",
                    "cantidad"), 4))
    if (verbo_comprobar_1 and tipo_dato_1 and estructura_tipo_1
            and not hay_9(("regla", "reglas", "obligatorio",
                           "obligatoria", "supere", "supera",
                           "limite", "permitido", "permitida",
                           "digito", "digitos", "benford",
                           "estable", "tolerancia", "convert",
                           "convier"))
            and not secuencia_3("por", "ciento")):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"duda", "comparar", "diferencia", "calidad_aviso",
             "calidad_regla", "texto", "traer", "traer_dato",
             "como_texto", "a_numero"})

    # Numerar con sinonimos de enumerar: enumerar, rotular o
    # poner un ordinal o una numeracion seguida a cada linea,
    # fila o registro, empezando en uno o una a una, es
    # numerar filas. Contar por grupo sigue en agrupar y el
    # mismo numero en todas las filas, en valor fijo.
    enumerar_fuerte_1 = hay_9(
        ("enumer", "rotul", "ordinal", "numeracion",
         "correlativ"))
    enumerar_debil_1 = (
        cerca_8(("pon", "poner", "asigna", "asignar", "anade",
                 "anadir"),
                ("numero", "numeros"), 3)
        and cerca_8(("cada",), ("linea", "fila", "registro"), 2)
        and not secuencia_3("todas", "las", "filas")
        and not secuencia_3("todas", "las", "lineas"))
    if ((enumerar_fuerte_1 or enumerar_debil_1)
            and hay_9(("linea", "lineas", "fila", "filas",
                       "registro", "registros", "lista",
                       "listado", "inventario", "factura",
                       "parte", "tabla", "columna", "cada"))
            and not (hay_9(("cuantas", "cuantos"))
                     and "por" in tokens
                     and not enumerar_fuerte_1)):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"primeras_filas", "agrupacion_clasica",
             "cada_grupo", "total_clasico", "calculo",
             "calculo_grupo", "por_grupo", "segun_grupo"})

    # Repetir la misma preparacion grupo a grupo con entidad
    # abierta: aplicar, hacer, ejecutar o llevar la misma
    # limpieza, preparacion, transformacion, rutina o proceso
    # entidad a entidad (X a X), grupo a grupo o para cada
    # entidad por separado es repetir pasos por cada. La
    # misma palabra en todas las filas sigue en valor fijo y
    # repetir el valor de arriba, en rellenar vacios.
    patron_x_a_x_1 = any(
        tokens[i] == tokens[i + 2]
        and tokens[i + 1] == "a"
        and len(tokens[i]) > 3
        and tokens[i] not in ("fila", "linea")
        for i in range(len(tokens) - 2))
    misma_preparacion_1 = cerca_8(
        ("misma", "mismo"),
        ("limpieza", "preparacion", "transformacion",
         "rutina", "proceso", "pasos", "trabajo", "receta"), 4)
    alcance_repetir_1 = (
        patron_x_a_x_1
        or (secuencia_3("por", "separado")
            and "cada" in tokens)
        or (cerca_8(("para", "por"), ("cada",), 1)
            and hay_9(("separado", "separada"))))
    if (misma_preparacion_1 and alcance_repetir_1
            and hay_9(("aplica", "aplicar", "haz", "hacer",
                       "ejecuta", "ejecutar", "repite",
                       "repetir", "lleva", "llevar", "realiza",
                       "realizar"))
            and not secuencia_3("todas", "las", "filas")
            and not hay_9(("palabra", "arriba", "anterior"))):
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"valor_fijo", "agrupacion_clasica", "cada_grupo",
             "por_grupo", "repetido", "aparece"})

    # Vencimientos: dias que faltan, quedan o restan para
    # caducar o vencer, proximos a caducar y ya caducados o
    # vencidos es calcular dias hasta el vencimiento y
    # absorbe el aviso de calidad del «avisame» con «faltan».
    # Quedarse solo con las vencidas sigue en filtrar.
    caduca_1 = hay_9(("venc", "venz", "caduc", "caduq",
                      "expir"))
    estructura_vencimiento_1 = (
        cerca_8(("dia", "dias"),
                ("faltan", "falta", "quedan", "queda", "restan",
                 "resta", "restantes", "hasta"), 5)
        or cerca_8(("faltan", "falta", "quedan", "queda",
                    "restan", "resta"),
                   ("caduc", "caduq", "venc", "venz", "expir"),
                   6)
        or cerca_8(("ya",),
                   ("caducados", "caducadas", "vencidos",
                    "vencidas"), 2)
        or cerca_8(("proximo", "proxima", "proximos",
                    "proximas"),
                   ("caducar", "vencer", "expirar"), 3))
    if (caduca_1 and estructura_vencimiento_1
            and not (solo_ver_1
                     and not hay_9(("dia", "dias", "faltan",
                                    "quedan", "restan")))):
        conceptos.add("vencimiento")
        conceptos.difference_update(
            {"calidad_aviso", "calidad_regla", "falta",
             "comprobar", "dias_entre", "filtro_fuerte",
             "filtro_quedarse"})

    # Red de relaciones frente a la metafora mapa: quien
    # compra, vende, suministra, provee o contacta a quien, o
    # las conexiones, enlaces y vinculos entre entidades con
    # su fuerza, peso o intensidad, es medir una red de
    # relaciones y absorbe el mapa de paso. El mapa coloreado
    # por zona o comarca sigue en dibujar un mapa por zona y
    # quien depende de quien en el organigrama, en su pieza.
    quien_a_quien_1 = tokens.count("quien") >= 2
    vinculo_1 = hay_9(("vinculo", "vinculos", "conexion",
                       "conexiones", "enlace", "enlaces",
                       "contacto", "contactos", "relacion",
                       "relaciones", "red"))
    if ((quien_a_quien_1
         and hay_9(("compra", "compran", "vende", "venden",
                    "suministra", "provee", "contacta",
                    "relaciona", "entre"))
         or (hay_9(("conexion", "conexiones", "enlace",
                    "enlaces", "vinculo", "vinculos",
                    "contacto", "contactos", "red", "mapa"))
             and "entre" in tokens
             and hay_9(("conexion", "conexiones", "vinculo",
                        "vinculos", "enlace", "enlaces",
                        "contacto", "contactos", "fuerza",
                        "peso", "intensidad", "compra",
                        "venta"))))
            and not hay_9(("jefe", "jefes", "organigrama",
                           "jerarquia", "coloreado",
                           "coloreada", "comarca", "provincia"))
            and not (hay_9(("zona", "zonas"))
                     and not quien_a_quien_1
                     and not hay_9(("vinculo", "conexion",
                                    "enlace")))):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"mapa", "mapa_zona", "relacion", "parecido_entre",
             "segmentar_variante", "parecido"})

    # Poisson por estructura: cuantos sucesos contables son
    # esperables, cabe esperar o se esperan segun una
    # exposicion u otra columna de cada unidad (anos, edad,
    # horas de uso, volumen, tamano, antiguedad, kilometros)
    # es explicar conteos y tasas y absorbe el conteo clasico
    # por grupo. Contar por cliente sigue en agrupar de
    # Trabajo, la proporcion esperada en binomial y prever la
    # serie con tendencia, en serie temporal.
    esperable_1 = (
        hay_9(("esperabl", "esperado", "esperada", "esperados",
               "esperadas", "previsto", "previstos"))
        or secuencia_3("cabe", "esperar")
        or secuencia_3("se", "esperan")
        or secuencia_3("se", "espera"))
    exposicion_1 = hay_9(
        ("anos", "ano", "edad", "horas", "uso", "volumen",
         "tamano", "antiguedad", "kilometros", "exposicion",
         "poblacion", "superficie", "capacidad", "actividad",
         "cada"))
    conteo_1 = hay_9(
        ("cuantos", "cuantas", "numero", "conteo", "conteos",
         "tasa", "tasas", "fallo", "fallos", "averia",
         "averias", "incidencia", "incidencias", "llamada",
         "llamadas", "reclamacion", "reclamaciones", "rotura",
         "roturas", "accidente", "accidentes", "visita",
         "visitas", "llegada", "llegadas", "parada",
         "paradas", "error", "errores"))
    if (esperable_1 and "segun" in tokens and exposicion_1
            and conteo_1
            and not hay_9(("proporcion", "porcentaje",
                           "tendencia", "serie"))
            and "causa_binario" not in conceptos):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo", "por_grupo",
             "total_clasico", "calculo", "calculo_grupo",
             "explicar", "segun_sin_grupo", "prever", "futuro",
             "futuro_temporal", "esperado_real"})

    # Grafico de diagnostico: diagnosticar en cualquier forma
    # con histograma, dispersion, nube de puntos, recta o
    # residuos, o dos formas de diagnostico juntas para
    # explorar los datos, es dibujar un grafico de
    # diagnostico y absorbe el grafico de presentacion.
    # Barras para presentar sigue en grafico y resumir una
    # columna con su dispersion, en resumir una columna.
    formas_diagnostico_1 = sum(
        1 for raices in (("histograma",), ("dispersion",),
                         ("residuo", "residuos"),
                         ("nube", "puntos"), ("caja",))
        if hay_9(raices))
    if ((hay_9(("diagnostic",))
         and hay_9(("histograma", "dispersion", "residuo",
                    "residuos", "nube", "puntos", "recta",
                    "grafico", "datos", "ajuste", "caja")))
            or (formas_diagnostico_1 >= 2
                and hay_9(("diagnostic", "explorar",
                           "explora", "investigar", "recta",
                           "dibuj")))):
        conceptos.add("grafico_diagnostico")
        conceptos.difference_update(
            {"grafico", "grafico_forma", "dispersion",
             "dispersion_llano", "resumir_columna"})

    # Negacion mas valor fijo con palabra: la estructura de
    # valor fijo afirmada (palabra, texto o valor repetido,
    # puesto o dicho en todas las filas, en cada fila o fila
    # a fila) es anadir columna con valor fijo y absorbe lo
    # nacido de lo negado (contar palabras de resenas o
    # comentarios, un grafico) y columnas a filas espurio, en
    # cualquier orden. Que palabras se repiten en comentarios
    # sigue en contar palabras, la condicion gana siempre y
    # el valor fijo gana a la calculadora y a grafico.
    alcance_fijo_2 = (
        secuencia_3("todas", "las", "filas")
        or secuencia_3("todas", "las", "lineas")
        or secuencia_3("todas", "y", "cada", "una")
        or secuencia_3("cada", "fila")
        or secuencia_3("cada", "linea")
        or secuencia_3("cada", "una", "de", "las", "filas")
        or secuencia_3("cada", "una", "de", "las", "lineas")
        or secuencia_3("fila", "a", "fila")
        or secuencia_3("fila", "tras", "fila")
        or secuencia_3("linea", "tras", "linea")
        or secuencia_3("renglon", "tras", "renglon")
        or secuencia_3("en", "todas")
        or secuencia_3("para", "todas"))
    valor_palabra_1 = (
        (hay_9(("palabra", "texto", "valor", "columna",
                "campo", "casilla"))
         and hay_9(("repetida", "repetido", "repite", "repita",
                    "pon", "poner", "ponga", "diga", "dice",
                    "escriba", "escribe", "anade", "anadir",
                    "crea", "crear")))
        or cerca_8(("columna", "campo"),
                   ("palabra", "texto", "valor"), 4))
    operacion_fila_1 = (
        hay_9(("multiplic", "multipliqu", "multiplica",
               "divid", "restar", "resta", "sumar", "suma",
               "formula", "operacion", "porcentaje"))
        and not cerca_8(("palabra", "texto"),
                        ("multiplic", "multipliqu", "divid",
                         "restar", "resta", "sumar", "suma",
                         "porcentaje"), 2))
    if (alcance_fijo_2 and valor_palabra_1
            and not operacion_fila_1
            and not ({"precio_cantidad", "operacion_columnas",
                      "ratio_unidad", "division_unidad",
                      "rendimiento_unidad"} & conceptos)
            and not cerca_8(("precio", "tarifa", "importe"),
                            ("cantidad", "unidades"), 4)
            and "columna_condicion" not in conceptos
            and not secuencia_3("en", "caso", "contrario")
            and not secuencia_3("si", "no")
            and not hay_9(("cuando", "sustituye", "sustituir",
                           "reemplaza", "reemplazar",
                           "aparicion", "apariciones",
                           "vacia", "vacio", "vacias",
                           "vacios", "hueco", "huecos",
                           "falte", "arriba", "anterior",
                           "pasos", "cierre"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"palabras", "palabras_texto", "aparece",
             "repetido", "repetidas_fila",
             "repetidos_deja_uno", "columnas_a_filas",
             "filas_a_columnas", "comprobar", "total_clasico",
             "grafico", "grafico_forma", "calculo_fila",
             "columna_nueva", "numerar_filas"})
    # -- la negacion apaga la pieza nombrada
    # en los dos bancos y lo afirmado manda, comprobar no
    # absorbe a quitar filas con errores ni a las reglas de
    # calidad, la columna nueva no arrastra filas a columnas
    # a la calculadora ni la expresion libre a valor fijo, y el llano
    # sin vacio ni desvio: elegir tabla, juntar estudios y la
    # medida por grupo sobre una columna de dias. --
    def hay_10(raices):
        return _hay_raiz(tokens, raices)

    def cerca_9(raices_a, raices_b, ventana=3):
        return any(abs(i - j) <= ventana and i != j
                   for i in _posiciones(tokens, raices_a)
                   for j in _posiciones(tokens, raices_b))

    def secuencia_4(*palabras):
        return any(tokens[i:i + len(palabras)] == list(palabras)
                   for i in range(len(tokens) - len(palabras) + 1))

    # Quitar filas con errores: descartar, tirar o eliminar
    # las filas o lineas que no encajan con su tipo, vienen
    # mal formadas o traen errores es quitarlas, no
    # comprobarlas. Verlas con su motivo sin borrarlas sigue
    # en ver filas con errores y descartar las incompletas o
    # las vacias, en sus piezas.
    descarte_filas_1 = cerca_9(
        ("tirar", "tira", "descart", "elimin", "quitar",
         "quita", "borrar", "borra", "fuera"),
        ("fila", "filas", "linea", "lineas", "registro",
         "registros"), 4)
    error_tipo_1 = (
        hay_10(("error", "errores", "invalido", "invalida",
               "invalidos", "invalidas"))
        or cerca_9(("no",), ("encaj", "coincid", "valido",
                             "valida"), 3)
        or cerca_9(("mal",), ("formado", "formada",
                              "formados", "formadas"), 2)
        or cerca_9(("no", "sin"), ("numero", "fecha",
                                   "numerico", "numerica"), 4))
    if (descarte_filas_1 and error_tipo_1
            and not cerca_9(("ver", "verlas", "verlos",
                             "verla", "verlo", "mostr",
                             "ensen"),
                            ("error", "errores", "motivo"), 4)
            and not hay_10(("verlas", "verlos"))
            and not secuencia_4("sin", "borrar")):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"comprobar_formato", "comprobar", "ver_errores",
             "no_coincide", "calidad_regla", "calidad_aviso"})

    # Reglas de calidad: las reglas propias con un
    # obligatorio, un limite, un tope, un no pasar de o un
    # valor permitido son comprobar calidad y absorben el
    # formato de paso. Comprobar que cada valor sea de su
    # tipo o formato sigue en comprobar datos: no se
    # fusionan.
    regla_1 = hay_10(("regla", "reglas"))
    limite_regla_1 = (
        hay_10(("obligatorio", "obligatoria", "obligatorios",
               "obligatorias", "limite", "tope", "permitido",
               "permitida", "permitidos", "permitidas",
               "rango", "negativo", "negativos"))
        or cerca_9(("no", "ningun", "ninguno", "ninguna"),
                   ("pase", "pasen", "supere", "superen",
                    "sobrepase", "exceda", "excedan"), 3)
        or cerca_9(("como",), ("maximo", "minimo"), 2))
    if ((regla_1 and limite_regla_1)
            or (hay_10(("obligatorio", "obligatoria"))
                and (limite_regla_1
                     or secuencia_4("por", "ciento")))):
        conceptos.add("calidad_regla")
        conceptos.difference_update({"comprobar_formato"})

    # Filas a columnas: convertir o pasar los valores de una
    # columna o cada categoria en columnas nuevas, una
    # columna por categoria, sumando o contando por grupo,
    # es dar forma a la tabla en Trabajo y absorbe la
    # operacion entre columnas de la calculadora. Una columna
    # calculada multiplicando dos columnas sigue en el
    # hueco y las columnas en filas, en columnas a filas.
    forma_columnas_1 = (
        cerca_9(("columna", "columnas"),
                ("por", "cada"), 2)
        and cerca_9(("por", "cada"),
                    ("mes", "meses", "trimestre", "ano",
                     "categoria", "categorias", "grupo",
                     "estado", "tipo"), 2)
        and hay_10(("sumando", "contando", "total",
                   "convertir", "convierte", "pasar",
                   "pasa", "valores"))
        or cerca_9(("categoria", "categorias", "valor",
                    "valores"),
                   ("columna", "columnas"), 6)
        and hay_10(("nueva", "nuevas", "propia", "propias",
                   "convertir", "convierte", "pasar", "pasa")))
    if (forma_columnas_1
            and hay_10(("columna", "columnas"))
            and not cerca_9(("en", "a"), ("filas",), 1)
            and not cerca_9(("fila", "linea"),
                            ("por", "cada"), 2)
            and not hay_10(("multiplic", "multipliqu",
                           "dividiendo", "restando"))):
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"columna_nueva", "operacion_columnas",
             "calculo_fila", "columnas_a_filas", "girar"})

    # Expresion libre fila a fila: aplicar una expresion o
    # formula aritmetica o libre a cada fila o registro y
    # crear la columna resultante es la calculadora, hueco
    # de Trabajo, y absorbe el valor fijo espurio
    # del «cada fila». La condicion y el valor fijo afirmado
    # sin expresion ganan siempre a la calculadora.
    expresion_libre_1 = (
        hay_10(("expresion", "expresiones"))
        or cerca_9(("formula",),
                   ("aritmetica", "libre", "propia", "mia",
                    "fila", "registro", "columna"), 4))
    if (expresion_libre_1
            and hay_10(("fila", "filas", "registro",
                       "registros", "columna", "resultante",
                       "resultado"))
            and "columna_condicion" not in conceptos
            and not secuencia_4("en", "caso", "contrario")
            and "calculo_grupo" not in conceptos):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            {"valor_fijo", "filas_a_columnas",
             "columnas_a_filas", "girar", "grafico",
             "grafico_forma", "numerar_filas"})

    # Elegir tabla: partir, empezar o arrancar el calculo
    # desde o de una salida o tabla de Trabajo, o elegirla
    # como tabla de partida, es la entrada de la mesa del
    # banco R. Elegir columnas sigue en seleccionar
    # columnas y partir una columna de texto, en dividir.
    partida_1 = (
        cerca_9(("partir", "partiendo", "empezar",
                 "empezando", "comenzar", "arrancar",
                 "arrancando", "inicio"),
                ("salida", "salidas", "tabla", "trabajo"), 6)
        or cerca_9(("elegir", "elige", "seleccionar",
                    "escoger", "escoge"),
                   ("salida", "salidas", "tabla"), 4)
        or (hay_10(("salida", "salidas"))
            and hay_10(("trabajo",))
            and hay_10(("calculo", "banco", "empezar",
                       "partir", "partida"))))
    if (partida_1
            and not cerca_9(("elegir", "seleccionar",
                             "escoger"),
                            ("columna", "columnas"), 3)
            and not cerca_9(("partir", "dividir"),
                            ("columna", "texto"), 3)):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna",
             "agrupacion_clasica", "calculo_grupo"})

    # Juntar estudios: combinar, sintetizar o juntar en un
    # solo numero, cifra o resultado los resultados o
    # efectos de estudios, ensayos o investigaciones, con
    # su margen de error, es juntar estudios y absorbe unir
    # columnas de paso. Pegar nombre y apellidos sigue en
    # unir columnas y apilar archivos, en apilar.
    estudios_1 = hay_10(
        ("estudio", "estudios", "ensayo", "ensayos",
         "investigacion", "investigaciones"))
    sintesis_1 = (
        cerca_9(("solo", "sola", "unico", "unica"),
                ("numero", "cifra", "resultado", "valor"), 2)
        or cerca_9(("margen",), ("error",), 3)
        or hay_10(("sintetiz", "combinar", "combina",
                  "meta")))
    if (estudios_1 and sintesis_1
            and hay_10(("resultado", "resultados", "efecto",
                       "efectos", "error", "numero",
                       "cifra", "margen"))):
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"unir", "unir_columnas", "unir_textos",
             "agrupar", "agrupacion_clasica",
             "calculo_grupo", "calculo", "total_clasico",
             "apilar"})

    # Unir textos con separador: pegar, unir o juntar dos
    # campos o textos en un campo o columna con un blanco,
    # espacio o separador es unir columnas y absorbe el
    # partir de paso del separador nombrado. Partir una
    # columna en dos sigue en dividir una columna.
    if (hay_10(("pegar", "pega", "unir", "une", "juntar",
               "junta"))
            and cerca_9(("en",), ("un", "una", "unico",
                                  "unica"), 1)
            and hay_10(("campo", "columna"))
            and hay_10(("nombre", "apellidos", "texto",
                       "textos", "campo", "columna"))
            and not hay_10(("partir", "dividir", "separar",
                           "tabla", "tablas"))):
        conceptos.add("unir_textos")
        conceptos.difference_update(
            {"partir_texto", "dividir", "parte_texto",
             "parte_del_texto"})

    # Negacion de la tarea nombrada y de la medida: el
    # alcance de cada negacion (no, sin, ni, nada, nunca,
    # tampoco) cubre su sintagma y se corta al llegar lo
    # afirmado en contraste (un segundo quiero o busco,
    # sino, pero); «no solo X, tambien Y» no niega X. Cada
    # familia de oficio cuyas menciones estan todas negadas
    # apaga solo sus conceptos, en los dos bancos y en
    # cualquier orden, y lo afirmado en contraste recupera
    # su concepto si una capa anterior lo apago de paso.
    marcadores_1 = ("no", "sin", "ni", "nada", "nunca",
                    "tampoco", "jamas")
    negadas_1 = set()
    for i, token in enumerate(tokens):
        if token not in marcadores_1:
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente", "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        siguiente_1 = tokens[i + 1] if i + 1 < len(tokens)\
            else ""
        if token == "no" and siguiente_1 in (
                "quiero", "busco", "prefiero", "necesito",
                "me", "te", "le", "nos"):
            alcance_1 = 7
        elif token == "nada":
            alcance_1 = 4
        else:
            alcance_1 = 3
        for j in range(i + 1,
                       min(len(tokens), i + 1 + alcance_1)):
            if tokens[j] in ("sino", "pero"):
                break
            if tokens[j] in ("quiero", "busco", "prefiero",
                             "necesito") and j > i + 1:
                break
            if j >= i + 2 and tokens[j] in (
                    "ordena", "dibuja", "une", "apila",
                    "cuenta", "muestra", "deja", "pon",
                    "anade", "crea", "haz", "dame",
                    "filtra", "agrupa", "compara",
                    "preve", "segmenta", "junta",
                    "pega", "suma", "calcula"):
                break
            negadas_1.add(j)

    def posiciones_3(raices):
        return [i for i, token in enumerate(tokens)
                if any(_casa_raiz(token, raiz)
                       for raiz in raices)]

    def familia_2(raices):
        posiciones = posiciones_3(raices)
        afirmada = any(i not in negadas_1
                       for i in posiciones)
        negada = bool(posiciones) and not afirmada
        return afirmada, negada

    # (raices de la tarea nombrada, conceptos que apaga si
    # todas sus menciones estan negadas, concepto que
    # recupera si esta afirmada en contraste con otra
    # negada)
    familias_1 = (
        (("filtr",), {"filtrar", "filtro_fuerte",
                      "filtro_quedarse"}, "filtrar"),
        (("orden",), {"ordenar", "direccion_orden"},
         "ordenar"),
        (("agrup",), {"agrupar", "agrupacion_clasica",
                      "calculo_grupo", "por_grupo",
                      "cada_grupo", "segun_grupo"},
         "agrupar"),
        (("apil",), {"apilar"}, "apilar"),
        (("comprob", "comprueb", "valid", "verific"),
         {"comprobar", "comprobar_formato",
          "calidad_regla", "calidad_aviso"}, None),
        (("grafic", "dibuj", "barras"),
         {"grafico", "grafico_forma"}, "grafico"),
        (("mapa",), {"mapa", "mapa_zona"}, "mapa_zona"),
        (("palabr", "termin"),
         {"palabras", "palabras_texto"}, "palabras"),
        (("relacion", "correl"), {"relacion"}, "relacion"),
        (("compar", "contrast"),
         {"comparar", "diferencia",
          "dos_grupos_distinto"}, "comparar"),
        (("prev", "pronostic"),
         {"prever", "futuro", "futuro_temporal",
          "futuro_estacional", "esperar_futuro",
          "tendencia"}, "prever"),
        (("regres",), {"explicar"}, "explicar"),
        (("segment", "cluster"),
         {"segmentar", "segmentar_variante",
          "parecido_entre"}, "segmentar"),
        (("redonde",), {"redondear"}, "redondear"),
        (("numerar", "enumer"), {"numerar_filas"},
         "numerar_filas"),
        (("divid", "partir"),
         {"partir_texto", "dividir"}, "partir_texto"),
        (("calculad", "calculadora", "expresion",
          "formula"),
         {"calculo_fila", "columna_nueva",
          "operacion_columnas"}, "calculo_fila"),
        (("fijo", "fija"), {"valor_fijo"}, "valor_fijo"),
        (("arbol",), {"arbol_reglas"}, "arbol_reglas"),
        (("superviv",), {"supervivencia",
                         "tiempo_hasta_suceso"},
         "supervivencia"),
        (("factorial",), {"factorial"}, "factorial"),
        (("benford",), {"benford",
                        "digitos_manipulados"}, "benford"),
        (("auditori",), {"muestra_auditoria"},
         "muestra_auditoria"),
        (("mediacion",), {"mediacion"}, "mediacion"),
        (("moderacion",), {"moderacion"}, "moderacion"),
        (("contingencia",), {"contingencia",
                             "tabla_cruzada",
                             "dependen_categorias"},
         "contingencia"),
        (("anova",), {"anova", "mas_de_dos_grupos"},
         "anova"),
        (("manova",), {"varias_medidas_manova"},
         "varias_medidas_manova"),
        (("ancova",), {"ajustar_ancova"},
         "ajustar_ancova"),
        (("tost",), {"equivalencia_tost"},
         "equivalencia_tost"),
        (("mcnemar",), {"proporcion_antes_despues"},
         "proporcion_antes_despues"),
        (("bayes",), {"factor_bayes"}, "factor_bayes"),
        (("poisson",), {"conteos_poisson"},
         "conteos_poisson"),
        (("logistic",), {"causa_binario"}, None),
        (("calendari",), {"calendario",
                          "crear_calendario"},
         "calendario"),
        (("repetir",), {"repetir_cierre"},
         "repetir_cierre"),
        (("duplicar", "duplicado", "duplicados"),
         {"duplicar_tabla"}, None),
    )
    alguna_negada_2 = False
    afirmadas_1 = []
    for raices, apaga, recupera in familias_1:
        afirmada, negada = familia_2(raices)
        if negada:
            alguna_negada_2 = True
            conceptos.difference_update(apaga)
        elif afirmada and recupera:
            afirmadas_1.append(recupera)
    # Unir tablas nombrado con su tabla: negado apaga unir
    # sin tocar unir columnas, y al reves.
    unir_tabla_pos_1 = [
        i for i in posiciones_3(("unir", "une", "juntar",
                                 "junta"))
        if any(abs(i - j) <= 3
                for j in posiciones_3(("tabla", "tablas")))]
    if unir_tabla_pos_1 and all(
            i in negadas_1 for i in unir_tabla_pos_1):
        alguna_negada_2 = True
        conceptos.difference_update(
            {"unir", "unir_tablas_llano"})

    # Medida pedida con otra negada: la familia de medida
    # cuyas menciones estan todas negadas apaga solo lo
    # suyo y la afirmada manda en su banco segun la tabla,
    # tambien sobre una columna de dias. Sin negacion, la
    # medida por grupo sobre dias tambien manda a su banco
    # y absorbe calcular con fechas de paso.
    calculo_afirmada_1, calculo_negada_1 = familia_2(
        ("media", "mediana", "promedio", "percentil",
         "porcentaje", "proporcion", "ponderada",
         "ponderado"))
    clasica_pos_1 = posiciones_3(
        ("total", "suma", "sumar", "contar", "cuenta",
         "maximo", "maxima", "minimo", "minima", "mayor",
         "menor", "primero", "primera", "ultimo",
         "ultima", "distintos", "distintas"))
    if cerca_9(("mas",), ("alto", "alta", "bajo", "baja",
                          "grande", "pequeno", "caro",
                          "barato"), 1):
        clasica_pos_1 += posiciones_3(("mas",))
    clasica_afirmada_2 = any(i not in negadas_1
                             for i in clasica_pos_1)
    clasica_negada_1 = bool(clasica_pos_1) and\
        not clasica_afirmada_2
    if alguna_negada_2 or calculo_negada_1 or\
            clasica_negada_1:
        for recupera in afirmadas_1:
            conceptos.add(recupera)
    # Contar palabras afirmado absorbe la agrupacion de
    # paso nacida de un «por zona» o un contar de otra
    # tarea: que palabras se repiten es contar palabras,
    # no agrupar por grupo.
    if "palabras" in conceptos and (
            "palabras_texto" in conceptos
            or cerca_9(("contar", "cuenta", "repetidas",
                        "repetidos", "salen", "sale"),
                       ("palabr", "termin"), 3)):
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo",
             "cada_grupo", "total_clasico",
             "calculo_grupo"})
    # Una regla de calidad sin regla, obligatorio, limite
    # ni aviso afirmados, nacida de paso de lo negado, no
    # roba a la tarea afirmada en contraste.
    if (alguna_negada_2
            and not hay_10(("regla", "reglas", "norma",
                           "normas", "obligatorio",
                           "obligatoria", "limite",
                           "tope", "negativo",
                           "permitido", "permitida",
                           "calidad", "avisame",
                           "avisar", "falta", "faltan"))):
        conceptos.difference_update(
            {"calidad_regla", "calidad_aviso"})
    por_algo_1 = any(
        tokens[i] == "por"
        and i + 1 < len(tokens)
        and tokens[i + 1] not in ("ciento", "favor",
                                  "fila", "linea",
                                  "registro", "cada")
        for i in range(len(tokens))) or any(
        tokens[i] == "por"
        and i + 2 < len(tokens)
        and tokens[i + 1] == "cada"
        for i in range(len(tokens)))
    sin_separar_1 = (
        "sin_separar" in conceptos
        or cerca_9(("sin",),
                   ("separar", "dividir", "agrupar",
                    "partir"), 2))
    if sin_separar_1:
        por_algo_1 = False
    if calculo_afirmada_1 and por_algo_1 and\
            "ratio_unidad" not in conceptos and\
            "division_unidad" not in conceptos:
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"dias_entre", "tarda", "vencimiento",
             "resumir_columna", "valor_central"})
        if clasica_negada_1:
            conceptos.difference_update(
                {"agrupacion_clasica", "extremo_grupo",
                 "primero_ultimo_grupo", "juntar_en_celda",
                 "total_clasico", "por_grupo",
                 "cada_grupo"})
    if clasica_afirmada_2 and por_algo_1 and\
            "palabras" not in conceptos:
        conceptos.difference_update(
            {"dias_entre", "tarda"})
        if calculo_negada_1:
            conceptos.difference_update(
                {"calculo", "calculo_grupo", "parte_cien",
                 "valor_central_grupo", "valor_central",
                 "proporcion", "proporcion_suelta",
                 "peso_total", "resumir_columna",
                 "cien_proporcion", "veces_peso",
                 "cada_categoria"})
            conceptos.add("agrupacion_clasica")
            if "por" in tokens:
                conceptos.add("por_grupo")
            if "cada" in tokens:
                conceptos.add("cada_grupo")
    # Filtrar afirmado sobre filas vencidas o caducadas es
    # filtrar, no calcular dias hasta el vencimiento: el
    # vencimiento solo manda cuando se piden los dias que
    # quedan o faltan.
    filtrar_afirmada_1, _ = familia_2(("filtr",))
    if filtrar_afirmada_1 and not hay_10(
            ("dia", "dias", "quedan", "faltan", "restan",
             "restantes")):
        conceptos.discard("vencimiento")
    # Resumir una columna negado sin medida por grupo: la
    # media o mediana de una columna negada apaga resumir
    # una columna y lo afirmado en contraste manda.
    if calculo_negada_1 and not calculo_afirmada_1:
        conceptos.difference_update(
            {"resumir_columna", "valor_central",
             "dispersion_llano"})

    # -- la negacion apaga el sintagma
    # nombrado aunque el verbo vuelva afirmado para otra
    # pieza (comprobar calidad frente a proceso estable,
    # ver errores frente a quitarlas), corregir celdas en
    # su pieza segun se vean o se busquen por clave
    # estable, traer el valor vigente en el dia, borrar
    # una columna y el peso de cada categoria en su
    # oficio, y el ratio fila a fila a la calculadora de Trabajo
    # absorbiendo el partir texto de paso. --
    def afirmada_1(raices):
        return any(i not in negadas_1
                   for i in posiciones_3(raices))

    def menciones_2(raices_verbos, raices_cerca, ventana=5):
        cerca = posiciones_3(raices_cerca)
        return [i for i in posiciones_3(raices_verbos)
                if any(abs(i - j) <= ventana for j in cerca)]

    # Comprobar calidad negado: calidad o reglas nombradas
    # bajo un comprobar/revisar negado, o todas negadas,
    # apagan lo suyo aunque comprobar vuelva afirmado para
    # el proceso estable, que nace como control de
    # proceso. Comprobar las reglas afirmado sin mirar la
    # estabilidad sigue en comprobar calidad.
    verbos_comprobar_1 = posiciones_3(
        ("comprob", "comprueb", "revis", "valid", "verific"))
    negados_comprobar_1 = [i for i in verbos_comprobar_1
                           if i in negadas_1]
    calidad_apagada_1 = False
    for raices_1, concepto_1 in (
            (("calidad",), "calidad"),
            (("regla", "reglas"), "reglas")):
        posiciones_4 = posiciones_3(raices_1)
        if posiciones_4 and all(
                i in negadas_1 or any(
                    0 <= i - j <= 5
                    for j in negados_comprobar_1)
                for i in posiciones_4):
            conceptos.discard(concepto_1)
            calidad_apagada_1 = True
    estable_1 = [i for i in posiciones_3(
        ("estable", "estabilidad"))
        if i not in negadas_1]
    proceso_1 = posiciones_3(
        ("proceso", "linea", "llenado", "envasado",
         "maquina", "produccion"))
    if estable_1 and any(
            abs(i - j) <= 6
            for i in estable_1 for j in proceso_1):
        conceptos.add("control")
        if calidad_apagada_1:
            conceptos.difference_update(
                {"calidad_regla", "calidad_aviso",
                 "comprobar_formato"})
    elif calidad_apagada_1 and negados_comprobar_1:
        conceptos.difference_update(
            {"calidad_regla", "calidad_aviso"})

    # Ver errores frente a quitarlas: quitar, descartar o
    # eliminar filas o lineas con errores afirmado es
    # quitar filas con errores y absorbe verlas; verlas,
    # mostrarlas o ensenarlas con su motivo afirmado, con
    # quitar negado o ausente, sigue en ver filas con
    # errores. Lo negado de cada sintagma se apaga solo.
    errores_1 = posiciones_3(
        ("error", "errores", "erronea", "erroneas",
         "erroneo", "erroneos"))
    quitar_errores_1 = [
        i for i in menciones_2(
            ("quit", "descart", "elimin", "borr", "tir"),
            ("fila", "filas", "linea", "lineas", "error",
             "errores", "erronea", "erroneas"), 4)
        if errores_1]
    ver_errores_1 = menciones_2(
        ("ver", "verlas", "verlos", "mostr", "ensen",
         "mirar", "mira"),
        ("error", "errores", "erronea", "erroneas",
         "motivo"), 5)
    quitar_afirmado_1 = any(
        i not in negadas_1 for i in quitar_errores_1)
    ver_afirmado_1 = any(
        i not in negadas_1 for i in ver_errores_1)
    if quitar_afirmado_1 and not ver_afirmado_1:
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"ver_errores", "comprobar_formato"})
    elif ver_afirmado_1 and not quitar_afirmado_1:
        conceptos.add("ver_errores")
        conceptos.difference_update({"quitar_errores"})
    elif ver_errores_1 and not ver_afirmado_1:
        conceptos.discard("ver_errores")

    # Corregir celdas: corregir, arreglar o cambiar una
    # celda o un dato que esta mal en la fila que se ve,
    # delante o ahi mismo es cambiar valores viendo la
    # celda. Cambiar o actualizar un valor localizando
    # por clave, codigo, numero o identificador estable,
    # permanente o fijo es modificar valor y absorbe la
    # agrupacion de paso del «cada... por su...».
    clave_estable_1 = (
        cerca_9(("clave", "codigo", "numero",
                 "identificador", "referencia"),
                ("estable", "permanente", "fijo", "fija"),
                3)
        and afirmada_1(("clave", "codigo", "numero",
                        "identificador", "referencia")))
    if (clave_estable_1
            and hay_10(("cambi", "modific", "actualiz",
                       "correg", "buscand", "localizand",
                       "buscandolo", "buscandola"))):
        conceptos.add("operar_valores")
        conceptos.add("valores_concretos_clave")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "por_grupo", "segun_grupo", "total_clasico",
             "corregir_celda", "valor_fijo", "unir",
             "traer_dato"})
    elif (hay_10(("correg", "arregl", "cambi", "modific"))
            and (cerca_9(("celda", "celdas"),
                         ("concreta", "concreto", "mal",
                          "delante", "viendo", "mirando",
                          "esta", "esa"), 4)
                 or hay_10(("viendo", "mirando", "delante"))
                 or secuencia_4("ahi", "mismo")
                 or secuencia_4("en", "el", "sitio")
                 or (cerca_9(("dato", "valor", "celda"),
                             ("mal", "equivocado",
                              "equivocada"), 4)
                     and hay_10(("fila", "celda",
                                "delante"))))):
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            {"operar_valores", "agrupacion_clasica",
             "cada_grupo"})

    # Valor vigente en el dia: traer el valor, precio o
    # tarifa que valia, regia o estaba vigente en el dia,
    # la fecha o el momento de cada fila desde otra tabla
    # o lista es traer el valor vigente y absorbe contar
    # dias entre fechas. Reconstruir versiones desde
    # cuando hasta cuando sigue en historico.
    historico_2 = (
        hay_10(("version", "versiones", "foto", "fotos",
               "copia", "copias", "historial"))
        and hay_10(("desde", "hasta", "cuando")))
    if (hay_10(("vigente", "vigencia", "valia", "valian",
               "regia", "regian"))
            and hay_10(("fecha", "fechas", "dia", "cuando",
                       "momento"))
            and hay_10(("trae", "traer", "traele", "traig",
                       "desde", "tabla", "lista", "cada"))
            and not historico_2):
        conceptos.add("vigente")
        conceptos.add("valor_vigente_llano")
        conceptos.difference_update(
            {"dias_entre", "historico_cambios",
             "traer_dato", "tarda"})

    # Eliminar una columna: borrar, eliminar, quitar o
    # fuera una columna afirmada es eliminar columnas y
    # absorbe las filas vacias o incompletas de paso del
    # «sin tocar ninguna fila». Negada, se apaga sola.
    eliminar_columna_1 = [
        i for i in posiciones_3(
            ("borr", "elimin", "quit", "fuera", "suprim"))
        if any(0 < j - i <= 3
               for j in posiciones_3(
                   ("columna", "columnas")))]
    if any(i not in negadas_1
           for i in eliminar_columna_1):
        conceptos.add("eliminar_columna")
        conceptos.difference_update(
            {"filas_en_blanco", "filas_incompletas",
             "columnas_a_filas", "girar"})
    elif eliminar_columna_1:
        conceptos.discard("eliminar_columna")

    # Frecuencias: el peso o la proporcion de cada
    # categoria, manera, tipo o estado dentro del
    # conjunto o sobre el total es contar valores y
    # proporciones, no repetir pasos por cada grupo ni
    # el arqueo de caja. Repartir segun el peso de cada
    # uno, sin conjunto ni categoria, sigue en repartir.
    peso_cada_1 = (
        hay_10(("peso", "proporcion"))
        and "cada" in tokens
        and (hay_10(("conjunto", "total"))
             or cerca_9(("cada",),
                        ("categoria", "categorias",
                         "manera", "maneras", "tipo",
                         "tipos", "estado", "estados",
                         "forma", "formas", "valor",
                         "valores", "clase", "clases",
                         "opcion", "opciones", "canal",
                         "canales", "medio", "medios"), 2))
        and not secuencia_4("por", "cada"))
    if peso_cada_1 and afirmada_1(("peso", "proporcion")):
        conceptos.add("veces_peso")
        conceptos.add("cada_categoria")
        conceptos.difference_update(
            {"repetir_cierre", "arqueo", "sobrante",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo", "total_clasico"})

    # Ratio fila a fila: una columna calculada o nueva
    # con una operacion entre cantidades aplicada en
    # cada fila o linea es la calculadora, hueco sin
    # decidir, y absorbe el partir texto nacido de
    # «dividiendo». Partir una columna por un separador
    # en dos columnas sigue en dividir una columna, y
    # la condicion y el valor fijo afirmados ganan
    # siempre a la calculadora.
    valor_fijo_explicito_1 = (
        (cerca_9(("mismo", "misma"), ("todas",), 4)
         and afirmada_1(("mismo", "misma")))
        or (secuencia_4("valor", "fijo")
            and afirmada_1(("fijo", "fija"))))
    if valor_fijo_explicito_1 and hay_10(("columna",)):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"columnas_a_filas", "girar"})
    operacion_fila_2 = hay_10(
        ("dividiendo", "multiplicando", "restando",
         "dividir", "multiplicar", "restar"))
    if (cerca_9(("columna",),
                ("calculada", "calculado", "nueva",
                 "nuevo"), 2)
            and operacion_fila_2
            and "filas_a_columnas" not in conceptos
            and hay_10(("cada", "fila", "filas", "linea",
                       "lineas", "registro", "registros"))
            and "columna_condicion" not in conceptos
            and not valor_fijo_explicito_1
            and not secuencia_4("en", "caso", "contrario")):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            {"partir_texto", "dividir", "columnas_a_filas",
             "girar", "parte_texto", "parte_del_texto"})

    # Vecinos en llano: fuera los renglones o filas en
    # blanco es quitar filas vacias, y los dias
    # transcurridos desde un momento hasta otro es
    # calcular con fechas, no el tiempo hasta un suceso.
    if (cerca_9(("fuera", "quit", "borr", "elimin"),
                ("renglon", "renglones", "fila", "filas",
                 "linea", "lineas"), 3)
            and hay_10(("blanco", "blancos", "vacia",
                       "vacias", "vacio", "vacios"))
            and not hay_10(("falta", "faltan", "incompleta",
                           "incompletas"))):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas"})
    if (hay_10(("dia", "dias"))
            and hay_10(("transcurrido", "transcurridos",
                       "transcurrida", "transcurridas"))
            and hay_10(("desde", "hasta", "entre"))):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            {"tiempo_hasta_suceso", "supervivencia",
             "tarda_irse"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {
                "hay_10",
                "cerca_9",
                "secuencia_4",
                "negadas_1",
                "i",
                "token",
                "j",
                "posiciones_3",
                "valor_fijo_explicito_1",
            }
        }
    )
