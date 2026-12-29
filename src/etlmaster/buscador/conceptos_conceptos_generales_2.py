"""Conceptos generales por estructura: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _LEXICO_INTENCION, _hay_raiz

__all__ = ["aplicar_conceptos_generales_2"]


def aplicar_conceptos_generales_2(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    azar_2 = contexto.get("azar_2")
    coge_1 = contexto.get("coge_1")
    afirmado_11 = contexto.get("afirmado_11")
    herramienta_7 = contexto.get("herramienta_7")
    cerca_20 = contexto.get("cerca_20")
    posiciones_3 = contexto.get("posiciones_3")
    quitar_7 = contexto.get("quitar_7")
    equivalencias_1 = contexto.get("equivalencias_1")
    exacto_6 = contexto.get("exacto_6")
    solo_negado_3 = contexto.get("solo_negado_3")
    if (azar_2 and (coge_1 or "muestra" in conceptos)
            and "muestra_auditoria" not in conceptos
            and "tamano_muestra" not in conceptos
            and not afirmado_11(
                ("auditoria", "auditar", "potencia",
                 "estadistico", "estadistica"))
            and not herramienta_7):
        conceptos.add("muestra_azar")
        conceptos.difference_update(
            {"duda", "comparar", "diferencia",
             "grupo", "numero", "numero_palabra"})

    # Operacion en cada fila: calcula en cada
    # fila, linea o registro la diferencia, resta
    # o suma entre dos magnitudes de la misma
    # fila, fechas de inicio y fin incluidas, es
    # la calculadora de Trabajo. El antes y
    # despues literal de los mismos casos sigue
    # en comparar antes y despues, y los dias
    # entre dos fechas sin cada fila en calcular
    # con fechas del banco R.
    cada_fila_6 = cerca_20(
        afirmado_11(("cada",)),
        afirmado_11(("fila", "filas", "linea",
                    "lineas", "registro",
                    "registros")), 2) or cerca_20(
        afirmado_11(("fila",)),
        afirmado_11(("fila",)), 2) and (
            tokens.count("fila") >= 2)
    operacion_9 = afirmado_11(
        ("calcula", "calcular", "diferencia",
         "resta", "restando", "restar", "suma",
         "sumando", "sumar", "multiplica",
         "divide", "dividiendo"))
    antes_despues_literal_1 = (
        "antes" in tokens and "despues" in tokens)
    if (cada_fila_6 and operacion_9
            and not antes_despues_literal_1
            and not posiciones_3(("calculadora",))
            and not herramienta_7):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"antes_despues", "cambio_mismos",
             "cambiado_desde", "diferencia",
             "dias_entre", "fechas_operacion",
             "comparar", "duda"})

    # Filas completamente sin rellenar: eliminar,
    # borrar o quitar las lineas o filas que estan
    # completamente sin rellenar, sin nada escrito
    # o en blanco es quitar filas vacias; el sin
    # rellenar es el estado de la fila, no la
    # tarea de rellenar. Las filas incompletas,
    # a las que les falta un dato, siguen en su
    # pieza.
    filas_8 = posiciones_3(
        ("fila", "filas", "linea", "lineas",
         "renglon", "renglones", "registro",
         "registros"))
    vacia_total_1 = (
        cerca_20(
            posiciones_3(
                ("completamente", "totalmente",
                 "entera", "enteras", "entero",
                 "enteros")),
            posiciones_3(
                ("rellenar", "vacia", "vacias",
                 "vacio", "vacios", "blanco",
                 "blanca")), 3)
        or cerca_20(
            posiciones_3(("sin",)),
            posiciones_3(("nada",)), 2)
        or cerca_20(
            posiciones_3(("en",)),
            posiciones_3(("blanco", "blanca")), 1))
    if (filas_8 and vacia_total_1 and quitar_7
            and "filas_incompletas" not in conceptos
            and not herramienta_7):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"rellenar", "blanco", "quitar",
             "dimension", "huecos_columna"})

    # Escribir un valor donde no hay dato: cuando
    # no haya un dato escrito, donde falte o este
    # vacio, escribe o pon un valor fijo en ese
    # hueco es rellenar vacios, sea el valor que
    # sea. La columna nueva con dos salidas segun
    # condicion sigue en columna segun condicion:
    # si se crea columna o hay dos valores con si
    # y si no, no enciende.
    ausencia_5 = (
        cerca_20(
            posiciones_3(("no", "sin")),
            posiciones_3(
                ("haya", "hay", "escrita", "escrito",
                 "consta", "conste", "figura",
                 "aparece", "dato", "datos")), 3)
        or posiciones_3(
            ("falte", "faltan", "vacia", "vacio",
             "vacias", "vacios")))
    escribe_3 = afirmado_11(
        ("escribe", "escribir", "pon", "poner"))
    columna_nueva_2 = cerca_20(
        afirmado_11(("columna", "columnas")),
        afirmado_11(("nueva", "nuevo", "crea",
                    "crear", "anade", "anadir")), 3)
    if (ausencia_5 and escribe_3
            and posiciones_3(("hueco", "huecos",
                              "vacia", "vacio",
                              "vacias", "vacios",
                              "celda", "celdas"))
            and not columna_nueva_2
            and not afirmado_11(
                ("texto", "cifras", "combinaciones",
                 "combinacion"))
            and not herramienta_7):
        conceptos.add("rellenar")
        conceptos.add("rellenar_escribe")
        conceptos.difference_update(
            {"columna_condicion", "redactar",
             "texto", "huecos_columna"})

    # Tabla completa y de fiar: saber en conjunto
    # o en general si la tabla o los datos estan
    # completos, son fiables o son de fiar es
    # comprobar calidad en Trabajo. La fiabilidad
    # de una escala sigue en su pieza y completar
    # las celdas vacias en rellenar: el completo
    # es adjetivo de la tabla, no el verbo.
    completa_2 = afirmado_11(
        ("completa", "completas", "completo",
         "completos"))
    fiable_1 = afirmado_11(
        ("fiable", "fiables", "fiar"))
    calidad_1 = afirmado_11(("calidad",)) and\
        afirmado_11(
            ("tabla", "datos", "fichero", "archivo",
             "general", "revision"))
    conjunto_2 = afirmado_11(
        ("conjunto", "general", "tabla", "datos",
         "fichero", "archivo"))
    if (((fiable_1 and conjunto_2)
            or calidad_1
            or (completa_2 and afirmado_11(
                ("conjunto", "general"))))
            and not equivalencias_1
            and not afirmado_11(
                ("copia", "copiar", "duplica",
                 "duplicar"))
            and not afirmado_11(
                ("escala", "cronbach", "celda",
                 "celdas", "hueco", "huecos"))
            and not herramienta_7):
        conceptos.add("calidad")
        conceptos.add("calidad_aviso")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "escala", "dimension"})

    # Como ha cambiado con los anos: como ha
    # cambiado, variado o evolucionado una
    # magnitud a lo largo de los anos o con el
    # paso del tiempo es reconstruir el historico
    # de cambios, tambien en participio y no solo
    # en gerundio. El grafico de la evolucion
    # sigue en dibujar un grafico y prever lo que
    # viene en prever.
    cambiado_1 = afirmado_11(
        ("cambiado", "variado", "evolucionado",
         "cambiando", "variando", "evolucionando"))
    paso_2 = cerca_20(
        posiciones_3(("paso", "largo", "curso")),
        posiciones_3(
            ("ano", "anos", "tiempo", "mes",
             "meses")), 3) or posiciones_3(
        ("historico", "historica"))
    if (cambiado_1 and paso_2
            and not afirmado_11(
                ("grafico", "graficos", "preve",
                 "prever", "pronostic", "predic",
                 "acumulado", "acumulada"))
            and not herramienta_7):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"cada_grupo", "dimension", "convertir",
             "dispersion", "dispersion_llano",
             "tendencia", "racha_agota", "atipico",
             "cambio_mismos", "antes_despues"})

    # -- conceptos generales,
    # sin frases memorizadas. --

    # Categorias por niveles y ramas con totales:
    # organizar las categorias, familias o nodos
    # por nivel, de mayor a menor o no, con los
    # totales o la suma de cada rama es calcular
    # niveles y totales de una jerarquia en el
    # banco R, aunque no se nombre el arbol. El
    # total clasico por categoria sin rama ni
    # nivel sigue en Agrupar de Trabajo, ordenar
    # de mayor a menor sin totales de rama en
    # Ordenar y el arbol que predice con reglas
    # en su pieza.
    rama_1 = afirmado_11(("rama", "ramas"))
    nivel_1 = afirmado_11(("nivel", "niveles"))
    categoria_2 = afirmado_11(
        ("categoria", "categorias", "familia",
         "familias", "subfamilia", "subfamilias",
         "subcategoria", "subcategorias", "nodo",
         "nodos"))
    total_4 = afirmado_11(
        ("total", "totales", "suma", "sumas"))
    if (total_4 and rama_1
            and (categoria_2 or nivel_1)
            and not afirmado_11(
                ("predic", "predec", "clasific"))
            and not herramienta_7):
        conceptos.add("organigrama")
        conceptos.difference_update(
            {"agrupacion_clasica", "total_clasico",
             "cada_grupo", "cada_categoria",
             "categoria", "dimension", "cada",
             "extremo_grupo", "calculo",
             "calculo_grupo", "por_grupo",
             "segun_grupo", "ordenar",
             "direccion_orden", "ranking_top",
             "superlativo", "superlativo_nombre"})

    # Periodos o entidades sin datos: preguntar
    # en que meses, dias o periodos no hay datos
    # de cada tienda o entidad, o donde faltan
    # datos, y senalar, mostrar o detectar esos
    # huecos es detectar huecos de ausencia en
    # el banco R; el rellenar de paso se apaga.
    # Rellenar o escribir un valor en los huecos
    # afirmado sigue en Rellenar vacios, quitar
    # las filas a las que les falta un dato en
    # quitar filas incompletas y el texto con
    # huecos de cifras en su pieza.
    ausencia_6 = (
        cerca_20(
            posiciones_3(("no", "sin", "nunca")),
            posiciones_3(
                ("hay", "haya", "datos", "dato",
                 "registro", "registros",
                 "ventas", "filas")), 3)
        or posiciones_3(("falt", "ausent")))
    huecos_6 = posiciones_3(
        ("hueco", "huecos", "ausencia",
         "ausencias"))
    senala_1 = afirmado_11(
        ("senala", "senalar", "muestra",
         "mostrar", "detecta", "detectar",
         "dime", "di", "ensena", "ensenar",
         "indica", "indicar", "lista",
         "listar")) or posiciones_3(
        ("donde", "cuantos", "cuantas"))
    if (ausencia_6 and huecos_6 and senala_1
            and posiciones_3(
                ("dato", "datos", "mes", "meses",
                 "dia", "dias", "semana",
                 "semanas", "periodo",
                 "periodos", "registro",
                 "registros"))
            and not afirmado_11(
                ("rellen", "escrib", "complet",
                 "pon", "poner"))
            and not quitar_7
            and "texto_con_cifras" not in conceptos
            and not herramienta_7):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "blanco", "dimension", "cada_grupo",
             "cada", "agrupacion_clasica",
             "total_clasico", "calidad_aviso",
             "calidad_regla", "falta",
             "filas_incompletas",
             "filas_en_blanco"})

    # Separar por tramos de una medida: separa,
    # divide, segmenta o clasifica por tramos,
    # rangos, bandas o intervalos de la medida
    # que sea (cuota, edad, importe, gasto) es
    # segmentar por valor en el banco R, tambien
    # negando los grupos por parecido delante o
    # detras: lo negado no se propone ni se
    # nombra y el clustering de paso se apaga.
    # Agrupar por parecido afirmado sin tramos
    # sigue en segmentar filas parecidas,
    # separar una columna por comas o en dos en
    # Trabajo y segmentar segun como se
    # comportan en segmentar por comportamiento.
    separa_2 = afirmado_11(
        ("separa", "separar", "divid", "segmenta",
         "segmentar", "clasific", "repart"))
    tramo_2 = afirmado_11(
        ("tramo", "tramos", "rango", "rangos",
         "banda", "bandas", "intervalo",
         "intervalos", "escalon", "escalones"))
    if (separa_2 and tramo_2
            and cerca_20(
                exacto_6(("por", "en", "segun")),
                tramo_2, 3)
            and not afirmado_11(
                ("clustering", "cluster", "parecid",
                 "comportan", "comportamiento",
                 "comportarse"))
            and not herramienta_7):
        conceptos.add("segmentar_valor")
        conceptos.difference_update(
            {"segmentar_variante", "parecido",
             "parecido_entre", "habitos", "grupo",
             "dimension", "separar",
             "sin_separar", "nueva", "por"})

    # Comprobar que un campo cumple un rango:
    # comprobar, verificar o validar que toda
    # edad este entre dos valores, dentro de un
    # rango o limite, o que ningun alta sea
    # futura o mayor o menor que algo, es
    # comprobar datos en Trabajo. Las reglas de
    # la casa (ningun importe negativo, campos
    # obligatorios, su limite) y la calidad en
    # conjunto siguen en comprobar calidad, el
    # proceso estable dentro de los limites en
    # control de proceso y si la diferencia entre
    # grupos es significativa en comparar grupos.
    comprueba_3 = afirmado_11(
        ("comprueba", "comprobar", "verifica",
         "verificar", "valida", "validar",
         "revisa", "revisar"))
    rango_1 = (
        cerca_20(
            afirmado_11(("entre",)),
            afirmado_11(
                ("cero", "uno", "dos", "tres",
                 "cuatro", "cinco", "seis",
                 "siete", "ocho", "nueve",
                 "diez", "cien", "ciento",
                 "mil")), 4)
        or cerca_20(
            posiciones_3(
                ("ningun", "ninguna", "ninguno",
                 "no", "nunca")),
            posiciones_3(
                ("futura", "futuro", "pasada",
                 "pasado")), 4))
    if (comprueba_3 and rango_1
            and not afirmado_11(
                ("significativ", "diferencia",
                 "diferencias", "calidad",
                 "completa", "fiable", "fiar",
                 "conjunto", "general", "regla",
                 "reglas", "norma", "normas",
                 "obligatorio", "obligatoria",
                 "obligatorios", "falta", "falten",
                 "siempre", "proceso", "estable",
                 "limite", "limites", "lista"))
            and not herramienta_7):
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"comprobar", "numero",
             "numero_palabra", "calidad",
             "calidad_aviso", "calidad_regla"})

    # Repetir cada elemento segun sus relacionados:
    # duplicar, repetir o multiplicar cada taller,
    # fila o elemento tantas veces como monitores,
    # piezas o relacionados tenga asignados, o una
    # fila por cada relacionado, es repetir por
    # cada en Trabajo. Quitar duplicados con el
    # quitar afirmado, duplicar la tabla entera y
    # contar cuantas veces aparece cada valor
    # siguen en sus piezas.
    repite_1 = afirmado_11(
        ("duplica", "duplicar", "repite",
         "repetir", "multiplica", "multiplicar",
         "clona", "clonar"))
    veces_como_1 = cerca_20(
        afirmado_11(("veces",)),
        afirmado_11(("como",)), 2) or cerca_20(
        afirmado_11(("tantas", "tantos")),
        afirmado_11(("como",)), 3)
    if (repite_1 and afirmado_11(("cada",))
            and veces_como_1
            and not quitar_7
            and not afirmado_11(
                ("entera", "entero",
                 "copia", "cuantas", "cuantos",
                 "aparece", "aparecen",
                 "frecuencia", "frecuencias"))
            and not herramienta_7):
        conceptos.add("repetir_cierre")
        conceptos.difference_update(
            {"veces", "veces_cada", "duplicado",
             "cada", "cada_grupo", "dimension",
             "repetidas_fila",
             "repetidos_deja_uno"})

    # Como ha ido cambiando con los anos: como ha
    # ido cambiando, variando o evolucionando una
    # magnitud con los anos, con el tiempo o a lo
    # largo del tiempo es reconstruir el historico
    # de cambios en el banco R, sin pedir «paso»
    # ni «largo» delante. El grafico de la
    # evolucion sigue en dibujar un grafico y
    # prever como ira cambiando en Prever.
    cambiando_1 = afirmado_11(
        ("cambiando", "variando", "evolucionando",
         "cambiado", "variado", "evolucionado"))
    con_anos_1 = cerca_20(
        posiciones_3(("con", "durante")),
        posiciones_3(
            ("ano", "anos", "tiempo", "meses")),
        3) or cerca_20(
        posiciones_3(("largo", "paso", "curso")),
        posiciones_3(
            ("ano", "anos", "tiempo", "mes",
             "meses")), 3)
    if (cambiando_1 and con_anos_1
            and not afirmado_11(
                ("grafico", "graficos", "preve",
                 "prever", "pronostic", "predic",
                 "ira", "iran", "vendra",
                 "futuro", "acumulado",
                 "acumulada"))
            and not herramienta_7):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            {"cada", "cada_grupo", "dimension",
             "convertir", "dispersion",
             "dispersion_llano", "tendencia",
             "racha_agota", "atipico",
             "cambio_mismos", "antes_despues"})

    # La correlacion nombrada manda: medir la
    # correlacion entre dos magnitudes es medir
    # la relacion entre dos columnas, y el
    # consumo nombrado como una de las magnitudes
    # no lo convierte en calcular consumo entre
    # lecturas. La correlacion intraclase entre
    # jueces sigue en su pieza y las medidas
    # correlacionadas de componentes principales
    # en la suya.
    if (exacto_6(("correlacion", "correlaciones"))
            and not afirmado_11(
                ("intraclase", "icc", "jueces",
                 "juez", "evaluadores",
                 "componente", "componentes",
                 "principal", "principales",
                 "pca"))
            and not herramienta_7):
        conceptos.add("relacion")
        conceptos.discard("consumo")

    # Red de lo que aparece junto: una red de
    # productos, articulos o entidades que suelen
    # aparecer, ir o comprarse juntos en la misma
    # cesta, compra o pedido es medir una red de
    # relaciones en el banco R. La relacion entre
    # dos columnas sin red ni juntos sigue en
    # correlacion, las palabras que aparecen
    # juntas en un texto en la suya y juntar los
    # articulos de cada cesta en una celda en
    # Agrupar de Trabajo.
    red_4 = afirmado_11(("red", "redes"))
    juntos_2 = afirmado_11(
        ("juntos", "juntas", "junto", "junta"))
    cesta_1 = afirmado_11(
        ("cesta", "cestas", "compra", "compras",
         "pedido", "pedidos", "carrito"))
    if (juntos_2 and cesta_1
            and (red_4 or afirmado_11(
                ("suelen", "suele", "aparecer",
                 "aparecen", "compran",
                 "comprarse")))
            and not afirmado_11(
                ("celda", "comas", "palabra",
                 "palabras", "texto", "textos"))
            and not herramienta_7):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"relacion", "dimension", "mismo",
             "misma", "aparece", "aparecen",
             "cada_grupo", "cada", "categoria",
             "agrupacion_clasica"})

    # Segmentar segun como se comportan: segmenta,
    # separa o clasifica segun como se comportan,
    # por su comportamiento o por sus habitos es
    # segmentar por comportamiento en el banco R,
    # sin pedir manera o forma de comprar. Por
    # tramos afirmados sigue en segmentar por
    # valor y por habitos o grupos parecidos
    # afirmados en segmentar filas parecidas.
    if (afirmado_11(
            ("segmenta", "segmentar", "separa",
             "separar", "clasific", "divid"))
            and afirmado_11(
                ("comportan", "comportamiento",
                 "comportarse", "habito",
                 "habitos"))
            and not tramo_2
            and not afirmado_11(
                ("clustering", "cluster",
                 "parecid"))
            and not herramienta_7):
        conceptos.add("segmentar_comportamiento")
        conceptos.difference_update(
            {"segmentar_variante", "parecido",
             "parecido_entre", "habitos",
             "dimension", "segun_sin_grupo",
             "segun"})

    # Extraer tras otra tarea negada: sin recortar
    # los textos, extrae los correos escritos en
    # las notas es extraer patrones en el banco R:
    # el alcance de la negacion se comia el
    # imperativo extrae, que no corta el alcance
    # como separa o segmenta. Extraer pegado al
    # negador (sin extraer correos, recorta los
    # textos) sigue negado y no enciende, y
    # quedarse con una parte del texto por su
    # posicion sigue en Trabajo.
    extrae_3 = [
        i for i in posiciones_3(
            ("extrae", "extraer", "saca", "sacar",
             "recupera", "recuperar"))
        if not (i > 0 and tokens[i - 1] in (
            "sin", "no", "ni", "nunca", "tampoco"))
        and not (i > 1 and tokens[i - 2] in (
            "sin", "no", "ni", "nunca", "tampoco")
            and tokens[i - 1] in (
                "quiero", "hacer", "de", "que",
                "me", "lo", "la", "los", "las"))]
    patron_3 = posiciones_3(
        ("correo", "correos", "email", "telefono",
         "telefonos", "importe", "importes",
         "referencia", "referencias", "postal",
         "dni", "iban", "patron", "patrones"))
    if (extrae_3 and patron_3
            and any(i < j for i in extrae_3
                    for j in patron_3)
            and not afirmado_11(
                ("dominio", "posicion", "parte",
                 "primeras", "ultimas", "arroba",
                 "mes", "ano", "dia"))
            and not herramienta_7):
        conceptos.add("extraer_patron")
        conceptos.difference_update(
            {"texto", "texto_tipo",
             "parte_del_texto", "partir_texto",
             "comprobar_formato", "dimension"})

    # -- Conceptos generales, sin frases
    # memorizadas. --

    # Quitar la columna con palabras en medio:
    # quita del listado la columna de notas es
    # eliminar columnas en Trabajo, aunque entre
    # el verbo y la columna haya varias palabras
    # y compartir encienda comparar de paso
    # (compartir no es comparar). Quitar las
    # filas o los duplicados de una columna
    # sigue en su pieza: si entre el verbo y la
    # columna va el objeto de verdad (filas,
    # duplicados, vacios), no enciende, y la
    # columna negada tampoco.
    columna_14 = afirmado_11(("columna", "columnas"))
    quita_columna_1 = [
        i for i in quitar_7
        if any(0 < j - i <= 6
               and not any(
                   tokens[k].startswith(
                       ("fila", "registro", "linea",
                        "duplicad", "repetid", "vaci",
                        "incomplet", "error", "hueco"))
                   for k in range(i + 1, j))
               for j in columna_14)]
    if (quita_columna_1 and not herramienta_7):
        conceptos.add("eliminar_columna")
        conceptos.difference_update(
            {"comparar", "antes", "quitar",
             "filas_en_blanco", "filas_incompletas",
             "columnas_a_filas", "girar"})

    # Margen de error de una proporcion: el
    # margen de error, de duda o de incertidumbre
    # de una proporcion o porcentaje es su
    # intervalo en el banco R, no la calculadora
    # ni contar proporciones. El margen
    # comercial o de beneficio sigue en la
    # calculadora y la proporcion suelta sin
    # margen en frecuencias.
    margen_2 = cerca_20(
        afirmado_11(("margen",)),
        afirmado_11(("error", "duda",
                    "incertidumbre")), 3)
    if (margen_2
            and afirmado_11(("proporcion",
                            "porcentaje"))
            and not afirmado_11(
                ("beneficio", "comercial",
                 "ganancia", "esperada",
                 "esperado", "encaja"))
            and not herramienta_7):
        conceptos.add("intervalo_proporcion")
        conceptos.difference_update(
            {"ratio_unidad", "ratio_nombre",
             "proporcion_suelta", "proporcion",
             "calculo", "dimension"})

    # Dispersion de cada grupo: la desviacion, la
    # varianza, cuanto se dispersan o el
    # coeficiente de variacion dentro de, de o
    # por cada grupo es agrupar y resumir con
    # calculo en el banco R, no resumir una
    # columna ni agrupar clasico de Trabajo. La
    # dispersion sin grupo sigue en resumir una
    # columna y comparar la dispersion entre
    # grupos afirmado no se roba.
    dispersion_1 = afirmado_11(
        ("desviacion", "varianza", "dispers")) or\
        cerca_20(afirmado_11(("coeficiente",)),
                afirmado_11(("variacion",)), 2)
    cada_8 = afirmado_11(("cada",))
    dispersion_grupo_1 = bool(dispersion_1) and any(
        i < j <= i + 9
        for i in (dispersion_1
                  if isinstance(dispersion_1, list)
                  else afirmado_11(("coeficiente",)))
        for j in cada_8)
    if (dispersion_grupo_1
            and not exacto_6(
                ("compara", "comparar",
                 "comparando", "comparacion"))
            and not afirmado_11(
                ("absoluto", "signo", "positivo",
                 "estimado", "medido", "previsto",
                 "realizado", "frente",
                 "contrastar", "contrasta",
                 "cuadrado", "elevar", "raiz"))
            and not herramienta_7):
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "atipico", "total_clasico",
             "agrupacion_clasica", "grupos_dentro",
             "cada_grupo", "cada", "dimension"})

    # Lo negado no enciende su concepto: extrae
    # los correos sin reemplazar ni cambiar el
    # texto es extraer patrones y lo negado no
    # se propone ni como segunda tarjeta. Si
    # reemplazar o sustituir solo aparece negado
    # y hay otra tarea afirmada, el concepto de
    # buscar y reemplazar se apaga; afirmado
    # sigue en su pieza, tambien negando otra
    # cosa detras.
    if (solo_negado_3(("reemplaz", "sustitu"))
            and not afirmado_11(("reemplaz",
                                "sustitu"))
            and "extraer_patron" in conceptos
            and not herramienta_7):
        conceptos.difference_update(
            {"buscar_reemplazar", "convertir",
             "como_texto"})

    # Ordenar con direccion: ordena por importe
    # de mayor a menor, de menor a mayor o en
    # orden ascendente o descendente es Ordenar
    # en Trabajo, y el mayor y el menor de la
    # direccion no son el valor central de
    # resumir una columna. Quedarse con los
    # primeros N sigue en ranking y el mayor o
    # menor como valor sin ordenar en su pieza.
    ordena_1 = afirmado_11(
        ("ordena", "ordenar", "ordenad",
         "clasifica", "clasificar"))
    direccion_4 = (
        cerca_20(afirmado_11(("mayor", "mas")),
                afirmado_11(("menor", "menos")), 3)
        or cerca_20(afirmado_11(("menor", "menos")),
                   afirmado_11(("mayor", "mas")), 3)
        or afirmado_11(("ascendente",
                       "descendente")))
    if (ordena_1 and direccion_4
            and not afirmado_11(
                ("primeros", "primeras", "top",
                 "ranking", "quedate",
                 "quedarse", "quedarme"))
            and not herramienta_7):
        conceptos.add("ordenar")
        conceptos.add("direccion_orden")
        conceptos.difference_update(
            {"valor_central", "calculo",
             "dimension"})

    # Repetidos deja uno: si una misma factura
    # aparece repetida tal cual varias veces,
    # quedate con una sola copia es quitar
    # repetidos en Trabajo, no filtrar. Contar
    # cuantas veces aparece cada valor y marcar
    # los duplicados probables siguen en las
    # suyas.
    repetido_2 = afirmado_11(
        ("repetid", "duplicad"))
    deja_uno_1 = cerca_20(
        afirmado_11(("una", "uno", "un")),
        afirmado_11(("sola", "solo", "copia",
                     "unico", "unica")), 2)
    if (repetido_2 and deja_uno_1
            and afirmado_11(
                ("quedate", "quedarse", "deja",
                 "dejar", "dejame", "conserva",
                 "mantener", "mantene"))
            and not afirmado_11(
                ("cuantas", "cuantos", "contar",
                 "cuenta", "probable",
                 "probables", "parecid",
                 "marcar", "marca", "senala"))
            and not herramienta_7):
        conceptos.add("repetidos_deja_uno")
        conceptos.add("repetidas_fila")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "filtro_quedarse", "quedarse",
             "solo", "veces", "aparece"})

    # Valores concretos por su clave: cambia los
    # valores de estas celdas concretas que te
    # senalo por su clave, no toda la columna,
    # es modificar valores en Trabajo. Una sola
    # celda a mano sigue en cambiar valores y
    # reemplazar todos los X por Y en buscar y
    # reemplazar.
    concretas_1 = afirmado_11(
        ("concreta", "concretas", "concreto",
         "concretos"))
    clave_7 = afirmado_11(
        ("clave", "codigo", "referencia",
         "senalo", "senaladas", "senalados",
         "localiz"))
    if (concretas_1 and clave_7
            and afirmado_11(
                ("cambia", "cambiar", "modifica",
                 "modificar", "actualiza",
                 "actualizar", "corrige",
                 "corregir"))
            and not afirmado_11(
                ("reemplaza", "reemplazar",
                 "sustituye", "sustituir",
                 "todos", "todas"))
            and not herramienta_7):
        conceptos.add("operar_valores")
        conceptos.add("valores_concretos_clave")
        conceptos.difference_update(
            {"corregir_celda", "buscar_reemplazar",
             "convertir", "clave"})

    # Ultima fila de cada grupo en llano: de
    # cada cliente dejame solo su pedido mas
    # reciente, el de fecha mas alta, es
    # quedarse con la ultima fila de cada grupo
    # en Trabajo, no filtrar ni el extremo de
    # Agrupar. Pedir la fecha mas alta como
    # valor de cada grupo, sin quedarse con el
    # registro, sigue en Agrupar.
    reciente_4 = afirmado_11(
        ("reciente", "recientes", "ultimo",
         "ultima", "ultimos", "ultimas")) or\
        cerca_20(afirmado_11(("mas",)),
                afirmado_11(("nuevo", "nueva")),
                2) or cerca_20(
        afirmado_11(("fecha",)),
        afirmado_11(("alta", "maxima",
                     "mayor")), 3)
    if (reciente_4
            and afirmado_11(("cada",))
            and afirmado_11(
                ("dejame", "deja", "dejar",
                 "quedate", "quedarse",
                 "quedarme", "solo", "sola",
                 "unicamente"))
            and not afirmado_11(
                ("cuando", "cuanto", "cuanta",
                 "dime", "grafico", "preve",
                 "prever", "digito", "digitos",
                 "caracter", "caracteres",
                 "letra", "letras", "cifra",
                 "cifras", "agrupar", "agrupa",
                 "agrupando", "trimestre",
                 "semestre"))
            and not herramienta_7):
        conceptos.add("ultima_fila")
        conceptos.add("ultima_ficha")
        conceptos.difference_update(
            {"filtrar", "filtro_fuerte",
             "filtro_quedarse", "quedarse",
             "solo", "extremo_grupo",
             "agrupacion_clasica",
             "texto_tipo", "mas"})

    # -- La calidad general
    # con sus problemas enumerados, el unico valor
    # concreto con su condicion, la ausencia con
    # dias sin registros, y lo afirmado tras lo
    # negado (resumen sin agrupar, grafico tras el
    # mapa negado, regresion tras la probabilidad
    # negada y la suma clasica tras la media por
    # grupo negada) manda sobre el concepto de
    # paso. Sin frases memorizadas. --

    # Calidad general con problemas enumerados:
    # mirar o revisar la calidad general de la
    # tabla o de los datos nombrando huecos,
    # repetidos, vacios o valores raros es
    # comprobar calidad en Trabajo; los problemas
    # son lo que se mira, no la tarea de
    # rellenarlos, quitarlos ni resumirlos.
    # Rellenar, quitar o corregir afirmado sigue
    # en su pieza y la fiabilidad de una escala
    # en la suya.
    if (afirmado_11(("calidad",))
            and afirmado_11(
                ("general", "conjunto", "tabla",
                 "datos", "fichero", "archivo"))
            and afirmado_11(
                ("hueco", "huecos", "repetid",
                 "duplicad", "raro", "rara", "raros",
                 "raras", "vacio", "vacios", "atipic",
                 "anomal", "incomplet", "faltan"))
            and not afirmado_11(
                ("rellen", "complet", "quit",
                 "elimin", "borr", "descart",
                 "sustitu", "reemplaz", "correg",
                 "arregl", "escala", "cronbach"))
            and not herramienta_7):
        conceptos.add("calidad")
        conceptos.add("calidad_aviso")
        conceptos.difference_update(
            {"rellenar", "rellenar_escribe",
             "atipico", "repetido", "duplicado",
             "huecos_columna", "filas_incompletas",
             "repetidas_fila"})

    # Unico valor concreto con su condicion:
    # cambiar, modificar o corregir un unico o
    # concreto valor, celda, linea o fila donde
    # o cuando se cumple algo, poniendo el valor
    # nuevo, es cambiar valores en Trabajo, no
    # buscar y reemplazar en toda la columna ni
    # modificar todos los valores. Reemplazar
    # donde ponga X por Y sin unico ni concreto
    # sigue en buscar y reemplazar, y los
    # valores o celdas en plural por su clave en
    # modificar valor.
    unico_3 = afirmado_11(
        ("unico", "unica", "concreto", "concreta",
         "solo", "sola"))
    objeto_12 = afirmado_11(
        ("valor", "celda", "linea", "fila",
         "registro", "dato", "nombre"))
    if (unico_3 and objeto_12
            and cerca_20(unico_3, objeto_12, 3)
            and afirmado_11(
                ("cambia", "cambiar", "modifica",
                 "modificar", "corrige", "corregir",
                 "actualiza", "actualizar"))
            and afirmado_11(
                ("donde", "cuando", "sea", "ponga",
                 "poner", "pon", "por", "mal",
                 "erroneo", "equivocad"))
            and not afirmado_11(
                ("valores", "celdas", "todos",
                 "todas", "porcentaje", "reemplaza",
                 "reemplazar", "sustituye",
                 "sustituir"))
            and not herramienta_7):
        conceptos.add("corregir_celda")
        conceptos.difference_update(
            {"convertir", "buscar_reemplazar",
             "operar_valores", "como_texto",
             "valores_concretos_clave"})

    # Ausencia con dias sin registros: huecos o
    # ausencia con patrones, dias, registros o
    # calendario, sin otra tabla ni lista donde
    # falte la pareja, es detectar huecos y
    # patrones de ausencia en el banco R; el sin
    # registros es la ausencia que se detecta,
    # no filas sin pareja. Las filas que no
    # aparecen en la otra lista siguen en Trabajo
    # y rellenar los huecos afirmado en rellenar.
    if (afirmado_11(
            ("ausencia", "ausencias", "hueco",
             "huecos"))
            and afirmado_11(
                ("patron", "patrones", "concentr",
                 "dias", "dia", "registros",
                 "registro", "calendario"))
            and not afirmado_11(
                ("otra", "otro", "pareja", "lista",
                 "listado", "rellen", "complet",
                 "quit", "elimin", "borr"))
            and not herramienta_7):
        conceptos.add("huecos_columna")
        conceptos.difference_update(
            {"pareja", "sin_pareja_llano",
             "rellenar", "rellenar_escribe",
             "filas_incompletas", "otra_tabla"})

    # Lo afirmado tras lo negado se mira por
    # orden: el alcance de la negacion se comia
    # el sintagma afirmado que va detras del
    # negado, asi que estas reglas usan la
    # posicion cruda y el orden, no el alcance.
    negadores_2 = [
        i for i, token in enumerate(tokens)
        if token in ("no", "sin", "ni", "nada",
                     "nunca", "tampoco", "jamas")]

    # Resumen sin agrupar: sin agrupar, separar
    # o dividir por una dimension, el resumen de
    # la columna o su media, mediana o
    # desviacion afirmados detras son resumir
    # una columna en el banco R, no agrupar con
    # calculo ni escribir texto. La media por
    # grupo afirmada detras, con su por o cada
    # dimension tras la medida, sigue en agrupar
    # con calculo.
    sin_agrupar_1 = [
        j for i in negadores_2
        for j in posiciones_3(
            ("agrupar", "agrupando", "separar",
             "dividir"))
        if 0 < j - i <= 2]
    resumen_2 = [
        j for j in posiciones_3(
            ("resumen", "resumir", "media",
             "mediana", "desviacion", "dispersion",
             "minimo", "maximo", "cuartil"))
        if any(j > i for i in sin_agrupar_1)]
    grupo_tras_medida_1 = any(
        tokens[j] in ("por", "cada", "segun")
        and j + 1 < len(tokens)
        and _hay_raiz(
            tokens[j + 1:j + 3],
            _LEXICO_INTENCION["dimension"])
        for j in range(len(tokens))
        if resumen_2 and j > resumen_2[0])
    if (sin_agrupar_1 and resumen_2
            and (posiciones_3(("columna",))
                 or posiciones_3(
                     ("media", "mediana",
                      "desviacion")))
            and not grupo_tras_medida_1
            and not herramienta_7):
        conceptos.add("resumir_columna")
        conceptos.add("valor_central")
        conceptos.difference_update(
            {"calculo_grupo", "parte_cien",
             "agrupacion_clasica", "texto",
             "redactar", "cada_grupo", "por_grupo",
             "valor_central_grupo"})

    # Contraste de producto: no quiero un mapa,
    # un grafico de barras (o al reves) afirma el
    # segundo producto; el primero es el negado y
    # no se propone. Sin segundo producto, o con
    # otro negador entre los dos, no enciende
    # nada y sin grafico dime las frecuencias
    # sigue en frecuencias.
    productos_1 = []
    for j, token in enumerate(tokens):
        if token.startswith("mapa"):
            productos_1.append((j, "mapa"))
        elif token.startswith(
                ("grafico", "graficos", "barra",
                 "barras", "histogram")):
            productos_1.append((j, "grafico"))
    contraste_2 = None
    for i in negadores_2:
        negado_7 = next(
            (p for p in productos_1
             if 0 < p[0] - i <= 5), None)
        if negado_7 is None:
            continue
        afirmado_12 = next(
            (p for p in productos_1
             if negado_7[0] < p[0] <= negado_7[0] + 8
             and p[1] != negado_7[1]
             and not any(
                 negado_7[0] < k < p[0]
                 for k in negadores_2)), None)
        if afirmado_12 is not None:
            contraste_2 = afirmado_12[1]
            break
    if contraste_2 == "grafico"\
            and not posiciones_3(
                ("diagnostico", "residuos"))\
            and not herramienta_7:
        conceptos.add("grafico")
        conceptos.difference_update(
            {"mapa", "mapa_zona"})
    elif contraste_2 == "mapa"\
            and not herramienta_7:
        conceptos.add("mapa")
        conceptos.add("mapa_zona")
        conceptos.difference_update(
            {"grafico", "grafico_forma"})

    # Probabilidad negada y regresion afirmada:
    # no quiero la probabilidad si o no de la
    # logistica, explica las ventas con
    # regresion lineal, es explicar una columna
    # con otras; la probabilidad negada no
    # enciende la logistica. La regresion
    # logistica afirmada, sin negador delante de
    # la probabilidad o la logistica, sigue en
    # estimar la probabilidad.
    prob_negada_1 = [
        j for j in posiciones_3(
            ("probabilidad", "probable",
             "logistica", "logistico"))
        if any(0 < j - i <= 6 for i in negadores_2)]
    regresion_2 = [
        j for j in posiciones_3(
            ("explica", "explicar", "regresion",
             "lineal"))
        if prob_negada_1 and j > prob_negada_1[0]]
    if (prob_negada_1 and regresion_2
            and not any(
                j > regresion_2[0]
                for j in posiciones_3(
                    ("probabilidad", "logistica",
                     "logistico")))
            and not herramienta_7):
        conceptos.add("explicar")
        conceptos.difference_update(
            {"probabilidad", "causa_binario",
             "clasificar"})

    # Media por grupo negada y suma clasica
    # afirmada: sin calcular la media por grupo,
    # suma el total por provincia agrupando, es
    # la agrupacion clasica de Trabajo; la media
    # negada no enciende el calculo por grupo ni
    # la parte del cien. El porcentaje o la
    # mediana afirmados detras de la suma siguen
    # en el banco R.
    sin_calcular_1 = [
        j for i in negadores_2
        for j in posiciones_3(
            ("calcular", "calcula", "calculando"))
        if 0 < j - i <= 2]
    medida_negada_1 = [
        j for j in posiciones_3(
            ("media", "mediana", "porcentaje",
             "proporcion", "percentil", "promedio"))
        if any(0 < j - i <= 5
               for i in sin_calcular_1)]
    clasica_2 = [
        j for j in posiciones_3(
            ("suma", "sumar", "sumando", "total",
             "contar", "cuenta", "conteo"))
        if medida_negada_1
        and j > medida_negada_1[0]]
    if (sin_calcular_1 and medida_negada_1
            and clasica_2
            and not any(
                j > medida_negada_1[0]
                and j not in medida_negada_1
                for j in posiciones_3(
                    ("porcentaje", "proporcion",
                     "percentil", "mediana",
                     "promedio")))
            and not any(
                j > clasica_2[0]
                for j in posiciones_3(
                    ("media", "mediana")))
            and not herramienta_7):
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"calculo", "calculo_grupo",
             "parte_cien", "valor_central",
             "valor_central_grupo", "grupo"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"sin_calcular_1", "medida_negada_1"}
        }
    )
