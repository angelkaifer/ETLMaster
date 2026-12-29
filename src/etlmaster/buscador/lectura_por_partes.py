"""Lectura de la frase por partes: qué, sobre qué y con qué condición.

La frase se lee por huecos, como una persona: la acción afirmada, el
objeto, la condición y la negación con veto. De los huecos salen
conceptos de estructura y solo entran piezas compatibles con todos
los huecos; la medida decide el banco.
"""

from .veto_negaciones import _cabezas_negadas

__all__ = [
    "_compatible_medida",
    "_leer_frase_por_partes",
]


def _leer_frase_por_partes(
        tokens: list[str],
        conceptos: set[str]) -> tuple[dict, set[str], set[str]]:
    """Lee la frase por huecos, como una persona.

    Qué quiere hacer (la acción afirmada, no cualquier verbo
    que aparezca), sobre qué (columna, fila, texto, grupo,
    tabla, celda…), con qué condición (por grupo, por
    tramos, dirección, antes/después…) y qué niega (la
    negación veta). De los huecos salen conceptos de
    estructura: la misma tarea contada con otras palabras
    rellena los mismos huecos. Lo negado no rellena ningún
    hueco afirmado: su cabeza sale de la lectura afirmada.
    Cuando los huecos deciden, los conceptos de paso que
    los contradicen (el aviso de la cláusula de al lado,
    el reparto que solo nombra la ruta, el vencimiento
    que es el resultado y no la tarea) se descartan: la
    acción afirmada manda sobre la palabra suelta.
    """
    negadas = _cabezas_negadas(tokens)
    posiciones_negadas = {posicion for posicion, _ in negadas}
    afirmados = [token for i, token in enumerate(tokens)
                 if i not in posiciones_negadas]

    def hay(raices, toks=afirmados):
        return any(token.startswith(raiz)
                   for token in toks for raiz in raices)

    def secuencia(*palabras):
        return any(tokens[i:i + len(palabras)] == list(palabras)
                   for i in range(len(tokens) - len(palabras) + 1))

    slot: set[str] = set()
    descartados: set[str] = set()

    def vetado_previo(indice, ventana=3):
        # «descarta la moderación», «sin reglas»: el veto
        # va justo antes del nombre y la cabeza negada no
        # siempre lo recoge; la técnica descartada no
        # rellena ningún hueco afirmado.
        return any(
            token in ("sin", "descarta", "descartar",
                      "olvida", "evita", "evitar")
            for token in tokens[max(0, indice - ventana):indice])

    def hay_sin_veto(raices):
        return any(
            token.startswith(raiz) and not vetado_previo(i)
            for i, token in enumerate(tokens)
            if i not in posiciones_negadas
            for raiz in raices)
    # Condición imposible señalada: marcar donde una fecha
    # va antes que otra, un precio negativo, algo que «no
    # puede ser» es comprobar la calidad con una regla, no
    # filtrar ni calcular fechas.
    # Las reglas negadas («sin aplicar mis reglas de
    # calidad») no rellenan el hueco: la regla dentro del
    # alcance de la cabeza negada no cuenta como afirmada.
    regla_afirmada = any(
        token.startswith("regla")
        and i not in posiciones_negadas
        and not vetado_previo(i, ventana=4)
        and not any(
            posicion < i <= posicion + 4
            for posicion in posiciones_negadas)
        for i, token in enumerate(tokens))
    if (hay(("marca", "senal", "comprueb", "comprob", "revis",
             "detect", "verific"))
            and (hay(("anterior", "posterior", "negativ",
                      "imposible")) or regla_afirmada)) \
            or secuencia("no", "puede") \
            or secuencia("no", "deberia") \
            or hay(("imposible",)):
        slot.add("calidad_regla")
    # Completar cada fila con datos que están en otra tabla
    # es unir tablas por su clave; traer un dato buscando
    # en otra lista es otra pieza y no entra aquí.
    if any(token in ("completa", "completar", "completando",
                     "completame", "completas")
           for token in afirmados) and any(
            token in ("tabla", "tablas", "lista", "listas",
                      "fichero", "archivo")
            for token in afirmados):
        slot.update({"unir_tablas_llano", "otra_tabla"})
    # Lo esperado que no tiene su pareja: deberían haber
    # pagado y no consta cobro, ingreso o registro.
    if (hay(("deberia", "deberian"))
            and hay(("cobro", "pago", "ingreso", "cuota",
                     "pareja"))) or (
            hay(("esperad",))
            and hay(("consta", "aparece", "pareja"))):
        slot.add("sin_pareja_llano")
    # Operar con valores concretos y dejar el resultado en
    # una celda concreta no crea una columna: modifica el
    # valor de esa celda.
    if hay(("celda", "casilla")) and hay(
            ("resultado", "suma", "resta", "multiplic",
             "divid")):
        slot.add("operar_valores")
    # Cruzar dos categorías y contrastar si dependen es
    # contingencia: la medida de asociación decide el banco
    # R, no es unir dos tablas por una clave.
    if hay(("cruz",)) and hay(("depend", "asociad", "contrasta",
                                "contrastar", "relacion")):
        slot.update({"contingencia", "tabla_cruzada",
                     "dependen_categorias"})
    # Partir según la evolución o el comportamiento (quien
    # crece, quien aguanta, quien cae) segmenta por
    # comportamiento; partir por tramos de un valor segmenta
    # por valor. La condición manda, no el verbo partir.
    parte = hay(("parte", "partir", "separa", "separar",
                 "clasific", "divide", "dividir", "segmenta",
                 "segmentar"))
    if parte and hay(("evolucion", "comportamiento")) and hay(
            ("crece", "crecen", "cae", "caen", "aguanta",
             "mantiene", "sube", "baja", "mejora", "empeora")):
        slot.update({"segmentar_comportamiento", "segmentar"})
    elif hay(("parte", "partir", "separa", "separar",
              "divide", "dividir", "segmenta", "segmentar")) \
            and hay(("tramo", "banda", "rango", "nivel")) \
            and not hay(("regla", "entonces")):
        # Clasificar por tramos con reglas si-entonces crea
        # una columna de condición, no segmenta.
        slot.update({"segmentar_valor", "segmentar"})
    # Agrupar los parecidos entre sí es segmentar por
    # parecido, aunque el verbo sea agrupar; si agrupar va
    # negado, su cabeza no está en lo afirmado y no entra.
    if hay(("agrupa", "agrupar", "agruparlos", "agruparlas")) \
            and hay(("parecid", "similar")):
        slot.add("parecido_entre")
    # Restar en cada fila (el peso del envase del peso
    # total de cada saco, para el peso neto) es la
    # calculadora fila a fila: el «total» es un operando
    # de la resta, no la medida de una agrupación, y el
    # peso repetido no cuenta valores ni proporciones.
    # Restar una media o un porcentaje por grupo resume
    # el grupo y no entra aquí.
    # «restaurante» y «días restantes» no restan nada:
    # la resta afirmada es el verbo, no su prefijo.
    verbo_resta = any(
        token.startswith("resta")
        and not token.startswith(("restaur", "restant"))
        for token in afirmados)
    resta_fila = (secuencia("en", "cada")
                  or secuencia("para", "cada")) \
        and verbo_resta and not hay((
        "media", "mediana", "promedio", "porcentaje",
        "grupo", "categoria"))
    if resta_fila:
        slot.update({"resta_fila", "calculo_fila"})
        descartados.update({"veces_peso", "cada_categoria"})
    # Contar o sumar por grupo, sin medida de cálculo, es la
    # agrupación clásica de Trabajo: la medida decide.
    calculo = bool(conceptos & {
        "calculo_grupo", "parte_cien", "valor_central_grupo",
        "intervalo_proporcion"})
    if (hay(("cuenta", "contar", "cuentan", "suma", "sumar",
             "suman"))
            or (hay(("total",)) and not resta_fila)) \
            and hay(("por", "cada", "segun")) \
            and not calculo:
        slot.add("agrupacion_clasica")
    # Operación en cada fila (en cada pedido, resta…): la
    # calculadora fila a fila de Trabajo.
    operacion_fila = any(
        token in ("resta", "restar", "suma", "sumar", "anade")
        or token.startswith(("multiplic", "divid"))
        for token in afirmados)
    if (secuencia("en", "cada") or secuencia("por", "cada")
            or hay(("cada",))) and operacion_fila \
            and not hay(("porcentaje", "media", "mediana")) \
            and "agrupacion_clasica" not in slot:
        # Solo si el «cada» es de fila, no de grupo: «suma
        # por cada tienda» ya es agrupación clásica arriba.
        if secuencia("en", "cada") \
                or secuencia("para", "cada"):
            slot.add("calculo_fila")
    # Cambiar un dato concreto: si la fila se localiza por
    # su clave codificada (factura F-207, código, referencia)
    # opera con valores concretos por clave; si es la ficha
    # o la celda de alguien y se pone el valor nuevo, se
    # corrige esa celda. Cambiar el tipo o el nombre de una
    # columna y cambiar en todas las filas no entra: no hay
    # objeto concreto singular con valor nuevo.
    accion_cambio = hay((
        "cambia", "cambiar", "corrige", "corregir",
        "actualiza", "actualizar", "arregla", "arreglar",
        "modifica", "modificar"))
    objeto_concreto = hay((
        "ficha", "celda", "casilla", "fila", "telefono",
        "correo", "direccion", "importe", "precio"))
    # La clave negada no localiza nada: «no cambiarlo por
    # clave estable» corrige la celda que se ve. La clave
    # dentro del alcance de la cabeza negada no cuenta.
    def en_alcance_negado(indice):
        return any(
            posicion < indice <= posicion + 4
            for posicion in posiciones_negadas)

    clave_codificada = any(
        not en_alcance_negado(i) and (
            token.startswith(("codigo", "referencia",
                              "clave"))
            or (any(c.isalpha() for c in token)
                and any(c.isdigit() for c in token))
            or (token == "numero" and i + 1 < len(tokens)
                and tokens[i + 1].isdigit()
                and (i > 0 and tokens[i - 1] in (
                    "con", "por", "su")
                    or tokens.count("numero") >= 2))
            or (len(token) == 1 and token.isalpha()
                and i + 1 < len(tokens)
                and tokens[i + 1].isdigit()))
        for i, token in enumerate(tokens))
    valor_nuevo = hay(("nuevo", "nueva")) or any(
        token.isdigit() for token in afirmados)
    if accion_cambio and objeto_concreto and clave_codificada:
        slot.add("operar_valores")
    elif accion_cambio and objeto_concreto and valor_nuevo \
            and not hay(("todos", "todas", "cada", "columna",
                         "efecto", "segun", "depende")):
        # «El efecto del precio cambia según sea cliente
        # nuevo» describe, no corrige ningún dato.
        slot.add("corregir_celda")
    # Corregir esta unica celda, aunque nombre el codigo
    # postal o la fila, es modificar un unico valor: la
    # celda unica manda sobre el codigo de paso. Juntar
    # en una sola celda sigue en unir textos y no por la
    # celda que veo sigue en modificar por clave.
    if secuencia("unica", "celda") or secuencia(
            "unico", "valor") and hay(("celda",)):
        slot.discard("operar_valores")
        slot.add("corregir_celda")
        descartados.add("operar_valores")
    # Quitar las filas a las que les falta un dato es quitar
    # filas incompletas; el aviso de la cláusula de al lado
    # («sin correo no les mando el aviso») no convierte la
    # tarea en comprobar la calidad: la acción afirmada es
    # quitar, no señalar ni comprobar reglas.
    accion_quitar = hay((
        "fuera", "quita", "quitar", "elimina", "eliminar",
        "descarta", "descartar", "borra", "borrar",
        "suprime", "suprimir", "retira", "retirar"))
    if accion_quitar and "filas_incompletas" in conceptos:
        slot.add("quitar_incompletas")
        descartados.update({"calidad_aviso", "calidad_regla"})
    # Sacar los movimientos que traen un importe con
    # formato erróneo quita las filas con errores: la
    # acción afirmada es sacar esas filas, no extraer un
    # patrón de un texto. Extraer códigos o correos de
    # notas y comentarios sigue en Extraer patrones.
    # Ensenar o ver las filas apartadas por error, sin
    # borrarlas, es ver filas con errores: el participio
    # apartadas no es la accion de sacarlas y la accion
    # afirmada de ver manda sobre el error nombrado.
    accion_sacar_error = any(
        token in ("saca", "sacar", "sacame", "quita",
                  "quitar", "quitame", "elimina", "eliminar",
                  "descarta", "descartar", "retira",
                  "retirar", "borra", "borrar", "suprime",
                  "suprimir", "aparta", "apartar")
        for token in afirmados)
    if accion_sacar_error and hay((
            "erroneo", "erronea", "error", "invalido",
            "invalida")) and not hay((
            "texto", "patron", "nota", "comentario",
            "muest", "ensen", "mira", "mirar")) and not any(
            token in ("ver", "verlas", "verlos", "verla",
                      "verlo")
            for token in afirmados):
        slot.add("quitar_errores")
        descartados.update({
            "extraer_patron", "traer", "traer_dato"})
    # Revisar si la tabla que llega trae las columnas y los
    # tipos esperados es comprobar los datos de llegada, no
    # traer un dato de otra tabla: el «trae» describe lo que
    # viene, no una búsqueda con clave en otra lista.
    if hay(("revisa", "revisar", "comprueba", "comprobar",
            "verifica", "verificar")) and hay((
            "columna", "tipo", "formato", "estructura",
            "campo")) and hay((
            "espero", "esperad", "llegar", "llega", "llegada",
            "recibid", "trae", "traen", "traiga", "traigan",
            "viene", "vienen", "vengan", "previst",
            "contenga", "contengan", "incluya", "tenga",
            "tengan")) \
            and hay(("tabla", "fichero", "archivo", "lista")):
        slot.update({"comprobar_formato", "estructura_llegada"})
        # Las columnas previstas no prevén ninguna serie:
        # prevista describe lo que debe traer el fichero.
        descartados.update({
            "traer_dato", "traer", "traer_otra", "buscar_otra",
            "prever"})
    # La correlación intraclase (ICC) entre mediciones de
    # evaluadores mide el acuerdo entre ellos, no la
    # relación genérica entre dos columnas: la técnica
    # nombrada decide la pieza.
    if hay(("intraclase", "icc")) or (
            hay(("evaluador", "juez", "jueces"))
            and hay(("medicion", "acuerdo", "concuerdan",
                     "coinciden", "puntuan"))):
        slot.update({"acuerdo_jueces", "icc_intraclase"})
        descartados.add("relacion")
    # Dividir dos magnitudes de la misma fila («dividiendo
    # plazas ocupadas entre plazas totales» en cada turno)
    # es la calculadora fila a fila, aunque el resultado se
    # llame porcentaje: no se resume ningún grupo. La media
    # de un grupo dividiendo suma entre casos sí resume.
    if hay(("dividiendo",)) and "entre" in afirmados \
            and not hay(("media", "promedio", "mediana")):
        slot.update({"calculo_fila", "division_fila"})
        descartados.update({"parte_cien", "calculo_grupo"})
    # Sumar o restar días a una fecha calcula la fecha
    # nueva (la de vencimiento es el resultado, no días
    # hasta el vencimiento ni sacar una parte de la fecha),
    # y el «cada factura» es fila a fila, no agrupar.
    # «Dias restantes» no resta nada: el verbo es sumar
    # o restar, no su prefijo en restantes.
    if (hay(("suma", "sumar", "anade", "anadir",
             "agrega", "agregar"))
            or any(token in ("resta", "restar",
                             "restando", "restale")
                   for token in afirmados)) and hay((
            "dia", "dias")) and hay(("fecha",)):
        slot.update({"fechas_operacion", "sumar_dias_fecha"})
        descartados.update({
            "parte_fecha", "vencimiento",
            "agrupacion_clasica", "total_clasico",
            "cada_grupo"})
    # Hacer una tabla con todos los días de un periodo, uno
    # por fila, crea el calendario; no prevé ninguna serie
    # aunque el periodo sea el año que viene.
    if hay(("hazme", "haz", "hacer", "crea", "crear",
            "creame", "genera", "generar", "generame",
            "prepara", "preparar")) and hay(("dia", "dias")) \
            and hay(("tabla", "lista", "calendario")) and (
            secuencia("todos", "los", "dias")
            or secuencia("uno", "por", "fila")
            or secuencia("una", "fila", "por")
            or hay(("ano",))):
        slot.update({"crear_calendario", "calendario"})
        descartados.update({"futuro", "futuro_temporal"})
    # Total o suma por cada grupo es la agrupación clásica
    # aunque el grupo se llame ruta de reparto: repartir un
    # total pide la acción de repartir/distribuir un gasto
    # común entre destinatarios, no el nombre del grupo.
    if ("agrupacion_clasica" in slot
            or "agrupacion_clasica" in conceptos) and hay((
            "total", "suma", "sumar", "cuenta", "contar",
            "cuantos", "cuantas")) and not hay((
            "reparte", "repartir", "repartirlo",
            "distribuye", "distribuir", "prorratea",
            "prorratear", "comun")):
        slot.add("total_por_grupo")
        descartados.update({"repartir", "repartir_comun"})
    # Comparar grupos teniendo en cuenta otra columna que
    # también influye (la experiencia previa, la nota de
    # partida) es ANCOVA en el banco R: el rendimiento que
    # se compara no es un ratio por unidad de la
    # calculadora, aunque la palabra rendimiento aparezca.
    # Si lo que se tiene en cuenta es el grupo dentro del
    # que está cada fila (sede, centro), son mixtos y no
    # entra aquí.
    if hay_sin_veto(("ancova",)) or (
            "ajustar_ancova" in conceptos
            and hay(("compar", "diferencia"))
            and not hay(("dentro", "mixto"))
            and not any(
                token == "ancova" and vetado_previo(i)
                for i, token in enumerate(tokens))):
        slot.add("ajustar_ancova")
        descartados.update({
            "rendimiento_unidad", "division_unidad", "ratio",
            "calculo_fila", "prever"})
    # Que una tercera columna modere la relación entre
    # otras dos es moderación, no la relación a secas:
    # la palabra modera decide la pieza del banco R.
    if hay_sin_veto(("modera", "moderacion")) and hay((
            "relacion", "efecto", "depende", "cambia",
            "influye")):
        slot.add("moderacion")
        descartados.add("relacion")
    # Comprobar según las reglas propias (ningún importe
    # negativo, el correo con arroba) es comprobar la
    # calidad, no la estructura que llega: el formato de
    # la regla no es el formato de llegada, salvo que la
    # frase hable de la tabla que llega con sus campos.
    if "calidad_regla" in slot \
            and "estructura_llegada" not in slot:
        descartados.add("comprobar_formato")
    # Restar dos fechas de la misma fila para sacar los
    # días que hay entre ellas (los de retraso en cada
    # factura) es la calculadora fila a fila de Trabajo:
    # el resultado son días, no una fecha nueva, y no es
    # sumar días a una fecha ni contar hasta el
    # vencimiento. Sin marca de fila, o sin la resta
    # afirmada («cuántos días pasan entre… en cada
    # fila»), los días entre fechas siguen siendo
    # calcular con fechas en R.
    if (secuencia("en", "cada") or secuencia("por", "cada")
            or secuencia("para", "cada")
            or secuencia("cada", "fila")) and hay((
            "dia", "dias", "noche", "noches", "hora",
            "horas")) and hay(("fecha",)) and verbo_resta:
        slot.update({"calculo_fila", "dias_entre_filas"})
        slot.discard("sumar_dias_fecha")
        slot.discard("fechas_operacion")
        # La fecha prevista no prevé ninguna serie y la
        # demora no compara grupos: prevista y demora
        # nombran las fechas y el resultado de la resta.
        descartados.update({
            "fechas_operacion", "dias_entre", "vencimiento",
            "sumar_dias_fecha", "prever", "duda", "tarda"})
    # Apartar una parte y trabajar solo con la otra es
    # filtrar filas: la acción afirmada es quedarse solo
    # con unas, aunque el verbo sea apartar y no filtrar.
    # Apartar a quien le falta un dato, sin quedarse solo
    # con el resto, sigue siendo quitar incompletas.
    apartar = any(token in (
        "aparta", "apartar", "apartame", "apartad")
        for token in afirmados)
    solo_con = secuencia("solo", "con") \
        or secuencia("unicamente", "con") \
        or secuencia("solamente", "con")
    if solo_con and (apartar
                     or secuencia("trabaja", "solo", "con")) \
            and not any(
                cabeza.startswith("filtr")
                for _, cabeza in negadas):
        slot.update({"filtrar", "filtro_quedarse"})

    # Que una columna medie entre otras dos (la
    # satisfacción media entre la calidad percibida y la
    # intención de recompra, hace de puente entre ambas)
    # es mediación en el banco R: «media» es el verbo que
    # hace de intermediario, no la media de un grupo ni
    # comprobar la calidad de los datos, aunque la
    # columna se llame calidad. Comparar la media entre
    # dos grupos sigue comparando grupos.
    media_puente = any(
        token in ("media", "mediador", "mediadora",
                  "intermediario", "intermediaria", "puente")
        and "entre" in tokens[i + 1:i + 4]
        for i, token in enumerate(afirmados))
    if media_puente and hay((
            "comprueb", "comprob", "mira", "mirar", "ver",
            "analiza", "analizar", "estudia", "efecto",
            "relacion", "influye", "explica")) and not hay((
            "compar", "diferencia", "difieren", "grupo")):
        slot.update({"mediacion", "mediacion_puente"})
        descartados.update({"calidad", "comprobar",
                            "calidad_aviso", "calidad_regla"})
    # Señalar los días sin ningún registro (de ventas, de
    # movimientos) en cada tienda durante un periodo
    # detecta huecos y ausencia en el banco R: no hay
    # otra tabla con la que emparejar filas, aunque el
    # «sin» suene a filas sin pareja. Las filas sin
    # pareja en la otra tabla, sin unidad de tiempo, no
    # entran aquí.
    if hay(("dia", "dias", "fecha", "fechas", "semana",
            "semanas", "mes", "meses")) and (
            secuencia("sin", "ningun")
            or secuencia("sin", "ninguna")
            or any(
                token == "sin" and i + 1 < len(afirmados)
                and afirmados[i + 1].startswith((
                    "registro", "venta", "movimiento",
                    "pedido", "actividad", "dato",
                    "entrada", "apunte"))
                for i, token in enumerate(afirmados))):
        slot.update({"huecos_columna", "ausencia_dias"})
        descartados.update({
            "sin_pareja_llano", "agrupacion_clasica",
            "total_clasico"})
    # Generar todas las combinaciones posibles (una visita
    # por técnico y día laborable) y señalar las que
    # faltan genera las combinaciones esperadas en
    # Trabajo: el día laborable es una dimensión de la
    # combinación, no un calendario que crear, y señalar
    # las que faltan no comprueba la calidad.
    if hay(("combinacion", "combinaciones")) and hay((
            "genera", "generar", "esperadas", "faltan",
            "falta", "huecos")) and not hay((
            "cruz", "une", "unir", "junta", "juntar")):
        slot.update({"generar_esperadas",
                     "combinaciones_esperadas"})
        descartados.update({
            "crear_calendario", "calendario",
            "calidad_aviso", "calidad"})
    # Comparar las cantidades pedidas con las recibidas
    # (lo esperado con lo real, lo facturado con lo
    # cobrado) y señalar las diferencias por artículo
    # compara esperado y real en el banco R: no compara
    # grupos entre sí ni agrupa por el artículo, que es
    # la clave de cada diferencia.
    pares_esperado_real = (
        (("pedid",), ("recibid", "entregad")),
        (("esperad",), ("real", "recibid", "obtenid")),
        (("previst",), ("real", "recibid")),
        (("facturad",), ("cobrad",)),
        (("enviad",), ("recibid",)),
        (("presupuestad",), ("gastad", "real")),
    )
    if any(hay(a) and hay(b)
           for a, b in pares_esperado_real) and hay((
            "cantidad", "cantidades", "unidades",
            "importe", "diferencia", "compar")):
        slot.update({"esperado_real",
                     "cantidades_esperado_real"})
        descartados.update({
            "agrupacion_clasica", "por_grupo", "dimension",
            "comparar", "diferencia", "total_clasico"})
    # Traer de la tabla de proveedores el dato que
    # corresponde a cada artículo busca en otra tabla en
    # Trabajo: el «cada» es la clave de búsqueda, no un
    # grupo que agrupar. Revisar que la tabla que llega
    # traiga las columnas previstas sigue siendo
    # comprobar los datos de llegada, y completar cada
    # fila con otra tabla sigue uniendo tablas.
    if hay(("trae", "traer", "busca", "buscar",
            "consulta", "consultar")) and any(
            token in ("tabla", "tablas", "lista", "listas",
                      "fichero", "archivo", "catalogo")
            for token in afirmados) and hay((
            "corresponde", "cada", "segun", "clave",
            "codigo")) and not hay((
            "completa", "completar", "completando",
            "columna", "columnas", "estructura",
            "vigente", "vigencia", "valia", "regia",
            "repetid", "duplicad", "cambia", "cambiar",
            "corrige", "corregir", "actualiza",
            "actualizar", "modifica", "modificar")) \
            and not secuencia("una", "sola"):
        slot.update({"traer_dato", "traer_otra",
                     "otra_tabla", "buscar_otra_tabla"})
        descartados.update({
            "cada_grupo", "dimension", "cada",
            "agrupacion_clasica", "total_clasico"})
    # Aplicar de una vez una subida (o una rebaja) de un
    # tanto por ciento a todos los precios modifica el
    # valor en Trabajo: opera sobre los valores que ya
    # hay, no crea una columna nueva ni resume ningún
    # grupo. Con columna nueva pedida es la calculadora.
    if hay(("aplica", "aplicar", "subida", "sube",
            "subir", "bajada", "baja", "bajar", "rebaja",
            "rebajar", "descuento", "recargo", "aumenta",
            "aumentar", "incrementa", "reduce",
            "reducir")) and (
            secuencia("por", "ciento")
            or hay(("porcentaje",))) and hay((
            "todos", "todas")) and hay((
            "precio", "precios", "importe", "importes",
            "tarifa", "tarifas", "salario", "salarios")) \
            and not hay((
            "columna", "nueva", "nuevo", "calcula",
            "calcular", "cada", "fila")):
        slot.update({"operar_valores", "subida_porcentaje"})
        descartados.update({
            "parte_cien", "calculo_grupo", "sube"})
    # La mediana (o la media) de una columna por grupo,
    # calculada en el banco R y sin agrupar en Trabajo,
    # agrupa y resume con cálculo en R: el «calculada»
    # no es una operación fila a fila y el «sin» veta el
    # banco de Trabajo, no separar por el grupo, que sí
    # se afirma. Sin grupo («sin separar por tienda»,
    # la columna entera) sigue en descriptivos.
    if "valor_central_grupo" in conceptos and hay((
            "mediana", "media", "promedio")) and hay((
            "por", "segun")) and not secuencia("en", "cada") \
            and not verbo_resta and not hay(("columna",)):
        descartados.update({"calculo_fila", "sin_separar"})

    acciones = (
        (("ordena", "ordenar"), "ordenar"),
        (("filtr",), "filtrar"),
        (("quit", "elimin", "borr", "suprim"), "quitar"),
        (("extrae", "extraer", "saca", "sacar"), "extraer"),
        (("agrupa", "agrupar"), "agrupar"),
        (("parte", "separa", "segmenta", "clasific"), "segmentar"),
        (("cuenta", "contar", "suma", "sumar"), "contar o sumar"),
        (("calcul", "resta", "multiplic", "divid"), "calcular"),
        (("compar", "contrasta"), "comparar"),
        (("cruz",), "cruzar"),
        (("complet", "unir", "juntar", "une"), "unir o completar"),
        (("marca", "senal", "comprueb", "revis", "verific"),
         "comprobar"),
        (("preve", "pronostic", "predic"), "prever"),
        (("dibuj", "grafic"), "dibujar"),
        (("reemplaz", "sustitu"), "reemplazar"),
        (("cambia", "corrige", "actualiza"),
         "corregir un dato"),
        (("crea", "genera", "hazme"), "crear"),
    )
    que = next((etiqueta for raices, etiqueta in acciones
                if hay(raices)), "")
    objetos = (
        (("columna",), "una columna"),
        (("celda", "casilla"), "una celda concreta"),
        (("ficha",), "una ficha"),
        (("texto", "nota", "comentario"), "un texto"),
        (("fecha",), "fechas"),
        (("tabla", "lista", "fichero", "archivo"), "otra tabla"),
        (("fila", "linea", "registro"), "filas"),
        (("grupo", "categoria", "segmento", "tramo"), "grupos"),
    )
    sobre_que = next((etiqueta for raices, etiqueta in objetos
                      if hay(raices)), "")
    condiciones = []
    if hay(("tramo", "banda", "rango")):
        condiciones.append("por tramos")
    if secuencia("mayor", "a", "menor") or \
            secuencia("menor", "a", "mayor"):
        condiciones.append("con dirección")
    if hay(("cada",)) or hay(("por",)):
        condiciones.append("por grupo")
    if hay(("antes", "despues", "anterior", "posterior")):
        condiciones.append("antes y después")
    if slot & {"ajustar_ancova", "moderacion",
               "mediacion_puente", "ausencia_dias",
               "cantidades_esperado_real"}:
        medida, banco_medida = "medida de cálculo", "r"
    elif "sumar_dias_fecha" in slot:
        medida, banco_medida = "cálculo con fechas", "r"
    elif "icc_intraclase" in slot:
        medida, banco_medida = "medida de cálculo", "r"
    elif slot & {"operar_valores", "corregir_celda"}:
        medida, banco_medida = "dato concreto", "trabajo"
    elif "calculo_fila" in slot:
        medida, banco_medida = "cálculo fila a fila", "trabajo"
    elif calculo or slot & {"contingencia",
                             "segmentar_comportamiento",
                             "segmentar_valor", "parecido_entre"}:
        medida, banco_medida = "medida de cálculo", "r"
    elif "agrupacion_clasica" in slot or \
            "total_clasico" in conceptos:
        medida, banco_medida = "medida clásica", "trabajo"
    else:
        medida, banco_medida = "", ""
    lectura = {
        "que": que,
        "sobre_que": sobre_que,
        "condicion": ", ".join(condiciones),
        "negacion": [cabeza for _, cabeza in negadas],
        "medida": medida,
        "banco_medida": banco_medida,
    }
    return lectura, slot, descartados


def _compatible_medida(destino: dict, conceptos: set[str],
                       slot: set[str]) -> bool:
    """Solo compatibles: la medida decide el banco y la
    condición descarta la pieza vecina que no la cubre."""
    banco, pieza = destino["banco"], destino["pieza_id"]
    calculo_grupo = bool(conceptos & {
        "calculo_grupo", "parte_cien", "valor_central_grupo"})
    clasica = "agrupacion_clasica" in slot
    if pieza == "agrupar_resumir" and banco == "trabajo" \
            and calculo_grupo and not clasica:
        return False
    if pieza == "agrupar_resumir" and banco == "r" \
            and clasica and not calculo_grupo:
        return False
    if pieza == "calculadora" and conceptos & {
            "intervalo_proporcion", "calculo_grupo",
            "parte_cien"} and "calculo_fila" not in conceptos:
        return False
    if pieza == "unir_tablas" and "tabla_cruzada" in slot:
        return False
    if pieza == "clustering" and "segmentar_valor" in slot \
            and "parecido_entre" not in slot:
        return False
    if pieza == "segmentar_por_valor" \
            and "parecido_entre" in slot \
            and "segmentar_valor" not in slot:
        return False
    if pieza == "segmentar_por_comportamiento" \
            and "segmentar_valor" in slot \
            and "segmentar_comportamiento" not in slot:
        return False
    # La acción afirmada descarta la vecina que solo
    # comparte la palabra suelta: quitar incompletas no
    # es comprobar reglas, revisar la estructura que
    # llega no es buscar en otra tabla, la intraclase no
    # es la relación genérica, dividir en la fila no
    # resume un grupo, sumar días a una fecha no saca
    # una parte ni cuenta hasta el vencimiento, crear
    # el calendario no prevé la serie y el total por
    # grupo no reparte ningún gasto común.
    if pieza == "comprobar_calidad" \
            and "quitar_incompletas" in slot:
        return False
    if pieza == "buscar_en_otra" \
            and "estructura_llegada" in slot:
        return False
    if pieza == "correlacion" and "icc_intraclase" in slot:
        return False
    if pieza == "agrupar_resumir" \
            and "division_fila" in slot:
        return False
    if pieza in ("sacar_parte_fecha",
                 "vencimientos_caducidades") \
            and "sumar_dias_fecha" in slot:
        return False
    if pieza == "serie_temporal" \
            and "crear_calendario" in slot:
        return False
    if pieza == "repartir_total" \
            and "total_por_grupo" in slot:
        return False
    # La técnica y la condición afirmadas descartan la
    # vecina del banco equivocado: ANCOVA no es la
    # calculadora, moderar una relación no es la relación
    # a secas, comprobar según reglas propias no es la
    # estructura de llegada y restar dos fechas en cada
    # fila no es calcular con fechas en R.
    if pieza == "calculadora" and "ajustar_ancova" in slot:
        return False
    if pieza == "correlacion" and "moderacion" in slot:
        return False
    if pieza == "comprobar_datos" \
            and "calidad_regla" in slot \
            and "estructura_llegada" not in slot:
        return False
    if pieza == "calcular_fechas" \
            and "dias_entre_filas" in slot:
        return False
    # Sacar filas con formato erróneo no extrae patrones
    # de un texto, restar en cada fila no cuenta valores
    # y restar dos fechas en cada fila no prevé una serie
    # ni compara grupos: la medida fila a fila y la
    # acción afirmada deciden el banco.
    if pieza == "extraer_patrones" \
            and "quitar_errores" in slot:
        return False
    if pieza == "frecuencias" and "resta_fila" in slot:
        return False
    if pieza in ("serie_temporal", "comparar_grupos") \
            and "dias_entre_filas" in slot:
        return False
    # La estructura afirmada descarta la vecina del banco
    # equivocado: mediar entre dos columnas no comprueba
    # la calidad, los días sin registro no emparejan con
    # otra tabla, generar combinaciones no crea un
    # calendario ni comprueba calidad, y comparar lo
    # pedido con lo recibido no compara grupos ni agrupa
    # por la clave de la diferencia.
    if pieza == "comprobar_calidad" \
            and "mediacion_puente" in slot:
        return False
    if pieza == "filas_sin_pareja" \
            and "ausencia_dias" in slot:
        return False
    if pieza in ("crear_calendario", "comprobar_calidad") \
            and "combinaciones_esperadas" in slot:
        return False
    if pieza in ("comparar_grupos",) \
            and "cantidades_esperado_real" in slot:
        return False
    if pieza == "agrupar_resumir" and banco == "trabajo" \
            and slot & {"cantidades_esperado_real",
                        "buscar_otra_tabla",
                        "subida_porcentaje"}:
        return False
    if pieza == "calculadora" \
            and "subida_porcentaje" in slot:
        return False
    return True
