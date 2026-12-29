"""Lo afirmado manda tras lo negado: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

__all__ = ["aplicar_negacion_5"]


def aplicar_negacion_5(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmadas_3 = contexto.get("afirmadas_3")
    grupo_llano_2 = contexto.get("grupo_llano_2")
    cerca_9 = contexto.get("cerca_9")
    negada_3 = contexto.get("negada_3")
    secuencia_4 = contexto.get("secuencia_4")
    posiciones_3 = contexto.get("posiciones_3")
    # Primero por grupo con resultado: primer o primera
    # compra, pedido, venta o registro de cada grupo es la
    # medida primero de la agrupacion clasica de Trabajo.
    # Primeras filas de la lista sigue en quedarse con las
    # primeras filas y la ultima de cada grupo, en su pieza.
    if (afirmadas_3(("primer", "primera", "primero"))
            and grupo_llano_2
            and afirmadas_3(
                ("compra", "compras", "pedido", "pedidos",
                 "venta", "ventas", "registro", "registros",
                 "visita", "visitas", "encargo", "encargos",
                 "factura", "facturas", "vez", "producto",
                 "productos", "articulo", "articulos"))
            and not cerca_9(("primer", "primera", "primero",
                             "primeras", "primeros"),
                            ("fila", "filas", "linea",
                             "lineas"), 3)
            and not afirmadas_3(
                ("caracteres", "caracter", "letras",
                 "letra", "digitos", "digito"))):
        conceptos.add("primero_ultimo_grupo")
        conceptos.add("agrupacion_clasica")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"primeras_filas", "ultima_fila", "ultima_ficha",
             "filtro_quedarse"})

    # Calculo aritmetico fila a fila, calculadora de Trabajo:
    # columna o campo con una operacion afirmada sobre
    # cantidades de cada fila (menos, cuadrado, cubo, raiz,
    # valor absoluto, inverso, multiplicando, dividiendo)
    # declara la calculadora de Trabajo y absorbe conciliar de
    # paso y el valor fijo nacido de la palabra valor. La
    # condicion afirmada y el valor fijo explicito ganan
    # siempre a la calculadora y a grafico; redondear, convertir
    # unidades y repartir siguen en su pieza.
    operador_1 = afirmadas_3(
        ("menos", "restando", "resta", "restar", "raiz",
         "inverso", "inversa", "elevado", "elevada",
         "potencia", "logaritmo", "multiplicando",
         "dividiendo", "dividido", "multiplicado")) + [
        i for i, t in enumerate(tokens)
        if t in ("cuadrado", "cuadrada", "cubo", "absoluto",
                 "absoluta")
        and not negada_3(i)]
    columna_1 = afirmadas_3(("columna", "campo"))
    fila_1 = cerca_9(("cada",), ("fila", "linea",
                                 "registro"), 2)
    condicion_2 = (
        "columna_condicion" in conceptos
        or (afirmadas_3(("ponga", "diga", "marque",
                         "ponga"))
            and "si" in tokens))
    valor_fijo_1 = (
        afirmadas_3(("constante",))
        or cerca_9(("mismo", "misma"), ("todas", "todos"), 4)
        or secuencia_4("valor", "fijo"))
    if (operador_1 and (columna_1 or fila_1)
            and not condicion_2 and not valor_fijo_1
            and not afirmadas_3(
                ("repartir", "reparte", "redondear",
                 "redondea", "convertir", "convierte"))):
        conceptos.add("calculo_fila")
        conceptos.add("operacion_columnas")
        conceptos.add("columna_nueva")
        conceptos.difference_update(
            {"conciliar", "conciliar_dos", "valor_fijo",
             "categoria", "unir", "unir_tablas_llano",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo", "calculo_grupo", "parte_cien",
             "grafico", "grafico_forma"})

    # Solo me interesan con condicion es filtrar: quedarse
    # con unas filas por su estado o su fecha cercana no es
    # prever el futuro. Prever ventas futuras sigue en
    # prever una serie.
    if (afirmadas_3(("interesan", "interesa", "interese"))
            and "solo" in tokens
            and not cerca_9(("aunque",),
                            ("interesan", "interesa"), 4)
            and not cerca_9(
                ("borra", "borrar", "elimina", "eliminar",
                 "quita", "quitar"),
                ("columna", "columnas"), 4)
            and not afirmadas_3(
                ("prever", "preve", "pronosticar",
                 "pronostico", "estimar"))):
        conceptos.add("filtro_quedarse")
        conceptos.add("filtrar")
        conceptos.add("solo")
        conceptos.difference_update(
            {"futuro", "futuro_temporal", "prever",
             "tendencia", "esperar_futuro",
             "futuro_estacional"})

    # Renglones en blanco que estorban es quitar filas
    # vacias; espacios de mas en los nombres sigue en
    # limpiar espacios y la celda vacia de una fila con
    # datos, en filas incompletas o rellenar.
    if (cerca_9(("renglones", "renglon", "lineas", "linea",
                 "filas", "fila", "registros", "registro"),
                ("blanco", "blanca", "blancos", "vacias",
                 "vacia", "vacios", "vacio"), 4)
            and afirmadas_3(
                ("estorban", "estorba", "sobran", "sobra",
                 "fuera", "quita", "quitar", "borra",
                 "borrar", "hay"))
            and "celdas" not in tokens
            and "celda" not in tokens
            and not afirmadas_3(("rellenar", "rellena"))):
        conceptos.add("filas_en_blanco")
        conceptos.difference_update(
            {"espacios_sobrantes", "espacios", "blanco",
             "filas_incompletas"})

    # Fuera los registros donde falte un dato es quitar
    # filas incompletas; rellenar el vacio sigue en
    # rellenar, comprobar reglas obligatorias en comprobar
    # calidad y las filas con errores en su pieza.
    falta_1 = (
        afirmadas_3(("falte", "falta", "falten", "faltan"))
        or cerca_9(("sin",),
                   ("movil", "telefono", "correo", "calle",
                    "direccion", "nombre", "codigo",
                    "contacto", "entrega", "provincia",
                    "ciudad"), 3))
    if (afirmadas_3(("fuera", "quita", "quitar", "aparta",
                     "apartar", "descarta", "descartar",
                     "elimina", "eliminar", "borra",
                     "borrar", "tira", "tirar"))
            and afirmadas_3(
                ("encargos", "encargo", "pedidos",
                 "pedido", "filas", "fila", "registros",
                 "registro", "lineas", "linea", "reservas",
                 "reserva", "clientes", "cliente",
                 "facturas", "factura"))
            and falta_1
            and not afirmadas_3(
                ("rellenar", "rellena", "error", "errores",
                 "invalido", "invalida"))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"falta", "blanco", "comprobar",
             "calidad_regla", "calidad_aviso",
             "filas_en_blanco"})

    # Vienen como su tipo de verdad es comprobar datos:
    # mirar o revisar si las fechas vienen como fechas y
    # los precios como cantidades, sin convertirlos. Llegan
    # como texto y pasarlos a numeros sigue en cambiar el
    # tipo.
    tipo_1 = ("fechas", "fecha", "cantidades", "cantidad",
              "numeros", "numero", "importes", "importe",
              "precios", "precio", "codigos", "codigo",
              "texto", "textos")
    convertir_1 = afirmadas_3(
        ("convertir", "convierte", "convierten",
         "pasarlos", "pasarlas", "pasarlo", "transformar",
         "transforma"))
    if (afirmadas_3(("mira", "mirar", "revisa", "revisar",
                     "comprueba", "comprobar", "verifica",
                     "verificar", "chequea"))
            and cerca_9(("como",), tipo_1, 2)
            and (secuencia_4("de", "verdad")
                 or cerca_9(tipo_1, ("como",), 4))
            and not convertir_1):
        conceptos.add("comprobar_formato")
        conceptos.add("comprobar")
        conceptos.difference_update(
            {"como_texto", "a_numero", "duda",
             "convertir", "texto_tipo", "comparar"})

    # Cruzar por la clave aunque salgan combinaciones
    # repetidas es unir dos tablas; la rejilla de cada
    # tienda con cada mes que deberia existir, sin cruzar
    # datos por clave, sigue en generar combinaciones
    # esperadas.
    unir_1 = [
        i for i in afirmadas_3(
            ("cruza", "cruzar", "une", "unir", "junta",
             "juntar", "completa", "completar"))
        if not any(abs(i - j) <= 3 for j in posiciones_3(
            ("columna", "columnas", "apellidos",
             "apellido")))]
    if (unir_1
            and afirmadas_3(("codigo", "referencia",
                             "clave"))
            and afirmadas_3(
                ("combinaciones", "combinacion",
                 "repitan", "repita", "repetida",
                 "repetidas", "repetido", "repetidos",
                 "multipliquen", "multiplique"))):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.add("clave")
        conceptos.difference_update(
            {"generar_esperadas", "aparece", "repetido",
             "duplicado", "repetidas_fila"})

    # Anadir un dato desde otro fichero por el codigo sin
    # repetir es buscar en otra tabla; unir aunque
    # multipliquen las filas sigue en unir y el valor que
    # regia en la fecha, en su pieza.
    desde_1 = cerca_9(
        ("desde",),
        ("fichero", "lista", "agenda", "tabla", "registro",
         "archivo", "base"), 3)
    sin_repetir_1 = cerca_9(
        ("sin", "no"),
        ("repetir", "duplicar", "multiplicar",
         "repetidos", "repetidas", "duplicados"), 3)
    if (afirmadas_3(("anade", "anadir", "incorpora",
                     "incorporar", "agrega", "agregar",
                     "traer", "traiga", "busca", "buscar"))
            and desde_1
            and afirmadas_3(("codigo", "referencia",
                             "clave"))
            and sin_repetir_1
            and not afirmadas_3(
                ("vigente", "regia", "vigor", "valia"))):
        conceptos.add("traer_dato")
        conceptos.add("traer_otra")
        conceptos.difference_update(
            {"cada_grupo", "por_grupo",
             "agrupacion_clasica", "repetido",
             "duplicado", "nueva", "columna_nueva",
             "valor_fijo", "unir", "unir_tablas_llano"})

    # Horquilla de un porcentaje es el intervalo de una
    # proporcion; encaja con el porcentaje esperado sigue
    # en contrastar una proporcion y resumir una columna,
    # en descriptivos.
    if (afirmadas_3(("horquilla", "intervalo", "rango"))
            and afirmadas_3(
                ("porcentaje", "proporcion", "tasa"))
            and not afirmadas_3(("encaja", "encajan"))):
        conceptos.add("intervalo_proporcion")
        conceptos.difference_update(
            {"dispersion", "dispersion_llano",
             "proporcion_suelta", "calculo", "duda",
             "resumir_columna", "valor_central",
             "atipico", "comparar"})

    # Primer digito con la ley natural o sospecha de trampa
    # es Benford; recortar letras iniciales sigue en
    # quedarse con una parte del texto.
    if (cerca_9(("primer", "primera", "primeros",
                 "primeras", "digito", "digitos"),
                ("digito", "digitos", "cifra", "cifras"), 3)
            and afirmadas_3(
                ("ley", "natural", "patron", "esperado",
                 "esperada", "trampa", "manipulacion",
                 "manipulados", "manipuladas",
                 "inventadas", "inventados", "benford"))):
        conceptos.add("digitos_manipulados")
        conceptos.add("benford")
        conceptos.difference_update(
            {"cifras", "texto_tipo", "racha",
             "total_clasico", "parte_texto",
             "parte_del_texto", "texto",
             "texto_con_cifras"})

    # Contrasta con la gente agrupada por sucursal es
    # mixtos; sumar por sucursal sigue en agrupar de
    # Trabajo y ajustar por otra columna, en ANCOVA.
    if (afirmadas_3(("contrasta", "contrastar", "compara",
                     "comparar", "desempeno",
                     "rendimiento", "efecto"))
            and afirmadas_3(
                ("agrupada", "agrupado", "agrupados",
                 "agrupadas", "anidada", "anidado",
                 "anidados"))
            and not afirmadas_3(
                ("sumar", "suma", "total", "contar",
                 "cuenta"))):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            {"agrupar", "por_grupo", "cada_grupo",
             "agrupacion_clasica", "calculo_grupo",
             "calculo"})

    # Avance de cada persona entre el inicio y el fin es
    # pareadas; proporcion de si en los mismos sigue en
    # McNemar y dias entre fechas, en calcular con fechas.
    cada_persona_1 = any(
        tokens[i] == "cada" and i + 1 < len(tokens)
        and tokens[i + 1] in (
            "estudiante", "alumno", "alumna", "cliente",
            "paciente", "persona", "caso", "socio",
            "socia", "trabajador", "trabajadora",
            "participante", "empleado", "empleada")
        for i in range(len(tokens)))
    inicio_fin_1 = (
        afirmadas_3(("inicio", "principio", "empezar",
                     "comienzo", "antes"))
        and afirmadas_3(("fin", "final", "terminar",
                         "termino", "despues")))
    if ((cada_persona_1
            or afirmadas_3(("mismos", "mismas")))
            and inicio_fin_1
            and afirmadas_3(
                ("avance", "progreso", "mejora", "cambio",
                 "cambiaron", "cambia", "mide", "medir",
                 "medidos", "medidas"))
            and not afirmadas_3(("dias", "dia", "plazo",
                                 "fecha", "fechas"))
            and not (afirmadas_3(("proporcion",))
                     and "si" in tokens)
            and not (secuencia_4("por", "ciento")
                     and ("si" in tokens
                          or "no" in tokens))):
        conceptos.add("antes_despues")
        conceptos.add("cambio_mismos")
        conceptos.difference_update(
            {"estudios", "cada_grupo",
             "agrupacion_clasica",
             "proporcion_antes_despues"})

    # Bayes nombrado afirmado manda en su pieza y apaga
    # explicar de paso; explicar con columnas sin Bayes
    # sigue en regresion y Bayes negado con regresion
    # afirmada, en regresion.
    if afirmadas_3(("bayes", "bayesiano", "bayesiana")):
        conceptos.add("factor_bayes")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo"})

    # -- la negacion aterriza en lo afirmado
    # (cruzar frente a apilar, quitar repetidos frente a
    # quedarse solo, unir aunque se repita o multiplique,
    # agrupar frente a ordenar, calculo por grupo frente a
    # resumen de una columna, formula frente a redondear), el
    # calculo R en llano o nombrado en su destino (ejes de
    # preguntas parecidas, regresion nombrada, nodo y red,
    # moderacion segun un tercer factor, consigo mismo en dos
    # momentos, equivalencia con margen tolerado, jueces que
    # concuerdan, mi codigo en R), la preparacion en llano en
    # su oficio (reglas obligatorias y limite, centimos y
    # decimales, numerar correlativo, unidades, columnas a
    # renglones) y la frontera de calculo por grupo aunque se
    # diga valor central o por segmento. --
    def afirmada_3(posicion):
        if not negada_3(posicion):
            return True
        # «No quiero X, solo Y»: el solo que llega tras lo
        # negado y pegado a lo afirmado corta el alcance. El
        # solo pegado a la negacion («no quiero solo Y») es
        # parte de lo negado y no corta nada.
        for j in range(max(0, posicion - 3), posicion):
            if tokens[j] not in ("solo", "sola", "solamente",
                                 "unicamente"):
                continue
            negaciones_1 = [
                i for i, t in enumerate(tokens[:j])
                if t in ("no", "sin", "ni", "nada", "nunca",
                         "tampoco", "jamas")]
            if negaciones_1 and j - negaciones_1[-1] >= 4:
                return True
        return False

    def afirmadas_4(raices):
        return [i for i in posiciones_3(raices)
                if afirmada_3(i)]

    def todas_negadas_3(raices):
        posiciones = posiciones_3(raices)
        return bool(posiciones) and all(
            not afirmada_3(i) for i in posiciones)

    # Apilar frente a cruzar categorias: uno debajo de otro
    # afirmado con cruzar negado es apilar y apaga la tabla
    # cruzada; apilar negado y cruzar categorias afirmado con
    # dependencia es contingencia.
    apilar_1 = afirmadas_4(("apil", "debajo"))
    cruzar_2 = posiciones_3(("cruzar", "cruza", "cruzan",
                             "cruzando"))
    if apilar_1 and cruzar_2 and all(
            not afirmada_3(i) for i in cruzar_2):
        conceptos.add("apilar")
        conceptos.difference_update(
            {"tabla_cruzada", "contingencia", "unir",
             "unir_tablas_llano", "categoria", "relacion"})
    elif (todas_negadas_3(("apil", "debajo"))
            and afirmadas_4(("cruzar", "cruza", "cruzan"))
            and afirmadas_4(("depend", "asociac", "asociad",
                             "categori", "contingencia"))):
        conceptos.add("tabla_cruzada")
        conceptos.discard("apilar")

    # Quitar repetidos frente a quedarse solo: quedarse o
    # dejar solo unas filas afirmado con quitar repetidos
    # negado es filtrar y apaga repetidos; al reves, quedarse
    # solo negado y quitar repetidos afirmado es quitar
    # repetidos.
    quedarse_1 = afirmadas_4(
        ("quedarme", "quedarte", "quedarnos", "quedate",
         "quedarse", "dejar", "deja", "mostrar", "mostrarme"))
    solo_1 = afirmadas_4(("solo", "sola", "solamente",
                          "unicamente"))
    repetidos_1 = posiciones_3(
        ("repetid", "repitan", "repita", "duplicad"))
    quitar_1 = afirmadas_4(
        ("quitar", "quita", "borrar", "borra", "eliminar",
         "elimina"))
    if (quedarse_1 and solo_1 and repetidos_1 and all(
            not afirmada_3(i) for i in repetidos_1)
            and not afirmadas_4(("columna", "columnas",
                                 "campo", "campos"))):
        conceptos.add("filtrar")
        conceptos.add("filtro_quedarse")
        conceptos.add("filtro_fuerte")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "quitar", "aparece"})
    elif (todas_negadas_3(("quedarme", "quedarte",
                           "quedarnos", "quedate",
                           "quedarse"))
            and quitar_1
            and afirmadas_4(("repetid", "duplicad"))):
        conceptos.add("repetidas_fila")
        conceptos.add("repetidos_deja_uno")
        conceptos.difference_update(
            {"filtrar", "filtro_quedarse", "filtro_fuerte",
             "solo"})

    # Unir aunque se repita o multiplique: unir afirmado
    # aceptando que las filas se repitan o multipliquen es
    # unir dos tablas y apaga repetidos; traer sin repetir
    # sigue en buscar en otra tabla.
    unir_2 = [
        i for i in afirmadas_4(
            ("unir", "une", "unen", "juntar", "junta",
             "juntan", "cruzar", "cruza"))
        if not any(abs(i - j) <= 3 for j in posiciones_3(
            ("columna", "columnas", "apellidos",
             "apellido")))]
    acepta_repetir_1 = (
        cerca_9(("aunque", "igual", "importa"),
                ("multipliqu", "repitan", "repita",
                 "repetid", "dupliqu"), 4)
        or cerca_9(("no",), ("importa",), 2))
    if (unir_2 and acepta_repetir_1
            and not cerca_9(("sin",),
                            ("repetir", "duplicar",
                             "multiplicar"), 3)):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "multiplicar", "aparece",
             "total_clasico", "cada_grupo", "por_grupo",
             "agrupacion_clasica", "traer_dato",
             "traer_otra", "buscar_otra"})

    # Agrupar frente a ordenar: ordenar afirmado con agrupar
    # negado es ordenar y apaga la agrupacion; ordenar
    # negado y sumar o contar por grupo afirmado sigue en
    # agrupar clasico de Trabajo.
    ordenar_1 = afirmadas_4(
        ("ordenar", "ordena", "ordenados", "ordenadas",
         "ordenado", "ordenada"))
    if ordenar_1 and todas_negadas_3(("agrup",)):
        conceptos.add("ordenar")
        conceptos.difference_update(
            {"agrupar", "agrupacion_clasica",
             "calculo_grupo", "por_grupo", "cada_grupo",
             "segun_grupo", "solo", "filtrar",
             "filtro_quedarse", "filtro_fuerte"})
    elif (todas_negadas_3(("ordenar", "ordena",
                           "ordenados", "ordenadas"))
            and afirmadas_4(("sumar", "suma", "contar",
                             "cuenta", "total"))
            and grupo_llano_2):
        conceptos.add("agrupacion_clasica")
        conceptos.add("total_clasico")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"ordenar", "direccion_orden"})

    # Resumen de una sola columna frente a calculo por
    # grupo: resumen, foto o dispersion de una sola o unica
    # columna afirmado es resumir una columna y apaga elegir
    # columnas y la agrupacion de paso; media por grupo
    # afirmada sin resumen de columna sigue en agrupar con
    # calculo.
    columna_sola_1 = (
        cerca_9(("sola", "solo", "unica", "unico"),
                ("columna",), 3)
        or cerca_9(("columna",), ("sola", "unica"), 3))
    resumen_1 = afirmadas_4(
        ("resumen", "resumir", "resume", "foto",
         "dispersion", "completo", "completa"))
    if (columna_sola_1 and resumen_1
            and not afirmadas_4(("renombr", "nombres",
                                 "nombre"))):
        conceptos.add("resumir_columna")
        conceptos.add("dispersion_llano")
        conceptos.difference_update(
            {"elegir_columnas", "renombrar_columna",
             "calculo_grupo", "por_grupo", "cada_grupo",
             "segun_grupo", "agrupacion_clasica", "texto",
             "cifras", "texto_con_cifras", "grupo",
             "solo", "filtrar", "filtro_quedarse",
             "filtro_fuerte"})

    # Frontera de calculo por grupo: media, mediana, valor
    # central o del medio, percentil, porcentaje o ponderada
    # de una medida por cada grupo, segmento o dimension es
    # agrupar con calculo de R segun la tabla, aunque la
    # medida sea dias o tiempo de espera, y apaga dias entre
    # fechas, descriptivos y segmentar de paso. Las clasicas
    # por grupo siguen en Trabajo y descubrir segmentos de
    # parecidos, en clustering.
    valor_central_1 = (
        cerca_9(("valor",), ("central", "medio"), 2)
        and afirmadas_4(("valor",)))
    medida_calculo_1 = afirmadas_4(
        ("media", "mediana", "promedio", "percentil",
         "ponderada", "ponderado")) or valor_central_1
    if (medida_calculo_1 and grupo_llano_2
            and not afirmadas_4(("segmentos", "segmento"))
            or (medida_calculo_1
                and afirmadas_4(("percentil",))
                and afirmadas_4(("segmento", "segmentos",
                                 "grupo", "grupos")))):
        conceptos.add("calculo")
        conceptos.add("calculo_grupo")
        if valor_central_1 or afirmadas_4(("mediana",)):
            conceptos.add("valor_central_grupo")
        if "cada" in tokens:
            conceptos.add("cada_grupo")
        if "por" in tokens:
            conceptos.add("por_grupo")
        conceptos.difference_update(
            {"dias_entre", "tarda", "valor_central",
             "segmentar", "segmentar_variante",
             "parecido_entre", "resumir_columna",
             "dispersion_llano", "agrupacion_clasica",
             "total_clasico", "texto_tipo", "grupo"})

    # Ejes de preguntas parecidas: condensar, resumir o
    # reducir muchas preguntas, items o columnas parecidas
    # en pocos ejes, componentes o dimensiones es
    # componentes principales; parecido entre dos listas
    # sigue en buscar parecidos y factores, en factorial.
    if (afirmadas_4(("condens", "resum", "reduc",
                     "comprim"))
            and afirmadas_4(("pregunta", "preguntas",
                             "item", "items", "columna",
                             "columnas", "variable",
                             "variables", "cuestionario",
                             "encuesta"))
            and afirmadas_4(("ejes", "eje", "componente",
                             "componentes", "dimension",
                             "dimensiones", "pocos",
                             "pocas"))
            and not afirmadas_4(("factor", "factores"))):
        conceptos.add("componentes_pca")
        conceptos.difference_update(
            {"parecido", "parecidos_entre_listas",
             "otra_tabla", "casi_igual", "no_coincide",
             "segmentar", "segmentar_variante",
             "parecido_entre", "habitos", "grupo",
             "factorial", "superlativo", "numero_mas",
             "superlativo_nombre", "numero"})

    # Regresion nombrada afirmada manda en regresion y apaga
    # el valor central de paso; la logistica, la de conteos y
    # la moderacion o mediacion nombradas siguen en su pieza
    # y regresion negada no manda.
    if (afirmadas_4(("regresion",))
            and not afirmadas_4(("logistica", "poisson",
                                 "moderacion",
                                 "mediacion"))):
        conceptos.add("explicar")
        conceptos.difference_update(
            {"valor_central", "calculo", "calculo_grupo",
             "resumir_columna", "dispersion_llano",
             "dispersion", "atipico", "relacion",
             "covaria_mismo_sentido", "sube_baja"})

    # Nodo y red: nodo, red o quien conecta con quien es
    # red de relaciones y apaga correlacion y unir de paso;
    # conectar dos tablas por su clave sigue en unir.
    if ((afirmadas_4(("nodo", "nodos"))
            or (afirmadas_4(("red",))
                and afirmadas_4(("relacion", "relacionan",
                                 "contacto", "contactos",
                                 "conect", "nodo")))
            or (afirmadas_4(("conecta", "conectan",
                             "conectado", "conectada",
                             "conectados"))
                and afirmadas_4(("quien", "quienes",
                                 "central", "centrales",
                                 "relacion",
                                 "relacionan"))))
            and not cerca_9(("conect",),
                            ("tabla", "tablas", "codigo",
                             "clave"), 3)):
        conceptos.add("red_relaciones")
        conceptos.difference_update(
            {"relacion", "covaria_mismo_sentido",
             "sube_baja", "mas_mas", "cambio_cantidad",
             "unir", "unir_tablas_llano", "clave",
             "explicar"})

    # Moderacion segun un tercer factor: el efecto o empuje
    # igual, distinto, que cambia, varia o depende segun un
    # mes, temporada, grupo o zona es moderacion y apaga
    # regresion y correlacion de paso; a traves de sigue en
    # mediacion.
    if (afirmadas_4(("efecto", "empuja", "empujan",
                     "influye", "influyen", "afecta",
                     "afectan", "relacion"))
            and afirmadas_4(("igual", "distinto",
                             "distinta", "diferente",
                             "cambia", "cambie", "varia",
                             "varie", "depende",
                             "dependen"))
            and afirmadas_4(("segun", "mes", "meses",
                             "temporada", "grupo",
                             "grupos", "zona", "zonas",
                             "tienda", "tiendas", "canal",
                             "segmento", "segmentos",
                             "agosto", "febrero", "enero",
                             "marzo", "abril", "mayo",
                             "junio", "julio",
                             "septiembre", "octubre",
                             "noviembre", "diciembre"))
            and not afirmadas_4(("traves", "mediacion"))
            and not cerca_9(("depend",), ("categori",), 3)):
        conceptos.add("moderacion")
        conceptos.difference_update(
            {"explicar", "segun_sin_grupo", "relacion",
             "covaria_mismo_sentido", "sube_baja",
             "mas_mas", "cambio_cantidad", "mediacion",
             "tabla_cruzada", "contingencia"})

    # Consigo mismo en dos momentos: cada persona consigo
    # misma, o los mismos, entre empezar y acabar, comenzar
    # y concluir, inicio y fin o antes y despues es
    # pareadas y apaga comparar grupos; proporcion de si en
    # los mismos sigue en McNemar y dias entre fechas, en
    # calcular con fechas.
    dos_momentos_2 = (
        afirmadas_4(("empezar", "empieza", "comenzar",
                     "comienza", "inicio", "principio",
                     "comienzo", "antes"))
        and afirmadas_4(("acabar", "acaba", "terminar",
                         "termina", "concluir",
                         "concluye", "fin", "final",
                         "despues")))
    consigo_1 = afirmadas_4(("consigo",)) or cerca_9(
        ("cada",),
        ("alumno", "alumna", "paciente", "cliente",
         "persona", "estudiante", "socio", "socia",
         "participante", "trabajador", "empleado",
         "caso"), 2)
    if (consigo_1 and dos_momentos_2
            and not afirmadas_4(("dias", "dia", "plazo",
                                 "fecha", "fechas",
                                 "palabra", "palabras"))
            and not (afirmadas_4(("proporcion",))
                     and "si" in tokens)
            and not (secuencia_4("por", "ciento")
                     and ("si" in tokens
                          or "no" in tokens))):
        conceptos.add("antes_despues")
        conceptos.add("cambio_mismos")
        conceptos.difference_update(
            {"comparar", "diferencia", "grupo",
             "cada_grupo", "por_grupo",
             "agrupacion_clasica", "calculo_grupo",
             "proporcion_antes_despues", "palabras",
             "palabras_texto", "repetir_cierre",
             "repetido", "ratio_unidad"})

    # Equivalencia con margen tolerado: probar o demostrar
    # que algo no empeora, no es peor o es equivalente mas
    # alla de un margen, limite o lo tolerado es
    # equivalencia; contra un objetivo sigue en una muestra
    # y dos metodos que concuerdan, en concordancia.
    if (afirmadas_4(("probar", "demostrar", "demuestra",
                     "demuestre", "equivalente",
                     "equivalentes", "equivalencia",
                     "tost"))
            and posiciones_3(("empeora", "empeore",
                              "empeorar", "peor",
                              "equivalente",
                              "equivalentes",
                              "equivalencia"))
            and posiciones_3(("margen", "limite",
                              "tolero", "tolera",
                              "tolerable", "tolerado",
                              "alla", "dentro"))
            and not afirmadas_4(("objetivo", "meta"))):
        conceptos.add("equivalencia_tost")
        conceptos.difference_update(
            {"comparar", "diferencia",
             "contra_referencia", "convertir",
             "cambio_mismos", "antes_despues",
             "concordancia_metodos", "acuerdo_jueces"})

    # Jueces que concuerdan: jueces, inspectores o
    # evaluadores que puntuan, valoran o califican lo mismo
    # y concuerdan es acuerdo entre jueces; dos metodos o
    # aparatos que concuerdan o uno da sistematicamente mas
    # sigue en concordancia de metodos y la escala que mide
    # bien, en su pieza.
    if ((afirmadas_4(("juez", "jueces", "inspector",
                      "inspectores", "evaluador",
                      "evaluadores", "observador",
                      "observadores", "calificador",
                      "calificadores"))
            and afirmadas_4(("puntuan", "puntua",
                             "puntuaciones",
                             "puntuacion", "valoran",
                             "valora", "califican",
                             "califica", "miden",
                             "mide", "concuerdan",
                             "concuerda", "acuerdo",
                             "mismo", "mismas",
                             "mismos"))
            and afirmadas_4(("concuerdan", "concuerda",
                             "acuerdo", "mismo",
                             "mismas", "mismos",
                             "entre")))
            or afirmadas_4(("icc",))):
        conceptos.add("acuerdo_jueces")
        conceptos.difference_update(
            {"concordancia_metodos", "escala_mide",
             "comparar", "diferencia", "mismo",
             "equivalencia_tost"})

    # Mi propio codigo en su lenguaje: mi codigo, script o
    # programa en R afirmado, pegarlo o ejecutarlo, es mi
    # codigo R y apaga unir de paso; en Python, su pieza de
    # Trabajo, en cualquier orden y con el otro lenguaje
    # negado.
    codigo_1 = afirmadas_4(
        ("codigo", "script", "programar", "programa",
         "escribir", "escribe", "pegar", "pega",
         "ejecutarlo", "ejecutar", "ejecuta"))
    propio_1 = afirmadas_4(
        ("mi", "propio", "propia", "script", "pegar",
         "pega", "ejecutarlo", "ejecutar", "programar",
         "escribir", "dejame", "deja"))
    r_2 = [i for i, t in enumerate(tokens) if t == "r"]
    python_2 = posiciones_3(("python",))
    if (codigo_1 and propio_1
            and any(afirmada_3(i) for i in r_2)
            and any(abs(i - j) <= 5 for i in codigo_1
                    for j in r_2)
            and not any(afirmada_3(i) for i in python_2)):
        conceptos.add("codigo_r")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "clave",
             "sobrante", "traer_dato", "traer_otra",
             "codigo_python", "texto", "cifras",
             "texto_con_cifras"})
    elif (codigo_1 and propio_1
            and any(afirmada_3(i) for i in python_2)
            and any(abs(i - j) <= 5 for i in codigo_1
                    for j in python_2)
            and not any(afirmada_3(i) for i in r_2)):
        conceptos.add("codigo_python")
        conceptos.difference_update(
            {"unir", "unir_tablas_llano", "clave",
             "sobrante", "traer_dato", "traer_otra",
             "codigo_r"})

    # Reglas obligatorias y limite: validar, comprobar o
    # revisar que todo registro lleve o tenga su dato
    # obligatorio y que una cantidad nunca pase, supere o
    # exceda un limite, tope o maximo fijado es comprobar
    # calidad; comprobar tipos sigue en comprobar datos.
    obligatorio_2 = (
        cerca_9(("todo", "toda", "todos", "todas",
                 "cada"),
                ("lleve", "lleva", "tenga", "tiene",
                 "haya", "obligatorio", "obligatoria"),
                4)
        or afirmadas_4(("obligatorio", "obligatoria",
                        "obligatorios")))
    limite_2 = (
        cerca_9(("pase", "pasar", "supere", "superar",
                 "exceda", "exceder", "sobrepase"),
                ("limite", "tope", "maximo", "fijado",
                 "fijada", "marcado", "marcada"), 4)
        or cerca_9(("nunca", "ningun", "ninguna", "no"),
                   ("pase", "supere", "exceda"), 3)
        and afirmadas_4(("limite", "tope", "maximo")))
    if (afirmadas_4(("validar", "valida", "validen",
                     "comprobar", "comprueba",
                     "comprueb", "revisar", "revisa",
                     "verificar", "verifica"))
            and (obligatorio_2 or limite_2)
            and not afirmadas_4(("formato", "documento",
                                 "auditoria", "auditar",
                                 "muestra"))):
        conceptos.add("comprobar")
        conceptos.add("calidad_regla")
        conceptos.difference_update(
            {"comprobar_formato", "como_texto",
             "a_numero", "comparar", "diferencia",
             "muestra_auditoria", "tamano_muestra",
             "quitar_errores", "ver_errores"})

    # Centimos y decimales: ajustar, dejar o poner
    # cantidades a centimos, euros enteros o cifras tras la
    # coma, con o sin decir redondear, es redondear y apaga
    # la calculadora de la formula negada; formula afirmada sigue
    # en la calculadora de Trabajo.
    if (afirmadas_4(("redondear", "redondea",
                     "redondeado", "redondeada",
                     "redondeados", "redondeadas"))
            or (afirmadas_4(("centimos", "centimo",
                             "decimales", "decimal"))
                and afirmadas_4(("ajusta", "ajustar",
                                 "deja", "dejar",
                                 "pon", "poner",
                                 "cada", "cantidad",
                                 "cantidades",
                                 "importe",
                                 "importes",
                                 "precio", "precios",
                                 "cifras", "coma")))
            or (cerca_9(("euros", "euro"),
                        ("enteros", "entero"), 2)
                and afirmadas_4(("redondea", "deja",
                                 "ajusta", "cada")))):
        conceptos.add("redondear")
        conceptos.difference_update(
            {"calculo_fila", "columna_nueva",
             "operacion_columnas", "ratio",
             "ratio_unidad", "division_unidad",
             "rendimiento_unidad", "texto", "cifras",
             "texto_con_cifras", "cada_grupo",
             "por_grupo", "calculo_grupo", "solo",
             "filtrar", "filtro_quedarse"})

    # Numerar correlativo: numerar o poner un numero
    # correlativo a cada registro en orden, primero,
    # segundo, tercero o uno, dos, tres, es numerar filas y
    # apaga primeras filas; quedarse con las primeras filas
    # sigue en tomar muestra.
    if ((afirmadas_4(("numera", "numerar", "enumera",
                      "enumerar"))
            and afirmadas_4(("registros", "registro",
                             "filas", "fila", "orden",
                             "correlativo", "primero",
                             "segundo", "tercero")))
            or (cerca_9(("numero",),
                        ("correlativo", "correlativa"),
                        2)
                and afirmadas_4(("cada", "registro",
                                 "registros", "fila",
                                 "filas")))
            or (secuencia_4("uno", "dos", "tres")
                and afirmadas_4(("registro", "registros",
                                 "fila", "filas",
                                 "correlativo")))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"primeras_filas", "ordenar",
             "direccion_orden", "filtro_quedarse",
             "filtrar", "filtro_fuerte", "solo",
             "primero_ultimo_grupo",
             "agrupacion_clasica", "cada_grupo",
             "por_grupo"})

    # Unidades en llano: expresar, pasar o convertir una
    # cantidad en otra unidad, en vez de la de llegada, es
    # convertir unidades y apaga el cociente de paso;
    # cambiar texto a numero sigue en cambiar el tipo y
    # cantidad por unidad, en la calculadora.
    unidades_4 = (
        "kilo", "kilos", "gramo", "gramos", "libra",
        "libras", "onza", "onzas", "milla", "millas",
        "kilometro", "kilometros", "metro", "metros",
        "centimetro", "centimetros", "milimetro",
        "milimetros", "litro", "litros", "mililitro",
        "mililitros", "tonelada", "toneladas",
        "hectarea", "hectareas", "kilovatio",
        "kilovatios", "hora", "horas", "minuto",
        "minutos", "segundo", "segundos")
    unidades_presentes_1 = [
        t for t in tokens if t in unidades_4]
    if (len(set(unidades_presentes_1)) >= 2
            and afirmadas_4(("expresa", "expresar",
                             "pasa", "pasar", "pasarla",
                             "pasarlo", "convierte",
                             "convertir", "cambia",
                             "cambiar", "vez"))
            and not afirmadas_4(("texto", "numero",
                                 "numeros", "fecha",
                                 "fechas"))):
        conceptos.add("convertir_unidades")
        conceptos.difference_update(
            {"ratio_unidad", "calculo_fila", "ratio",
             "division_unidad", "rendimiento_unidad",
             "peso", "cada_grupo", "por_grupo",
             "calculo_grupo", "conversion", "convertir",
             "como_texto", "a_numero", "cambiado_desde"})

    # Columnas a renglones: cada categoria, mes o campo que
    # hoy es o viene como columna y debe ser su propio
    # renglon o fila es columnas a filas y apaga la
    # inversa; cada categoria en una columna nueva sumando
    # sigue en filas a columnas.
    columnas_1 = posiciones_3(("columna", "columnas"))
    filas_1 = posiciones_3(("renglon", "renglones",
                            "fila", "filas"))
    fuente_columna_1 = (
        afirmadas_4(("columnas",))
        or cerca_9(("es", "como", "en", "ocupa",
                    "ocupan", "vienen", "viene",
                    "estan", "esta"),
                   ("columna", "columnas"), 3))
    destino_fila_1 = (
        afirmadas_4(("renglon", "renglones"))
        or cerca_9(("propio", "propia", "una", "un"),
                   ("fila", "filas", "renglon",
                    "renglones"), 3))
    if (columnas_1 and filas_1 and fuente_columna_1
            and destino_fila_1
            and min(columnas_1) < max(filas_1)
            and afirmadas_4(("cada", "propio", "propia",
                             "convertirse", "convertir",
                             "convierte", "debe",
                             "deben", "vienen",
                             "viene", "hoy", "quiero",
                             "necesito"))
            and not afirmadas_4(("sumando", "suma",
                                 "total", "nueva",
                                 "nuevo", "calculada",
                                 "diga", "constante"))
            and not secuencia_4("fila", "a", "fila")):
        conceptos.add("columnas_a_filas")
        conceptos.difference_update(
            {"filas_a_columnas", "conversion",
             "convertir", "cada_grupo", "por_grupo",
             "agrupacion_clasica", "calculo_grupo",
             "dimension", "columna", "girar"})

    # -- sin destino en llano (unir
    # completando aunque se repita, mixtos, fiabilidad y
    # equivalencia sin nombrar la tecnica, primero por
    # grupo, percentil en llano, porcentaje de margen al
    # hueco), destino equivocado a su contrario correcto
    # (casillas sin rellenar, numerar 1 2 3, intervalo de
    # proporcion, A/B cual logra mas, media por segmento)
    # y la negacion aterriza en lo afirmado (quitar
    # repetidos frente a ordenar, clasica frente a calculo
    # por grupo, resumen de columna entera frente a
    # agrupar, explicar frente a se mueven juntas). --

    # Unir completando aunque se repita: completar, anadir
    # o pegar a cada fila los datos o la ficha de su dueno
    # aunque ese dueno se repita o salga muchas veces es
    # unir dos tablas y apaga repetidos de paso; traer un
    # dato sin repetir sigue en buscar en otra y completar
    # celdas sin dato, en rellenar vacios.
    if (afirmadas_4(("completa", "completar", "completando",
                     "anade", "anadir", "pega", "pegar",
                     "adjunta", "adjuntar", "incorpora",
                     "incorporar"))
            and afirmadas_4(("datos", "ficha", "fichas",
                             "informacion", "detalle",
                             "detalles"))
            and (cerca_9(("datos", "ficha", "informacion"),
                         ("su", "sus", "del", "de"), 3)
                 or afirmadas_4(("aunque", "repetido",
                                 "repetida", "repetidos",
                                 "muchas")))
            and not afirmadas_4(("celda", "celdas",
                                 "casilla", "casillas",
                                 "hueco", "huecos"))):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.difference_update(
            {"repetidas_fila", "repetido", "duplicado",
             "repetidos_deja_uno", "aparece", "traer_dato",
             "traer_otra", "buscar_otra", "rellenar",
             "blanco", "cada_grupo", "por_grupo",
             "agrupacion_clasica", "total_clasico"})

    # Mixtos sin nombrar la tecnica: contrastar o comparar
    # sin olvidar, teniendo en cuenta o sin perder de
    # vista el centro, clinica, hospital, sede, taller o
    # parcela de cada persona o caso es grupos dentro de
    # grupos y apaga comparar grupos y ANCOVA de paso;
    # descontar el efecto de otra columna sigue en ANCOVA
    # y sin olvidar a los que siguen, en supervivencia.
    # El centro va tras «sin olvidar»: su posicion cuenta
    # aunque el alcance de la negacion lo cubra de paso.
    centro_3 = posiciones_3(
        ("centro", "centros", "clinica", "hospital",
         "sede", "sedes", "taller", "parcela", "escuela",
         "colegio", "aula", "clase", "clases", "tienda",
         "tiendas", "almacen", "oficina"))
    if (afirmadas_4(("contrasta", "contrastar",
                     "compara", "comparar", "comparo",
                     "tratamiento", "tratamientos",
                     "terapia", "terapias", "efecto"))
            and (cerca_9(("sin",), ("olvidar", "perder"), 2)
                 or cerca_9(("teniendo",), ("cuenta",), 2)
                 or cerca_9(("sin",), ("vista",), 4))
            and centro_3
            and posiciones_3(("cada", "dentro"))
            and not afirmadas_4(("edad", "antiguedad",
                                 "partida", "previo",
                                 "previa", "siguen",
                                 "sigue", "continuan",
                                 "activos"))):
        conceptos.add("grupos_dentro")
        conceptos.difference_update(
            {"ajustar_ancova", "comparar", "diferencia",
             "grupo", "cada_grupo", "por_grupo",
             "segun_grupo", "agrupacion_clasica",
             "calculo_grupo", "dimension"})

    # Fiabilidad sin decir mide bien: items o preguntas de
    # un cuestionario, encuesta, escala o sondeo que
    # apuntan a una misma cosa, van en la misma direccion
    # o miden lo mismo es fiabilidad de escala y apaga
    # factores y acuerdo entre jueces de paso; agrupar
    # items en factores sigue en factorial y jueces que
    # concuerdan, en acuerdo entre jueces.
    if (afirmadas_4(("item", "items", "pregunta",
                     "preguntas"))
            and afirmadas_4(("cuestionario", "encuesta",
                             "escala", "sondeo", "clima",
                             "satisfaccion"))
            and (afirmadas_4(("apuntan", "apunta",
                              "miden", "mide"))
                 or cerca_9(("misma", "mismo"),
                            ("direccion", "cosa"), 2)
                 or secuencia_4("lo", "mismo"))
            and not afirmadas_4(("factor", "factores",
                                 "ejes", "eje",
                                 "componente",
                                 "componentes", "juez",
                                 "jueces", "inspector",
                                 "inspectores"))):
        conceptos.add("escala_mide")
        conceptos.difference_update(
            {"factorial", "componentes_pca",
             "acuerdo_jueces", "concordancia_metodos",
             "parecido", "segmentar",
             "segmentar_variante", "grupo", "mismo"})

    # Equivalencia sin nombrar TOST: rendir, funcionar o
    # ser igual o lo mismo en la practica dentro de lo
    # tolerado, del margen o de lo que acepto es
    # equivalencia y apaga comparar grupos y concordancia
    # de metodos de paso; contra un objetivo sigue en una
    # muestra y dos aparatos que concuerdan, en
    # concordancia de metodos.
    if ((afirmadas_4(("igual", "iguales", "equivalente",
                      "equivalentes", "equivalencia"))
            or secuencia_4("lo", "mismo"))
            and afirmadas_4(("practica", "tolero", "tolera",
                             "tolerable", "tolerado",
                             "tolerancia", "margen",
                             "acepto", "acepta",
                             "aceptable"))
            and not afirmadas_4(("objetivo", "meta",
                                 "juez", "jueces",
                                 "aparato", "aparatos",
                                 "termometro",
                                 "tensiometro"))):
        conceptos.add("equivalencia_tost")
        conceptos.difference_update(
            {"comparar", "diferencia",
             "concordancia_metodos", "acuerdo_jueces",
             "contra_referencia", "grupo", "mismo",
             "cambio_mismos", "antes_despues"})
    contexto.update(
        {
            k: v
            for k, v in locals().items()
            if k in {"afirmada_3", "afirmadas_4", "todas_negadas_3"}
        }
    )
