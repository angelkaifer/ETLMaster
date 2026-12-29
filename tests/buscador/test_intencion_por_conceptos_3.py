"""Frases en llano aterrizan por conceptos: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)

# Frases en llano :
# 58 de Trabajo, 48 del banco R, 16 de frontera, 12 de
# negaciones y 8 de calculadora, con el destino segun
# su destino declarado.
FRASES_24 = [
    ('de la lista de citas solo quiero ver las de la semana que viene que aún no están confirmadas', 'trabajo', 'filtrar'),
    ('el mismo cliente me sale dos veces con todos los datos iguales, deja uno solo', 'trabajo', 'quitar_duplicados'),
    ('hay líneas totalmente en blanco entre los pedidos, bórralas', 'trabajo', 'quitar_filas_vacias'),
    ('quita los albaranes a los que les falte el importe o la fecha', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los precios me vienen escritos como texto y no puedo operar con ellos, pásalos a número', 'trabajo', 'cambiar_tipo'),
    ('los nombres traen huecos de más delante y detrás y me descuadran las listas', 'trabajo', 'recortar_espacios'),
    ('donde ponga Sevilla capital que ponga Sevilla en todas las filas', 'trabajo', 'buscar_reemplazar'),
    ('en esta fila concreta el teléfono está mal, quiero corregirlo a mano viéndolo', 'trabajo', 'modificar_unico_valor'),
    ('cuando la casilla del comercial esté vacía pon el de la fila de arriba', 'trabajo', 'rellenar_vacios'),
    ('pasa los nombres de las calles a letras grandes para imprimir las etiquetas del reparto', 'trabajo', 'mayusculas'),
    ('elimina las tildes de los apellidos porque el programa de nóminas las rechaza', 'trabajo', 'quitar_acentos'),
    ('descarta las filas cuyo importe no sea un número válido', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame qué filas han quedado apartadas y por qué motivo', 'trabajo', 'ver_filas_con_errores'),
    ('comprueba que la columna de fechas traiga fechas de verdad y no texto suelto', 'trabajo', 'comprobar_datos'),
    ('revisa que ningún descuento pase del 30 por ciento y que el cliente sea obligatorio', 'trabajo', 'comprobar_calidad'),
    ('a cada factura añádele la dirección que está en el fichero de clientes, casando por el código de cliente', 'trabajo', 'unir_tablas'),
    ('trae el nombre del proveedor desde su lista usando el código, sin que se me dupliquen las líneas de compra', 'trabajo', 'buscar_en_otra'),
    ('los nombres de empresa no coinciden exactos entre las dos listas, propónme la pareja más parecida con su porcentaje', "r", 'buscar_parecidos'),
    ('para cada venta necesito el precio que estaba vigente el día de esa venta, según la tabla de tarifas por fechas', 'trabajo', 'valor_vigente_fecha'),
    ('qué facturas del banco no aparecen en mi contabilidad', 'trabajo', 'filas_sin_pareja'),
    ('genera todas las combinaciones de tienda y mes para ver qué cierres me faltan', 'trabajo', 'generar_esperadas'),
    ('pon las ventas de enero y las de febrero una debajo de otra en una sola tabla', 'trabajo', 'apilar'),
    ('vuelca mis filas en la plantilla de la gestoría colocando cada dato en su columna aunque se llamen distinto', 'trabajo', 'mapear'),
    ('señala en cada jornada si fue laborable o fiesta según nuestro calendario laboral', 'trabajo', 'aplicar_calendario'),
    ('nueva columna que salga de multiplicar las unidades por el precio de cada una', 'trabajo', 'calculadora'),
    ('crea una columna que ponga urgente cuando queden menos de tres días y normal en caso contrario', 'trabajo', 'columna_segun_condicion'),
    ('añade una columna que ponga 2026 en todas las filas del archivo', 'trabajo', 'columna_valor_fijo'),
    ('une el nombre de pila con los dos apellidos en un único campo con guiones', 'trabajo', 'unir_columnas'),
    ('parte la columna de ciudad y código postal en dos columnas', 'trabajo', 'dividir_columna'),
    ('de la referencia quédate solo con los tres primeros caracteres', 'trabajo', 'parte_texto'),
    ('saca el mes de la fecha de cada factura en una columna nueva', 'trabajo', 'sacar_parte_fecha'),
    ('cuántos días han pasado entre la fecha del pedido y la de entrega', "r", 'calcular_fechas'),
    ('cambia el precio del artículo con código A-17 buscándolo por su código', 'trabajo', 'modificar_valor'),
    ('ajusta cada importe a céntimos exactos, sin más decimales', 'trabajo', 'redondear'),
    ('enumera las líneas del inventario empezando en uno', 'trabajo', 'numerar_filas'),
    ('convierte el peso de los sacos de kilogramos a gramos', 'trabajo', 'convertir_unidades'),
    ('conserva únicamente día, comprador y cantidad cobrada, llamando a esta última cobrado', 'trabajo', 'seleccionar_renombrar'),
    ('borra la columna de observaciones internas que no necesito', 'trabajo', 'eliminar_columna'),
    ('ordena los pedidos de la fecha más reciente a la más antigua', 'trabajo', 'ordenar'),
    ('tengo una columna por mes y quiero una fila por cada mes y tienda', 'trabajo', 'columnas_a_filas'),
    ('tengo una fila por mes y quiero una columna para cada mes con su total', 'trabajo', 'filas_a_columnas'),
    ('quédate con las diez primeras filas de la tabla ordenada', 'trabajo', 'tomar_muestra'),
    ('haz una copia de la tabla para probar otra cosa sin tocar la original', 'trabajo', 'duplicar_tabla'),
    ('cuánto he facturado en total por cada tienda', 'trabajo', 'agrupar_resumir'),
    ('con las fotos mensuales de la ficha de cada cliente reconstruye desde cuándo hasta cuándo valió cada dirección', "r", 'historico_cambios'),
    ('detecta reservas de la misma sala que se pisan en el tiempo', "r", 'detectar_solapes'),
    ('reparte el gasto de luz entre los departamentos según los metros de cada uno', "r", 'repartir_total'),
    ('añade el acumulado de ventas del año y la media de los últimos tres meses en cada fila', "r", 'acumulado_media_movil'),
    ('para cada socio deja únicamente su visita más reciente al gimnasio', 'trabajo', 'ultima_fila_grupo'),
    ('compara el dinero que debería haber en caja con el contado y dime si cuadra dentro de un euro', "r", 'comparar_cantidades'),
    ('avísame de los días que faltan para la caducidad de cada medicamento y de los ya caducados', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador de agua calcula el consumo de cada periodo', "r", 'consumo_entre_lecturas'),
    ('aplica la misma limpieza portal a portal en la comunidad de vecinos', 'trabajo', 'repetir_por_cada'),
    ('genera el calendario de todo el año con nuestros festivos', 'trabajo', 'crear_calendario'),
    ('calcula lo que cuesta cada plato sumando sus ingredientes y subrecetas', "r", 'coste_receta_producto'),
    ('qué ingredientes tengo que comprar para los pedidos, descontando lo que ya hay en el almacén', "r", 'necesidades_fabricar_comprar'),
    ('dime en qué nivel está cada empleado y cuánto suma todo lo que depende de él', "r", 'organigrama_categorias'),
    ('déjame programar en Python una transformación a mi manera', 'trabajo', 'mi_codigo_python'),
    ('quiero partir de la tabla que ya dejé preparada en Trabajo para analizarla', 'r', 'elegir_tabla'),
    ('dime la mediana del ticket por tienda', 'r', 'agrupar_resumir'),
    ('resume cómo es la columna de importes: media, mediana, dispersión y valores raros', 'r', 'descriptivos'),
    ('con qué frecuencia aparece cada talla vendida y qué fracción representa', 'r', 'frecuencias'),
    ('tengo veinte columnas de medidas y quiero resumirlas en pocas componentes', 'r', 'pca'),
    ('combina los resultados de varios estudios en una cifra común teniendo en cuenta su error', 'r', 'meta_analisis'),
    ('si esperaba un 10 por ciento de devoluciones, encaja el 14 por ciento que he observado', 'r', 'variante_binomial'),
    ('dame el margen entre el que estará la verdadera proporción de socios que renuevan', 'r', 'variante_intervalo_proporcion'),
    ('agrupa las preguntas de la encuesta en factores que midan lo mismo', 'r', 'comodin_factorial'),
    ('comprueba si el proceso de llenado está estable y dentro de tolerancia', 'r', 'control_proceso'),
    ('revisa si el primer dígito de los importes sigue el patrón natural o huele a manipulación', 'r', 'benford'),
    ('cuántas facturas tengo que revisar para auditar y qué concluyo de los errores que encuentre', 'r', 'muestra_auditoria'),
    ('cruza canal de venta con si devolvió o no y dime si dependen una de otra', 'r', 'contingencia'),
    ('suben las ventas cuando sube la temperatura, y cuánto se mueven a la vez', 'r', 'correlacion'),
    ('cuánto explica el precio y la publicidad de las ventas de cada semana', 'r', 'regresion'),
    ('la publicidad influye en las ventas porque antes aumenta el reconocimiento de marca', 'r', 'mediacion'),
    ('mapa de quién compra a quién entre talleres y distribuidores, con la fuerza de cada vínculo', 'r', 'red_relaciones'),
    ('qué hace probable que un cliente pague tarde según su antigüedad y su importe', 'r', 'variante_logistica'),
    ('cuántos fallos mensuales son esperables según los años de cada caldera', 'r', 'variante_poisson'),
    ('la relación entre descuento y ventas cambia según la temporada', 'r', 'variante_moderacion'),
    ('con qué corte mi nota de riesgo separa mejor a quien no pagará de quien sí', 'r', 'curva_roc'),
    ('preveo las ventas de los próximos meses con su margen según la tendencia y la temporada', 'r', 'serie_temporal'),
    ('dame reglas sencillas de sí o no para predecir qué clientes se darán de baja', 'r', 'arbol_decision'),
    ('tiempo que aguanta un abonado antes de irse, sin olvidar a los que continúan', 'r', 'supervivencia'),
    ('predice la baja con muchos árboles votando y dime el acierto en datos nuevos', 'r', 'variante_random_forest'),
    ('haz una previsión ARIMA de la serie mensual con su intervalo', 'r', 'variante_arima'),
    ('difiere el gasto medio entre clientes nuevos y antiguos de verdad o es azar', 'r', 'comparar_grupos'),
    ('compara los tratamientos teniendo en cuenta la clínica de cada paciente', 'r', 'mixtos'),
    ('comprueba si todos los ítems del cuestionario de clima miden lo mismo', 'r', 'mide_bien'),
    ('compara el rendimiento de cuatro turnos y dime qué parejas de turnos difieren', 'r', 'variante_anova'),
    ('a los mismos alumnos les medí la nota antes y después del curso, cuánto cambiaron', 'r', 'variante_pareadas'),
    ('se apartan mis pesos de los 500 gramos de referencia', 'r', 'variante_una_muestra'),
    ('demuestra que los dos proveedores son iguales a efectos prácticos dentro de mi margen', 'r', 'variante_tost'),
    ('compara las notas de dos grupos teniendo en cuenta la nota de partida', 'r', 'variante_ancova'),
    ('difieren las tiendas en el conjunto de medidas a la vez: ventas, visitas y ticket', 'r', 'variante_manova'),
    ('concuerdan las mediciones repetidas de los dos inspectores', 'r', 'variante_icc'),
    ('concuerdan el termómetro nuevo y el viejo en todo el rango de temperaturas', 'r', 'variante_bland_altman'),
    ('en el experimento de la tienda online, qué diseño consigue más compras, el primero o el segundo', 'r', 'variante_ab'),
    ('en los mismos clientes, cambió la proporción que dice sí entre la primera y la segunda encuesta', 'r', 'variante_mcnemar'),
    ('cuántos clientes necesito para detectar una mejora que me importa', 'r', 'variante_potencia'),
    ('compara ambas hipótesis usando el factor de Bayes', 'r', 'comodin_bayes'),
    ('agrupa a mis clientes en segmentos parecidos sin decirme tú los nombres', 'r', 'clustering'),
    ('términos más repetidos en los comentarios de los huéspedes del hotel', 'r', 'palabras_repetidas'),
    ('dibújame un histograma y la dispersión con su recta para diagnosticar los datos', 'r', 'grafico_investigacion'),
    ('haz un gráfico de barras de ventas por mes para presentarlo', 'r', 'grafico'),
    ('escribe un texto que se rellene con mis cifras, tipo subió un tanto por ciento', 'r', 'texto_huecos'),
    ('representa en un mapa las ventas agrupadas por comarca', 'r', 'comodin_mapa'),
    ('quiero escribir mi propio código en R con los datos', 'r', 'mi_codigo_r'),
    ('cuántas facturas ha emitido cada comercial este mes', 'trabajo', 'agrupar_resumir'),
    ('suma lo cobrado por cada forma de pago', 'trabajo', 'agrupar_resumir'),
    ('el importe más bajo cobrado en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('la venta más alta de cada vendedor', 'trabajo', 'agrupar_resumir'),
    ('cuántos clientes diferentes ha atendido cada comercial', 'trabajo', 'agrupar_resumir'),
    ('junta en una celda los productos comprados por cada cliente', 'trabajo', 'agrupar_resumir'),
    ('el primer producto que compró cada cliente', 'trabajo', 'agrupar_resumir'),
    ('el último importe pagado por cada cliente', 'trabajo', 'agrupar_resumir'),
    ('la media de gasto por cliente en cada tienda', 'r', 'agrupar_resumir'),
    ('el ticket mediano de cada tienda', 'r', 'agrupar_resumir'),
    ('el percentil 25 del tiempo de espera en cada clínica', 'r', 'agrupar_resumir'),
    ('el percentil 75 de la edad de los clientes de cada gimnasio', 'r', 'agrupar_resumir'),
    ('el percentil 90 del importe por sede', 'r', 'agrupar_resumir'),
    ('promedio de cada estudiante dando más peso a las materias con más créditos', 'r', 'agrupar_resumir'),
    ('qué porcentaje es el coste sobre el precio en cada familia de producto', 'r', 'agrupar_resumir'),
    ('qué porcentaje del total de ventas aporta cada tienda', 'r', 'agrupar_resumir'),
    ('no quiero la media por tienda, quiero el total vendido por tienda', 'trabajo', 'agrupar_resumir'),
    ('no me des el total por sede, dame la media por sede', 'r', 'agrupar_resumir'),
    ('sin contar filas, dime la mediana del importe por comercial', 'r', 'agrupar_resumir'),
    ('no necesito percentiles, solo cuántas facturas hay por mes', 'trabajo', 'agrupar_resumir'),
    ('nada de porcentajes: junta los textos de cada cliente en una celda', 'trabajo', 'agrupar_resumir'),
    ('no quiero juntar textos, quiero el porcentaje del total por tienda', 'r', 'agrupar_resumir'),
    ('sin media ni mediana, el importe máximo de cada tienda', 'trabajo', 'agrupar_resumir'),
    ('no busco el máximo ni el mínimo, busco la media ponderada por kilos de cada ruta', 'r', 'agrupar_resumir'),
    ('quiero el total por tienda, no la media', 'trabajo', 'agrupar_resumir'),
    ('dame el promedio por sucursal, no la suma', 'r', 'agrupar_resumir'),
    ('no quiero un gráfico, quiero contar cuántas veces sale cada respuesta', 'r', 'frecuencias'),
    ('no quiero contar palabras de las reseñas, quiero una columna con la palabra revisado repetida en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('quita el signo a las diferencias para quedarme con su valor absoluto', 'trabajo', 'calculadora'),
    ('la magnitud sin signo de cada desviación', 'trabajo', 'calculadora'),
    ('distancia sin signo entre lo previsto y lo real en cada fila', 'trabajo', 'calculadora'),
    ('si la diferencia es negativa pon su valor absoluto y si no déjala igual, en una columna según condición', 'trabajo', 'columna_segun_condicion'),
    ('añade una columna con el valor fijo absoluto en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('pon la palabra pendiente repetida en todas las filas en una columna nueva', 'trabajo', 'columna_valor_fijo'),
    ('cuando el stock sea cero pon sin stock y en caso contrario con stock', 'trabajo', 'columna_segun_condicion'),
    ('crea una columna dividiendo los ingresos entre las horas trabajadas', 'trabajo', 'calculadora'),
]

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: mismos conceptos con otras palabras,
# limpieza y validacion en llano, vencimientos, red,
# Poisson, grafico de diagnostico y negacion con valor
# fijo con palabra en ambos ordenes.
FRASES_NUEVAS_21 = [
    ('solo quiero ver las reservas del mes que entra que todavia no estan pagadas', 'trabajo', 'filtrar'),
    ('muestrame unicamente las visitas de la semana entrante sin confirmar', 'trabajo', 'filtrar'),
    ('deja solo los pedidos del proximo trimestre pendientes de envio', 'trabajo', 'filtrar'),
    ('ensename solo las citas de los proximos dias que aun no han confirmado', 'trabajo', 'filtrar'),
    ('de la lista de entregas solo quiero ver las de la semana siguiente sin repartir', 'trabajo', 'filtrar'),
    ('quiero ver solamente las facturas del mes proximo que siguen sin cobrar', 'trabajo', 'filtrar'),
    ('preveo las ventas del mes que entra con su margen segun la tendencia', 'r', 'serie_temporal'),
    ('revisa que la columna de importes traiga numeros de verdad y no palabras sueltas', 'trabajo', 'comprobar_datos'),
    ('valida que el campo de nacimiento contenga fechas reales y no texto libre', 'trabajo', 'comprobar_datos'),
    ('comprueba si los codigos postales vienen como codigo de verdad y no como texto suelto', 'trabajo', 'comprobar_datos'),
    ('verifica que la columna de telefonos traiga telefonos de verdad y no anotaciones', 'trabajo', 'comprobar_datos'),
    ('mira que el campo de cantidad contenga cantidades numericas y no letras', 'trabajo', 'comprobar_datos'),
    ('comprueba que las fechas de entrega sean fechas y no texto escrito a mano', 'trabajo', 'comprobar_datos'),
    ('revisa que ningun descuento supere el limite y que el cliente sea obligatorio', 'trabajo', 'comprobar_calidad'),
    ('mira si la primera cifra de cada importe encaja con lo natural o huele a inventada', 'r', 'benford'),
    ('enumera los registros del parte empezando por el uno', 'trabajo', 'numerar_filas'),
    ('pon un ordinal a cada linea del inventario desde el uno', 'trabajo', 'numerar_filas'),
    ('asigna numeracion seguida a las filas del listado', 'trabajo', 'numerar_filas'),
    ('rotula cada registro con un numero correlativo empezando en uno', 'trabajo', 'numerar_filas'),
    ('enumera las lineas de la factura una a una', 'trabajo', 'numerar_filas'),
    ('cuantas lineas hay por almacen', 'trabajo', 'agrupar_resumir'),
    ('haz la misma preparacion almacen a almacen', 'trabajo', 'repetir_por_cada'),
    ('ejecuta el mismo proceso de limpieza para cada sucursal por separado', 'trabajo', 'repetir_por_cada'),
    ('aplica la misma transformacion cliente a cliente', 'trabajo', 'repetir_por_cada'),
    ('repite la misma rutina de limpieza grupo a grupo', 'trabajo', 'repetir_por_cada'),
    ('lleva la misma preparacion de datos delegacion a delegacion', 'trabajo', 'repetir_por_cada'),
    ('avisame de cuanto falta para que caduque cada lote y de los lotes caducados', "r", 'vencimientos_caducidades'),
    ('dias restantes hasta el vencimiento de cada poliza y polizas vencidas', "r", 'vencimientos_caducidades'),
    ('avisame de los productos proximos a caducar y de los ya caducados', "r", 'vencimientos_caducidades'),
    ('cuantos dias quedan para la caducidad de cada vacuna', "r", 'vencimientos_caducidades'),
    ('dime los dias que restan para que venza cada contrato', "r", 'vencimientos_caducidades'),
    ('quedarme solo con las facturas vencidas sin cobrar', 'trabajo', 'filtrar'),
    ('quien suministra a quien entre proveedores y tiendas y fuerza de cada enlace', 'r', 'red_relaciones'),
    ('mapa de conexiones entre comerciales y clientes segun sus contactos', 'r', 'red_relaciones'),
    ('quien vende a quien en la red comercial con el peso de cada vinculo', 'r', 'red_relaciones'),
    ('relaciones de compra entre talleres y distribuidores con intensidad de cada conexion', 'r', 'red_relaciones'),
    ('red de quien contacta con quien entre socios y voluntarios', 'r', 'red_relaciones'),
    ('mapa coloreado por comarca con las ventas de cada zona', 'r', 'comodin_mapa'),
    ('cuantas averias mensuales cabe esperar segun las horas de uso de cada maquina', 'r', 'variante_poisson'),
    ('numero esperado de reclamaciones segun el volumen de envios de cada oficina', 'r', 'variante_poisson'),
    ('cuantas incidencias son esperables segun la antiguedad de cada ascensor', 'r', 'variante_poisson'),
    ('llamadas esperables cada semana segun el tamano de cada centralita', 'r', 'variante_poisson'),
    ('cuantas roturas mensuales se esperan segun los kilometros de cada furgoneta', 'r', 'variante_poisson'),
    ('cuenta los pedidos que ha hecho cada cliente', 'trabajo', 'agrupar_resumir'),
    ('histograma y residuos para diagnosticar el ajuste', 'r', 'grafico_investigacion'),
    ('nube de puntos con recta ajustada para diagnosticar las ventas', 'r', 'grafico_investigacion'),
    ('dibuja un histograma y la dispersion para explorar los datos antes de resumir', 'r', 'grafico_investigacion'),
    ('grafico de diagnostico con histograma y caja por grupo', 'r', 'grafico_investigacion'),
    ('quiero diagnosticar con un histograma y un grafico de dispersion', 'r', 'grafico_investigacion'),
    ('barras con las ventas de cada sucursal para ensenarlas en la reunion', 'r', 'grafico'),
    ('resume los salarios con su centro cuanto se dispersan y valores extremos', 'r', 'descriptivos'),
    ('no quiero contar palabras de los comentarios quiero una columna con la palabra cerrado repetida en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('sin contar terminos de las opiniones pon la palabra pendiente en todas las lineas', 'trabajo', 'columna_valor_fijo'),
    ('no me cuentes palabras de las resenas anade una columna que diga revisado en cada fila', 'trabajo', 'columna_valor_fijo'),
    ('quiero una columna con la palabra archivado en todas las filas no contar palabras de los correos', 'trabajo', 'columna_valor_fijo'),
    ('nada de contar palabras en los comentarios una columna con el texto sin revisar repetido en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('nada de graficos anade una columna donde ponga urgente fila tras fila', 'trabajo', 'columna_valor_fijo'),
    ('que palabras se repiten mas en los comentarios de los huespedes', 'r', 'palabras_repetidas'),
    ('las ventas vienen en columnas trimestrales y las necesito en filas por almacen', 'trabajo', 'columnas_a_filas'),
    ('deja cada desviacion en positivo quitando el signo', 'trabajo', 'calculadora'),
    ('cuando la desviacion baje de cero escribe su valor sin signo y en caso contrario conserva el valor', 'trabajo', 'columna_segun_condicion'),
    ('total cobrado por delegacion sin la media', 'trabajo', 'agrupar_resumir'),
    ('media cobrada por delegacion sin el total', 'r', 'agrupar_resumir'),
    ('percentil noventa de la espera por ventanilla sin el maximo', 'r', 'agrupar_resumir'),
    ('crea el importe de cada renglon multiplicando tarifa por cantidad', 'trabajo', 'calculadora'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_19():
    assert len(FRASES_24) == 142
    assert len(FRASES_NUEVAS_21) == 65
    for tarea, banco, pieza in FRASES_24 + FRASES_NUEVAS_21:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion apaga solo lo negado y nunca lo pedido sin
    # explicacion contraria, y la calculadora sigue
    # vigente en Trabajo: condicion y valor fijo ganan siempre.
    assert resolver_intencion('riega las plantas del balcon '
                              'por la manana') == []
    assert resolver_intencion('a que hora abre la farmacia '
                              'de guardia') == []
    assert resolver_intencion('zzqq xxyy wwpp') == []
    destino = resolver_intencion(
        "no quiero contar palabras de las reseñas, quiero una "
        "columna con la palabra revisado repetida en todas "
        "las filas")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "columna_valor_fijo")
    assert "palabras" not in destino["porque"]
    destino = resolver_intencion(
        "deja cada desviacion en positivo quitando el signo")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # Chips de familia R visibles tras recargar tambien sin
    # salidas: pintarBanco pinta los grupos antes de salir
    # por sin_salidas, sin esperar a teclear una busqueda.

# Frases en llano (142 consultas en
# llano: Trabajo, banco R, frontera de medidas,
# negaciones y calculadora). Banco de hoy: las
# de banco final en R aterrizan en Trabajo
# segun su destino declarado.
FRASES_25 = [
    ('dejar solo los albaranes de marzo que todavía no están cobrados', 'trabajo', 'filtrar'),
    ('la lista de clientes viene con la misma fila repetida varias veces y quiero quedarme con una de cada', 'trabajo', 'quitar_duplicados'),
    ('borrar las líneas que están completamente en blanco en la hoja de pedidos', 'trabajo', 'quitar_filas_vacias'),
    ('descartar los pedidos a los que les falta el teléfono o la dirección', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los importes vienen escritos como texto y necesito que pasen a ser números de verdad', 'trabajo', 'cambiar_tipo'),
    ('los nombres traen espacios de más al principio y entre palabras, quiero dejarlos limpios', 'trabajo', 'recortar_espacios'),
    ('donde pone S.L. quiero que ponga Sociedad Limitada en toda la columna de empresas', 'trabajo', 'buscar_reemplazar'),
    ('corregir a mano esa celda concreta del cliente que se ve mal en la tabla', 'trabajo', 'modificar_unico_valor'),
    ('las celdas sin comercial asignado quiero rellenarlas con el comercial de la fila de arriba', 'trabajo', 'rellenar_vacios'),
    ('pasar los apellidos a mayúsculas para el listado de correos', 'trabajo', 'mayusculas'),
    ('quitar las tildes de los pueblos para poder cruzarlos con la otra lista', 'trabajo', 'quitar_acentos'),
    ('tirar las filas cuyo importe no encaja como número válido', 'trabajo', 'quitar_filas_con_errores'),
    ('quiero ver qué filas están apartadas y el motivo de cada error sin borrarlas', 'trabajo', 'ver_filas_con_errores'),
    ('revisar que cada fecha tenga formato de fecha y cada importe sea numérico', 'trabajo', 'comprobar_datos'),
    ('comprobar mis reglas: que el CIF sea obligatorio y el descuento no pase del 30 por ciento', 'trabajo', 'comprobar_calidad'),
    ('completar los pedidos con los datos de clientes uniendo las dos tablas por el código de cliente, aunque un cliente salga varias veces', 'trabajo', 'unir_tablas'),
    ('traer el nombre del proveedor desde su tabla buscando por código, sin que se multipliquen las filas de compras', 'trabajo', 'buscar_en_otra'),
    ('los nombres de empresas no coinciden exactos entre las dos listas, quiero la pareja más parecida de cada una con su porcentaje de parecido', "r", 'buscar_parecidos'),
    ('para cada venta traer el precio que estaba vigente en la fecha de esa venta desde la tabla de tarifas', 'trabajo', 'valor_vigente_fecha'),
    ('quedarme con las facturas que no aparecen en la lista de cobros del banco', 'trabajo', 'filas_sin_pareja'),
    ('crear todas las combinaciones de tienda y mes que deberían existir para ver cuáles faltan', 'trabajo', 'generar_esperadas'),
    ('poner las ventas de enero, febrero y marzo una debajo de otra en una sola tabla', 'trabajo', 'apilar'),
    ('volcar las filas del archivo nuevo en la tabla de clientes colocando cada dato en su columna aunque se llamen distinto', 'trabajo', 'mapear'),
    ('marcar cada día de entregas como laborable o festivo según el calendario de la empresa', 'trabajo', 'aplicar_calendario'),
    ('crear una columna nueva multiplicando el precio por la cantidad de cada línea', 'trabajo', 'calculadora'),
    ('crear una columna que ponga urgente si quedan menos de tres días y normal en caso contrario', 'trabajo', 'columna_segun_condicion'),
    ('añadir una columna que ponga 2026 igual en todas las filas del archivo', 'trabajo', 'columna_valor_fijo'),
    ('pegar el nombre con los apellidos en un único campo con un blanco entre medias', 'trabajo', 'unir_columnas'),
    ('partir la columna de nombre completo por la coma en dos columnas, apellidos y nombre', 'trabajo', 'dividir_columna'),
    ('quedarme solo con los cuatro primeros caracteres del código postal para limpiar la zona', 'trabajo', 'parte_texto'),
    ('sacar el mes y el año de la fecha de factura en columnas nuevas', 'trabajo', 'sacar_parte_fecha'),
    ('contar cuántos días hay entre la fecha de pedido y la fecha de entrega', "r", 'calcular_fechas'),
    ('cambiar el teléfono de un cliente buscándolo por su código estable, no tocando la celda a mano', 'trabajo', 'modificar_valor'),
    ('que los precios queden redondeados a céntimos', 'trabajo', 'redondear'),
    ('añadir un número correlativo 1, 2, 3 a cada fila de la lista', 'trabajo', 'numerar_filas'),
    ('pasar los pesos de kilos a gramos', 'trabajo', 'convertir_unidades'),
    ('quedarme solo con cuatro columnas, cambiarles el nombre y ponerlas en otro orden', 'trabajo', 'seleccionar_renombrar'),
    ('borrar la columna de observaciones internas que no quiero compartir', 'trabajo', 'eliminar_columna'),
    ('poner los encargos en orden de fecha, primero los últimos que entraron', 'trabajo', 'ordenar'),
    ('las columnas de enero a diciembre quiero convertirlas en filas, una por cada mes y valor', 'trabajo', 'columnas_a_filas'),
    ('convertir los valores de la columna de meses en columnas nuevas, una columna por mes, sumando por tienda', 'trabajo', 'filas_a_columnas'),
    ('quedarme solo con las primeras veinte filas para hacer una prueba', 'trabajo', 'tomar_muestra'),
    ('hacer una copia de la tabla para seguir trabajando por otro camino sin tocar la original', 'trabajo', 'duplicar_tabla'),
    ('suma de lo facturado agrupando por sucursal', 'trabajo', 'agrupar_resumir'),
    ('con las fotos repetidas de clientes de cada semana, reconstruir una fila por cada versión con su desde y hasta', "r", 'historico_cambios'),
    ('encontrar reservas de la misma sala que se pisan en el tiempo', "r", 'detectar_solapes'),
    ('repartir el gasto de luz del mes entre las tiendas según el peso de cada una', "r", 'repartir_total'),
    ('añadir el acumulado de ventas y la media de los últimos meses a cada fila', "r", 'acumulado_media_movil'),
    ('quedarme con la última fila de cada cliente, la más reciente', 'trabajo', 'ultima_fila_grupo'),
    ('comparar lo que debería haber en caja con lo que hay de verdad y ver la diferencia y si cuadra', "r", 'comparar_cantidades'),
    ('calcular cuántos días quedan para que venza cada póliza y su estado', "r", 'vencimientos_caducidades'),
    ('calcular el consumo de cada periodo entre dos lecturas del contador de agua', "r", 'consumo_entre_lecturas'),
    ('repetir los mismos pasos de limpieza por cada portal que administro', 'trabajo', 'repetir_por_cada'),
    ('generar una tabla de calendario del año con mis festivos y reglas', 'trabajo', 'crear_calendario'),
    ('calcular cuánto cuesta cada plato sumando sus ingredientes y subrecetas', "r", 'coste_receta_producto'),
    ('saber qué piezas faltan para producir el pedido una vez descontado lo que ya hay en stock', "r", 'necesidades_fabricar_comprar'),
    ('sacar la ruta, el nivel y los totales que cuelgan de cada categoría del organigrama', "r", 'organigrama_categorias'),
    ('quiero escribir mi propio paso en Python que transforme los datos a mi manera', 'trabajo', 'mi_codigo_python'),
    ('empezar el cálculo partiendo de una de mis salidas de Trabajo', 'r', 'elegir_tabla'),
    ('por cada sede quiero la media y la mediana de ventas, no solo el total', 'r', 'agrupar_resumir'),
    ('resumir una columna de importes con su media, dispersión, cuartiles y valores atípicos', 'r', 'descriptivos'),
    ('cuántas veces sale cada forma de pago y qué proporción del total representa cada una', 'r', 'frecuencias'),
    ('resumir muchas columnas de la encuesta en unas pocas componentes principales PCA', 'r', 'pca'),
    ('juntar en un solo número los resultados de los estudios que ya tengo, con su margen de error', 'r', 'meta_analisis'),
    ('contrastar si la proporción de clientes que repiten encaja con el 30 por ciento que esperaba, prueba binomial', 'r', 'variante_binomial'),
    ('calcular entre qué valores está de verdad la proporción de impagados, su intervalo', 'r', 'variante_intervalo_proporcion'),
    ('resumir las preguntas de la encuesta en factores con un análisis factorial', 'r', 'comodin_factorial'),
    ('comprobar si el proceso de llenado está estable y cabe en la tolerancia, control de proceso', 'r', 'control_proceso'),
    ('comprobar si el primer dígito de los importes sigue el patrón natural de Benford', 'r', 'benford'),
    ('calcular cuántas facturas tengo que revisar en la auditoría y qué concluir de los errores', 'r', 'muestra_auditoria'),
    ('cruzar dos categorías, canal y devolución, y contrastar si dependen una de otra', 'r', 'contingencia'),
    ('medir si cuando sube la publicidad también suben las ventas y cuánto se relacionan', 'r', 'correlacion'),
    ('explicar las ventas con el precio y la publicidad mediante regresión lineal', 'r', 'regresion'),
    ('saber si el efecto de la formación sobre las ventas pasa a través de la confianza del equipo, mediación', 'r', 'mediacion'),
    ('medir quién se relaciona con quién en la red de contactos y con qué fuerza', 'r', 'red_relaciones'),
    ('estimar la probabilidad de que un cliente pague o no según sus datos, regresión logística', 'r', 'variante_logistica'),
    ('explicar cuántas averías al mes hay según la antigüedad de las máquinas, conteos Poisson', 'r', 'variante_poisson'),
    ('saber si la relación entre precio y ventas cambia según la zona, moderación', 'r', 'variante_moderacion'),
    ('medir qué tan bien separa mi puntuación de riesgo al que impaga del que no, curva ROC', 'r', 'curva_roc'),
    ('prever las ventas de los próximos meses con tendencia, estacionalidad y margen', 'r', 'serie_temporal'),
    ('predecir si un cliente se irá con reglas sí o no en un árbol de decisión', 'r', 'arbol_decision'),
    ('estimar cuánto dura un cliente hasta que se da de baja contando a los que siguen activos, supervivencia', 'r', 'supervivencia'),
    ('predecir las bajas con un bosque aleatorio de muchos árboles votando', 'r', 'variante_random_forest'),
    ('prever la serie de ventas con un modelo ARIMA y su intervalo', 'r', 'variante_arima'),
    ('saber si dos grupos de tiendas difieren en ventas comprobando los supuestos', 'r', 'comparar_grupos'),
    ('comparar grupos teniendo en cuenta la sede dentro de la que está cada tienda, modelos mixtos', 'r', 'mixtos'),
    ('medir si las preguntas de mi escala de satisfacción miden lo mismo, su fiabilidad', 'r', 'mide_bien'),
    ('comparar más de dos grupos de tiendas a la vez con ANOVA y ver qué pares difieren', 'r', 'variante_anova'),
    ('comparar a los mismos empleados antes y después del curso, cuánto cambiaron', 'r', 'variante_pareadas'),
    ('saber si mis tiempos de entrega se apartan del valor de referencia de 48 horas', 'r', 'variante_una_muestra'),
    ('comprobar si dos grupos son iguales a efectos prácticos dentro de mi margen, TOST', 'r', 'variante_tost'),
    ('comparar grupos de alumnos ajustando por su nota inicial, ANCOVA', 'r', 'variante_ancova'),
    ('comparar los grupos en varias medidas a la vez con MANOVA', 'r', 'variante_manova'),
    ('medir el acuerdo entre dos jueces que puntúan lo mismo, ICC', 'r', 'variante_icc'),
    ('medir si concuerdan dos métodos de medición con Bland-Altman', 'r', 'variante_bland_altman'),
    ('comparar qué versión de la página convierte más, prueba A/B', 'r', 'variante_ab'),
    ('saber si la proporción de sí cambió antes y después en los mismos clientes, McNemar', 'r', 'variante_mcnemar'),
    ('calcular cuántos casos necesito para detectar un efecto que me importa, potencia', 'r', 'variante_potencia'),
    ('contrastar dos hipótesis con el factor de Bayes', 'r', 'comodin_bayes'),
    ('agrupar clientes parecidos en segmentos sin ponerles nombre automático', 'r', 'clustering'),
    ('qué palabras se repiten más en las respuestas abiertas y en cuántas sale cada una', 'r', 'palabras_repetidas'),
    ('dibujar un gráfico de diagnóstico con residuos e histograma para revisar el modelo', 'r', 'grafico_investigacion'),
    ('dibujar un gráfico de barras de ventas por mes para presentarlo', 'r', 'grafico'),
    ('escribir un texto con huecos que se rellenen con mis cifras, como subió un tanto por ciento', 'r', 'texto_huecos'),
    ('dibujar un mapa por zona con las ventas de cada provincia', 'r', 'comodin_mapa'),
    ('quiero escribir mi propio código R con los datos y obtener el resultado', 'r', 'mi_codigo_r'),
    ('por cada comercial, cuántos pedidos ha cerrado', 'trabajo', 'agrupar_resumir'),
    ('total facturado por cada provincia', 'trabajo', 'agrupar_resumir'),
    ('el precio más bajo que se ha cobrado por cada producto', 'trabajo', 'agrupar_resumir'),
    ('la venta más alta registrada en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('cuántos clientes distintos han comprado en cada sede', 'trabajo', 'agrupar_resumir'),
    ('por cada cliente, juntar en una sola celda los artículos que ha comprado', 'trabajo', 'agrupar_resumir'),
    ('el primer valor de cada grupo de lecturas por contador', 'trabajo', 'agrupar_resumir'),
    ('el último valor registrado por cada máquina', 'trabajo', 'agrupar_resumir'),
    ('la media de importe por cada comercial', 'r', 'agrupar_resumir'),
    ('valor central de los días que tarda en pagar cada clase de cliente, la mediana por grupo', 'r', 'agrupar_resumir'),
    ('el percentil 25 del gasto por cada sede', 'r', 'agrupar_resumir'),
    ('el percentil 75 del tiempo de entrega por cada ruta', 'r', 'agrupar_resumir'),
    ('el percentil 90 de ventas por cada tienda', 'r', 'agrupar_resumir'),
    ('la media ponderada del precio por cada producto según las unidades', 'r', 'agrupar_resumir'),
    ('por cada sede, qué porcentaje es el descuento respecto a las ventas', 'r', 'agrupar_resumir'),
    ('qué porcentaje del total de ventas aporta cada sede', 'r', 'agrupar_resumir'),
    ('por sede quiero el total vendido, sin medias ni medianas', 'trabajo', 'agrupar_resumir'),
    ('por sede quiero la media de ventas, no el total', 'r', 'agrupar_resumir'),
    ('contar pedidos por comercial, nada de porcentajes', 'trabajo', 'agrupar_resumir'),
    ('el porcentaje del total por sede, no quiero solo contar filas', 'r', 'agrupar_resumir'),
    ('la venta más alta por tienda, sin calcular percentiles', 'trabajo', 'agrupar_resumir'),
    ('el percentil 90 por tienda, no me des solo el máximo', 'r', 'agrupar_resumir'),
    ('juntar los textos de cada grupo en una celda, sin resumir con cálculo', 'trabajo', 'agrupar_resumir'),
    ('la mediana por grupo, no el primer ni el último valor', 'r', 'agrupar_resumir'),
    ('no quiero filtrar filas, quiero ordenarlas por fecha', 'trabajo', 'ordenar'),
    ('no quiero un gráfico, quiero contar palabras repetidas en las respuestas', 'r', 'palabras_repetidas'),
    ('sin unir tablas: quedarme con las filas que no tienen pareja en la otra', 'trabajo', 'filas_sin_pareja'),
    ('no busco la media de una columna, busco si dos columnas se relacionan', 'r', 'correlacion'),
    ('crear una columna con el importe de cada línea: precio por cantidad', 'trabajo', 'calculadora'),
    ('columna nueva fila a fila con el descuento aplicado a cada precio', 'trabajo', 'calculadora'),
    ('para cada fila, restar el coste al precio y guardar el margen en una columna', 'trabajo', 'calculadora'),
    ('nueva columna con la expresión libre que yo escriba usando otras columnas', 'trabajo', 'calculadora'),
    ('calcular con una fórmula libre el ratio entre dos columnas para cada registro', 'trabajo', 'calculadora'),
    ('quiero una calculadora de columnas con operaciones y paréntesis a mi manera', 'trabajo', 'calculadora'),
    ('columna calculada con el valor absoluto de la diferencia entre dos importes', 'trabajo', 'calculadora'),
    ('aplicar mi expresión aritmética a cada fila y crear la columna resultante', 'trabajo', 'calculadora'),
]

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: negacion de pieza nombrada en ambos
# bancos y ordenes, comprobar sin absorber, columna
# nueva sin arrastre y llano sin vacio ni desvio.
FRASES_NUEVAS_22 = [
    ('no me filtres los pedidos quiero ordenarlos por importe', 'trabajo', 'ordenar'),
    ('ordenar las facturas por fecha sin filtrar ninguna', 'trabajo', 'ordenar'),
    ('nada de ordenar la lista quiero quedarme solo con las facturas vencidas', 'trabajo', 'filtrar'),
    ('sin agrupar nada ordena las ventas por fecha', 'trabajo', 'ordenar'),
    ('nada de unir tablas quiero apilar las hojas mensuales una bajo otra', 'trabajo', 'apilar'),
    ('sin apilar hojas completa los pedidos con la ficha del cliente por su codigo aunque salga repetido', 'trabajo', 'unir_tablas'),
    ('no busco comprobar la calidad de las reglas busco quitar las filas repetidas', 'trabajo', 'quitar_duplicados'),
    ('no quiero redondear los precios quiero pasarlos de kilos a gramos', 'trabajo', 'convertir_unidades'),
    ('sin graficos quiero saber que palabras salen mas en las opiniones', 'r', 'palabras_repetidas'),
    ('no quiero contar palabras quiero un grafico de barras con las ventas por mes', 'r', 'grafico'),
    ('no busco la mediana de una columna busco si el precio y la demanda se relacionan', 'r', 'correlacion'),
    ('sin comparar grupos quiero prever las ventas del trimestre que viene con su margen', 'r', 'serie_temporal'),
    ('no quiero prever nada quiero contrastar si las tiendas del norte venden distinto que las del sur', 'r', 'comparar_grupos'),
    ('nada de regresion quiero agrupar los clientes parecidos en segmentos', 'r', 'clustering'),
    ('sin segmentar clientes quiero explicar las ventas con el precio mediante regresion', 'r', 'regresion'),
    ('no quiero un mapa por zona quiero contar palabras repetidas en los correos', 'r', 'palabras_repetidas'),
    ('sin contar palabras dibuja un mapa coloreado por provincia', 'r', 'comodin_mapa'),
    ('no quiero la media por sede quiero el total vendido por sede', 'trabajo', 'agrupar_resumir'),
    ('quiero la mediana por almacen no el minimo ni el maximo', 'r', 'agrupar_resumir'),
    ('el percentil 75 por ruta sin darme solo la media', 'r', 'agrupar_resumir'),
    ('por tienda quiero la venta mas alta no el percentil 90', 'trabajo', 'agrupar_resumir'),
    ('no quiero una columna calculada quiero una columna con el mismo texto en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('sin valor fijo quiero aplicar mi expresion a cada fila en una columna nueva', 'trabajo', 'calculadora'),
    ('descartar las lineas cuyo importe viene mal formado y no es un numero', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina las filas con errores de tipo en la columna de fechas', 'trabajo', 'quitar_filas_con_errores'),
    ('quiero ver las filas con errores y su motivo sin borrar ninguna', 'trabajo', 'ver_filas_con_errores'),
    ('revisar que mis reglas se cumplan el telefono obligatorio y el descuento como maximo el 20 por ciento', 'trabajo', 'comprobar_calidad'),
    ('comprobar las reglas de la casa ningun precio negativo y la sede siempre obligatoria', 'trabajo', 'comprobar_calidad'),
    ('comprobar que cada importe sea numerico y cada fecha tenga formato de fecha', 'trabajo', 'comprobar_datos'),
    ('validar que la columna de codigos traiga codigos de verdad y no texto suelto', 'trabajo', 'comprobar_datos'),
    ('pasar los valores de la columna de trimestres a columnas nuevas una por trimestre sumando por almacen', 'trabajo', 'filas_a_columnas'),
    ('convertir cada categoria de gasto en una columna propia con el total por sede', 'trabajo', 'filas_a_columnas'),
    ('las columnas de los meses pasarlas a filas una por cada mes', 'trabajo', 'columnas_a_filas'),
    ('aplicar mi formula aritmetica fila a fila y guardar el resultado en una columna', 'trabajo', 'calculadora'),
    ('crear la columna resultante aplicando la expresion libre que escriba a cada registro', 'trabajo', 'calculadora'),
    ('columna nueva con el precio multiplicado por las unidades de cada linea', 'trabajo', 'calculadora'),
    ('anade una columna que ponga revisado igual en cada fila', 'trabajo', 'columna_valor_fijo'),
    ('columna que ponga tarde si pasa de tres dias y a tiempo en caso contrario', 'trabajo', 'columna_segun_condicion'),
    ('partir de una salida de Trabajo para empezar el calculo en el banco R', 'r', 'elegir_tabla'),
    ('elegir una de mis salidas como tabla de partida del calculo', 'r', 'elegir_tabla'),
    ('quiero arrancar el banco R con la salida que deje lista en Trabajo', 'r', 'elegir_tabla'),
    ('combinar en un unico resultado los efectos de los ensayos que tengo con su margen de error', 'r', 'meta_analisis'),
    ('sintetizar en una sola cifra los resultados de varias investigaciones con su error', 'r', 'meta_analisis'),
    ('pegar nombre y apellidos juntos en un campo separados por un blanco', 'trabajo', 'unir_columnas'),
    ('la mediana de los dias de espera por cada ventanilla', 'r', 'agrupar_resumir'),
    ('media de dias que tarda en llegar cada paquete por ruta', 'r', 'agrupar_resumir'),
    ('contar los dias entre la fecha de salida y la de llegada', "r", 'calcular_fechas'),
    ('total de dias de retraso por cada tienda', 'trabajo', 'agrupar_resumir'),
    ('dias que restan hasta el vencimiento de cada seguro', "r", 'vencimientos_caducidades'),
    ('lo facturado en total por cada delegacion', 'trabajo', 'agrupar_resumir'),
    ('promedio de gasto por cada cliente', 'r', 'agrupar_resumir'),
    ('veces que aparece cada medio de cobro y su proporcion sobre el total', 'r', 'frecuencias'),
    ('quedarme solo con los pedidos sin cobrar de este mes', 'trabajo', 'filtrar'),
    ('ordenar los clientes por nombre de la a a la z', 'trabajo', 'ordenar'),
    ('grafico de barras por sede para la reunion', 'r', 'grafico'),
    ('terminos mas repetidos en los comentarios libres de la encuesta', 'r', 'palabras_repetidas'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_20():
    assert len(FRASES_25) == 142
    assert len(FRASES_NUEVAS_22) == 56
    for tarea, banco, pieza in FRASES_25 + FRASES_NUEVAS_22:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion apaga la pieza nombrada en los dos bancos
    # sin explicacion que nombre lo negado, y la calculadora de la
    # calculadora aterriza en Trabajo: condicion y valor
    # fijo ganan siempre al hueco y a grafico.
    assert resolver_intencion('donde queda la estacion '
                              'de autobuses') == []
    assert resolver_intencion('que tiempo hara manana '
                              'en la playa') == []
    assert resolver_intencion('zzqq wwpp xxjj') == []
    destino = resolver_intencion(
        "no quiero filtrar filas, quiero ordenarlas "
        "por fecha")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "ordenar")
    assert "filtr" not in destino["porque"].lower()
    destino = resolver_intencion(
        "no quiero un grafico, quiero contar palabras "
        "repetidas en las respuestas")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "palabras_repetidas")
    assert "grafico" not in destino["porque"].lower()
    destino = resolver_intencion(
        "aplicar mi expresion aritmetica a cada fila y "
        "crear la columna resultante")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # Chips de familia R visibles tras recargar tambien sin
    # salidas: pintarBanco pinta los grupos antes de salir
    # por sin_salidas, sin esperar a teclear una busqueda.

# Frases en llano (143 consultas en
# llano: Trabajo, banco R, frontera de medidas,
# negaciones y calculadora). Banco de hoy: las
# de banco final en R aterrizan en Trabajo
# segun su destino declarado.
FRASES_26 = [
    ('de la lista de cobros quiero quedarme solo con los pendientes de este mes', 'trabajo', 'filtrar'),
    ('la misma factura me sale repetida tal cual varias veces y quiero dejarla una sola vez', 'trabajo', 'quitar_duplicados'),
    ('en la hoja hay renglones completamente en blanco que quiero fuera', 'trabajo', 'quitar_filas_vacias'),
    ('fuera las fichas de cliente a las que les falta algún dato de contacto', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los importes me vienen escritos como texto y necesito tratarlos como números', 'trabajo', 'cambiar_tipo'),
    ('los nombres traen huecos de más al principio y entre palabras, quiero dejarlos limpios', 'trabajo', 'recortar_espacios'),
    ('donde ponga la calle vieja quiero que aparezca la calle nueva en todas las fichas', 'trabajo', 'buscar_reemplazar'),
    ('en esta fila que estoy viendo el teléfono está mal y quiero corregirlo ahí mismo', 'trabajo', 'modificar_unico_valor'),
    ('cuando falte la provincia quiero que se copie la de la fila anterior', 'trabajo', 'rellenar_vacios'),
    ('quiero todos los apellidos en letras grandes para el listado del almacén', 'trabajo', 'mayusculas'),
    ('para cruzar dos listados necesito los nombres sin tildes pero conservando la ñ', 'trabajo', 'quitar_acentos'),
    ('descarta las líneas donde la fecha no encaja como fecha de verdad', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame qué líneas apartaste por error y por qué motivo cada una', 'trabajo', 'ver_filas_con_errores'),
    ('revisa si cada código postal viene con el formato que toca', 'trabajo', 'comprobar_datos'),
    ('comprueba mis reglas: importe obligatorio y nunca por encima del tope que fijé', 'trabajo', 'comprobar_calidad'),
    ('junta los pedidos con los datos de clientes por el código común aunque se repitan filas', 'trabajo', 'unir_tablas'),
    ('trae el nombre del proveedor desde su lista usando su código, sin que se me multipliquen los pedidos', 'trabajo', 'buscar_en_otra'),
    ('los nombres de empresas no coinciden exactos entre listas, propón la pareja más parecida con su porcentaje de parecido', "r", 'buscar_parecidos'),
    ('para cada venta trae el precio que valía el día de esa venta desde la tabla de precios', 'trabajo', 'valor_vigente_fecha'),
    ('qué facturas del banco no aparecen en mi lista de facturas emitidas', 'trabajo', 'filas_sin_pareja'),
    ('combina cada tienda con cada mes para ver qué cierres deberían existir', 'trabajo', 'generar_esperadas'),
    ('pon los pedidos de enero debajo de los de febrero en una sola lista', 'trabajo', 'apilar'),
    ('pasa estos registros al formato de la asesoría encajando cada campo donde le toca', 'trabajo', 'mapear'),
    ('crea una columna nueva multiplicando precio por cantidad en cada fila', 'trabajo', 'calculadora'),
    ('crea una columna que diga urgente si el plazo es corto y normal si no', 'trabajo', 'columna_segun_condicion'),
    ('añade una columna que ponga el mismo almacén en todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('junta nombre y apellidos en una sola columna con un espacio en medio', 'trabajo', 'unir_columnas'),
    ('parte la columna de calle y número por la coma en dos columnas', 'trabajo', 'dividir_columna'),
    ('de cada referencia quiero quedarme solo con los tres primeros caracteres', 'trabajo', 'parte_texto'),
    ('de la fecha de alta saca solo el mes en una columna nueva', 'trabajo', 'sacar_parte_fecha'),
    ('cuenta cuántos días hay entre la fecha de pedido y la de entrega', "r", 'calcular_fechas'),
    ('cambia el estado buscando cada pedido por su número estable, no por la fila que veo', 'trabajo', 'modificar_valor'),
    ('ajusta cada precio a céntimos, sin más decimales', 'trabajo', 'redondear'),
    ('enumera los renglones del listado desde el primero en adelante', 'trabajo', 'numerar_filas'),
    ('convierte el peso de los sacos, que viene en kilos, a gramos', 'trabajo', 'convertir_unidades'),
    ('quédate con estas columnas, en este orden y con estos nombres nuevos', 'trabajo', 'seleccionar_renombrar'),
    ('borra la columna de notas internas sin tocar ninguna fila', 'trabajo', 'eliminar_columna'),
    ('coloca primero los pedidos nuevos y al final los viejos', 'trabajo', 'ordenar'),
    ('las ventas de cada mes están en columnas separadas y quiero una fila por mes', 'trabajo', 'columnas_a_filas'),
    ('convierte los valores de sede en columnas nuevas con el total vendido en cada una', 'trabajo', 'filas_a_columnas'),
    ('quédate solo con las diez primeras filas de la lista ya ordenada', 'trabajo', 'tomar_muestra'),
    ('duplica esta lista para probar otra vía conservando intacta la de partida', 'trabajo', 'duplicar_tabla'),
    ('total vendido este trimestre separado por sede', 'trabajo', 'agrupar_resumir'),
    ('tengo fotos repetidas de la ficha y quiero una fila por cada versión con desde cuándo hasta cuándo valió', "r", 'historico_cambios'),
    ('busca reservas del mismo piso que se pisan en fechas', "r", 'detectar_solapes'),
    ('reparte el gasto común entre los pisos según los metros de cada uno', "r", 'repartir_total'),
    ('añade a cada mes el acumulado del año y la media de los últimos meses', "r", 'acumulado_media_movil'),
    ('de cada cliente déjame solo su pedido más reciente', 'trabajo', 'ultima_fila_grupo'),
    ('compara lo que debería haber en caja con lo contado y dime si cuadra dentro de mi margen', "r", 'comparar_cantidades'),
    ('dime cuántos días quedan para que venza cada póliza y su estado', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador calcula lo consumido entre una lectura y la siguiente', "r", 'consumo_entre_lecturas'),
    ('repite los mismos pasos de cierre igual para cada portal de la comunidad', 'trabajo', 'repetir_por_cada'),
    ('genera una tabla con todos los días del año marcando mis festivos', 'trabajo', 'crear_calendario'),
    ('marca cada venta según si ese día era laborable o festivo en mi calendario', 'trabajo', 'aplicar_calendario'),
    ('suma lo que cuesta cada plato contando también sus subrecetas', "r", 'coste_receta_producto'),
    ('con la lista de materiales y lo que hay en almacén dime qué hay que fabricar o comprar', "r", 'necesidades_fabricar_comprar'),
    ('saca la ruta y el nivel de cada persona en el organigrama con los totales que cuelgan de ella', "r", 'organigrama_categorias'),
    ('tengo un trozo de Python mío y quiero usarlo como paso de transformación', 'trabajo', 'mi_codigo_python'),
    ('elige la tabla de salida con la que voy a trabajar en el banco de cálculo', 'r', 'elegir_tabla'),
    ('por cada sede quiero la media de ticket y la mediana', 'r', 'agrupar_resumir'),
    ('resume la columna de importes con su media, mediana, dispersión y valores raros', 'r', 'descriptivos'),
    ('en caja, qué peso tiene cada manera de pagar sobre el conjunto de cobros', 'r', 'frecuencias'),
    ('en las respuestas abiertas qué palabras se repiten más y en cuántas respuestas sale cada una', 'r', 'palabras_repetidas'),
    ('comprueba si la proporción de clientes que repiten encaja con el 30 por ciento que esperaba', 'r', 'variante_binomial'),
    ('entre qué valores estará de verdad la proporción de clientes satisfechos', 'r', 'variante_intervalo_proporcion'),
    ('difieren de verdad las ventas de las tiendas con escaparate nuevo frente a las demás', 'r', 'comparar_grupos'),
    ('tengo cuatro turnos y quiero saber si alguno difiere y qué parejas difieren', 'r', 'variante_anova'),
    ('a los mismos alumnos les medí antes y después del curso, cuánto cambiaron', 'r', 'variante_pareadas'),
    ('quiero contrastar mis plazos reales de reparto contra la meta de dos días que fijé', 'r', 'variante_una_muestra'),
    ('son los dos proveedores iguales a efectos prácticos dentro del margen que acepto', 'r', 'variante_tost'),
    ('compara los grupos teniendo en cuenta también la antigüedad que influye', 'r', 'variante_ancova'),
    ('difieren los grupos en el conjunto de medidas a la vez, no solo en una', 'r', 'variante_manova'),
    ('en los mismos clientes, cambió la proporción de los que dicen sí antes y después', 'r', 'variante_mcnemar'),
    ('cuántos casos necesito recoger para detectar una mejora que me importa', 'r', 'variante_potencia'),
    ('cruza canal de venta con devolución sí o no y dime si dependen una de otra', 'r', 'contingencia'),
    ('qué versión de la página convierte más, la A o la B, en proporción de compras', 'r', 'variante_ab'),
    ('suben y bajan a la vez la temperatura y las ventas de helados, y cuánto', 'r', 'correlacion'),
    ('cuánto explica cada cosa, precio, publicidad y día, de las ventas que quiero entender', 'r', 'regresion'),
    ('qué tan bien separa mi puntuación de riesgo al que impaga del que no, y con qué corte', 'r', 'curva_roc'),
    ('la formación mejora ventas porque antes sube la confianza, quiero medir ese camino indirecto', 'r', 'mediacion'),
    ('qué hace probable que un cliente diga sí según sus demás datos', 'r', 'variante_logistica'),
    ('cuántas averías por mes caben esperar según la edad de la máquina', 'r', 'variante_poisson'),
    ('la relación entre precio y ventas cambia según la zona de la tienda', 'r', 'variante_moderacion'),
    ('con las ventas mes a mes prevé los próximos meses con su margen, tendencia y estacionalidad', 'r', 'serie_temporal'),
    ('haz la previsión de la serie con ARIMA, su intervalo y el diagnóstico de residuos', 'r', 'variante_arima'),
    ('dibuja un gráfico de diagnóstico con dispersión y recta, residuos e histograma', 'r', 'grafico_investigacion'),
    ('quiero meter mi propio código en R sobre estos datos', 'r', 'mi_codigo_r'),
    ('resume las preguntas del cuestionario en factores con análisis factorial', 'r', 'comodin_factorial'),
    ('compara con factor de Bayes cuál de las dos hipótesis encaja mejor', 'r', 'comodin_bayes'),
    ('pinta en un mapa de provincias dónde vendemos más y dónde menos', 'r', 'comodin_mapa'),
    ('dibuja un gráfico de barras de ventas por mes para presentarlo', 'r', 'grafico'),
    ('escribe el texto del informe con huecos que se rellenen con mis cifras', 'r', 'texto_huecos'),
    ('compara los grupos teniendo en cuenta la tienda de la que viene cada fila, grupos dentro de grupos', 'r', 'mixtos'),
    ('agrupa los clientes parecidos en segmentos sin que yo les ponga nombre', 'r', 'clustering'),
    ('saca reglas sí o no que predigan la baja, con su acierto en datos no usados', 'r', 'arbol_decision'),
    ('predice la baja con bosque aleatorio y su acierto fuera de muestra', 'r', 'variante_random_forest'),
    ('resume muchas columnas de la encuesta en pocas componentes que recojan la variación', 'r', 'pca'),
    ('las preguntas de mi escala miden todas lo mismo, es fiable', 'r', 'mide_bien'),
    ('concuerdan las mediciones repetidas de los dos jueces entre sí', 'r', 'variante_icc'),
    ('concuerdan los dos métodos de medición comparando su diferencia con su media', 'r', 'variante_bland_altman'),
    ('tiempo que aguanta un socio antes de irse, sin olvidar a los que aún siguen', 'r', 'supervivencia'),
    ('la llenadora se mantiene bajo control y dentro de los límites permitidos', 'r', 'control_proceso'),
    ('el primer dígito de los importes sigue el patrón natural que debería', 'r', 'benford'),
    ('cuántas facturas tengo que revisar en la auditoría y qué concluyo de los errores', 'r', 'muestra_auditoria'),
    ('combina los resultados de varios estudios en una cifra común con su error', 'r', 'meta_analisis'),
    ('quién se relaciona con quién en la red de contactos y cuánto', 'r', 'red_relaciones'),
    ('por cada día de la semana cuántas entregas hubo', 'trabajo', 'agrupar_resumir'),
    ('por cada comercial suma los importes cobrados', 'trabajo', 'agrupar_resumir'),
    ('por cada sede cuál fue la venta más pequeña', 'trabajo', 'agrupar_resumir'),
    ('por cada sede cuál fue la venta más grande', 'trabajo', 'agrupar_resumir'),
    ('por cada tienda cuántos clientes distintos compraron', 'trabajo', 'agrupar_resumir'),
    ('por cada pedido junta las notas de sus líneas en una sola celda', 'trabajo', 'agrupar_resumir'),
    ('agrupando por cliente, el primer valor de importe del grupo', 'trabajo', 'agrupar_resumir'),
    ('agrupando por cliente, el último valor de importe del grupo', 'trabajo', 'agrupar_resumir'),
    ('por cada día de la semana la media de entregas', 'r', 'agrupar_resumir'),
    ('por cada sede la mediana del ticket', 'r', 'agrupar_resumir'),
    ('por cada sede el percentil 25 del tiempo de entrega', 'r', 'agrupar_resumir'),
    ('por cada sede el percentil 75 del tiempo de entrega', 'r', 'agrupar_resumir'),
    ('por cada ruta el percentil 90 de los días de tránsito', 'r', 'agrupar_resumir'),
    ('por cada sede la media de precio ponderada por unidades vendidas', 'r', 'agrupar_resumir'),
    ('por cada sede los gastos como porcentaje de las ventas', 'r', 'agrupar_resumir'),
    ('por cada sede qué porcentaje del total de ventas representa', 'r', 'agrupar_resumir'),
    ('no quiero filtrar filas, quiero saber si dos grupos difieren de verdad', 'r', 'comparar_grupos'),
    ('no quiero comparar grupos, quiero quedarme solo con las filas de este mes', 'trabajo', 'filtrar'),
    ('quiero prever las ventas del mes que viene con margen, no quiero ordenar filas', 'r', 'serie_temporal'),
    ('quiero ordenar los pedidos por fecha, no quiero prever una serie en el tiempo', 'trabajo', 'ordenar'),
    ('no quiero quitar repetidos, quiero agrupar clientes parecidos en segmentos', 'r', 'clustering'),
    ('no quiero segmentar filas parecidas, quiero quitar las filas repetidas exactas', 'trabajo', 'quitar_duplicados'),
    ('quiero contar palabras repetidas en las reseñas, no quiero buscar y reemplazar texto', 'r', 'palabras_repetidas'),
    ('quiero buscar y reemplazar la calle vieja, no quiero contar palabras repetidas', 'trabajo', 'buscar_reemplazar'),
    ('no quiero comprobar calidad con mis reglas, quiero comprobar si el proceso está estable', 'r', 'control_proceso'),
    ('no quiero comprobar la estabilidad de un proceso, quiero comprobar mis reglas de calidad obligatorias y rangos', 'trabajo', 'comprobar_calidad'),
    ('no quiero ver filas con errores, quiero quitar las filas con errores de tipo', 'trabajo', 'quitar_filas_con_errores'),
    ('no quiero quitar filas con errores, quiero ver las filas con errores y su motivo', 'trabajo', 'ver_filas_con_errores'),
    ('crea una columna con el importe de cada fila multiplicando unidades por precio', 'trabajo', 'calculadora'),
    ('en cada fila calcula el margen dividiendo beneficio entre ventas', 'trabajo', 'calculadora'),
    ('añade una columna que sea el total con IVA aplicando el porcentaje a cada importe', 'trabajo', 'calculadora'),
    ('columna nueva fila a fila con la diferencia entre precio de venta y coste', 'trabajo', 'calculadora'),
    ('calcula en cada pedido los kilos por caja dividiendo peso entre cajas', 'trabajo', 'calculadora'),
    ('no quiero la calculadora, quiero filtrar solo los pedidos pagados', 'trabajo', 'filtrar'),
    ('quiero ordenar por importe, no quiero la calculadora', 'trabajo', 'ordenar'),
    ('no quiero filtrar filas, quiero una columna calculada con precio por cantidad en cada fila', 'trabajo', 'calculadora'),
    ('quiero una columna calculada dividiendo ventas entre visitas en cada fila, no quiero comparar grupos', 'trabajo', 'calculadora'),
]

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: negacion del sintagma nombrado (comprobar
# calidad frente a proceso estable, ver errores frente a
# quitarlas), corregir celdas, traer/borrar, frecuencias
# y ratio con negacion al hueco, con vecinos.
FRASES_NUEVAS_23 = [
    ('nada de revisar mis reglas de calidad quiero saber si el proceso de envasado se mantiene estable', 'r', 'control_proceso'),
    ('quiero comprobar si la linea de llenado esta estable no quiero comprobar la calidad con reglas', 'r', 'control_proceso'),
    ('sin mirar las filas erroneas quitame las lineas con errores de formato', 'trabajo', 'quitar_filas_con_errores'),
    ('quitame de la tabla las filas que traen errores no me las ensenes', 'trabajo', 'quitar_filas_con_errores'),
    ('ensename las filas erroneas con su motivo no las quites', 'trabajo', 'ver_filas_con_errores'),
    ('comprobar mis reglas obligatorias sin mirar la estabilidad del proceso', 'trabajo', 'comprobar_calidad'),
    ('esta celda que tengo delante trae el correo mal escrito y quiero arreglarla en el sitio', 'trabajo', 'modificar_unico_valor'),
    ('corregir el dato de esta fila que estoy mirando porque viene equivocado', 'trabajo', 'modificar_unico_valor'),
    ('actualiza la direccion localizando al socio por su clave permanente', 'trabajo', 'modificar_valor'),
    ('cambiar el telefono buscando por el identificador fijo de cada cliente', 'trabajo', 'modificar_valor'),
    ('traele a cada factura la tarifa vigente cuando se emitio desde la lista de tarifas', 'trabajo', 'valor_vigente_fecha'),
    ('para cada reserva trae el precio vigente en su fecha de entrada desde la tabla de temporadas', 'trabajo', 'valor_vigente_fecha'),
    ('elimina la columna de comentarios internos dejando todas las filas como estan', 'trabajo', 'eliminar_columna'),
    ('fuera la columna del codigo antiguo sin borrar ni una fila', 'trabajo', 'eliminar_columna'),
    ('que peso tiene cada estado de pedido dentro del conjunto de pedidos', 'r', 'frecuencias'),
    ('en el almacen que proporcion del conjunto supone cada tipo de bulto', 'r', 'frecuencias'),
    ('columna nueva en cada linea dividiendo el importe entre las unidades sin comparar grupos', 'trabajo', 'calculadora'),
    ('no quiero comparar grupos quiero una columna calculada restando el coste del precio en cada fila', 'trabajo', 'calculadora'),
    ('columna que ponga caro si el precio pasa de cien y barato si no sin comparar grupos', 'trabajo', 'columna_segun_condicion'),
    ('columna con la misma sede en todas las filas no quiero comparar grupos', 'trabajo', 'columna_valor_fijo'),
    ('separa la columna de poblacion y codigo postal por el guion en dos columnas', 'trabajo', 'dividir_columna'),
    ('fuera los renglones en blanco de la hoja de pedidos', 'trabajo', 'quitar_filas_vacias'),
    ('dias transcurridos desde el alta hasta la baja de cada socio', "r", 'calcular_fechas'),
    ('repite el cierre mensual igual para cada comunidad de vecinos', 'trabajo', 'repetir_por_cada'),
    ('total cobrado por cada delegacion este trimestre', 'trabajo', 'agrupar_resumir'),
    ('la mediana del importe por cada delegacion', 'r', 'agrupar_resumir'),
    ('revisar el formato de cada codigo postal de la lista', 'trabajo', 'comprobar_datos'),
    ('no quiero ordenar la lista quiero quedarme solo con los pedidos de hoy', 'trabajo', 'filtrar'),
    ('sin filtrar nada ordena los pedidos por importe', 'trabajo', 'ordenar'),
    ('que palabras salen mas en las resenas de la tienda', 'r', 'palabras_repetidas'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_21():
    assert len(FRASES_26) == 143
    assert len(FRASES_NUEVAS_23) == 30
    for tarea, banco, pieza in FRASES_26 + FRASES_NUEVAS_23:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion apaga el sintagma nombrado sin explicacion
    # que nombre lo negado, y la calculadora
    # aterriza en Trabajo: condicion y valor fijo ganan
    # siempre al hueco y a grafico.
    assert resolver_intencion('a que hora sale el tren '
                              'para cordoba') == []
    assert resolver_intencion('donde compro pan un domingo '
                              'por la tarde') == []
    assert resolver_intencion('kkjj hhgg ffdd') == []
    destino = resolver_intencion(
        "no quiero comprobar calidad con mis reglas, "
        "quiero comprobar si el proceso esta estable")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "control_proceso")
    assert "reglas" not in destino["porque"].lower()
    destino = resolver_intencion(
        "no quiero ver filas con errores, quiero quitar "
        "las filas con errores de tipo")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "quitar_filas_con_errores")
    destino = resolver_intencion(
        "quiero una columna calculada dividiendo ventas "
        "entre visitas en cada fila, no quiero comparar "
        "grupos")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # La linea «Sugerida» del banco R no cita la consulta
    # literal: lo negado no se reproduce como destino.
    # Chips de familia R visibles tras recargar tambien sin
    # salidas: pintarBanco pinta los grupos antes de salir
    # por sin_salidas, sin esperar a teclear una busqueda.

# Frases en llano (156 consultas en
# llano, ): negaciones con
# calificador, preparacion sin respuesta o en destino
# equivocado, filas a columnas frente al hueco,
# solapes R y hueco con negacion. Banco de hoy: las
# piezas con banco final en R aterrizan en Trabajo.
FRASES_27 = [
    ('déjame únicamente los albaranes de marzo que sigan sin cobrar', 'trabajo', 'filtrar'),
    ('si una factura aparece dos veces tal cual, deja una sola copia', 'trabajo', 'quitar_duplicados'),
    ('borra las líneas que vienen completamente en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('aparta cualquier pedido sin teléfono o sin dirección de entrega', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('las cantidades llegan como texto; conviértelas para poder operar con ellas como cifras', 'trabajo', 'cambiar_tipo'),
    ('en los nombres sobran espacios al empezar y entre términos; déjalos presentables', 'trabajo', 'recortar_espacios'),
    ('sustituye en toda la hoja la expresión Sevilla capital por Sevilla a secas', 'trabajo', 'buscar_reemplazar'),
    ('esta celda concreta del cliente 14 está mal, corrígela a mano viéndola', 'trabajo', 'modificar_unico_valor'),
    ('cuando falte la provincia, pon la misma que trae la fila de arriba', 'trabajo', 'rellenar_vacios'),
    ('pasa los apellidos a mayúsculas para que queden uniformes', 'trabajo', 'mayusculas'),
    ('quita las tildes de los nombres para poder cruzarlos con otra lista, pero deja la ñ', 'trabajo', 'quitar_acentos'),
    ('descarta las filas cuyo importe no encaja como cifra', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame las filas apartadas y por qué motivo se apartó cada una', 'trabajo', 'ver_filas_con_errores'),
    ('verifica el formato: fechas como fechas y cantidades como cifras, columna a columna', 'trabajo', 'comprobar_datos'),
    ('comprueba mis reglas: el código es obligatorio y el descuento no puede pasar del 30', 'trabajo', 'comprobar_calidad'),
    ('completa cada pedido con la ficha de su cliente por el código compartido, aunque salgan filas repetidas', 'trabajo', 'unir_tablas'),
    ('trae el teléfono desde la agenda por el código, sin duplicar ningún pedido', 'trabajo', 'buscar_en_otra'),
    ('los nombres de empresa no coinciden exactos, sugiere el emparejamiento más cercano indicando el tanto por ciento de parecido', "r", 'buscar_parecidos'),
    ('en cada factura, incorpora el precio que regía en su fecha de emisión', 'trabajo', 'valor_vigente_fecha'),
    ('conserva únicamente clientes ausentes del registro de cobros', 'trabajo', 'filas_sin_pareja'),
    ('genera la rejilla completa de tienda por mes que tendría que haber', 'trabajo', 'generar_esperadas'),
    ('apila enero y febrero: una única tabla con los pedidos de ambos meses', 'trabajo', 'apilar'),
    ('traslada estas líneas a la plantilla bancaria, cada dato en su casilla correspondiente', 'trabajo', 'mapear'),
    ('marca cada día como laborable o festivo según nuestro calendario', 'trabajo', 'aplicar_calendario'),
    ('nueva columna por línea: precio menos coste, el margen resultante', 'trabajo', 'calculadora'),
    ('columna de aviso: urgente cuando falten menos de tres días; en caso contrario, normal', 'trabajo', 'columna_segun_condicion'),
    ('suma una columna constante con el año 2026 repetido', 'trabajo', 'columna_valor_fijo'),
    ('fusiona nombre y apellidos dejando un espacio entre ambos', 'trabajo', 'unir_columnas'),
    ('separa ciudad y código postal, que vienen juntos, en columnas distintas', 'trabajo', 'dividir_columna'),
    ('recorta la referencia a sus cuatro letras iniciales', 'trabajo', 'parte_texto'),
    ('extrae mes y año de cada factura hacia columnas aparte', 'trabajo', 'sacar_parte_fecha'),
    ('plazo en días entre pedido y entrega para cada encargo', "r", 'calcular_fechas'),
    ('modifica al cliente localizándolo por su código permanente, sin tocar la casilla visible', 'trabajo', 'modificar_valor'),
    ('deja los importes con dos decimales redondeados', 'trabajo', 'redondear'),
    ('pon un número correlativo 1, 2, 3 al principio de cada fila', 'trabajo', 'numerar_filas'),
    ('convierte el peso de kilogramos a gramos', 'trabajo', 'convertir_unidades'),
    ('quédate con tres columnas, en este orden y con nombres nuevos', 'trabajo', 'seleccionar_renombrar'),
    ('quita la columna de notas internas, las filas se quedan igual', 'trabajo', 'eliminar_columna'),
    ('coloca primero el pedido más nuevo y al final el más viejo', 'trabajo', 'ordenar'),
    ('las columnas de enero, febrero y marzo deben convertirse en filas, una por mes', 'trabajo', 'columnas_a_filas'),
    ('convierte cada sede en una columna nueva sumando sus ventas', 'trabajo', 'filas_a_columnas'),
    ('quédate solo con las primeras veinte filas de la tabla', 'trabajo', 'tomar_muestra'),
    ('clona la tabla y trabajo sobre la copia, original intacta', 'trabajo', 'duplicar_tabla'),
    ('suma lo vendido por cada comercial', 'trabajo', 'agrupar_resumir'),
    ('con las fotos repetidas de clientes, reconstruye qué versión valía desde cuándo hasta cuándo', "r", 'historico_cambios'),
    ('localiza estancias del mismo apartamento cuyas fechas se solapan', "r", 'detectar_solapes'),
    ('reparte el gasto común entre tiendas según el peso de cada una', "r", 'repartir_total'),
    ('en cada mes añade ventas acumuladas y promedio móvil trimestral', "r", 'acumulado_media_movil'),
    ('deja solo la última compra de cada cliente', 'trabajo', 'ultima_fila_grupo'),
    ('compara lo esperado en caja con lo contado y di si cuadra dentro de un euro', "r", 'comparar_cantidades'),
    ('para cada póliza, días restantes hasta vencer y situación actual', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador, calcula cuánto se consumió en cada periodo', "r", 'consumo_entre_lecturas'),
    ('repite estos mismos pasos igual para cada portal de la comunidad', 'trabajo', 'repetir_por_cada'),
    ('genera una tabla de calendario con nuestros festivos', 'trabajo', 'crear_calendario'),
    ('suma todo lo que cuesta un plato contando sus subrecetas', "r", 'coste_receta_producto'),
    ('explota la lista de materiales y descuenta el almacén para saber qué fabricar y comprar', "r", 'necesidades_fabricar_comprar'),
    ('de cada categoría quiero su camino, su profundidad y lo que suma por debajo', "r", 'organigrama_categorias'),
    ('quiero escribir mi propia transformación en Python, de datos a resultado', 'trabajo', 'mi_codigo_python'),
    ('parte de la salida de ventas limpias para empezar el análisis', 'r', 'elegir_tabla'),
    ('por cada sede, dime la mediana del ticket', 'r', 'agrupar_resumir'),
    ('resume la columna de importes con media, mediana, dispersión y cuartiles', 'r', 'descriptivos'),
    ('para cada canal de venta, su número de pedidos y su peso sobre el conjunto', 'r', 'frecuencias'),
    ('tengo muchas columnas de medidas, resúmelas en pocas componentes que recojan la variación', 'r', 'pca'),
    ('fusiona varios estudios en una estimación única acompañada de su error', 'r', 'meta_analisis'),
    ('la proporción de devoluciones observada encaja con el 5 por ciento que esperábamos', 'r', 'variante_binomial'),
    ('intervalo plausible para la proporción real de clientes repetidores', 'r', 'variante_intervalo_proporcion'),
    ('las preguntas de la encuesta, resúmelas en factores latentes', 'r', 'comodin_factorial'),
    ('el llenado, ¿se mantiene estable y dentro de tolerancia?', 'r', 'control_proceso'),
    ('los importes, ¿siguen Benford en su primer dígito?', 'r', 'benford'),
    ('tamaño de la muestra a revisar en auditoría y conclusión según fallos hallados', 'r', 'muestra_auditoria'),
    ('cruza canal con devuelto sí o no y contrasta si dependen', 'r', 'contingencia'),
    ('suben a la vez las visitas y las ventas, y cuánto se relacionan', 'r', 'correlacion'),
    ('explica las ventas con precio, visitas y publicidad, cuánto aporta cada una', 'r', 'regresion'),
    ('el efecto de la publicidad sobre ventas pasa a través de las visitas', 'r', 'mediacion'),
    ('quién se relaciona con quién entre proveedores y cuánto, según los movimientos', 'r', 'red_relaciones'),
    ('factores que empujan a comprar o no comprar, probabilidad incluida', 'r', 'variante_logistica'),
    ('explica cuántas llamadas llegan por hora según el turno y el día', 'r', 'variante_poisson'),
    ('¿depende de la sede cómo afectan los precios a las ventas?', 'r', 'variante_moderacion'),
    ('capacidad de mi nota de riesgo para distinguir impago, y umbral recomendado', 'r', 'curva_roc'),
    ('proyección de ventas futuras recogiendo tendencia y temporada, con su margen', 'r', 'serie_temporal'),
    ('predice con reglas de sí o no quién devolverá, con acierto en datos no usados', 'r', 'arbol_decision'),
    ('tiempo hasta la baja del cliente, sin olvidar a quienes continúan', 'r', 'supervivencia'),
    ('anticipa bajas con un bosque de árboles y validación fuera de muestra', 'r', 'variante_random_forest'),
    ('modelo ARIMA para la serie: pronóstico, intervalo y revisión de residuos', 'r', 'variante_arima'),
    ('difieren de verdad las ventas de las dos sedes, con supuestos comprobados', 'r', 'comparar_grupos'),
    ('compara tratamientos teniendo en cuenta la tienda de cada fila, grupos dentro de grupos', 'r', 'mixtos'),
    ('fiabilidad de mi cuestionario de satisfacción: ¿miden lo mismo sus ítems?', 'r', 'mide_bien'),
    ('compara más de dos grupos a la vez y di qué pares difieren, ANOVA', 'r', 'variante_anova'),
    ('mismos clientes medidos antes y después: magnitud del cambio', 'r', 'variante_pareadas'),
    ('mis valores se apartan de la referencia de 100 que tengo fijada', 'r', 'variante_una_muestra'),
    ('comprueba si los dos grupos son equivalentes a efectos prácticos dentro de mi margen', 'r', 'variante_tost'),
    ('compara sedes ajustando por el tamaño de cada tienda, ANCOVA', 'r', 'variante_ancova'),
    ('diferencias entre grupos considerando varias medidas juntas, MANOVA', 'r', 'variante_manova'),
    ('acuerdo entre dos evaluadores que puntúan igual, ICC', 'r', 'variante_icc'),
    ('dos métodos miden lo mismo, concuerdan, Bland-Altman diferencia contra media', 'r', 'variante_bland_altman'),
    ('versión A frente a B: cuál convierte mejor y cuánto difieren sus tasas', 'r', 'variante_ab'),
    ('mismos casos, sí antes frente a sí después, McNemar', 'r', 'variante_mcnemar'),
    ('tamaño muestral para detectar el efecto que me interesa, potencia', 'r', 'variante_potencia'),
    ('evidencia a favor de cada explicación mediante factor de Bayes', 'r', 'comodin_bayes'),
    ('segmenta la clientela por parecido, sin etiquetas automáticas', 'r', 'clustering'),
    ('términos más frecuentes en comentarios abiertos y respuestas que los contienen', 'r', 'palabras_repetidas'),
    ('gráfica diagnóstica: residuos e histograma para revisar el ajuste', 'r', 'grafico_investigacion'),
    ('barras mensuales de ventas listas para presentar', 'r', 'grafico'),
    ('redacta una frase plantilla cuyos huecos se completen con mis números', 'r', 'texto_huecos'),
    ('mapa provincial coloreado según ventas', 'r', 'comodin_mapa'),
    ('quiero escribir mi propio código R desde cero, de datos a resultado', 'r', 'mi_codigo_r'),
    ('por cada sede, cuenta cuántos pedidos hubo', 'trabajo', 'agrupar_resumir'),
    ('por cada mes, suma el importe facturado', 'trabajo', 'agrupar_resumir'),
    ('precio mínimo cobrado por producto', 'trabajo', 'agrupar_resumir'),
    ('venta máxima alcanzada por cada comercial', 'trabajo', 'agrupar_resumir'),
    ('clientes únicos que compraron en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('por cada pedido, junta los nombres de sus artículos en una sola celda', 'trabajo', 'agrupar_resumir'),
    ('por cada cliente, su primer valor de compra registrado en el grupo', 'trabajo', 'agrupar_resumir'),
    ('por cada cliente, el último valor que aparece en su grupo', 'trabajo', 'agrupar_resumir'),
    ('ticket por sede en promedio', 'r', 'agrupar_resumir'),
    ('por cada canal, la mediana del importe', 'r', 'agrupar_resumir'),
    ('por cada sede, el percentil 25 del gasto', 'r', 'agrupar_resumir'),
    ('por cada tienda, el percentil 75 del ticket', 'r', 'agrupar_resumir'),
    ('por cada canal, el percentil 90 del tiempo de entrega', 'r', 'agrupar_resumir'),
    ('por cada producto, el precio medio ponderado por las unidades vendidas', 'r', 'agrupar_resumir'),
    ('por cada sede, las devoluciones como porcentaje de sus ventas', 'r', 'agrupar_resumir'),
    ('por cada canal, qué porcentaje del total de ventas representa', 'r', 'agrupar_resumir'),
    ('no quiero filtrar filas, quiero quitar los repetidos exactos', 'trabajo', 'quitar_duplicados'),
    ('quiero ordenar por fecha, no filtrar filas', 'trabajo', 'ordenar'),
    ('no quiero comparar grupos, quiero medir la relación entre visitas y ventas', 'r', 'correlacion'),
    ('quiero prever la serie de ventas, no comparar grupos', 'r', 'serie_temporal'),
    ('no quiero agrupar sumando por sede, quiero la mediana por sede', 'r', 'agrupar_resumir'),
    ('no quiero la mediana por sede, quiero sumar las ventas por sede', 'trabajo', 'agrupar_resumir'),
    ('no quiero comprobar calidad, quiero comprobar si el proceso está estable', 'r', 'control_proceso'),
    ('quiero comprobar la estabilidad del proceso, no comprobar calidad', 'r', 'control_proceso'),
    ('nada de enseñarme las líneas erróneas: elimínalas directamente', 'trabajo', 'quitar_filas_con_errores'),
    ('quiero ver las filas con errores, no quitarlas', 'trabajo', 'ver_filas_con_errores'),
    ('no quiero corregir la celda que veo, quiero cambiar el valor buscándolo por su clave estable', 'trabajo', 'modificar_valor'),
    ('quiero corregir esta celda concreta que estoy viendo, no cambiarlo por clave estable', 'trabajo', 'modificar_unico_valor'),
    ('no quiero unir dos tablas, quiero traer el valor vigente en la fecha de cada factura', 'trabajo', 'valor_vigente_fecha'),
    ('no quiero eliminar filas, quiero eliminar la columna de notas', 'trabajo', 'eliminar_columna'),
    ('no quiero comparar grupos, quiero el peso de cada categoría en el total por grupo', 'r', 'agrupar_resumir'),
    ('no quiero el gráfico de diagnóstico, quiero un gráfico de barras para presentar', 'r', 'grafico'),
    ('quiero el gráfico de diagnóstico con residuos, no el gráfico de presentación', 'r', 'grafico_investigacion'),
    ('no quiero mi código Python, quiero mi código R', 'r', 'mi_codigo_r'),
    ('quiero mi código Python, no mi código R', 'trabajo', 'mi_codigo_python'),
    ('no quiero contar palabras repetidas, quiero contar cuántas veces sale cada canal con su proporción', 'r', 'frecuencias'),
    ('no quiero la media por sede, quiero contar los pedidos por sede', 'trabajo', 'agrupar_resumir'),
    ('quiero la media por sede, no contar los pedidos por sede', 'r', 'agrupar_resumir'),
    ('no me pongas a segmentar clientes parecidos; dime si difieren las dos sedes', 'r', 'comparar_grupos'),
    ('sin ordenar nada: déjame solo las facturas sin cobrar', 'trabajo', 'filtrar'),
    ('crea una columna con el ratio de cada fila dividiendo ventas entre visitas', 'trabajo', 'calculadora'),
    ('columna nueva con precio por cantidad en cada línea', 'trabajo', 'calculadora'),
    ('quiero el importe por unidad en cada fila, ventas dividido entre unidades', 'trabajo', 'calculadora'),
    ('no quiero comparar grupos, quiero el ratio fila a fila de ventas entre visitas', 'trabajo', 'calculadora'),
    ('no quiero agrupar por sede, quiero una columna calculada fila a fila con el margen', 'trabajo', 'calculadora'),
    ('no quiero una columna calculada fila a fila, quiero sumar las ventas por sede', 'trabajo', 'agrupar_resumir'),
    ('quiero comparar grupos, no un ratio fila a fila', 'r', 'comparar_grupos'),
    ('no quiero el ratio por fila, quiero la mediana por sede', 'r', 'agrupar_resumir'),
    ('quiero una columna según condición con urgente o normal, no una fórmula libre', 'trabajo', 'columna_segun_condicion'),
    ('no quiero redondear, quiero una columna con el cociente de cada fila', 'trabajo', 'calculadora'),
]

# Frases nuevas, sin ajustar a ellas: el mapa antes
# de ajustar: negacion del sintagma calificado (grafico
# y codigo), cociente con negacion, preparacion en
# llano, destino por oficio, forma y solapes R, con
# vecinos que no deben cambiar.
FRASES_NUEVAS_24 = [
    ('nada de dibujo para diagnosticar residuos quiero barras mensuales para la reunion', 'r', 'grafico'),
    ('quiero el dibujo de diagnostico con residuos nada de barras para presentar', 'r', 'grafico_investigacion'),
    ('no escribo en python quiero escribir mi codigo en r', 'r', 'mi_codigo_r'),
    ('mi codigo en python si en r no', 'trabajo', 'mi_codigo_python'),
    ('quiero comparar las dos sedes nada de cociente por fila', 'r', 'comparar_grupos'),
    ('sin redondear decimales columna con el cociente en cada registro', 'trabajo', 'calculadora'),
    ('no quiero la mediana por tienda quiero el cociente de cada fila', 'trabajo', 'calculadora'),
    ('quedate con los socios que no figuran en el registro de cuotas', 'trabajo', 'filas_sin_pareja'),
    ('pasa mis filas a la plantilla que pide la gestoria poniendo cada dato en su casilla', 'trabajo', 'mapear'),
    ('anade una columna constante con el ejercicio 2027 en todas', 'trabajo', 'columna_valor_fijo'),
    ('de la matricula quedate con las tres primeras letras', 'trabajo', 'parte_texto'),
    ('cuantos socios distintos compraron en cada delegacion', 'trabajo', 'agrupar_resumir'),
    ('los importes vienen como texto pasalos a cifras para operar', 'trabajo', 'cambiar_tipo'),
    ('completa cada albaran con los datos de su proveedor por el codigo aunque se dupliquen filas', 'trabajo', 'unir_tablas'),
    ('pega el nombre con los apellidos dejando un blanco entre ellos', 'trabajo', 'unir_columnas'),
    ('separa la poblacion del codigo postal que vienen pegados en dos columnas', 'trabajo', 'dividir_columna'),
    ('de cada departamento su ruta su nivel y lo que suma por debajo', "r", 'organigrama_categorias'),
    ('convierte cada delegacion en columna nueva con el total de ventas', 'trabajo', 'filas_a_columnas'),
    ('para cada forma de pago cuantas veces sale y su peso en el total de cobros', 'r', 'frecuencias'),
    ('cambia segun la tienda como influye el precio en las ventas', 'r', 'variante_moderacion'),
    ('cuanto de las ventas explica el precio que pongo', 'r', 'regresion'),
    ('escribe un texto con huecos para las cifras del informe', 'r', 'texto_huecos'),
    ('apila los pedidos de enero y febrero en una tabla', 'trabajo', 'apilar'),
    ('quita los repetidos exactos de la lista de facturas', 'trabajo', 'quitar_duplicados'),
    ('limpia los espacios sobrantes de los nombres de clientes', 'trabajo', 'recortar_espacios'),
    ('columna segun condicion urgente si vence pronto normal si no', 'trabajo', 'columna_segun_condicion'),
    ('suma las ventas por cada sede este mes', 'trabajo', 'agrupar_resumir'),
    ('la mediana de ventas por cada sede este mes', 'r', 'agrupar_resumir'),
    ('quiero mi propio codigo en r desde cero', 'r', 'mi_codigo_r'),
    ('grafico de barras por mes para presentar en la reunion', 'r', 'grafico'),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_22():
    assert len(FRASES_27) == 156
    assert len(FRASES_NUEVAS_24) == 30
    for tarea, banco, pieza in FRASES_27 + FRASES_NUEVAS_24:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, la
    # negacion apaga el sintagma calificado sin
    # explicacion que nombre lo negado, la jerarquia
    # aterriza con banco final en R y la calculadora de la
    # calculadora aterriza en Trabajo: condicion y valor
    # fijo ganan siempre al hueco y a grafico.
    assert resolver_intencion('a que hora abre la farmacia del barrio') == []
    assert resolver_intencion('donde venden tornillos un domingo') == []
    assert resolver_intencion('zxqw vbnm kjhg') == []
    destino = resolver_intencion(
        "no quiero el grafico de diagnostico, quiero un "
        "grafico de barras para presentar")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "grafico")
    assert "diagnostico" not in destino["porque"].lower()
    destino = resolver_intencion(
        "no quiero mi codigo Python, quiero mi codigo R")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "r", "mi_codigo_r")
    assert "python" not in destino["porque"].lower()
    destino = resolver_intencion(
        "de cada categoria quiero su camino, su "
        "profundidad y lo que suma por debajo")[0]
    assert destino["pieza_id"] == "organigrama_categorias"
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "r"
    assert destino["banco_final"] == "r"
    destino = resolver_intencion(
        "no quiero redondear, quiero una columna con el "
        "cociente de cada fila")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    # Vaciar el buscador R con un chip de familia deja las
    # preguntas que encajan vacias en el DOM, como tecleo y
    # Escape: con el buscador vacio no se repuebla el nodo.
    # En movil la x nativa del buscador no tapa el final
    # del texto tecleado, sin cambiar la fila ni PC.

FRASES_28 = [
    ('dejar solo los albaranes de marzo que siguen sin cobrar', 'trabajo', 'filtrar'),
    ('la misma factura me sale dos veces y quiero una sola copia de cada una', 'trabajo', 'quitar_duplicados'),
    ('hay líneas totalmente en blanco entre los pedidos, fuera con ellas', 'trabajo', 'quitar_filas_vacias'),
    ('descartar clientes a los que les falta el teléfono o el correo en su ficha', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('los importes vienen escritos como texto y necesito tratarlos como números', 'trabajo', 'cambiar_tipo'),
    ('en la lista de socios sobran espacios al empezar y entre el nombre y el apellido', 'trabajo', 'recortar_espacios'),
    ('donde ponga S.L. quiero que ponga Sociedad Limitada en todos los clientes', 'trabajo', 'buscar_reemplazar'),
    ('esta celda concreta del importe está mal, la corrijo a mano en la tabla que estoy viendo', 'trabajo', 'modificar_unico_valor'),
    ('donde no hay provincia quiero poner Sevilla por defecto en los huecos', 'trabajo', 'rellenar_vacios'),
    ('pasar todos los apellidos a letras grandes para el listado', 'trabajo', 'mayusculas'),
    ('quitar los acentos de los apellidos para que casen con el fichero de la gestoría', 'trabajo', 'quitar_acentos'),
    ('eliminar las líneas con fechas imposibles que no encajan con su tipo', 'trabajo', 'quitar_filas_con_errores'),
    ('quiero ver qué filas han quedado apartadas y por qué motivo cada una', 'trabajo', 'ver_filas_con_errores'),
    ('revisar que cada código postal tenga formato de cinco dígitos', 'trabajo', 'comprobar_datos'),
    ('comprobar mis reglas: ningún descuento por encima del 30 por ciento y cliente obligatorio', 'trabajo', 'comprobar_calidad'),
    ('juntar pedidos con clientes por el código y que si un cliente tiene varios pedidos salgan todos', 'trabajo', 'unir_tablas'),
    ('traer el nombre del comercial desde su lista sin que se me dupliquen las ventas', 'trabajo', 'buscar_en_otra'),
    ('los nombres de proveedor no coinciden exacto entre las dos listas, propónme la pareja más parecida con cuánto se parecen', "r", 'buscar_parecidos'),
    ('para cada venta quiero el precio que estaba vigente el día en que se hizo', 'trabajo', 'valor_vigente_fecha'),
    ('socios que están en mi censo pero no salen en el listado de cuotas pagadas', 'trabajo', 'filas_sin_pareja'),
    ('crear todas las combinaciones de tienda y mes que deberían existir para ver qué falta', 'trabajo', 'generar_esperadas'),
    ('encadenar las filas de pedidos de la tienda norte con las de la tienda sur, una debajo de otra', 'trabajo', 'apilar'),
    ('volcar las filas del fichero del banco en mi plantilla colocando cada dato en su columna', 'trabajo', 'mapear'),
    ('marcar cada día de ventas como laborable o festivo según mi calendario', 'trabajo', 'aplicar_calendario'),
    ('crear una columna con el margen de cada línea restando el coste al precio de venta', 'trabajo', 'calculadora'),
    ('una columna nueva que diga urgente si lleva más de 30 días sin pagar y normal si no', 'trabajo', 'columna_segun_condicion'),
    ('añadir una columna que ponga 2026 en todas las filas del cierre', 'trabajo', 'columna_valor_fijo'),
    ('pegar el nombre con los dos apellidos en un único campo para las etiquetas', 'trabajo', 'unir_columnas'),
    ('partir la dirección completa en calle y número usando la coma', 'trabajo', 'dividir_columna'),
    ('de cada referencia quedarme solo con las tres primeras letras del almacén', 'trabajo', 'parte_texto'),
    ('de la fecha de cada albarán quiero quedarme con su trimestre en otra columna', 'trabajo', 'sacar_parte_fecha'),
    ('cuántos días pasan entre la fecha de pedido y la de entrega de cada fila', "r", 'calcular_fechas'),
    ('cambiar el descuento del cliente con código 1042 buscándolo por su código estable', 'trabajo', 'modificar_valor'),
    ('redondear los precios a céntimos para la factura final', 'trabajo', 'redondear'),
    ('poner un número correlativo 1, 2, 3 a cada fila del listado', 'trabajo', 'numerar_filas'),
    ('pasar los kilos de cada saco a gramos', 'trabajo', 'convertir_unidades'),
    ('quedarme con cliente, fecha e importe y cambiarles el nombre a como los llamo yo', 'trabajo', 'seleccionar_renombrar'),
    ('borrar la columna de observaciones internas que no necesito', 'trabajo', 'eliminar_columna'),
    ('ordenar las facturas de la más reciente a la más antigua', 'trabajo', 'ordenar'),
    ('las ventas de enero, febrero y marzo están en columnas y las quiero en filas, una por mes', 'trabajo', 'columnas_a_filas'),
    ('convertir cada sede en una columna con su total de ventas', 'trabajo', 'filas_a_columnas'),
    ('quedarme solo con las primeras 50 filas del listado ya ordenado', 'trabajo', 'tomar_muestra'),
    ('duplicar la hoja de pedidos para ensayar una rama sin estropear la buena', 'trabajo', 'duplicar_tabla'),
    ('cuánto he vendido en total por cada sede este trimestre', 'trabajo', 'agrupar_resumir'),
    ('con las fotos semanales del stock quiero una fila por cada versión con desde cuándo hasta cuándo valió', "r", 'historico_cambios'),
    ('ver si un mismo técnico tiene dos avisos que se pisan en el tiempo', "r", 'detectar_solapes'),
    ('repartir el gasto de luz del mes entre las sedes según los metros de cada una', "r", 'repartir_total'),
    ('ir sumando las ventas mes a mes en acumulado y la media de los últimos tres meses', "r", 'acumulado_media_movil'),
    ('de cada cliente quedarme solo con su compra más reciente, una fila por cliente', 'trabajo', 'ultima_fila_grupo'),
    ('comparar lo que debería haber en caja con lo contado y ver la diferencia y si cuadra', "r", 'comparar_cantidades'),
    ('cuántos días quedan para que caduque cada lote y cuáles vencen esta semana', "r", 'vencimientos_caducidades'),
    ('con las lecturas del contador quiero el consumo de cada periodo entre lectura y lectura', "r", 'consumo_entre_lecturas'),
    ('repetir los mismos pasos de limpieza por cada portal de la comunidad por separado', 'trabajo', 'repetir_por_cada'),
    ('generar un calendario del año con mis festivos y fines de semana marcados', 'trabajo', 'crear_calendario'),
    ('cuánto cuesta de verdad cada plato sumando ingredientes y subrecetas', "r", 'coste_receta_producto'),
    ('qué ingredientes tengo que comprar para fabricar los pedidos descontando lo que hay en almacén', "r", 'necesidades_fabricar_comprar'),
    ('sacar el nivel de cada persona en el organigrama y el total de su equipo que cuelga de ella', "r", 'organigrama_categorias'),
    ('paso avanzado con mi código Python propio, entra la tabla y sale transformada', 'trabajo', 'mi_codigo_python'),
    ('empezar el análisis partiendo de la tabla de ventas que ya dejé preparada en Trabajo', 'r', 'elegir_tabla'),
    ('la media y la mediana de gasto por cliente en cada sede', 'r', 'agrupar_resumir'),
    ('resumir cómo es la columna de importes: media, mediana, dispersión y valores raros', 'r', 'descriptivos'),
    ('frecuencia de cada talla vendida y su peso sobre el total de prendas', 'r', 'frecuencias'),
    ('tengo veinte columnas de encuesta y quiero resumirlas en pocas componentes que recojan casi toda la variación', 'r', 'pca'),
    ('combinar los resultados de varios estudios en una cifra común teniendo en cuenta el error de cada uno', 'r', 'meta_analisis'),
    ('esperaba que un 10 por ciento fallara y ha fallado un 14, ¿encaja con lo esperado?', 'r', 'variante_binomial'),
    ('intervalo creíble para la proporción de socios que renuevan', 'r', 'variante_intervalo_proporcion'),
    ('las preguntas de la encuesta se agrupan en factores ocultos, quiero resumir los ítems en factores', 'r', 'comodin_factorial'),
    ('saber si el proceso de llenado está estable y cabe dentro de la tolerancia', 'r', 'control_proceso'),
    ('revisar si el primer dígito de los importes sigue el patrón natural por si hay manipulación', 'r', 'benford'),
    ('cuántas facturas tengo que revisar en la auditoría y qué concluyo de los errores que encuentre', 'r', 'muestra_auditoria'),
    ('cruzar canal de venta con si compró o no y contrastar si están asociados', 'r', 'contingencia'),
    ('si cuando sube la publicidad suben también las ventas y cuánto se mueven a la vez', 'r', 'correlacion'),
    ('explicar las ventas con el precio y la publicidad, cuánto explica cada una', 'r', 'regresion'),
    ('si el efecto de la formación sobre ventas pasa a través de la confianza del equipo', 'r', 'mediacion'),
    ('quién se relaciona con quién en los contactos y con qué fuerza', 'r', 'red_relaciones'),
    ('probabilidad de que un lead acepte la oferta según su presupuesto y origen', 'r', 'variante_logistica'),
    ('explicar cuántas llamadas llegan por hora según el día y la campaña', 'r', 'variante_poisson'),
    ('si la relación entre precio y ventas cambia según la sede sea grande o pequeña', 'r', 'variante_moderacion'),
    ('con mi nota de riesgo, cuánto acierto al separar morosos de buenos pagadores y dónde poner el corte', 'r', 'curva_roc'),
    ('prever las ventas de los próximos meses con tendencia, estacionalidad y su margen', 'r', 'serie_temporal'),
    ('reglas sencillas de sí o no que predigan si un cliente se va, con su acierto en datos no usados', 'r', 'arbol_decision'),
    ('tiempo que aguanta un abonado antes de cancelar, contando a los que continúan', 'r', 'supervivencia'),
    ('predecir la fuga con muchos árboles votando y acierto fuera de muestra', 'r', 'variante_random_forest'),
    ('modelo ARIMA para anticipar la demanda semanal con su intervalo', 'r', 'variante_arima'),
    ('si las ventas de dos tiendas difieren de verdad comprobando los supuestos', 'r', 'comparar_grupos'),
    ('comparar tratamientos teniendo en cuenta que cada paciente está dentro de su centro', 'r', 'mixtos'),
    ('si las preguntas de mi escala de satisfacción miden todas lo mismo, su fiabilidad', 'r', 'mide_bien'),
    ('comparar más de dos grupos a la vez y ver qué pares difieren', 'r', 'variante_anova'),
    ('medí a las mismas personas al empezar y al terminar el programa, cuánto mejoraron', 'r', 'variante_pareadas'),
    ('si mis valores se apartan de un valor de referencia que yo fijo', 'r', 'variante_una_muestra'),
    ('si dos proveedores son equivalentes a efectos prácticos dentro de mi margen', 'r', 'variante_tost'),
    ('comparar grupos ajustando por otra columna que también influye en el resultado', 'r', 'variante_ancova'),
    ('contrastar tres dietas en peso, tensión y colesterol tomados en conjunto', 'r', 'variante_manova'),
    ('si dos jueces que puntúan lo mismo concuerdan entre sí', 'r', 'variante_icc'),
    ('si dos métodos de medir la tensión concuerdan o uno da sistemáticamente más', 'r', 'variante_bland_altman'),
    ('qué versión de la página convierte más, A o B, diferencia de proporciones', 'r', 'variante_ab'),
    ('en los mismos clientes, si la proporción de sí cambió antes y después', 'r', 'variante_mcnemar'),
    ('tamaño de muestra para notar una mejora de dos puntos si existe', 'r', 'variante_potencia'),
    ('contrastar dos explicaciones con factor de Bayes', 'r', 'comodin_bayes'),
    ('descubrir segmentos de compradores con hábitos parecidos sin etiquetarlos yo antes', 'r', 'clustering'),
    ('qué palabras se repiten en las respuestas abiertas y en cuántas respuestas sale cada una', 'r', 'palabras_repetidas'),
    ('un gráfico de diagnóstico con dispersión y recta, residuos e histograma para revisar el modelo', 'r', 'grafico_investigacion'),
    ('dibujar un gráfico de barras presentable con las ventas por sede para el informe', 'r', 'grafico'),
    ('escribir un texto donde las cifras se rellenen solas, como subió un tanto por ciento', 'r', 'texto_huecos'),
    ('mapa coroplético de pedidos por comarca', 'r', 'comodin_mapa'),
    ('quiero escribir mi propio código en R, datos que entran y resultado que sale', 'r', 'mi_codigo_r'),
    ('número de encargos por taller en lo que va de ejercicio', 'trabajo', 'agrupar_resumir'),
    ('suma de kilos recogidos por cada cooperativa', 'trabajo', 'agrupar_resumir'),
    ('la factura más pequeña de cada comercial', 'trabajo', 'agrupar_resumir'),
    ('el importe mayor registrado en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('referencias diferentes que ha pedido cada farmacia', 'trabajo', 'agrupar_resumir'),
    ('juntar en una celda todos los comentarios de cada cliente separados por punto y coma', 'trabajo', 'agrupar_resumir'),
    ('el primer producto que compró cada cliente según el orden de la tabla', 'trabajo', 'agrupar_resumir'),
    ('al agrupar por expediente, el último valor de estado de cada uno', 'trabajo', 'agrupar_resumir'),
    ('gasto medio por pedido en cada sede', 'r', 'agrupar_resumir'),
    ('la mediana del tiempo de entrega por transportista', 'r', 'agrupar_resumir'),
    ('el percentil 25 de salario en cada departamento', 'r', 'agrupar_resumir'),
    ('el percentil 75 de espera por ventanilla', 'r', 'agrupar_resumir'),
    ('el percentil 90 de importe por canal', 'r', 'agrupar_resumir'),
    ('media de precio ponderada por kilos en cada lonja', 'r', 'agrupar_resumir'),
    ('en cada sede, qué porcentaje es el gasto sobre los ingresos de esa sede', 'r', 'agrupar_resumir'),
    ('qué parte del total de ventas representa cada sede en porcentaje del total', 'r', 'agrupar_resumir'),
    ('no quiero un gráfico de barras, quiero la media de ventas por sede', 'r', 'agrupar_resumir'),
    ('no quiero código Python, quiero escribir mi código en R', 'r', 'mi_codigo_r'),
    ('no quiero código en R, quiero mi propio paso en Python', 'trabajo', 'mi_codigo_python'),
    ('no quiero el total por sede, quiero dejar solo las ventas de marzo', 'trabajo', 'filtrar'),
    ('no quiero filtrar filas, quiero cuánto he vendido en total por sede', 'trabajo', 'agrupar_resumir'),
    ('no quiero la media por sede, quiero la suma de ventas por sede', 'trabajo', 'agrupar_resumir'),
    ('no quiero la suma por sede, quiero la media de ventas por sede', 'r', 'agrupar_resumir'),
    ('no quiero quitar las filas con errores, quiero verlas apartadas con su motivo', 'trabajo', 'ver_filas_con_errores'),
    ('no quiero ver los errores, quiero eliminar las filas con fechas imposibles', 'trabajo', 'quitar_filas_con_errores'),
    ('no quiero comprobar mis reglas de calidad, quiero saber si el proceso está estable', 'r', 'control_proceso'),
    ('no quiero el control de proceso, quiero comprobar mis reglas: cliente obligatorio y descuento máximo', 'trabajo', 'comprobar_calidad'),
    ('no quiero unir multiplicando filas, quiero traer el nombre del comercial sin duplicar ventas', 'trabajo', 'buscar_en_otra'),
    ('no quiero traer datos sin duplicar, quiero unir pedidos y clientes aunque se multipliquen las filas', 'trabajo', 'unir_tablas'),
    ('no quiero convertir valores en columnas, quiero cruzar dos categorías y contrastar su asociación', 'r', 'contingencia'),
    ('no quiero contrastar la asociación de dos categorías, quiero convertir cada sede en una columna con su total', 'trabajo', 'filas_a_columnas'),
    ('no quiero un gráfico de diagnóstico, quiero un gráfico de barras para presentar el informe', 'r', 'grafico'),
    ('no quiero frecuencias ni proporciones, quiero contar cuántos pedidos ha hecho cada cliente', 'trabajo', 'agrupar_resumir'),
    ('no quiero contar por grupo, quiero cuántas veces sale cada forma de pago y su proporción', 'r', 'frecuencias'),
    ('no quiero saber si la relación depende de una tercera columna, quiero si el efecto pasa a través de la confianza', 'r', 'mediacion'),
    ('no quiero si el efecto pasa a través de otra columna, quiero si la relación cambia según el tamaño de la sede', 'r', 'variante_moderacion'),
    ('quiero ordenar las facturas por fecha, no quiero prever la serie de ventas', 'trabajo', 'ordenar'),
    ('quiero prever las ventas de los próximos meses, no quiero solo ordenarlas por fecha', 'r', 'serie_temporal'),
    ('no quiero comparar grupos, quiero el cociente de cada fila entre coste e ingresos', 'trabajo', 'calculadora'),
    ('no quiero una columna calculada con una fórmula, quiero redondear los importes a dos decimales', 'trabajo', 'redondear'),
    ('columna nueva dividiendo las ventas entre las visitas de cada fila', 'trabajo', 'calculadora'),
    ('importe con IVA multiplicando el precio por 1,21 en cada línea', 'trabajo', 'calculadora'),
    ('rendimiento por hectárea de cada parcela, kilos entre hectáreas', 'trabajo', 'calculadora'),
    ('el valor absoluto de la diferencia en una columna calculada con mi fórmula', 'trabajo', 'calculadora'),
    ('no quiero comparar grupos, quiero el cociente de cada fila entre coste e ingresos en una columna', 'trabajo', 'calculadora'),
    ('no quiero una columna calculada, quiero saber si las ventas de dos tiendas difieren de verdad', 'r', 'comparar_grupos'),
    ('no quiero el ratio de cada fila, quiero la media de ventas por sede', 'r', 'agrupar_resumir'),
    ('sin crear ninguna columna con fórmula, quiero agrupar sumando las ventas por sede', 'trabajo', 'agrupar_resumir'),
    ('no es una expresión libre lo que busco, quiero prever las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('quiero comparar si dos tiendas difieren, no calcular un cociente fila a fila', 'r', 'comparar_grupos'),
]
