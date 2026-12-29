"""La misma tarea contada con otros sinónimos: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _casa_raiz, _hay_raiz

__all__ = ["aplicar_sinonimos_3"]


def aplicar_sinonimos_3(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_24 = contexto.get("afirmado_24")
    secuencia_4 = contexto.get("secuencia_4")
    # Modificar valor: cambiar el estado o el valor de
    # unas reservas concretas a otro valor es modificar
    # valor buscando por su codigo.
    if (afirmado_24(("cambia", "cambiar", "actualiza",
                    "actualizar", "corrige",
                    "corregir"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("reservas",
                                   "reserva",
                                   "pedidos",
                                   "pedido",
                                   "facturas"))
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")

    # Ver filas con errores: ensename las citas o filas
    # que salieron mal y por que, sin tocarlas, es ver
    # los errores.
    if (afirmado_24(("ensename", "ensena", "muestrame",
                    "ver", "deja"))
            and _hay_raiz(tokens, ("mal", "error",
                                   "errores",
                                   "erroneas"))
            and not afirmado_24(("quita", "quitar",
                                "descarta",
                                "elimina",
                                "corrige"))):
        conceptos.add("ver_errores")
        conceptos.discard("quitar_errores")

    # Ranking: las cinco obras con mayor o menor gasto,
    # de mayor a menor, es el ranking de las primeras,
    # no ordenar todas en Trabajo.
    if (_hay_raiz(tokens, ("mayor", "menor",
                           "mayores", "menores"))
            and ("numero_palabra" in conceptos
                 or "numero" in conceptos)
            and (secuencia_4("de", "mayor", "a",
                             "menor")
                 or secuencia_4("de", "menor", "a",
                                "mayor")
                 or _hay_raiz(tokens, ("con",)))
            and not _hay_raiz(tokens, ("todas",
                                       "todos"))):
        conceptos.update({"ranking_top", "numero_mas"})
        conceptos.discard("ordenar")

    # Comparar grupos: si los dias medios o la media
    # difieren entre las dos empresas o grupos es
    # comparar grupos, no calcular fechas.
    if (afirmado_24(("difieren", "difiere",
                    "diferencia", "compara",
                    "comparar", "contrasta"))
            and "entre" in tokens
            and _hay_raiz(tokens, ("dos", "grupos",
                                   "empresas",
                                   "tiendas",
                                   "sedes",
                                   "canales"))
            and _hay_raiz(tokens, ("media", "medios",
                                   "medias",
                                   "promedio"))):
        conceptos.add("comparar")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "contra_referencia"})

    # Mixtos: comparar teniendo en cuenta el profesor,
    # el aula o la sede de cada grupo como efecto
    # aleatorio es grupos dentro de grupos.
    if (_hay_raiz(tokens, ("aleatorio", "aleatoria"))
            and afirmado_24(("compara", "comparar",
                            "contrasta",
                            "teniendo"))):
        conceptos.add("grupos_dentro")
        conceptos.discard("ajustar_ancova")

    # Muestra de auditoria: cuantas reservas o facturas
    # conviene auditar o revisar y que se concluye es
    # calcular la muestra de auditoria.
    if (_hay_raiz(tokens, ("cuantas", "cuantos",
                           "cuanta", "cuanto"))
            and afirmado_24(("auditar", "auditoria",
                            "revisar"))
            and _hay_raiz(tokens, ("conviene",
                                   "concluye",
                                   "concluir",
                                   "muestra",
                                   "detectar"))):
        conceptos.add("muestra_auditoria")
        conceptos.difference_update(
            {"comparar", "diferencia"})

    # Comparar cantidades: comparar el peso declarado
    # con el pesado, lo esperado con lo real, en cada
    # envio y senalar diferencias es comparar
    # cantidades.
    if (afirmado_24(("compara", "comparar",
                    "contrasta", "contrastar"))
            and "con" in tokens
            and _hay_raiz(tokens, ("declarado",
                                   "pesado",
                                   "esperado",
                                   "facturado",
                                   "cobrado",
                                   "presupuestado",
                                   "registrado"))):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"comparar", "conciliar",
             "conciliar_dos", "por_grupo"})

    # Necesidades de compra: que ingredientes o
    # productos comprar descontando lo que hay en la
    # despensa, el stock y la demanda es calcular
    # necesidades, no el coste de la receta.
    if (afirmado_24(("comprar", "compra", "compras"))
            and _hay_raiz(tokens, ("despensa", "stock",
                                   "existencias",
                                   "demanda",
                                   "descontando"))
            and _hay_raiz(tokens, ("ingredientes",
                                   "productos",
                                   "demanda",
                                   "despensa"))):
        conceptos.update(
            {"necesidades_compra", "necesidades"})
        conceptos.difference_update(
            {"coste_receta", "prever"})

    # Historico de cambios: reconstruir el historial o
    # historico de cambios de cada articulo es el
    # historico, aunque no diga desde y hasta.
    # Segun el historico, que precio estaba vigente es
    # valor vigente: hace falta reconstruir el historial
    # de cambios.
    if ((afirmado_24(("reconstruye", "reconstruir"))
            or secuencia_4("historial", "de",
                           "cambios"))
            and _hay_raiz(tokens, ("cambios",
                                   "historial",
                                   "historico"))):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"dias_entre", "cambiado_desde",
             "valor_vigente_llano"})

    # Cambios bruscos: detectar caidas o subidas
    # repentinas de produccion o ventas entre turnos
    # es cambios bruscos, no calculo fila a fila.
    if (afirmado_24(("detecta", "detectar", "busca",
                    "buscar"))
            and _hay_raiz(tokens, ("repentinas",
                                   "repentina",
                                   "repentinos",
                                   "bruscas",
                                   "bruscos"))
            and _hay_raiz(tokens, ("caidas", "caida",
                                   "subidas",
                                   "saltos",
                                   "cambios"))):
        conceptos.add("salto_serie")
        conceptos.difference_update(
            {"calculo_fila", "ratio",
             "division_unidad",
             "rendimiento_unidad"})

    # Segmentar por comportamiento: segmentar por
    # frecuencia de uso y cuanto hace que no vienen, o
    # por recencia, es comportamiento, no clustering
    # por parecido.
    if (afirmado_24(("segmenta", "segmentar",
                    "segmentos", "segmento"))
            and _hay_raiz(tokens, ("frecuencia",
                                   "recencia"))
            and _hay_raiz(tokens, ("uso", "vienen",
                                   "compra",
                                   "compras",
                                   "visitas"))):
        conceptos.update(
            {"segmentar_comportamiento",
             "segmentar"})
        conceptos.difference_update(
            {"segmentar_variante", "parecido_entre",
             "segmentar_valor"})

    # Huecos de ausencia: que datos faltan mas en las
    # fichas y si se amontonan o concentran en un curso
    # es detectar huecos de ausencia.
    # Fuera las fichas a las que les falta un dato es
    # quitar incompletas: aqui se pregunta que datos
    # faltan mas y si se amontonan.
    if ((secuencia_4("datos", "faltan")
            or secuencia_4("faltan", "mas")
            or _hay_raiz(tokens, ("amontonan",
                                  "concentran")))
            and _hay_raiz(tokens, ("datos", "fichas",
                                   "columnas",
                                   "campos"))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "filas_incompletas"})

    # Quitar acentos conservando el caso: eliminar o
    # quitar las tildes o acentos conservando o
    # manteniendo las mayusculas es quitar acentos; lo
    # conservado no se propone como tarea.
    # Poner en mayusculas conservando las tildes es
    # mayusculas: el verbo quita las tildes, o se dejan
    # los nombres sin tildes.
    if ((afirmado_24(("elimina", "eliminar", "quita",
                     "quitar"))
            and _hay_raiz(tokens, ("tildes", "tilde",
                                   "acentos",
                                   "acento")))
            or (afirmado_24(("deja", "dejar", "pon",
                            "poner"))
                and (secuencia_4("sin", "tildes")
                     or secuencia_4("sin",
                                    "acentos")))):
        conceptos.add("quitar_acentos")
        conceptos.difference_update(
            {"caso_mayusculas", "mayusculas"})


    # -- La misma tarea contada
    # con otros sinonimos o con la negacion pegada.
    def afirmado_25(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Una muestra: contrastar o comparar la media o el
    # promedio contra un valor numerico (los 4 grados,
    # los 30 minutos, los 100 euros) es comparar contra
    # una referencia, no comparar dos grupos.
    # La media entre dos grupos sin valor contra el que
    # contrastar sigue en comparar grupos, y lo
    # facturado contra lo cobrado sin media sigue en
    # comparar cantidades, y la diferencia contra su
    # media de dos aparatos sigue en concordancia.
    if (afirmado_25(("contrasta", "contrastar",
                     "compara", "comparar",
                     "difiere", "diferencia"))
            and _hay_raiz(tokens, ("media", "medio",
                                   "medios", "medias",
                                   "promedio"))
            and "contra" in tokens
            and any(token.isdigit()
                    for token in tokens)
            and not _hay_raiz(tokens,
                              ("concordancia",
                               "aparatos", "metodos"))):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            {"comparar", "esperado_real"})

    # Segmentar por valor con el comportamiento negado:
    # segmentar en tramos de gasto, valor, importe,
    # cuota o ticket afirmado, sin segmentar por
    # frecuencia ni por cuanto hace que no vienen, es
    # segmentar por valor; lo negado no enciende el
    # comportamiento ni lo penaliza.
    # Segmentar por frecuencia afirmado sin tramos de
    # valor sigue en comportamiento.
    _tramos_valor_1 = any(
        _casa_raiz(token, "tramos")
        or _casa_raiz(token, "tramo")
        or _casa_raiz(token, "niveles")
        for token in tokens) and _hay_raiz(
            tokens, ("gasto", "valor", "importe",
                     "cuota", "ticket", "salario"))
    _comportamiento_negado_1 = any(
        token in ("sin", "no", "ni")
        and any(_casa_raiz(otro, "segmenta")
                for otro in tokens[i + 1:i + 3])
        and _hay_raiz(tokens[i:], ("frecuencia",
                                   "recencia",
                                   "vienen"))
        for i, token in enumerate(tokens))
    if (afirmado_25(("segmenta", "segmentar",
                     "segmentos", "segmento"))
            and _tramos_valor_1
            and _comportamiento_negado_1):
        conceptos.update({"segmentar_valor", "segmentar"})
        conceptos.discard("segmentar_comportamiento")


    # -- Pedir descontando,
    # coste con sus componentes, sacar el codigo de la
    # descripcion, rellenar sin eliminar incompletas y
    # contar dias sin reservas.
    def afirmado_26(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Necesidades: que pedir, comprar o encargar
    # descontando lo que hay (camara, despensa, stock,
    # existencias) y teniendo en cuenta la demanda es
    # necesidades, no prever la serie.
    # Prever la demanda sin pedir ni descontando sigue
    # en serie temporal.
    if (afirmado_26(("pedir", "comprar", "encargar",
                     "compra", "compras"))
            and _hay_raiz(tokens, ("descontando",
                                   "descontar"))
            and _hay_raiz(tokens, ("demanda", "stock",
                                   "existencias",
                                   "despensa",
                                   "camara",
                                   "almacen"))):
        conceptos.update(
            {"necesidades_compra", "necesidades"})
        conceptos.difference_update(
            {"prever", "coste_receta"})

    # Coste de receta o producto: calcular el coste de
    # cada ramo, plato o producto con sus flores,
    # ingredientes o componentes es coste de receta.
    # El margen en cada plato quitando el coste al
    # precio sigue en la calculadora, y dividir el
    # gasto entre sus kilos para el coste por kilo
    # tambien: hace falta con sus componentes, y sin
    # calcular el coste negado no enciende.
    if ((afirmado_26(("calcular", "calcula"))
            or not any(
                token in ("sin", "no", "ni")
                and any(_casa_raiz(otro, "calcula")
                        for otro in tokens[i + 1:i + 3])
                for i, token in enumerate(tokens)))
            and _hay_raiz(tokens, ("coste", "costo"))
            and "cada" in tokens
            and (secuencia_4("con", "sus")
                 or _hay_raiz(tokens,
                              ("ingredientes",
                               "componentes",
                               "receta")))
            and not _hay_raiz(tokens, ("margen",
                                       "precio",
                                       "divide",
                                       "dividiendo"))):
        conceptos.add("coste_receta")
        conceptos.difference_update(
            {"calculo_fila", "ratio",
             "division_unidad"})

    # Extraer patrones: sacar o extraer de cada
    # descripcion libre, texto o notas el codigo, la
    # referencia, la matricula o el telefono que lleve
    # es extraer patrones, no sacar parte de la fecha.
    # Sacar la hora o el dia de cada registro sigue en
    # parte de la fecha.
    if (afirmado_26(("sacar", "saca", "extraer",
                     "extrae"))
            and _hay_raiz(tokens, ("descripcion",
                                   "texto", "notas",
                                   "nota",
                                   "comentarios"))
            and _hay_raiz(tokens, ("codigo",
                                   "referencia",
                                   "matricula",
                                   "telefono",
                                   "correo", "dni"))):
        conceptos.add("extraer_patron")
        conceptos.difference_update(
            {"parte_fecha", "parte_del_texto"})

    # Rellenar sin eliminar incompletas: poner un valor
    # en los grupos o huecos vacios, sin eliminar ni
    # quitar filas incompletas, es rellenar; lo negado
    # no se propone.
    if (afirmado_26(("poner", "pon", "rellenar",
                     "rellena", "completar"))
            and _hay_raiz(tokens, ("vacios", "vacio",
                                   "huecos", "hueco",
                                   "blanco"))
            and any(
                token in ("sin", "no", "ni")
                and any(_casa_raiz(otro, raiz)
                        for otro in tokens[i + 1:i + 3]
                        for raiz in ("eliminar",
                                     "quitar",
                                     "descartar"))
                for i, token in enumerate(tokens))):
        conceptos.update({"rellenar", "rellenar_escribe"})
        conceptos.difference_update(
            {"filas_incompletas", "quitar",
             "quitar_errores"})

    # Huecos de ausencia: contar los dias, semanas o
    # meses sin reservas, pedidos o citas por hotel,
    # tienda o curso durante el mes es detectar
    # huecos, no agrupar en Trabajo ni rellenar.
    # Contar pedidos por cliente sin dias sin nada
    # sigue en agrupar clasico.
    if (afirmado_26(("contar", "cuenta", "cuantos",
                     "cuantas", "marcar", "senalar"))
            and any(
                _casa_raiz(token, raiz)
                and i + 1 < len(tokens)
                and tokens[i + 1] == "sin"
                for i, token in enumerate(tokens)
                for raiz in ("dias", "semanas",
                             "meses"))
            and _hay_raiz(tokens, ("por", "durante",
                                   "cada"))):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "agrupacion_clasica", "total_clasico",
             "por_grupo"})


    # -- Cambiar donde diga,
    # cambiar el estado de unas citas concretas, poner
    # por planta y dentro por habitacion y el camino
    # indirecto.
    def afirmado_27(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Buscar y reemplazar: cambiar donde el estado, el
    # canal o la columna diga un valor por otro en
    # todos los pedidos es buscar y reemplazar.
    # Cambiar el estado de unas citas concretas por su
    # codigo sigue en modificar valor.
    if (afirmado_27(("cambia", "cambiar",
                     "sustituye", "sustituir"))
            and _hay_raiz(tokens, ("diga", "dice",
                                   "ponga", "pone"))
            and "por" in tokens):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            {"convertir", "operar_valores"})

    # Modificar valor: cambiar el estado o el valor de
    # las citas, reparaciones, encargos o reservas
    # concretas, nombradas por su codigo, a otro valor
    # es modificar valor.
    if (afirmado_27(("cambia", "cambiar",
                     "actualiza", "actualizar",
                     "corrige", "corregir"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("citas", "cita",
                                   "reparaciones",
                                   "encargos",
                                   "reservas",
                                   "pedidos",
                                   "facturas"))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")

    # Ordenar por dos criterios: poner las reservas
    # por planta y dentro de cada planta por
    # habitacion, o por fecha y dentro por hora, es
    # ordenar anidado.
    # Agrupar por planta sin dentro de cada sigue en
    # agrupar.
    if (afirmado_27(("poner", "pon", "colocar",
                     "coloca", "ordenar", "ordena"))
            and secuencia_4("dentro", "de", "cada")
            and tokens.count("por") >= 2):
        conceptos.add("ordenar")
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo",
             "habitos"})

    # Mediacion: medir el camino o efecto indirecto,
    # si algo reduce o mejora una cosa porque primero
    # acorta, cambia o mueve otra, es mediacion.
    # Explicar una columna con otras sin camino
    # indirecto sigue en regresion.
    if (_hay_raiz(tokens, ("indirecto", "indirecta",
                           "mediacion", "mediador"))
            and afirmado_27(("medir", "mide",
                             "comprobar",
                             "comprobarlo"))
            and _hay_raiz(tokens, ("camino", "efecto",
                                   "porque",
                                   "primero",
                                   "traves"))):
        conceptos.add("mediacion")
        conceptos.difference_update(
            {"explicar", "moderacion"})


    # -- Agencia no registrada,
    # primera palabra, dias hasta la renovacion, coste
    # con su papel y categorias vacias.
    def afirmado_28(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas sin pareja: ver las reservas cuya agencia,
    # cuyo cliente o cuya ruta no esta registrada, dada
    # de alta o no existe en la otra tabla es filas sin
    # pareja.
    if (afirmado_28(("ver", "ensename", "muestra",
                     "quiero", "necesito"))
            and _hay_raiz(tokens, ("cuya", "cuyo",
                                   "cuyas",
                                   "cuyos"))
            and _hay_raiz(tokens, ("registrada",
                                   "registrado",
                                   "existe",
                                   "alta"))):
        conceptos.add("sin_pareja_llano")
        conceptos.difference_update(
            {"filtrar", "condicion"})

    # Parte del texto: crear una columna con la primera
    # o la ultima palabra de cada descripcion, nombre o
    # titulo es parte del texto, no calculadora ni
    # agrupar.
    if (afirmado_28(("crear", "crea", "sacar",
                     "saca", "extraer"))
            and _hay_raiz(tokens, ("primera", "ultima",
                                   "primer",
                                   "ultimo"))
            and _hay_raiz(tokens, ("palabra",
                                   "palabras"))):
        conceptos.add("parte_del_texto")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila",
             "agrupacion_clasica", "por_grupo"})

    # Vencimientos: calcular los dias que quedan o
    # restan hasta la renovacion, el vencimiento o la
    # caducidad de cada abono o contrato y su estado es
    # vencimientos, no calcular fechas a secas.
    # Los dias entre dos fechas de cada fila siguen en
    # la calculadora.
    if (_hay_raiz(tokens, ("dias", "dia"))
            and _hay_raiz(tokens, ("quedan", "restan",
                                   "restantes",
                                   "faltan"))
            and _hay_raiz(tokens, ("renovacion",
                                   "vencimiento",
                                   "caducidad",
                                   "vence",
                                   "vencen"))):
        conceptos.add("vencimiento")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "calculo_fila"})

    # Coste de receta o producto: el coste de cada
    # encargo con su papel y tinta, con su material o
    # con sus componentes tambien es coste, en
    # singular como en plural.
    if (afirmado_28(("calcular", "calcula"))
            and _hay_raiz(tokens, ("coste", "costo"))
            and "cada" in tokens
            and (secuencia_4("con", "su")
                 or secuencia_4("con", "sus"))
            and not _hay_raiz(tokens, ("margen",
                                       "precio",
                                       "divide",
                                       "dividiendo"))):
        conceptos.add("coste_receta")
        conceptos.difference_update(
            {"calculo_fila", "ratio",
             "division_unidad"})

    # Rellenar sin eliminar incompletas: poner un valor
    # en las categorias, columnas o celdas vacias, sin
    # eliminar filas incompletas, es rellenar; lo
    # negado no se propone.
    if (afirmado_28(("poner", "pon", "rellenar",
                     "rellena", "completar"))
            and _hay_raiz(tokens, ("vacias", "vacia",
                                   "vacios", "vacio",
                                   "huecos", "hueco",
                                   "blanco"))
            and any(
                token in ("sin", "no", "ni")
                and any(_casa_raiz(otro, raiz)
                        for otro in tokens[i + 1:i + 3]
                        for raiz in ("eliminar",
                                     "quitar",
                                     "descartar"))
                for i, token in enumerate(tokens))):
        conceptos.update({"rellenar", "rellenar_escribe"})
        conceptos.difference_update(
            {"filas_incompletas", "quitar",
             "quitar_errores"})


    # -- Convertir a numero lo
    # que viene en texto y comparar reservados con los
    # que vinieron.
    def afirmado_29(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Cambiar tipo: convertir o pasar a numero las
    # unidades, horas o importes que ahora vienen en
    # texto es cambiar el tipo, no convertir unidades.
    # Pasar de kilos a gramos o de Fahrenheit a Celsius
    # sigue en convertir unidades.
    if (afirmado_29(("convertir", "convierte",
                     "pasar", "pasa"))
            and secuencia_4("a", "numero")
            and _hay_raiz(tokens, ("texto", "cadena"))):
        conceptos.add("a_numero")
        conceptos.difference_update(
            {"convertir_unidades", "convertir"})

    # Comparar cantidades: comparar los comensales
    # reservados con los que vinieron, lo previsto con
    # lo que llego o lo reservado con lo real y senalar
    # diferencias es comparar cantidades.
    # La media que difiere entre dos grupos sigue en
    # comparar grupos.
    if (afirmado_29(("compara", "comparar",
                     "contrasta", "contrastar"))
            and "con" in tokens
            and _hay_raiz(tokens, ("reservados",
                                   "reservado",
                                   "previstos",
                                   "previsto",
                                   "esperado",
                                   "vinieron",
                                   "llegaron"))):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"comparar", "conciliar",
             "conciliar_dos", "por_grupo"})


    # -- Alumno que no esta en
    # alumnos, estado de matriculas concretas, comparar
    # a la vez varias medidas, ofertadas con ocupadas y
    # contar ventas por cada dependienta.
    def afirmado_30(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas sin pareja: ver las matriculas cuyo alumno,
    # los pedidos cuyo cliente o las reservas cuya
    # agencia no esta en la otra tabla es filas sin
    # pareja.
    if (_hay_raiz(tokens, ("cuya", "cuyo", "cuyas",
                           "cuyos"))
            and (secuencia_4("no", "esta", "en")
                 or secuencia_4("no", "estan", "en")
                 or secuencia_4("no", "aparece", "en")
                 or _hay_raiz(tokens,
                              ("registrada",
                               "registrado",
                               "existe")))):
        conceptos.add("sin_pareja_llano")
        conceptos.difference_update(
            {"filtrar", "condicion"})

    # Modificar valor: cambiar el estado de las
    # matriculas, inscripciones, citas o reservas
    # concretas por su codigo a otro valor.
    if (afirmado_30(("cambia", "cambiar",
                     "actualiza", "actualizar"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("matriculas",
                                   "inscripciones",
                                   "citas",
                                   "reservas",
                                   "pedidos",
                                   "facturas"))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")

    # MANOVA: comparar a la vez una enumeracion de
    # medidas (entregas, tiempo medio e incidencias)
    # entre rutas, tiendas o grupos es comparar varias
    # medidas a la vez.
    # Comparar a la vez una sola medida entre zonas
    # sigue en comparar grupos, y que pares difieren
    # entre si tambien: la enumeracion va entre el
    # a la vez y el entre de los grupos.
    if (afirmado_30(("compara", "comparar",
                     "contrasta", "contrastar"))
            and secuencia_4("a", "la", "vez")
            and "entre" in tokens
            and tokens.index("entre")
            - tokens.index("vez") >= 4
            and any(token in ("e", "y")
                    for token in tokens[
                        tokens.index("vez"):
                        tokens.index("entre")])
            and not secuencia_4("entre", "si")
            and not _hay_raiz(tokens, ("pares",
                                       "difieren"))):
        conceptos.add("varias_medidas_manova")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "comparar", "contra_referencia"})

    # Comparar cantidades: comparar las plazas
    # ofertadas con las ocupadas, lo ofrecido con lo
    # vendido o lo anunciado con lo entregado y senalar
    # diferencias es comparar cantidades.
    if (afirmado_30(("compara", "comparar",
                     "contrasta", "contrastar"))
            and "con" in tokens
            and _hay_raiz(tokens, ("ofertadas",
                                   "ofertado",
                                   "ocupadas",
                                   "ocupado",
                                   "ofrecido",
                                   "anunciado",
                                   "entregado"))):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"comparar", "conciliar",
             "conciliar_dos", "por_grupo"})

    # Agrupar clasico: contar el numero de ventas,
    # pedidos o citas cerradas por cada dependienta,
    # tienda o canal es agrupacion clasica de Trabajo,
    # no explicar una columna con otras.
    if (afirmado_30(("contar", "cuenta", "sumar",
                     "suma"))
            and secuencia_4("numero", "de")
            and secuencia_4("por", "cada")):
        conceptos.update(
            {"agrupacion_clasica", "cada_grupo",
             "total_clasico"})
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo"})


    # -- Ultimo digito, extraer
    # el dia de cada entrega, estado de entregas
    # concretas, tiempo entre averia y reparacion y
    # cuantas reparaciones termino cada mecanico.
    def afirmado_31(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Parte del texto: crear una columna con el ultimo
    # o el primer digito, letra o caracter de cada
    # numero, codigo o referencia es parte del texto.
    if (afirmado_31(("crear", "crea", "sacar",
                     "saca", "extraer"))
            and _hay_raiz(tokens, ("primera", "ultima",
                                   "primer",
                                   "ultimo"))
            and _hay_raiz(tokens, ("digito", "digitos",
                                   "letra", "letras",
                                   "caracter",
                                   "palabra"))):
        conceptos.add("parte_del_texto")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila",
             "ultima_fila", "agrupacion_clasica"})

    # Parte de la fecha: extraer o sacar el dia, el
    # mes, el ano o la hora de cada entrega, cita o
    # registro en una columna aparte es parte de la
    # fecha. Sacar el consumo de cada mes sigue en
    # consumo entre lecturas: la parte de la fecha va
    # pegada al verbo.
    if (any(
            _casa_raiz(token, raiz)
            and i + 2 < len(tokens)
            and tokens[i + 1] in ("el", "la")
            and tokens[i + 2] in ("dia", "mes", "ano",
                                  "hora", "semana")
            for i, token in enumerate(tokens)
            for raiz in ("extraer", "extrae",
                         "sacar", "saca"))
            and "cada" in tokens):
        conceptos.add("parte_fecha")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila",
             "dias_entre"})

    # Modificar valor: cambiar el estado de las
    # entregas, envios, repartos, citas o reservas
    # concretas por su codigo a otro valor.
    if (afirmado_31(("cambia", "cambiar",
                     "actualiza", "actualizar"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("entregas",
                                   "envios",
                                   "repartos",
                                   "citas",
                                   "reservas",
                                   "pedidos",
                                   "matriculas"))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")

    # Calcular fechas: el tiempo entre la averia y la
    # reparacion, entre el aviso y la visita o entre
    # la entrada y la salida, en dias, es calcular
    # fechas, no supervivencia.
    # Cuanto tardan en recaer contando a los que siguen
    # bien sigue en supervivencia, y en cada entrega
    # los dias entre envio y entrega siguen en la
    # calculadora fila a fila, y la media con
    # variabilidad entre dias sigue en agrupar R.
    if ((secuencia_4("tiempo", "entre")
            or secuencia_4("dias", "entre"))
            and _hay_raiz(tokens, ("dias", "horas"))
            and not _hay_raiz(tokens, ("media",
                                       "variabilidad",
                                       "promedio"))
            and not secuencia_4("en", "cada")
            and not _hay_raiz(tokens, ("recaer",
                                       "siguen",
                                       "supervivencia"))):
        conceptos.add("dias_entre")
        conceptos.difference_update(
            {"supervivencia", "tarda_irse",
             "tiempo_hasta_suceso",
             "calculo_fila"})

    # Agrupar clasico: contar cuantas reparaciones,
    # entregas o citas termino, hizo o atendio cada
    # mecanico, dependiente o tecnico es agrupacion
    # clasica de Trabajo. Con el porcentaje que
    # representa cada grupo, el peso de cada via y
    # cuantas veces sale cada valor siguen en
    # frecuencias: aqui cada persona termino o
    # atendio una cantidad.
    if (afirmado_31(("contar", "cuenta"))
            and _hay_raiz(tokens, ("cuantas",
                                   "cuantos"))
            and "cada" in tokens
            and _hay_raiz(tokens, ("termino",
                                   "atendio",
                                   "hizo", "cerro",
                                   "entrego",
                                   "repartio",
                                   "vendio",
                                   "completo"))
            and not _hay_raiz(tokens, ("porcentaje",
                                       "proporcion",
                                       "peso",
                                       "veces"))):
        conceptos.update(
            {"agrupacion_clasica", "cada_grupo",
             "total_clasico"})
        conceptos.difference_update(
            {"explicar", "palabras_texto",
             "veces_peso"})


    # -- Letras iniciales,
    # albaran mas reciente de cada proveedor, unica
    # celda, metaanalisis por oficina, reservadas con
    # dormidas y dias hasta la revision.
    def afirmado_32(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Parte del texto: crear una columna con las dos
    # letras iniciales, las primeras letras o el
    # prefijo de cada provincia, nombre o codigo es
    # parte del texto, no calculadora.
    if (afirmado_32(("crear", "crea", "sacar",
                     "saca", "extraer"))
            and _hay_raiz(tokens, ("iniciales",
                                   "prefijo",
                                   "sufijo"))
            and _hay_raiz(tokens, ("letras", "letra",
                                   "digitos"))):
        conceptos.add("parte_del_texto")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila"})

    # Ultima fila de cada grupo: conservar o quedarse
    # de cada proveedor, cliente o articulo con su
    # albaran, pedido o ficha mas reciente es la ultima
    # fila de cada grupo, no agrupar. Quedarse con los
    # ultimos digitos sigue en parte del texto y el
    # ultimo estado al agrupar sigue en agrupar.
    if (afirmado_32(("conservar", "conserva",
                     "quedarme", "quedarse",
                     "quedate"))
            and "cada" in tokens
            and _hay_raiz(tokens, ("reciente",))
            and not _hay_raiz(tokens, ("digitos",
                                       "estado"))):
        conceptos.update(
            {"ultima_fila", "ultima_ficha"})
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo",
             "cada_grupo", "agrupar"})

    # Modificar un unico valor: corregir esta unica
    # celda, solo esta celda o una sola celda con su
    # fila es corregir la celda. Cambiar por su codigo
    # estable, no por la celda que veo, sigue en
    # modificar valor por clave: estable no es esta.
    if (afirmado_32(("corregir", "corrige",
                     "cambiar", "cambia",
                     "arreglar"))
            and (secuencia_4("unica", "celda")
                 or secuencia_4("esta", "celda")
                 or secuencia_4("solo", "esta",
                                "celda")
                 or secuencia_4("una", "sola",
                                "celda"))):
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            {"operar_valores", "convertir"})

    # Metaanalisis: hacer el metaanalisis de los
    # resultados por oficina, tienda o delegacion es
    # metaanalisis aunque hable de cada delegacion, no
    # agrupar en Trabajo.
    if (_hay_raiz(tokens, ("metaanalisis",))
            and afirmado_32(("hacer", "haz",
                             "calcular",
                             "combinar"))):
        conceptos.add("estudios_varios")
        conceptos.difference_update(
            {"agrupacion_clasica", "por_grupo",
             "cada_grupo", "total_clasico"})

    # Comparar cantidades: comparar las noches
    # reservadas con las dormidas, lo vendido con lo
    # entregado o lo pedido con lo recibido y senalar
    # diferencias es comparar cantidades.
    if (afirmado_32(("compara", "comparar",
                     "contrasta", "contrastar"))
            and "con" in tokens
            and _hay_raiz(tokens, ("dormidas",
                                   "dormido",
                                   "recibido",
                                   "recibidas"))):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            {"comparar", "conciliar",
             "conciliar_dos", "por_grupo"})

    # Vencimientos: los dias que quedan hasta la
    # revision, la inspeccion o la ITV de cada
    # vehiculo, contrato o abono y su estado es
    # vencimientos.
    if (_hay_raiz(tokens, ("dias", "dia"))
            and _hay_raiz(tokens, ("quedan", "restan",
                                   "restantes",
                                   "faltan"))
            and _hay_raiz(tokens, ("revision",
                                   "inspeccion",
                                   "itv",
                                   "renovacion",
                                   "vencimiento"))):
        conceptos.add("vencimiento")
        conceptos.difference_update(
            {"dias_entre", "fechas_operacion",
             "calculo_fila"})


    # -- Direccion que no
    # consta en direcciones y estado de abonos
    # concretos.
    def afirmado_33(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas sin pareja: ver las entregas cuya direccion,
    # los pedidos cuyo cliente o las reservas cuya
    # agencia no consta, no figura o no esta en la otra
    # tabla es filas sin pareja.
    if (_hay_raiz(tokens, ("cuya", "cuyo", "cuyas",
                           "cuyos"))
            and (secuencia_4("no", "consta", "en")
                 or secuencia_4("no", "figura", "en")
                 or secuencia_4("no", "esta", "en")
                 or secuencia_4("no", "aparece",
                                "en"))):
        conceptos.add("sin_pareja_llano")
        conceptos.difference_update(
            {"filtrar", "condicion"})

    # Modificar valor: cambiar el estado de los abonos,
    # contratos, citas o reservas concretas por su
    # codigo a otro valor.
    if (afirmado_33(("cambia", "cambiar",
                     "actualiza", "actualizar"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("abonos",
                                   "contratos",
                                   "citas",
                                   "reservas",
                                   "pedidos",
                                   "entregas",
                                   "matriculas"))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")


    # -- Cada turno a su propia
    # columna, estado de ventas concretas, comparar
    # teniendo en cuenta la experiencia y existencias
    # inicial mas entradas menos usadas.
    def afirmado_34(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"afirmado_34"}
        }
    )
