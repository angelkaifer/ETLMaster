"""Frases en llano aterrizan por conceptos: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from test_intencion_por_conceptos_3 import FRASES_28

from etlmaster.buscador import (
    resolver_intencion,
)

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: negacion del sintagma nombrado en ambos
# sentidos, preparacion en llano, calculo R en llano,
# frontera de distintos y hueco aritmetico, con vecinos que
# no deben cambiar.
FRASES_NUEVAS_25 = [
    ('no quiero traer el telefono sin que se repitan filas quiero cruzar pedidos con clientes aunque salgan mas filas', 'trabajo', 'unir_tablas'),
    ('quiero traer el nombre desde la agenda sin duplicar pedidos no quiero unir las tablas multiplicando', 'trabajo', 'buscar_en_otra'),
    ('nada de proporciones ni frecuencias quiero sumar las ventas de cada tienda', 'trabajo', 'agrupar_resumir'),
    ('quiero la proporcion de cada canal y cuantas veces aparece no el total por canal', 'r', 'frecuencias'),
    ('no quiero si el efecto va a traves de las visitas quiero si la relacion varia segun la tienda', 'r', 'variante_moderacion'),
    ('descarta la moderacion y dime si el efecto se transmite a traves de la confianza', 'r', 'mediacion'),
    ('sin anadir columna calculada con expresion quiero contar pedidos por cliente', 'trabajo', 'agrupar_resumir'),
    ('quiero una columna calculada con formula no agrupar por sede', 'trabajo', 'calculadora'),
    ('el mismo albaran aparece tres veces dejame una unica copia', 'trabajo', 'quitar_duplicados'),
    ('quiero una columna con el mismo ano en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('quedarme con nombre telefono y correo y ponerles los nombres que uso yo', 'trabajo', 'seleccionar_renombrar'),
    ('quedarme solo con los pedidos de marzo sin cobrar', 'trabajo', 'filtrar'),
    ('haz una copia de la hoja de clientes para ensayar sin estropear la de partida', 'trabajo', 'duplicar_tabla'),
    ('quita las filas duplicadas exactas de la lista', 'trabajo', 'quitar_duplicados'),
    ('cuantos meses aguanta un abonado hasta cancelar contando tambien a quien continua', 'r', 'supervivencia'),
    ('cuantos dias pasan desde que pido hasta que me lo entregan', "r", 'calcular_fechas'),
    ('a los mismos alumnos los medi al principio y al final cuanto cambiaron', 'r', 'variante_pareadas'),
    ('los mismos socios dijeron si o no al principio y al final y quiero si la proporcion de si se movio', 'r', 'variante_mcnemar'),
    ('terminos que mas salen en las respuestas abiertas y en cuantas salen', 'r', 'palabras_repetidas'),
    ('comparar tres tratamientos en dolor movilidad y sueno a la vez en conjunto', 'r', 'variante_manova'),
    ('comparar cuatro tiendas juntas y mirar que pares se separan', 'r', 'variante_anova'),
    ('productos distintos que ha comprado cada almacen', 'trabajo', 'agrupar_resumir'),
    ('articulos diferentes vendidos en cada farmacia', 'trabajo', 'agrupar_resumir'),
    ('si las ventas de dos farmacias difieren de verdad', 'r', 'comparar_grupos'),
    ('media de ventas por cada farmacia', 'r', 'agrupar_resumir'),
    ('kilos por hectarea de cada finca', 'trabajo', 'calculadora'),
    ('coste entre kilometros de cada ruta', 'trabajo', 'calculadora'),
    ('una columna que diga vencido si paso la fecha y vigente si no', 'trabajo', 'columna_segun_condicion'),
    ('anade una columna constante con el ejercicio en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('dibujame barras mensuales de ventas para la reunion', 'r', 'grafico'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_23():
    assert len(FRASES_28) == 156
    assert len(FRASES_NUEVAS_25) == 30
    for tarea, banco, pieza in FRASES_28 + FRASES_NUEVAS_25:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion aterriza en lo afirmado sin explicacion que
    # nombre lo negado y la calculadora sigue sin
    # decidir: condicion y valor fijo ganan siempre al
    # hueco y a grafico.
    assert resolver_intencion(
        'a que hora cierra la panaderia del barrio') == []
    assert resolver_intencion(
        'donde arreglan bicicletas un festivo') == []
    assert resolver_intencion('qwer asdf zxcv') == []
    destino = resolver_intencion(
        "no quiero frecuencias ni proporciones, quiero "
        "contar cuántos pedidos ha hecho cada cliente")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "agrupar_resumir")
    assert "frecuencia" not in destino["porque"].lower()
    assert "proporcion" not in destino["porque"].lower()
    destino = resolver_intencion(
        "sin crear ninguna columna con fórmula, quiero "
        "agrupar sumando las ventas por sede")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "agrupar_resumir")
    assert "formula" not in destino["porque"].lower()
    assert "calculadora" not in destino["porque"].lower()
    destino = resolver_intencion(
        "rendimiento por hectárea de cada parcela, kilos "
        "entre hectáreas")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # Vaciar el buscador R con un chip de familia deja las
    # preguntas que encajan vacias en el DOM, como tecleo y
    # Escape: con el buscador vacio no se repuebla el nodo.
    # En movil la x nativa del buscador no tapa el final
    # del texto tecleado, sin cambiar la fila ni PC.

# Frases en llano (156 consultas en
# llano, ): negacion que aterriza
# en lo negado y familia negada mostrada, frontera
# clasica con vocabulario de acumulado y primero, hueco
# aritmetico que no llega al hueco y llano de
# preparacion y de calculo R en vecina o sin
# resultado. Banco de hoy: las de banco final en R aterrizan
# en Trabajo con destino final R.
FRASES_29 = [
    ('de la lista de citas solo me interesan las de la semana que viene que estén confirmadas', 'trabajo', 'filtrar'),
    ('el mismo cliente me sale tres veces seguidas con los mismos datos y quiero dejarlo una sola vez', 'trabajo', 'quitar_duplicados'),
    ('al final del archivo hay renglones en blanco que estorban', 'trabajo', 'quitar_filas_vacias'),
    ('fuera los encargos donde falte el móvil de contacto o la calle de entrega', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los importes me llegan escritos como texto y no puedo tratarlos como números', 'trabajo', 'cambiar_tipo'),
    ('los nombres traen huecos de más delante y entre las palabras', 'trabajo', 'recortar_espacios'),
    ('donde pone Avda. quiero que ponga Avenida en todas las direcciones', 'trabajo', 'buscar_reemplazar'),
    ('esta celda concreta del importe está mal tecleada y la corrijo a mano viéndola en la tabla', 'trabajo', 'modificar_unico_valor'),
    ('cuando la provincia viene en blanco, pon la misma que la fila de arriba', 'trabajo', 'rellenar_vacios'),
    ('pásame los apellidos de la plantilla a mayúsculas', 'trabajo', 'mayusculas'),
    ('antes de cruzar el padrón con socios, déjame los nombres sin acentos', 'trabajo', 'quitar_acentos'),
    ('aparta y descarta las filas cuyo importe no sea un número válido', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame qué filas han quedado apartadas y por qué motivo cada una', 'trabajo', 'ver_filas_con_errores'),
    ('mira si las fechas vienen como fechas de verdad y los precios como cantidades', 'trabajo', 'comprobar_datos'),
    ('comprueba mis reglas: el descuento no puede pasar del 30 por ciento y el cliente es obligatorio', 'trabajo', 'comprobar_calidad'),
    ('cruza pedidos con clientes por el código y que salgan todas las combinaciones aunque se repitan filas', 'trabajo', 'unir_tablas'),
    ('con el código de cada proveedor, añade su razón social desde el fichero de proveedores sin repetir encargos', 'trabajo', 'buscar_en_otra'),
    ('los nombres de empresas no coinciden exactos entre listas; propón la pareja más parecida con su grado de parecido', "r", 'buscar_parecidos'),
    ('para cada factura trae la tarifa que estaba en vigor el día en que se emitió', 'trabajo', 'valor_vigente_fecha'),
    ('qué facturas no aparecen en la lista de cobros', 'trabajo', 'filas_sin_pareja'),
    ('combina cada tienda con cada mes para ver qué combinaciones deberían existir', 'trabajo', 'generar_esperadas'),
    ('junta los archivos de enero, febrero y marzo uno debajo de otro en una sola lista', 'trabajo', 'apilar'),
    ('pasa estos registros al formato que pide la asesoría, cada campo en su sitio', 'trabajo', 'mapear'),
    ('marca cada día de trabajo como laborable o festivo según nuestro calendario', 'trabajo', 'aplicar_calendario'),
    ('crea una columna con el importe dividido entre las unidades de cada línea', 'trabajo', 'calculadora'),
    ('si el importe pasa de mil, que ponga revisar; si no, que ponga vale', 'trabajo', 'columna_segun_condicion'),
    ('crea una columna constante con el ejercicio 2026 para todos los registros', 'trabajo', 'columna_valor_fijo'),
    ('junta el nombre y el primer apellido en una sola columna con un espacio entre medias', 'trabajo', 'unir_columnas'),
    ('separa la columna de ciudad y código postal en dos columnas distintas', 'trabajo', 'dividir_columna'),
    ('de cada código de artículo conserva únicamente sus tres letras iniciales', 'trabajo', 'parte_texto'),
    ('de la fecha de alta saca el año en una columna nueva', 'trabajo', 'sacar_parte_fecha'),
    ('qué plazo hay, en días, desde que entra el encargo hasta que se sirve', "r", 'calcular_fechas'),
    ('cambia el precio del artículo con código A-17 allá donde aparezca, buscándolo por su código', 'trabajo', 'modificar_valor'),
    ('redondea cada precio a céntimos, dos cifras tras la coma', 'trabajo', 'redondear'),
    ('enumera los registros empezando en uno', 'trabajo', 'numerar_filas'),
    ('convierte el peso de cada paquete a gramos desde kilos', 'trabajo', 'convertir_unidades'),
    ('quédate solo con fecha, cliente e importe, en ese orden y con nombres más claros', 'trabajo', 'seleccionar_renombrar'),
    ('quita la columna de observaciones internas, no la necesito para nada', 'trabajo', 'eliminar_columna'),
    ('pon las facturas empezando por la última emitida', 'trabajo', 'ordenar'),
    ('los meses están cada uno en su columna y quiero una fila por cada mes y tienda', 'trabajo', 'columnas_a_filas'),
    ('convierte cada categoría de gasto en una columna con su total por mes', 'trabajo', 'filas_a_columnas'),
    ('quédate con las diez primeras filas de la lista ya ordenada', 'trabajo', 'tomar_muestra'),
    ('duplica el listado para probar otra vía conservando el de partida intacto', 'trabajo', 'duplicar_tabla'),
    ('cuánto he facturado en total por cada tienda este año', 'trabajo', 'agrupar_resumir'),
    ('con las fotos mensuales de la lista de precios, reconstruye desde cuándo hasta cuándo valió cada precio', "r", 'historico_cambios'),
    ('detecta reservas del mismo apartamento cuyas fechas se pisan entre sí', "r", 'detectar_solapes'),
    ('reparte la factura de la luz entre los locales según los metros de cada uno', "r", 'repartir_total'),
    ('quiero el acumulado de ventas mes a mes y la media de los últimos tres meses', "r", 'acumulado_media_movil'),
    ('para cada socio conserva únicamente su última adquisición', 'trabajo', 'ultima_fila_grupo'),
    ('compara lo que debería haber en caja con lo contado y dime la diferencia y si cuadra', "r", 'comparar_cantidades'),
    ('cuántos días faltan para que caduque cada producto y cuáles están ya vencidos', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador de agua, cuánto se consumió en cada periodo', "r", 'consumo_entre_lecturas'),
    ('aplica la misma cadena de pasos portal a portal, uno por uno', 'trabajo', 'repetir_por_cada'),
    ('genera una tabla con todos los días del año y nuestros festivos', 'trabajo', 'crear_calendario'),
    ('cuánto cuesta elaborar cada plato sumando sus ingredientes y subrecetas', "r", 'coste_receta_producto'),
    ('qué ingredientes hay que comprar para los pedidos, descontando lo que ya hay en almacén', "r", 'necesidades_fabricar_comprar'),
    ('de la lista de jefes y empleados, saca el nivel de cada persona y cuánta gente cuelga de ella', "r", 'organigrama_categorias'),
    ('déjame programar en Python el paso a mi manera', 'trabajo', 'mi_codigo_python'),
    ('empieza el análisis desde la tabla de ventas que ya preparé en Trabajo', 'r', 'elegir_tabla'),
    ('por cada comercial, su venta típica del medio y el valor que solo supera el diez por ciento de sus ventas', 'r', 'agrupar_resumir'),
    ('resume cómo es la columna de importes: centro, dispersión y valores raros', 'r', 'descriptivos'),
    ('cuántas veces aparece cada forma de pago y qué parte del total es cada una', 'r', 'frecuencias'),
    ('tengo cuarenta columnas de medidas y quiero resumirlas en unas pocas que recojan casi todo', 'r', 'pca'),
    ('combina los resultados de varios estudios en una sola cifra teniendo en cuenta su error', 'r', 'meta_analisis'),
    ('esperaba un veinte por ciento de devoluciones; encaja lo observado con ese porcentaje', 'r', 'variante_binomial'),
    ('en qué horquilla se mueve realmente el porcentaje de socios que renuevan', 'r', 'variante_intervalo_proporcion'),
    ('las preguntas de la encuesta se agrupan en factores ocultos; quiero descubrirlos', 'r', 'comodin_factorial'),
    ('el proceso de llenado se mantiene estable o se está saliendo de la tolerancia', 'r', 'control_proceso'),
    ('mira si las primeras cifras de los gastos siguen la ley natural de los números o hay trampa', 'r', 'benford'),
    ('cuántas facturas tengo que revisar para auditar y qué concluyo si encuentro errores', 'r', 'muestra_auditoria'),
    ('cruza el canal de venta con si hubo devolución y mira si dependen el uno del otro', 'r', 'contingencia'),
    ('cuando sube el gasto en publicidad, suben también las ventas; cuánto van de la mano', 'r', 'correlacion'),
    ('cuánto explica el precio, la distancia y el tamaño en las ventas de cada tienda', 'r', 'regresion'),
    ('la formación mejora las ventas porque antes sube la confianza, o va directo', 'r', 'mediacion'),
    ('quién se relaciona con quién entre los socios y con qué intensidad según los contactos', 'r', 'red_relaciones'),
    ('qué hace probable que un cliente renueve o no renueve según sus datos', 'r', 'variante_logistica'),
    ('cuántas averías al mes cabe esperar según la antigüedad y el uso de cada máquina', 'r', 'variante_poisson'),
    ('la relación entre precio y ventas cambia según sea temporada alta o baja', 'r', 'variante_moderacion'),
    ('qué tan bien separa mi puntuación de riesgo a los que impagan de los que pagan, y dónde pongo el corte', 'r', 'curva_roc'),
    ('quiero prever las ventas de los próximos meses, con margen, según tendencia y temporada', 'r', 'serie_temporal'),
    ('dame reglas sencillas de sí o no que predigan si un pedido se retrasa, con su acierto', 'r', 'arbol_decision'),
    ('cuánto tiempo pasa hasta que un cliente se da de baja, contando a los que siguen activos', 'r', 'supervivencia'),
    ('muchos árboles votando para predecir qué clientes se irán, con acierto fuera de muestra', 'r', 'variante_random_forest'),
    ('previsión de la serie con modelo ARIMA e intervalo, revisando los residuos', 'r', 'variante_arima'),
    ('venden de verdad distinto las tiendas con escaparate nuevo frente a las demás, o es casualidad', 'r', 'comparar_grupos'),
    ('contrasta el desempeño sabiendo que la gente está agrupada por sucursal', 'r', 'mixtos'),
    ('las preguntas de mi escala de satisfacción miden todas lo mismo de forma fiable', 'r', 'mide_bien'),
    ('hay diferencia entre los cuatro turnos o todos rinden igual, y qué pares se diferencian', 'r', 'variante_anova'),
    ('mide el avance de cada estudiante entre el inicio y el fin del taller', 'r', 'variante_pareadas'),
    ('mis tiempos de entrega se apartan del objetivo de cuarenta y ocho horas que me marqué', 'r', 'variante_una_muestra'),
    ('puedo dar por equivalentes a ambos suministradores dentro de lo que tolero', 'r', 'variante_tost'),
    ('contrasta los colectivos descontando el efecto de la edad', 'r', 'variante_ancova'),
    ('difieren los grupos en el conjunto de medidas a la vez: ventas, visitas y ticket', 'r', 'variante_manova'),
    ('varios jueces puntúan lo mismo; concuerdan sus mediciones entre sí', 'r', 'variante_icc'),
    ('dos métodos miden lo mismo; concuerdan o uno da sistemáticamente más que otro', 'r', 'variante_bland_altman'),
    ('qué versión de la página convierte más, la A o la B, y por cuánto', 'r', 'variante_ab'),
    ('en los mismos clientes, cambió la proporción de sí antes y después de la campaña', 'r', 'variante_mcnemar'),
    ('cuántos casos necesito para detectar una mejora que me importa de verdad', 'r', 'variante_potencia'),
    ('qué explicación apoyan más los datos según Bayes', 'r', 'comodin_bayes'),
    ('agrupa a los clientes parecidos en segmentos sin decirme yo cuántos', 'r', 'clustering'),
    ('qué palabras se repiten más en los comentarios de los clientes', 'r', 'palabras_repetidas'),
    ('dibújame un gráfico de diagnóstico: dispersión con recta y residuos', 'r', 'grafico_investigacion'),
    ('quiero un gráfico de barras de ventas por mes para enseñarlo en la reunión', 'r', 'grafico'),
    ('escribe un texto donde las cifras se rellenen solas, como subió un tanto por ciento', 'r', 'texto_huecos'),
    ('pinta un mapa por provincias con las ventas de cada zona', 'r', 'comodin_mapa'),
    ('déjame programar en R el análisis a mi manera', 'r', 'mi_codigo_r'),
    ('cuántas compras acumula cada socio del club', 'trabajo', 'agrupar_resumir'),
    ('importe acumulado que ha vendido cada vendedor', 'trabajo', 'agrupar_resumir'),
    ('la venta más pequeña de cada tienda', 'trabajo', 'agrupar_resumir'),
    ('el pedido más grande de cada mes', 'trabajo', 'agrupar_resumir'),
    ('cuántos clientes diferentes ha atendido cada empleado', 'trabajo', 'agrupar_resumir'),
    ('junta en una celda los productos que pidió cada cliente', 'trabajo', 'agrupar_resumir'),
    ('qué artículo estrenó cada comprador en su primera compra', 'trabajo', 'agrupar_resumir'),
    ('el último importe registrado de cada cuenta', 'trabajo', 'agrupar_resumir'),
    ('la venta media por tienda', 'r', 'agrupar_resumir'),
    ('el valor del medio de los salarios de cada departamento', 'r', 'agrupar_resumir'),
    ('el valor por debajo del cual está la cuarta parte de los tickets de cada tienda', 'r', 'agrupar_resumir'),
    ('el valor que solo supera una cuarta parte de los pedidos de cada zona', 'r', 'agrupar_resumir'),
    ('el tiempo de espera que solo supera el diez por ciento de los clientes de cada oficina', 'r', 'agrupar_resumir'),
    ('la nota media de cada alumno pesando cada examen por su importancia', 'r', 'agrupar_resumir'),
    ('qué porcentaje es lo cobrado respecto a lo facturado en cada tienda', 'r', 'agrupar_resumir'),
    ('en porcentaje, cuánto del conjunto vende cada sucursal', 'r', 'agrupar_resumir'),
    ('no quiero un gráfico de barras, quiero saber si el proceso de llenado es estable', 'r', 'control_proceso'),
    ('no quiero comparar grupos, quiero prever las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('no quiero unir las tablas multiplicando filas, quiero traer el nombre del proveedor por su código sin multiplicar', 'trabajo', 'buscar_en_otra'),
    ('no quiero traer datos sin duplicar, quiero unir pedidos y líneas aunque se multipliquen las filas', 'trabajo', 'unir_tablas'),
    ('quiero quedarme solo con las filas que cumplen mis condiciones, no quiero agrupar por tienda', 'trabajo', 'filtrar'),
    ('quiero la venta media por tienda, no el total por tienda', 'r', 'agrupar_resumir'),
    ('no quiero el total por tienda, quiero la venta media por tienda', 'r', 'agrupar_resumir'),
    ('no quiero contar pedidos por cliente, quiero qué parte del total es cada forma de pago', 'r', 'frecuencias'),
    ('quiero contar los pedidos de cada cliente, no las proporciones de cada valor', 'trabajo', 'agrupar_resumir'),
    ('no quiero código Python, déjame programar en R el análisis a mi manera', 'r', 'mi_codigo_r'),
    ('no quiero código R, déjame programar en Python el paso a mi manera', 'trabajo', 'mi_codigo_python'),
    ('no quiero ver las filas con errores, quiero quitarlas de la tabla', 'trabajo', 'quitar_filas_con_errores'),
    ('quiero ver las filas apartadas con su motivo, no quitarlas', 'trabajo', 'ver_filas_con_errores'),
    ('no quiero solo ordenar la lista, quiero quedarme con las cinco primeras filas', 'trabajo', 'tomar_muestra'),
    ('no quiero una columna con fórmula, quiero agrupar sumando los importes por tienda', 'trabajo', 'agrupar_resumir'),
    ('no quiero agrupar sumando, quiero una columna nueva con el precio por la cantidad de cada línea', 'trabajo', 'calculadora'),
    ('no quiero prever el futuro, quiero el acumulado y la media de los últimos meses', "r", 'acumulado_media_movil'),
    ('quiero prever los próximos meses, no describir lo ya pasado con acumulados', 'r', 'serie_temporal'),
    ('no quiero juntar los archivos uno debajo de otro, quiero cruzarlos por el código común', 'trabajo', 'unir_tablas'),
    ('quiero apilar los meses uno debajo de otro, no cruzarlos por código', 'trabajo', 'apilar'),
    ('no quiero saber si dos cosas van de la mano, quiero saber qué explica las ventas', 'r', 'regresion'),
    ('quiero saber si publicidad y ventas suben a la vez, no explicar las ventas con varias columnas', 'r', 'correlacion'),
    ('no quiero un gráfico para enseñar, quiero uno de diagnóstico con residuos', 'r', 'grafico_investigacion'),
    ('quiero un gráfico de barras para la reunión, no uno de diagnóstico', 'r', 'grafico'),
    ('columna nueva multiplicando el precio por la cantidad en cada línea', 'trabajo', 'calculadora'),
    ('en cada fila, divide el gasto entre los kilómetros para sacar el coste por kilómetro', 'trabajo', 'calculadora'),
    ('una columna que sea el sueldo bruto menos las retenciones de cada nómina', 'trabajo', 'calculadora'),
    ('columna con el cuadrado de la distancia de cada envío', 'trabajo', 'calculadora'),
    ('columna con el valor absoluto de la desviación de cada fila', 'trabajo', 'calculadora'),
    ('deja cada importe redondeado a euros enteros', 'trabajo', 'redondear'),
    ('pasa cada distancia de millas a kilómetros', 'trabajo', 'convertir_unidades'),
    ('columna que ponga alto si el importe pasa de mil y bajo si no', 'trabajo', 'columna_segun_condicion'),
    ('reparte el gasto común entre los socios según su cuota', "r", 'repartir_total'),
    ('suma los importes por cada categoría de gasto', 'trabajo', 'agrupar_resumir'),
]

FRASES_NUEVAS_26 = [
    ('no quiero contar ventas por comercial quiero que parte del total supone cada modo de cobro', 'r', 'frecuencias'),
    ('quiero contar encargos de cada repartidor no que parte del total es cada estado', 'trabajo', 'agrupar_resumir'),
    ('nada de codigo en R dejame escribir mi paso en Python a mi aire', 'trabajo', 'mi_codigo_python'),
    ('no quiero programar en Python quiero mi codigo en R desde cero', 'r', 'mi_codigo_r'),
    ('quiero juntar enero y febrero uno debajo del otro no mezclarlos por la referencia', 'trabajo', 'apilar'),
    ('no quiero apilar los trimestres quiero cruzarlos por la referencia comun', 'trabajo', 'unir_tablas'),
    ('no me digas si precio y demanda van juntos dime que explica la demanda', 'r', 'regresion'),
    ('dime si visitas y ventas se mueven a la vez no que explica las ventas', 'r', 'correlacion'),
    ('sin prever nada ensename el acumulado mes a mes con su media reciente', "r", 'acumulado_media_movil'),
    ('quiero prever el trimestre que viene no el acumulado de lo pasado', 'r', 'serie_temporal'),
    ('cuantas visitas acumula cada guia del museo', 'trabajo', 'agrupar_resumir'),
    ('importe acumulado vendido por cada comercial de la zona', 'trabajo', 'agrupar_resumir'),
    ('que producto probo cada cliente en su primer pedido', 'trabajo', 'agrupar_resumir'),
    ('ingresos acumulados cada mes con la media reciente de tres meses', "r", 'acumulado_media_movil'),
    ('la nota media de cada grupo de alumnos', 'r', 'agrupar_resumir'),
    ('columna nueva con el jornal menos los descuentos de cada trabajador', 'trabajo', 'calculadora'),
    ('columna con el cubo del lado de cada caja', 'trabajo', 'calculadora'),
    ('columna con el valor absoluto del error de cada medicion', 'trabajo', 'calculadora'),
    ('columna de aviso que diga urgente con plazo corto y normal si sobra tiempo', 'trabajo', 'columna_segun_condicion'),
    ('columna constante con la delegacion en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('de la agenda solo me interesan los contactos de la semana que viene ya confirmados', 'trabajo', 'filtrar'),
    ('al principio del listado hay lineas en blanco que sobran', 'trabajo', 'quitar_filas_vacias'),
    ('fuera las reservas donde falte el correo o el telefono de contacto', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('revisa si los importes vienen como cantidades de verdad y las fechas como fechas', 'trabajo', 'comprobar_datos'),
    ('une albaranes y facturas por su referencia aunque alguna linea salga repetida en las combinaciones', 'trabajo', 'unir_tablas'),
    ('con la referencia de cada cliente anade su domicilio desde el fichero de clientes sin repetir pedidos', 'trabajo', 'buscar_en_otra'),
    ('genera cada tienda con cada mes para ver las combinaciones que deberian existir', 'trabajo', 'generar_esperadas'),
    ('los importes llegan como texto y quiero pasarlos a numeros', 'trabajo', 'cambiar_tipo'),
    ('en que horquilla esta realmente la proporcion de clientes que repiten', 'r', 'variante_intervalo_proporcion'),
    ('mira si el primer digito de cada importe sigue la ley natural o hay manipulacion', 'r', 'benford'),
    ('compara el rendimiento sabiendo que el alumnado esta agrupado por aula', 'r', 'mixtos'),
    ('mide el progreso de cada alumno entre el principio y el final del curso', 'r', 'variante_pareadas'),
    ('que hipotesis apoyan mas los datos segun Bayes', 'r', 'comodin_bayes'),
    ('explica las ventas con precio y publicidad cuanto aporta cada una', 'r', 'regresion'),
    ('encaja la proporcion de devoluciones con el veinte por ciento esperado', 'r', 'variante_binomial'),
    ('suma las ventas por cada sucursal', 'trabajo', 'agrupar_resumir'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_24():
    assert len(FRASES_29) == 156
    assert len(FRASES_NUEVAS_26) == 36
    for tarea, banco, pieza in FRASES_29 + FRASES_NUEVAS_26:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion aterriza en lo afirmado sin nombrar lo
    # negado en destino, explicacion ni familia mostrada
    # y la calculadora aterriza en Trabajo:
    # condicion y valor fijo ganan siempre al hueco.
    assert resolver_intencion(
        'a que hora abre la biblioteca del pueblo') == []
    assert resolver_intencion(
        'donde venden paraguas un domingo') == []
    assert resolver_intencion('zxcv asdf qwer') == []
    destino = resolver_intencion(
        "no quiero prever el futuro, quiero el "
        "acumulado y la media de los ultimos meses")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "acumulado_media_movil")
    # La familia nunca queda vacia: si la suya nombra
    # lo negado, en su lugar va el oficio del banco.
    assert destino["familia"] == "Calcular e informar"
    assert "prever" not in destino["porque"].lower()
    destino = resolver_intencion(
        "no quiero codigo R, dejame programar en "
        "Python el paso a mi manera")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "mi_codigo_python")
    assert "codigo r" not in destino["titulo"].lower()
    destino = resolver_intencion(
        "columna con el valor absoluto de la "
        "desviacion de cada fila")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # La interfaz no pinta parentesis de familia vacia y
    # vaciar el buscador R con un chip deja las preguntas
    # que encajan vacias en el DOM, como tecleo y Escape.

# Frases en llano (156 consultas en
# llano, ): negacion que aterriza
# en lo negado o en nada, calculo R en llano o nombrado
# en vecina o sin destino, preparacion en llano y
# frontera de calculo por grupo en llano o por
# segmento. Banco de hoy: las de banco final en R aterrizan
# en Trabajo con destino final R.
FRASES_30 = [
    ('de las citas de la peluquería quiero ver solo las que están confirmadas para mañana', 'trabajo', 'filtrar'),
    ('el listado de clientes salió con la misma ficha calcada varias veces y quiero dejar cada una una sola vez', 'trabajo', 'quitar_duplicados'),
    ('en la hoja de pedidos hay renglones totalmente en blanco entre medias y quiero que desaparezcan', 'trabajo', 'quitar_filas_vacias'),
    ('aparta las fichas de alumnos a las que les falta algún dato de contacto', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('las cantidades llegan entre comillas como palabras y deben pasar a cifra operable', 'trabajo', 'cambiar_tipo'),
    ('hay espacios sobrantes rodeando los apellidos y quiero recortarlos', 'trabajo', 'recortar_espacios'),
    ('donde ponga la abreviatura antigua de la calle quiero que ponga el nombre completo nuevo', 'trabajo', 'buscar_reemplazar'),
    ('en esta celda concreta el teléfono está mal y quiero corregirlo a mano viéndolo', 'trabajo', 'modificar_unico_valor'),
    ('cuando la provincia viene en blanco quiero que herede la de la fila anterior', 'trabajo', 'rellenar_vacios'),
    ('pasa los apellidos a letras grandes para las etiquetas de envío', 'trabajo', 'mayusculas'),
    ('quita las tildes de los titulares para emparejarlos, sin tocar la ñ', 'trabajo', 'quitar_acentos'),
    ('descarta los registros cuyo código postal no encaja con el formato que debe tener', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame qué registros apartaste por venir mal y el motivo de cada uno', 'trabajo', 'ver_filas_con_errores'),
    ('revisa que cada fecha sea una fecha y cada importe un número antes de seguir', 'trabajo', 'comprobar_datos'),
    ('valida que todo albarán lleve cliente y que la rebaja nunca pase del límite fijado', 'trabajo', 'comprobar_calidad'),
    ('pega a cada factura los datos de su cliente aunque un cliente tenga muchas facturas y se repitan filas', 'trabajo', 'unir_tablas'),
    ('trae el precio de cada artículo desde el catálogo por su código sin que se me dupliquen líneas', 'trabajo', 'buscar_en_otra'),
    ('los nombres de proveedores no coinciden letra a letra entre las dos listas y quiero la pareja más parecida con su porcentaje', "r", 'buscar_parecidos'),
    ('asigna a cada operación el precio oficial que regía en su fecha', 'trabajo', 'valor_vigente_fecha'),
    ('qué pedidos no aparecen en la lista de entregados', 'trabajo', 'filas_sin_pareja'),
    ('quiero todas las combinaciones posibles de tienda y mes para ver cuáles faltan', 'trabajo', 'generar_esperadas'),
    ('junta las ventas de enero, febrero y marzo una debajo de otra en una sola tabla', 'trabajo', 'apilar'),
    ('pasa estos registros al formato de la asesoría encajando cada campo en su sitio', 'trabajo', 'mapear'),
    ('señala en cada jornada si trabajamos o es fiesta según nuestro calendario laboral', 'trabajo', 'aplicar_calendario'),
    ('crea una columna con una fórmula libre que combine precio, cantidad y descuento a mi manera', 'trabajo', 'calculadora'),
    ('añade una etiqueta que diga urgente si el plazo es menor de dos días y normal si no', 'trabajo', 'columna_segun_condicion'),
    ('añade a todas las filas una columna que diga siempre campaña de primavera', 'trabajo', 'columna_valor_fijo'),
    ('une el nombre de pila con los apellidos en un único campo', 'trabajo', 'unir_columnas'),
    ('parte la dirección completa en calle y número usando la coma como corte', 'trabajo', 'dividir_columna'),
    ('quédate solo con los tres primeros caracteres del código de almacén', 'trabajo', 'parte_texto'),
    ('de la fecha de alta quiero sacar una columna solo con el trimestre', 'trabajo', 'sacar_parte_fecha'),
    ('días transcurridos desde el encargo hasta la entrega al cliente', "r", 'calcular_fechas'),
    ('cambia el estado del cliente con código 4815 buscándolo por su código, no a ojo en la tabla', 'trabajo', 'modificar_valor'),
    ('ajusta cada cantidad a céntimos, dos cifras tras la coma', 'trabajo', 'redondear'),
    ('numera los registros en orden: primero, segundo, tercero y así', 'trabajo', 'numerar_filas'),
    ('expresa cada peso en gramos en vez de en kilos', 'trabajo', 'convertir_unidades'),
    ('quédate solo con fecha, cliente e importe y ponles los nombres que usa mi gestoría', 'trabajo', 'seleccionar_renombrar'),
    ('quita las columnas de observaciones internas que no quiero enviar', 'trabajo', 'eliminar_columna'),
    ('pon los encargos empezando por el último que entró', 'trabajo', 'ordenar'),
    ('cada mes que hoy es columna debe convertirse en su propio renglón', 'trabajo', 'columnas_a_filas'),
    ('convierte cada categoría de gasto en una columna nueva sumando por mes', 'trabajo', 'filas_a_columnas'),
    ('quédate con las veinte primeras filas para hacer una prueba rápida', 'trabajo', 'tomar_muestra'),
    ('duplica la hoja de datos para experimentar aparte con seguridad', 'trabajo', 'duplicar_tabla'),
    ('cuánto facturó cada comercial este trimestre sumando sus facturas', 'trabajo', 'agrupar_resumir'),
    ('con las fotos mensuales de la ficha de cliente quiero reconstruir qué cambió y desde cuándo valía cada versión', "r", 'historico_cambios'),
    ('detecta citas de la misma consulta que coinciden en horario', "r", 'detectar_solapes'),
    ('distribuye la factura eléctrica entre tiendas en proporción a su superficie', "r", 'repartir_total'),
    ('quiero la suma que se va acumulando mes a mes y la media de los últimos tres meses', "r", 'acumulado_media_movil'),
    ('para cada comprador conserva únicamente su última operación', 'trabajo', 'ultima_fila_grupo'),
    ('arqueo: contrasta el saldo esperado con el efectivo contado y su diferencia', "r", 'comparar_cantidades'),
    ('avísame de los días hasta la caducidad de cada partida y las ya pasadas', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador de agua quiero el consumo de cada periodo', "r", 'consumo_entre_lecturas'),
    ('repite los mismos pasos de limpieza por cada portal de viviendas por separado', 'trabajo', 'repetir_por_cada'),
    ('crea el calendario anual completo con fines de semana y fiestas', 'trabajo', 'crear_calendario'),
    ('coste completo de cada receta incluyendo salsas que a su vez llevan ingredientes', "r", 'coste_receta_producto'),
    ('explota los encargos contra el stock y dime necesidades de producción y compra', "r", 'necesidades_fabricar_comprar'),
    ('saca el nivel de cada empleado en el organigrama y cuánta gente cuelga de cada jefe', "r", 'organigrama_categorias'),
    ('déjame programar en Python mi transformación personalizada de los datos', 'trabajo', 'mi_codigo_python'),
    ('quiero partir de la tabla de ventas que ya preparé en Trabajo para analizarla aquí', 'r', 'elegir_tabla'),
    ('por cada tienda quiero la media y la mediana del ticket, no solo el total', 'r', 'agrupar_resumir'),
    ('hazme un resumen completo de la columna de importes: media, dispersión, cuartiles y valores raros', 'r', 'descriptivos'),
    ('qué proporción de cobros fue con tarjeta, efectivo o transferencia y cuántos hubo de cada', 'r', 'frecuencias'),
    ('treinta preguntas muy parecidas de un cuestionario quiero condensarlas en unos pocos ejes', 'r', 'pca'),
    ('tengo el resultado de cinco estudios parecidos y quiero una cifra común combinándolos', 'r', 'meta_analisis'),
    ('esperaba que el diez por ciento fallara y quiero contrastar si lo observado encaja con eso', 'r', 'variante_binomial'),
    ('dame la horquilla entre la que estará de verdad el porcentaje de clientes que repiten', 'r', 'variante_intervalo_proporcion'),
    ('quiero agrupar las preguntas del cuestionario en factores que midan lo mismo', 'r', 'comodin_factorial'),
    ('la máquina de envasado ¿está estable o se está saliendo de la tolerancia?', 'r', 'control_proceso'),
    ('sospecho de los importes y quiero mirar si su primer dígito sigue el patrón natural', 'r', 'benford'),
    ('de diez mil facturas cuántas tengo que revisar para auditar y qué concluyo si encuentro errores', 'r', 'muestra_auditoria'),
    ('cruza canal de venta con tipo de cliente y dime si dependen el uno del otro', 'r', 'contingencia'),
    ('cuando sube la publicidad ¿suben también las ventas en la misma medida?', 'r', 'correlacion'),
    ('explica el gasto mensual a partir de visitas, precio medio y temporada con una regresión', 'r', 'regresion'),
    ('el descuento mejora la satisfacción ¿o lo hace a través de que baja el precio final?', 'r', 'mediacion'),
    ('qué comerciales se relacionan con qué clientes y quién es el nodo más conectado', 'r', 'red_relaciones'),
    ('qué hace probable que un cliente se dé de baja según su antigüedad y sus quejas', 'r', 'variante_logistica'),
    ('explica cuántas averías al mes hay según las horas de uso de cada máquina', 'r', 'variante_poisson'),
    ('si el precio empuja las ventas igual en agosto que en febrero o depende del mes', 'r', 'variante_moderacion'),
    ('mi puntuación de riesgo ¿separa bien a los que pagarán de los que no, y dónde pongo el corte?', 'r', 'curva_roc'),
    ('con las ventas de los últimos tres años prevé los próximos meses con su margen', 'r', 'serie_temporal'),
    ('quiero reglas sencillas de sí o no que predigan si un pedido se devolverá', 'r', 'arbol_decision'),
    ('cuánto tiempo aguanta un cliente antes de cancelar contando también a los que siguen activos', 'r', 'supervivencia'),
    ('predice qué clientes comprarán usando muchos árboles que votan entre sí', 'r', 'variante_random_forest'),
    ('haz la previsión de la serie con ARIMA y revisa si los residuos quedan limpios', 'r', 'variante_arima'),
    ('el ticket medio de la tienda nueva ¿es de verdad distinto del de la antigua o es azar?', 'r', 'comparar_grupos'),
    ('compara el rendimiento teniendo en cuenta que cada empleado está dentro de una sede distinta', 'r', 'mixtos'),
    ('las preguntas de mi encuesta de satisfacción ¿miden todas lo mismo con fiabilidad?', 'r', 'mide_bien'),
    ('compara el tiempo de entrega entre cuatro almacenes a la vez y dime qué pares difieren', 'r', 'variante_anova'),
    ('comparé la nota de cada alumno consigo mismo al empezar y al acabar la formación', 'r', 'variante_pareadas'),
    ('nuestros tiempos ¿se apartan del objetivo de 48 horas que nos marcamos?', 'r', 'variante_una_muestra'),
    ('necesito probar que cambiar de proveedor no empeora nada más allá de lo que tolero', 'r', 'variante_tost'),
    ('compara los grupos descontando el efecto de la edad, que también influye', 'r', 'variante_ancova'),
    ('los grupos ¿difieren en el conjunto de medidas de calidad tomadas a la vez?', 'r', 'variante_manova'),
    ('dos inspectores puntúan lo mismo, quiero saber si concuerdan entre ellos', 'r', 'variante_icc'),
    ('el termómetro nuevo y el viejo ¿concuerdan o uno mide sistemáticamente más?', 'r', 'variante_bland_altman'),
    ('con dos diseños de la ficha de producto, cuál logra más compras por visita', 'r', 'variante_ab'),
    ('a los mismos clientes les pregunté sí o no antes y después, cambió la proporción de síes', 'r', 'variante_mcnemar'),
    ('cuántos clientes necesito en la prueba para detectar una mejora que me importa', 'r', 'variante_potencia'),
    ('quiero contrastar las dos hipótesis con el factor de Bayes', 'r', 'comodin_bayes'),
    ('agrupa a mis clientes en segmentos de comportamiento parecido sin que yo ponga los nombres', 'r', 'clustering'),
    ('en los comentarios de clientes qué palabras se repiten más', 'r', 'palabras_repetidas'),
    ('quiero ver los residuos dibujados para comprobar si el modelo ajusta bien', 'r', 'grafico_investigacion'),
    ('hazme un gráfico de barras bonito para presentar las ventas por mes', 'r', 'grafico'),
    ('escribe una frase de informe donde las cifras se rellenen solas desde los datos', 'r', 'texto_huecos'),
    ('colorea cada provincia en un mapa según cuánto vendimos allí', 'r', 'comodin_mapa'),
    ('quiero pegar mi propio código en R y ejecutarlo sobre esta tabla', 'r', 'mi_codigo_r'),
    ('cuántos pedidos hizo cada comercial este mes, solo el número de pedidos por persona', 'trabajo', 'agrupar_resumir'),
    ('el importe total facturado por cada sede, sumando todas sus facturas', 'trabajo', 'agrupar_resumir'),
    ('el precio más bajo al que se vendió cada artículo', 'trabajo', 'agrupar_resumir'),
    ('la factura más alta de cada cliente', 'trabajo', 'agrupar_resumir'),
    ('cuántos clientes diferentes compraron en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('junta en una sola celda los productos que pidió cada cliente', 'trabajo', 'agrupar_resumir'),
    ('agrupando por cliente, el artículo que aparece primero en su historial', 'trabajo', 'agrupar_resumir'),
    ('el último estado registrado de cada expediente agrupando por expediente', 'trabajo', 'agrupar_resumir'),
    ('el ticket medio por tienda, la media de importe por grupo', 'r', 'agrupar_resumir'),
    ('por cada agencia de transporte, el valor central de los días que tarda en entregar', 'r', 'agrupar_resumir'),
    ('el percentil 25 del gasto por segmento de cliente', 'r', 'agrupar_resumir'),
    ('el percentil 75 de la antigüedad por departamento', 'r', 'agrupar_resumir'),
    ('el percentil 90 del tiempo de espera por oficina', 'r', 'agrupar_resumir'),
    ('la nota media de cada curso ponderada por el número de alumnos de cada grupo', 'r', 'agrupar_resumir'),
    ('qué porcentaje es el descuento sobre el importe en cada categoría', 'r', 'agrupar_resumir'),
    ('qué parte del total de ventas se lleva cada sede en porcentaje', 'r', 'agrupar_resumir'),
    ('no quiero contar pedidos por comercial, quiero saber qué parte del total es cada forma de pago', 'r', 'frecuencias'),
    ('no quiero proporciones de cada valor, quiero contar cuántos pedidos hay por comercial', 'trabajo', 'agrupar_resumir'),
    ('no quiero escribir código en Python, quiero escribir mi código en R', 'r', 'mi_codigo_r'),
    ('quiero mi paso en Python, no en R', 'trabajo', 'mi_codigo_python'),
    ('no quiero apilar las tablas una debajo de otra, quiero cruzar canal con tipo de cliente y ver si se relacionan', 'r', 'contingencia'),
    ('no quiero cruzar categorías, quiero poner los meses uno debajo de otro en una tabla', 'trabajo', 'apilar'),
    ('no quiero una regresión que explique, solo saber si publicidad y ventas van de la mano', 'r', 'correlacion'),
    ('no me vale que vayan de la mano, quiero explicar las ventas con regresión a partir del gasto', 'r', 'regresion'),
    ('no quiero el acumulado de lo ya vendido, quiero prever los próximos meses', 'r', 'serie_temporal'),
    ('no quiero prever nada, quiero el acumulado mes a mes de lo ya ocurrido', "r", 'acumulado_media_movil'),
    ('no quiero quitar repetidos, quiero quedarme solo con las citas confirmadas', 'trabajo', 'filtrar'),
    ('no quiero filtrar por una condición, quiero quitar las fichas repetidas exactas', 'trabajo', 'quitar_duplicados'),
    ('no quiero un gráfico de diagnóstico, quiero barras para presentar a dirección', 'r', 'grafico'),
    ('no es para presentar, quiero el gráfico de diagnóstico con residuos', 'r', 'grafico_investigacion'),
    ('no quiero unir multiplicando filas, quiero traer el precio por código sin repetir líneas', 'trabajo', 'buscar_en_otra'),
    ('no me importa que se repitan filas, quiero unir facturas con clientes aunque multiplique', 'trabajo', 'unir_tablas'),
    ('no quiero agrupar por tienda, solo ordenar los pedidos por fecha', 'trabajo', 'ordenar'),
    ('no quiero solo ordenar, quiero sumar el importe por cada tienda', 'trabajo', 'agrupar_resumir'),
    ('no quiero la media por grupo, quiero el resumen completo de una sola columna', 'r', 'descriptivos'),
    ('no quiero el resumen de una columna suelta, quiero la media del ticket por cada tienda', 'r', 'agrupar_resumir'),
    ('no quiero comparar grupos que ya tengo, quiero descubrir segmentos de clientes parecidos', 'r', 'clustering'),
    ('no quiero descubrir segmentos, quiero comparar si los dos grupos que tengo difieren', 'r', 'comparar_grupos'),
    ('no quiero una fórmula libre, solo redondear los importes a dos decimales', 'trabajo', 'redondear'),
    ('no quiero comparar medias de dos grupos, quiero saber qué versión convierte más en proporción', 'r', 'variante_ab'),
    ('resta el coste al precio en cada fila para sacar el margen línea a línea', 'trabajo', 'calculadora'),
    ('eleva cada importe al cuadrado en una columna nueva', 'trabajo', 'calculadora'),
    ('pasa cada saldo a valor absoluto sin signo fila a fila', 'trabajo', 'calculadora'),
    ('divide ventas entre visitas en cada fila para el rendimiento por visita', 'trabajo', 'calculadora'),
    ('multiplica precio por cantidad en cada línea para el importe de la línea', 'trabajo', 'calculadora'),
    ('redondea cada precio a euros enteros sin decimales', 'trabajo', 'redondear'),
    ('convierte cada distancia de millas a kilómetros', 'trabajo', 'convertir_unidades'),
    ('marca cada fila como pagada si tiene fecha de cobro y pendiente si no', 'trabajo', 'columna_segun_condicion'),
    ('reparte la prima total entre vendedores según sus ventas', "r", 'repartir_total'),
    ('qué porcentaje del total se lleva cada familia de producto', 'r', 'agrupar_resumir'),
]

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: negacion en ambos sentidos, calculo R en
# llano o nombrado, preparacion en llano, frontera de
# calculo por grupo y hueco aritmetico, con vecinos que
# no deben cambiar.
FRASES_NUEVAS_27 = [
    ('no quiero cruzar turnos con salas quiero poner abril y mayo uno debajo del otro', 'trabajo', 'apilar'),
    ('quiero dejar solo las reservas pagadas nada de borrar fichas repetidas', 'trabajo', 'filtrar'),
    ('me da igual que salgan filas repetidas une albaranes con transportistas aunque se multipliquen', 'trabajo', 'unir_tablas'),
    ('nada de agrupar por almacen pon los envios ordenados por salida', 'trabajo', 'ordenar'),
    ('no busco el promedio de cada zona busco la foto completa de una unica columna de gastos', 'r', 'descriptivos'),
    ('sin inventar ninguna formula deja los precios con dos decimales redondeados', 'trabajo', 'redondear'),
    ('no quiero apilar trimestres quiero cruzar canal y tipo para ver si dependen', 'r', 'contingencia'),
    ('no quiero quedarme solo con pagadas quiero quitar fichas repetidas exactas', 'trabajo', 'quitar_duplicados'),
    ('no quiero unir multiplicando quiero traer el telefono por codigo sin repetir', 'trabajo', 'buscar_en_otra'),
    ('no quiero solo ordenar quiero sumar importe de cada almacen', 'trabajo', 'agrupar_resumir'),
    ('no quiero resumen de una columna quiero media por cada zona', 'r', 'agrupar_resumir'),
    ('quiero formula libre para combinar precio y descuento no redondear', 'trabajo', 'calculadora'),
    ('cuarenta items de encuesta muy parecidos resumelos en tres ejes principales', 'r', 'pca'),
    ('con una regresion explica el consumo segun temperatura y ocupacion', 'r', 'regresion'),
    ('que proveedores conectan con que talleres y cual es el nodo central', 'r', 'red_relaciones'),
    ('el efecto del descuento sobre ventas cambia si es temporada alta o baja', 'r', 'variante_moderacion'),
    ('midi a cada paciente consigo mismo al comenzar y al concluir el tratamiento', 'r', 'variante_pareadas'),
    ('demuestra que el nuevo proceso no es peor que el antiguo mas alla de un margen tolerable', 'r', 'variante_tost'),
    ('tres jueces valoran las mismas piezas quiero si sus puntuaciones concuerdan', 'r', 'variante_icc'),
    ('pega aqui mi script en R y ejecutalo con estos datos', 'r', 'mi_codigo_r'),
    ('comprueba que cada pedido tenga cliente y ningun descuento supere el tope marcado', 'trabajo', 'comprobar_calidad'),
    ('deja cada importe ajustado a centimos con dos decimales', 'trabajo', 'redondear'),
    ('pasa cada peso de kilos a gramos', 'trabajo', 'convertir_unidades'),
    ('pon un numero correlativo a cada registro uno dos tres', 'trabajo', 'numerar_filas'),
    ('los trimestres vienen como columnas y cada trimestre debe ser una fila', 'trabajo', 'columnas_a_filas'),
    ('por cada taller el valor del medio de los dias de espera', 'r', 'agrupar_resumir'),
    ('percentil 25 de la espera por cada oficina', 'r', 'agrupar_resumir'),
    ('suma las ventas por cada taller', 'trabajo', 'agrupar_resumir'),
    ('media de ventas por cada taller', 'r', 'agrupar_resumir'),
    ('columna con precio menos coste en cada fila', 'trabajo', 'calculadora'),
    ('marca pagada si hay cobro y pendiente si no', 'trabajo', 'columna_segun_condicion'),
    ('columna constante con campana en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('busca nombres parecidos entre las dos listas de proveedores', "r", 'buscar_parecidos'),
    ('publicidad y pedidos se mueven juntos cuando una sube la otra tambien', 'r', 'correlacion'),
    ('que version convierte mas la nueva o la antigua', 'r', 'variante_ab'),
    ('dos termometros miden lo mismo uno da sistematicamente mas que el otro', 'r', 'variante_bland_altman'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_25():
    assert len(FRASES_30) == 156
    assert len(FRASES_NUEVAS_27) == 36
    for tarea, banco, pieza in FRASES_30 + FRASES_NUEVAS_27:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion aterriza en lo afirmado sin nombrar lo
    # negado en destino, explicacion ni familia mostrada
    # y la calculadora aterriza en Trabajo:
    # condicion y valor fijo ganan siempre al hueco.
    assert resolver_intencion(
        'cuando cierra el mercado municipal los sabados') == []
    assert resolver_intencion(
        'donde venden paraguas un domingo por la tarde') == []
    assert resolver_intencion('zxcv asdf qwer tyui') == []
    destino = resolver_intencion(
        "no quiero cruzar categorias, quiero poner los "
        "meses uno debajo de otro en una tabla")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "apilar")
    assert "cruz" not in destino["titulo"].lower()
    assert "contingencia" not in destino["familia"].lower()
    destino = resolver_intencion(
        "no quiero quitar repetidos, quiero quedarme solo "
        "con las citas confirmadas")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "filtrar")
    assert "repetid" not in destino["titulo"].lower()
    assert "duplicad" not in destino["porque"].lower()
    destino = resolver_intencion(
        "no quiero la media por grupo, quiero el resumen "
        "completo de una sola columna")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "descriptivos")
    assert "por grupo" not in destino["titulo"].lower()
    assert "agrup" not in destino["familia"].lower()
    destino = resolver_intencion(
        "no quiero una formula libre, solo redondear los "
        "importes a dos decimales")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "redondear")
    assert "formula" not in destino["titulo"].lower()
    assert "calculadora" not in destino["porque"].lower()
    destino = resolver_intencion(
        "columna con precio menos coste en cada fila")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # La interfaz no pinta parentesis de familia vacia y
    # vaciar el buscador R con un chip deja las preguntas
    # que encajan vacias en el DOM, como tecleo y Escape.

# Frases en llano (156 consultas en
# llano, ): sin destino en llano,
# destino equivocado, negaciones y explicacion con rastro
# interno. Banco de hoy: las de banco final en R aterrizan en
# Trabajo con destino final R.
FRASES_31 = [
    ('dejar solo los albaranes de la nave norte que aún no están firmados', 'trabajo', 'filtrar'),
    ('la misma remesa de la cooperativa aparece dos veces y debe quedar una', 'trabajo', 'quitar_duplicados'),
    ('borrar los renglones totalmente en blanco del listado de socios', 'trabajo', 'quitar_filas_vacias'),
    ('descartar pedidos donde alguna casilla marcada viene sin rellenar', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los importes del banco vienen como texto y necesito tratarlos como cantidades', 'trabajo', 'cambiar_tipo'),
    ('los nombres de proveedores traen huecos de más al principio y entre palabras', 'trabajo', 'recortar_espacios'),
    ('donde pone pendiente de revisar debe poner en revisión en todas las notas', 'trabajo', 'buscar_reemplazar'),
    ('corregir a mano esa celda concreta del teléfono de la clienta que veo en pantalla', 'trabajo', 'modificar_unico_valor'),
    ('completar los huecos del almacén repitiendo el último valor conocido', 'trabajo', 'rellenar_vacios'),
    ('poner en mayúsculas los apellidos del censo de socios', 'trabajo', 'mayusculas'),
    ('quitar las tildes de los apellidos para cruzarlos con el padrón', 'trabajo', 'quitar_acentos'),
    ('apartar las filas cuyos valores no encajan con el tipo que deberían tener', 'trabajo', 'quitar_filas_con_errores'),
    ('enseñarme las filas apartadas y el motivo de cada fallo', 'trabajo', 'ver_filas_con_errores'),
    ('revisar que cada código postal tenga el formato que toca', 'trabajo', 'comprobar_datos'),
    ('vigilar que ningún pedido supere el tope que fijé y que no falte el cliente', 'trabajo', 'comprobar_calidad'),
    ('completar cada pedido con los datos de su cliente aunque un cliente salga repetido', 'trabajo', 'unir_tablas'),
    ('traer el correo de cada socio desde la otra lista sin que se repitan filas', 'trabajo', 'buscar_en_otra'),
    ('emparejar nombres de empresas escritos parecido entre las dos listas con el porcentaje de parecido', "r", 'buscar_parecidos'),
    ('para cada factura, el precio que estaba vigente el día en que se emitió', 'trabajo', 'valor_vigente_fecha'),
    ('qué clientes de la lista vieja no aparecen en la nueva', 'trabajo', 'filas_sin_pareja'),
    ('crear todas las combinaciones de sede y turno que deberían existir', 'trabajo', 'generar_esperadas'),
    ('apilar el parte de marzo sobre el de abril dejando un único listado', 'trabajo', 'apilar'),
    ('volcar las filas del parte diario en la plantilla del mes colocando cada dato en su columna', 'trabajo', 'mapear'),
    ('marcar cada día como laborable o festivo según el calendario de la empresa', 'trabajo', 'aplicar_calendario'),
    ('crear una columna con el margen multiplicando unidades por diferencia de precio', 'trabajo', 'calculadora'),
    ('etiquetar cada envío como urgente si pesa más de veinte kilos y normal si no', 'trabajo', 'columna_segun_condicion'),
    ('añadir una columna que ponga campaña de primavera en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('unir en un solo campo cómo se llama cada socia con sus apellidos', 'trabajo', 'unir_columnas'),
    ('partir la dirección completa en calle y número separados por la coma', 'trabajo', 'dividir_columna'),
    ('quedarme con los cuatro primeros caracteres de la referencia', 'trabajo', 'parte_texto'),
    ('sacar el mes de cada fecha de alta en una columna nueva', 'trabajo', 'sacar_parte_fecha'),
    ('contar cuántos días pasan entre la fecha de pedido y la de entrega', "r", 'calcular_fechas'),
    ('cambiar el estado de los expedientes buscándolos por su número de expediente', 'trabajo', 'modificar_valor'),
    ('ajustar cada importe a céntimos exactos sin decimales de más', 'trabajo', 'redondear'),
    ('asignar 1, 2, 3 a los asientos en el orden en que están', 'trabajo', 'numerar_filas'),
    ('pasar los kilos de la cosecha a toneladas', 'trabajo', 'convertir_unidades'),
    ('quedarme solo con cliente, fecha e importe y cambiarles el nombre', 'trabajo', 'seleccionar_renombrar'),
    ('quitar la columna de observaciones internas que no debe salir', 'trabajo', 'eliminar_columna'),
    ('ordenar los pedidos de la fecha más reciente a la más antigua', 'trabajo', 'ordenar'),
    ('pasar las doce columnas mensuales a filas, una fila por cada mes y tienda', 'trabajo', 'columnas_a_filas'),
    ('convertir cada categoría de gasto en su propia columna sumando por departamento', 'trabajo', 'filas_a_columnas'),
    ('quedarme con las primeras cincuenta filas tal como vienen', 'trabajo', 'tomar_muestra'),
    ('hacer una copia de la tabla para probar otra rama sin tocar la original', 'trabajo', 'duplicar_tabla'),
    ('cuánto se vendió en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('reconstruir cómo fue cambiando el precio de cada producto foto a foto', "r", 'historico_cambios'),
    ('detectar reservas de la misma sala que se pisan en horario', "r", 'detectar_solapes'),
    ('repartir los gastos comunes entre departamentos según su tamaño', "r", 'repartir_total'),
    ('ver el acumulado de ventas y la media de las últimas semanas fila a fila', "r", 'acumulado_media_movil'),
    ('quedarme con el último pedido de cada cliente', 'trabajo', 'ultima_fila_grupo'),
    ('comparar lo que debería haber en caja con lo contado y si cuadra dentro de mi tolerancia', "r", 'comparar_cantidades'),
    ('cuántos días quedan para que caduque cada lote y cuáles están en riesgo', "r", 'vencimientos_caducidades'),
    ('calcular el consumo de agua entre una lectura del contador y la siguiente', "r", 'consumo_entre_lecturas'),
    ('repetir los mismos pasos para cada comunidad de vecinos por separado', 'trabajo', 'repetir_por_cada'),
    ('generar el calendario del año con nuestros festivos', 'trabajo', 'crear_calendario'),
    ('calcular lo que cuesta cada plato sumando ingredientes y subrecetas', "r", 'coste_receta_producto'),
    ('calcular qué hay que fabricar y comprar descontando lo que ya hay en almacén', "r", 'necesidades_fabricar_comprar'),
    ('sacar niveles y totales de cada rama del organigrama de categorías', "r", 'organigrama_categorias'),
    ('programar yo el paso en Python que deja la tabla a mi manera', 'trabajo', 'mi_codigo_python'),
    ('elegir qué tabla de las que preparé quiero analizar', 'r', 'elegir_tabla'),
    ('la mediana del ticket por canal de venta', 'r', 'agrupar_resumir'),
    ('resumir una columna de importes: media, dispersión y valores raros', 'r', 'descriptivos'),
    ('veces que aparece cada estado del envío y su peso en el conjunto', 'r', 'frecuencias'),
    ('condensar las cuarenta preguntas del sondeo en dos o tres ejes', 'r', 'pca'),
    ('fundir lo que hallaron cinco ensayos en un único resultado conjunto', 'r', 'meta_analisis'),
    ('si la proporción de aprobados encaja con la que esperaba', 'r', 'variante_binomial'),
    ('el intervalo creíble de la parte de socias que renueva cada año', 'r', 'variante_intervalo_proporcion'),
    ('resumir las preguntas de la encuesta en factores que van juntos', 'r', 'comodin_factorial'),
    ('saber si el proceso de llenado está estable y cabe en la tolerancia', 'r', 'control_proceso'),
    ('mirar si los importes empiezan por el dígito que tocaría por azar natural', 'r', 'benford'),
    ('cuántas facturas debo revisar en la auditoría y qué concluir de los errores', 'r', 'muestra_auditoria'),
    ('cruzar turno y tipo de incidencia para ver si dependen', 'r', 'contingencia'),
    ('si cuando sube la publicidad también suben las ventas y cuánto se mueven juntas', 'r', 'correlacion'),
    ('explicar las ventas con el precio, la publicidad y la temporada', 'r', 'regresion'),
    ('si el efecto de la formación en ventas pasa a través de la confianza del equipo', 'r', 'mediacion'),
    ('quién se relaciona con quién en la red de colaboradores y cuánto', 'r', 'red_relaciones'),
    ('qué hace probable que un cliente renueve o no según sus datos', 'r', 'variante_logistica'),
    ('explicar cuántas averías hay al mes según la antigüedad de las máquinas', 'r', 'variante_poisson'),
    ('si la relación entre precio y ventas cambia según el tipo de tienda', 'r', 'variante_moderacion'),
    ('qué tan bien separa mi puntuación a quien pagará de quien no y con qué corte', 'r', 'curva_roc'),
    ('anticipar cuánto venderemos el trimestre que viene y con qué horquilla', 'r', 'serie_temporal'),
    ('predecir con reglas de sí o no si un pedido se retrasará', 'r', 'arbol_decision'),
    ('cuánto dura un cliente hasta darse de baja contando a los que siguen', 'r', 'supervivencia'),
    ('predecir la baja con muchos árboles votando', 'r', 'variante_random_forest'),
    ('pronóstico ARIMA de pedidos semanales con su banda', 'r', 'variante_arima'),
    ('si la tienda del norte y la del sur difieren de verdad en ticket medio', 'r', 'comparar_grupos'),
    ('contrastar terapias sin olvidar el centro donde se atiende a cada persona', 'r', 'mixtos'),
    ('si los ítems del cuestionario de clima apuntan a una misma cosa', 'r', 'mide_bien'),
    ('si algún grupo de los cuatro turnos difiere de los demás', 'r', 'variante_anova'),
    ('nota de cada estudiante al empezar y al terminar: cuánto subió', 'r', 'variante_pareadas'),
    ('si mis tiempos de entrega se apartan del objetivo que fijé', 'r', 'variante_una_muestra'),
    ('si ambos suministradores rinden igual en la práctica dentro de lo que tolero', 'r', 'variante_tost'),
    ('contrastar cohortes descontando el efecto de la edad', 'r', 'variante_ancova'),
    ('si los grupos difieren en el conjunto de medidas a la vez', 'r', 'variante_manova'),
    ('si los jueces que puntúan concuerdan entre sí', 'r', 'variante_icc'),
    ('si los dos métodos de medir la tensión concuerdan', 'r', 'variante_bland_altman'),
    ('cuál de las dos portadas logra más altas, la primera o la segunda', 'r', 'variante_ab'),
    ('si cambió la proporción de sí en los mismos clientes antes y después', 'r', 'variante_mcnemar'),
    ('tamaño de muestra para notar una subida que merezca la pena', 'r', 'variante_potencia'),
    ('contrastar la evidencia con factor de Bayes', 'r', 'comodin_bayes'),
    ('segmentar clientes parecidos en grupos sin ponerles nombre', 'r', 'clustering'),
    ('qué palabras se repiten en las reseñas de los clientes', 'r', 'palabras_repetidas'),
    ('dibujo para diagnosticar: residuos, histograma y caja por grupo', 'r', 'grafico_investigacion'),
    ('barras mensuales de facturación listas para enseñar a dirección', 'r', 'grafico'),
    ('redactar el párrafo del informe con huecos que toman mis cifras', 'r', 'texto_huecos'),
    ('colorear el mapa provincial según lo vendido en cada sitio', 'r', 'comodin_mapa'),
    ('programar yo el análisis en R desde cero', 'r', 'mi_codigo_r'),
    ('cuántos pedidos hizo cada comercial este trimestre', 'trabajo', 'agrupar_resumir'),
    ('el importe total facturado por cada delegación', 'trabajo', 'agrupar_resumir'),
    ('el precio más bajo cobrado en cada familia de producto', 'trabajo', 'agrupar_resumir'),
    ('la mayor compra de cada cliente en el año', 'trabajo', 'agrupar_resumir'),
    ('a cuántos clientes distintos vendió cada tienda', 'trabajo', 'agrupar_resumir'),
    ('juntar en una celda los nombres de los productos de cada pedido', 'trabajo', 'agrupar_resumir'),
    ('con qué estado nació cada expediente al abrirse', 'trabajo', 'agrupar_resumir'),
    ('el último comentario registrado de cada incidencia', 'trabajo', 'agrupar_resumir'),
    ('el ticket medio por segmento de cliente', 'r', 'agrupar_resumir'),
    ('el valor central de los salarios en cada departamento', 'r', 'agrupar_resumir'),
    ('el percentil 25 del tiempo de espera por oficina', 'r', 'agrupar_resumir'),
    ('por debajo de qué importe queda el 75 por ciento de pedidos de cada canal', 'r', 'agrupar_resumir'),
    ('el percentil 90 de gasto por tipo de hogar', 'r', 'agrupar_resumir'),
    ('la nota media de cada clase ponderada por el número de alumnos', 'r', 'agrupar_resumir'),
    ('qué porcentaje del presupuesto gastó cada área', 'r', 'agrupar_resumir'),
    ('qué parte del total de ventas aporta cada región en porcentaje', 'r', 'agrupar_resumir'),
    ('no quiero cruzar las dos listas por una clave, quiero poner una debajo de otra', 'trabajo', 'apilar'),
    ('quiero quedarme solo con los pedidos pagados, no quitar repetidos', 'trabajo', 'filtrar'),
    ('no quiero quitar repetidos, quiero ordenar por fecha de entrega', 'trabajo', 'ordenar'),
    ('quiero juntar nombre y apellidos en una columna, no partir ninguna columna', 'trabajo', 'unir_columnas'),
    ('no quiero partir la dirección, quiero sacar el mes de la fecha de alta', 'trabajo', 'sacar_parte_fecha'),
    ('quiero el total vendido por tienda, no el ticket medio por tienda', 'trabajo', 'agrupar_resumir'),
    ('no quiero la media por canal, quiero cuántos pedidos hubo por canal', 'trabajo', 'agrupar_resumir'),
    ('quiero ordenar los clientes por apellido, no agruparlos', 'trabajo', 'ordenar'),
    ('no quiero agrupar por sede, quiero filtrar solo la sede norte', 'trabajo', 'filtrar'),
    ('quiero traer el correo desde la otra lista sin multiplicar filas, no cruzar multiplicando', 'trabajo', 'buscar_en_otra'),
    ('no quiero redondear importes, quiero pasar kilos a toneladas', 'trabajo', 'convertir_unidades'),
    ('quiero numerar las filas en orden, no crear una columna con fórmula', 'trabajo', 'numerar_filas'),
    ('no quiero el total por tienda, quiero la mediana por tienda', 'r', 'agrupar_resumir'),
    ('quiero la media ponderada por grupo, no la suma por grupo', 'r', 'agrupar_resumir'),
    ('no quiero resumir una sola columna, quiero la media de cada grupo', 'r', 'agrupar_resumir'),
    ('quiero resumir la columna de importes entera, no agrupar por canal', 'r', 'descriptivos'),
    ('no quiero un gráfico para presentar, quiero prever las ventas del trimestre', 'r', 'serie_temporal'),
    ('quiero un gráfico de barras para la reunión, no una previsión', 'r', 'grafico'),
    ('no quiero comparar dos grupos, quiero ver si dos cantidades se mueven juntas', 'r', 'correlacion'),
    ('quiero explicar las ventas con otras columnas, no solo ver si se mueven juntas', 'r', 'regresion'),
    ('no quiero segmentar clientes, quiero contar qué palabras se repiten en reseñas', 'r', 'palabras_repetidas'),
    ('quiero segmentar clientes parecidos, no contar palabras', 'r', 'clustering'),
    ('no quiero mi código en Python, quiero escribir mi código en R', 'r', 'mi_codigo_r'),
    ('quiero saber si los jueces concuerdan, no si la escala mide bien', 'r', 'variante_icc'),
    ('crear una columna que multiplique precio por cantidad en cada fila', 'trabajo', 'calculadora'),
    ('una columna nueva con el importe menos el descuento de cada línea', 'trabajo', 'calculadora'),
    ('calcular en cada fila el beneficio como ingresos menos gastos con una fórmula mía', 'trabajo', 'calculadora'),
    ('columna con el valor absoluto de la diferencia usando abs', 'trabajo', 'calculadora'),
    ('aplicar mi expresión con paréntesis a cada pedido para sacar el neto', 'trabajo', 'calculadora'),
    ('el rendimiento por unidad: ventas entre horas trabajadas', 'trabajo', 'calculadora'),
    ('ratio de conversión por campaña dividiendo altas entre visitas', 'trabajo', 'calculadora'),
    ('coste por kilómetro de cada ruta como gasto entre kilómetros', 'trabajo', 'calculadora'),
    ('porcentaje de margen de cada producto sobre su precio', 'trabajo', 'calculadora'),
    ('ingreso por empleado en cada tienda dividiendo ventas entre plantilla', 'trabajo', 'calculadora'),
]
# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: mismos conceptos con otras palabras,
# negaciones en ambos sentidos y vecinos que no deben
# cambiar.
FRASES_NUEVAS_28 = [
    ('pega en cada factura la ficha completa del cliente aunque ese cliente salga repetido', 'trabajo', 'unir_tablas'),
    ('completa cada envio con la ficha de su repartidor aunque un repartidor salga muchas veces', 'trabajo', 'unir_tablas'),
    ('compara los tratamientos sin perder de vista el hospital de cada paciente', 'r', 'mixtos'),
    ('las preguntas del sondeo de clima apuntan todas a lo mismo o cada una mide otra cosa', 'r', 'mide_bien'),
    ('los items de la encuesta de satisfaccion van en la misma direccion o no concuerdan entre si', 'r', 'mide_bien'),
    ('ambos proveedores rinden lo mismo en la practica dentro del margen que acepto', 'r', 'variante_tost'),
    ('el nuevo envase funciona igual que el anterior dentro de lo que tolero', 'r', 'variante_tost'),
    ('con que prioridad entro cada aviso al registrarse', 'trabajo', 'agrupar_resumir'),
    ('el estado con el que arranco cada expediente al crearse', 'trabajo', 'agrupar_resumir'),
    ('tres de cada cuatro pedidos de cada canal quedan por debajo de que importe', 'r', 'agrupar_resumir'),
    ('que gasto deja por debajo al setenta y cinco por ciento de los hogares de cada barrio', 'r', 'agrupar_resumir'),
    ('que porcentaje de margen deja cada articulo sobre su precio de venta', 'trabajo', 'calculadora'),
    ('margen en porcentaje de cada plato respecto a su precio', 'trabajo', 'calculadora'),
    ('tira las fichas donde algun campo obligatorio viene en blanco', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta los registros con alguna casilla sin dato', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('completa las celdas sin dato copiando el valor de arriba', 'trabajo', 'rellenar_vacios'),
    ('pon 1 2 3 a las butacas en el orden en que estan', 'trabajo', 'numerar_filas'),
    ('asigna numeros seguidos a los asientos tal como vienen', 'trabajo', 'numerar_filas'),
    ('entre que valores estara de verdad la parte de socios que renueva', 'r', 'variante_intervalo_proporcion'),
    ('la horquilla creible de la proporcion de clientes que repiten', 'r', 'variante_intervalo_proporcion'),
    ('cual de los dos carteles consigue mas inscripciones el primero o el segundo', 'r', 'variante_ab'),
    ('de las dos versiones de la ficha cual logra mas compras', 'r', 'variante_ab'),
    ('gasto medio por segmento de comprador', 'r', 'agrupar_resumir'),
    ('importe promedio segun el segmento de cliente', 'r', 'agrupar_resumir'),
    ('descubre segmentos de compradores parecidos sin nombres', 'r', 'clustering'),
    ('nada de borrar duplicados pon las facturas ordenadas por fecha', 'trabajo', 'ordenar'),
    ('quiero ordenar los pedidos por importe no quitar repetidos', 'trabajo', 'ordenar'),
    ('quiero la suma vendida por delegacion no el importe medio por delegacion', 'trabajo', 'agrupar_resumir'),
    ('no quiero la suma por delegacion quiero el importe medio por delegacion', 'r', 'agrupar_resumir'),
    ('quiero el resumen de la columna de gastos entera no agrupar por area', 'r', 'descriptivos'),
    ('no quiero resumir una columna quiero la media por cada area', 'r', 'agrupar_resumir'),
    ('explica las ventas a partir del precio y la publicidad no me basta que se muevan juntas', 'r', 'regresion'),
    ('no quiero explicar las ventas con otras columnas solo ver si se mueven juntas', 'r', 'correlacion'),
    ('no quiero el total por canal quiero la mediana por canal', 'r', 'agrupar_resumir'),
    ('quiero el total por canal no la mediana por canal', 'trabajo', 'agrupar_resumir'),
    ('que cinco tiendas venden mas', "r", "ranking_top_n"),
    ('el porcentaje de aprobados coincide con el previsto o se aparta', 'r', 'variante_binomial'),
    ('el tensiometro nuevo y el viejo dan lo mismo o uno marca sistematicamente mas', 'r', 'variante_bland_altman'),
    ('junta los items del cuestionario en factores comunes', 'r', 'comodin_factorial'),
    ('etiqueta pesado si supera los treinta kilos y ligero si no', 'trabajo', 'columna_segun_condicion'),
    ('columna que ponga siempre oferta de verano en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('porcentaje de ventas de cada region sobre el total', 'r', 'agrupar_resumir'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_26():
    assert len(FRASES_31) == 156
    assert len(FRASES_NUEVAS_28) == 42
    for tarea, banco, pieza in FRASES_31 + FRASES_NUEVAS_28:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion aterriza en lo afirmado sin nombrar lo
    # negado en destino, explicacion ni familia mostrada
    # y la calculadora aterriza en Trabajo:
    # condicion y valor fijo ganan siempre al hueco.
    assert resolver_intencion(
        'a que hora sale el tren a cadiz manana') == []
    assert resolver_intencion(
        'donde queda la oficina de correos mas cercana') == []
    assert resolver_intencion('plok mjnh bgvf') == []
    destino = resolver_intencion(
        "no quiero quitar repetidos, quiero ordenar por "
        "fecha de entrega")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "ordenar")
    assert "repetid" not in destino["titulo"].lower()
    assert "duplicad" not in destino["porque"].lower()
    destino = resolver_intencion(
        "quiero el total vendido por tienda, no el "
        "ticket medio por tienda")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "agrupar_resumir")
    assert "media" not in destino["porque"].lower()
    assert "medio" not in destino["titulo"].lower()
    destino = resolver_intencion(
        "no quiero el total por tienda, quiero la "
        "mediana por tienda")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "agrupar_resumir")
    assert "total" not in destino["porque"].lower()
    destino = resolver_intencion(
        "quiero resumir la columna de importes entera, "
        "no agrupar por canal")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "descriptivos")
    assert "agrup" not in destino["familia"].lower()
    destino = resolver_intencion(
        "quiero explicar las ventas con otras columnas, "
        "no solo ver si se mueven juntas")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "regresion")
    assert "juntas" not in destino["titulo"].lower()
    destino = resolver_intencion(
        "porcentaje de margen de cada producto sobre "
        "su precio")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # La explicacion visible no lleva rastro interno:
    # ni grupos, ni tabla interna, ni notas internas.
    for tarea in (
            "emparejar nombres de empresas escritos parecido "
            "entre las dos listas con el porcentaje de parecido",
            "porcentaje de margen de cada producto sobre "
            "su precio",
            "los 10 productos mas vendidos",
            "enviar el informe al dashboard"):
        destino = resolver_intencion(tarea)
        assert destino, tarea
        porque = destino[0]["porque"].lower()
        assert "hueco" not in porque, tarea
    # La interfaz no pinta parentesis de familia vacia, la
    # sugerida y la pregunta guiada no nombran lo negado y
    # vaciar el buscador R con un chip deja las preguntas
    # que encajan vacias en el DOM, como tecleo y Escape.


# El oficio manda sobre la palabra suelta.
# Variantes redactadas distinto de las frases que destapo
# cada fallo, con sus vecinos: sustituir una palabra por
# otra es buscar y reemplazar aunque se diga palabra,
# pegar un listado a continuacion de otro es apilar y no
# unir por clave, la primera cifra con su reparto
# esperado o su manipulacion es Benford, la media
# ponderada por grupo es agrupar con calculo de R segun
# la frontera y no contar valores, y rellenar los huecos
# afirmado no lo arrastra la negacion de quitar las
# filas a limpiar espacios.
FRASES_32 = [
    ("sustituir en los nombres de calle el término plaza "
     "por su forma abreviada",
     "trabajo", "buscar_reemplazar"),
    ("cambia la palabra señor por su abreviatura en "
     "todas las cartas", "trabajo", "buscar_reemplazar"),
    ("en las direcciones, cambiar la expresión calle "
     "mayor por calle menor",
     "trabajo", "buscar_reemplazar"),
    ("cambiar en los textos la palabra don por su forma "
     "corta", "trabajo", "buscar_reemplazar"),
    ("pasar la palabra señor a su abreviatura en el "
     "listado de socios", "trabajo", "buscar_reemplazar"),
    ("contar qué palabras se repiten más en las reseñas "
     "de los clientes", "r", "palabras_repetidas"),
    ("los importes vienen como texto y hay que pasarlos "
     "a número", "trabajo", "cambiar_tipo"),
    ("cambiar el nombre de la columna importe por total "
     "cobrado", "trabajo", "seleccionar_renombrar"),
    ("añadir el listado de pedidos de febrero detrás del "
     "de enero en una sola tabla", "trabajo", "apilar"),
    ("pegar las filas del fichero de la tienda norte a "
     "continuación de las de la sur", "trabajo", "apilar"),
    ("anexar la hoja de gastos de junio al final de la "
     "de mayo formando un único listado",
     "trabajo", "apilar"),
    ("sumar el parte de incidencias de esta semana a "
     "continuación del de la pasada", "trabajo", "apilar"),
    ("añadir las filas nuevas al final de la tabla de "
     "clientes", "trabajo", "apilar"),
    ("juntar el listado de enero con el de febrero uno "
     "detrás de otro", "trabajo", "apilar"),
    ("pegar a cada pedido los datos de su cliente "
     "uniendo por su código", "trabajo", "unir_tablas"),
    ("completar cada factura con el nombre del cliente "
     "por su código aunque se repita",
     "trabajo", "unir_tablas"),
    ("apilar las exportaciones de cada centro una debajo "
     "de otra", "trabajo", "apilar"),
    ("mirar si el primer dígito de los importes se "
     "distribuye como sería natural o está trucado",
     "r", "benford"),
    ("comprobar si las cifras de las facturas parecen "
     "inventadas fijándome en la primera cifra",
     "r", "benford"),
    ("detectar importes maquillados mirando cómo se "
     "reparte el primer número", "r", "benford"),
    ("si el primer número de cada importe se reparte "
     "como toca o hay manipulación", "r", "benford"),
    ("revisar si la cifra inicial de cada recibo aparece "
     "con la frecuencia esperada", "r", "benford"),
    ("ver si la primera cifra de los tickets sigue el "
     "reparto natural sin trucos", "r", "benford"),
    ("quedarme con los dos primeros caracteres del "
     "código de producto", "trabajo", "parte_texto"),
    ("repartir el gasto común entre los vecinos según el "
     "peso de cada vivienda", "r", "repartir_total"),
    ("el primer valor registrado de cada máquina en el "
     "parte", "trabajo", "agrupar_resumir"),
    ("el promedio ponderado de la nota por cada grupo "
     "según los créditos de cada asignatura",
     "r", "agrupar_resumir"),
    ("media de ventas por cada tienda pesando según los "
     "días abiertos de cada una", "r", "agrupar_resumir"),
    ("la media ponderada de la nota por cada clase según "
     "el peso de cada prueba", "r", "agrupar_resumir"),
    ("media ponderada de ingresos por cada categoría "
     "según el peso de cada mes", "r", "agrupar_resumir"),
    ("qué peso tiene cada categoría de gasto dentro del "
     "conjunto", "r", "frecuencias"),
    ("contar cuántas veces sale cada respuesta y qué "
     "proporción del total es", "r", "frecuencias"),
    ("sumar lo vendido por cada tienda del barrio",
     "trabajo", "agrupar_resumir"),
    ("la media de kilos vendidos por cada puesto del "
     "mercado", "r", "agrupar_resumir"),
    ("cuántos pedidos ha hecho cada comercial este "
     "trimestre", "trabajo", "agrupar_resumir"),
    ("no borrar las filas con casillas vacías, "
     "completarlas con el valor de arriba",
     "trabajo", "rellenar_vacios"),
    ("completar los huecos con el último valor conocido, "
     "no eliminar las filas incompletas",
     "trabajo", "rellenar_vacios"),
    ("rellenar las celdas vacías copiando el dato "
     "anterior sin quitar ninguna fila",
     "trabajo", "rellenar_vacios"),
    ("quitar los espacios de más al principio y al final "
     "de los nombres", "trabajo", "recortar_espacios"),
    ("limpiar los huecos sobrantes entre palabras en las "
     "direcciones", "trabajo", "recortar_espacios"),
    ("descartar las fichas a las que les falte el "
     "teléfono", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("completar las casillas sin rellenar con el valor de "
     "la fila anterior", "trabajo", "rellenar_vacios"),
    ("escribir un texto con huecos que se rellenan con "
     "mis cifras", "r", "texto_huecos"),
    ("no quiero contar palabras repetidas, quiero cambiar "
     "la palabra plaza por su abreviatura",
     "trabajo", "buscar_reemplazar"),
    ("quiero cambiar la palabra plaza por su abreviatura, "
     "no contar palabras repetidas",
     "trabajo", "buscar_reemplazar"),
    ("no quiero unir las tablas por código, quiero pegar "
     "el listado de febrero a continuación del de enero",
     "trabajo", "apilar"),
    ("quiero pegar el listado de febrero a continuación "
     "del de enero, no unir las tablas por código",
     "trabajo", "apilar"),
    ("no quiero la media simple por aula, quiero la media "
     "ponderada por cada aula según el peso de cada "
     "prueba", "r", "agrupar_resumir"),
    ("quiero la media ponderada por cada aula según el "
     "peso de cada prueba, no contar cuántas veces sale "
     "cada nota", "r", "agrupar_resumir"),
    ("no quiero rellenar los huecos, quiero quitar las "
     "filas con huecos",
     "trabajo", "quitar_filas_con_celdas_vacias"),
    ("quiero quitar las filas con huecos, no rellenar los "
     "huecos con el valor anterior",
     "trabajo", "quitar_filas_con_celdas_vacias"),
    ("no quiero limpiar los espacios sobrantes, quiero "
     "rellenar los huecos con el valor de arriba",
     "trabajo", "rellenar_vacios"),
    ("quiero rellenar los huecos con el valor de arriba, "
     "no limpiar los espacios sobrantes",
     "trabajo", "rellenar_vacios"),
]


def test_frases_aterriza_por_oficio():
    assert len(FRASES_32) == 53
    for tarea, banco, pieza in FRASES_32:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino mostrado:
    destino = resolver_intencion(
        "no quiero quitar las filas con huecos, quiero "
        "completar los huecos con el dato de arriba")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "rellenar_vacios")
    assert "espacio" not in destino["titulo"].lower()
    assert "espacio" not in destino["porque"].lower()
    destino = resolver_intencion(
        "quiero completar los huecos con el dato de "
        "arriba, no quitar las filas con huecos")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "rellenar_vacios")
    assert "espacio" not in destino["titulo"].lower()


# El oficio manda sobre la palabra suelta
# y lo negado no enciende su pieza. Variantes redactadas
# Distinto con otras palabras, con sus
# vecinos: convertir una medida de una unidad a otra no
# es conversion A/B, la direccion del giro columnas/filas
# contada manda sobre su contrario, el mapa de relaciones
# entre variables es red y no mapa por zona, la
# diferencia entre grupos ajustando por una covariable es
# ANCOVA, la prueba A/B con resultado y el si/no de las
# mismas personas que cambia tienen destino en llano,
# juntar los textos de cada grupo en un solo texto es
# agrupar, colocar por fecha con borrar repetidas negado
# es ordenar, agrupar sumando con el resumen de columna
# entera negado es agrupar, y la columna calculada por
# fila o el porcentaje aplicado a cada fila con formula
# es la calculadora de Trabajo.
FRASES_33 = [
    ("pasa la longitud de cada rollo de m a cm",
     "trabajo", "convertir_unidades"),
    ("expresa el volumen de cada bidón en ml en lugar "
     "de litros", "trabajo", "convertir_unidades"),
    ("convierte la duración de cada trayecto de h a min",
     "trabajo", "convertir_unidades"),
    ("pasar el peso de los sacos de t a kg",
     "trabajo", "convertir_unidades"),
    ("las distancias vienen en km y las necesito en m",
     "trabajo", "convertir_unidades"),
    ("qué versión de la página convierte más visitas "
     "en clientes", "r", "variante_ab"),
    ("los importes vienen como texto y deben pasar "
     "a número", "trabajo", "cambiar_tipo"),
    ("cada trimestre viene en su propia columna y "
     "quiero una fila por trimestre",
     "trabajo", "columnas_a_filas"),
    ("despliega las columnas de cada año en filas, "
     "una por año", "trabajo", "columnas_a_filas"),
    ("los años vienen como columnas y hay que "
     "pasarlos a filas", "trabajo", "columnas_a_filas"),
    ("una columna por mes, quiero bajarla a una fila "
     "por mes", "trabajo", "columnas_a_filas"),
    ("pasa los valores de la columna de tallas a "
     "columnas nuevas contando por tienda",
     "trabajo", "filas_a_columnas"),
    ("pasar las filas de meses a columnas, una por mes",
     "trabajo", "filas_a_columnas"),
    ("red de cómo se conectan entre sí los factores "
     "de la encuesta", "r", "red_relaciones"),
    ("diagrama de las relaciones entre todas las "
     "columnas del cuestionario", "r", "red_relaciones"),
    ("esquema de cómo se enlazan todas las variables "
     "entre sí", "r", "red_relaciones"),
    ("cómo se relacionan entre sí todos los "
     "indicadores del panel", "r", "red_relaciones"),
    ("mapa coloreado por municipio con las ventas "
     "de cada zona", "r", "comodin_mapa"),
    ("relación entre el gasto en publicidad y las "
     "ventas: suben a la par", "r", "correlacion"),
    ("comparar el rendimiento de los dos métodos "
     "descontando la edad de cada alumno",
     "r", "variante_ancova"),
    ("diferencia entre tratamientos corrigiendo por "
     "el nivel inicial de cada paciente",
     "r", "variante_ancova"),
    ("comparar las tiendas teniendo en cuenta la "
     "antigüedad de cada una", "r", "variante_ancova"),
    ("a igualdad de edad, diferencia entre los dos "
     "grupos", "r", "variante_ancova"),
    ("si los dos turnos difieren en piezas por hora",
     "r", "comparar_grupos"),
    ("comparar métodos teniendo en cuenta que los "
     "alumnos están dentro de aulas", "r", "mixtos"),
    ("el efecto del precio sobre las ventas depende "
     "de la época del año", "r", "variante_moderacion"),
    ("explicar el precio con los metros y la "
     "antigüedad", "r", "regresion"),
    ("experimento con dos diseños de anuncio: cuál "
     "consigue más clics", "r", "variante_ab"),
    ("versión a frente a versión b de la página, "
     "cuál trae más altas", "r", "variante_ab"),
    ("test a/b del correo: qué versión logra más "
     "aperturas", "r", "variante_ab"),
    ("dos variantes de la portada, cuál consigue "
     "más registros", "r", "variante_ab"),
    ("en los mismos pacientes, cuántos pasaron de "
     "no a sí tras el tratamiento",
     "r", "variante_mcnemar"),
    ("los mismos clientes antes y después: cuántos "
     "pasaron de sí a no", "r", "variante_mcnemar"),
    ("en las mismas alumnas, si el aprobado pasó "
     "a suspenso", "r", "variante_mcnemar"),
    ("medición repetida del peso en las mismas "
     "personas tras la dieta", "r", "variante_pareadas"),
    ("concatenar las referencias de cada pedido en "
     "una sola cadena separada por comas",
     "trabajo", "agrupar_resumir"),
    ("juntar los nombres de los productos de cada "
     "cesta en un solo texto",
     "trabajo", "agrupar_resumir"),
    ("unir las etiquetas de cada producto en un solo "
     "texto por familia", "trabajo", "agrupar_resumir"),
    ("pegar los ingredientes de cada receta en una "
     "cadena por receta", "trabajo", "agrupar_resumir"),
    ("juntar nombre y apellidos en una sola columna "
     "con un espacio", "trabajo", "unir_columnas"),
    ("poner los registros por importe de mayor a "
     "menor sin quitar los repetidos",
     "trabajo", "ordenar"),
    ("colocar los pedidos por fecha, sin borrar los "
     "repetidos", "trabajo", "ordenar"),
    ("ordenar las facturas por importe de menor a "
     "mayor, no quitar duplicadas", "trabajo", "ordenar"),
    ("no quiero ordenar por fecha, quiero borrar las "
     "filas repetidas", "trabajo", "quitar_duplicados"),
    ("borrar las filas repetidas exactas, no "
     "colocarlas por fecha",
     "trabajo", "quitar_duplicados"),
    ("agrupar contando pedidos por comercial, sin "
     "resumir la columna entera de importes",
     "trabajo", "agrupar_resumir"),
    ("agrupa contando por sede, sin resumir la "
     "columna entera", "trabajo", "agrupar_resumir"),
    ("agrupar sumando por departamento, no resumir "
     "la columna entera de gastos",
     "trabajo", "agrupar_resumir"),
    ("resumen de la columna entera de importes, sin "
     "agrupar por comercial", "r", "descriptivos"),
    ("quitar la columna de notas internas que no "
     "necesito", "trabajo", "eliminar_columna"),
    ("columna nueva calculada por fila sumando el "
     "sueldo y las horas extra", "trabajo", "calculadora"),
    ("columna calculada por fila restando el coste "
     "del precio", "trabajo", "calculadora"),
    ("añade un quince por ciento de descuento a cada "
     "precio con una fórmula", "trabajo", "calculadora"),
    ("aplica un 5 por ciento de interés a cada saldo "
     "con una fórmula", "trabajo", "calculadora"),
    ("rebaja cada importe un diez por ciento en una "
     "columna nueva", "trabajo", "calculadora"),
    ("fórmula por fila: precio más envío en cada línea",
     "trabajo", "calculadora"),
    ("suma el IVA a cada importe en una columna nueva "
     "por fila", "trabajo", "calculadora"),
    ("qué porcentaje del total de ventas aporta cada "
     "sede", "r", "agrupar_resumir"),
    ("suma lo vendido por cada tienda",
     "trabajo", "agrupar_resumir"),
    ("colocar cada dato en su columna de la plantilla "
     "del proveedor", "trabajo", "mapear"),
]


def test_frases_aterriza_por_oficio_2():
    assert len(FRASES_33) == 60
    for tarea, banco, pieza in FRASES_33:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino mostrado:
    destino = resolver_intencion(
        "poner los registros por importe de mayor a "
        "menor sin quitar los repetidos")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "ordenar")
    assert "repetid" not in destino["titulo"].lower()
    assert "repetid" not in destino["porque"].lower()
    destino = resolver_intencion(
        "agrupar contando pedidos por comercial, sin "
        "resumir la columna entera de importes")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "agrupar_resumir")
    assert "eliminar" not in destino["titulo"].lower()
    assert "resumir" not in destino["porque"].lower()
