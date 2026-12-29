"""El oficio manda sobre la palabra suelta: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_oficio_manda_5"]


def aplicar_oficio_manda_5(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    medio_1 = contexto.get("medio_1")
    ponderado_1 = contexto.get("ponderado_1")
    posiciones_3 = contexto.get("posiciones_3")
    cerca_9 = contexto.get("cerca_9")
    sin_negar_6 = contexto.get("sin_negar_6")
    verbo_afirmado_4 = contexto.get("verbo_afirmado_4")
    afirmadas_4 = contexto.get("afirmadas_4")
    afirmada_3 = contexto.get("afirmada_3")
    secuencia_4 = contexto.get("secuencia_4")
    if (medio_1 and ponderado_1
            and any(abs(i - j) <= 6
                    for i in medio_1
                    for j in ponderado_1)):
        conceptos.add("peso_total")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        conceptos.difference_update(
            {"ratio", "ratio_unidad", "ratio_nombre",
             "division_unidad", "rendimiento_unidad",
             "calculo_fila", "columna_nueva",
             "coste_receta", "cada_categoria",
             "proporcion_suelta", "cien_proporcion",
             "veces_peso", "total_clasico",
             "agrupacion_clasica", "segmentar",
             "segmentar_variante", "explicar"})
    elif (posiciones_3(
            ("ponderada", "ponderado", "ponderadas",
             "ponderados"))
            and not ponderado_1
            and cerca_9(
                ("precio", "coste", "importe"),
                ("unidad", "unidades"), 3)
            and sin_negar_6(("unidad", "unidades"), 4)):
        # La media ponderada negada no apaga el precio por
        # unidad afirmado: la calculadora de Trabajo
        # recupera su ratio.
        conceptos.add("ratio")
        conceptos.add("ratio_unidad")
        conceptos.add("division_unidad")
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"calculo", "calculo_grupo", "peso_total",
             "valor_central_grupo", "parte_cien",
             "cada_grupo", "por_grupo", "dimension",
             "cada", "agrupacion_clasica",
             "total_clasico"})

    # Filtrar: conservar, mantener o dejar solo, solamente
    # o unicamente unas filas que cumplen una condicion es
    # filtrar; dejar una sola copia de cada repetido sigue
    # en quitar repetidos, la ultima fila de cada grupo en
    # la suya y dejar solo unas columnas en seleccionar.
    conserva_1 = verbo_afirmado_4(
        ("conserva", "conservar", "conservando", "manten",
         "mantener", "manteniendo", "deja", "dejar",
         "dejando", "quedate", "quedarme", "quedarse"))
    # Solo pegado al verbo: «deja una sola» o «dejame
    # uno solo» de lo que sale varias veces es quitar
    # repetidos, no filtrar por condicion.
    solo_3 = any(
        j in (i - 1, i + 1)
        for i in conserva_1
        for j in sin_negar_6(
            ("solo", "sola", "solamente",
             "unicamente")))
    if (conserva_1 and solo_3
            and "parte_fecha" not in conceptos
            and "elegir_columnas" not in conceptos
            and "renombrar_columna" not in conceptos
            and "primeras_filas" not in conceptos
            and not cerca_9(
                ("principio", "comienzo", "primeras",
                 "primeros"),
                ("linea", "lineas", "fila", "filas",
                 "registro", "registros"), 4)
            and not sin_negar_6(
                ("repetid", "duplicad", "calcad", "copia",
                 "ejemplar", "columna", "columnas",
                 "campo", "campos", "ultima", "ultimo",
                 "primera", "primeras", "primeros"))):
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.add("filtro_fuerte")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar", "dimension",
             "cada", "por_grupo", "cada_grupo",
             "agrupacion_clasica", "total_clasico"})

    # Filas sin pareja: quedarse, dejar o mostrar los que
    # no tienen correspondencia, equivalente o pareja en
    # el catalogo, la lista o la otra tabla es filas sin
    # pareja, como los que no estan o no aparecen en esa
    # fuente, no filtrar por estado; buscar parecidos en
    # otra tabla sigue en su pieza, unir dos tablas en
    # unir y comprobar si dos grupos son equivalentes en
    # equivalencia. «No tienen correspondencia» es la
    # senal afirmada: solo la apaga un buscar, mostrar o
    # dejar negado justo antes de la tarea.
    correspondencia_1 = posiciones_3(
        ("correspondencia", "equivalente",
         "equivalentes", "pareja", "contrapartida"))
    sin_correspondencia_1 = cerca_9(
        ("no", "sin"),
        ("correspondencia", "equivalente",
         "equivalentes", "pareja", "contrapartida"), 3)
    fuente_1 = cerca_9(
        ("correspondencia", "equivalente",
         "equivalentes", "pareja", "contrapartida"),
        ("catalogo", "lista", "tabla", "registro",
         "padron", "listado", "almacen", "inventario",
         "censo", "fichero", "archivo"), 5)
    ausencia_2 = posiciones_3(
        ("estan", "esta", "aparecen", "aparece",
         "figuran", "figura", "constan", "consta",
         "salen", "sale"))
    senal_ausencia_1 = (
        cerca_9(
            ("no", "sin"),
            ("estan", "esta", "aparecen", "aparece",
             "figuran", "figura", "constan", "consta",
             "salen", "sale"), 3)
        and cerca_9(
            ("estan", "esta", "aparecen", "aparece",
             "figuran", "figura", "constan", "consta",
             "salen", "sale"),
            ("catalogo", "lista", "tabla", "registro",
             "padron", "listado", "almacen",
             "inventario", "censo", "fichero",
             "archivo"), 5))
    tarea_negada_1 = any(
        tokens[i] in ("no", "sin", "ni", "nunca",
                      "tampoco", "jamas")
        and i + 1 < len(tokens)
        and tokens[i + 1] in (
            "buscar", "busca", "mostrar", "muestra",
            "dejar", "deja", "quedate", "quedarme",
            "ver", "sacar", "listar")
        and any(i < j <= i + 8
                for j in correspondencia_1 + ausencia_2)
        for i in range(len(tokens)))
    if (((correspondencia_1 and sin_correspondencia_1
            and fuente_1) or senal_ausencia_1)
            and not tarea_negada_1):
        conceptos.add("sin_pareja_llano")
        conceptos.add("pareja")
        conceptos.add("otra_tabla")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "quedarse", "solo",
             "ratio_nombre", "dimension", "nueva",
             "cada", "por_grupo", "cada_grupo",
             "agrupacion_clasica", "total_clasico",
             "equivalencia_tost", "grupo", "comprobar",
             "parecidos_entre_listas", "parecido"})
    elif (tarea_negada_1
            and (senal_ausencia_1
                 or (correspondencia_1
                     and sin_correspondencia_1
                     and fuente_1))
            and verbo_afirmado_4(
                ("filtrar", "filtra", "conserva",
                 "conservar", "deja", "dejar"))):
        # Buscar los sin pareja negado no nombra su pieza:
        # filtrar afirmado sigue en filtrar.
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.difference_update(
            {"sin_pareja_llano", "pareja", "otra_tabla",
             "buscar", "dimension"})

    # -- el oficio manda sobre la palabra
    # suelta (una sola linea por grupo, la mas reciente,
    # en quedarse con la ultima fila de cada grupo y no
    # en filtrar, y el tanto por ciento de lo ingresado
    # que se lleva un concepto en cada local en agrupar
    # con calculo y no en contar valores). --
    def negado_6(posicion, ventana=3):
        return any(
            t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, posicion - ventana):
                            posicion])

    def sin_negar_7(raices, ventana=3):
        return [i for i in posiciones_3(raices)
                if not negado_6(i, ventana)]

    # Ultima fila de cada grupo: dejar, quedarse o
    # conservar una sola linea, fila, ficha o registro
    # por cada grupo, cuando la que queda es la mas
    # reciente, la mas nueva o la ultima, es quedarse con
    # la ultima fila de cada grupo; dejar solo unas filas
    # que cumplen una condicion sigue en filtrar y una
    # sola copia de lo repetido en quitar repetidos.
    una_sola_2 = [
        i for i in sin_negar_7(
            ("sola", "solo", "unica", "unico"), 4)
        if any(tokens[j] in ("una", "un")
               for j in range(max(0, i - 2), i + 3)
               if j < len(tokens))]
    fila_una_1 = [
        i for i in sin_negar_7(
            ("linea", "lineas", "fila", "filas", "ficha",
             "fichas", "registro", "registros", "renglon",
             "renglones"), 4)
        if any(abs(i - j) <= 3 for j in una_sola_2)]
    por_grupo_1 = (
        any(tokens[j] in ("por", "cada")
            for i in fila_una_1
            for j in range(i, min(len(tokens), i + 5)))
        or sin_negar_7(("cada",), 4))
    reciente_1 = afirmadas_4(
        ("reciente", "recientes", "nueva", "nuevo",
         "nuevas", "nuevos", "ultima", "ultimo",
         "ultimas", "ultimos"))
    if (una_sola_2 and fila_una_1 and por_grupo_1
            and reciente_1
            and not sin_negar_7(
                ("copia", "copias", "ejemplar",
                 "ejemplares", "columna", "columnas",
                 "campo", "campos"), 4)):
        conceptos.add("ultima_ficha")
        conceptos.add("ultima_fila")
        conceptos.add("cada_grupo")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse",
             "filtro_fuerte", "repetidas_fila",
             "repetido", "duplicado",
             "repetidos_deja_uno", "quitar",
             "primeras_filas", "agrupar",
             "agrupacion_clasica", "por_grupo",
             "total_clasico", "historico_cambios",
             "dimension", "cada"})
    elif (posiciones_3(
            ("reciente", "recientes", "ultima",
             "ultimo"))
            and not reciente_1
            and (sin_negar_7(("filtrar", "filtra"), 3)
                 or sin_negar_7(
                     ("repetid", "duplicad", "copia",
                      "copias"), 3))):
        # La mas reciente negada no enciende su pieza:
        # filtrar o quitar repetidos afirmado manda.
        conceptos.difference_update(
            {"ultima_ficha", "ultima_fila",
             "historico_cambios"})
        if sin_negar_7(("repetid", "duplicad"), 3):
            conceptos.add("repetidas_fila")
            conceptos.add("repetidos_deja_uno")
            conceptos.difference_update(
                {"filtrar", "filtro_quedarse",
                 "filtro_fuerte"})
        else:
            conceptos.add("filtrar")
            conceptos.add("filtro_quedarse")
            conceptos.add("filtro_fuerte")
            conceptos.difference_update(
                {"repetidas_fila", "repetido",
                 "duplicado", "repetidos_deja_uno"})

    # Parte sobre cien por grupo: el tanto por ciento o
    # porcentaje de una magnitud de dinero (lo ingresado,
    # lo facturado, lo vendido, las ventas, los
    # ingresos) que se lleva, supone, representa, aporta
    # o corresponde a un concepto, en cada grupo o por
    # cada grupo, es la parte sobre cien de agrupar con
    # calculo; que porcentaje de pedidos cumple algo
    # sigue en contar valores, el tanto por ciento en
    # cada fila en la calculadora de Trabajo y lo que me
    # queda tras pagar en el margen de la calculadora.
    tanto_1 = [
        i for i in posiciones_3(("porcentaje",))
        if afirmada_3(i) or (
            i and tokens[i - 1] == "que"
            and not negado_6(i, 3))] + [
        i for i in range(len(tokens) - 2)
        if tokens[i:i + 3] == ["tanto", "por", "ciento"]
        and (afirmada_3(i) or (
            i and tokens[i - 1] == "que"
            and not negado_6(i, 3)))]
    magnitud_1 = [
        i for i in sin_negar_7(
            ("ingresad", "ingreso", "facturad",
             "facturacion", "vendid", "venta", "cobrad",
             "gasto", "importe", "total"), 4)
        if any(abs(i - j) <= 7 for j in tanto_1)]
    lleva_1 = sin_negar_7(
        ("lleva", "llevan", "supone", "suponen",
         "representa", "representan", "aporta",
         "aportan", "corresponde", "corresponden"), 4)
    grupo_5 = (
        secuencia_4("en", "cada")
        or secuencia_4("por", "cada")
        or cerca_9(("cada",),
                   ("local", "tienda", "sede", "canal",
                    "zona", "oficina", "almacen",
                    "delegacion", "familia", "grupo"), 3))
    # El cada tras una negacion que llega despues del
    # tanto por ciento es de la tarea negada («..., no
    # que parte se lleva en cada tienda»); el cada de la
    # tarea afirmada no lleva negacion entre el tanto y
    # el, aunque la negacion abra la frase («no contar
    # valores; que tanto por ciento ... en cada local»).
    grupo_afirmado_1 = bool(tanto_1) and any(
        not any(t in ("no", "sin", "ni", "nunca",
                      "tampoco", "jamas")
                for t in tokens[min(tanto_1):i])
        for i in sin_negar_7(("cada",), 4)
        if i + 1 < len(tokens) and tokens[i + 1] in (
            "local", "tienda", "sede", "canal", "zona",
            "oficina", "almacen", "delegacion",
            "familia", "grupo", "comercial", "region",
            "provincia", "departamento", "area"))
    if (tanto_1 and magnitud_1 and grupo_5
            and grupo_afirmado_1
            and (lleva_1 or grupo_afirmado_1)
            and not sin_negar_7(
                ("pedido", "pedidos", "entrega",
                 "entregas", "facturas", "clientes",
                 "socios", "envios"), 4)
            and not secuencia_4("cada", "fila")
            and not secuencia_4("cada", "linea")):
        conceptos.add("parte_cien")
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        conceptos.difference_update(
            {"cada_categoria", "proporcion_suelta",
             "cien_proporcion", "veces_peso",
             "proporcion", "total_clasico", "ratio",
             "ratio_unidad", "division_unidad",
             "calculo_fila", "margen_queda",
             "agrupacion_clasica", "cada"})
    elif (posiciones_3(
            ("ingresad", "facturad", "vendid"))
            and not afirmadas_4(
                ("ingresad", "facturad", "vendid"))
            and tanto_1
            and sin_negar_7(
                ("pedido", "pedidos", "entrega",
                 "entregas", "envios"), 4)):
        # La parte por grupo negada no apaga contar
        # valores afirmado: el porcentaje de pedidos que
        # cumple algo sigue en frecuencias.
        conceptos.add("cien_proporcion")
        conceptos.add("proporcion_suelta")
        conceptos.difference_update(
            {"parte_cien", "calculo_grupo",
             "calculo", "peso_total",
             "valor_central_grupo", "agrupar"})

    # -- el oficio manda sobre la palabra
    # suelta (cada sin grupo no es agrupar, comparar dos
    # grupos o dos versiones no es resumir ni contar, el
    # tamano de muestra para detectar un efecto es su
    # pieza, empezar en la mesa de calculo con la tabla
    # preparada es elegir tabla, y lo conservado o negado
    # no manda al reves: acentos conservados no se quitan
    # y normas de calidad negadas no se aplican). --
    agrupar_4 = {
        "agrupar", "agrupacion_clasica", "por_grupo",
        "cada_grupo", "total_clasico", "segun_grupo",
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total", "cada"}

    # Unico ejemplar de lo grabado calcado: lo mismo
    # grabado, registrado o metido dos veces, calcado o
    # identico, quedandose con un unico ejemplar o copia
    # de cada uno, es quitar repetidos; una sola linea
    # por grupo, la mas reciente, sigue en su pieza y el
    # total por grupo en agrupar.
    calcado_2 = sin_negar_7(
        ("calcad", "identic", "repetid", "duplicad"), 5)
    dos_veces_1 = (
        secuencia_4("dos", "veces")
        or secuencia_4("varias", "veces")
        or secuencia_4("dos", "ocasiones"))
    ejemplar_2 = [
        i for i in sin_negar_7(
            ("ejemplar", "ejemplares", "copia",
             "copias"), 4)
        if any(tokens[j] in (
                "unico", "unica", "solo", "sola", "un",
                "una")
               for j in range(max(0, i - 3), i + 2)
               if j < len(tokens))]
    if ((calcado_2 or (dos_veces_1 and sin_negar_7(
            ("mismo", "misma"), 5)))
            and ejemplar_2
            and not sin_negar_7(("palabras",), 4)):
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.difference_update(
            agrupar_4 | {"ultima_ficha", "ultima_fila",
                         "historico_cambios", "dimension"})
    elif (posiciones_3(("calcad", "identic"))
            and not calcado_2
            and sin_negar_7(("agrupa", "agrupar"), 4)):
        # Lo calcado negado no enciende quitar repetidos:
        # agrupar afirmado sigue en agrupar.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.difference_update(
            {"repetidas_fila", "repetidos_deja_uno",
             "duplicado", "repetido"})

    # Parte de la fecha en columnas distintas: extraer,
    # sacar u obtener el ano, mes, dia, trimestre o
    # semana de cada fecha, en columnas o campos
    # distintos o separados, es sacar parte de la fecha;
    # el total por ano o por mes sigue en agrupar y los
    # dias entre dos fechas en calcular con fechas.
    parte_3 = sin_negar_7(
        ("ano", "mes", "dia", "dias", "trimestre",
         "semana", "hora"), 4)
    fecha_4 = sin_negar_7(("fecha", "fechas"), 4)
    extrae_1 = sin_negar_7(
        ("extrae", "extraer", "saca", "sacar", "obten",
         "obtener", "separa", "separar"), 2)
    columnas_2 = [
        i for i in sin_negar_7(
            ("columna", "columnas", "campo", "campos"), 4)
        if any(tokens[j] in (
                "distinta", "distintas", "distinto",
                "distintos", "separada", "separadas",
                "separado", "separados", "nueva",
                "nuevo", "aparte")
               for j in range(max(0, i - 3), i + 4)
               if j < len(tokens))]
    if (parte_3 and fecha_4 and extrae_1
            and (columnas_2
                 or secuencia_4("cada", "fecha"))):
        conceptos.add("parte_fecha")
        conceptos.difference_update(
            agrupar_4 | {"dias_entre",
                         "fechas_operacion",
                         "partir_texto", "dividir",
                         "parte_del_texto", "dimension"})
    elif (posiciones_3(
            ("extrae", "extraer", "saca", "sacar"))
            and not extrae_1
            and sin_negar_7(("agrupa", "agrupar"), 4)):
        # Sacar la parte negado no enciende su pieza:
        # agrupar afirmado sigue en agrupar.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.difference_update({"parte_fecha"})

    # Entrada de la mesa: empezar, arrancar, abrir o
    # comenzar en la mesa de calculo o banco R con la
    # tabla preparada o que viene de Trabajo es elegir
    # tabla; elegir unas columnas sigue en seleccionar y
    # renombrar y unir dos tablas en unir.
    mesa_1 = [
        i for i in sin_negar_7(("mesa", "banco"), 5)
        if any(tokens[j] in ("calculo", "r")
               for j in range(i, min(len(tokens), i + 4)))]
    empieza_1 = sin_negar_7(
        ("empieza", "empezar", "empezando", "arranca",
         "arrancar", "abre", "abrir", "comienza",
         "comenzar", "inicia", "iniciar"), 2)
    tabla_1 = sin_negar_7(("tabla",), 5)
    preparada_1 = cerca_9(
        ("tabla",),
        ("preparad", "prepare", "lista", "listo",
         "trabajo"), 7)
    if (mesa_1 and empieza_1 and tabla_1
            and preparada_1):
        conceptos.add("elegir_tabla_r")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna",
             "unir", "otra_tabla", "clave",
             "conciliar", "conciliar_dos", "columna",
             "dimension", "cada"})
    elif (posiciones_3(
            ("empieza", "empezar", "arranca",
             "arrancar"))
            and not empieza_1
            and posiciones_3(("mesa", "banco"))
            and sin_negar_7(
                ("elige", "elegir", "escoge",
                 "escoger"), 4)):
        # Empezar en la mesa negado no enciende elegir
        # tabla: elegir columnas afirmado manda.
        conceptos.add("elegir_columnas")
        conceptos.difference_update({"elegir_tabla_r"})

    # Medida media de dos grupos comparados: el ticket,
    # gasto o importe medio de quienes o los que hacen
    # algo, comparado o frente a quienes o los que no,
    # es comparar grupos; la media de una columna sin
    # grupos sigue en resumir y mas de dos grupos en
    # comparar mas de dos grupos.
    medida_4 = sin_negar_7(
        ("medio", "media", "promedio"), 4)
    comparado_1 = sin_negar_7(
        ("comparado", "comparada", "comparar",
         "compara", "frente", "contra", "versus"), 2)
    grupo_6 = (
        bool(sin_negar_7(("quienes",), 4))
        or secuencia_4("los", "que")
        or secuencia_4("las", "que")
        or secuencia_4("con", "el", "de")
        or secuencia_4("con", "la", "de")
        or secuencia_4("con", "los", "de")
        or secuencia_4("con", "las", "de"))
    if (medida_4 and comparado_1 and grupo_6
            and not sin_negar_7(
                ("tres", "cuatro", "cinco", "varios",
                 "varias"), 4)
            and not secuencia_4("antes", "y", "despues")):
        conceptos.add("dos_grupos_distinto")
        conceptos.add("comparar")
        conceptos.difference_update(
            agrupar_4 | {"resumir_columna",
                         "valor_central", "dispersion",
                         "dispersion_llano", "atipico",
                         "fuera_normal",
                         "no_encaja_resto", "calculo",
                         "dimension"})
    elif (posiciones_3(
            ("comparado", "comparar", "compara"))
            and not comparado_1
            and sin_negar_7(
                ("resume", "resumir", "resumen"), 2)):
        # Comparar grupos negado no enciende su pieza:
        # resumir una columna afirmado manda.
        conceptos.add("resumir_columna")
        conceptos.add("valor_central")
        conceptos.difference_update(
            {"dos_grupos_distinto", "comparar",
             "diferencia"})

    # Proporcion de la version A con la B: comparar la
    # proporcion, conversion o tasa de la version o
    # variante A con la B, en un experimento o prueba,
    # es comparar conversion A/B; la proporcion de un
    # solo conjunto sigue en contar valores y comparar
    # dos grupos sin versiones en comparar grupos.
    version_2 = [
        i for i in sin_negar_7(
            ("version", "variante"), 4)
        if any(tokens[j] in ("a", "b")
               for j in range(i, min(len(tokens), i + 3)))]
    letras_ab_1 = (
        any(tokens[j] == "a"
            for i in version_2
            for j in range(i, min(len(tokens), i + 10)))
        and any(tokens[j] == "b"
                for i in version_2
                for j in range(
                    i, min(len(tokens), i + 10))))
    proporcion_2 = sin_negar_7(
        ("proporcion", "conversion", "tasa", "clics",
         "clic", "convierte", "convierten"), 4)
    experimento_2 = sin_negar_7(
        ("experimento", "prueba"), 4)
    compara_1 = sin_negar_7(
        ("compara", "comparar", "comparado", "mejor",
         "frente"), 2)
    if (version_2 and letras_ab_1
            and (proporcion_2 or experimento_2)
            and (compara_1 or experimento_2)):
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
        conceptos.add("conversion")
        conceptos.add("version")
        conceptos.difference_update(
            {"cada_categoria", "veces_cada",
             "proporcion_suelta", "proporcion",
             "cien_proporcion", "veces_peso",
             "total_clasico", "cada_grupo",
             "por_grupo", "cada", "dimension"})
    elif (posiciones_3(("version", "variante"))
            and not version_2
            and proporcion_2
            and sin_negar_7(
                ("cuenta", "contar", "cuentas"), 4)):
        # La version A/B negada no enciende su pieza:
        # contar la proporcion afirmado sigue en contar
        # valores.
        conceptos.add("cien_proporcion")
        conceptos.add("proporcion_suelta")
        conceptos.difference_update(
            {"ab_resultado", "senal_ab", "conversion",
             "version", "comparar",
             "dos_grupos_distinto"})

    # Tamano de muestra para detectar un efecto: el
    # tamano de muestra, o cuanta gente o personas, que
    # hace falta o se necesita para detectar, encontrar
    # o ver un efecto o una diferencia es calcular el
    # tamano de muestra necesario; la muestra de
    # auditoria sigue en su pieza y comprobar las reglas
    # en comprobar calidad.
    muestra_2 = [
        i for i in sin_negar_7(("muestra",), 4)
        if any(tokens[j] in (
                "tamano", "cuantas", "cuantos",
                "cuanta", "cuanto", "numero", "personas",
                "gente", "participantes", "necesito",
                "necesita", "necesario", "necesaria")
               for j in range(max(0, i - 6), i + 4)
               if j < len(tokens))]
    detectar_2 = sin_negar_7(
        ("detectar", "encontrar", "descubrir"), 4)
    efecto_1 = [
        i for i in sin_negar_7(
            ("efecto", "diferencia", "cambio"), 4)
        if any(abs(i - j) <= 6 for j in detectar_2)]
    if (muestra_2 and detectar_2 and efecto_1
            and not sin_negar_7(("auditoria",), 4)):
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "reglas", "comprobar",
             "cumplen", "muestra_auditoria",
             "dimension", "cada"})
    elif (posiciones_3(("tamano",))
            and not muestra_2
            and sin_negar_7(("calidad",), 4)
            and sin_negar_7(
                ("cumplen", "aplica", "aplicar",
                 "comprueba", "comprobar"), 4)):
        # El tamano de muestra negado no enciende su
        # pieza: comprobar la calidad afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update({"tamano_muestra"})

    # Mayusculas conservando los acentos: pasar a
    # mayusculas o minusculas conservando, manteniendo o
    # respetando los acentos o tildes, o sin quitarlos,
    # es poner mayusculas o minusculas; quitar los
    # acentos afirmado sigue en quitar acentos.
    caso_2 = sin_negar_7(
        ("mayusculas", "mayuscula", "minusculas",
         "minuscula"), 4)
    acentos_1 = posiciones_3(("acentos", "tildes"))
    conserva_2 = cerca_9(
        ("conservando", "conserva", "manteniendo",
         "mantiene", "respetando", "respeta", "dejando",
         "deja"),
        ("acentos", "tildes"), 4)
    quitar_acentos_negado_1 = any(
        tokens[i] in ("no", "sin", "ni", "nunca",
                      "tampoco", "jamas")
        and any(i < j <= i + 4
                for j in posiciones_3(
                    ("quitar", "quita", "eliminar",
                     "elimina", "borrar", "borra")))
        and acentos_1
        for i in range(len(tokens)))
    if caso_2 and (conserva_2
                   or quitar_acentos_negado_1):
        conceptos.add("caso_mayusculas")
        conceptos.difference_update(
            {"quitar_acentos", "quitar"})
    elif (posiciones_3(
            ("mayusculas", "mayuscula", "minusculas",
             "minuscula"))
            and not caso_2
            and acentos_1
            and sin_negar_7(
                ("quitar", "quita", "eliminar",
                 "elimina"), 2)):
        # Las mayusculas negadas no encienden su pieza:
        # quitar los acentos afirmado manda.
        conceptos.add("quitar_acentos")
        conceptos.difference_update({"caso_mayusculas"})

    # Forma de cada codigo sin normas de calidad:
    # revisar, mirar o comprobar la forma, el formato o
    # la estructura de cada codigo o dato, con las
    # normas o reglas de calidad negadas, es comprobar
    # datos; aplicar las normas o reglas de calidad
    # afirmado sigue en comprobar calidad. Normas vale
    # como reglas al negar la calidad.
    forma_1 = sin_negar_7(
        ("forma", "formato", "estructura"), 4)
    codigo_2 = sin_negar_7(("codigo", "codigos"), 4)
    normas_1 = posiciones_3(("normas", "reglas"))
    normas_negadas_1 = any(
        any(t in ("no", "sin", "ni", "nunca", "tampoco",
                  "jamas")
            for t in tokens[max(0, i - 6):i])
        and any(abs(i - j) <= 4
                for j in posiciones_3(("calidad",)))
        for i in normas_1)
    if forma_1 and codigo_2 and normas_negadas_1:
        conceptos.add("comprobar_formato")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "reglas", "comprobar",
             "cumplen", "negativo", "falta", "blanco",
             "dimension", "cada"})
    elif (posiciones_3(
            ("forma", "formato", "estructura"))
            and not forma_1
            and normas_1
            and not normas_negadas_1
            and sin_negar_7(("calidad",), 4)):
        # La forma negada no enciende comprobar datos:
        # aplicar las normas de calidad afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update(
            {"comprobar_formato"})

    # Total en cada renglon: en cada renglon, fila o
    # linea, calcular el total o importe sumando,
    # restando o combinando conceptos o columnas de esa
    # misma fila es la calculadora de Trabajo; el total
    # por grupo sigue en agrupar y la suma acumulada en
    # su pieza.
    cada_fila_1 = [
        i for i in sin_negar_7(("cada",), 4)
        if i + 1 < len(tokens) and tokens[i + 1] in (
            "renglon", "fila", "linea", "registro",
            "ficha")]
    sumando_1 = sin_negar_7(
        ("sumando", "suma", "sumar", "restando",
         "resta", "calcula", "calcular", "calculando"),
        4)
    if (cada_fila_1 and sumando_1
            and not sin_negar_7(
                ("acumulado", "acumulada", "corrida"),
                4)):
        conceptos.add("calculo_fila")
        conceptos.add("operacion_columnas")
        conceptos.difference_update(
            agrupar_4 | {"calculo", "calculo_grupo",
                         "dimension"})
    elif (posiciones_3(("sumar", "sumando"))
            and not sin_negar_7(
                ("sumar", "sumando"), 4)
            and sin_negar_7(("agrupa", "agrupar"), 4)):
        # Sumar en cada renglon negado no enciende la
        # calculadora: agrupar afirmado sigue en agrupar.
        conceptos.add("agrupacion_clasica")
        conceptos.add("por_grupo")
        conceptos.add("total_clasico")
        conceptos.difference_update(
            {"calculo_fila", "operacion_columnas"})

    # -- el oficio manda sobre la palabra
    # suelta (un renglon sin ni un solo dato esta vacio
    # entero y no incompleto, que dos aparatos concuerden
    # midiendo lo mismo es concordancia de metodos y no un
    # experimento de versiones, cuanta gente hace falta
    # para detectar una mejora es el tamano de muestra
    # necesario, cambiar cada abreviatura por su palabra
    # entera es buscar y reemplazar aunque contar palabras
    # venga negado, y lo negado antepuesto no manda al
    # reves al girar filas y columnas). --
    agrupar_5 = {
        "agrupar", "agrupacion_clasica", "por_grupo",
        "cada_grupo", "total_clasico", "segun_grupo",
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total", "cada"}

    # Renglon sin ni un solo dato: quitar los renglones,
    # filas, lineas, fichas o registros que no traen ni
    # un solo dato, ningun dato o ningun valor, o que
    # estan completamente vacios o en blanco, es quitar
    # filas vacias; descartar las que tienen alguna
    # casilla o celda vacia en las columnas necesarias
    # sigue en filas incompletas y rellenar los huecos en
    # rellenar vacios. El «no traen ni un solo dato» es la
    # descripcion de la fila vacia, no una tarea negada.
    entera_4 = []
    for i, token in enumerate(tokens):
        if token in ("completamente", "totalmente",
                     "enteramente") and any(
                tokens[j].startswith(
                    ("vacia", "vacio", "blanco"))
                for j in range(
                    i, min(len(tokens), i + 3))):
            entera_4.append(i)
        elif token == "ni" and tokens[i:i + 3] in (
                ["ni", "un", "solo"],
                ["ni", "una", "sola"]):
            entera_4.append(i)
        elif token.startswith("ningun") and any(
                tokens[j].startswith(
                    ("dato", "valor", "casilla",
                     "celda"))
                for j in range(
                    i, min(len(tokens), i + 3))):
            entera_4.append(i)
    fila_4 = posiciones_3(
        ("renglon", "renglones", "fila", "filas",
         "linea", "lineas", "ficha", "fichas",
         "registro", "registros"))
    quitar_4 = sin_negar_7(
        ("quita", "quitar", "quites", "elimina",
         "eliminar", "descarta", "descartar", "borra",
         "borrar", "tira", "tirar"), 3)
    alguna_1 = [
        i for i in sin_negar_7(
            ("alguna", "algun", "alguno"), 3)
        if any(tokens[j].startswith(
                ("casilla", "celda", "campo",
                 "columna"))
               for j in range(
                   i, min(len(tokens), i + 3)))]
    entera_negada_1 = [
        i for i in entera_4
        if tokens[i] in ("completamente", "totalmente",
                         "enteramente")
        and negado_6(i, 5)]
    entera_afirmada_1 = [
        i for i in entera_4
        if i not in entera_negada_1
        and (any(j < i for j in quitar_4)
             or (quitar_4 and not alguna_1))]
    if fila_4 and entera_afirmada_1:
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"filas_incompletas", "traer_dato",
             "traer_otra", "unir", "unir_tablas_llano",
             "filtrar", "filtro_quedarse",
             "filtro_fuerte", "espacios_sobrantes",
             "solo", "dimension"})
    elif alguna_1 and entera_4:
        # Las vacias enteras negadas no encienden su
        # pieza: las de alguna casilla vacia afirmadas
        # siguen en filas incompletas.
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"filas_en_blanco", "espacios_sobrantes"})

    # Concordancia de dos metodos: comprobar si dos
    # aparatos, metodos o instrumentos concuerdan o
    # coinciden midiendo lo mismo, con la diferencia
    # contra o frente a su media o promedio, es medir si
    # concuerdan dos metodos; comparar la proporcion o
    # conversion de la version A con la B sigue en
    # conversion A/B y el acuerdo entre jueces en su
    # pieza.
    concuerda_1 = sin_negar_7(
        ("concuerd", "concord", "coincid"), 6)
    mismo_2 = (
        secuencia_4("midiendo", "lo", "mismo")
        or secuencia_4("miden", "lo", "mismo")
        or secuencia_4("medir", "lo", "mismo")
        or cerca_9(
            ("diferencia",),
            ("media", "promedio"), 5))
    if (concuerda_1 and mismo_2
            and not sin_negar_7(
                ("jueces", "juez", "evaluadores"), 4)):
        conceptos.add("concordancia_metodos")
        conceptos.difference_update(
            {"ab_resultado", "senal_ab", "conversion",
             "version", "acuerdo_jueces",
             "equivalencia_tost", "comparar",
             "dos_grupos_distinto", "diferencia",
             "calculo", "dimension"})
    elif (posiciones_3(("concuerd", "concord", "coincid"))
            and not concuerda_1
            and sin_negar_7(("version", "variante"), 4)
            and sin_negar_7(
                ("conversion", "proporcion", "clics"),
                4)):
        # La concordancia negada no enciende su pieza:
        # comparar la version A con la B afirmado manda.
        conceptos.add("ab_resultado")
        conceptos.add("senal_ab")
        conceptos.add("conversion")
        conceptos.add("version")
        conceptos.difference_update(
            {"concordancia_metodos"})

    # Cuanta gente para detectar la mejora: cuanta gente,
    # personas o participantes hace falta, se necesita o
    # hay que reunir en el estudio o ensayo para poder
    # detectar, ver o encontrar la mejora, el efecto o la
    # diferencia buscada es calcular el tamano de muestra
    # necesario; la muestra de auditoria sigue en su
    # pieza y comprobar las reglas en comprobar calidad.
    gente_1 = [
        i for i in posiciones_3(
            ("cuanta", "cuantas", "cuantos", "cuanto"))
        if not negado_6(i, 2)
        and any(tokens[j] in (
                "gente", "personas", "persona",
                "participantes", "participante",
                "pacientes", "voluntarios",
                "voluntarias")
               for j in range(
                   i, min(len(tokens), i + 3)))]
    falta_4 = (
        secuencia_4("hace", "falta")
        or secuencia_4("hay", "que", "reunir")
        or bool(sin_negar_7(
            ("necesito", "necesita", "necesitan",
             "necesario", "necesaria", "reunir",
             "reclutar"), 4)))
    detectar_3 = [
        i for i in sin_negar_7(
            ("detectar", "encontrar", "descubrir",
             "ver"), 4)
        if any(tokens[j].startswith(
                ("mejora", "efecto", "diferencia",
                 "cambio"))
               for j in range(
                   i, min(len(tokens), i + 6)))]
    if gente_1 and falta_4 and detectar_3:
        conceptos.add("tamano_muestra")
        conceptos.difference_update(
            {"calidad", "calidad_regla",
             "calidad_aviso", "reglas", "comprobar",
             "cumplen", "falta", "mejor", "mejor_que",
             "buscar", "muestra_auditoria",
             "total_clasico", "dimension", "cada"})
    elif (posiciones_3(
            ("cuanta", "cuantas", "cuantos"))
            and not gente_1
            and sin_negar_7(("calidad",), 4)
            and sin_negar_7(
                ("cumplen", "reglas", "normas"), 4)):
        # La gente para detectar negada no enciende su
        # pieza: comprobar la calidad afirmado manda.
        conceptos.add("calidad_regla")
        conceptos.add("calidad")
        conceptos.difference_update({"tamano_muestra"})

    # Cambiar cada abreviatura por su palabra: cambiar,
    # sustituir o reemplazar cada abreviatura, sigla o
    # texto corto por su palabra o forma entera, con
    # contar que palabras se repiten negado en cualquier
    # orden, es buscar y reemplazar; el «cada» de una
    # sustitucion no agrupa y contar las palabras
    # repetidas afirmado sigue en su pieza.
    cambio_2 = [
        i for i in sin_negar_7(
            ("cambia", "cambiar", "sustituye",
             "sustituir", "reemplaza", "reemplazar"), 3)]
    cada_por_1 = [
        i for i in posiciones_3(("cada",))
        if any(j < i <= j + 3 for j in cambio_2)
        and any(tokens[j] == "por"
               for j in range(
                   i, min(len(tokens), i + 5)))]
    contar_1 = posiciones_3(
        ("contar", "cuenta", "cuentan", "cuente"))
    palabras_1 = posiciones_3(("palabras", "palabra"))
    repiten_1 = posiciones_3(
        ("repiten", "repite", "repetidas",
         "repetidos"))
    contar_palabras_negado_1 = any(
        negado_6(i, 3) for i in contar_1) and bool(
            palabras_1) and bool(repiten_1)
    contar_palabras_1 = any(
        not negado_6(i, 3) for i in contar_1) and bool(
            palabras_1) and bool(repiten_1)
    if (cambio_2 and cada_por_1
            and (contar_palabras_negado_1
                 or sin_negar_7(
                     ("abreviatura", "sigla",
                      "aparicion", "apariciones"),
                     4))):
        conceptos.add("buscar_reemplazar")
        conceptos.difference_update(
            agrupar_5 | {"palabras", "palabras_texto",
                         "aparece", "repetido",
                         "como_texto", "convertir",
                         "texto_tipo", "dimension"})
    elif (posiciones_3(
            ("cambia", "cambiar", "sustituye",
             "sustituir"))
            and not cambio_2
            and contar_palabras_1):
        # Cambiar cada abreviatura negado no enciende
        # buscar y reemplazar: contar las palabras que
        # se repiten afirmado manda.
        conceptos.add("palabras_texto")
        conceptos.add("palabras")
        conceptos.difference_update(
            agrupar_5 | {"buscar_reemplazar"})

    # Girar filas y columnas: pasar, convertir o girar de
    # filas a columnas afirmado, con convertir columnas
    # en filas negado antepuesto o pospuesto, es filas a
    # columnas y lo negado no manda al reves; convertir
    # las columnas en filas afirmado, con el giro
    # contrario negado, sigue en columnas a filas.
    giro_fc_1 = [
        i for i in posiciones_3(("filas", "fila"))
        if tokens[i + 1:i + 3] == ["a", "columnas"]
        or tokens[i + 1:i + 3] == ["a", "columna"]]
    giro_cf_1 = [
        i for i in posiciones_3(
            ("columnas", "columna"))
        if tokens[i + 1:i + 3] in (
            ["en", "filas"], ["a", "filas"],
            ["en", "fila"], ["a", "fila"])]
    fc_afirmado_1 = [
        i for i in giro_fc_1 if not negado_6(i, 6)]
    cf_afirmado_1 = [
        i for i in giro_cf_1 if not negado_6(i, 6)]
    if fc_afirmado_1 and not cf_afirmado_1:
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            agrupar_5 | {"columnas_a_filas",
                         "conversion", "convertir",
                         "girar", "dimension"})
    elif (cf_afirmado_1 and giro_fc_1
            and not fc_afirmado_1):
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            agrupar_5 | {"filas_a_columnas",
                         "conversion", "convertir",
                         "dimension"})

    # -- el oficio manda sobre la palabra
    # suelta (una linea cuyo valor no se puede interpretar
    # como el tipo que toca es una fila con error que se
    # retira, comprobar mis normas con su contenido es
    # comprobar calidad aunque no se diga calidad,
    # equivalente pegado a columna y a una tabla destino es
    # volcar en otra tabla y no equivalencia entre grupos,
    # que una fecha caiga en laborable o festivo segun el
    # calendario es aplicar un calendario aunque sea de
    # vencimiento, lo previsto frente a lo contado es
    # comparar esperado y real y no unir dos tablas, los
    # grupos a la vez en varias medidas es comparar varias
    # medidas a la vez, y que el instrumento nuevo y el de
    # referencia concuerden midiendo lo mismo es
    # concordancia de metodos y no comparar contra una
    # referencia). --
    agrupar_6 = {
        "agrupar", "agrupacion_clasica", "por_grupo",
        "cada_grupo", "total_clasico", "segun_grupo",
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total", "cada"}

    # Linea no interpretable como su tipo: retirar,
    # quitar, eliminar, descartar o borrar las lineas,
    # filas, renglones, fichas o registros cuyo valor no
    # se puede interpretar, entender o leer como numero,
    # fecha o el tipo que toca, o que viene ilegible, es
    # quitar filas con errores; ver o mostrar esas mismas
    # lineas sin borrarlas sigue en ver filas con errores
    # y convertir lo que viene como texto a numero en
    # cambiar el tipo. El «no se puede interpretar» es la
    # descripcion del error, no una tarea negada.
    retirar_3 = sin_negar_7(
        ("retira", "retirar", "quita", "quitar",
         "elimina", "eliminar", "descarta", "descartar",
         "borra", "borrar", "suprime", "suprimir"), 3)
    fila_5 = posiciones_3(
        ("linea", "lineas", "fila", "filas", "renglon",
         "renglones", "ficha", "fichas", "registro",
         "registros"))
    interpretable_1 = [
        i for i in posiciones_3(
            ("interpret", "entend", "entiend", "leer",
             "reconoc", "descifr"))
        if negado_6(i, 4)
        and (any(tokens[j].startswith(
                ("numero", "fecha", "importe",
                 "cantidad", "valor", "tipo"))
                for j in range(
                    i, min(len(tokens), i + 6)))
             or any(j < i <= j + 8 for j in fila_5))]
    ilegible_1 = sin_negar_7(
        ("ilegible", "ilegibles"), 3)
    error_1 = interpretable_1 or ilegible_1
    ver_1 = sin_negar_7(
        ("muestra", "mostrar", "ensena", "ensenar",
         "ver", "mira", "mirar"), 3)
    if retirar_3 and fila_5 and error_1:
        conceptos.add("quitar_errores")
        conceptos.difference_update(
            {"ver_errores", "comprobar_formato",
             "calidad", "calidad_regla", "como_texto",
             "a_numero", "convertir", "texto_tipo",
             "filas_en_blanco", "filas_incompletas",
             "filtrar", "filtro_quedarse",
             "filtro_fuerte", "tamano_muestra",
             "muestra_auditoria", "dimension", "cada"})
    elif (posiciones_3(
            ("retira", "retirar", "quita", "quitar",
             "elimina", "eliminar", "descarta",
             "descartar", "borra", "borrar"))
            and not retirar_3 and error_1 and ver_1):
        # Retirar negado no enciende quitar errores: ver
        # o mostrar las lineas con error afirmado manda.
        conceptos.add("ver_errores")
        conceptos.difference_update(
            {"quitar_errores", "quitar",
             "tamano_muestra", "muestra_auditoria"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"negado_6", "sin_negar_7", "i", "token", "agrupar_6"}
        }
    )
