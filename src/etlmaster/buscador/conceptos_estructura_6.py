"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _hay_raiz

__all__ = ["aplicar_estructura_6"]


def aplicar_estructura_6(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_3 = contexto.get("afirmado_3")
    cerca_12 = contexto.get("cerca_12")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_8 = contexto.get("calculadora_8")
    posiciones_3 = contexto.get("posiciones_3")
    negado_6 = contexto.get("negado_6")
    cerca_9 = contexto.get("cerca_9")
    tras_por = contexto.get("tras_por")
    # Solo con unas columnas y nombres claros:
    # quedarse, dejar, conservar o mantener solo o
    # unicamente con unas columnas o campos
    # nombrados por su nombre y ponerles, darles o
    # cambiarles nombres claros, cortos o nuevos, o
    # renombrarlas, es seleccionar y renombrar
    # columnas; quedarse solo con las filas o los
    # envios que cumplen una condicion afirmado
    # sigue en filtrar, eliminar una columna en
    # eliminar columna y renombrar las columnas en
    # seleccionar y renombrar.
    queda_1 = afirmado_3(
        ("qued", "dej", "conserv", "manten",
         "guard"), 3)
    solo_5 = afirmado_3(
        ("solo", "solamente", "unicamente"), 4)
    nombres_2 = afirmado_3(
        ("nombre", "nombres"), 4)
    pone_nombre_1 = afirmado_3(
        ("pon", "poner", "ponle", "ponles", "da",
         "dar", "dales", "cambiales",
         "cambiarles", "cambia", "cambiar",
         "llama", "llamar"), 3)
    renombra_1 = afirmado_3(("renombr",), 3)
    elige_renombra_1 = (
        queda_1 and solo_5
        and cerca_12(queda_1, solo_5, 3)
        and ((nombres_2 and pone_nombre_1
              and cerca_12(pone_nombre_1, nombres_2, 4)
              and any(i < j for i in queda_1
                      for j in nombres_2))
             or (renombra_1
                 and any(i < j for i in queda_1
                         for j in renombra_1))))
    if elige_renombra_1:
        conceptos.add("elegir_columnas")
        conceptos.add("renombrar_columna")
        conceptos.difference_update(
            agrupar_8 | calculadora_8 | {
                "filtrar", "filtro_fuerte",
                "filtro_quedarse", "quedarse", "solo",
                "umbral", "eliminar_columna",
                "unir_textos", "partir_texto",
                "dimension", "parte_fecha",
                "vencimiento", "ratio_nombre",
                "nombre", "primero_ultimo_grupo"})
    elif (queda_1 and solo_5
            and not renombra_1
            and not (nombres_2 and pone_nombre_1)
            and ([i for i in posiciones_3(
                    ("pon", "poner", "ponle", "ponles",
                     "da", "dar", "dales", "cambiales",
                     "cambiarles", "cambia", "cambiar",
                     "llama", "llamar", "renombr"))
                  if negado_6(i, 2)
                  and cerca_12(
                      [i],
                      posiciones_3(
                          ("nombre", "nombres",
                           "columna", "columnas")), 4)]
                 or [j for j in posiciones_3(
                     ("nombre", "nombres"))
                     if negado_6(j, 2)])):
        # El poner nombres a las columnas negado no
        # enciende seleccionar y renombrar:
        # quedarse solo con las filas que cumplen
        # una condicion afirmado manda en filtrar.
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna"})

    # Evolucion de cada uno mes a mes con recibos:
    # mostrar, ensenar, reconstruir o ver la
    # evolucion, el historico, el historial o la
    # trayectoria de una medida de cada entidad,
    # sea local, socio, cliente, trabajador, tienda
    # o producto, mes a mes, ano a ano, periodo a
    # periodo o cada mes, a partir de o con los
    # recibos, nominas, facturas o registros, es el
    # historico de cambios; prever lo del proximo
    # mes afirmado sigue en prever una serie, el
    # total de cada uno en cada mes en agrupar de
    # Trabajo y resumir una columna en resumir una
    # columna.
    evol_1 = afirmado_3(
        ("evolucion", "historico", "historial",
         "trayectoria"), 4)
    cada_4 = afirmado_3(("cada",), 3)
    ritmo_1 = (
        cerca_9(("mes",), ("mes",), 2)
        or cerca_9(("ano",), ("ano",), 2)
        or cerca_9(("periodo",), ("periodo",), 2)
        or cerca_9(("semana",), ("semana",), 2)
        or cerca_9(("cada", "por"),
                   ("mes", "ano", "periodo", "semana"),
                   2)
        or cerca_9(("largo",),
                   ("mes", "meses", "ano", "anos",
                    "tiempo"), 4))
    fuente_4 = posiciones_3(
        ("recibo", "nomina", "factura", "registro",
         "documento"))
    if (evol_1 and cada_4
            and (ritmo_1 or fuente_4)
            and cerca_12(evol_1, cada_4, 10)):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            agrupar_8 | calculadora_8 | {
                "tendencia", "prever", "futuro",
                "futuro_temporal", "esperar_futuro",
                "racha_agota", "futuro_estacional",
                "resumir_columna", "valor_central",
                "dispersion", "dispersion_llano",
                "partir_texto", "dimension",
                "muestra", "ultima_fila",
                "ultima_ficha", "filas_a_columnas",
                "columnas_a_filas", "total_clasico",
                "resumir", "texto", "columna"})
    elif (posiciones_3(
            ("evolucion", "historico", "historial",
             "trayectoria"))
            and not evol_1
            and ("prever" in conceptos
                 or "futuro_temporal" in conceptos)):
        # La evolucion mes a mes negada no enciende
        # el historico: prever lo del proximo mes
        # afirmado manda en prever una serie.
        conceptos.difference_update(
            {"historico_cambios"})

    # Que producir y que adquirir para los encargos:
    # que toca, hay que, debemos o conviene
    # producir, fabricar o elaborar y que toca
    # adquirir, comprar o pedir, para atender,
    # cubrir o cumplir los encargos, pedidos, la
    # demanda o las necesidades del proximo mes,
    # periodo o semana, es necesidades de
    # fabricacion y compra; prever la demanda del
    # proximo mes afirmado sigue en prever una
    # serie, cuanto cuesta hacer cada cosa sumando
    # sus piezas en coste de receta y el total de
    # cada mes en agrupar de Trabajo.
    producir_1 = afirmado_3(
        ("produc", "fabric", "elabor"), 4)
    adquirir_1 = afirmado_3(
        ("adquir", "compra", "pedir", "pidiendo",
         "encargar"), 4)
    encargos_1 = afirmado_3(
        ("encargo", "pedido", "demanda",
         "necesidad"), 5)
    toca_1 = (
        afirmado_3(
            ("toca", "debemos", "deberia",
             "conviene", "necesitamos"), 4)
        or cerca_9(("hay", "habra"), ("que",), 2))
    para_1 = cerca_9(
        ("para",),
        ("atender", "cubrir", "cumplir",
         "satisfacer", "servir"), 2)
    if (producir_1 and adquirir_1 and encargos_1
            and (toca_1 or para_1)):
        conceptos.add("necesidades")
        conceptos.add("necesidades_compra")
        conceptos.difference_update(
            agrupar_8 | calculadora_8 | {
                "prever", "futuro", "futuro_temporal",
                "esperar_futuro", "tendencia",
                "racha_agota", "futuro_estacional",
                "coste_receta", "dimension"})
    elif (posiciones_3(("produc", "fabric",
                        "elabor"))
            and not producir_1
            and ("prever" in conceptos
                 or "futuro_temporal" in conceptos)):
        # El que producir y adquirir negado no
        # enciende necesidades: prever la demanda
        # del proximo mes afirmado manda en prever
        # una serie.
        conceptos.difference_update(
            {"necesidades", "necesidades_compra"})

    # -- la estructura manda sobre la
    # palabra suelta y la negacion se reaplica al
    # final sobre el sintagma entero negado, en los
    # dos bancos y en ambos ordenes (nombres que se
    # parecen con una letra distinta que podrian ser
    # la misma empresa en buscar parecidos y no en
    # ANOVA, como ha cambiado lo de cada uno mes a
    # mes segun las facturas en el historico de
    # cambios y no en agrupar, los items del
    # cuestionario que miden de forma fiable en
    # medir la fiabilidad de una escala y no en
    # comprobar datos, equivaler dentro de un margen
    # estrecho en equivalencia y no en A/B, y en
    # negaciones del banco R lo afirmado manda:
    # prever sin acumulado ni media movil, al subir
    # bajan sin regresion, grafico sin texto con
    # cifras y resumir la columna con media y
    # dispersion sin contar valores).
    # --
    calculadora_9 = calculadora_8

    # Alcance de la negacion sobre el sintagma
    # entero: cada marcador cubre lo siguiente hasta
    # que empieza lo afirmado en contraste (su verbo
    # corta el alcance, salvo el primer token tras el
    # marcador, que es el infinitivo negado).
    # Lo afirmado en contraste empieza con su verbo
    # en imperativo (preve, mide, haz, resume,
    # reconstruye, propon) o en infinitivo tras la
    # coma (sin mostrar la evolucion, prever las
    # ventas); el infinitivo pegado a quiero o a sin
    # es el negado (no quiero resumir, sin calcular)
    # y no corta el alcance.
    imperativos_1 = (
        "preve", "pronostica", "mide", "haz",
        "resume", "muestra", "ensena", "compara",
        "calcula", "cuenta", "dibuja", "escribe",
        "redacta", "explica", "comprueba",
        "verifica", "busca", "agrupa", "segmenta",
        "filtra", "ordena", "pon", "deja", "crea",
        "dame", "dime", "quiero", "busco",
        "necesito", "prefiero", "sino", "pero",
        "reconstruye", "propon", "sugiere",
        "revisa", "mira", "observa", "detecta",
        "encuentra", "localiza", "identifica",
        "senala", "lista", "separa", "une", "junta",
        "apila", "quita", "elimina", "borra",
        "retira", "descarta", "limpia", "convierte",
        "transforma", "suma", "resta", "multiplica",
        "divide", "redondea", "numera", "renombra",
        "selecciona", "elige", "escoge", "trae",
        "lleva", "pasa", "cambia", "sustituye",
        "reemplaza", "rellena", "completa", "genera",
        "construye", "estima", "ajusta", "contrasta",
        "cruza", "reparte", "clasifica", "predice",
        "anticipa", "valida", "indica", "dibuja")
    infinitivos_1 = (
        "prever", "pronosticar", "medir", "resumir",
        "mostrar", "comparar", "calcular", "contar",
        "dibujar", "escribir", "redactar", "explicar",
        "comprobar", "verificar", "buscar", "agrupar",
        "segmentar", "filtrar", "ordenar", "poner",
        "dejar", "crear", "reconstruir", "proponer",
        "sugerir", "revisar", "mirar", "detectar",
        "separar", "unir", "juntar", "apilar",
        "quitar", "eliminar", "borrar", "limpiar",
        "convertir", "sumar", "dividir", "renombrar",
        "seleccionar", "elegir", "traer", "pasar",
        "cambiar", "reemplazar", "rellenar",
        "generar", "estimar", "contrastar",
        "clasificar", "validar")
    negadas_2 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        for j in range(i + 1,
                       min(len(tokens), i + 15)):
            if j > i + 1 and any(
                    tokens[j] == verbo
                    or (tokens[j].startswith(verbo)
                        and tokens[j][len(verbo):] in (
                            "me", "lo", "la", "los",
                            "las", "le", "les", "nos"))
                    for verbo in imperativos_1):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_1 and tokens[j - 1]\
                    not in ("quiero", "busco",
                            "necesito", "prefiero",
                            "sin", "no", "ni", "de",
                            "a", "para", "que", "si",
                            "toca", "hay"):
                break
            negadas_2.add(j)

    def afirmado_4(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_2]

    def negado_todo_1(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            i in negadas_2 for i in posiciones)

    def cerca_13(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    # Nombres que se parecen con una letra distinta:
    # una entidad de texto (nombre, razon social,
    # empresa, proveedor, cliente, persona) que se
    # parece a otra, con una letra distinta o que
    # podria ser la misma empresa, es buscar
    # parecidos; comparar mas de dos grupos afirmado
    # sigue en ANOVA, las fichas identicas dejando
    # una copia en quitar repetidos y agrupar
    # clientes parecidos por habitos en segmentar.
    entidad_3 = afirmado_4(
        ("nombre", "razon", "empresa", "proveedor",
         "cliente", "persona", "sociedad",
         "denominacion"))
    parece_1 = afirmado_4(
        ("parec", "casi"))
    senal_parecido_1 = (
        cerca_9(("letra", "letras"),
                ("distinta", "distintas", "diferente",
                 "diferentes", "cambiada", "cambiadas",
                 "mas", "menos"), 3)
        or cerca_9(("misma", "mismo"),
                   ("empresa", "persona", "cliente",
                    "proveedor", "sociedad", "razon"), 3)
        or cerca_9(("diferencia", "diferencias"),
                   ("pequena", "minima", "letra"), 3))
    if (entidad_3 and parece_1 and senal_parecido_1
            and cerca_13(entidad_3, parece_1, 8)
            and afirmado_4(("parec",))):
        conceptos.add("parecidos_entre_listas")
        conceptos.add("parecido")
        conceptos.add("casi_igual")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "anova", "mas_de_dos_grupos",
                "diferencia", "dimension", "segmentar",
                "segmentar_variante", "parecido_entre",
                "repetidas_fila", "duplicado",
                "repetidos_deja_uno", "repetido",
                "quitar", "mismo", "cada"})

    # Como ha cambiado lo de cada uno mes a mes: el
    # cambio ya ocurrido (ha cambiado, ha variado,
    # ha ido cambiando) de cada entidad, sea la que
    # sea, con ritmo periodo a periodo o fuente
    # documental (facturas, recibos, nominas), es el
    # historico de cambios; prever lo que viene
    # afirmado sigue en prever una serie y el total
    # de cada uno en cada mes en agrupar de Trabajo.
    cambio_4 = afirmado_4(
        ("cambiado", "cambiando", "variado",
         "variando", "evolucionado",
         "evolucionando"))
    cada_5 = afirmado_4(("cada",))
    ritmo_2 = (
        cerca_9(("mes",), ("mes",), 2)
        or cerca_9(("ano",), ("ano",), 2)
        or cerca_9(("semana",), ("semana",), 2)
        or cerca_9(("trimestre",), ("trimestre",), 2)
        or cerca_9(("periodo",), ("periodo",), 2)
        or cerca_9(("cada", "por"),
                   ("mes", "ano", "semana",
                    "trimestre", "periodo"), 2))
    fuente_5 = afirmado_4(
        ("factura", "recibo", "nomina", "registro",
         "documento"))
    if (cambio_4 and cada_5
            and (ritmo_2 or fuente_5)
            and cerca_13(cambio_4, cada_5, 10)):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "tendencia", "prever", "futuro",
                "futuro_temporal", "esperar_futuro",
                "racha_agota", "futuro_estacional",
                "resumir_columna", "valor_central",
                "dispersion", "dispersion_llano",
                "convertir", "dimension", "muestra",
                "segun", "segun_sin_grupo",
                "ultima_fila", "ultima_ficha",
                "filas_a_columnas",
                "columnas_a_filas", "total_clasico",
                "resumir", "texto", "columna"})

    # Items que miden de forma fiable: un
    # instrumento (items, preguntas, escala,
    # cuestionario) con su fiabilidad o consistencia
    # afirmada cerca es medir la fiabilidad de una
    # escala; comprobar el formato de los datos
    # afirmado sigue en comprobar datos y la
    # fiabilidad entre jueces sin instrumento en
    # acuerdo de jueces.
    instrumento_3 = afirmado_4(
        ("item", "pregunta", "escala",
         "cuestionario"))
    fiabilidad_1 = afirmado_4(
        ("fiable", "fiabilidad", "consistencia",
         "consistente", "cronbach", "alfa"))
    mide_bien_1 = cerca_9(
        ("miden", "mide", "midiendo"),
        ("bien", "mismo", "misma"), 4)
    if (instrumento_3
            and (fiabilidad_1 or mide_bien_1)
            and (not fiabilidad_1 or cerca_13(
                instrumento_3, fiabilidad_1, 10))):
        conceptos.add("escala_mide")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "comprobar_formato", "comprobar",
                "calidad_regla", "calidad_aviso",
                "ratio_nombre", "dimension"})

    # Equivaler dentro de un margen: la equivalencia
    # afirmada con su margen o tolerancia cerca, o
    # cerca de grupo, version o tratamiento, es
    # comprobar equivalencia; comparar la conversion
    # de la version nueva y la antigua afirmado
    # sigue en A/B y valores equivalentes en otra
    # moneda en convertir unidades.
    equivalencia_1 = afirmado_4(("equival",))
    margen_1 = afirmado_4(
        ("margen", "tolerancia", "estrecho",
         "estrecha", "admisible"))
    grupo_8 = afirmado_4(
        ("grupo", "version", "tratamiento"))
    if (equivalencia_1
            and ((margen_1 and cerca_13(
                      equivalencia_1, margen_1, 8))
                 or (grupo_8 and cerca_13(
                      equivalencia_1, grupo_8, 8)))):
        conceptos.add("equivalencia_tost")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "senal_ab", "ab_resultado", "version",
                "conversion", "mejor_que",
                "superlativo", "comparar",
                "diferencia", "dos_grupos_distinto",
                "nueva", "ratio_nombre", "dimension",
                "comprobar"})

    # Resumir una columna con media y dispersion:
    # resumir afirmado una columna con media,
    # mediana, dispersion o desviacion afirmadas,
    # sin por grupo afirmado y sin contar veces
    # afirmado, es resumir una columna; la media
    # por tienda sigue en agrupar con calculo y
    # contar cuantas veces sale cada valor afirmado
    # en contar valores y proporciones.
    resume_1 = afirmado_4(("resum",))
    columna_9 = afirmado_4(("columna", "campo"))
    medida_7 = afirmado_4(
        ("media", "mediana", "dispersion",
         "desviacion", "promedio"))
    por_grupo_3 = any(
        i + 1 < len(tokens)
        and _hay_raiz(tokens[i + 1:i + 3], tras_por)
        for i in afirmado_4(("por",)))
    if (resume_1 and columna_9 and medida_7
            and not por_grupo_3
            and not afirmado_4(("veces",))):
        conceptos.add("resumir_columna")
        conceptos.add("dispersion")
        conceptos.add("valor_central")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "veces_cada", "veces_peso",
                "cada_categoria", "proporcion_suelta",
                "cien_proporcion", "peso_total",
                "calculo_grupo", "categoria",
                "veces", "aparece", "peso"})

    # Al subir una cosa bajan otra: la estructura
    # afirmada subir/bajar es medir la relacion
    # entre dos columnas; explicar con una regresion
    # afirmada sigue en regresion.
    sube_1 = afirmado_4(("subir", "sube", "suben",
                         "subiendo", "aumenta",
                         "aumentan"))
    baja_1 = afirmado_4(("bajar", "baja", "bajan",
                         "bajando", "disminuye",
                         "disminuyen"))
    if (sube_1 and baja_1
            and cerca_13(sube_1, baja_1, 8)
            and not afirmado_4(("regresion",))):
        conceptos.add("relacion")
        conceptos.add("sube_baja")
        conceptos.difference_update(
            agrupar_8 | calculadora_9 | {
                "total_clasico", "dimension"})

    # La negacion reaplicada al final: la familia
    # cuyas menciones estan todas bajo el alcance
    # de la negacion apaga solo sus conceptos, en
    # ambos ordenes, aunque un bloque anterior la
    # haya encendido por vocabulario; si alguna
    # mencion esta afirmada, lo afirmado manda y no
    # se apaga nada.
    acumulado_1 = posiciones_3(
        ("acumulado", "acumulada")) + [
            i for i in posiciones_3(("media",))
            if any(abs(i - j) <= 2 for j in
                   posiciones_3(("movil",)))]
    if acumulado_1 and all(
            i in negadas_2 for i in acumulado_1):
        conceptos.difference_update(
            {"acumulado", "media_movil",
             "suma_corrida"})
    if negado_todo_1(("preve", "pronostic")):
        conceptos.difference_update(
            {"prever", "futuro", "futuro_temporal",
             "esperar_futuro", "tendencia",
             "futuro_estacional", "racha_agota"})
    if (negado_todo_1(("regresion",))
            or negado_todo_1(("explicar", "explica"))):
        conceptos.difference_update({"explicar"})
    if (negado_todo_1(("subir", "sube", "suben"))
            or negado_todo_1(("bajar", "baja",
                              "bajan"))):
        conceptos.difference_update({"sube_baja"})
    if (negado_todo_1(("texto",))
            and negado_todo_1(("cifra",))):
        conceptos.difference_update(
            {"texto_con_cifras", "redactar",
             "cifras", "texto"})
    if negado_todo_1(("grafico", "graficos",
                      "barras")):
        conceptos.difference_update(
            {"grafico", "grafico_forma"})
    if (negado_todo_1(("contar", "cuenta"))
            and (negado_todo_1(("veces",))
                 or negado_todo_1(("valor",
                                   "valores")))):
        conceptos.difference_update(
            {"veces_cada", "veces_peso",
             "cada_categoria", "proporcion_suelta",
             "cien_proporcion"})
    if negado_todo_1(("resum",)):
        conceptos.difference_update(
            {"resumir_columna", "dispersion",
             "valor_central", "dispersion_llano"})
    if negado_todo_1(("parec",)):
        conceptos.difference_update(
            {"parecidos_entre_listas", "parecido",
             "casi_igual"})
    if negado_todo_1(
            ("cambiado", "cambiando", "variado",
             "variando", "evolucion", "historico",
             "historial", "trayectoria")):
        conceptos.difference_update(
            {"historico_cambios"})
    if negado_todo_1(
            ("fiable", "fiabilidad",
             "consistencia", "consistente")):
        conceptos.difference_update({"escala_mide"})
    if negado_todo_1(("equival",)):
        conceptos.difference_update(
            {"equivalencia_tost"})

    # -- la estructura manda sobre la
    # palabra suelta (nombrar la calculadora o su
    # formula es la calculadora de Trabajo sea cual
    # sea el verbo que acompana, modificar el valor
    # de una columna existente sin nombrar la
    # herramienta es modificar valor, corregir solo
    # un dato concreto es cambiar valores y no
    # Benford por la palabra digito, juntar la tabla
    # de una cosa con la de otra por su clave es
    # unir tablas y no unir columnas, partir la
    # columna en partes nombradas es dividir una
    # columna, la curva ROC nombrada o la puntuacion
    # que acierta distinguiendo dos clases es curva
    # ROC y no filtrar por los que se quedan, y la
    # regresion afirmada manda sobre el a partir de
    # que enciende dividir columna). --
    calculadora_10 = calculadora_9

    # Alcance de la negacion sobre el sintagma
    # entero, como antes, con los
    # imperativos de estas familias anadidos para
    # que lo afirmado en contraste corte el alcance
    # en ambos ordenes (sin usar la calculadora,
    # modifica el valor; sin modificar el valor,
    # usa la calculadora).
    imperativos_2 = imperativos_1 + (
        "modifica", "corrige", "arregla", "aplica",
        "parte", "actualiza", "rectifica", "quedate",
        "usa", "utiliza")
    infinitivos_2 = infinitivos_1 + (
        "modificar", "corregir", "aplicar", "partir",
        "arreglar", "actualizar", "rectificar",
        "usar", "utilizar")
    negadas_3 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        if token == "no" and i > 0 and\
                tokens[i - 1] == "que" and not (
                    i + 1 < len(tokens)
                    and tokens[i + 1] in (
                        imperativos_2 + infinitivos_2
                        + ("se", "hay", "toca", "me",
                           "lo", "la", "los", "las",
                           "le", "les", "nos", "de",
                           "a", "para"))):
            # Los que no, curva ROC: el no es de la
            # clase elidida, no niega la tarea que
            # viene despues.
            continue
        for j in range(i + 1,
                       min(len(tokens), i + 15)):
            if j > i + 1 and any(
                    tokens[j] == verbo
                    or (tokens[j].startswith(verbo)
                        and tokens[j][len(verbo):] in (
                            "me", "lo", "la", "los",
                            "las", "le", "les", "nos"))
                    for verbo in imperativos_2):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_2 and tokens[j - 1]\
                    not in ("quiero", "busco",
                            "necesito", "prefiero",
                            "sin", "no", "ni", "de",
                            "a", "para", "que", "si",
                            "toca", "hay"):
                break
            negadas_3.add(j)

    def afirmado_5(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_3]

    def cerca_14(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    # Herramienta nombrada: la calculadora afirmada,
    # o una formula afirmada con verbo de calculo por
    # fila y sin regresion ni modelo afirmados, es la
    # calculadora de Trabajo sea cual sea el verbo
    # que acompana (calcula, aplica, resta, suma,
    # convierte); agrupar por grupo afirmado sin
    # nombrar la herramienta sigue en agrupar y
    # modificar el valor sin nombrarla en modificar
    # valor.
    herramienta_1 = afirmado_5(("calculadora",))
    formula_1 = afirmado_5(("formula",))
    verbo_calculo_1 = afirmado_5(
        ("calcula", "calcular", "calculando", "crea",
         "crear", "suma", "sumar", "resta", "restar",
         "multiplica", "multiplicar", "divide",
         "dividir", "aplica", "aplicar", "obtener",
         "saca", "sacar"))
    if herramienta_1 or (
            formula_1 and verbo_calculo_1
            and not afirmado_5(
                ("regresion", "modelo", "estadistic"))):
        conceptos.add("calculo_fila")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            agrupar_8 | {
                "segun", "segun_grupo",
                "segun_sin_grupo", "dimension",
                "operar_valores", "corregir_celda",
                "calculo_grupo", "parte_cien",
                "valor_central_grupo",
                "columna_condicion", "coste_receta",
                "redondear", "numerar_filas",
                "convertir_unidades", "convertir",
                "conversion", "unir_textos",
                "partir_texto", "valor_fijo",
                "traer_dato", "falta_cobrar",
                "esperado_real", "arqueo", "calculo",
                "proporcion"})

    # Regresion afirmada: la regresion afirmada, o
    # explicar una cosa a partir de otras sin cambio
    # ya ocurrido afirmado, es explicar con
    # regresion; el a partir de no parte ninguna
    # columna y la relacion negada no se nombra.
    # Medir la relacion sin regresion afirmada sigue
    # en medir la relacion y dividir una columna sin
    # regresion en dividir una columna.
    regresion_1 = afirmado_5(("regresion",))
    explica_3 = afirmado_5(
        ("explica", "explicar", "explicando"))
    a_partir_1 = [
        i for i in range(len(tokens) - 2)
        if tokens[i] == "a"
        and tokens[i + 1] == "partir"
        and tokens[i + 2] == "de"
        and i + 1 not in negadas_3]
    cambio_ocurrido_1 = afirmado_5(
        ("cambiado", "cambiando", "variado",
         "variando", "evolucionado"))
    if regresion_1 or (
            explica_3 and a_partir_1
            and cerca_14(explica_3, a_partir_1, 10)
            and not cambio_ocurrido_1):
        conceptos.add("explicar")
        conceptos.difference_update(
            calculadora_10 | {
                "partir_texto", "dividir", "columna",
                "relacion", "sube_baja", "mas_mas",
                "cambio_cantidad",
                "covaria_mismo_sentido"})

    # Curva ROC: la curva ROC nombrada afirmada, o
    # una puntuacion que acierta distinguiendo dos
    # clases, es medir el acierto de una puntuacion;
    # quedarse solo con los que se quedan sin
    # puntuacion que acierta sigue en filtrar y la
    # probabilidad de que algo pase en logistica.
    roc_1 = afirmado_5(("roc",))
    puntuacion_1 = afirmado_5(
        ("puntuacion", "score", "marcador"))
    acierta_1 = afirmado_5(
        ("acierta", "aciertan", "acierto",
         "distingue", "distinguiendo", "discrimina",
         "discriminando", "separa", "separando"))
    if roc_1 or (
            puntuacion_1 and acierta_1
            and cerca_14(puntuacion_1, acierta_1, 6)):
        conceptos.add("curva_roc")
        conceptos.difference_update(
            agrupar_8 | calculadora_10 | {
                "filtrar", "filtro_quedarse",
                "quedarse", "solo", "umbral",
                "probabilidad", "causa_binario",
                "dimension", "ratio_nombre"})
    elif posiciones_3(("roc",)) and not roc_1:
        # La curva ROC negada no enciende su pieza:
        # filtrar o la probabilidad afirmados mandan.
        conceptos.difference_update({"curva_roc"})

    # Unir dos tablas: juntar, unir, cruzar o enlazar
    # la tabla de una cosa con la de otra, con otra
    # tabla o trayendo las columnas de ambas, por
    # una clave o sin ella, es unir dos tablas;
    # unir dos textos en una sola columna sigue en
    # unir columnas, apilar una debajo de otra en
    # apilar y juntar en una sola celda en agrupar.
    verbo_unir_1 = afirmado_5(
        ("junta", "juntar", "juntando", "une",
         "unir", "uniendo", "cruza", "cruzar",
         "enlaza", "enlazar", "conecta", "conectar"))
    tabla_4 = afirmado_5(
        ("tabla", "tablas", "listado", "listados"))
    clave_5 = afirmado_5(
        ("codigo", "clave", "referencia",
         "identificador"))
    ambas_1 = afirmado_5(
        ("ambas", "ambos", "otra", "segunda",
         "segundo"))
    con_la_de_1 = any(
        tokens[j] == "con"
        and tokens[j + 1] in ("la", "el", "los",
                              "las")
        and tokens[j + 2] in ("de", "del")
        for j in range(len(tokens) - 2)
        if tabla_4 and 0 < j - tabla_4[0] <= 8
        and j not in negadas_3)
    if (verbo_unir_1 and tabla_4
            and cerca_14(verbo_unir_1, tabla_4, 6)
            and (len(tabla_4) >= 2 or clave_5
                 or ambas_1 or con_la_de_1)
            and not afirmado_5(
                ("debajo", "apila", "apilar",
                 "encima", "detras"))):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.add("otra_tabla")
        if clave_5:
            conceptos.add("clave")
        conceptos.difference_update(
            agrupar_8 | calculadora_10 | {
                "unir_textos", "unir_columnas",
                "juntar_en_celda", "apilar",
                "traer_dato", "buscar_otra",
                "traer_otra", "columna", "parecido",
                "casi_igual", "segmentar_variante",
                "tabla_cruzada"})

    # Partir una columna en partes nombradas: el
    # verbo parte, divide o separa afirmado pegado a
    # la columna o el campo, con su en y las partes
    # que salen, es dividir una columna; una parte
    # del texto no es el verbo y quedarse con ella
    # sigue en su pieza, sacar parte de la fecha en
    # la suya y dividir un gasto entre dias en una
    # columna nueva en la calculadora.
    columna_10 = afirmado_5(("columna", "campo"))
    partir_1 = []
    for i, token in enumerate(tokens):
        if i in negadas_3 or token not in (
                "parte", "partir", "partiendo",
                "partela", "partelo", "divide",
                "dividir", "dividiendo", "dividela",
                "separa", "separar", "separando",
                "separala", "rompe", "romper"):
            continue
        if token == "parte" and i > 0 and\
                tokens[i - 1] in (
                    "una", "la", "esta", "esa", "su",
                    "otra", "cada"):
            continue
        columna_cerca_1 = [
            j for j in columna_10
            if -5 <= j - i <= 3]
        en_1 = [
            j for j in range(
                i + 1, min(len(tokens), i + 10))
            if tokens[j] == "en"
            and j not in negadas_3
            and columna_cerca_1
            and j > columna_cerca_1[0]
            and not (j + 1 < len(tokens)
                     and tokens[j + 1] == "cada")]
        if columna_cerca_1 and en_1:
            partir_1.append(i)
    if partir_1 and not afirmado_5(
            ("calculada", "calculado")):
        conceptos.add("partir_texto")
        conceptos.add("dividir")
        conceptos.add("columna")
        conceptos.difference_update(
            agrupar_8 | calculadora_10 | {
                "calculo", "parte_cien",
                "unir_textos", "unir_columnas",
                "parte_del_texto", "parte_texto",
                "juntar_en_celda"})

    # Corregir un dato concreto unico: corregir o
    # arreglar solo un dato concreto, el de esta
    # persona o el que se apunto mal con un digito
    # cambiado, es cambiar valores; los primeros
    # digitos de los importes o la ley de Benford
    # afirmados sin correccion unica siguen en
    # Benford y corregir todas las filas en su
    # pieza de limpieza o validacion.
    verbo_corrige_1 = afirmado_5(
        ("corrige", "corregir", "corrigiendo",
         "arregla", "arreglar", "rectifica",
         "rectificar", "enmienda"))
    unico_1 = afirmado_5(
        ("solo", "sola", "solamente", "unico",
         "unica", "concreta", "concreto", "esta",
         "este", "esa", "ese"))
    dato_2 = afirmado_5(
        ("numero", "movil", "telefono", "correo",
         "nombre", "direccion", "importe", "fecha",
         "digito", "dato", "celda", "valor",
         "ficha", "registro", "clienta", "cliente",
         "errata", "error"))
    mal_2 = cerca_14(
        afirmado_5(("apunte", "apuntado", "apuntada",
                    "escrito", "escrita", "digito")),
        afirmado_5(("mal", "cambiado", "cambiada",
                    "equivocado", "equivocada")),
        4)
    if (verbo_corrige_1 and dato_2
            and (unico_1 or mal_2)
            and not afirmado_5(
                ("todas", "todos", "cada"))
            and not herramienta_1):
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            agrupar_8 | calculadora_10 | {
                "benford", "digitos_manipulados",
                "operar_valores", "convertir",
                "como_texto", "texto_tipo",
                "valores_concretos_clave", "solo",
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "buscar_reemplazar"})

    # Modificar el valor de una columna existente:
    # modificar o actualizar el valor de la columna,
    # o modificar la columna con una operacion
    # aritmetica sobre cada fila, sin nombrar la
    # calculadora y sin columna nueva, es modificar
    # valor; crear una columna nueva con un calculo
    # sigue en la calculadora, cambiar el tipo o el
    # nombre de la columna en su pieza y redondear
    # afirmado en redondear.
    verbo_mod_1 = afirmado_5(
        ("modifica", "modificar", "modificando",
         "actualiza", "actualizar", "ajusta",
         "ajustar"))
    verbo_cambia_1 = afirmado_5(
        ("cambia", "cambiar", "cambiando"))
    valor_3 = afirmado_5(("valor", "valores"))
    arit_1 = afirmado_5(
        ("sumandole", "sumando", "sumarle",
         "restandole", "restando", "restarle",
         "multiplicando", "dividiendo",
         "anadiendo", "puntos", "porcentaje"))
    estructura_mod_1 = (
        (verbo_mod_1 and valor_3
         and cerca_14(verbo_mod_1, valor_3, 4)
         and (columna_10 or arit_1))
        or (verbo_mod_1 and columna_10 and arit_1
            and cerca_14(verbo_mod_1, columna_10, 4))
        or (verbo_cambia_1 and valor_3 and arit_1
            and cerca_14(verbo_cambia_1, valor_3, 4)))
    if (estructura_mod_1
            and not herramienta_1
            and not afirmado_5(("nueva", "nuevo"))
            and not afirmado_5(
                ("redondea", "redondear",
                 "redondeando"))):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            agrupar_8 | calculadora_10 | {
                "corregir_celda", "valor_fijo",
                "columna_condicion"})

    # -- la estructura manda sobre la
    # palabra suelta (subir o bajar el valor de una
    # columna existente sumandole a cada fila es
    # modificar valor y no la calculadora, corregir
    # unicamente un campo identificativo tecleado
    # con una letra cambiada es cambiar un unico
    # valor, pegar la tabla de una cosa a la de
    # otra por su numero con las columnas de las
    # dos es unir tablas y no unir columnas, la
    # curva ROC nombrada manda sobre el cancelar
    # que enciende supervivencia, cuantos hacen
    # falta en cada grupo para detectar una mejora
    # de un tamano es la potencia de R y no agrupar
    # por el en cada grupo, y sin rellenar los
    # huecos niega rellenar aunque no se diga
    # vacios, en ambos ordenes). --
    calculadora_11 = calculadora_10

    # Alcance de la negacion sobre el sintagma
    # entero, con
    # los imperativos de estas familias anadidos
    # para que lo afirmado en contraste corte el
    # alcance en ambos ordenes (sin rellenar los
    # huecos, deja una sola copia; sin pegar
    # ninguna tabla, une las columnas).
    imperativos_3 = imperativos_2 + (
        "sube", "baja", "aumenta", "reduce",
        "incrementa", "rebaja", "pega", "anade",
        "agrega", "adjunta", "incorpora", "acopla",
        "rellena", "conserva", "manten", "detecta")
    infinitivos_3 = infinitivos_2 + (
        "pegar", "anadir", "agregar", "adjuntar",
        "incorporar", "detectar", "conservar")
    negadas_4 = set()
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and\
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        if token == "no" and i > 0 and\
                tokens[i - 1] == "que" and not (
                    i + 1 < len(tokens)
                    and tokens[i + 1] in (
                        imperativos_3 + infinitivos_3
                        + ("se", "hay", "toca", "me",
                           "lo", "la", "los", "las",
                           "le", "les", "nos", "de",
                           "a", "para"))):
            # Los que no, curva ROC: el no es de la
            # clase elidida, no niega la tarea que
            # viene despues.
            continue
        for j in range(i + 1,
                       min(len(tokens), i + 15)):
            if j > i + 1 and any(
                    tokens[j] == verbo
                    or (tokens[j].startswith(verbo)
                        and tokens[j][len(verbo):] in (
                            "me", "lo", "la", "los",
                            "las", "le", "les", "nos"))
                    for verbo in imperativos_3):
                break
            if j > i + 3 and tokens[j] in\
                    infinitivos_3 and tokens[j - 1]\
                    not in ("quiero", "busco",
                            "necesito", "prefiero",
                            "sin", "no", "ni", "de",
                            "a", "para", "que", "si",
                            "toca", "hay"):
                break
            negadas_4.add(j)

    def afirmado_6(raices):
        return [i for i in posiciones_3(raices)
                if i not in negadas_4]

    def cerca_15(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    herramienta_2 = afirmado_6(("calculadora",))

    # Subir o bajar el valor de una columna
    # existente: el verbo de direccion afirmado
    # pegado al valor y a la columna, con la
    # operacion sobre cada fila o registro y sin
    # nombrar la calculadora ni crear columna
    # nueva, es modificar valor; que suban las
    # ventas al bajar el precio sin valor ni
    # columna sigue en medir la relacion y la
    # calculadora nombrada manda en la suya.
    direccion_2 = afirmado_6(
        ("sube", "subir", "subiendo", "baja",
         "bajar", "bajando", "aumenta", "aumentar",
         "reduce", "reducir", "incrementa",
         "incrementar", "rebaja", "rebajar",
         "eleva", "elevar", "disminuye",
         "disminuir"))
    valor_4 = afirmado_6(("valor", "valores"))
    columna_11 = afirmado_6(("columna", "campo"))
    arit_2 = afirmado_6(
        ("sumandole", "sumando", "sumarle",
         "restandole", "restando", "restarle",
         "multiplicando", "dividiendo",
         "anadiendo", "quitando", "puntos",
         "porcentaje", "euro", "euros"))
    cada_fila_4 = cerca_15(
        afirmado_6(("cada",)),
        afirmado_6(("fila", "registro", "linea",
                    "venta", "pedido", "articulo")),
        2)
    if (direccion_2 and valor_4 and columna_11
            and cerca_15(direccion_2, valor_4, 4)
            and cerca_15(valor_4, columna_11, 4)
            and (arit_2 or cada_fila_4)
            and not herramienta_2
            and not afirmado_6(("nueva", "nuevo"))):
        conceptos.add("operar_valores")
        conceptos.difference_update(
            agrupar_8 | calculadora_11 | {
                "corregir_celda", "valor_fijo",
                "columna_condicion", "sube", "baja",
                "sube_baja", "relacion"})

    # Corregir un dato concreto unico con campo
    # identificativo o error de tecleo: corregir o
    # arreglar unicamente un campo que identifica
    # (matricula, cuenta, codigo, referencia) o lo
    # tecleado, escrito o apuntado con una letra o
    # digito cambiado, es cambiar un unico valor;
    # corregir todas las filas no es esto y los
    # primeros digitos o Benford afirmados sin
    # correccion unica siguen en Benford.
    verbo_corrige_2 = afirmado_6(
        ("corrige", "corregir", "corrigiendo",
         "arregla", "arreglar", "rectifica",
         "rectificar", "enmienda"))
    unico_2 = afirmado_6(
        ("solo", "sola", "solamente", "unicamente",
         "unico", "unica", "concreta", "concreto"))
    campo_1 = afirmado_6(
        ("matricula", "cuenta", "codigo",
         "referencia", "identificador", "dni",
         "nif", "iban", "numero", "movil",
         "telefono", "correo", "nombre",
         "direccion", "importe", "fecha", "dato",
         "celda", "valor", "ficha", "registro",
         "errata", "error"))
    tecleo_1 = cerca_15(
        afirmado_6(("teclee", "tecleado",
                    "tecleada", "escribi", "escrito",
                    "escrita", "apunte", "apuntado",
                    "apuntada", "letra", "digito",
                    "caracter")),
        afirmado_6(("mal", "cambiado", "cambiada",
                    "equivocado", "equivocada",
                    "erroneo", "erronea")),
        4)
    if (verbo_corrige_2 and campo_1
            and (unico_2 or tecleo_1)
            and not afirmado_6(
                ("todas", "todos", "cada"))
            and not herramienta_2):
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            agrupar_8 | calculadora_11 | {
                "benford", "digitos_manipulados",
                "operar_valores", "convertir",
                "como_texto", "texto_tipo",
                "valores_concretos_clave", "solo",
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "buscar_reemplazar"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {
                "i",
                "token",
                "j",
                "calculadora_11",
                "imperativos_3",
                "infinitivos_3",
                "negadas_4",
                "afirmado_6",
                "cerca_15",
            }
        }
    )
