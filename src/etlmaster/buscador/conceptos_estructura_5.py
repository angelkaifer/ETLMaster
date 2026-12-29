"""La estructura manda sobre la palabra: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_estructura_5"]


def aplicar_estructura_5(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    direccion_1 = contexto.get("direccion_1")
    a_columnas_2 = contexto.get("a_columnas_2")
    agrupar_8 = contexto.get("agrupar_8")
    calculadora_5 = contexto.get("calculadora_5")
    sin_negar_7 = contexto.get("sin_negar_7")
    cerca_9 = contexto.get("cerca_9")
    posiciones_3 = contexto.get("posiciones_3")
    a_filas_2 = direccion_1("filas")
    if a_columnas_2 and not a_filas_2:
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "columnas_a_filas", "girar",
                "dimension", "cada", "total_clasico"})
    elif a_filas_2 and not a_columnas_2:
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            agrupar_8 | calculadora_5 | {
                "filas_a_columnas", "girar",
                "dimension", "cada", "total_clasico"})

    # Porcentaje fila a fila: que porcentaje o tanto
    # por ciento de una medida es o representa otra en
    # cada articulo, factura, pedido o fila, ratio
    # fila a fila, es la calculadora de Trabajo; que
    # porcentaje del total corresponde a cada tienda
    # afirmado sigue en agrupar con calculo de R.
    porcentaje_2 = (
        sin_negar_7(("porcentaje", "porcentajes"), 6)
        or cerca_9(("tanto",), ("ciento",), 3))
    es_1 = sin_negar_7(
        ("es", "representa", "supone", "equivale"), 7)
    # La estructura entera y en orden: porcentaje de
    # una medida es o representa otra en cada fila
    # (articulo, factura, pedido...). El porcentaje de
    # cada estado es frecuencias y el de lo cobrado en
    # cada sede o tienda agrupa con calculo: no basta
    # que salga «cada» cerca de una palabra de fila.
    pos_porcentaje_1 = (
        posiciones_3(("porcentaje", "porcentajes"))
        + [i for i in posiciones_3(("tanto",))
           if cerca_9(("tanto",), ("ciento",), 3)])
    cada_fila_3 = any(
        tokens[i] == "en" and tokens[i + 1] == "cada"
        and tokens[i + 2] in (
            "articulo", "articulos", "factura",
            "facturas", "pedido", "pedidos", "fila",
            "filas", "linea", "lineas", "producto",
            "productos", "registro", "registros",
            "ficha", "fichas")
        and any(
            p < e < i
            and any(tokens[j] in ("de", "del")
                    for j in range(p, e))
            for p in pos_porcentaje_1 for e in es_1)
        for i in range(len(tokens) - 2))
    if porcentaje_2 and es_1 and cada_fila_3:
        conceptos.add("calculo_fila")
        conceptos.add("ratio")
        conceptos.add("operacion_columnas")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            agrupar_8 | {
                "parte_cien", "proporcion",
                "proporcion_suelta", "cien_proporcion",
                "valor_central", "resumir_columna",
                "dimension", "cada", "total_clasico",
                "calculo_grupo",
                "valor_central_grupo"})
    elif (posiciones_3(("porcentaje", "porcentajes"))
            and not (porcentaje_2 and es_1
                     and cada_fila_3)
            and sin_negar_7(
                ("total", "totales", "ventas",
                 "ingresado", "ingresos"), 9)
            and sin_negar_7(
                ("cada", "tienda", "tiendas", "local",
                 "locales", "sucursal", "sucursales"),
                9)
            and sin_negar_7(
                ("corresponde", "corresponden",
                 "vende", "venden", "lleva",
                 "llevan"), 9)):
        # El porcentaje en cada articulo negado no
        # enciende la calculadora: el porcentaje del
        # total por tienda afirmado manda.
        conceptos.add("parte_cien")
        conceptos.add("calculo_grupo")
        conceptos.add("cada_grupo")
        conceptos.add("por_grupo")
        conceptos.difference_update(
            calculadora_5 | {"proporcion_suelta"})

    # -- la estructura manda sobre la
    # palabra suelta (apartar las lineas completamente
    # en blanco es quitar filas vacias y no rellenar
    # vacios, retirar las entregas a las que les falta
    # un dato obligatorio es quitar filas incompletas
    # y no comprobar calidad, donde aparezca un texto
    # escribir otro es buscar y reemplazar y en las
    # casillas sin asignar escribir un valor es
    # rellenar vacios, desechar las lineas cuyo stock
    # trae letras y no se lee como cantidad es quitar
    # filas con errores, traer la categoria de cada
    # producto buscandola por su codigo en el catalogo
    # es buscar en otra tabla y no generar
    # combinaciones esperadas, las razones sociales
    # casi identicas con una letra cambiada que
    # podrian ser la misma empresa es buscar parecidos
    # y no quitar repetidos, suprimir la columna que
    # no debe aparecer es eliminar columna y no filas
    # sin pareja, reconstruir como ha ido variando la
    # cuota de cada socio con los recibos de cada mes
    # es el historico de cambios y no resumir una
    # columna, buscar reservas de la misma sala que se
    # pisen en el horario es detectar solapes,
    # comparar lo que pensabamos gastar con lo gastado
    # de verdad es comparar esperado y real y no
    # comparar grupos, explicar el numero de averias
    # al mes segun las horas de uso es Poisson y no
    # regresion, el efecto con mediciones repetidas
    # dentro de cada planta es mixtos y no regresion,
    # y reunir en una celda separados por comas los
    # ingredientes de cada receta es agrupar en
    # Trabajo y no el coste de receta de R).
    # --

    calculadora_6 = calculadora_5

    def afirmado_1(raices, ventana_sin=1):
        # Como sin_negar41, pero el «sin» de la propia
        # estructura («casillas sin taller asignado
        # escribe») no niega el verbo que viene despues:
        # solo niega pegado al verbo («sin escribir»).
        return [i for i in posiciones_3(raices)
                if not any(
                    t in ("no", "ni", "nunca", "tampoco",
                          "jamas")
                    for t in tokens[max(0, i - 3):i])
                and not any(
                    t == "sin"
                    for t in tokens[
                        max(0, i - ventana_sin):i])
                and not any(
                    t == "nada"
                    for t in tokens[max(0, i - 2):i])]

    def cerca_10(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    # Lineas completamente en blanco apartadas:
    # apartar, retirar, quitar, eliminar o desechar
    # las lineas, filas, fichas o registros que estan
    # completamente, totalmente o enteramente en
    # blanco, o vacios del todo, es quitar filas
    # vacias; rellenar los huecos en blanco afirmado
    # sigue en rellenar vacios y mostrarlas aparte
    # para revisarlas en ver filas con errores.
    aparta_1 = afirmado_1(
        ("aparta", "apartar", "retira", "retirar",
         "quita", "quitar", "elimina", "eliminar",
         "desecha", "desechar", "borra", "borrar",
         "descarta", "descartar", "saca", "sacar"), 2)
    linea_1 = afirmado_1(
        ("linea", "lineas", "fila", "filas", "ficha",
         "fichas", "registro", "registros", "renglon",
         "renglones", "entrega", "entregas",
         "hueco", "huecos"), 3)
    blanco_1 = sin_negar_7(("blanco", "blanca",
                             "blancos", "blancas"), 4)
    entero_1 = sin_negar_7(
        ("completamente", "totalmente", "enteramente",
         "entera", "enteras", "entero", "enteros"), 4)
    vacia_1 = sin_negar_7(
        ("vacia", "vacias", "vacio", "vacios"), 4)
    revisa_3 = sin_negar_7(
        ("revis", "mostr", "ensen", "aparte",
         "apartadas", "apartados"), 6)
    if (aparta_1 and linea_1
            and (blanco_1 or vacia_1)
            and cerca_10(aparta_1, linea_1, 7)
            and cerca_10(linea_1, blanco_1 + vacia_1, 7)
            and cerca_10(entero_1, blanco_1 + vacia_1, 4)
            and not revisa_3):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "rellenar", "rellenar_escribe", "blanco",
                "filas_incompletas", "ver_errores",
                "quitar_errores", "comprobar",
                "calidad", "calidad_regla",
                "calidad_aviso", "dimension", "cada"})

    elif (revisa_3 and linea_1
            and (blanco_1 or vacia_1)
            and cerca_10(linea_1, blanco_1 + vacia_1, 7)):
        # Mostrar aparte las lineas en blanco para
        # revisarlas sin borrarlas es ver filas con
        # errores, no quitarlas ni tomar una muestra.
        conceptos.add("ver_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "muestra", "primeras_filas",
                "filas_en_blanco", "quitar", "blanco",
                "comprobar", "grafico_forma",
                "rellenar", "rellenar_escribe",
                "quitar_errores", "dimension", "cada"})

    # Entregas a las que les falta un dato obligatorio
    # retiradas: retirar, quitar, eliminar, descartar
    # o apartar las entregas, pedidos, fichas, filas o
    # registros a los que les falta un dato obligatorio
    # o sin ese campo, es quitar filas incompletas;
    # comprobar que no falte afirmado sigue en
    # comprobar calidad y rellenar el dato que falta
    # en rellenar vacios.
    retira_1 = afirmado_1(
        ("retira", "retirar", "quita", "quitar",
         "elimina", "eliminar", "descarta", "descartar",
         "aparta", "apartar", "desecha", "desechar",
         "borra", "borrar", "tira", "tirar"), 2)
    objeto_9 = afirmado_1(
        ("entrega", "entregas", "pedido", "pedidos",
         "ficha", "fichas", "fila", "filas", "linea",
         "lineas", "registro", "registros", "renglon",
         "renglones", "factura", "facturas", "cliente",
         "clientes"), 3)
    falta_8 = (
        cerca_9(("les", "le"), ("falta", "faltan"), 3)
        or cerca_9(("falta", "faltan", "faltando"),
                   ("direccion", "telefono", "correo",
                    "nif", "dni", "dato", "campo",
                    "nombre", "fecha", "importe"), 4)
        or (posiciones_3(
                ("obligatoria", "obligatorio",
                 "obligatorias", "obligatorios"))
            and posiciones_3(("falta", "faltan",
                              "ausente", "ausentes",
                              "sin"))))
    if (retira_1 and objeto_9 and falta_8
            and cerca_10(retira_1, objeto_9, 8)
            and not cerca_10(
                afirmado_1(("completamente",
                            "totalmente",
                            "enteramente"), 2),
                blanco_1, 4)):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso", "repartir", "rellenar",
                "rellenar_escribe", "blanco",
                "filas_en_blanco", "falta", "dimension",
                "cada", "ver_errores"})

    # Donde aparezca un texto, escribir otro: donde o
    # cuando aparezca, salga, figure, ponga o diga un
    # texto en un campo o columna, escribir, poner o
    # dejar otro en su lugar, es buscar y reemplazar;
    # escribir una etiqueta segun una condicion y otra
    # en el resto sigue en columna segun condicion y
    # rectificar una sola casilla en cambiar ese valor.
    aparece_2 = afirmado_1(
        ("aparezca", "aparece", "aparecen", "salga",
         "sale", "salen", "figure", "figura", "ponga",
         "pone", "ponen", "diga", "dice", "dicen"), 3)
    donde_2 = posiciones_3(("donde", "cuando", "si"))
    escribe_2 = afirmado_1(
        ("escribe", "escribir", "escribelo",
         "escribela", "pon", "poner", "ponle", "ponlo",
         "ponla", "sustituye", "sustituir", "reemplaza",
         "reemplazar", "cambia", "cambiar", "deja",
         "dejar", "dejalo", "dejala"), 2)
    escribe_2 = [
        i for i in escribe_2
        if not tokens[i].startswith(
            ("ponga", "pone", "ponen", "poniendo"))]
    resto_4 = posiciones_3(
        ("resto", "demas", "contrario", "otros",
         "otras"))
    if (aparece_2 and donde_2 and escribe_2
            and cerca_10(donde_2, aparece_2, 4)
            and any(j > i for i in aparece_2
                    for j in escribe_2)
            and not (resto_4 and posiciones_3(
                ("menor", "mayor", "supere", "superan",
                 "pase", "pasan", "condicion")))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "redactar", "columna_condicion",
                "valor_fijo", "corregir_celda",
                "rellenar", "rellenar_escribe",
                "categoria", "dimension", "cada",
                "operar_valores", "unir_textos",
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso"})

    elif (escribe_2 and resto_4 and posiciones_3(
            ("menor", "mayor", "supere", "superan",
             "pase", "pasan", "condicion"))):
        # Escribir una etiqueta cuando se cumple una
        # condicion y otra en el resto es columna segun
        # condicion, tambien con el sustituir donde
        # aparezca un texto negado en cualquier orden.
        conceptos.add("columna_condicion")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "buscar_reemplazar", "redactar",
                "valor_fijo", "corregir_celda",
                "rellenar", "rellenar_escribe",
                "dimension", "cada"})

    # Casillas sin asignar escritas: en las casillas,
    # celdas, huecos o campos sin valor asignado, sin
    # rellenar o vacios, escribir, poner o rellenar un
    # valor, es rellenar vacios; poner el mismo valor
    # en todas afirmado sigue en valor fijo y donde
    # aparezca un texto escribir otro en buscar y
    # reemplazar.
    casilla_2 = afirmado_1(
        ("casilla", "casillas", "celda", "celdas",
         "hueco", "huecos", "campo", "campos"), 3)
    sin_asignar_1 = (
        cerca_9(("sin",),
                ("asignado", "asignada", "asignar",
                 "rellenar", "valor", "dato", "taller",
                 "responsable", "nombre", "fecha"), 4)
        or cerca_10(casilla_2, posiciones_3(
            ("vacia", "vacias", "vacio", "vacios",
             "blanco", "blanca")), 4))
    escribe_hueco_1 = afirmado_1(
        ("escribe", "escribir", "pon", "poner",
         "ponle", "ponlo", "ponla", "rellena",
         "rellenar"), 1)
    todas_2 = cerca_10(
        sin_negar_7(("todas", "todos"), 6),
        posiciones_3(("casilla", "casillas", "fila",
                      "filas", "celda", "celdas")), 3)
    if (casilla_2 and sin_asignar_1
            and escribe_hueco_1 and not aparece_2
            and not todas_2):
        conceptos.add("rellenar_escribe")
        conceptos.add("rellenar")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "buscar_reemplazar", "valor_fijo",
                "columna_condicion", "filas_incompletas",
                "filas_en_blanco", "redactar", "por",
                "dimension", "cada", "operar_valores",
                "comprobar", "comprobar_formato",
                "calidad", "calidad_regla",
                "calidad_aviso"})

    # Lineas cuyo valor trae letras desechadas:
    # desechar, tirar, quitar, eliminar o retirar las
    # lineas, filas o registros cuyo valor trae
    # letras, no se puede leer o interpretar como
    # cantidad o numero, o es ilegible, es quitar
    # filas con errores; mostrarlas aparte para
    # revisarlas afirmado sigue en ver filas con
    # errores y comprobar el formato en comprobar
    # datos.
    desecha_1 = afirmado_1(
        ("desecha", "desechar", "tira", "tirar",
         "quita", "quitar", "elimina", "eliminar",
         "retira", "retirar", "descarta", "descartar",
         "borra", "borrar", "aparta", "apartar"), 2)
    letras_1 = (
        cerca_9(("trae", "traen", "tiene", "tienen",
                 "viene", "vienen", "con"),
                ("letra", "letras"), 4)
        or cerca_9(("no",),
                   ("leer", "lee", "interpretar",
                    "interpreta", "entender",
                    "entiende"), 5)
        or posiciones_3(("ilegible", "ilegibles",
                         "ininterpretable",
                         "ininterpretables")))
    cantidad_2 = posiciones_3(
        ("cantidad", "cantidades", "numero",
         "numeros", "importe", "importes", "stock",
         "precio", "precios", "kilos", "unidades"))
    if (desecha_1 and linea_1 and letras_1
            and cantidad_2
            and cerca_10(desecha_1, linea_1, 8)
            and not revisa_3):
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "ver_errores", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "traer", "traer_dato", "dimension",
                "cada", "filtrar", "filtro_quedarse",
                "filas_en_blanco", "filas_incompletas"})

    # Dato de cada producto traido por su codigo:
    # traer, buscar, consultar o recoger un dato de
    # cada producto o articulo buscandolo por su
    # codigo, clave o referencia en un catalogo,
    # tarifa, lista o tabla, es buscar en otra tabla;
    # generar las combinaciones esperadas afirmado
    # sigue en su pieza y unir dos tablas en unir.
    trae_3 = [
        i for i in sin_negar_7(
            ("trae", "traer", "traeme", "busca",
             "buscar", "buscame", "consulta",
             "consultar", "recoge", "recoger", "coge",
             "coger", "saca", "sacar"), 3)
        if "ando" not in tokens[i]
        and "iendo" not in tokens[i]]
    clave_4 = cerca_9(
        ("por",), ("codigo", "clave", "referencia",
                   "identificador"), 3)
    fuente_3 = sin_negar_7(
        ("catalogo", "tarifa", "lista", "tabla",
         "maestro", "fichero", "archivo", "listado"),
        4)
    if trae_3 and clave_4 and fuente_3:
        conceptos.add("traer_dato")
        conceptos.add("buscar_otra")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "generar_esperadas", "unir",
                "otra_tabla", "parecido", "casi_igual",
                "categoria", "dimension", "cada",
                "cada_grupo", "buscar", "traer",
                "clave", "segmentar",
                "parecidos_entre_listas"})

    # Casi identicas que podrian ser la misma: razones
    # sociales, nombres o empresas casi identicos o
    # casi iguales, con alguna letra cambiada o
    # pequena diferencia, que podrian ser la misma
    # empresa, persona o cliente, es buscar parecidos;
    # las fichas identicas enteras dejando una copia
    # afirmado sigue en quitar repetidos.
    casi_2 = sin_negar_7(("casi",), 5)
    identico_1 = sin_negar_7(
        ("identica", "identicas", "identico",
         "identicos", "igual", "iguales", "parecida",
         "parecidas", "parecido", "parecidos"), 5)
    letra_1 = (
        cerca_9(("letra", "letras"),
                ("cambiada", "cambiadas", "cambiado",
                 "distinta", "distintas", "diferente",
                 "diferentes"), 3)
        or posiciones_3(("diferencia", "diferencias"))
        or cerca_9(("misma", "mismo"),
                   ("empresa", "persona", "cliente",
                    "clienta", "sociedad", "razon"), 3))
    if (casi_2 and identico_1 and letra_1
            and cerca_10(casi_2, identico_1, 3)):
        conceptos.add("parecidos_entre_listas")
        conceptos.add("parecido")
        conceptos.add("casi_igual")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "repetidas_fila", "duplicado", "quitar",
                "repetidos_deja_uno", "repetido",
                "convertir", "mismo", "segmentar",
                "segmentar_variante", "parecido_entre",
                "traer_dato", "dimension", "cada"})

    # Columna que no debe aparecer suprimida:
    # suprimir, eliminar, quitar, borrar o retirar una
    # columna o campo, es eliminar columna, tambien
    # si no debe aparecer en el listado; buscar las
    # filas sin pareja afirmado sigue en filas sin
    # pareja y quedarse solo con unas columnas en
    # elegir columnas.
    suprime_1 = afirmado_1(
        ("suprime", "suprimir", "elimina", "eliminar",
         "quita", "quitar", "borra", "borrar",
         "retira", "retirar", "saca", "sacar"), 2)
    columna_8 = afirmado_1(
        ("columna", "columnas", "campo", "campos"), 3)
    if (suprime_1 and columna_8
            and any(0 < j - i <= 3
                    for i in suprime_1
                    for j in columna_8)):
        conceptos.add("eliminar_columna")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "sin_pareja_llano", "pareja",
                "otra_tabla", "aparece",
                "elegir_columnas", "renombrar_columna",
                "quitar", "dimension", "cada",
                "filtrar", "filtro_quedarse"})

    # Historico de cada socio reconstruido:
    # reconstruir como ha ido variando o cambiando una
    # medida de cada socio, cliente o trabajador con
    # los recibos, nominas o registros de cada mes o
    # periodo, o su historico de cambios, es el
    # historico de cambios; resumir una columna
    # afirmado sigue en resumir una columna y el total
    # de cada mes en agrupar de Trabajo.
    reconstruye_2 = sin_negar_7(
        ("reconstruye", "reconstruir", "reconstruyendo",
         "historico", "historial", "evolucion"), 4)
    variando_1 = posiciones_3(
        ("variando", "cambiando", "evolucionando",
         "variado", "cambiado", "variaciones",
         "cambios"))
    cada_quien_1 = cerca_9(
        ("cada",), ("socio", "socia", "socios",
                    "cliente", "clientes", "trabajador",
                    "trabajadores", "persona",
                    "personas", "empleado", "empleados",
                    "producto", "productos", "tienda",
                    "tiendas"), 3)
    periodo_2 = posiciones_3(
        ("mes", "meses", "recibo", "recibos",
         "nomina", "nominas", "periodo", "periodos",
         "fecha", "fechas", "ano", "anos"))
    if (reconstruye_2 and cada_quien_1 and periodo_2
            and (variando_1 or cerca_9(
                ("historico", "historial"),
                ("cambio", "cambios"), 3))):
        conceptos.add("historico_cambios")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "dispersion", "dispersion_llano",
                "resumir_columna", "valor_central",
                "atipico", "fuera_normal", "dimension",
                "cada", "cada_grupo", "calculo",
                "total_clasico", "ultima_fila",
                "ultima_ficha", "filas_a_columnas",
                "columnas_a_filas", "resumir", "texto",
                "columna"})

    elif ([i for i in sin_negar_7(
            ("resume", "resumir", "resumiendo"), 3)
            if not tokens[i].startswith("resumen")]
            and posiciones_3(("columna", "columnas"))
            and not reconstruye_2):
        # Resumir una columna afirmado, con el
        # reconstruir el historico negado, es resumir
        # una columna; lo negado no enciende su pieza.
        conceptos.add("resumir_columna")
        conceptos.difference_update(
            {"historico_cambios", "filas_a_columnas",
             "columnas_a_filas", "dispersion",
             "dispersion_llano"})

    # Reservas que se pisen buscadas: buscar, detectar
    # o mirar reservas, citas, turnos o eventos de la
    # misma sala, recurso o persona que se pisen, se
    # solapen, se crucen o coincidan en el horario, es
    # detectar solapes; buscar nombres casi identicos
    # sigue en buscar parecidos y filtrar las reservas
    # de una sala en filtrar.
    busca_1 = sin_negar_7(
        ("busca", "buscar", "detecta", "detectar",
         "mira", "mirar", "dime", "senala", "senalar",
         "encuentra", "encontrar"), 3)
    reserva_1 = sin_negar_7(
        ("reserva", "reservas", "cita", "citas",
         "turno", "turnos", "evento", "eventos",
         "clase", "clases", "reunion", "reuniones"), 4)
    pisan_1 = sin_negar_7(
        ("pisen", "pisan", "pisando", "solapen",
         "solapan", "solapadas", "solapados",
         "crucen", "cruzan", "choquen", "chocan"), 4)
    horario_1 = posiciones_3(
        ("horario", "horarios", "hora", "horas",
         "sala", "salas", "recurso", "recursos"))
    if (busca_1 and reserva_1 and pisan_1
            and horario_1):
        conceptos.add("solape")
        conceptos.add("coinciden_horario")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "buscar", "mismo", "parecido",
                "casi_igual", "parecidos_entre_listas",
                "filtrar", "filtro_quedarse",
                "dimension", "cada", "segmentar"})

    # Lo pensado contra lo de verdad comparado:
    # comparar o contrastar lo que pensabamos,
    # esperabamos, estaba presupuestado o planificado
    # con lo que ocurrio de verdad o en real, en ese
    # orden, es comparar esperado y real; dos
    # colectivos frente a frente afirmado sigue en
    # comparar grupos y el total de cada obra en
    # agrupar de Trabajo.
    compara_6 = afirmado_1(
        ("compara", "comparar", "contrasta",
         "contrastar", "coteja", "cotejar"), 2)
    pensado_1 = sin_negar_7(
        ("pensabamos", "pensado", "pensada",
         "esperabamos", "esperado", "esperada",
         "presupuestado", "presupuestada",
         "presupuesto", "planificado", "planificada",
         "previsto", "prevista", "queriamos"), 4)
    verdad_1 = (
        cerca_9(("de",), ("verdad",), 2)
        or posiciones_3(("real", "realmente",
                         "ocurrio", "ocurrido")))
    verdad_pos_1 = (
        [j for j in posiciones_3(("verdad",))
         if j > 0 and tokens[j - 1] == "de"]
        + posiciones_3(("real", "realmente",
                        "ocurrio", "ocurrido")))
    if (compara_6 and pensado_1 and verdad_1
            and any(i < j < k for i in compara_6
                    for j in pensado_1
                    for k in verdad_pos_1)):
        conceptos.add("esperado_real")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "comparar", "duda", "diferencia",
                "dos_grupos_distinto", "grupo",
                "total_clasico", "dimension", "cada",
                "cada_grupo", "resumir_columna",
                "valor_central"})

    # Numero de conteos por periodo explicado: explicar
    # o modelar el numero o la cantidad de averias,
    # visitas, llamadas o incidentes al mes, por
    # semana o por dia, segun o a partir de otra
    # columna, es Poisson; explicar las ventas a
    # partir de otras afirmado sigue en regresion y
    # resumir una columna en resumir una columna.
    numero_5 = sin_negar_7(
        ("numero", "cantidad", "conteo", "conteos"), 4)
    conteo_3 = posiciones_3(
        ("averia", "averias", "visita", "visitas",
         "llamada", "llamadas", "incidente",
         "incidentes", "pedido", "pedidos", "venta",
         "ventas", "reclamacion", "reclamaciones",
         "fallo", "fallos", "entrada", "entradas"))
    por_periodo_2 = (
        cerca_9(("al", "por", "cada"),
                ("mes", "semana", "dia", "ano"), 2)
        or posiciones_3(("mensual", "mensuales",
                         "semanal", "semanales",
                         "diario", "diarios")))
    segun_2 = posiciones_3(("segun",)) or cerca_9(
        ("a",), ("partir",), 2) or cerca_9(
        ("en",), ("funcion",), 2)
    if (numero_5 and conteo_3 and por_periodo_2
            and segun_2
            and cerca_10(numero_5, conteo_3, 4)):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "explicar", "segun_sin_grupo", "segun",
                "dimension", "cada", "cada_grupo",
                "texto_tipo", "resumir_columna",
                "valor_central", "agrupacion_clasica",
                "relacion", "correlacion"})

    # Mediciones repetidas dentro de cada planta: el
    # efecto de un factor con mediciones, medidas u
    # observaciones repetidas dentro de cada planta,
    # centro o grupo, es mixtos; comparar grupos
    # teniendo en cuenta otra columna afirmado sigue
    # en ANCOVA y explicar una columna con otras en
    # regresion.
    medicion_1 = sin_negar_7(
        ("medicion", "mediciones", "medida",
         "medidas", "observacion", "observaciones"), 5)
    repetida_2 = posiciones_3(
        ("repetida", "repetidas", "repetido",
         "repetidos"))
    dentro_2 = cerca_9(
        ("dentro",), ("cada", "planta", "centro",
                      "grupo", "hospital", "escuela",
                      "tienda", "sucursal"), 3)
    if (medicion_1 and repetida_2 and dentro_2
            and cerca_10(medicion_1, repetida_2, 3)):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            agrupar_8 | calculadora_6 | {
                "explicar", "repetido", "repetidas_fila",
                "duplicado", "dimension", "cada",
                "cada_grupo", "ajustar_ancova",
                "acuerdo_jueces",
                "concordancia_metodos", "comparar",
                "dos_grupos_distinto"})

    elif (posiciones_3(
            ("medicion", "mediciones", "medida",
             "medidas"))
            and not medicion_1 and repetida_2
            and dentro_2
            and "ajustar_ancova" in conceptos):
        # Comparar grupos teniendo en cuenta otra
        # columna afirmado, con las mediciones
        # repetidas dentro de cada planta negadas, es
        # ANCOVA; lo negado no enciende mixtos.
        conceptos.difference_update(
            agrupar_8 | {
                "grupos_dentro", "repetido",
                "repetidas_fila", "dimension", "cada",
                "cada_grupo", "total_clasico",
                "agrupacion_clasica", "grupo"})

    # Ingredientes de cada grupo en una celda: reunir,
    # juntar o listar en una celda o una sola celda,
    # separados por comas, los valores de cada receta,
    # cliente o grupo, medida clasica juntar textos,
    # es agrupar en Trabajo; calcular el coste de una
    # receta afirmado sigue en coste de receta y unir
    # nombre y apellidos fila a fila en unir textos.
    reune_1 = sin_negar_7(
        ("reune", "reunir", "junta", "juntar",
         "agrupa", "agrupar", "lista", "listar",
         "recoge", "recoger"), 3)
    celda_1 = sin_negar_7(("celda", "celdas"), 5)
    comas_1 = cerca_9(("separado", "separados",
                       "separada", "separadas"),
                      ("coma", "comas"), 3)
    de_cada_1 = cerca_9(
        ("de", "por", "para"), ("cada",), 2)
    if ((reune_1 or celda_1) and celda_1 and comas_1
            and de_cada_1):
        conceptos.add("juntar_en_celda")
        conceptos.add("agrupacion_clasica")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            calculadora_6 | {
                "coste_receta", "separar",
                "calculo_grupo", "parte_cien",
                "valor_central_grupo", "calculo",
                "unir_textos", "dimension", "por",
                "resumir_columna", "valor_central"})

    # -- la estructura manda sobre la
    # palabra suelta (cuanto cuesta hacer cada mesa
    # sumando lo que cuestan todas sus piezas es el
    # coste de receta o producto de R y no agrupar en
    # Trabajo, explicar el numero de incidencias al
    # mes segun las horas de funcionamiento es Poisson
    # y no regresion, comprobar si lo que hace el
    # descuento en las ventas cambia segun la temporada
    # es moderacion y no sin destino, y contrastar el
    # llenado medio de las botellas con el litro que
    # indica la etiqueta es comparar contra una
    # referencia y no sin destino).
    # --

    calculadora_7 = calculadora_6

    def afirmado_2(raices, ventana=5):
        # Afirmado sin negar: sin «sin/no/ni/nunca/
        # tampoco/jamas» en la ventana anterior, que es
        # donde la negacion de la tarea vecina se cuela
        # («sin calcular cuanto cuesta hacer...»).
        return [i for i in posiciones_3(raices)
                if not any(
                    t in ("sin", "no", "ni", "nunca",
                          "tampoco", "jamas")
                    for t in tokens[
                        max(0, i - ventana):i])]

    def cerca_11(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    medio_2 = afirmado_2(
        ("medio", "media", "promedio"), 5)

    # Coste de hacer cada cosa sumando sus piezas:
    # cuanto cuesta o el coste de hacer, fabricar,
    # montar, construir, producir, elaborar o preparar
    # cada cosa sumando, juntando o combinando lo que
    # cuestan sus piezas, partes, componentes,
    # materiales o ingredientes es coste de receta o
    # producto; reunir los ingredientes en una celda
    # sigue en agrupar de Trabajo, el total de cada
    # tienda en agrupar y operar en cada fila en la
    # calculadora de Trabajo.
    coste_4 = afirmado_2(
        ("coste", "costo", "cuesta", "cuestan",
         "escandallo"), 5)
    hacer_1 = afirmado_2(
        ("hacer", "hace", "hacen", "haciendo",
         "hacemos", "fabric", "elabor", "prepar",
         "montar", "montando", "constru", "produc",
         "cocina", "cocinar"), 6)
    piezas_2 = afirmado_2(
        ("pieza", "parte", "componente",
         "ingrediente", "material", "subreceta"), 8)
    sumando_3 = afirmado_2(
        ("sumando", "suma", "sumar", "juntando",
         "juntar", "combinando", "combinar",
         "agregando", "anadiendo"), 5)
    if (coste_4 and hacer_1 and piezas_2
            and (sumando_3 or cerca_9(
                ("a",), ("partir",), 2))
            and not afirmado_2(
                ("comprar", "comprando", "pedir",
                 "encargar"), 5)
            and cerca_11(coste_4, hacer_1, 6)):
        conceptos.add("coste_receta")
        conceptos.difference_update(
            agrupar_8 | calculadora_7 | {
                "juntar_en_celda", "necesidades",
                "necesidades_compra", "repartir",
                "repartir_comun", "resumir_columna",
                "valor_central", "dimension", "separar",
                "unir_textos", "componentes_pca",
                "factorial", "organigrama", "nueva"})
    elif (posiciones_3(
            ("coste", "costo", "cuesta", "cuestan"))
            and posiciones_3(
                ("hacer", "hace", "fabric", "elabor",
                 "prepar", "montar", "constru",
                 "produc"))
            and not (coste_4 and hacer_1)
            and ("total_clasico" in conceptos
                 or "agrupacion_clasica" in conceptos
                 or "juntar_en_celda" in conceptos)
            and not medio_2
            and not posiciones_3(
                ("percentil", "cuartil", "mediana"))):
        # El coste de hacer cada cosa negado no
        # enciende su pieza ni vuelve de calculo el
        # agrupar clasico afirmado: agrupar en Trabajo
        # manda y lo negado no se nombra.
        conceptos.difference_update(
            {"coste_receta", "calculo",
             "calculo_grupo", "parte_cien",
             "valor_central_grupo", "peso_total"})

    # Numero de conteos por periodo explicado, tambien
    # incidencias: explicar o modelar el numero o la
    # cantidad de incidencias, averias, visitas,
    # llamadas, reclamaciones o cualquier conteo al
    # mes, por semana o por dia, segun, a partir de o
    # en funcion de otra columna, es Poisson; explicar
    # las ventas a partir de otras sigue en regresion,
    # resumir una columna en resumir una columna y la
    # cantidad media por grupo en agrupar con calculo.
    numero_6 = afirmado_2(
        ("numero", "cantidad", "conteo", "conteos",
         "cuantos", "cuantas"), 5)
    conteo_4 = posiciones_3(
        ("incidencia", "averia", "visita", "llamada",
         "reclamacion", "incidente", "pedido", "venta",
         "entrada", "fallo", "llegada", "caso"))
    periodo_3 = (
        [j for j in posiciones_3(
            ("mes", "semana", "dia", "ano", "hora"))
         if j > 0 and tokens[j - 1] in
         ("al", "por", "cada")]
        + posiciones_3(
            ("mensual", "mensuales", "semanal",
             "semanales", "diario", "diarios")))
    segun_3 = (
        posiciones_3(("segun",))
        or cerca_9(("a",), ("partir",), 2)
        or cerca_9(("en",), ("funcion",), 2))
    explica_2 = afirmado_2(
        ("explica", "explicar", "modela", "modelar",
         "estima", "estimar"), 4)
    if (numero_6 and periodo_3 and segun_3
            and (explica_2 or conteo_4)
            and cerca_11(numero_6, periodo_3, 8)
            and not cerca_11(
                numero_6,
                medio_2 + posiciones_3(("mediana",)),
                3)):
        conceptos.add("conteos_poisson")
        conceptos.difference_update(
            agrupar_8 | calculadora_7 | {
                "explicar", "segun_sin_grupo", "segun",
                "dimension", "texto_tipo",
                "resumir_columna", "valor_central",
                "agrupacion_clasica", "relacion",
                "correlacion", "total_clasico"})
    elif (posiciones_3(("numero", "cantidad"))
            and not numero_6 and explica_2
            and periodo_3 and segun_3):
        # El numero de conteos por periodo negado no
        # enciende Poisson: explicar una columna a
        # partir de otras afirmado manda en regresion.
        conceptos.add("explicar")
        conceptos.difference_update(
            {"conteos_poisson"})

    # Lo que hace una cosa cambia segun una tercera:
    # comprobar, mirar o medir si lo que hace, el
    # efecto, el impacto, la influencia o la relacion
    # de una cosa en o sobre otra cambia, varia, es
    # distinto o depende segun, por o en funcion de
    # una tercera (la temporada, el canal, la zona),
    # es moderacion; el efecto a traves de otra sigue
    # en mediacion, explicar una columna en regresion
    # y dos colectivos frente a frente en comparar
    # grupos.
    efecto_4 = afirmado_2(
        ("efecto", "impacto", "influencia",
         "relacion"), 5)
    lo_que_hace_1 = [
        i for i in afirmado_2(
            ("hace", "hacen", "hacer"), 5)
        if i >= 2 and tokens[i - 2:i] == ["lo", "que"]]
    hace_efecto_1 = efecto_4 + lo_que_hace_1
    cambia_1 = posiciones_3(
        ("cambia", "cambian", "cambiar", "varia",
         "varian", "variar", "depende", "depender",
         "distinto", "distinta", "diferente",
         "moderacion"))
    tercera_1 = (
        posiciones_3(("segun",))
        + [j for j in posiciones_3(("funcion",))
           if j > 0 and tokens[j - 1] == "en"]
        + [j for j in posiciones_3(("de", "por", "con"))
           if j > 0 and any(
               abs(j - k) <= 2 for k in cambia_1)])
    if (hace_efecto_1 and cambia_1 and tercera_1
            and any(i < j < k and j - i <= 12
                    and k - j <= 6
                    for i in hace_efecto_1
                    for j in cambia_1
                    for k in tercera_1)):
        conceptos.add("moderacion")
        conceptos.difference_update(
            agrupar_8 | calculadora_7 | {
                "mediacion", "explicar",
                "segun_sin_grupo", "segun", "relacion",
                "correlacion", "comparar", "diferencia",
                "dos_grupos_distinto", "ajustar_ancova",
                "grupos_dentro", "dimension",
                "total_clasico", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "causa_binario", "probabilidad",
                "convertir", "nueva"})
    elif (cerca_9(("a",), ("traves",), 1)
            and not hace_efecto_1 and cambia_1
            and tercera_1):
        # El cambia segun una tercera negado no
        # enciende moderacion: el efecto a traves de
        # otra afirmado manda en mediacion.
        conceptos.add("mediacion")
        conceptos.difference_update(
            {"moderacion", "causa_binario",
             "probabilidad"})
    elif (not hace_efecto_1 and cambia_1
            and tercera_1 and explica_2):
        # El cambia segun una tercera negado no
        # enciende moderacion ni probabilidad de si o
        # no: explicar una columna a partir de otras
        # afirmado manda en regresion.
        conceptos.add("explicar")
        conceptos.difference_update(
            {"moderacion", "causa_binario",
             "probabilidad"})

    # Media contra el valor fijo de la etiqueta:
    # contrastar, comparar o comprobar el llenado, el
    # peso o la medida media, la media o el promedio
    # de algo con o contra el valor que indica, marca,
    # promete, declara o anuncia la etiqueta, el
    # envase, la ficha o la norma, o con el valor de
    # referencia, teorico u objetivo, es comparar
    # contra una referencia; dos colectivos frente a
    # frente sigue en comparar grupos, lo pensado
    # contra lo de verdad en comparar esperado y real
    # y resumir una columna en resumir una columna.
    referencia_3 = (
        [j for j in posiciones_3(
            ("etiqueta", "envase", "ficha", "norma",
             "rotulo", "embalaje", "fabricante"))
         if any(abs(j - k) <= 6 for k in posiciones_3(
             ("indica", "indican", "marca", "marcan",
              "promete", "prometen", "declara",
              "declaran", "anuncia", "anuncian",
              "senala", "senalan", "dice", "dicen")))]
        + [j for j in posiciones_3(
            ("referencia", "teorico", "teorica",
             "objetivo"))
           if any(abs(j - k) <= 4 for k in posiciones_3(
               ("valor", "cantidad", "peso",
                "contenido", "litro", "litros",
                "contra", "con")))])
    contrasta_1 = afirmado_2(
        ("contrasta", "contrastar", "compara",
         "comparar", "comprueba", "comprobar",
         "coincide", "coincidir", "coteja",
         "cotejar"), 2)
    media_ref_1 = [
        (i, j) for i in medio_2
        for j in referencia_3
        if 0 < j - i <= 12
        and "sin" not in tokens[max(0, i - 5):j]]
    if (media_ref_1 and contrasta_1
            and not afirmado_2(
                ("equivalencia", "equivalente",
                 "equivalentes"), 5)):
        conceptos.add("contra_referencia")
        conceptos.difference_update(
            agrupar_8 | calculadora_7 | {
                "comparar", "diferencia",
                "dos_grupos_distinto", "mas_de_dos_grupos",
                "anova", "esperado_real", "calculo",
                "valor_central", "resumir_columna",
                "equivalencia_tost", "dimension",
                "total_clasico", "comprobar",
                "comprobar_formato", "calidad",
                "calidad_regla", "calidad_aviso",
                "numero", "peso", "grupo", "duda",
                "mejor_que", "causa_binario",
                "probabilidad"})

    # -- la estructura manda sobre la
    # palabra suelta (poner un numero seguido a cada
    # fila empezando por la primera es numerar filas
    # y no ordenar, quedarse solo con unas columnas y
    # ponerles nombres claros es seleccionar y
    # renombrar columnas y no filtrar, la evolucion
    # del alquiler de cada local mes a mes a partir
    # de los recibos es el historico de cambios y no
    # sin destino, y que toca producir y que toca
    # adquirir para atender los encargos del proximo
    # mes es necesidades de fabricacion y compra y
    # no prever una serie).
    # --

    calculadora_8 = calculadora_7

    def afirmado_3(raices, ventana=3):
        # Afirmado sin negar: sin «sin/no/ni/nunca/
        # tampoco/jamas» en la ventana anterior, que
        # es donde la negacion de la tarea vecina se
        # cuela («sin poner un numero seguido...»).
        return [i for i in posiciones_3(raices)
                if not any(
                    t in ("sin", "no", "ni", "nunca",
                          "tampoco", "jamas")
                    for t in tokens[
                        max(0, i - ventana):i])]

    def cerca_12(pos_a, pos_b, ventana):
        return any(abs(i - j) <= ventana
                   for i in pos_a for j in pos_b)

    # Numero seguido a cada fila desde la primera:
    # poner, asignar, anadir o dar un numero, una
    # numeracion o un correlativo seguido,
    # consecutivo o correlativo a cada fila, linea,
    # registro, ficha o renglon, empezando por o
    # desde la primera, el primero o el uno, o
    # numerar o enumerar las filas, es numerar
    # filas; ordenar el listado por un criterio
    # afirmado sigue en ordenar, la ultima fila de
    # cada grupo en su pieza y crear una columna
    # con un calculo en cada fila en la calculadora
    # de Trabajo.
    numero_7 = afirmado_3(
        ("numero", "numeracion", "correlativo",
         "correlativa"), 4)
    seguido_1 = afirmado_3(
        ("seguido", "seguida", "consecutiv",
         "correlativ"), 4)
    fila_6 = afirmado_3(
        ("fila", "linea", "registro", "ficha",
         "renglon", "formulario"), 4)
    inicio_1 = cerca_9(
        ("empezando", "empezar", "desde",
         "arrancando", "comenzando"),
        ("primera", "primero", "uno"), 4)
    numero_nuevo_1 = [
        i for i in numero_7
        if i > 0 and tokens[i - 1] in ("un", "una")]
    verbo_numerar_1 = afirmado_3(
        ("numerar", "numerando", "enumera",
         "enumerar", "enumerando"), 3)
    if ((verbo_numerar_1 and fila_6)
            or (numero_7 and fila_6
                and (seguido_1 or inicio_1
                     or numero_nuevo_1)
                and cerca_12(numero_7, fila_6, 7))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            agrupar_8 | calculadora_8 | {
                "ordenar", "direccion_orden",
                "primero_ultimo_grupo", "ultima_fila",
                "ultima_ficha", "primeras_filas",
                "extremo_grupo", "superlativo",
                "numero_mas", "texto_tipo",
                "dimension", "nueva"})
    elif (posiciones_3(
            ("numero", "numeracion", "correlativo",
             "correlativa"))
            and not numero_7
            and "ordenar" in conceptos):
        # El numero seguido a cada fila negado no
        # enciende numerar filas: ordenar el listado
        # por un criterio afirmado manda en ordenar.
        conceptos.difference_update(
            {"numerar_filas"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"calculadora_8", "afirmado_3", "cerca_12"}
        }
    )
