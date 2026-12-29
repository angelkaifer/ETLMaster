"""La misma tarea contada con otros sinónimos: conceptos de intención.

Reglas de estructura sobre los tokens de la frase: cada regla
enciende o apaga conceptos en el conjunto compartido y deja en
el contexto lo que los tramos siguientes necesitan.
"""

from .lexico_intencion import _casa_raiz, _hay_raiz

__all__ = ["aplicar_sinonimos_4"]


def aplicar_sinonimos_4(tokens: list[str], conceptos: set[str], contexto: dict) -> None:
    afirmado_34 = contexto.get("afirmado_34")
    secuencia_4 = contexto.get("secuencia_4")
    # Filas a columnas: pasar cada turno, tienda o mes
    # a su propia columna, en su columna o a una
    # columna por cada uno es girar a ancho, no
    # calculadora.
    # Pasar columnas de meses a filas sigue en columnas
    # a filas.
    if (afirmado_34(("pasar", "pasa", "poner", "pon",
                     "girar"))
            and "cada" in tokens
            and (secuencia_4("su", "propia",
                             "columna")
                 or secuencia_4("en", "su",
                                "columna")
                 or secuencia_4("a", "su",
                                "columna"))):
        conceptos.add("filas_a_columnas")
        conceptos.difference_update(
            {"columnas_a_filas", "calculo_fila",
             "columna_nueva"})

    # Modificar valor: cambiar el estado de las ventas,
    # abonos, citas o reservas concretas por su codigo
    # a otro valor.
    if (afirmado_34(("cambia", "cambiar",
                     "actualiza", "actualizar"))
            and _hay_raiz(tokens, ("estado", "valor",
                                   "valores"))
            and _hay_raiz(tokens, ("ventas", "abonos",
                                   "citas",
                                   "reservas",
                                   "pedidos",
                                   "entregas"))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")

    # ANCOVA: comparar las citas, el consumo o las
    # ventas teniendo en cuenta la experiencia, los
    # kilometros o la edad es comparar ajustando por
    # otra columna.
    # Teniendo en cuenta el profesor de cada grupo como
    # efecto aleatorio sigue en mixtos.
    if (afirmado_34(("compara", "comparar",
                     "contrasta", "contrastar"))
            and secuencia_4("teniendo", "en",
                            "cuenta")
            and _hay_raiz(tokens, ("experiencia",
                                   "kilometros",
                                   "edad",
                                   "antiguedad",
                                   "ingresos",
                                   "peso", "altura"))
            and not _hay_raiz(tokens, ("aleatorio",
                                       "aleatoria"))):
        conceptos.add("ajustar_ancova")
        conceptos.difference_update(
            {"comparar", "grupos_dentro"})

    # Calculadora: en cada ingrediente, producto o
    # referencia, existencias que quedan igual a
    # inicial mas entradas menos usadas o salidas es
    # calculo fila a fila, no coste de receta.
    if (secuencia_4("en", "cada")
            and _hay_raiz(tokens, ("existencias",
                                   "stock"))
            and _hay_raiz(tokens, ("inicial",))
            and _hay_raiz(tokens, ("mas",))
            and _hay_raiz(tokens, ("menos",))):
        conceptos.add("calculo_fila")
        conceptos.difference_update(
            {"coste_receta", "agrupacion_clasica",
             "por_grupo"})

    # -- Apartar sin responsable
    # asignado, estado de registros concretos y
    # cantidades anotadas con las entregadas.
    def afirmado_35(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Filas incompletas: apartar, aislar o separar las
    # que vienen sin responsable, profesional o dato
    # asignado para pedir el dato que falta es quedarse
    # con las incompletas, no comprobar la calidad.
    # Comprobar que ninguna quede sin responsable sigue
    # en comprobar calidad.
    if (afirmado_35(("apart", "aisl", "separ"))
            and "sin" in tokens
            and (_hay_raiz(tokens, ("asignad",))
                 or secuencia_4("dato", "que", "falta"))):
        conceptos.add("filas_incompletas")
        conceptos.difference_update(
            {"calidad_aviso", "calidad_regla",
             "comprobar"})

    # Modificar valor: cambiar o actualizar el estado
    # de unos registros, avisos o expedientes concretos
    # por su codigo a otro valor, sea cual sea el
    # sustantivo. Cambiar donde el estado diga un valor
    # por otro, sin codigo, sigue en buscar y
    # reemplazar, y la celda suelta en unico valor.
    if (afirmado_35(("cambia", "cambiar",
                     "actualiza", "actualizar"))
            and _hay_raiz(tokens, ("estado",))
            and "numero" in conceptos
            and not _hay_raiz(tokens, ("celda",))
            and not secuencia_4("donde", "el",
                                "estado")):
        conceptos.add("operar_valores")
        conceptos.discard("convertir")

    # Comparar cantidades: comparar las cantidades,
    # unidades o importes anotados, previstos o
    # declarados con los entregados, recibidos o reales
    # y senalar diferencias es esperado contra real,
    # no comparar grupos. Comparar entre sedes o rutas
    # senalando diferencias sigue en comparar grupos.
    if (afirmado_35(("compara", "comparar",
                     "contrasta", "contrastar"))
            and _hay_raiz(tokens, ("cantidades",
                                   "unidades",
                                   "importes",
                                   "horas", "plazas",
                                   "noches", "peso"))
            and _hay_raiz(tokens, ("anotad", "previst",
                                   "declarad",
                                   "presupuestad",
                                   "reservad",
                                   "ofertad",
                                   "pedid", "esperad"))
            and "con" in tokens
            and _hay_raiz(tokens, ("entregad",
                                   "recibid",
                                   "cobrad", "pesad",
                                   "ocupad", "dormid",
                                   "matriculad",
                                   "reales", "final"))):
        conceptos.add("esperado_real")

    # -- Contar cuantas por
    # cada responsable hoy mismo y ANOVA nombrado entre
    # talleres de la red.
    def afirmado_36(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Agrupar en Trabajo: contar cuantas o cuantos
    # hizo cada responsable, dependiente o mecanico es
    # agrupacion clasica; el «hoy mismo» de urgencia no
    # es un valor fijo. Poner el mismo responsable en
    # todas las filas sigue en columna con valor fijo.
    if (afirmado_36(("contar", "cuenta", "cuantas",
                     "cuantos"))
            and "cada" in tokens
            and not _hay_raiz(tokens, ("columna",))):
        conceptos.add("agrupacion_clasica")
        conceptos.discard("valor_fijo")

    # ANOVA: la tecnica nombrada manda; comparar entre
    # talleres, sedes o grupos con ANOVA no es red de
    # relaciones ni necesidades de fabricacion aunque
    # el dominio diga red o fabricacion. Sin ANOVA, la
    # red de relaciones sigue en su pieza.
    if (afirmado_36(("anova",))
            and _hay_raiz(tokens, ("compara", "entre",
                                   "grupo"))):
        conceptos.add("anova")
        conceptos.difference_update(
            {"red_relaciones", "necesidades",
             "dias_entre", "comparar"})

    # -- Clases practicas del
    # dominio no son equivalencia a efectos practicos.
    def afirmado_37(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Equivalencia TOST: «clases practicas», «practicas
    # de empresa» o «sesiones practicas» nombran el
    # dominio, no que dos cosas sean equivalentes a
    # efectos practicos. Sin equivalencia, margen,
    # tolerancia, igualdad ni «efectos practicos»
    # afirmados, lo practico del dominio no enciende
    # TOST y manda la medida: promedio o media con
    # dispersion por grupo a R, contar por cada a
    # Trabajo. Equivalentes a efectos practicos dentro
    # del margen sigue en TOST.
    if (_hay_raiz(tokens, ("practicas", "practicos",
                           "practica"))
            and not afirmado_37(
                ("equivalen", "tost", "margen",
                 "toler", "acepto", "acepta", "igual",
                 "iguales", "efectos"))
            and not secuencia_4("lo", "mismo")):
        conceptos.discard("equivalencia_tost")

    # -- Detectar duplicados
    # probables sin borrar ninguno.
    def afirmado_38(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Duplicados estadisticos: detectar registros
    # duplicados probables sin borrar ni eliminar
    # ninguno es solo detectar; lo negado no enciende
    # duplicar la tabla, quitar filas con errores ni
    # huecos. Duplicar la tabla sin alterar el original
    # y quitar duplicados dejando una copia siguen en
    # su pieza.
    if (afirmado_38(("detectar", "detecta", "buscar",
                     "busca"))
            and _hay_raiz(tokens, ("duplicad",))
            and _hay_raiz(tokens, ("probabl",
                                   "estadistic"))
            and (secuencia_4("sin", "borrar")
                 or secuencia_4("sin", "eliminar")
                 or secuencia_4("sin", "quitar"))):
        conceptos.add("duplicados_probables")
        conceptos.difference_update(
            {"duplicar_tabla", "quitar_errores",
             "huecos_columna", "quitar"})

    # -- Al revisar la hoja,
    # contar cuantas por cada responsable.
    def afirmado_39(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Agrupar en Trabajo: contar cuantas o cuantos
    # hizo cada responsable, sede o dependiente es
    # agrupacion clasica aunque el contexto diga «al
    # revisar la hoja»; revisar de contexto no es una
    # auditoria. Cuantas facturas revisar en la
    # auditoria, con auditoria o muestra afirmadas,
    # sigue en muestra de auditoria.
    if (afirmado_39(("contar", "cuenta"))
            and _hay_raiz(tokens, ("cuantas",
                                   "cuantos"))
            and "cada" in tokens
            and not afirmado_39(
                ("auditoria", "auditar", "auditor",
                 "muestra", "muestras"))):
        conceptos.add("agrupacion_clasica")
        conceptos.discard("muestra_auditoria")

    # -- Sumar dias por cada
    # equipo y juntar fecha y hora en una sola columna.
    def afirmado_40(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Agrupar en Trabajo: sumar los dias, horas o
    # importes por cada equipo, sede o responsable es
    # agrupacion clasica aunque diga este mes; no es
    # crear un calendario. Crear un calendario entre
    # dos fechas o generar fechas dia a dia sigue en
    # crear calendario.
    if (afirmado_40(("sumar", "suma", "total"))
            and "cada" in tokens
            and not afirmado_40(
                ("calendario", "generar", "genera"))):
        conceptos.add("agrupacion_clasica")
        conceptos.discard("crear_calendario")

    # Unir columnas: juntar o unir la fecha y la hora,
    # el nombre y los apellidos o dos columnas en una
    # sola columna es unir columnas, no sacar parte de
    # la fecha, girar filas a columnas ni apilar.
    # Extraer el dia de cada fecha y apilar una tras
    # otra siguen en su pieza.
    if (afirmado_40(("juntar", "junta", "unir", "une"))
            and secuencia_4("una", "sola", "columna")
            and _hay_raiz(tokens, ("fecha", "hora",
                                   "nombre",
                                   "apellido"))):
        conceptos.add("unir_columnas")
        conceptos.add("unir_textos")
        conceptos.difference_update(
            {"parte_fecha", "filas_a_columnas",
             "apilar", "columnas_a_filas"})

    # -- El dependiente de la
    # tienda, describir una columna y la media por
    # registro con dispersion.
    def afirmado_41(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Agrupar en Trabajo: el dependiente o la
    # dependienta es la persona de la tienda, una
    # dimension mas; no es que algo dependa de otra
    # columna. Sin forma verbal real de dependencia,
    # apaga explicar y dependen categorias. Si el
    # importe depende de cada dependiente, con depende
    # afirmado, sigue en regresion.
    if (any(token in ("dependiente", "dependientes",
                      "dependienta", "dependientas")
            for token in tokens)
            and not afirmado_41(
                ("depende", "dependen", "dependa",
                 "dependan", "dependencia",
                 "dependiendo", "independiente",
                 "explicar", "explica", "regresion",
                 "influy", "efecto"))):
        conceptos.difference_update(
            {"explicar", "dependen_categorias"})

    # Descriptivos: describir o resumir una columna con
    # media, mediana y cuartiles es resumir esa columna,
    # no agrupar por grupo aunque diga por venta.
    # Calcular la media por tienda con desviacion sigue
    # en agrupar con calculo.
    if (any(token in ("describir", "describe",
                      "describeme", "resumir", "resume",
                      "resumeme")
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - 4):i])
            for i, token in enumerate(tokens))
            and "columna" in tokens
            and not secuencia_4("por", "cada")
            and afirmado_41(
                ("media", "mediana", "cuartil",
                 "percentil", "desviacion"))):
        conceptos.add("resumir_columna")
        conceptos.difference_update(
            {"calculo_grupo", "valor_central_grupo"})
    # Agrupar con calculo en R: calcular la media, el
    # promedio o la mediana por registro, venta o tienda
    # con desviacion tipica, cuartiles o percentiles
    # afirmados es agrupar con calculo, no resumir una
    # columna. Describir la columna sigue en
    # descriptivos y la dispersion sola, sin media por
    # unidad, tambien.
    elif (afirmado_41(("calcular", "calcula"))
            and afirmado_41(
                ("media", "promedio", "mediana"))
            and "por" in tokens
            and afirmado_41(
                ("desviacion", "cuartil", "percentil",
                 "varian", "varia"))):
        conceptos.add("calculo_grupo")
        conceptos.add("valor_central_grupo")
        conceptos.difference_update(
            {"resumir_columna", "dispersion_llano"})

    # -- ANOVA y prueba pareada
    # con importe por pedido.
    def afirmado_42(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Comparar en R: el importe por pedido es la medida
    # que se compara entre tiendas con ANOVA o antes y
    # despues en las mismas clientas, no una division
    # fila a fila. La prueba nombrada o el antes y
    # despues de los mismos apaga el ratio de
    # calculadora; importe por pedido en una columna
    # nueva sigue en calculadora.
    if (afirmado_42(("anova",))
            or afirmado_42(("pareada", "pareado"))
            or ("antes_despues" in conceptos
                and "cambio_mismos" in conceptos)):
        conceptos.difference_update(
            {"ratio", "division_unidad",
             "rendimiento_unidad", "calculo_fila"})

    # -- La tarifa que regia
    # segun el historico.
    def afirmado_43(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Valor vigente: poner en cada registro la tarifa,
    # el precio o el valor que regia o estaba en vigor
    # el dia del registro segun el historico es traer
    # el valor vigente en esa fecha, no agrupar por
    # cada registro. Ver el historico de cambios sin
    # valor que regia sigue en su pieza.
    if (afirmado_43(("regia", "vigor", "vigente"))
            and afirmado_43(("historico", "historica"))
            and afirmado_43(
                ("tarifa", "precio", "valor",
                 "importe", "cuota"))):
        conceptos.add("valor_vigente_llano")
        conceptos.add("vigente")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "por_grupo", "extremo_grupo",
             "primero_ultimo_grupo", "agrupar",
             "segun_grupo"})

    # -- Dibujar en red las
    # relaciones.
    def afirmado_44(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Red de relaciones: dibujar en red las relaciones
    # entre familias que comparten educadora es la red,
    # no un grafico ni comparar grupos. Dibujar un
    # grafico de barras sin red sigue en grafico.
    if ("red_relaciones" in conceptos
            and afirmado_44(("red", "relaciones"))):
        conceptos.difference_update(
            {"grafico", "comparar"})

    # -- Columna con el valor
    # entre comillas y combinar por codigo exacto.
    def afirmado_45(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Columna con valor fijo: anadir en cada fila una
    # columna con el valor «campana...» es el mismo
    # valor en todas las filas, no un calculo. Columna
    # nueva con una operacion afirmada sigue en
    # calculadora.
    if (afirmado_45(("anadir", "anade", "crear",
                     "crea", "poner", "pon"))
            and "columna" in tokens
            and afirmado_45(("valor",), ventana=6)
            and not afirmado_45(
                ("calcular", "calcula", "sumar",
                 "suma", "sume", "sumen", "dividir",
                 "divide",
                 "multiplicar", "restar", "resta",
                 "porcentaje", "media", "promedio"))):
        conceptos.add("valor_fijo")
        conceptos.difference_update(
            {"columna_nueva", "calculo_fila"})

    # Unir tablas: combinar los proyectos y los tipos
    # por codigo exacto, sin buscar parecidos, es unir
    # por clave, no medir la relacion entre columnas.
    # Combinar estudios, en plural, sigue en
    # metaanalisis.
    if (afirmado_45(("combinar", "combina",
                     "fusionar", "fusiona",
                     "unir", "une"))
            and afirmado_45(("codigo", "clave"))
            and "estudios" not in tokens
            and "investigaciones" not in tokens):
        conceptos.add("unir_tablas_llano")
        conceptos.difference_update(
            {"relacion", "buscar"})

    # Agrupar con calculo en R: calcular en R el
    # promedio por proyecto y por arquitecto con
    # desviacion y cuartiles es agrupar con calculo;
    # el «en R» no es mi codigo R ni una version A/B.
    if (afirmado_45(("calcular", "calcula"))
            and afirmado_45(
                ("media", "promedio", "mediana"))
            and "por" in tokens
            and afirmado_45(
                ("desviacion", "cuartil", "percentil"))):
        conceptos.difference_update(
            {"codigo_r", "version", "relacion",
             "dispersion"})

    # -- Sacar el codigo de
    # cada descripcion libre.
    def afirmado_46(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Extraer patrones: sacar de cada descripcion libre
    # el codigo de referencia que lleve es extraer
    # patrones de un texto, no agrupar por cada
    # descripcion. Agrupar por cada tienda y sacar
    # parte de la fecha siguen en su pieza.
    if (afirmado_46(("sacar", "saca", "extraer",
                     "extrae"))
            and afirmado_46(
                ("descripcion", "texto", "nota",
                 "observaciones"))
            and afirmado_46(
                ("codigo", "referencia", "telefono",
                 "correo", "patron"))):
        conceptos.add("extraer_patron")
        conceptos.difference_update(
            {"agrupacion_clasica", "cada_grupo",
             "por_grupo", "extremo_grupo",
             "primero_ultimo_grupo", "agrupar"})

    # -- Contador de fila.
    def afirmado_47(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Numerar filas: poner un contador o numero de fila
    # a cada registro empezando en uno es numerar; el
    # contador no es consumo entre lecturas y el «me
    # hace falta» o los avisos del dominio no son
    # rellenar ni comprobar calidad. Consumo, lecturas,
    # rellenar o comprobar afirmados siguen en su pieza.
    if (afirmado_47(("contador", "numero"))
            and afirmado_47(("fila", "filas", "orden"))
            and "cada" in tokens
            and afirmado_47(("poner", "pon", "anadir",
                             "anade", "crear", "crea"))
            and not afirmado_47(
                ("consumo", "lecturas", "rellenar",
                 "comprobar"))):
        conceptos.add("numerar_filas")
        conceptos.difference_update(
            {"consumo", "consumo_entre_lecturas",
             "lecturas", "calidad_aviso", "falta",
             "rellenar_escribe"})

    # -- Dias trabajados por
    # cada equipo y texto para la reunion.
    def afirmado_48(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Agrupar en Trabajo: sumar los dias u horas
    # trabajados por cada equipo es suma clasica por
    # grupo; el «en cuanto tengas un hueco» de apertura
    # no es un hueco de ausencia. Contar dias sin
    # registros afirmado sigue en huecos de ausencia.
    if (afirmado_48(("sumar", "suma", "total"))
            and afirmado_48(("dias", "horas"))
            and afirmado_48(
                ("trabajados", "trabajadas",
                 "laborables"))
            and "cada" in tokens
            and not afirmado_48(
                ("huecos", "ausencia"))):
        conceptos.add("agrupacion_clasica")
        conceptos.difference_update(
            {"huecos_columna", "huecos_ausencia"})

    # Texto con cifras: escribir o redactar el texto
    # para la reunion o el informe con los totales es
    # texto con cifras; el «me hace falta» no es
    # rellenar vacios. Rellenar afirmado o texto negado
    # siguen en su pieza.
    if (afirmado_48(("escribir", "escribe",
                     "redactar", "redacta"))
            and afirmado_48(("texto",))
            and afirmado_48(
                ("reunion", "informe", "totales",
                 "cifras"))
            and not afirmado_48(("rellenar",))):
        conceptos.add("redactar")
        conceptos.difference_update(
            {"rellenar_escribe", "falta"})

    # -- Cuantas facturas
    # conviene auditar.
    def afirmado_49(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Muestra de auditoria: calcular cuantas facturas
    # conviene auditar y que se concluye de las
    # diferencias es muestra de auditoria; el «tendria
    # que» no es el tamano de una muestra de encuesta.
    # Auditar negado o encuesta afirmada siguen en su
    # pieza.
    if (afirmado_49(("cuantas", "cuantos"))
            and afirmado_49(("auditar", "auditoria"))
            and not afirmado_49(
                ("encuesta", "encuestar"))):
        conceptos.add("muestra_auditoria")
        conceptos.discard("tamano_muestra")

    # -- Formato que no se
    # sigue y separar en dos columnas.
    def afirmado_50(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Quitar filas con errores: descartar las entregas
    # cuya referencia no sigue el formato correcto es
    # quitar las filas con errores, no filtrar por una
    # condicion. Filtrar afirmado sigue en filtrar y
    # descartar negado no enciende la pieza.
    if (afirmado_50(("descartar", "descarta",
                     "excluir", "excluye",
                     "quitar", "quita"))
            and afirmado_50(("formato",))
            and (afirmado_50(
                    ("incorrecto", "incorrecta",
                     "erroneo", "invalido"))
                 or ("no" in tokens
                     and any(
                         token in ("sigue", "cumple",
                                   "respeta")
                         for token in tokens)))
            and not afirmado_50(("filtrar",))):
        conceptos.add("quitar_errores")
        conceptos.discard("filtrar")

    # Dividir columna: separar el agricultor y su
    # codigo, que vienen juntos, en dos columnas es
    # dividir la columna; el «en cuanto tengas un
    # hueco» no es un hueco de ausencia. Huecos o dias
    # sin registros afirmados siguen en su pieza y
    # separar negado no enciende la pieza.
    if (any(token in ("separar", "separa",
                      "partir")
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in tokens[max(0, i - 2):i])
            for i, token in enumerate(tokens))
            and any(
                tokens[i:i + 3] == ["en", "dos",
                                    "columnas"]
                for i in range(len(tokens) - 2))
            and not afirmado_50(
                ("huecos", "ausencia"))):
        conceptos.add("dividir")
        conceptos.add("partir_texto")
        conceptos.discard("huecos_columna")

    # -- Solapes sin ruido de
    # paso.
    def afirmado_51(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Detectar solapes: registros del mismo responsable
    # que se pisan en fechas es detectar solapes; el
    # «sin falta» de cortesia no es un aviso de calidad
    # ni un hueco y el sustantivo del dominio
    # («extracciones») no es extraer un patron.
    # Comprobar calidad, dias sin registros o sacar el
    # codigo afirmados siguen en su pieza y el solape
    # negado no apaga nada.
    if (afirmado_51(("pisan", "pisen", "pisando",
                     "solapan", "solapen", "solape",
                     "solapes"))
            and afirmado_51(("fecha", "fechas",
                             "horario", "hora",
                             "horas", "dia", "dias"))
            and not afirmado_51(("calidad",))
            and not afirmado_51(("codigo", "patron",
                                 "patrones"))):
        conceptos.add("solape")
        conceptos.discard("calidad_aviso")
        conceptos.discard("falta")
        conceptos.discard("huecos_columna")
        conceptos.discard("extraer_patron")

    # -- Distribuir un coste.
    def afirmado_52(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Repartir un total: distribuir el coste fijo entre
    # hornos segun su volumen es repartir el total; el
    # «sin falta» de cortesia no es falta por cobrar ni
    # apaga el reparto. Falta por cobrar afirmada sigue
    # en su pieza y distribuir negado no enciende nada.
    if (afirmado_52(("distribuir", "distribuye",
                     "repartir", "reparte",
                     "prorratear", "prorratea"))
            and afirmado_52(("coste", "costo", "gasto",
                             "total", "presupuesto",
                             "alquiler"))
            and afirmado_52(("entre", "segun"))
            and not afirmado_52(("cobrar", "receta",
                                 "ingrediente"))):
        conceptos.add("repartir")
        conceptos.add("repartir_comun")
        conceptos.discard("falta")
        conceptos.discard("falta_cobrar")

    # -- El fotografo no es una
    # foto.
    def afirmado_53(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Historico de cambios: el fotografo y el estudio
    # fotografico son la persona y el dominio, no fotos
    # o copias repetidas de una tarifa; contar por cada
    # fotografo es la agrupacion clasica y hacer una
    # copia exacta de la tabla es duplicarla.
    # Reconstruir el historial o el historico afirmados
    # siguen en su pieza.
    if (any(token.startswith("fotograf")
            for token in tokens)
            and not afirmado_53(("historial",
                                 "historico",
                                 "versiones"))):
        conceptos.discard("historico_cambios")

    # -- Peso neto de calculadora.
    def afirmado_54(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Calculadora: el peso neto es el bruto menos la tara,
    # el embalaje o el envase en cada paquete o fila; es
    # una resta fila a fila en Trabajo aunque el paquete
    # sea de ingredientes. El coste de una receta con sus
    # ingredientes sigue en su pieza y lo negado no
    # enciende el calculo.
    if (afirmado_54(("neto", "neta"))
            and afirmado_54(("bruto", "bruta"))
            and afirmado_54(("menos", "restar", "resta",
                             "descontar", "descuenta"))
            and afirmado_54(("tara", "embalaje", "envase",
                             "envoltorio", "caja"))
            and not afirmado_54(("coste", "costo",
                                 "receta"))):
        conceptos.add("calculo_fila")
        conceptos.add("operacion_columnas")
        conceptos.discard("coste_receta")

    # -- Combinar en una tabla.
    def afirmado_55(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Unir dos tablas: combinar o fusionar dos conjuntos
    # por su codigo o clave en una unica o sola tabla es
    # unirlos, no traer un dato buscandolo en otra.
    # Traer un dato de otra tabla sigue en su pieza,
    # combinar estudios sigue en meta-analisis y lo
    # negado no enciende la union.
    if (afirmado_55(("combinar", "combina", "fusionar",
                     "fusiona"))
            and afirmado_55(("codigo", "clave",
                             "referencia"))
            and afirmado_55(("unica", "sola", "solo"))
            and afirmado_55(("tabla",))
            and not afirmado_55(("estudio", "estudios",
                                 "parecido", "parecidos"))):
        conceptos.add("unir_tablas_llano")
        conceptos.add("unir")
        conceptos.difference_update(
            {"traer_dato", "traer_otra", "buscar_otra"})

    # -- Pareada continua.
    def afirmado_56(raices: tuple[str, ...],
                    ventana: int = 2) -> bool:
        return any(
            _casa_raiz(token, raiz)
            and not any(
                previo in ("no", "sin", "nunca", "ni")
                for previo in
                tokens[max(0, i - ventana):i])
            for i, token in enumerate(tokens)
            for raiz in raices)

    # Comparar antes y despues en los mismos: la prueba
    # pareada sobre una medida continua (tiempo, importe,
    # horas) es la pareada de siempre, no McNemar, que es
    # para una proporcion de si o no. McNemar o la
    # proporcion afirmados siguen en su pieza y lo negado
    # no enciende la pareada.
    if (afirmado_56(("pareada", "pareado", "pareadas",
                     "pareados"))
            and afirmado_56(("antes", "mismos", "mismas",
                             "despues"))
            and afirmado_56(("tiempo", "importe", "horas",
                             "hora", "peso", "precio",
                             "gasto", "ventas", "minutos",
                             "dias", "coste", "ingresos"))
            and not afirmado_56(("mcnemar", "proporcion",
                                 "porcentaje", "binario",
                                 "binaria"))):
        conceptos.add("antes_despues")
        conceptos.add("cambio_mismos")
        conceptos.discard("proporcion_antes_despues")
