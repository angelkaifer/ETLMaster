"""La misma tarea contada con otros sinónimos: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _casa_raiz, _hay_raiz

__all__ = ["aplicar_sinonimos_2"]


def aplicar_sinonimos_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_19 = contexto.get("afirmado_19")
    secuencia_4 = contexto.get("secuencia_4")
    cerca_9 = contexto.get("cerca_9")
    # Numerar filas: numerar los alumnos o las filas
    # desde el uno en adelante es numerar filas.
    if (afirmado_19(("numera", "numerar", "numerando"))
            and not _hay_raiz(tokens, ("cuenta",
                                       "cuentas",
                                       "factura",
                                       "facturas"))):
        conceptos.add("numerar_filas")

    # Columna con valor fijo: crear una columna que diga
    # lo mismo en cada matricula o fila es valor fijo,
    # no un calculo fila a fila. La columna que calcula
    # en cada fila sigue en la calculadora.
    if (_hay_raiz(tokens, ("columna",))
            and afirmado_19(("diga", "ponga", "ponga",
                            "lleve", "muestre"))
            and "cada" in tokens
            and not _hay_raiz(tokens, ("si", "cuando",
                                       "segun",
                                       "multiplic",
                                       "suma", "resta",
                                       "divide",
                                       "porcentaje"))):
        conceptos.add("valor_fijo")
        conceptos.discard("calculo_fila")

    # Modificar valor: corregir o cambiar los valores de
    # unos pedidos concretos segun el albaran es
    # modificar valor buscando por su codigo. Una sola
    # celda es la pieza de al lado.
    # Que el efecto cambie segun el canal es moderacion
    # y arreglar solo el codigo de un articulo es un
    # unico valor: el verbo es corregir o actualizar
    # unos valores o pedidos concretos.
    if (not _hay_raiz(tokens, ("celda", "celdas"))
            and ((afirmado_19(("corrige", "corregir",
                              "actualiza",
                              "actualizar"))
                  and _hay_raiz(tokens, ("segun",
                                         "albaran",
                                         "pedidos",
                                         "pedido",
                                         "valores",
                                         "unidades")))
                 or (afirmado_19(("cambia", "cambiar",
                                 "arregla",
                                 "arreglar"))
                     and _hay_raiz(tokens,
                                   ("pedidos",
                                    "albaran",
                                    "valores"))))):
        conceptos.add("operar_valores")

    # Cambiar un unico valor: solo esta celda esta mal,
    # pon la correcta, es corregir esa celda.
    if (_hay_raiz(tokens, ("celda",))
            and _hay_raiz(tokens, ("mal", "erronea",
                                   "equivocada",
                                   "correcta",
                                   "correcto"))
            and afirmado_19(("pon", "poner", "corrige",
                            "corregir", "arregla",
                            "cambia", "esta"))):
        conceptos.add("corregir_celda")

    # Metaanalisis: el metaanalisis o combinar los
    # resultados de varios estudios o pruebas es
    # metaanalisis.
    if (afirmado_19(("metaanalisis", "meta"))
            or (afirmado_19(("combina", "combinar",
                            "junta", "juntar"))
                and _hay_raiz(tokens, ("estudios",
                                       "resultados"))
                and _hay_raiz(tokens, ("varios",
                                       "varias",
                                       "cada")))):
        conceptos.add("estudios_varios")

    # Red de relaciones: la red de productos que suelen
    # ir en el mismo pedido o cesta es la red de
    # relaciones.
    if ("red" in tokens
            and afirmado_19(("red",))
            and _hay_raiz(tokens, ("productos",
                                   "relaciones",
                                   "pedido", "cesta",
                                   "juntos",
                                   "suelen"))):
        conceptos.add("red_relaciones")

    # Calcular con fechas: el tiempo transcurrido entre
    # la averia y su reparacion en dias laborables es
    # dias entre fechas, no supervivencia. Cuanto tarda
    # en ocurrir el suceso sigue en supervivencia.
    if (_hay_raiz(tokens, ("transcurrido",
                           "transcurre",
                           "transcurridos"))
            and "entre" in tokens
            and _hay_raiz(tokens, ("dias", "dia",
                                   "laborables",
                                   "horas"))):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            {"tiempo_hasta_suceso", "tarda",
             "tarda_irse"})

    # Extraer patrones: extraer las matriculas, codigos
    # o telefonos escondidos en el texto es extraer
    # patrones. Extraer el dia de la semana sigue en
    # parte de la fecha.
    if (afirmado_19(("extrae", "extraer", "saca",
                    "sacar", "rescata"))
            and _hay_raiz(tokens, ("texto", "textos",
                                   "notas", "parte",
                                   "partes"))
            and _hay_raiz(tokens, ("matriculas",
                                   "matricula",
                                   "codigos", "codigo",
                                   "telefonos",
                                   "correos",
                                   "escondidas",
                                   "escondidos",
                                   "dentro"))
            and not secuencia_4("dia", "de", "la",
                                "semana")):
        conceptos.add("extraer_patron")
        conceptos.discard("parte_fecha")

    # Huecos de ausencia: senalar las semanas o meses
    # sin partes o sin registros, sin rellenar los
    # huecos, es detectar huecos de ausencia; lo negado
    # no se propone.
    if (afirmado_19(("senala", "senalar", "detecta",
                    "detectar", "muestra",
                    "mostrar", "busca", "buscar"))
            and _hay_raiz(tokens, ("semanas", "semana",
                                   "meses", "mes",
                                   "dias", "fechas"))
            and "sin" in tokens
            and _hay_raiz(tokens, ("huecos", "hueco",
                                   "partes",
                                   "registros",
                                   "datos"))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # Calculadora, dias de retraso sin decir fecha: en
    # cada obra, dias de retraso entre fin previsto y
    # fin real es calculo fila a fila; lo previsto no
    # preve una serie ni opera fechas en R.
    if ("cada" in tokens
            and _hay_raiz(tokens, ("dias", "noches"))
            and "entre" in tokens
            and tokens.index("cada") < min(
                i for i, token in enumerate(tokens)
                if _casa_raiz(token, "dias")
                or _casa_raiz(token, "noches"))
            and min(
                i for i, token in enumerate(tokens)
                if _casa_raiz(token, "dias")
                or _casa_raiz(token, "noches"))
            < tokens.index("entre")
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "promedio"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "prever", "vencimiento", "cada_grupo",
             "agrupacion_clasica"})

    # Calculadora, margen en cada plato: en cada plato
    # o producto, el margen quitando o restando el
    # coste al precio es calculo fila a fila, no
    # calcular el coste de la receta.
    if ("cada" in tokens
            and _hay_raiz(tokens, ("margen",))
            and _hay_raiz(tokens, ("quitando",
                                   "restando",
                                   "descontando",
                                   "menos"))
            and _hay_raiz(tokens, ("coste", "precio",
                                   "receta"))):
        conceptos.add("calculo_fila")
        conceptos.discard("coste_receta")

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_20(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas incompletas: dejar aparte los partes sin
    # matricula, telefono o correo es apartar las filas
    # a las que les falta ese dato.
    if ((afirmado_20(("aparta", "apartar", "separa",
                     "separar"))
            or secuencia_4("deja", "aparte")
            or secuencia_4("dejar", "aparte"))
            and any(
                token == "sin"
                and any(
                    _casa_raiz(otro, raiz)
                    for otro in tokens[i + 1:i + 4]
                    for raiz in ("matricula",
                                 "telefono",
                                 "correo", "numero",
                                 "cuenta", "dato",
                                 "direccion", "dni"))
                for i, token in enumerate(tokens))
            and not _hay_raiz(tokens, ("ningun",
                                       "ninguno",
                                       "ninguna"))):
        conceptos.add("filas_incompletas")

    # Numerar filas: poner numero de orden a cada
    # reserva empezando en uno es numerar las filas.
    if (secuencia_4("numero", "de", "orden")
            and _hay_raiz(tokens, ("cada",
                                   "empezando",
                                   "desde"))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo"})

    # Duplicar tabla: duplicar el inventario, el
    # listado o el archivo sin alterar el original es
    # duplicar la tabla.
    if (afirmado_20(("duplica", "duplicar", "clona",
                    "clonar"))
            and _hay_raiz(tokens, ("inventario",
                                   "listado",
                                   "archivo",
                                   "fichero",
                                   "original"))
            and not _hay_raiz(tokens, ("filas", "fila",
                                       "repetidos"))):
        conceptos.add("duplicar_tabla")
        conceptos.difference_update(
            {"duplicado", "repetidas_fila",
             "repetidos_deja_uno", "sobrante"})

    # Sacar parte de la fecha: sacar la hora, el dia o
    # el mes de cada registro, entrada o salida en una
    # columna aparte es sacar parte de la fecha.
    if (afirmado_20(("saca", "sacar", "extrae",
                    "extraer", "obten", "obtener"))
            and _hay_raiz(tokens, ("hora", "horas",
                                   "dia", "mes",
                                   "ano"))
            and _hay_raiz(tokens, ("registro",
                                   "registros",
                                   "entrada",
                                   "salida", "cita",
                                   "fecha"))
            and not _hay_raiz(tokens, ("consumo",
                                       "patron"))):
        conceptos.add("parte_fecha")
        conceptos.discard("columna_nueva")

    # Vencimientos: los contratos que vencen pronto con
    # su fecha y dias restantes son vencimientos, no
    # dias entre dos fechas.
    # La fecha de vencimiento que cae en festivo es
    # aplicar el calendario: el verbo es vencer o
    # caducar pronto, con dias restantes.
    if (afirmado_20(("vencen", "vence", "caducan",
                    "caduca"))
            and _hay_raiz(tokens, ("pronto",
                                   "restantes",
                                   "restante",
                                   "fecha",
                                   "dias"))):
        conceptos.add("vencimiento")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion"})

    # Cambios bruscos sin verbo: los cambios bruscos o
    # saltos repentinos en una serie o medida son
    # cambios bruscos aunque nadie diga detectar.
    if (_hay_raiz(tokens, ("bruscos", "brusco",
                           "bruscas", "repentinos",
                           "repentino"))
            and _hay_raiz(tokens, ("cambios", "cambio",
                                   "saltos", "salto"))
            and afirmado_20(("bruscos", "brusco",
                            "repentinos",
                            "repentino"))):
        conceptos.add("salto_serie")

    # Huecos de ausencia nombrados: los huecos de
    # ausencia, que meses no hay registros, es detectar
    # huecos; rellenar negado no se propone.
    if (secuencia_4("huecos", "de", "ausencia")
            or (afirmado_20(("huecos", "hueco"))
                and cerca_9(("no", "sin"),
                            ("hay", "registros",
                             "datos", "partes"), 3)
                and _hay_raiz(tokens, ("meses", "mes",
                                       "semanas",
                                       "centro",
                                       "local")))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "sin_pareja_llano"})

    # Segmentar por valor sin decir segmentos: los
    # tramos de gasto o cuota en bajo, medio y alto son
    # segmentar por valor; los segmentos de
    # comportamiento negados no se proponen.
    if (afirmado_20(("tramo", "tramos"))
            and _hay_raiz(tokens, ("gasto", "cuota",
                                   "importe",
                                   "valor",
                                   "ingresos"))
            and "bajo" in tokens and "alto" in tokens):
        conceptos.update(
            {"segmentar_valor", "segmentar"})
        conceptos.discard("segmentar_variante")

    # Clustering nombrado: el clustering de alumnos por
    # notas y asistencia es segmentar filas parecidas;
    # segmentar por tramos negado no se propone.
    if (afirmado_20(("clustering", "cluster"))
            and not cerca_9(("sin", "no"),
                            ("clustering",
                             "cluster"), 2)):
        conceptos.update(
            {"segmentar_variante", "segmentar",
             "parecido_entre"})
        conceptos.discard("segmentar_valor")

    # Texto con cifras: preparar el documento de
    # resultados rellenando huecos es texto con huecos,
    # no rellenar celdas; el grafico negado no sale.
    if (afirmado_20(("prepara", "preparar", "escribe",
                    "escribir", "redacta",
                    "redactar"))
            and _hay_raiz(tokens, ("documento",
                                   "resumen",
                                   "informe",
                                   "texto"))
            and _hay_raiz(tokens, ("hueco", "huecos",
                                   "cifra",
                                   "cifras"))):
        conceptos.add("texto_con_cifras")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # Ordenar colocando: colocar todas las rutas por
    # entregas, sin limitar a las tres mejores, es
    # ordenar todas; el recorte negado veta el ranking.
    if (afirmado_20(("coloca", "colocar", "ordena",
                    "ordenar", "pon", "poner"))
            and _hay_raiz(tokens, ("todas", "todos"))
            and "por" in tokens):
        conceptos.add("ordenar")
        if cerca_9(("sin", "no"),
                   ("limitar", "recortar",
                    "cortar", "quedarte",
                    "quedarse"), 2):
            conceptos.difference_update(
                {"numero_mas", "superlativo",
                 "ranking_top"})

    # Calculadora, existencias tras entradas y salidas:
    # en cada referencia, las existencias finales tras
    # entradas y salidas son calculo fila a fila.
    if ("cada" in tokens
            and _hay_raiz(tokens, ("existencias",
                                   "stock"))
            and _hay_raiz(tokens, ("entradas",
                                   "entrada"))
            and _hay_raiz(tokens, ("salidas",
                                   "salida"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_21(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Quitar filas con errores: descartar o quitar las
    # facturas cuyo total viene con formato no valido o
    # erroneo es quitar filas con errores, no filtrar
    # por una condicion de negocio. Verlas sin quitarlas
    # sigue en ver errores.
    if (afirmado_21(("descarta", "descartar", "quita",
                    "quitar", "elimina", "eliminar",
                    "fuera"))
            and _hay_raiz(tokens, ("formato",
                                   "erroneo",
                                   "erronea",
                                   "errores",
                                   "error"))
            and _hay_raiz(tokens, ("valido", "valida",
                                   "erroneo",
                                   "erronea",
                                   "errores"))):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte"})

    # Crear un calendario: hacer un calendario con un
    # dia por fila desde una fecha a otra es crear el
    # calendario, no calcular dias entre fechas.
    if (afirmado_21(("haz", "hacer", "crea", "crear",
                    "genera", "generar", "monta",
                    "montar"))
            and "calendario" in tokens
            and cerca_9(("dia", "dias", "semana",
                         "mes"),
                        ("fila", "filas"), 3)):
        conceptos.add("crear_calendario")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion"})

    # Aplicar un calendario: cruzar las rutas con el
    # calendario laboral y marcar los dias no
    # laborables o festivos es aplicar el calendario,
    # no crear uno nuevo ni unir tablas por clave.
    if ("calendario" in tokens
            and _hay_raiz(tokens, ("laboral",
                                   "laborables",
                                   "festivos",
                                   "festivo"))
            and afirmado_21(("cruza", "cruzar", "marca",
                            "marcar", "aplica",
                            "aplicar"))
            and not afirmado_21(("crea", "crear",
                                "genera", "generar",
                                "haz", "hacer"))):
        conceptos.add("calendario")
        conceptos.difference_update(
            {"crear_calendario", "unir_tablas_llano"})

    # Quedarse con una parte del texto: crear una
    # columna con la primera o ultima letra de cada
    # nombre o codigo es parte del texto, no calculo.
    if (cerca_9(("primera", "primeras", "ultima",
                 "ultimas"),
                ("letra", "letras", "caracter",
                 "caracteres", "digito",
                 "digitos"), 2)
            and afirmado_21(("crea", "crear", "saca",
                            "sacar", "extrae",
                            "extraer", "pon",
                            "poner", "columna"))):
        conceptos.update(
            {"parte_del_texto", "parte_texto"})
        conceptos.discard("columna_nueva")

    # Comparar cantidades: contrastar lo facturado con
    # lo cobrado, lo esperado con lo real o lo vendido
    # con lo cobrado por cliente y decir si cuadra es
    # comparar cantidades en R, no unir ni agrupar en
    # Trabajo.
    if (afirmado_21(("contrasta", "contrastar",
                    "compara", "comparar",
                    "cuadra", "cuadran"))
            and _hay_raiz(tokens, ("facturado",
                                   "cobrado",
                                   "esperado",
                                   "vendido",
                                   "presupuestado",
                                   "real"))
            and "con" in tokens):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"unir_tablas_llano",
             "agrupacion_clasica", "cada_grupo",
             "conciliar", "conciliar_dos",
             "por_grupo", "total_clasico"})

    # Detectar solapes: el mismo equipo, persona o
    # recurso asignado a la vez en dos sitios u obras
    # es un solape.
    if (cerca_9(("mismo", "misma"),
                ("equipo", "persona", "recurso",
                 "sillon", "sala", "vehiculo"), 2)
            and (secuencia_4("a", "la", "vez")
                 or _hay_raiz(tokens, ("solape",
                                       "solapan",
                                       "pisan")))):
        conceptos.add("solape")

    # Necesidades de compra: calcular las compras segun
    # existencias, stock y reservas o pedidos previstos
    # es calcular necesidades, no prever una serie.
    if (afirmado_21(("calcula", "calcular", "compra",
                    "compras", "comprar"))
            and _hay_raiz(tokens, ("existencias",
                                   "stock"))
            and _hay_raiz(tokens, ("reservas",
                                   "pedidos",
                                   "previstas",
                                   "previstos",
                                   "demanda"))):
        conceptos.update(
            {"necesidades_compra", "necesidades"})
        conceptos.discard("prever")

    # Peso total fisico por grupo: el peso total de
    # mercancia recibida, entregada o cargada por cada
    # almacen es la suma clasica por grupo de Trabajo.
    if (secuencia_4("peso", "total")
            and _hay_raiz(tokens, ("mercancia",
                                   "recibida",
                                   "recibido",
                                   "entregada",
                                   "cargada",
                                   "transportada",
                                   "kilos", "kg",
                                   "toneladas"))
            and "cada" in tokens):
        conceptos.update(
            {"cada_grupo", "agrupacion_clasica"})
        conceptos.difference_update(
            {"peso_total", "calculo_grupo"})

    # Cuenta clasica por grupo: cuantos clientes
    # atendio, vendio o recibio cada dependiente es
    # contar por grupo en Trabajo, no una regresion.
    if (_hay_raiz(tokens, ("cuantos", "cuantas"))
            and "cada" in tokens
            and afirmado_21(("atendio", "atendieron",
                            "vendio", "recibio",
                            "despacho", "sirvio",
                            "entrego"))
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "porcentaje",
                                       "probabilidad"))):
        conceptos.update(
            {"cada_grupo", "agrupacion_clasica"})
        conceptos.difference_update(
            {"calculo_grupo", "explicar"})

    # Importe clasico en cada grupo: cuanto se invirtio,
    # gasto o ingreso en cada curso u obra es agrupar
    # en Trabajo.
    if (_hay_raiz(tokens, ("cuanto", "cuantos",
                           "cuantas"))
            and afirmado_21(("invirtio", "invertido",
                            "inversion", "gasto",
                            "gastado", "ingreso",
                            "ingresado"))
            and "cada" in tokens
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "porcentaje"))):
        conceptos.update(
            {"cada_grupo", "agrupacion_clasica"})

    # Huecos de ausencia: marcar los dias o semanas sin
    # citas, partes o registros, sin rellenar huecos,
    # es detectar huecos; lo negado no se propone.
    if (afirmado_21(("marca", "marcar", "senala",
                    "senalar", "detecta",
                    "detectar", "muestra",
                    "mostrar"))
            and _hay_raiz(tokens, ("dias", "semanas",
                                   "meses", "fechas"))
            and "sin" in tokens
            and _hay_raiz(tokens, ("citas", "partes",
                                   "registros",
                                   "huecos",
                                   "datos"))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_22(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Unir tablas por clave: juntar nominas y empleados
    # por el numero de empleado en una sola tabla es
    # unir por clave, no apilar una tras otra.
    if (afirmado_22(("junta", "juntar", "une", "unir",
                    "combina", "combinar", "cruza",
                    "cruzar"))
            and cerca_9(("por",),
                        ("numero", "codigo",
                         "clave", "identificador",
                         "referencia"), 3)
            and not cerca_9(("tras", "debajo",
                             "encima"),
                            ("otra", "otro",
                             "del"), 2)
            and not cerca_9(("no", "sin"),
                            ("por",), 3)):
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update(
            {"apilar", "unir_columnas",
             "unir_textos"})

    # Crear un calendario: generar una lista de fechas
    # dia a dia para la temporada es crear el
    # calendario aunque no diga la palabra calendario.
    if (afirmado_22(("genera", "generar", "crea",
                    "crear", "haz", "hacer"))
            and _hay_raiz(tokens, ("fechas", "fecha",
                                   "dias"))
            and (secuencia_4("dia", "a", "dia")
                 or secuencia_4("mes", "a", "mes")
                 or cerca_9(("cada",),
                            ("dia", "semana",
                             "mes"), 2))):
        conceptos.add("crear_calendario")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion"})

    # Seleccionar y renombrar: selecciona solo unas
    # columnas y cambia un nombre por otro es
    # seleccionar y renombrar, no filtrar filas ni
    # buscar y reemplazar valores.
    if (afirmado_22(("selecciona", "seleccionar",
                    "elige", "elegir", "deja",
                    "dejar"))
            and _hay_raiz(tokens, ("solo", "solamente",
                                   "unicamente"))
            and afirmado_22(("cambia", "cambiar",
                            "renombra",
                            "renombrar"))
            and "por" in tokens):
        conceptos.update(
            {"elegir_columnas", "renombrar_columna"})
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "buscar_reemplazar"})

    # Duplicar tabla: copiar el parte o la tabla tal
    # cual y seguir con la copia es duplicar la tabla,
    # no agrupar. Dejar una sola copia de cada repetido
    # sigue en quitar repetidos.
    if (afirmado_22(("copia", "copiar", "duplica",
                    "duplicar", "clona", "clonar"))
            and _hay_raiz(tokens, ("tal", "copia",
                                   "original"))
            and not secuencia_4("una", "sola",
                                "copia")
            and not secuencia_4("solo", "una",
                                "copia")
            and not secuencia_4("unica", "copia")
            and not _hay_raiz(tokens, ("repetidos",
                                       "repetidas",
                                       "repetido",
                                       "duplicados"))):
        conceptos.add("duplicar_tabla")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "calculo_grupo"})

    # Convertir unidades: pasar la temperatura de
    # Fahrenheit a Celsius, kilos a libras o metros a
    # pies es convertir unidades.
    if (_hay_raiz(tokens, ("fahrenheit", "celsius",
                           "kelvin", "libras",
                           "onzas", "pies",
                           "pulgadas", "millas",
                           "galones"))
            and afirmado_22(("pasa", "pasar",
                            "convierte",
                            "convertir",
                            "temperatura"))
            and "calculadora" not in tokens):
        conceptos.add("convertir_unidades")
        conceptos.discard("calculo_fila")

    # Contar valores y proporciones: contar los envios
    # por provincia y el porcentaje de cada provincia
    # es frecuencias con su parte del total.
    if (afirmado_22(("cuenta", "contar", "cuantos",
                    "cuantas"))
            and afirmado_22(("porcentaje",
                            "proporcion"),
                           ventana=4)
            and "cada" in tokens):
        conceptos.update(
            {"veces_peso", "cien_proporcion"})
        conceptos.difference_update(
            {"cada_grupo", "por_grupo"})

    # Grafico de diagnostico: el histograma de la
    # variable y el grafico de palanca, residuos o
    # diagnostico del modelo es grafico de
    # investigacion, no el grafico para ensenar.
    if (afirmado_22(("palanca", "residuos",
                    "diagnostico", "histograma"),
                   ventana=5)
            and _hay_raiz(tokens, ("modelo",
                                   "variable",
                                   "grafico",
                                   "regresion"))):
        conceptos.add("grafico_diagnostico")

    # Texto con cifras: redactar el correo o documento
    # con huecos que se rellenen con las cifras es
    # texto con huecos, no rellenar celdas.
    if (afirmado_22(("redacta", "redactar", "escribe",
                    "escribir", "prepara",
                    "preparar"))
            and _hay_raiz(tokens, ("correo", "carta",
                                   "documento",
                                   "resumen",
                                   "informe",
                                   "texto"))
            and _hay_raiz(tokens, ("hueco", "huecos"))):
        conceptos.add("texto_con_cifras")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # Comparar contra una referencia: si la duracion
    # media difiere de los minutos previstos, esperados
    # o prometidos es una muestra contra su referencia.
    if (afirmado_22(("previstos", "previsto",
                    "previstas", "prometido",
                    "anunciado", "objetivo"))
            and afirmado_22(("difiere", "difieren"))
            and _hay_raiz(tokens, ("media", "medio",
                                   "promedio"))):
        conceptos.add("contra_referencia")

    # ANCOVA: comparar el consumo teniendo en cuenta
    # los kilometros, la edad o otra columna es
    # comparar grupos ajustando por esa columna.
    if (afirmado_22(("compara", "comparar",
                    "contrasta", "contrastar"))
            and ((secuencia_4("teniendo", "en",
                              "cuenta")
                  and _hay_raiz(tokens,
                                ("kilometros",
                                 "edad",
                                 "ingresos",
                                 "antiguedad",
                                 "tamano", "peso",
                                 "altura",
                                 "experiencia")))
                 or secuencia_4("ajustando", "por")
                 or _hay_raiz(tokens, ("ancova",)))
            and not _hay_raiz(tokens, ("aleatorio",
                                       "aleatoria"))):
        conceptos.add("ajustar_ancova")

    # Analisis factorial: los factores detras de las
    # variables o items, o resumir items en factores,
    # es el analisis factorial.
    if (afirmado_22(("factores", "factorial"))
            and _hay_raiz(tokens, ("variables",
                                   "variable",
                                   "items",
                                   "detras",
                                   "resumir",
                                   "analisis"))):
        conceptos.add("factorial")

    # Duplicados estadisticos: senalar pedidos que
    # parecen duplicados por cliente, importe y hora
    # cercana es detectar duplicados probables, no un
    # calculo fila a fila ni quitar repetidos exactos.
    if (_hay_raiz(tokens, ("parecen", "parece",
                           "probables",
                           "probable",
                           "sospechosos"))
            and _hay_raiz(tokens, ("duplicados",
                                   "duplicado",
                                   "repetidos"))
            and afirmado_22(("senala", "senalar",
                            "detecta", "detectar",
                            "busca", "buscar",
                            "parecen"))):
        conceptos.add("duplicados_probables")
        conceptos.difference_update(
            {"calculo_fila", "duplicado",
             "repetidos_deja_uno", "ratio",
             "division_unidad",
             "rendimiento_unidad"})

    # Elegir tabla: cual de las dos tablas es mejor base
    # segun calidad o cobertura es elegir tabla.
    if (cerca_9(("cual", "que"), ("tabla", "tablas"),
                4)
            and _hay_raiz(tokens, ("mejor", "conviene",
                                   "elegir", "base",
                                   "usar"))
            and _hay_raiz(tokens, ("calidad",
                                   "cobertura",
                                   "completa"))):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"calidad", "calidad_aviso",
             "calidad_regla"})

    # Suma clasica por grupo: la suma de horas, importe
    # o unidades por cada linea o grupo es agrupar en
    # Trabajo, no calculo fila a fila.
    # «En cada factura, suma el IVA» es calculadora:
    # la suma clasica va por cada grupo.
    if (afirmado_22(("suma", "sumar", "total"))
            and secuencia_4("por", "cada")
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "porcentaje",
                                       "fila"))):
        conceptos.update(
            {"cada_grupo", "agrupacion_clasica"})
        conceptos.difference_update(
            {"calculo_fila", "calculo_grupo"})

    # Filtrar dejando las de hoy: deja las entregas de
    # hoy, sin ordenarlas, es filtrar; lo negado no se
    # propone.
    if (afirmado_22(("deja", "dejar", "quedate",
                    "quedarse", "ensena",
                    "muestra"))
            and _hay_raiz(tokens, ("hoy", "manana",
                                   "ayer", "semana",
                                   "pendientes",
                                   "vencidas"))
            and cerca_9(("sin", "no"),
                        ("ordenarlas", "ordenar",
                         "ordenarlos"), 2)):
        conceptos.update(
            {"filtrar", "filtro_quedarse"})
        conceptos.discard("ordenar")

    # Huecos de ausencia: que columnas vienen mas
    # vacias o con mas huecos, sin completarlas, es
    # detectar huecos; lo negado no se propone.
    # Fuera las filas con hueco en las columnas que
    # marque es quitar incompletas, no contar huecos.
    if (_hay_raiz(tokens, ("columnas", "columna"))
            and (_hay_raiz(tokens, ("vacias", "vacia"))
                 or secuencia_4("mas", "huecos"))
            and not afirmado_22(("fuera", "quita",
                                "quitar",
                                "elimina"))
            and afirmado_22(("vienen", "estan",
                            "tienen", "que",
                            "cuales"))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_23(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas incompletas: aislar o apartar los envios a
    # los que les falta el codigo postal, el telefono o
    # un dato es quedarse con las incompletas.
    if (afirmado_23(("aisla", "aislar", "aparta",
                    "apartar", "separa", "separar",
                    "ensena", "muestra"))
            and _hay_raiz(tokens, ("falta", "faltan",
                                   "faltando"))
            and _hay_raiz(tokens, ("codigo", "telefono",
                                   "correo", "dato",
                                   "datos", "nombre",
                                   "direccion",
                                   "cuenta"))):
        conceptos.add("filas_incompletas")

    # Volcar en otra tabla: adaptar el parte a la
    # plantilla de nominas, columna a columna, es
    # volcar a la plantilla.
    if (afirmado_23(("adapta", "adaptar", "vuelca",
                    "volcar", "ajusta", "ajustar",
                    "encaja", "encajar"))
            and _hay_raiz(tokens, ("plantilla",
                                   "formato"))
            and _hay_raiz(tokens, ("columna",
                                   "columnas"))):
        conceptos.add("volcar_destino")

    # Tomar una muestra: tomar o elegir al azar un
    # numero de expedientes o filas para la auditoria
    # es tomar una muestra, no comparar grupos.
    if (secuencia_4("al", "azar")
            and afirmado_23(("toma", "tomar", "elige",
                            "elegir", "selecciona",
                            "seleccionar", "saca",
                            "sacar"))):
        conceptos.add("muestra_azar")
        conceptos.difference_update(
            {"comparar", "dos_grupos"})

    # Ver filas con errores: dejar a la vista o mostrar
    # las filas con error, sin quitarlas, es ver los
    # errores.
    if (_hay_raiz(tokens, ("filas", "fila"))
            and _hay_raiz(tokens, ("error", "errores",
                                   "erroneas"))
            and (secuencia_4("a", "la", "vista")
                 or afirmado_23(("ensena", "ensename",
                                "muestrame",
                                "mostrar", "ver",
                                "deja", "dejar")))
            and not afirmado_23(("quita", "quitar",
                                "descarta",
                                "elimina"))):
        conceptos.add("ver_errores")
        conceptos.discard("quitar_errores")

    # Comparacion A/B: la diferencia de clics entre el
    # anuncio, la version o el asunto A y el B en el
    # experimento es la variante A/B.
    if (_hay_raiz(tokens, ("experimento", "prueba"))
            and "a" in tokens and "b" in tokens
            and _hay_raiz(tokens, ("clics", "clic",
                                   "anuncio",
                                   "version",
                                   "asunto",
                                   "diferencia",
                                   "conversion"))):
        conceptos.update({"ab_resultado", "senal_ab"})

    # Supervivencia: cuanto tardan los pacientes en
    # recaer, fallar o irse contando a los que siguen
    # bien o aun no les ha pasado es tiempo hasta el
    # suceso con censurados.
    if (afirmado_23(("tardan", "tarda", "tardar"))
            and _hay_raiz(tokens, ("recaer", "recaida",
                                   "fallar", "fallo",
                                   "irse", "baja",
                                   "siguen",
                                   "censurados"))
            and _hay_raiz(tokens, ("siguen", "aun",
                                   "todavia",
                                   "censurados",
                                   "contando"))):
        conceptos.update(
            {"tiempo_hasta_suceso", "tarda_irse"})

    # Correlacion nombrada: la correlacion entre dos
    # columnas, aunque una sea una probabilidad, es
    # correlacion y no regresion logistica. Predecir la
    # probabilidad de que ocurra sigue en logistica.
    if (afirmado_23(("correlacion", "correlaciones"))
            and "entre" in tokens
            and not afirmado_23(("predecir", "predecir",
                                "predice",
                                "probabilidad"))):
        conceptos.add("relacion")
        conceptos.difference_update(
            {"probabilidad_ocurra", "logistica",
             "causa_binario", "probabilidad"})
    if (afirmado_23(("correlacion",))
            and "entre" in tokens
            and _hay_raiz(tokens, ("medida",
                                   "relacion"))):
        conceptos.add("relacion")
        conceptos.difference_update(
            {"probabilidad_ocurra", "logistica",
             "causa_binario", "probabilidad"})

    # Segmentar por valor: segmentos por tramos de
    # ticket, cuota o gasto es segmentar por valor; el
    # comportamiento de compra negado no se propone.
    if (afirmado_23(("segmento", "segmentos",
                    "segmentar", "segmenta"))
            and afirmado_23(("tramo", "tramos"),
                           ventana=3)
            and _hay_raiz(tokens, ("ticket", "cuota",
                                   "gasto",
                                   "importe",
                                   "valor"))):
        conceptos.update(
            {"segmentar_valor", "segmentar"})
        conceptos.discard("segmentar_variante")

    # Calculadora, dias de retraso en cada fila: en
    # cada alquiler, los dias de retraso en la
    # devolucion son calculo fila a fila aunque no
    # diga entre que fechas.
    if ("cada" in tokens
            and cerca_9(("dias",),
                        ("retraso", "demora",
                         "retrasados"), 3)
            and not _hay_raiz(tokens, ("media",
                                       "mediana",
                                       "promedio",
                                       "total"))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "vencimiento", "agrupacion_clasica",
             "cada_grupo"})

    # -- La misma tarea contada
    # con otros sinonimos o sin el verbo de la pieza.
    def afirmado_24(raices: tuple[str, ...],
                   ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas incompletas: apartar las citas sin
    # profesional, responsable o dato asignado es
    # quedarse con las incompletas.
    if (afirmado_24(("aparta", "apartar", "aisla",
                    "aislar", "separa", "separar"))
            and any(
                token == "sin"
                and any(
                    _casa_raiz(otro, raiz)
                    for otro in tokens[i + 1:i + 4]
                    for raiz in ("profesional",
                                 "responsable",
                                 "asignado",
                                 "telefono",
                                 "correo",
                                 "numero", "dato",
                                 "matricula"))
                for i, token in enumerate(tokens))):
        conceptos.add("filas_incompletas")

    # Crear un calendario: hacer un calendario diario,
    # semanal o mensual entre dos fechas es crear el
    # calendario, no aplicar uno laboral.
    if (afirmado_24(("haz", "hacer", "crea", "crear",
                    "genera", "generar"))
            and "calendario" in tokens
            and _hay_raiz(tokens, ("diario", "diaria",
                                   "semanal",
                                   "mensual",
                                   "entre"))):
        conceptos.add("crear_calendario")
        conceptos.difference_update(
            {"calendario", "dias_entre",
             "fechas_operacion"})

    # Numerar filas: poner un contador o numero de fila
    # a cada parte empezando en uno es numerar, no el
    # consumo entre lecturas del contador.
    if (_hay_raiz(tokens, ("contador", "numero"))
            and _hay_raiz(tokens, ("fila", "filas",
                                   "orden"))
            and "cada" in tokens
            and afirmado_24(("pon", "poner", "anade",
                            "anadir", "crea",
                            "crear"))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"consumo_entre_lecturas", "lecturas",
             "agrupacion_clasica"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"afirmado_24"}
        }
    )
