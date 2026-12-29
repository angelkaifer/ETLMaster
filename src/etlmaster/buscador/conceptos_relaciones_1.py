"""Relaciones por estructura: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _DIMENSION_TRAS_POR, _LEXICO_INTENCION, _cerca, _hay_raiz, _posiciones

__all__ = ["aplicar_relaciones_1"]


def aplicar_relaciones_1(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    texto = contexto.get("texto")
    dimension = _LEXICO_INTENCION["dimension"]
    tras_por = dimension + _DIMENSION_TRAS_POR
    # «Por cada sede» es un solo grupo: no cuenta dos veces.
    if any(tokens[i] == "por"
           and (i + 1 >= len(tokens) or tokens[i + 1] != "cada")
           and _cerca(tokens[i:], ("por",), tras_por)
           for i in range(len(tokens))):
        conceptos.add("por_grupo")
    if _cerca(tokens, ("cada",), dimension):
        conceptos.add("cada_grupo")
    if _cerca(tokens, ("segun",), tras_por):
        conceptos.add("segun_grupo")
    if _cerca(tokens, ("cada",), _LEXICO_INTENCION["categoria"]):
        conceptos.add("cada_categoria")
    if "segun" in conceptos and "segun_grupo" not in conceptos:
        conceptos.add("segun_sin_grupo")
    # «Sin separar/agrupar/dividir por sede» niega el grupo: la
    # dimension nombrada es la que no se usa para separar.
    if _cerca(tokens, ("sin",), ("separ", "agrup", "divid"),
              ventana=2):
        conceptos.difference_update(
            {"por_grupo", "cada_grupo", "segun_grupo"})
        conceptos.add("sin_separar")
    if _cerca(tokens, ("otra", "otro", "segunda", "segundo"),
              ("tabla", "lista", "hoja", "fichero", "archivo", "base"),
              ventana=2):
        conceptos.add("otra_tabla")
    if _cerca(tokens, ("mas", "menos", "mayor", "menor"),
              ("de", "que"), ventana=1):
        conceptos.add("umbral")
    hay_numero = any(t.isdigit() for t in tokens) or\
        "numero_palabra" in conceptos
    if hay_numero:
        conceptos.add("numero")
        if _cerca(tokens, tuple(t for t in tokens
                                if t.isdigit()) +
                  _LEXICO_INTENCION["numero_palabra"],
                  ("mas", "menos") +
                  _LEXICO_INTENCION["superlativo_nombre"], ventana=4):
            conceptos.add("numero_mas")
    if ("mas" in conceptos and _hay_raiz(tokens, ("vend", "compr",
                                                  "factur", "gast"))
            and _hay_raiz(tokens, ("quien", "que", "cual", "cuales"))):
        conceptos.add("superlativo")
    if ("version" in conceptos
            and ("conversion" in conceptos or "mas" in conceptos
                 or "mejor" in conceptos)):
        conceptos.add("senal_ab")
    # Dirección de orden contada con sus polos, no con el verbo.
    if (_cerca(tokens, ("mayor",), ("menor",), ventana=3)
            or _cerca(tokens, ("menor",), ("mayor",), ventana=3)
            or _hay_raiz(tokens, ("ascendent", "descendent",
                                   "alfabetic"))
            or (_hay_raiz(tokens, ("nueva", "nuevo", "reciente"))
                and _hay_raiz(tokens, ("antigua", "antiguo", "vieja",
                                       "viejo")))
            or (" z " in texto and " a " in texto)):
        conceptos.add("direccion_orden")
    if "quedarse" in conceptos and "solo" in conceptos:
        conceptos.add("filtro_fuerte")
    if "antes" in conceptos and "despues" in conceptos:
        conceptos.add("antes_despues")
    if _hay_raiz(tokens, ("cambi",)) and "desde" in tokens:
        conceptos.add("cambiado_desde")
    if "sube" in conceptos and "baja" in conceptos:
        conceptos.add("sube_baja")
    if tokens.count("mas") >= 2 and _hay_raiz(
            tokens, ("gast", "vend", "compr", "invier")):
        conceptos.add("mas_mas")
    if "mejor" in conceptos and "que" in tokens:
        conceptos.add("mejor_que")
    if "columna" in conceptos and (
            "nueva" in conceptos or _hay_raiz(tokens, ("calcul",))):
        conceptos.add("columna_nueva")
    unidades_ratio = ("unidad", "euro", "pedido", "client", "venta",
                      "envio", "hora", "dia", "persona", "articulo",
                      "servici", "empleado", "trabajador", "plantilla",
                      "kilometro", "litro", "metro", "kilo", "gramo",
                      "tonelada", "caja", "kilovat")
    if "ratio_nombre" in conceptos and any(
            token in ("por", "de") and (
                _hay_raiz(tokens[i + 1:i + 2], unidades_ratio)
                or (tokens[i + 1:i + 2] == ["cada"]
                    and _hay_raiz(tokens[i + 2:i + 3],
                                  unidades_ratio)))
            for i, token in enumerate(tokens)):
        conceptos.add("ratio_unidad")
    if _cerca(tokens, ("precio",), ("cantidad",), ventana=3)\
            and "por" in tokens:
        conceptos.add("precio_cantidad")
    if (_cerca(tokens, ("como",), ("texto",), ventana=1)
            or _cerca(tokens, ("texto",), ("numer", "fecha"),
                      ventana=2)
            or ("convertir" in conceptos
                and "texto_tipo" in conceptos)):
        conceptos.add("como_texto")
    if _cerca(tokens, ("a",), ("numer", "fecha"), ventana=1):
        conceptos.add("a_numero")
    if "dos" in tokens and "veces" in conceptos:
        conceptos.add("dos_veces")
    if (("repetido" in conceptos or "duplicado" in conceptos)
            and (_hay_raiz(tokens, ("fila", "linea", "registro"))
                 or "quitar" in conceptos))\
            or "identic" in " ".join(tokens)\
            or "dos_veces" in conceptos:
        conceptos.add("repetidas_fila")
    if _cerca(tokens, ("casi",), ("igual", "iguales"), ventana=1):
        conceptos.add("casi_igual")
    if _cerca(tokens, ("no",), ("coincid", "encaj"), ventana=1):
        conceptos.add("no_coincide")
    if _hay_raiz(tokens, ("sale", "salen", "fuera"))\
            and "normal" in tokens:
        conceptos.add("fuera_normal")
    # Entre/desde/hasta solo como palabra entera: «entrega» no es
    # «entre» y «pasados N días» no es días que pasan entre dos
    # fechas.
    if (_hay_raiz(tokens, ("dia", "dias", "tiempo", "plazo"))
            and (any(t in ("entre", "desde", "hasta", "pasa",
                           "pasan", "pasaron") for t in tokens)
                 or _hay_raiz(tokens, ("tard",))))\
            or ("tarda" in conceptos and "desde" in tokens
                and "hasta" in tokens):
        conceptos.add("dias_entre")
    if _hay_raiz(tokens, ("sumando",)) and _hay_raiz(
            tokens, ("semana", "mes", "dia")):
        conceptos.add("suma_corrida")
    if _cerca(tokens, ("proxim", "siguient"),
              ("mes", "trimestr", "semana", "ano", "demanda",
               "venta"), ventana=3) or " viene " in texto:
        conceptos.add("futuro")
    if "veces" in conceptos and "cada" in conceptos:
        conceptos.add("veces_cada")
    if "calculo" in conceptos and (
            {"por_grupo", "cada_grupo", "segun_grupo", "por"}
            & conceptos):
        conceptos.add("calculo_grupo")
    if "total_clasico" in conceptos and (
            {"por_grupo", "cada_grupo", "segun_grupo"} & conceptos):
        conceptos.add("agrupacion_clasica")
    if "proporcion" in conceptos and not (
            {"por_grupo", "cada_grupo", "segun_grupo"} & conceptos):
        conceptos.add("proporcion_suelta")
    if _cerca(tokens, ("unir", "une", "junt"), ("columna",),
              ventana=2):
        conceptos.add("unir_columnas")
    if "resumir" in conceptos and "columna" in conceptos:
        conceptos.add("resumir_columna")
    if _hay_raiz(tokens, ("depend",)) and _hay_raiz(
            tokens, ("categori",)):
        conceptos.add("dependen_categorias")
    if "tarda" in conceptos and _hay_raiz(
            tokens, ("irse", "abandon", "marcharse")):
        conceptos.add("tarda_irse")
    if "traer" in conceptos and "otra_tabla" in conceptos:
        conceptos.add("traer_otra")
    if "buscar" in conceptos and "otra_tabla" in conceptos:
        conceptos.add("buscar_otra")
    if _cerca(tokens, ("ultima", "ultimo"), ("fila",), ventana=2):
        conceptos.add("ultima_fila")
    if "repetido" in conceptos and _hay_raiz(
            tokens, ("cierre", "flujo", "pasos", "proceso",
                     "bloque")):
        conceptos.add("repetir_cierre")
    if "esperado" in conceptos and (
            "real" in tokens or "diferencia" in conceptos):
        conceptos.add("esperado_real")
    if _hay_raiz(tokens, ("coincid",)) and _hay_raiz(
            tokens, ("horario", "hora", "fecha")):
        conceptos.add("coinciden_horario")
    if "parte" in conceptos and "texto" in conceptos:
        conceptos.add("parte_texto")
    if "mas" in conceptos and "dos" in tokens and "grupo" in conceptos:
        conceptos.add("mas_de_dos_grupos")
    if _hay_raiz(tokens, ("estudi",)) and _hay_raiz(
            tokens, ("varios", "meta", "juntos")):
        conceptos.add("estudios_varios")
    if ("escala" in conceptos and _hay_raiz(tokens, ("mide",)))\
            or _hay_raiz(tokens, ("fiabil", "cronbach")):
        conceptos.add("escala_mide")
    if ("muestra" in conceptos and "auditoria" in conceptos) or (
            "cuant" in " ".join(tokens)
            and "comprobar" in conceptos
            and _hay_raiz(tokens, ("revis",))):
        conceptos.add("muestra_auditoria")
    # -- Relaciones: estructura, no frases. --
    # Dispersion contada en llano: como se mueven o se reparten los
    # valores, o una foto de un vistazo de una columna.
    if ("dispersion" in conceptos or "vistazo" in conceptos
            or (_hay_raiz(tokens, ("reparten", "reparte"))
                and _hay_raiz(tokens, ("importe", "valor", "gasto",
                                       "precio", "columna")))
            or (_cerca(tokens, ("como",), ("son",), ventana=1)
                and _hay_raiz(tokens, ("importe", "columna",
                                       "valor")))):
        conceptos.add("dispersion_llano")
    # Causa de un resultado si/no: que hace o empuja a que vuelva
    # o no, pague o no, renueve o lo deje. Es logistica, no
    # regresion de una cantidad ni supervivencia. El resultado
    # tambien se cuenta como dos estados unidos por «o» (pagada o
    # pendiente, aprobada o rechazada, entregado o devuelto): el
    # segundo estado es el polo contrario, no hace falta un «no».
    raices_verbo_binario = (
        "vuelv", "renuev", "pagu", "paga", "compr", "abandon",
        "acept", "renov", "repit", "desaparez", "qued", "marche",
        "marcharse", "marchan", "entreg", "devuelv", "cancel",
        "vaya", "borr", "siga", "cobre", "rechaz", "rechac",
        "aprueb", "aprob", "denieg", "deneg", "anul", "retras",
        "lleg", "tumb", "prosper", "caiga", "cae", "renuev")
    verbo_binario = _hay_raiz(tokens, raices_verbo_binario)
    raices_estado = (
        "pagad", "pendiente", "impagad", "aprobad", "rechazad",
        "aceptad", "denegad", "entregad", "devuelt", "cobrad",
        "renovad", "cancelad", "activ", "ganad", "perdid",
        "abierto", "cerrad", "completad", "vencid", "anulad",
        "confirmad", "resuelt", "puntual", "tarde", "retras")
    estado_resultado = _hay_raiz(tokens, raices_estado)\
        or "baja" in tokens
    marcador_causa = _hay_raiz(
        tokens, ("empuja", "influy", "determin", "probabil",
                 "probabl", "pesa", "pesan", "condicion",
                 "provoc")) or _cerca(
                     tokens, ("que",), ("hace",), ventana=1) or _cerca(
                     tokens, ("lleva", "llevan", "conduce"),
                     ("que",), ventana=2)
    polo_contrario = (
        "no" in tokens or "sin" in tokens or "otro" in tokens
        or "otra" in tokens
        or _hay_raiz(tokens, ("deja", "dejar", "desaparez",
                              "marche", "marcharse", "marchan",
                              "vaya", "borr", "cancel")))
    # Disyuncion entre dos resultados: tras el «o» viene otro
    # estado o suceso si/no («compre o se vaya»), no una cantidad
    # («cobre mas o menos»).
    disyuncion_resultado = any(
        _hay_raiz(tokens[i + 1:i + 4],
                  raices_estado + raices_verbo_binario)
        or "baja" in tokens[i + 1:i + 4]
        for i, token in enumerate(tokens) if token == "o")
    # Estado con verbo resultativo («quede pendiente», «siga
    # activo», «acabe pagada»): el suceso es acabar en ese estado.
    # Un estado de paso («el importe de una factura pagada») no.
    estado_resultativo = _cerca(
        tokens, ("qued", "siga", "acab", "salga", "sale", "este",
                 "sea", "result"),
        raices_estado, ventana=3)
    if marcador_causa and (
            (verbo_binario and polo_contrario)
            or (estado_resultado and disyuncion_resultado)
            or (verbo_binario and disyuncion_resultado)
            or estado_resultativo):
        conceptos.add("causa_binario")
    # Futuro sin verbo prever: el mes o trimestre que viene, lo que
    # cabe esperar en un mes con nombre, la racha que sigue hasta
    # agotar. El ranking no roba el futuro por un «mas».
    tiempo = ("mes", "meses", "trimestr", "semana", "ano")
    if (_cerca(tokens, tiempo, ("viene",), ventana=3)
            or _cerca(tokens, ("viene",), tiempo, ventana=3)
            or _cerca(tokens, ("proxim", "siguient"), tiempo,
                      ventana=2)):
        conceptos.add("futuro_temporal")
    if _hay_raiz(tokens, ("esperar", "espero", "esperamos",
                          "espera")) and (
            "mes_nombre" in conceptos
            or _hay_raiz(tokens, tiempo + ("vend", "venta",
                                           "ingres"))):
        conceptos.add("esperar_futuro")
    if (("racha" in conceptos or "tendencia" in conceptos)
            and _hay_raiz(tokens, ("cuando", "sin", "agot", "acab",
                                   "stock", "almacen", "genero",
                                   "quedo", "tendencia"))) or (
            _hay_raiz(tokens, ("agot", "acab"))
            and _hay_raiz(tokens, ("stock", "almacen", "genero",
                                   "mes"))):
        conceptos.add("racha_agota")
    # Cambio en los mismos sin decir antes y despues: despues o
    # tras un cambio, el mismo equipo mejora o rinde distinto.
    if (_hay_raiz(tokens, ("despues", "tras"))
            and (_hay_raiz(tokens, ("cambi",)) or "mismo" in conceptos)
            and _hay_raiz(tokens, ("mismo", "misma", "mejor",
                                   "empeor", "rind", "atiende",
                                   "equipo", "cuadrilla",
                                   "mostrador"))):
        conceptos.add("cambio_mismos")
    # Mas de dos grupos contados: numero y dimension que rinden
    # igual o uno va detras, sin el «mas» del ranking.
    valores_numero = {"tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
                      "siete": 7, "ocho": 8, "nueve": 9, "diez": 10}
    numero_grupos = any(
        valores_numero.get(t, 0) >= 3
        or (t.isdigit() and int(t) >= 3) for t in tokens)
    if (numero_grupos and "mas" not in tokens
            and _hay_raiz(tokens, dimension)
            and ({"igual", "detras", "rinde", "parecido",
                  "diferencia", "comparar"} & conceptos
                 or "mismo" in conceptos
                 or _cerca(tokens, ("a",), ("vez",),
                           ventana=1))):
        conceptos.add("mas_de_dos_grupos")
    # Segmentar sin decir segmentar: separar o juntar en grupos o
    # perfiles segun comportamiento, sin imponer los grupos, o
    # parecidos entre si sin otra tabla de por medio.
    if ((("separar" in conceptos or "agrupar" in conceptos
          or "unir" in conceptos or "segmentar" in conceptos)
         and "grupo" in conceptos
         and _hay_raiz(tokens, ("segun", "comportamient", "habit",
                                "compra", "pedir", "parec", "sin",
                                "impon", "forma")))
            or ("parecido" in conceptos
                and "otra_tabla" not in conceptos
                and _hay_raiz(tokens, ("entre", "compra",
                                       "comportamient", "quien",
                                       "habit")))):
        conceptos.add("segmentar_variante")
    if "parecido" in conceptos and "entre" in tokens:
        conceptos.add("parecido_entre")
    # Conciliar dos fuentes: conciliar, emparejar, cuadrar o
    # cotejar una lista con otra. El arqueo de caja es otra cosa.
    if "conciliar" in conceptos and (
            _hay_raiz(tokens, ("con", "contra"))
            or _hay_raiz(tokens, ("factura", "banco", "cobro",
                                  "albaran", "pago"))):
        conceptos.add("conciliar_dos")
    # Panel: llevar o poner el resultado donde se mira cada dia.
    if "panel" in conceptos and _hay_raiz(
            tokens, ("poner", "llevar", "mostr", "resultado",
                     "resumen", "consulta", "mira", "ver", "enviar",
                     "direccion", "socia", "manana", "lunes",
                     "cada")):
        conceptos.add("panel_salida")
    # Margen como diferencia entre lo que entra y lo que cuesta,
    # con o sin porcentaje: es la calculadora, en Trabajo.
    if (("diferencia" in conceptos or "brecha" in conceptos)
            and _hay_raiz(tokens, ("cobr", "gana", "gano", "ganar",
                                   "vend", "factur",
                                   "ingres", "precio"))
            and _hay_raiz(tokens, ("cuest", "cost", "gast"))):
        conceptos.add("margen_diferencia")
    # Operacion entre columnas o campos guardada en otra: la
    # calculadora, en Trabajo, tambien sin decir «nueva».
    if (_hay_raiz(tokens, ("sumar", "suma", "restar", "resta",
                           "multiplic", "dividir", "divide"))
            and _hay_raiz(tokens, ("columna", "campo", "guard",
                                   "resultado"))
            and _hay_raiz(tokens, ("otra", "otro", "guard",
                                   "resultado", "nueva", "nuevo",
                                   "dos"))):
        conceptos.add("operacion_columnas")
    # Relacion contada por el cambio: al bajar o encarecer algo,
    # compran o piden mas o menos.
    if (_hay_raiz(tokens, ("sube", "subo", "suben", "baja",
                           "bajan", "bajar", "encarec", "abarat",
                           "caro", "barato"))
            and _hay_raiz(tokens, ("mas", "menos"))
            and _hay_raiz(tokens, ("compr", "vend", "pid",
                                   "unidad"))):
        conceptos.add("cambio_cantidad")
    # Quedarse con una parte es filtrar, tambien sin «solo».
    if _cerca(tokens, ("qued",), ("con",), ventana=2):
        conceptos.add("filtro_quedarse")
    # -- Relaciones: estructura, no frases. --
    # Parte de cada cien: de cada cien o tanto por ciento con un
    # origen del que viene, sale o al que corresponde. Sin origen
    # («de cada cien clientes, cuantos repiten») es proporcion.
    de_cada_cien = _cerca(tokens, ("cada",), ("cien", "100"),
                          ventana=1) or _cerca(
                              tokens, ("tanto",), ("ciento",),
                              ventana=2)
    # Porcentaje/tanto por ciento del total por grupo: calculo R
    # de agrupar, no contar valores. Sin total o sin grupo, la
    # proporcion suelta sigue en frecuencias.
    if ((de_cada_cien or "proporcion" in conceptos)
            and "total" in tokens
            and {"por_grupo", "cada_grupo", "segun_grupo"}
            & conceptos
            and "veces" not in conceptos):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.discard("proporcion_suelta")
    elif de_cada_cien and _cerca(
            tokens, ("vienen", "viene", "proced", "aporta",
                     "corresponde", "salen", "sale", "entran",
                     "entra", "son", "es"),
            dimension, ventana=4):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
    elif de_cada_cien:
        # De cada cien sin origen es una proporcion a secas.
        conceptos.add("cien_proporcion")
    # Atipicos en llano: lo que no pega, encaja o cuadra con el
    # resto o los demas no se une con nada.
    if _cerca(tokens, ("no",), ("peg", "encaj", "cuadr"),
              ventana=2) and _hay_raiz(
                  tokens, ("resto", "demas", "otros", "otras",
                           "normal")):
        conceptos.add("no_encaja_resto")
        conceptos.add("atipico")
    # Lo que no encaja en ningún grupo es el ruido de agrupar por
    # densidad, no un atípico de una columna ni filas con el tipo
    # mal: solo enciende junto a grupo/segmento.
    if _cerca(tokens, ("no", "ningun", "ninguno", "ninguna"),
              ("encaj", "cuadr", "peg"),
              ventana=3) and _cerca(
                  tokens, ("encaj", "cuadr", "peg"),
                  ("grupo", "segmento"), ventana=4):
        conceptos.add("ruido_grupo")
        conceptos.add("grupo")
        conceptos.discard("no_encaja_resto")
    # Futuro estacional: estacion con medida en futuro (raiz de
    # medida y terminacion de futuro) o con la marcha que sigue.
    # Las ventas pasadas de una estacion no son prevision.
    sufijos_futuro = ("aremos", "eremos", "iremos", "aran", "eran",
                      "iran", "are", "ere", "ire", "ara", "era",
                      "ira")
    verbo_futuro_medida = any(
        token.startswith(raiz)
        and token[len(raiz):] in sufijos_futuro
        for token in tokens
        for raiz in ("vend", "factur", "ingres", "gan", "cobr",
                     "gast", "compr"))
    if "estacion" in conceptos and (
            verbo_futuro_medida or "racha" in conceptos
            or "tendencia" in conceptos
            or _hay_raiz(tokens, ("esperar", "espero", "espera",
                                  "cabe", "proxim", "siguient"))):
        conceptos.add("futuro_estacional")
    # Seguir asi es prevision: a este ritmo/como va/seguimos asi
    # con cuanto o medida en futuro, y la medida en futuro con
    # mes con nombre aunque no haya estacion.
    ritmo_sigue = (
        _cerca(tokens, ("seguimos", "seguir", "sigue", "siguen",
                        "continua", "continuamos"),
               ("asi", "ritmo", "va", "vamos"), ventana=3)
        or _cerca(tokens, ("este", "ese"), ("ritmo",), ventana=1)
        or _cerca(tokens, ("como",), ("va", "vamos"), ventana=1))
    if (ritmo_sigue and (verbo_futuro_medida
                         or _hay_raiz(tokens, ("cuant", "vend",
                                               "factur", "ingres",
                                               "cobr", "gan")))
            or (verbo_futuro_medida
                and "mes_nombre" in conceptos)):
        conceptos.add("futuro_estacional")
    # Huecos que sobran e inicial grande: limpiar espacios y
    # poner mayusculas son dos piezas de Trabajo; rellenar es
    # completar el hueco vacio, no quitar el que sobra.
    if (_hay_raiz(tokens, ("huec", "espaci", "blanc"))
            and ("sobrante" in conceptos
                 or _hay_raiz(tokens, ("quit", "recort", "limpi")))):
        conceptos.add("espacios_sobrantes")
    if _cerca(tokens, ("inicial", "primera"),
              ("grande", "mayuscul", "capital"), ventana=3):
        conceptos.add("inicial_grande")
    if "caso" in conceptos or "inicial_grande" in conceptos:
        conceptos.add("caso_mayusculas")
    # Casar dos fuentes: casar cada ingreso, cobro o pago con su
    # factura, pedido o extracto, y el que queda suelto. «La
    # casa» como negocio no casa nada.
    forma_casar = any(token in (
        "casa", "casas", "casar", "casando", "casado", "casada",
        "casados", "casadas") for token in tokens)
    fuente_casar = _hay_raiz(
        tokens, ("factura", "extracto", "banco", "ingreso",
                 "cobro", "pago", "albaran", "pedido"))
    if fuente_casar and (
            (forma_casar and _hay_raiz(
                tokens, ("con", "su", "sus", "cada", "suelto",
                         "suelta", "sin")))
            or _hay_raiz(tokens, ("suelto", "suelta"))):
        conceptos.add("conciliar_dos")
    # Valor central: la mediana sin su nombre. Por grupo es
    # calculo R; sin grupo, resumen de una columna. Un almacen
    # central a secas no es calculo.
    medida_central = ("valor", "cifra", "importe", "ticket",
                      "gasto", "dato", "precio", "compra")
    ni_extremos = (
        "ni" in tokens
        and _hay_raiz(tokens, ("mayor", "menor", "alto", "bajo",
                               "grande", "pequeno")))
    if (_cerca(tokens, medida_central,
               ("central", "centro", "medio", "tipic"), ventana=3)
            or _cerca(tokens, ("centro", "medio", "tipic"),
                      medida_central, ventana=3)
            or (ni_extremos
                and (_hay_raiz(tokens, medida_central)
                     or {"por_grupo", "cada_grupo",
                         "segun_grupo"} & conceptos))):
        conceptos.add("valor_central")
        conceptos.add("calculo")
        # El grupo es estructural (por/cada/segun + dimension);
        # un «por» suelto («sin separar por nada») no agrupa.
        if {"por_grupo", "cada_grupo", "segun_grupo"} & conceptos:
            conceptos.add("valor_central_grupo")
            conceptos.add("calculo_grupo")
        # Mayor/menor negados con «ni... ni» no ordenan nada:
        # nombran los extremos que la cifra central no es.
        conceptos.discard("direccion_orden")
    # Margen que queda entre cobro y coste, contado en porcentaje
    # o sin el: la calculadora, en Trabajo. El resto tambien
    # sobrevive, aguanta, resta o permanece tras pagar la
    # mercancia, el genero o a proveedores, y tambien es la parte
    # del ingreso que se va en ese coste. El porcentaje que llega
    # tarde, el de clientes que sobrevive o el pendiente de cobro
    # no traen ingreso y coste a la vez.
    coste_noun = _hay_raiz(
        tokens, ("mercancia", "genero", "proveedor", "producto",
                 "material"))
    lado_coste = _hay_raiz(tokens, ("cuest", "cost", "gast")) or (
        _hay_raiz(tokens, ("pagar", "pagando", "pagada", "pagado",
                           "descont"))
        and (coste_noun or _hay_raiz(tokens, ("coste",)))) or (
        _hay_raiz(tokens, ("mercancia", "genero")))
    resto_ingreso = _hay_raiz(
        tokens, ("queda", "quedan", "limpio", "benefici", "margen",
                 "sobreviv", "aguant", "resist", "resta",
                 "permanec", "conserv", "sobra")) or _cerca(
                     tokens, ("va", "llev", "come"), ("en",),
                     ventana=1)
    if (resto_ingreso
            and _hay_raiz(tokens, ("cobr", "vend", "factur",
                                   "ingres", "precio", "entra",
                                   "entran", "dinero"))
            and lado_coste
            and ("proporcion" in conceptos or de_cada_cien
                 or "entre" in tokens or "parte" in tokens
                 or _hay_raiz(tokens, ("tras", "despues",
                                        "descont", "vez")))):
        conceptos.add("margen_queda")
    # Veces y peso: cuantas veces aparece cada valor y que peso
    # o parte tiene es contar valores y proporciones.
    if (("veces" in conceptos
         or _hay_raiz(tokens, ("aparec", "sale", "salen")))
            and "cada" in conceptos
            and ("peso" in conceptos or "parte" in tokens
                 or "proporcion" in conceptos)):
        conceptos.add("veces_peso")
    # Pinta barras o grafico: la forma grafica manda sobre la
    # agrupacion que la tarea trae de paso (por sede, ventas).
    if _hay_raiz(tokens, ("barra", "barras", "grafic", "histogram")) or (
            _hay_raiz(tokens, ("pinta", "pinte", "dibuj", "mostr",
                                "muestr", "pon", "poner", "ver",
                                "represent"))
            and _hay_raiz(tokens, ("linea", "barra", "barras", "grafic",
                                   "tarta", "sectores"))):
        conceptos.add("grafico_forma")
    # -- Relaciones: estructura, no frases. --
    # Pintar en columnas: la columna es forma grafica solo con
    # verbo de pintar y una medida o grupo que pintar; pasar
    # columnas a filas no pinta nada.
    if (_hay_raiz(tokens, ("pinta", "pinte", "dibuj", "mostr",
                           "muestr", "represent", "pon", "poner"))
            and _hay_raiz(tokens, ("columna",))
            and (_hay_raiz(tokens, ("vend", "vent", "gast",
                                    "importe", "factur", "ingres",
                                    "compr", "pedido"))
                 or {"por_grupo", "cada_grupo",
                     "segun_grupo"} & conceptos)):
        conceptos.add("grafico_forma")
    # Rellenar escribiendo el valor que falta: donde falte, no
    # venga o este vacio, escribe/pon/deja un valor. Avisar de
    # que falta sin escribir valor es calidad, no rellenar.
    hueco_dato = (
        _hay_raiz(tokens, ("falt", "vaci", "blanc", "huec"))
        or _cerca(tokens, ("no",),
                  ("hay", "venga", "viene", "tenga", "traiga",
                   "este", "haya"), ventana=2))
    if hueco_dato and _hay_raiz(
            tokens, ("escrib", "pon", "poner", "deja", "rellen",
                     "complet", "mete", "apunta")):
        conceptos.add("rellenar_escribe")
    # Repetidos dejando uno: el repetido es adjetivo de filas o
    # clientes y se deja uno de cada; repetir pasos es otra cosa.
    if (("repetido" in conceptos or "duplicado" in conceptos
         or "dos_veces" in conceptos)
            and (_hay_raiz(tokens, ("fila", "linea", "registro"))
                 or _cerca(tokens, ("deja", "qued", "quedate"),
                           ("uno", "una", "solo", "sola"),
                           ventana=3)
                 or _hay_raiz(tokens, ("sobr",)))):
        conceptos.add("repetidos_deja_uno")
        conceptos.add("repetidas_fila")
    # Aviso de dato malo: avisame/dime/mira si viene a cero, en
    # blanco, en negativo, sin su campo o no lo trae. Sin aviso,
    # dejar solo los sin vendedor es filtrar y su porcentaje,
    # frecuencias.
    aviso_calidad = _hay_raiz(
        tokens, ("avis", "dime", "senala", "detect")) or _cerca(
            tokens, ("mira", "comprueba", "revisa"), ("si",),
            ventana=2)
    dato_malo = (
        _hay_raiz(tokens, ("cero", "negativ", "blanc", "vaci",
                           "falt", "nulo"))
        or _cerca(tokens, ("sin",),
                  dimension + ("fecha", "telefono", "correo",
                               "direccion", "nombre", "campo",
                               "dato"), ventana=2)
        # «No tiene pareja» es filas sin pareja, no dato malo:
        # el no tener solo es calidad si lo que falta es un
        # campo o dimension (vendedor, ciudad, fecha...).
        or any(tokens[i] == "no"
               and i + 1 < len(tokens)
               and _hay_raiz(tokens[i + 1:i + 2],
                             ("tenga", "traiga", "venga", "haya",
                              "tiene", "trae"))
               and _hay_raiz(tokens[i + 2:i + 5],
                             dimension + ("fecha", "telefono",
                                          "correo", "nombre",
                                          "campo", "dato",
                                          "cantidad", "importe"))
               for i in range(len(tokens))))
    if aviso_calidad and dato_malo:
        conceptos.add("calidad_aviso")
    # Dos versiones con resultado: nueva/actual frente a
    # antigua/anterior/vieja y cuantos compran o se registran.
    # Sin resultado, nueva/antigua ordena por fecha.
    polos_version = (
        _hay_raiz(tokens, ("nueva", "nuevo", "actual"))
        and _hay_raiz(tokens, ("antigua", "antiguo", "anterior",
                               "vieja", "viejo")))
    resultado_ab = _hay_raiz(
        tokens, ("compr", "registr", "convier", "convert",
                 "apunt", "suscrib", "contrat", "vend"))
    if polos_version and resultado_ab and (
            "version" in conceptos
            or _hay_raiz(tokens, ("frente", "contra", "compar"))):
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
        conceptos.discard("direccion_orden")
    # -- Relaciones: estructura, no frases. --
    # Dos etiquetas de version (A y B, 1 y 2, primera y segunda)
    # con resultado de compra/pago/registro es A/B, tambien
    # contado de cada cien. Sin resultado no se decide.
    etiquetas_version = (
        ("a" in tokens and "b" in tokens)
        or ("1" in tokens and "2" in tokens)
        or (_hay_raiz(tokens, ("primera", "primer"))
            and _hay_raiz(tokens, ("segunda", "segundo"))))
    if ("version" in conceptos and etiquetas_version
            and _hay_raiz(tokens, ("compr", "pag", "registr",
                                   "convier", "convert", "apunt",
                                   "suscrib", "contrat", "acab"))):
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
    # No aparecer en la otra fuente es filas sin pareja: no
    # aparece/figura/consta/esta en el extracto, el banco, la
    # otra tabla o lista, o queda sin pareja/correspondencia.
    fuente_otra = _hay_raiz(
        tokens, ("extracto", "banco", "factura", "albaran",
                 "sistema")) or "otra_tabla" in conceptos or _cerca(
                     tokens, ("otra", "otro"),
                     ("tabla", "lista", "hoja", "fichero", "base",
                      "sistema"), ventana=2)
    no_aparece = _cerca(
        tokens, ("no",),
        ("aparec", "figur", "consta", "esta", "estan", "sale",
         "salen", "viene", "vienen"), ventana=2)
    sin_pareja_llano = (
        (no_aparece and fuente_otra)
        or _cerca(tokens, ("sin",),
                  ("pareja", "correspondencia", "casar", "cruce"),
                  ventana=2)
        or ("pareja" in conceptos
            and _hay_raiz(tokens, ("no", "sin", "falta"))))
    if sin_pareja_llano:
        conceptos.add("sin_pareja_llano")
    # Covariacion en el mismo sentido: dos subidas o dos
    # bajadas (cuando sube X, sube Y) es relacion, como
    # sube+baja. Una sola subida no relaciona nada.
    subidas = sum(1 for token in tokens if _hay_raiz(
        [token], ("sube", "suben", "subi", "subir", "aument",
                  "crec", "encarec")))
    bajadas = sum(1 for token in tokens if _hay_raiz(
        [token], ("baja", "bajan", "bajar", "disminu", "descend",
                  "abarat", "cae", "caen")))
    if subidas >= 2 or bajadas >= 2:
        conceptos.add("covaria_mismo_sentido")
    # Lo que se repite en texto libre es contar palabras:
    # resenas, comentarios u opiniones con lo que se repite,
    # aparece o se dice mas. Contar resenas por cliente, no.
    fuente_texto = _hay_raiz(
        tokens, ("resena", "comentari", "opinion", "valoracion"))
    if fuente_texto and _hay_raiz(
            tokens, ("repit", "aparec", "frecuent", "dice",
                     "dicen", "palabr", "termin")):
        conceptos.add("palabras_texto")
    # -- Relaciones: estructura, no frases. --
    # Primeras filas: primeras/primeros junto a filas, registros
    # o lineas, numero de filas que uno se queda o muestra, o
    # muestra de filas para probar. Los N que mas venden, sin
    # decir filas, siguen en ranking.
    filas_noun = ("fila", "registro", "linea")
    primeras = ("primera", "primeras", "primeros", "primer")
    if ((_cerca(tokens, primeras, filas_noun, ventana=3)
         or _cerca(tokens, filas_noun, primeras, ventana=3))
            or ("numero" in conceptos
                and _hay_raiz(tokens, filas_noun)
                and _hay_raiz(tokens, ("qued", "mostr", "deja",
                                       "tomar", "toma", "ver")))
            or _cerca(tokens, ("muestra",), filas_noun, ventana=3)
            or (_hay_raiz(tokens, ("probar", "prueba"))
                and _hay_raiz(tokens, ("pocas", "pocos"))
                and _hay_raiz(tokens, filas_noun))):
        conceptos.add("primeras_filas")
    # Estar en una fuente y no en la otra es sin pareja: no
    # aparecer/figurar/estar/salir en la otra fuente de datos
    # (ventas, pedidos, cobros, inventario, catalogo...) y el
    # contraste estar en mi lista pero no aparecer.
    fuente_datos = ("venta", "pedido", "cobro", "factura",
                    "cliente", "inventario", "catalogo", "censo",
                    "listado", "registro", "almacen", "extracto",
                    "banco", "sistema", "lista", "tabla", "hoja",
                    "fichero", "base")
    if no_aparece and (
            _cerca(tokens, ("en",), fuente_datos, ventana=3)
            or _cerca(tokens, ("en",),
                      ("lista", "tabla", "hoja", "fichero",
                       "censo", "catalogo"), ventana=2)):
        conceptos.add("sin_pareja_llano")
    # Renombrar o elegir columnas: renombrar/rebautizar columna
    # o campo, cambiar o poner otro nombre a la columna, que el
    # campo se llame, elegir que columnas quedan y su orden.
    # Cambiar el tipo y renombrar el proyecto son otra cosa.
    if ((_hay_raiz(tokens, ("renombr", "rebautiz"))
         and "columna" in conceptos)
            or ("nombre" in conceptos and "columna" in conceptos
                and _hay_raiz(tokens, ("cambi", "pon", "otro",
                                       "nuevo", "nueva")))
            or ("columna" in conceptos
                and _cerca(tokens, ("se",), ("llame", "llama"),
                           ventana=1))
            or (_hay_raiz(tokens, ("eleg", "escog", "seleccion"))
                and _hay_raiz(tokens, ("columna",))
                and _hay_raiz(tokens, ("quedan", "quede",
                                       "orden", "nombre")))):
        conceptos.add("renombrar_columna")
    # Parte de la fecha: sacar/extraer/quedarse con ano, mes,
    # dia o trimestre de una fecha, el mes de la fecha, separar
    # la fecha en partes. Ventas por mes agrupa y sumar meses a
    # una fecha calcula con fechas.
    partes_fecha = ("ano", "mes", "meses", "dia", "dias",
                    "trimestre", "semestre")
    parte_de_fecha = any(
        _hay_raiz([token], partes_fecha)
        and i + 1 < len(tokens) and tokens[i + 1] == "de"
        and _hay_raiz(tokens[i + 2:i + 4], ("fecha",))
        for i, token in enumerate(tokens))
    if _hay_raiz(tokens, ("fecha",)) and _hay_raiz(
            tokens, partes_fecha) and (
            _hay_raiz(tokens, ("sacar", "saca", "extra",
                               "qued", "obten", "separ"))
            or parte_de_fecha
            or _cerca(tokens, ("parte",), ("fecha",), ventana=3)):
        conceptos.add("parte_fecha")
    # Peso de cada grupo en el total es calculo R, como la parte
    # del total. Con veces es contar valores y proporciones.
    if ("peso" in conceptos and "veces" not in conceptos
            and not _hay_raiz(tokens, ("recuento", "recuentos"))
            and _hay_raiz(tokens, ("total", "conjunto", "global"))
            and {"por_grupo", "cada_grupo", "segun_grupo"}
            & conceptos):
        conceptos.add("peso_total")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.discard("proporcion_suelta")
    # Componentes es PCA: componentes principales, resumir o
    # reducir muchas columnas/variables/preguntas en pocas
    # componentes o dimensiones, dimensiones ocultas.
    if ("pca" in tokens
            or (_hay_raiz(tokens, ("componente",))
                and _hay_raiz(tokens, ("principal", "resum",
                                       "pocas", "pocos",
                                       "encuesta", "columna",
                                       "variable", "pregunta",
                                       "analisis", "reduc")))
            or (_hay_raiz(tokens, ("dimension",))
                and _hay_raiz(tokens, ("oculta", "oculto",
                                       "encuesta")))
            or (_hay_raiz(tokens, ("reduc", "resum"))
                and _hay_raiz(tokens, ("columna", "variable",
                                       "pregunta"))
                and _hay_raiz(tokens, ("pocas", "pocos",
                                       "dimension",
                                       "componente", "factor")))):
        conceptos.add("componentes_pca")
    # Digitos manipulados es Benford: primeros digitos de
    # importes o cifras que parecen manipulados, inventados o
    # maquillados. Parecen no segmenta nada por si solo.
    if ((_hay_raiz(tokens, ("digit",))
         and _hay_raiz(tokens, ("manipulad", "inventad",
                                "maquillad", "importe", "cifra",
                                "factura")))
            or (_hay_raiz(tokens, ("manipulad", "maquillad",
                                   "inventad"))
                and _hay_raiz(tokens, ("importe", "cifra",
                                       "factura", "numero")))):
        conceptos.add("digitos_manipulados")
    # Tabla cruzada o cruzar categorias con asociacion es
    # contingencia. Cruzar por codigo sigue uniendo tablas.
    if (_cerca(tokens, ("tabla",), ("cruzada", "cruzado"),
               ventana=1)
            or (_hay_raiz(tokens, ("cruz",))
                and _hay_raiz(tokens, ("asociac", "asociad",
                                       "depend", "categori",
                                       "contingencia", "chi")))):
        conceptos.add("tabla_cruzada")
    # Tiempo hasta un suceso es supervivencia: cuanto pasa,
    # tarda o dura hasta que algo falla, se averia, se funde,
    # se va o se da de baja. Dias entre pedido y entrega
    # calcula con fechas; la probabilidad de baja, logistica.
    suceso = ("fall", "averi", "fund", "romp", "abandon",
              "muere", "morir", "irse", "marcharse")
    baja_suceso = _cerca(tokens, ("da", "dan", "darse", "dar",
                                  "de", "la"), ("baja",),
                         ventana=2) and _hay_raiz(
                             tokens, ("hasta", "tarda", "tiempo",
                                      "dura", "pasa"))
    if ((_hay_raiz(tokens, suceso) or baja_suceso)
            and _hay_raiz(tokens, ("hasta", "tarda", "dura",
                                   "tiempo", "pasa"))):
        conceptos.add("tiempo_hasta_suceso")
    # Cuantos necesito para detectar es potencia: tamano de
    # muestra necesario, cuantos encuestar para notar un
    # cambio o diferencia, potencia para detectar un efecto.
    # La muestra de auditoria es otra pieza.
    if "auditoria" not in conceptos and (
            (_hay_raiz(tokens, ("tamano",))
             and "muestra" in conceptos)
            or ("muestra" in conceptos
                and _hay_raiz(tokens, ("necesari", "necesito",
                                       "necesitamos",
                                       "muestral")))
            or (_hay_raiz(tokens, ("potencia",))
                and _hay_raiz(tokens, ("detect", "efecto",
                                       "muestra", "estadistic")))
            or (_hay_raiz(tokens, ("cuant", "necesito",
                                   "necesitamos", "encuest",
                                   "entrevist"))
                and _hay_raiz(tokens, ("detect", "notar",
                                       "notarlo"))
                and _hay_raiz(tokens, ("diferencia", "efecto",
                                       "cambio")))):
        conceptos.add("tamano_muestra")
    # Rendimiento por unidad y medida dividida entre plantilla
    # u horas es la calculadora, en Trabajo: no se decide
    # banco y «por empleado» no agrupa. Total por empleado
    # agrupa en Trabajo y ticket medio, calculo R.
    unidades_persona = ("unidad", "empleado", "trabajador",
                        "persona", "hora", "turno", "plantilla",
                        "maquina", "operario")
    if ("rendimiento" in conceptos
            and _cerca(tokens, ("por", "cada"),
                       unidades_persona, ventana=2)):
        conceptos.add("rendimiento_unidad")
    if (_hay_raiz(tokens, ("divid",))
            and "entre" in tokens
            and _hay_raiz(tokens, unidades_persona)):
        conceptos.add("division_unidad")
    # -- Relaciones: perfil para toda pieza
    # viva, conceptos generales de operaciones corrientes. --
    filas_noun_1 = ("fila", "linea", "registro")
    fuera_verbo = ("quit", "elimin", "borr", "suprim", "descart",
                   "fuera", "saca", "sacar")
    # Buscar y reemplazar: sustituir un texto por otro en toda
    # la columna. Cambiar el tipo no sustituye texto por texto.
    if (_hay_raiz(tokens, ("reemplaz", "sustitu"))
            or (_hay_raiz(tokens, ("cambi",))
                and _hay_raiz(tokens, ("veces", "pone", "ponga",
                                       "aparicion"))
                and "por" in tokens)
            or (_hay_raiz(tokens, ("buscar",))
                and _hay_raiz(tokens, ("reemplaz",)))):
        conceptos.add("buscar_reemplazar")
    # Blancos y huecos: filas totalmente en blanco fuera son
    # filas vacias; filas con algun hueco en las columnas
    # marcadas fuera son incompletas, lo contrario de rellenar.
    if (_hay_raiz(tokens, fuera_verbo)
            and _hay_raiz(tokens, filas_noun_1)
            and (_cerca(tokens, ("totalmente", "completamente",
                                 "enteras", "enteros"),
                        ("blanc", "vaci"), ventana=2)
                 or _cerca(tokens, ("sin",), ("ningun", "dato",
                                              "datos"), ventana=2)
                 or _cerca(tokens, filas_noun_1, ("vacias", "vacia",
                                                 "vacios", "vacio",
                                                 "blanco"),
                           ventana=3))):
        conceptos.add("filas_en_blanco")
    if (_hay_raiz(tokens, fuera_verbo)
            and _hay_raiz(tokens, filas_noun_1)
            and not _hay_raiz(tokens, ("rellen", "complet"))
            and (_hay_raiz(tokens, ("incompleta", "incompletas",
                                    "incompleto"))
                 or _cerca(tokens, ("algun", "alguna", "celda",
                                    "celdas"),
                           ("huec", "vaci", "blanc"), ventana=3)
                 or (_hay_raiz(tokens, ("huec",))
                     and "columna" in conceptos)
                 or _cerca(tokens, ("falta", "faltan", "falte"),
                           ("correo", "ciudad", "nombre", "fecha",
                            "telefono", "direccion", "cliente",
                            "campo", "dato"), ventana=3))):
        conceptos.add("filas_incompletas")
    # Tildes: quitar acentos es su pieza, no limpiar espacios
    # ni unir tablas para cruzar nombres.
    if _hay_raiz(tokens, ("tilde", "acent", "dieresis",
                          "diacritic")):
        conceptos.add("quitar_acentos")
    # Errores: ver las apartadas y su motivo, o descartarlas.
    if ((_hay_raiz(tokens, ("ver", "ensen", "mostr", "muestr",
                            "mirar", "mira"))
         and _hay_raiz(tokens, ("apartad", "error", "fallaron",
                                "fallo", "motivo")))
            or _cerca(tokens, ("filas",), ("apartadas",),
                      ventana=2)):
        conceptos.add("ver_errores")
    if (_hay_raiz(tokens, fuera_verbo)
            and _hay_raiz(tokens, filas_noun_1)
            and (_hay_raiz(tokens, ("error",))
                 or (_cerca(tokens, ("no",), ("encaj",), ventana=1)
                     and _hay_raiz(tokens, ("tipo",))))):
        conceptos.add("quitar_errores")
    # Comprobar formato o documento es comprobar datos; reglas
    # de negocio y rango son comprobar calidad.
    if (_hay_raiz(tokens, ("comprob", "comprueb", "valid",
                           "verific", "revis"))
            and _hay_raiz(tokens, ("formato", "documento", "correo",
                                   "dni", "nie", "nif", "cif",
                                   "iban", "telefono"))):
        conceptos.add("comprobar_formato")
    # Sin pareja contado como no haber comprado, pagado o
    # pedido nada en la otra fuente de datos.
    if (_cerca(tokens, ("no",), ("han", "ha", "hayan", "haya"),
               ventana=1)
            and _hay_raiz(tokens, ("comprad", "pagad", "pedido",
                                   "cobrad", "vendid", "hecho",
                                   "realizad"))
            and _cerca(tokens, ("en",), fuente_datos, ventana=3)):
        conceptos.add("sin_pareja_llano")
    # Volcar en la plantilla o tabla destino colocando cada
    # dato en su columna. Apilar una debajo de otra es otra.
    if ((_hay_raiz(tokens, ("volc", "vuelc", "mape"))
         and _hay_raiz(tokens, ("tabla", "plantilla", "destino",
                                "fila", "apunte", "columna")))
            or (_hay_raiz(tokens, ("coloc", "encaj"))
                and _hay_raiz(tokens, ("plantilla", "destino"))
                and "columna" in conceptos)):
        conceptos.add("volcar_destino")
    # Eliminar una columna y duplicar la tabla son sus piezas;
    # quitar repetidos deja una fila de cada repetida.
    if (_cerca(tokens, ("elimin", "borr", "quit", "suprim"),
               ("columna", "campo"), ventana=3)
            and "columna_nueva" not in conceptos
            and not _hay_raiz(tokens, filas_noun_1)):
        conceptos.add("eliminar_columna")
    if ((_hay_raiz(tokens, ("duplic", "clon", "copi"))
         and _hay_raiz(tokens, ("tabla",)))
            or (_hay_raiz(tokens, ("copia", "copiar"))
                and _hay_raiz(tokens, ("rama", "probar")))):
        conceptos.add("duplicar_tabla")
    # Redondear a decimales, numerar filas y convertir
    # unidades de la misma familia: oficio de Trabajo.
    if (_hay_raiz(tokens, ("redonde",))
            or (_hay_raiz(tokens, ("decimal",))
                and _hay_raiz(tokens, ("deja", "pon", "poner",
                                       "qued", "dos", "sin")))):
        conceptos.add("redondear")
    if ((_hay_raiz(tokens, ("numer",))
         and _hay_raiz(tokens, filas_noun_1 + ("correlativ",)))
            or _cerca(tokens, ("numero",), ("correlativo",
                                            "correlativa"),
                      ventana=2)
            or ("1" in tokens and "2" in tokens and "3" in tokens
                and _hay_raiz(tokens, filas_noun_1))):
        conceptos.add("numerar_filas")
    unidades_noun = ("kilo", "gramo", "litro", "metro",
                     "hectarea", "minuto", "kilovat", "tonelada",
                     "centimetro", "milimetro", "unidad")
    if ((_hay_raiz(tokens, ("unidad", "unidades"))
         and _hay_raiz(tokens, ("convert", "convier", "pasa",
                                "pasar", "cambi")))
            or (sum(1 for t in tokens
                    if _hay_raiz([t], unidades_noun)) >= 2
                and _hay_raiz(tokens, ("pasa", "pasar", "convert",
                                       "convier")))):
        conceptos.add("convertir_unidades")
    # Columna segun condicion: si pasa algo marca o etiqueta
    # una cosa y si no otra, en una columna. No es filtrar ni
    # la calculadora, y predecir con reglas es el arbol.
    if (("si" in tokens
         and _hay_raiz(tokens, ("marca", "etiqueta", "etiquet",
                                "pon", "poner", "escribe",
                                "clasifica"))
         and (_cerca(tokens, ("si",), ("no",), ventana=1)
              or "columna" in conceptos))
            or _cerca(tokens, ("columna",), ("condicion",),
                      ventana=2)
            or (_hay_raiz(tokens, ("regla",))
                and _cerca(tokens, ("si",), ("entonces",),
                           ventana=3))):
        conceptos.add("columna_condicion")
    # Juntar en una celda los textos de cada grupo es medida
    # clasica de agrupar; unir columnas junta columnas de la
    # misma fila en una sola; partir un texto por un separador
    # es dividir, y quedarse con una parte, la suya.
    if (_hay_raiz(tokens, ("junt", "unir", "une", "pega"))
            and _hay_raiz(tokens, ("celda",))):
        conceptos.add("juntar_en_celda")
    if ("juntar_en_celda" not in conceptos
            and _hay_raiz(tokens, ("junt", "unir", "une", "pega",
                                   "peg", "concaten"))
            and (_hay_raiz(tokens, ("columna", "columnas"))
                 or _cerca(tokens, ("una", "un"), ("sola", "solo"),
                           ventana=1))):
        conceptos.add("unir_textos")
        conceptos.add("unir_columnas")
    if (_hay_raiz(tokens, ("part", "divid", "separ"))
            and _hay_raiz(tokens, ("direccion", "columna",
                                   "texto", "nombre", "apellido"))
            and _hay_raiz(tokens, ("coma", "espacio", "separador",
                                   "guion", "dos", "calle",
                                   "ciudad", "apellido"))):
        conceptos.add("partir_texto")
    if ((_cerca(tokens, ("antes", "despues"), ("de",), ventana=1)
         and _hay_raiz(tokens, ("arroba", "separador", "guion",
                                "coma", "correo", "dominio")))
            or _cerca(tokens, ("primeras", "ultimas"),
                      ("letra", "caracter"), ventana=2)
            or _cerca(tokens, ("parte",), ("texto",), ventana=2)):
        conceptos.add("parte_del_texto")
    # Filas y columnas que se giran: cada una es su pieza, no
    # conversion A/B, ni cambiar el tipo, ni agrupar a secas.
    pos_columna = _posiciones(tokens, ("columna", "columnas"))
    pos_fila = _posiciones(tokens, ("fila", "filas"))
    if (_hay_raiz(tokens, ("despivot", "unpivot"))
            or (pos_columna and pos_fila
                and pos_columna[0] < pos_fila[0]
                and _hay_raiz(tokens, ("convert", "convier",
                                       "pasa", "pasar",
                                       "convierte")))):
        conceptos.add("columnas_a_filas")
    if (_hay_raiz(tokens, ("pivot",))
            or _cerca(tokens, ("tabla",), ("dinamica",), ventana=1)
            or (pos_fila and pos_columna
                and pos_fila[0] < pos_columna[0]
                and _cerca(tokens, ("fila", "filas"), ("a",),
                           ventana=1))
            or _cerca(tokens, ("propia", "propio"), ("columna",),
                      ventana=1)):
        conceptos.add("filas_a_columnas")
    # Ultima ficha de cada grupo y elegir que columnas se
    # quedan al renombrar: no es filtrar por una condicion.
    if (((_hay_raiz(tokens, ("ultima", "ultimo"))
          and _hay_raiz(tokens, ("ficha", "fila", "registro",
                                 "pedido", "foto")))
         or (_hay_raiz(tokens, ("reciente",))
             and _hay_raiz(tokens, ("ficha", "fila", "registro",
                                    "pedido", "foto"))
             and "cada" in conceptos))
            and "direccion_orden" not in conceptos):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
    if ("renombrar_columna" in conceptos
            and _hay_raiz(tokens, ("solo", "sola", "qued"))):
        conceptos.add("elegir_columnas")
    # Extremo de cada grupo: maximo, minimo, mas alto o mas
    # bajo por categoria es agrupacion clasica de Trabajo.
    if ((_hay_raiz(tokens, ("maximo", "minimo", "alto", "alta",
                            "bajo", "baja"))
         or _cerca(tokens, ("mas",), ("alto", "bajo", "mayor",
                                      "menor"), ventana=1))
            and ({"por_grupo", "cada_grupo", "segun_grupo"}
                 & conceptos
                 or _cerca(tokens, ("cada", "por"),
                           dimension + _DIMENSION_TRAS_POR,
                           ventana=3))):
        conceptos.add("extremo_grupo")
    # Traer un dato desde otra fuente sin duplicar ni
    # multiplicar filas es buscar en otra tabla. Los parecidos
    # y el valor vigente en la fecha son sus piezas.
    if ("parecido" not in conceptos
            and "vigente" not in conceptos
            and ((_hay_raiz(tokens, ("trae", "traer", "traig"))
                  and _hay_raiz(tokens, ("telefono", "precio",
                                         "nombre", "direccion",
                                         "correo", "dato",
                                         "columna"))
                  and _hay_raiz(tokens, ("desde", "agenda",
                                         "catalogo", "lista",
                                         "tabla", "hoja",
                                         "fichero")))
                 or (_hay_raiz(tokens, ("sin",))
                     and _hay_raiz(tokens, ("duplic", "dupliqu", "multiplic", "multipliqu"))
                     and _hay_raiz(tokens, ("trae", "traer",
                                            "buscar", "busca"))))):
        conceptos.add("traer_dato")
    # Coste de receta o escandallo, repartir un gasto comun y
    # falta por cobrar frente a lo esperado: sus piezas, hoy
    # en Trabajo, con su destino declarado.
    if (_hay_raiz(tokens, ("escandallo",))
            or ((_hay_raiz(tokens, ("coste", "cuesta", "cuestan",
                                    "costo"))
                 or _hay_raiz(tokens, ("ingrediente",
                                        "subreceta")))
                and _hay_raiz(tokens, ("receta", "plato",
                                       "ingrediente",
                                       "subreceta")))):
        conceptos.add("coste_receta")
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"dimension", "tras_por", "filas_noun_1"}
        }
    )
