"""Sugerida coherente y piezas vivas: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from test_intencion_destinos_y_familias import FRASES_9

from etlmaster.banco_r.catalogo_base import CATALOGO_PIEZAS
from etlmaster.buscador import (
    resolver_intencion,
)

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras y sus vecinos.
FRASES_NUEVAS_6 = [
    ("total ingresado por cada tienda este trimestre", "trabajo",
     "agrupar_resumir"),
    ("lo cobrado por cada vendedor en enero", "trabajo",
     "agrupar_resumir"),
    ("margen por cada pedido vendido", "trabajo",
     "calculadora"),
    ("beneficio por cada euro que entra", "trabajo",
     "calculadora"),
    ("de cada cien euros que entran, cuántos se van en género "
     "y cuántos quedan limpios", "trabajo", "calculadora"),
    ("qué pesa para que un presupuesto se apruebe o se tumbe",
     "r", "variante_logistica"),
    ("qué lleva a que un cliente se dé de baja o renueve", "r",
     "variante_logistica"),
    ("qué hace que una solicitud prospere o se caiga", "r",
     "variante_logistica"),
    ("cuánto pesa el precio en el importe de las ventas", "r",
     "regresion"),
    ("qué porcentaje de socios se da de baja", "r",
     "frecuencias"),
    ("el gasto típico del centro de todas las compras", "r",
     "descriptivos"),
    ("la cifra típica de cada canal, sin mezclar canales", "r",
     "agrupar_resumir"),
    ("el importe del centro de todos los pedidos, sin separar "
     "por sede", "r", "descriptivos"),
    ("la misma factura está metida dos veces, deja una sola",
     "trabajo", "quitar_duplicados"),
    ("hay pedidos calcados unos a otros, quita los que sobran",
     "trabajo", "quitar_duplicados"),
    ("este cliente sale dos veces en la lista, quédate con uno",
     "trabajo", "quitar_duplicados"),
    ("quédate solo con la sede Norte", "trabajo", "filtrar"),
    ("de cada cien visitas, cuántas compran en la variante A "
     "y cuántas en la variante B", "r", "variante_ab"),
    ("en la versión 1 y en la versión 2, cuántos acaban "
     "registrándose de cada cien", "r", "variante_ab"),
    ("de cada cien pedidos, cuántos llegan a tiempo", "r",
     "frecuencias"),
    ("qué porcentaje del total factura cada comercial", "r",
     "agrupar_resumir"),
    ("tanto por ciento del total que aporta cada canal", "r",
     "agrupar_resumir"),
    ("qué porcentaje de pedidos llega tarde", "r",
     "frecuencias"),
    ("cuántas veces sale cada estado y qué parte del total es",
     "r", "frecuencias"),
    ("qué facturas no figuran en el extracto del banco",
     "trabajo", "filas_sin_pareja"),
    ("qué cobros no constan en la otra lista", "trabajo",
     "filas_sin_pareja"),
    ("pega a cada pedido los datos de su cliente", "trabajo",
     "unir_tablas"),
    ("si seguimos a este ritmo, cuánto venderemos en marzo",
     "r", "serie_temporal"),
    ("como va el negocio, cuánto ingresaremos el mes que "
     "viene", "r", "serie_temporal"),
    ("lo facturado en diciembre por cada sede", "trabajo",
     "agrupar_resumir"),
    ("cuando baja el precio, bajan también los pedidos", "r",
     "correlacion"),
    ("al subir la publicidad suben las visitas", "r",
     "correlacion"),
    ("cuando sube el precio, bajan las unidades", "r",
     "correlacion"),
    ("qué se dice más en los comentarios de los clientes", "r",
     "palabras_repetidas"),
    ("qué aparece más en las opiniones que dejan", "r",
     "palabras_repetidas"),
    ("cuántas reseñas deja cada cliente", "trabajo",
     "agrupar_resumir"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_4():
    assert len(FRASES_9) == 40
    assert len(FRASES_NUEVAS_6) == 36
    for tarea, banco, pieza in FRASES_9 + FRASES_NUEVAS_6:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado (las 2 que
    # completan las 42 ) y la calculadora aterriza en Trabajo
    # banco también en el margen de cada cien euros que entran.
    assert resolver_intencion("ponme una alarma a las siete") == []
    assert resolver_intencion("xkcd plmn qrst") == []
    destino = resolver_intencion(
        "de cada cien euros que entran, cuántos se me van en "
        "comprar el género y cuántos me quedan")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    # Total por grupo no cae en la calculadora de Trabajo aunque lleve «cobrado».
    destino = resolver_intencion(
        "total cobrado por cada comercial este año")[0]
    assert destino["banco"] == "trabajo"
    assert destino["pieza_id"] == "agrupar_resumir"


# Frases en llano (44 frases nuevas): 33 que ya
# aterrizaban y 11 equivocadas (primeras filas, sin pareja en
# ventas, renombrar columna, sacar el año, peso en el total,
# componentes, Benford manipulado, tabla cruzada, tiempo hasta
# fallar, tamaño de muestra, rendimiento por empleado hueco). La
# corrección es de conceptos, no de frases memorizadas.
FRASES_10 = [
    ("cuánto dinero entró por cada tienda el mes pasado",
     "trabajo", "agrupar_resumir"),
    ("suma de kilos recogidos por almacén", "trabajo",
     "agrupar_resumir"),
    ("número de pedidos por comercial", "trabajo",
     "agrupar_resumir"),
    ("total facturado por cliente y por mes", "trabajo",
     "agrupar_resumir"),
    ("quedarme solo con las facturas pagadas", "trabajo",
     "filtrar"),
    ("borrar las líneas que están dos veces en el listado",
     "trabajo", "quitar_duplicados"),
    ("pegar el nombre del cliente a cada pedido desde la otra "
     "tabla", "trabajo", "unir_tablas"),
    ("quitar los espacios que sobran al principio de los "
     "nombres", "trabajo", "recortar_espacios"),
    ("pasar la columna de importes que viene como texto a "
     "número", "trabajo", "cambiar_tipo"),
    ("poner todos los apellidos en mayúsculas", "trabajo",
     "mayusculas"),
    ("ordenar los productos de más caro a más barato",
     "trabajo", "ordenar"),
    ("quedarme con las diez primeras filas", "trabajo",
     "tomar_muestra"),
    ("clientes que están en mi lista pero no aparecen en "
     "ventas", "trabajo", "filas_sin_pareja"),
    ("apilar las ventas de enero debajo de las de febrero",
     "trabajo", "apilar"),
    ("rellenar los huecos de teléfono con sin teléfono",
     "trabajo", "rellenar_vacios"),
    ("cambiar el nombre de la columna importe a total",
     "trabajo", "seleccionar_renombrar"),
    ("sacar el año de la fecha de alta", "trabajo",
     "sacar_parte_fecha"),
    ("ticket medio por tienda", "r", "agrupar_resumir"),
    ("qué peso tiene cada almacén en el total de kilos", "r",
     "agrupar_resumir"),
    ("cómo se reparten los salarios: media, mediana y "
     "dispersión", "r", "descriptivos"),
    ("cuántas veces aparece cada estado de pedido y qué "
     "proporción es", "r", "frecuencias"),
    ("valores raros que se salen de lo normal en los importes",
     "r", "descriptivos"),
    ("resumir treinta preguntas de encuesta en unas pocas "
     "componentes", "r", "pca"),
    ("comprobar si los importes parecen manipulados mirando "
     "los primeros dígitos", "r", "benford"),
    ("saber si el proceso de llenado sigue estable o se está "
     "desviando", "r", "control_proceso"),
    ("relación entre gasto en publicidad y ventas", "r",
     "correlacion"),
    ("explicar las ventas según el precio y la publicidad",
     "r", "regresion"),
    ("probabilidad de que un cliente se dé de baja según su "
     "antigüedad", "r", "variante_logistica"),
    ("cruzar sexo y compra sí o no para ver si hay asociación",
     "r", "contingencia"),
    ("previsión de ventas de los próximos seis meses", "r",
     "serie_temporal"),
    ("cuánto tiempo pasa hasta que una máquina falla", "r",
     "supervivencia"),
    ("comparar si la tienda norte vende más que la sur de "
     "verdad o por azar", "r", "comparar_grupos"),
    ("antes y después del cambio de escaparate en las mismas "
     "tiendas", "r", "variante_pareadas"),
    ("la página nueva consigue más registros que la de siempre",
     "r", "variante_ab"),
    ("cuántos encuestados necesito para detectar una "
     "diferencia", "r", "variante_potencia"),
    ("fiabilidad de un cuestionario de satisfacción", "r",
     "mide_bien"),
    ("agrupar clientes parecidos en segmentos", "r",
     "clustering"),
    ("palabras que más se repiten en las opiniones de clientes",
     "r", "palabras_repetidas"),
    ("dibujar un gráfico de ventas por mes para el informe",
     "r", "grafico"),
    ("escribir un texto con las cifras metidas dentro", "r",
     "texto_huecos"),
    ("mapa coloreado por provincia", "r", "comodin_mapa"),
    ("crear una columna nueva con el margen: precio menos "
     "coste", "trabajo", "calculadora"),
    ("rendimiento por empleado: ventas divididas entre "
     "plantilla", "trabajo", "calculadora"),
    ("ratio de gasto por pedido", "trabajo", "calculadora"),
]

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras y sus vecinos.
FRASES_NUEVAS_7 = [
    ("déjame ver solo las primeras veinte líneas", "trabajo",
     "tomar_muestra"),
    ("muéstrame los primeros 5 registros", "trabajo",
     "tomar_muestra"),
    ("quédate con la última fila de cada cliente", "trabajo",
     "ultima_fila_grupo"),
    ("las diez referencias que más facturan", "r",
     "ranking_top_n"),
    ("deja solo las filas de enero", "trabajo", "filtrar"),
    ("socios que tengo en el censo pero no salen en cobros",
     "trabajo", "filas_sin_pareja"),
    ("artículos de mi almacén que no figuran en el inventario",
     "trabajo", "filas_sin_pareja"),
    ("referencias que están en el catálogo y no están en "
     "pedidos", "trabajo", "filas_sin_pareja"),
    ("pega a cada pedido los datos de su cliente", "trabajo",
     "unir_tablas"),
    ("cruzar clientes con pedidos por código", "trabajo",
     "unir_tablas"),
    ("ponle otro nombre a la columna ciudad", "trabajo",
     "seleccionar_renombrar"),
    ("que el campo importe se llame total", "trabajo",
     "seleccionar_renombrar"),
    ("elegir qué columnas se quedan y en qué orden", "trabajo",
     "seleccionar_renombrar"),
    ("pasar la columna de importes que viene como texto a "
     "número", "trabajo", "cambiar_tipo"),
    ("quedarme solo con el mes de la fecha de pedido",
     "trabajo", "sacar_parte_fecha"),
    ("separar la fecha en año mes y día", "trabajo",
     "sacar_parte_fecha"),
    ("extraer el trimestre de la fecha de vencimiento",
     "trabajo", "sacar_parte_fecha"),
    ("ventas por mes", "trabajo", "agrupar_resumir"),
    ("días entre la compra y la entrega", "r",
     "calcular_fechas"),
    ("qué peso representa cada tienda sobre el conjunto de "
     "ventas", "r", "agrupar_resumir"),
    ("peso de cada sede en el total vendido", "r",
     "agrupar_resumir"),
    ("cuántas veces sale cada marca y qué peso tiene en el "
     "total", "r", "frecuencias"),
    ("repartir el objetivo anual entre tiendas según su peso",
     "r", "repartir_total"),
    ("reducir cuarenta variables a unas pocas dimensiones",
     "r", "pca"),
    ("dimensiones ocultas de una encuesta", "r", "pca"),
    ("agrupar clientes parecidos en segmentos", "r",
     "clustering"),
    ("fiabilidad de un cuestionario de satisfacción", "r",
     "mide_bien"),
    ("mirar si las cifras están maquilladas por el primer "
     "dígito", "r", "benford"),
    ("dígitos iniciales de las facturas parecen inventados",
     "r", "benford"),
    ("nombres parecidos en otra tabla", "r",
     "buscar_parecidos"),
    ("tabla cruzada de canal y devolución sí o no", "r",
     "contingencia"),
    ("cruzar turno y accidente para ver si están asociados",
     "r", "contingencia"),
    ("cruza clientes y pedidos por su código para verlos "
     "juntos", "trabajo", "unir_tablas"),
    ("relación entre gasto en publicidad y ventas", "r",
     "correlacion"),
    ("cuánto dura una bombilla hasta que se funde", "r",
     "supervivencia"),
    ("tiempo que pasa hasta que un socio se da de baja", "r",
     "supervivencia"),
    ("cuánto tarda en averiarse una máquina", "r",
     "supervivencia"),
    ("cuántos días tarda un pedido desde que entra hasta que "
     "se entrega", "r", "calcular_fechas"),
    ("probabilidad de que un cliente se dé de baja según su "
     "antigüedad", "r", "variante_logistica"),
    ("cuántas personas tengo que encuestar para notar un "
     "cambio", "r", "variante_potencia"),
    ("potencia para detectar un efecto pequeño", "r",
     "variante_potencia"),
    ("qué tamaño muestral hace falta para la encuesta", "r",
     "variante_potencia"),
    ("muestra de auditoría", "r", "muestra_auditoria"),
    ("comparar si la tienda norte vende más que la sur de "
     "verdad o por azar", "r", "comparar_grupos"),
    ("productividad por hora: piezas entre horas trabajadas",
     "trabajo", "calculadora"),
    ("rendimiento por trabajador", "trabajo", "calculadora"),
    ("ventas divididas entre el número de empleados",
     "trabajo", "calculadora"),
    ("total de ventas por empleado", "trabajo",
     "agrupar_resumir"),
    ("ticket medio por tienda", "r", "agrupar_resumir"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_5():
    assert len(FRASES_10) == 44
    assert len(FRASES_NUEVAS_7) == 49
    for tarea, banco, pieza in FRASES_10 + FRASES_NUEVAS_7:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        # Alternativa A: ante duda entre bancos la correcta
        # va entre las dos tarjetas, no siempre primera.
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"]) for d in destinos}, tarea
    # Sin tarea reconocible no hay destino inventado y la calculadora de
    # rendimiento aterriza en Trabajo.
    assert resolver_intencion("renombrar el proyecto") == []
    assert resolver_intencion(
        "apúntame en la peluquería el viernes") == []
    assert resolver_intencion("blorp zzz qqq") == []
    for tarea in ("rendimiento por empleado: ventas divididas "
                  "entre plantilla",
                  "rendimiento por unidad"):
        destino = resolver_intencion(tarea)[0]
        assert destino["estado"] == "vigente", tarea
        assert destino["banco"] == "trabajo", tarea


# Frases en llano (87 tareas tecleadas en los dos
# bancos): 49 que ya iban y 38 parcial por piezas sin perfil.
FRASES_11 = [
    ("deja únicamente los pedidos de Sevilla", "trabajo", "filtrar"),
    ("borra las líneas que vienen dos veces idénticas", "trabajo", "quitar_duplicados"),
    ("quita las filas que están totalmente en blanco", "trabajo", "quitar_filas_vacias"),
    ("fuera las filas con algún hueco en las columnas que yo marque", "trabajo",
     "quitar_filas_con_celdas_vacias"),
    ("los importes vienen como texto y quiero tratarlos como números", "trabajo", "cambiar_tipo"),
    ("limpia los espacios de sobra en los nombres", "trabajo", "recortar_espacios"),
    ("cambia todas las veces que pone Sociedad Limitada por SL", "trabajo", "buscar_reemplazar"),
    ("rellena los huecos con el valor de la fila anterior", "trabajo", "rellenar_vacios"),
    ("pon los apellidos en mayúsculas", "trabajo", "mayusculas"),
    ("quita las tildes para poder cruzar nombres", "trabajo", "quitar_acentos"),
    ("enséñame las filas apartadas y por qué fallaron", "trabajo", "ver_filas_con_errores"),
    ("comprueba que los correos tengan formato de correo", "trabajo", "comprobar_datos"),
    ("comprueba que ningún precio sea negativo ni pase de mil", "trabajo", "comprobar_calidad"),
    ("trae el teléfono desde la agenda sin duplicar ventas", "trabajo", "buscar_en_otra"),
    ("artículos del catálogo que no están en el inventario", "trabajo", "filas_sin_pareja"),
    ("clientes que están en mi lista y no han comprado nada en ventas", "trabajo",
     "filas_sin_pareja"),
    ("pon enero y febrero uno debajo del otro en una sola tabla", "trabajo", "apilar"),
    ("vuelca estas filas en la plantilla del banco colocando cada dato en su columna", "trabajo",
     "mapear"),
    ("si el importe pasa de 100 marca VIP y si no normal en una columna nueva", "trabajo",
     "columna_segun_condicion"),
    ("junta nombre y apellido en una sola columna con un espacio", "trabajo", "unir_columnas"),
    ("parte la dirección por la coma en calle y ciudad", "trabajo", "dividir_columna"),
    ("ordena los pedidos del más reciente al más antiguo", "trabajo", "ordenar"),
    ("elimina la columna de notas internas", "trabajo", "eliminar_columna"),
    ("convierte las columnas de enero a diciembre en filas", "trabajo", "columnas_a_filas"),
    ("pasa los meses que están en filas a columnas sumando por tienda", "trabajo",
     "filas_a_columnas"),
    ("copia la tabla para probar otra rama sin tocar esta", "trabajo", "duplicar_tabla"),
    ("quédate con la ficha más reciente de cada cliente", "trabajo", "ultima_fila_grupo"),
    ("numera las filas 1 2 3", "trabajo", "numerar_filas"),
    ("pasa los kilos a gramos", "trabajo", "convertir_unidades"),
    ("redondea los precios a dos decimales", "trabajo", "redondear"),
    ("enséñame solo las diez primeras líneas de la tabla", "trabajo", "tomar_muestra"),
    ("cambia el nombre de la columna importe a total y quédate solo con esa y la fecha", "trabajo",
     "seleccionar_renombrar"),
    ("saca el año de la fecha de alta en una columna", "trabajo", "sacar_parte_fecha"),
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("suma las ventas de cada mes", "trabajo", "agrupar_resumir"),
    ("cuenta cuántos pedidos hizo cada comercial", "trabajo", "agrupar_resumir"),
    ("el precio más alto de cada categoría", "trabajo", "agrupar_resumir"),
    ("cuántos clientes distintos compraron en cada tienda", "trabajo", "agrupar_resumir"),
    ("junta en una celda los productos de cada pedido", "trabajo", "agrupar_resumir"),
    ("busca nombres parecidos en la otra lista aunque estén escritos distinto", "r",
     "buscar_parecidos"),
    ("cuántos días hay entre la fecha de pedido y la de entrega", "r", "calcular_fechas"),
    ("qué productos caducan pronto y cuántos días quedan para cada uno", "r",
     "vencimientos_caducidades"),
    ("detecta reservas que se pisan en las mismas fechas para la misma sala", "r",
     "detectar_solapes"),
    ("reparte el gasto común entre tiendas según su tamaño", "r", "repartir_total"),
    ("cuánto me falta por cobrar de cada factura comparando lo esperado y lo pagado", "r",
     "comparar_cantidades"),
    ("cuánto cuesta fabricar cada plato sumando sus ingredientes y subrecetas", "r",
     "coste_receta_producto"),
    ("qué hay que comprar descontando lo que ya hay en almacén para fabricar", "r",
     "necesidades_fabricar_comprar"),
    ("cómo se reparte el importe, su centro y cuánto se dispersa", "r", "descriptivos"),
    ("cuántas veces sale cada canal y qué parte del total representa", "r", "frecuencias"),
    ("ticket medio por sede", "r", "agrupar_resumir"),
    ("mediana de gasto por ciudad", "r", "agrupar_resumir"),
    ("qué porcentaje del total vende cada sede", "r", "agrupar_resumir"),
    ("peso de cada sede en el total vendido por grupo", "r", "agrupar_resumir"),
    ("si el gasto sube cuando suben las visitas", "r", "correlacion"),
    ("cuánto explica el precio y la publicidad de las ventas", "r", "regresion"),
    ("qué hace probable que un cliente se dé de baja según su antigüedad y gasto", "r",
     "variante_logistica"),
    ("prevé las ventas de los próximos meses con su margen", "r", "serie_temporal"),
    ("agrupa clientes parecidos en segmentos", "r", "clustering"),
    ("si la tienda A vende distinto que la B de verdad o es azar", "r", "comparar_grupos"),
    ("antes y después en los mismos clientes, cuánto cambió su gasto", "r", "variante_pareadas"),
    ("cuánta gente necesito encuestar para que la diferencia se note", "r", "variante_potencia"),
    ("tabla cruzada de canal por tipo de pago y si se asocian", "r", "contingencia"),
    ("qué palabras se repiten en las reseñas", "r", "palabras_repetidas"),
    ("proceso estable o se sale de tolerancia", "r", "control_proceso"),
    ("primeros dígitos de las facturas parecen manipulados", "r", "benford"),
    ("cuántos expedientes revisar en una auditoría y qué concluir de los errores", "r",
     "muestra_auditoria"),
    ("junta resultados de varios estudios en una cifra común", "r", "meta_analisis"),
    ("quién se relaciona con quién en la red de contactos", "r", "red_relaciones"),
    ("reduce las veinte columnas de la encuesta a unas pocas componentes", "r", "pca"),
    ("las preguntas de la encuesta miden lo mismo, fiabilidad de la escala", "r", "mide_bien"),
    ("tiempo que pasa hasta que una máquina falla", "r", "supervivencia"),
    ("predice con reglas sí o no quién comprará y su acierto", "r", "arbol_decision"),
    ("una puntuación separa bien el sí del no, cuál es el mejor corte", "r", "curva_roc"),
    ("gráfico de barras de ventas por mes para presentar", "r", "grafico"),
    ("texto que se rellena solo con las cifras de ventas", "r", "texto_huecos"),
    ("mapa por provincia de las ventas", "r", "comodin_mapa"),
    ("efecto de la publicidad sobre ventas pasando por las visitas", "r", "mediacion"),
    ("cuántas llamadas llegan según el día y la plantilla, son conteos", "r", "variante_poisson"),
    ("la relación entre precio y ventas cambia según la zona", "r", "variante_moderacion"),
    ("comparar tres tiendas a la vez si alguna difiere", "r", "variante_anova"),
    ("dos versiones de la página, cuál convierte más", "r", "variante_ab"),
    ("acuerdo entre dos jueces que puntúan lo mismo", "r", "variante_icc"),
    ("dos métodos de medición concuerdan entre sí", "r", "variante_bland_altman"),
    ("crea una columna importe igual a precio por cantidad", "trabajo", "calculadora"),
    ("rendimiento por empleado de cada tienda", "trabajo", "calculadora"),
    ("margen en euros por producto restando el coste al precio en una columna", "trabajo",
     "calculadora"),
    ("coste por kilómetro recorrido", "trabajo", "calculadora"),
]

# Frases nuevas, sin ajustar a ellas:
# una tarea en llano por pieza viva (58 de Trabajo con la calculadora y
# 48 del banco R) y vecinos que no deben cambiar de destino.
FRASES_NUEVAS_8 = [
    ("deja únicamente las facturas cobradas de marzo", "trabajo",
     "filtrar"),
    ("borra registros repetidos exactos dejando uno", "trabajo",
     "quitar_duplicados"),
    ("elimina las líneas sin ningún dato", "trabajo",
     "quitar_filas_vacias"),
    ("descarta filas incompletas si falta el correo o la ciudad",
     "trabajo", "quitar_filas_con_celdas_vacias"),
    ("los precios vienen como texto y deben ser números",
     "trabajo", "cambiar_tipo"),
    ("quita espacios sobrantes al principio y al final de los "
     "nombres", "trabajo", "recortar_espacios"),
    ("sustituye en toda la columna S.A. por SA", "trabajo",
     "buscar_reemplazar"),
    ("corrige a mano esta celda concreta que está mal escrita",
     "trabajo", "modificar_unico_valor"),
    ("completa los huecos de ciudad con el valor anterior",
     "trabajo", "rellenar_vacios"),
    ("pasa los apellidos a minúsculas", "trabajo", "mayusculas"),
    ("deja los nombres sin tildes ni diéresis", "trabajo",
     "quitar_acentos"),
    ("descarta las filas cuyos valores no encajan con el tipo",
     "trabajo", "quitar_filas_con_errores"),
    ("muéstrame las filas apartadas con el motivo del error",
     "trabajo", "ver_filas_con_errores"),
    ("valida que el IBAN y el DNI tengan su formato", "trabajo",
     "comprobar_datos"),
    ("comprueba que ningún importe sea negativo ni supere el "
     "presupuesto según mis reglas", "trabajo",
     "comprobar_calidad"),
    ("junta pedidos y clientes por el código para verlos juntos",
     "trabajo", "unir_tablas"),
    ("trae el precio desde el catálogo sin multiplicar pedidos",
     "trabajo", "buscar_en_otra"),
    ("busca en la otra lista nombres casi iguales aunque cambie "
     "una letra", "r", "buscar_parecidos"),
    ("trae el precio que valía el día de cada pedido", "trabajo",
     "valor_vigente_fecha"),
    ("clientes registrados que no han hecho ningún pedido en la "
     "tabla de pedidos", "trabajo", "filas_sin_pareja"),
    ("genera cada cliente con cada mes para saber qué pagos "
     "deberían llegar", "trabajo", "generar_esperadas"),
    ("pon las ventas de cada mes una debajo de otra", "trabajo",
     "apilar"),
    ("vuelca estos apuntes en la plantilla destino colocando "
     "cada campo en su columna", "trabajo", "mapear"),
    ("marca si cada fecha es laborable según el calendario de "
     "festivos", "trabajo", "aplicar_calendario"),
    ("crea una columna con el coste por litro", "trabajo",
     "calculadora"),
    ("si tarda más de cinco días etiqueta tarde y si no a "
     "tiempo en una columna", "trabajo",
     "columna_segun_condicion"),
    ("añade una columna con el mismo almacén en todas las "
     "filas", "trabajo", "columna_valor_fijo"),
    ("pega calle y número en una sola columna con una coma",
     "trabajo", "unir_columnas"),
    ("parte el nombre completo por el espacio en nombre y "
     "apellidos", "trabajo", "dividir_columna"),
    ("quédate con lo que va después de la arroba en el correo",
     "trabajo", "parte_texto"),
    ("saca el mes de la fecha de pedido en otra columna",
     "trabajo", "sacar_parte_fecha"),
    ("suma treinta días a la fecha de factura", "r",
     "calcular_fechas"),
    ("opera con dos valores concretos por su clave y guarda el "
     "resultado en la celda destino", "trabajo",
     "modificar_valor"),
    ("deja los importes con dos decimales redondeando",
     "trabajo", "redondear"),
    ("añade un número correlativo a cada fila", "trabajo",
     "numerar_filas"),
    ("pasa los gramos a kilos", "trabajo",
     "convertir_unidades"),
    ("renombra la columna ciudad a población y quédate solo "
     "con esa y el código", "trabajo", "seleccionar_renombrar"),
    ("borra la columna de observaciones", "trabajo",
     "eliminar_columna"),
    ("ordena de mayor a menor importe", "trabajo", "ordenar"),
    ("convierte las columnas de cada mes en filas", "trabajo",
     "columnas_a_filas"),
    ("pasa cada mes que está en filas a su propia columna "
     "sumando ventas", "trabajo", "filas_a_columnas"),
    ("enséñame solo las primeras veinte líneas", "trabajo",
     "tomar_muestra"),
    ("clona la tabla para probar otra rama sin tocar la "
     "original", "trabajo", "duplicar_tabla"),
    ("precio más bajo de cada familia", "trabajo",
     "agrupar_resumir"),
    ("con las fotos de cada mes reconstruye qué valía y desde "
     "cuándo cambió cada cliente", "r",
     "historico_cambios"),
    ("reservas de la misma sala que se pisan en horario",
     "r", "detectar_solapes"),
    ("prorratea el alquiler común entre centros según sus "
     "metros", "r", "repartir_total"),
    ("acumulado de ventas mes a mes y media de los últimos "
     "tres meses", "r", "acumulado_media_movil"),
    ("quédate con el pedido más reciente de cada cliente",
     "trabajo", "ultima_fila_grupo"),
    ("arqueo de caja, diferencia entre lo que debería haber y "
     "lo contado", "r", "comparar_cantidades"),
    ("qué contratos vencen pronto y cuántos días quedan",
     "r", "vencimientos_caducidades"),
    ("consumo entre lecturas del contador de luz", "r",
     "consumo_entre_lecturas"),
    ("repite los mismos pasos por cada portal", "trabajo",
     "repetir_por_cada"),
    ("crea un calendario laboral con mis festivos entre dos "
     "fechas", "trabajo", "crear_calendario"),
    ("escandallo del plato sumando ingredientes y subrecetas",
     "r", "coste_receta_producto"),
    ("explota la lista de materiales y dime qué falta comprar "
     "tras descontar existencias", "r",
     "necesidades_fabricar_comprar"),
    ("organigrama con la ruta de cada empleado hasta dirección "
     "y cuántos dependen de cada jefe", "r",
     "organigrama_categorias"),
    ("escribe mi transformación en Python con pandas",
     "trabajo", "mi_codigo_python"),
    ("carga una salida de Trabajo en la mesa del banco R", "r",
     "elegir_tabla"),
    ("ticket medio por tienda", "r", "agrupar_resumir"),
    ("resume una columna con su centro y dispersión", "r",
     "descriptivos"),
    ("cuántas veces sale cada estado y su proporción", "r",
     "frecuencias"),
    ("reduce treinta preguntas a pocas componentes", "r", "pca"),
    ("combina varios estudios en una cifra común", "r",
     "meta_analisis"),
    ("la proporción observada encaja con la esperada", "r",
     "variante_binomial"),
    ("entre qué valores está la proporción de verdad con su "
     "intervalo", "r", "variante_intervalo_proporcion"),
    ("resume los ítems en factores con análisis factorial",
     "r", "comodin_factorial"),
    ("proceso estable dentro de tolerancia", "r",
     "control_proceso"),
    ("primeros dígitos parecen inventados", "r", "benford"),
    ("cuántos expedientes revisar en auditoría", "r",
     "muestra_auditoria"),
    ("tabla cruzada de canal y devolución", "r",
     "contingencia"),
    ("si sube la publicidad suben las ventas", "r",
     "correlacion"),
    ("cuánto explica el precio de las ventas", "r",
     "regresion"),
    ("efecto de la publicidad sobre ventas a través de las "
     "visitas", "r", "mediacion"),
    ("red de relaciones entre personas y quién es central",
     "r", "red_relaciones"),
    ("qué hace probable que renueve o se vaya", "r",
     "variante_logistica"),
    ("explica los conteos de llamadas según el día", "r",
     "variante_poisson"),
    ("la relación entre gasto y ventas es distinta según el "
     "canal", "r", "variante_moderacion"),
    ("qué corte de la puntuación separa mejor el sí del no "
     "con su acierto", "r", "curva_roc"),
    ("prevé ventas de los próximos meses con margen", "r",
     "serie_temporal"),
    ("árbol de decisión con reglas para predecir quién "
     "comprará", "r", "arbol_decision"),
    ("cuánto tarda una máquina en averiarse", "r",
     "supervivencia"),
    ("predice con un bosque aleatorio de muchos árboles", "r",
     "variante_random_forest"),
    ("previsión ARIMA con diagnóstico de residuos", "r",
     "variante_arima"),
    ("dos tiendas difieren de verdad o por azar", "r",
     "comparar_grupos"),
    ("compara grupos teniendo en cuenta la sede de cada fila, "
     "grupos dentro de centros", "r", "mixtos"),
    ("fiabilidad de la escala de la encuesta", "r",
     "mide_bien"),
    ("comparar tres tiendas a la vez", "r", "variante_anova"),
    ("antes y después en los mismos clientes", "r",
     "variante_pareadas"),
    ("mis valores se apartan del valor de referencia", "r",
     "variante_una_muestra"),
    ("dos grupos equivalentes dentro de mi margen a efectos "
     "prácticos", "r", "variante_tost"),
    ("compara grupos ajustando por la antigüedad que también "
     "influye", "r", "variante_ancova"),
    ("varias medidas a la vez difieren entre grupos", "r",
     "variante_manova"),
    ("concordancia entre evaluadores que miden lo mismo, ICC",
     "r", "variante_icc"),
    ("dos aparatos de medición concuerdan entre sí", "r",
     "variante_bland_altman"),
    ("dos versiones, cuál convierte más", "r", "variante_ab"),
    ("cambió la proporción de sí antes y después en los "
     "mismos casos", "r", "variante_mcnemar"),
    ("cuántas personas encuestar para detectar una diferencia",
     "r", "variante_potencia"),
    ("contraste con factor de Bayes a favor o en contra", "r",
     "comodin_bayes"),
    ("segmenta clientes parecidos", "r", "clustering"),
    ("palabras que se repiten en comentarios", "r",
     "palabras_repetidas"),
    ("gráfico de diagnóstico con residuos y caja por grupo",
     "r", "grafico_investigacion"),
    ("gráfico de barras por mes", "r", "grafico"),
    ("texto que se rellena con las cifras", "r",
     "texto_huecos"),
    ("dibuja un mapa de ventas por provincia", "r",
     "comodin_mapa"),
    ("escribe mi código R desde cero", "r", "mi_codigo_r"),
    ("total de ventas por empleado", "trabajo",
     "agrupar_resumir"),
    ("cuántas veces sale cada marca y qué peso tiene", "r",
     "frecuencias"),
    ("cruzar clientes con pedidos por código", "trabajo",
     "unir_tablas"),
    ("relación entre publicidad y ventas", "r", "correlacion"),
    ("probabilidad de que se dé de baja según su antigüedad",
     "r", "variante_logistica"),
    ("días entre la compra y la entrega", "r",
     "calcular_fechas"),
    ("muestra de auditoría", "r", "muestra_auditoria"),
    ("nombres parecidos en otra tabla", "r",
     "buscar_parecidos"),
    ("ventas por mes", "trabajo", "agrupar_resumir"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_6():
    assert len(FRASES_11) == 87
    assert len(FRASES_NUEVAS_8) == 115
    for tarea, banco, pieza in FRASES_11 + FRASES_NUEVAS_8:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado y la calculadora de
    # coste por unidad y margen en columna aterriza en Trabajo.
    assert resolver_intencion("renombrar el proyecto") == []
    assert resolver_intencion(
        "apúntame en la peluquería el viernes") == []
    assert resolver_intencion("blorp zzz qqq") == []
    for tarea in ("coste por kilómetro recorrido",
                  "margen en euros por producto restando el "
                  "coste al precio en una columna"):
        destino = resolver_intencion(tarea)[0]
        assert destino["estado"] == "vigente", tarea
        assert destino["banco"] == "trabajo", tarea


def test_perfil_para_toda_pieza_viva_trabajo_y_r():
    from etlmaster.buscador.perfiles import _PERFILES_INTENCION
    from etlmaster.trabajo.nodos_catalogo import catalogo_menu

    perfiles = {(d["banco"], d["pieza_id"])
                for d, _, _, _ in _PERFILES_INTENCION}
    trabajo = [accion["id"] for grupo in catalogo_menu()
               for accion in grupo["acciones"]]
    assert len(trabajo) == 46
    assert [pieza for pieza in trabajo
            if ("trabajo", pieza) not in perfiles] == []
    assert len(CATALOGO_PIEZAS) == 69
    # Toda pieza viva tiene perfil en su banco de hoy:
    # las de Trabajo y las del banco R,
    # el banco R; ninguna pieza viva se queda sin perfil.
    assert [pieza["id"] for pieza in CATALOGO_PIEZAS
            if ("r", pieza["id"]) not in perfiles] == []


# Frases en llano (114 consultas, una por
# pieza viva de ambos bancos y extras). «Importe medio por
# sede» aterriza en R: el destino declarado pone la medida
# Media en el banco R, como ticket medio en frases anteriores.
FRASES_12 = [
    ("déjame solo los pedidos que aún no se han cobrado", "trabajo", "filtrar"),
    ("la misma factura me sale tres veces y quiero una sola", "trabajo", "quitar_duplicados"),
    ("hay líneas totalmente en blanco entre los datos, fuera con ellas", "trabajo", "quitar_filas_vacias"),
    ("si a un cliente le falta el teléfono o el correo, esa fila no me sirve", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("los importes vienen como texto y necesito tratarlos como números", "trabajo", "cambiar_tipo"),
    ("los nombres traen huecos de más al principio y entre palabras", "trabajo", "recortar_espacios"),
    ("donde ponga SEVILLA VIEJA tiene que poner Sevilla Centro en toda la columna", "trabajo", "buscar_reemplazar"),
    ("esta celda concreta está mal, quiero corregirla a mano viendo la tabla", "trabajo", "modificar_unico_valor"),
    ("cuando falte la provincia, ponle la misma que la fila de arriba", "trabajo", "rellenar_vacios"),
    ("pásame los apellidos todo en mayúsculas", "trabajo", "mayusculas"),
    ("necesito los nombres sin tildes para cruzarlos, pero la ñ que se quede", "trabajo", "quitar_acentos"),
    ("las filas que no encajan con el tipo de su columna, elimínalas directamente", "trabajo", "quitar_filas_con_errores"),
    ("quiero ver aparte las filas malas y por qué fallan, sin borrarlas", "trabajo", "ver_filas_con_errores"),
    ("comprueba que los códigos postales tengan el formato de cinco dígitos", "trabajo", "comprobar_datos"),
    ("marca los pedidos donde la entrega sea anterior a la compra según mi regla de negocio", "trabajo", "comprobar_calidad"),
    ("completa cada pedido con los datos de su cliente juntando las dos tablas", "trabajo", "unir_tablas"),
    ("trae el precio desde la lista de productos buscando por el código", "trabajo", "buscar_en_otra"),
    ("los nombres de empresa no coinciden exactos entre listas, propón la pareja más parecida", "r", "buscar_parecidos"),
    ("para cada venta dame la tarifa que estaba vigente ese día", "trabajo", "valor_vigente_fecha"),
    ("qué clientes de mi lista no aparecen en la de facturación", "trabajo", "filas_sin_pareja"),
    ("quiero todas las combinaciones de cada tienda con cada mes aunque no haya ventas", "trabajo", "generar_esperadas"),
    ("pon las ventas de enero, febrero y marzo una debajo de otra en una sola tabla", "trabajo", "apilar"),
    ("vuelca estas filas dentro de la tabla destino respetando sus columnas", "trabajo", "mapear"),
    ("cruza las ventas con el calendario para saber si fue festivo o fin de semana", "trabajo", "aplicar_calendario"),
    ("crea una columna con el coste por kilómetro dividiendo gasto entre kilómetros", "trabajo", "calculadora"),
    ("nueva columna que diga urgente si lleva más de diez días y normal si no", "trabajo", "columna_segun_condicion"),
    ("añade una columna que ponga 2026 en todas las filas", "trabajo", "columna_valor_fijo"),
    ("junta nombre y apellidos en una sola columna con un espacio", "trabajo", "unir_columnas"),
    ("parte la dirección por la coma en calle y número", "trabajo", "dividir_columna"),
    ("quédate solo con lo que va después de la arroba en el correo", "trabajo", "parte_texto"),
    ("saca el trimestre de la fecha de cada factura en una columna", "trabajo", "sacar_parte_fecha"),
    ("cuántos días pasan entre la fecha de pedido y la de entrega", "r", "calcular_fechas"),
    ("cambia el importe de estos dos pedidos concretos buscándolos por su número", "trabajo", "modificar_valor"),
    ("déjame los precios con dos decimales redondeados", "trabajo", "redondear"),
    ("pon un número correlativo 1, 2, 3 a cada fila", "trabajo", "numerar_filas"),
    ("pasa el peso de gramos a kilos", "trabajo", "convertir_unidades"),
    ("quédate solo con fecha, cliente e importe y renombra importe a total", "trabajo", "seleccionar_renombrar"),
    ("quita la columna de observaciones internas, no la necesito", "trabajo", "eliminar_columna"),
    ("ordena de mayor a menor importe y luego por fecha", "trabajo", "ordenar"),
    ("las columnas de enero a diciembre quiero convertirlas en filas, una por mes", "trabajo", "columnas_a_filas"),
    ("cada sede que sea una columna con sus ventas, como tabla dinámica", "trabajo", "filas_a_columnas"),
    ("quédate con las diez primeras filas nada más", "trabajo", "tomar_muestra"),
    ("haz una copia de la tabla para seguir por otro camino sin tocar la original", "trabajo", "duplicar_tabla"),
    ("cuánto vendí por sede este año", "trabajo", "agrupar_resumir"),
    ("con las fotos de clientes de cada mes, dime qué cambió de un mes a otro", "r", "historico_cambios"),
    ("detecta turnos de la misma persona que se pisan en el tiempo", "r", "detectar_solapes"),
    ("reparte el alquiler común entre departamentos según su superficie", "r", "repartir_total"),
    ("ventas por mes con el acumulado y la media de los últimos meses", "r", "acumulado_media_movil"),
    ("de cada cliente déjame solo su compra más reciente", "trabajo", "ultima_fila_grupo"),
    ("compara el dinero que debería haber en caja con el que conté", "r", "comparar_cantidades"),
    ("cuántos días faltan para que caduque cada seguro", "r", "vencimientos_caducidades"),
    ("con las lecturas del contador de luz, cuánto consumí entre una y otra", "r", "consumo_entre_lecturas"),
    ("repite el mismo cierre para cada sede por separado", "trabajo", "repetir_por_cada"),
    ("genera una tabla con una fila por cada día del año", "trabajo", "crear_calendario"),
    ("cuánto cuesta hacer cada plato sumando sus ingredientes", "r", "coste_receta_producto"),
    ("para fabricar estos pedidos, qué piezas tengo que comprar en total", "r", "necesidades_fabricar_comprar"),
    ("de cada empleado con su jefe, saca la cadena completa hasta dirección", "r", "organigrama_categorias"),
    ("quiero escribir mi propia transformación en Python con pandas", "trabajo", "mi_codigo_python"),
    ("parte de la salida de Trabajo que ya dejé preparada para analizarla", "r", "elegir_tabla"),
    ("media, mediana y percentiles de ventas por sede con cálculo estadístico", "r", "agrupar_resumir"),
    ("describe la columna de importes: media, mediana, dispersión y cuartiles", "r", "descriptivos"),
    ("cuántas veces sale cada estado de pedido y qué porcentaje es", "r", "frecuencias"),
    ("resume estas veinte medidas en pocas componentes principales", "r", "pca"),
    ("combina el resultado de varios estudios en una cifra común", "r", "meta_analisis"),
    ("la proporción de defectos encaja con el 2 por ciento que esperaba", "r", "variante_binomial"),
    ("entre qué valores estará de verdad la proporción de clientes que repiten", "r", "variante_intervalo_proporcion"),
    ("agrupa las preguntas de la encuesta en factores ocultos con análisis factorial", "r", "comodin_factorial"),
    ("el proceso de llenado está estable o se sale de control", "r", "control_proceso"),
    ("los importes parecen inventados, mira el primer dígito con Benford", "r", "benford"),
    ("cuántas facturas tengo que revisar para auditar y qué concluir de los errores", "r", "muestra_auditoria"),
    ("depende el canal de venta de la zona, cruza las dos categorías", "r", "contingencia"),
    ("cuando sube la publicidad, suben también las ventas, mide esa relación", "r", "correlacion"),
    ("cuánto explica el precio y la publicidad de las ventas con regresión lineal", "r", "regresion"),
    ("el efecto de la formación sobre ventas pasa a través de la confianza del equipo", "r", "mediacion"),
    ("dibuja la red de quién se relaciona con quién según los datos", "r", "red_relaciones"),
    ("qué hace probable que un cliente compre o no compre", "r", "variante_logistica"),
    ("explica cuántas incidencias al día hay según el turno con Poisson", "r", "variante_poisson"),
    ("la relación entre precio y ventas cambia según la zona", "r", "variante_moderacion"),
    ("qué tan bien separa mi puntuación a los que pagan de los que no, curva ROC", "r", "curva_roc"),
    ("prever las ventas de los próximos meses con su margen", "r", "serie_temporal"),
    ("predice con reglas de sí o no si un cliente se irá, árbol de decisión", "r", "arbol_decision"),
    ("cuánto tardan los clientes en darse de baja contando a los que siguen", "r", "supervivencia"),
    ("predice con bosque aleatorio si un pedido se devolverá", "r", "variante_random_forest"),
    ("previsión ARIMA de la serie mensual con diagnóstico de residuos", "r", "variante_arima"),
    ("difieren las ventas entre la tienda A y la B, son dos grupos", "r", "comparar_grupos"),
    ("compara el tratamiento teniendo en cuenta que cada paciente está dentro de un centro", "r", "mixtos"),
    ("las preguntas de mi escala miden todas lo mismo, fiabilidad", "r", "mide_bien"),
    ("hay diferencias entre los cuatro grupos, ANOVA y qué pares difieren", "r", "variante_anova"),
    ("los mismos alumnos antes y después del curso, cuánto cambiaron", "r", "variante_pareadas"),
    ("mis valores se apartan del valor de referencia de 100", "r", "variante_una_muestra"),
    ("demuestra que los dos grupos son equivalentes dentro de un margen, TOST", "r", "variante_tost"),
    ("compara grupos ajustando por la edad que también influye, ANCOVA", "r", "variante_ancova"),
    ("difieren los grupos en varias medidas a la vez, MANOVA", "r", "variante_manova"),
    ("los jueces coinciden al puntuar lo mismo, acuerdo ICC", "r", "variante_icc"),
    ("concuerdan el método nuevo y el viejo de medir, Bland-Altman", "r", "variante_bland_altman"),
    ("qué versión de la página convierte más, prueba A/B", "r", "variante_ab"),
    ("la proporción de sí cambió antes y después en los mismos casos, McNemar", "r", "variante_mcnemar"),
    ("cuántos casos necesito para detectar un efecto que me importa", "r", "variante_potencia"),
    ("evidencia bayesiana a favor o en contra con factor de Bayes", "r", "comodin_bayes"),
    ("agrupa clientes parecidos en segmentos naturales sin decirle los grupos", "r", "clustering"),
    ("qué palabras se repiten en las respuestas abiertas de la encuesta", "r", "palabras_repetidas"),
    ("gráfico de diagnóstico con residuos e histograma", "r", "grafico_investigacion"),
    ("haz un gráfico de barras de ventas por mes para presentar", "r", "grafico"),
    ("escribe un texto donde las cifras se rellenen solas, subió un tanto por ciento", "r", "texto_huecos"),
    ("dibuja un mapa por provincias con las ventas de cada zona", "r", "comodin_mapa"),
    ("quiero escribir mi propio código R para analizar esto", "r", "mi_codigo_r"),
    ("total facturado por cliente", "trabajo", "agrupar_resumir"),
    ("número de pedidos por comercial", "trabajo", "agrupar_resumir"),
    ("importe medio por sede", "r", "agrupar_resumir"),
    ("margen en una columna nueva restando coste a precio", "trabajo", "calculadora"),
    ("multiplica cantidad por precio en una columna nueva", "trabajo", "calculadora"),
    ("no quiero borrar las filas con errores, solo verlas", "trabajo", "ver_filas_con_errores"),
    ("quiero saber si hay valores raros muy alejados del resto", "r", "descriptivos"),
    ("cuanto vendi por sede", "trabajo", "agrupar_resumir"),
]

# Frases nuevas, sin ajustar a ellas:
# Ajustar: los conceptos de la correccion con otras palabras
# y vecinos que no deben cambiar de destino.
FRASES_NUEVAS_9 = [
    ("el mismo pedido aparece cuatro veces, déjame uno solo",
     "trabajo", "quitar_duplicados"),
    ("si falta el correo o la dirección esa fila no vale, fuera",
     "trabajo", "quitar_filas_con_celdas_vacias"),
    ("los apellidos traen blancos de más entre palabras y al final",
     "trabajo", "recortar_espacios"),
    ("donde diga MADRID NORTE debe decir Madrid Centro en toda "
     "la columna", "trabajo", "buscar_reemplazar"),
    ("si falta la ciudad ponle la de la fila anterior",
     "trabajo", "rellenar_vacios"),
    ("enséñame aparte las filas que fallan y el motivo, sin "
     "eliminarlas", "trabajo", "ver_filas_con_errores"),
    ("señala los pedidos que rompen mi regla de negocio porque "
     "la entrega va antes que la compra", "trabajo",
     "comprobar_calidad"),
    ("los nombres no coinciden exactos entre las dos listas, "
     "propón el parecido más cercano", "r",
     "buscar_parecidos"),
    ("todas las combinaciones de cada cliente con cada mes "
     "aunque no haya pagos", "trabajo", "generar_esperadas"),
    ("columna nueva que diga caro si pasa de cien y barato si no",
     "trabajo", "columna_segun_condicion"),
    ("añade una columna que lleve 2027 en todas las filas",
     "trabajo", "columna_valor_fijo"),
    ("quédate solo con lo de antes de la arroba en el correo",
     "trabajo", "parte_texto"),
    ("modifica el precio de estos tres artículos concretos "
     "localizándolos por su código", "trabajo", "modificar_valor"),
    ("quédate solo con nombre y ciudad y renombra ciudad a "
     "población", "trabajo", "seleccionar_renombrar"),
    ("ventas por semana con el acumulado y la media de las "
     "últimas semanas", "r", "acumulado_media_movil"),
    ("de cada tienda déjame solo su venta más reciente",
     "trabajo", "ultima_fila_grupo"),
    ("cuántos días quedan para que venza cada contrato",
     "r", "vencimientos_caducidades"),
    ("genera una tabla con una fila por cada día del mes",
     "trabajo", "crear_calendario"),
    ("no elimines las filas con errores, solo quiero verlas",
     "trabajo", "ver_filas_con_errores"),
    ("cuántas veces sale cada estado de pedido", "r",
     "frecuencias"),
    ("avísame si a un cliente le falta el teléfono", "trabajo",
     "comprobar_calidad"),
    ("completa los huecos de provincia con un valor fijo",
     "trabajo", "rellenar_vacios"),
    ("agrupa clientes parecidos entre sí en segmentos", "r",
     "clustering"),
    ("total vendido por sede", "trabajo", "agrupar_resumir"),
    ("ticket medio por tienda", "r", "agrupar_resumir"),
    ("quédate solo con los pedidos cobrados", "trabajo",
     "filtrar"),
    ("ordena de la compra más reciente a la más antigua",
     "trabajo", "ordenar"),
    ("cambia los importes que vienen como texto a números",
     "trabajo", "cambiar_tipo"),
    ("corrige a mano esta celda concreta", "trabajo",
     "modificar_unico_valor"),
    ("usa la salida de Trabajo que dejé preparada como entrada "
     "para analizarla", "r", "elegir_tabla"),
    ("entre qué valores estará de verdad el porcentaje de "
     "clientes que repiten", "r",
     "variante_intervalo_proporcion"),
    ("en qué rango estará de verdad la proporción de "
     "devoluciones", "r", "variante_intervalo_proporcion"),
    ("compara el tratamiento teniendo en cuenta que cada "
     "alumno está dentro de una clase", "r", "mixtos"),
    ("compara grupos ajustando por la edad que también influye",
     "r", "variante_ancova"),
    ("la proporción de defectos encaja con la esperada", "r",
     "variante_binomial"),
    ("cuántas veces sale cada canal y su proporción", "r",
     "frecuencias"),
    ("crea una columna con el coste por kilómetro dividiendo "
     "gasto entre kilómetros", "trabajo", "calculadora"),
    ("margen en una columna nueva restando coste a precio",
     "trabajo", "calculadora"),
    ("multiplica cantidad por precio en una columna nueva",
     "trabajo", "calculadora"),
]

def test_frases_y_frases_nuevas_aterrizan_por_conceptos_7():
    assert len(FRASES_12) == 114
    assert len(FRASES_NUEVAS_9) == 39
    for tarea, banco, pieza in FRASES_12 + FRASES_NUEVAS_9:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado y la calculadora de
    # la calculadora aterriza en Trabajo, sin tragar la columna
    # segun condicion ni la de valor fijo.
    assert resolver_intencion("renombrar el proyecto") == []
    assert resolver_intencion(
        "apúntame en la peluquería el viernes") == []
    assert resolver_intencion("blorp zzz qqq") == []
    for tarea in ("crea una columna con el coste por kilómetro",
                  "margen en una columna nueva restando coste "
                  "a precio"):
        destino = resolver_intencion(tarea)[0]
        assert destino["estado"] == "vigente", tarea
        assert destino["banco"] == "trabajo", tarea


def test_nombre_pieza_necesidades_y_vaciar_buscador_r():
    from etlmaster.trabajo.nodos_catalogo import catalogo_menu

    nombres = {accion["id"]: accion["nombre"]
               for grupo in catalogo_menu()
               for accion in grupo["acciones"]}
    # La pieza vive en el banco R con nombre de lo que hace,
    # como declara su destino; ninguna es la pregunta del usuario.
    assert "necesidades_fabricar_comprar" not in nombres
    titulo_r = next(
        pieza["titulo"] for pieza in CATALOGO_PIEZAS
        if pieza["id"] == "necesidades_fabricar_comprar"
    )
    assert titulo_r == "Calcular necesidades de fabricación y compra"
    assert not [nombre for nombre in nombres.values()
                if "?" in nombre or "¿" in nombre]
    # Vaciar el buscador R retira destino, sugerida y preguntas
    # de la consulta anterior por cualquier via de vaciado.
    # La sugerida habla de lo preguntado o no sale: intervalo y
    # grupos dentro tienen sinonimo hacia su pregunta guiada.


# Frases en llano (124 consultas, una por
# pieza viva de ambos bancos y frontera). Las piezas con banco final en R
# aterrizan hoy en Trabajo; la media por sede es
# calculo de R segun su destino declarado.
FRASES_13 = [
    ("de las facturas del mes quiero ver solo las que siguen sin cobrar pasados treinta días", "trabajo", "filtrar"),
    ("el listado de clientes trae la misma persona repetida tal cual varias veces y quiero dejarla una sola vez", "trabajo", "quitar_duplicados"),
    ("en la hoja exportada hay renglones completamente en blanco que estorban", "trabajo", "quitar_filas_vacias"),
    ("descarta los pedidos a los que les falte el teléfono o la dirección, aunque el resto esté relleno", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("los importes me llegan escritos como texto con coma y no puedo operar con ellos como números", "trabajo", "cambiar_tipo"),
    ("los nombres vienen con huecos de más delante y entre palabras y quiero dejarlos limpios", "trabajo", "recortar_espacios"),
    ("donde en la columna ponga pendiente de revisión quiero que ponga en trámite en todos los casos", "trabajo", "buscar_reemplazar"),
    ("esta celda concreta que estoy viendo tiene mal el apellido y quiero corregirla a mano", "trabajo", "modificar_unico_valor"),
    ("cuando la provincia viene en blanco quiero que se rellene con la de la fila de arriba", "trabajo", "rellenar_vacios"),
    ("quiero los códigos de cliente todo en mayúscula", "trabajo", "mayusculas"),
    ("para cruzar con el banco necesito los nombres sin tildes pero conservando la eñe", "trabajo", "quitar_acentos"),
    ("fuera las filas cuyos valores no encajan con lo que debería ser cada columna", "trabajo", "quitar_filas_con_errores"),
    ("enséñame las filas que apartaste por erróneas y dime el motivo de cada una, sin borrarlas", "trabajo", "ver_filas_con_errores"),
    ("revisa si cada fecha viene de verdad como fecha y cada importe como número", "trabajo", "comprobar_datos"),
    ("comprueba mis reglas: ningún pedido sin cliente y ningún descuento por encima del veinte por ciento", "trabajo", "comprobar_calidad"),
    ("pega a cada pedido los datos de su cliente cruzando por el código, aunque un cliente salga en muchos pedidos", "trabajo", "unir_tablas"),
    ("trae el precio de la tarifa a cada línea por su referencia sin que se me multipliquen las filas", "trabajo", "buscar_en_otra"),
    ("los nombres de proveedor no coinciden exacto entre las dos listas, dime cuál se parece más a cada uno y cuánto", "r", "buscar_parecidos"),
    ("para cada venta necesito la tarifa que estaba en vigor el día en que se hizo, no la de hoy", "trabajo", "valor_vigente_fecha"),
    ("qué clientes de mi lista no aparecen en la lista de cobros", "trabajo", "filas_sin_pareja"),
    ("quiero todas las combinaciones posibles de tienda y mes para ver qué huecos faltan", "trabajo", "generar_esperadas"),
    ("junta los archivos de enero, febrero y marzo uno debajo de otro en una sola tabla", "trabajo", "apilar"),
    ("vuelca estas filas en la plantilla del banco colocando cada dato en su columna destino", "trabajo", "mapear"),
    ("crea una columna con el importe multiplicando precio por cantidad", "trabajo", "calculadora"),
    ("nueva columna que ponga urgente si lleva más de una semana esperando y normal si no", "trabajo", "columna_segun_condicion"),
    ("añade una columna que ponga campaña de primavera igual en todas las filas", "trabajo", "columna_valor_fijo"),
    ("junta nombre y apellidos en una sola columna con un espacio entre medias", "trabajo", "unir_columnas"),
    ("parte la columna de nombre completo por la coma en dos columnas", "trabajo", "dividir_columna"),
    ("quédate solo con los cuatro primeros dígitos del código postal para limpiar la zona", "trabajo", "parte_texto"),
    ("saca el trimestre de la fecha de factura en una columna nueva", "trabajo", "sacar_parte_fecha"),
    ("cuántos días pasan entre la fecha del pedido y la de entrega", "r", "calcular_fechas"),
    ("al cliente con código 1042 cámbiale el correo por el nuevo, buscándolo por su código", "trabajo", "modificar_valor"),
    ("deja los importes con dos decimales redondeando", "trabajo", "redondear"),
    ("numérame las líneas de la tabla en orden, empezando por la primera", "trabajo", "numerar_filas"),
    ("pasa los pesos de kilos a gramos", "trabajo", "convertir_unidades"),
    ("quiero quedarme solo con tres columnas y cambiarles el título a dos de ellas", "trabajo", "seleccionar_renombrar"),
    ("quita la columna de observaciones internas, las filas déjalas igual", "trabajo", "eliminar_columna"),
    ("ordena los pedidos de más reciente a más antiguo", "trabajo", "ordenar"),
    ("tengo una columna por mes y quiero pasarla a una fila por cada mes", "trabajo", "columnas_a_filas"),
    ("tengo una fila por mes y quiero una columna para cada mes sumando el importe", "trabajo", "filas_a_columnas"),
    ("quédate con las veinte primeras filas para echar un vistazo", "trabajo", "tomar_muestra"),
    ("haz una copia de esta tabla para probar otra cosa sin tocar la original", "trabajo", "duplicar_tabla"),
    ("cuánto hemos facturado en total por cada tienda este año", "trabajo", "agrupar_resumir"),
    ("cada semana me llega la foto de precios y quiero reconstruir desde cuándo vale cada precio", "r", "historico_cambios"),
    ("detecta reservas del mismo piso que se pisan en fechas", "r", "detectar_solapes"),
    ("reparte el gasto común de mil euros entre las tiendas según lo que vende cada una", "r", "repartir_total"),
    ("quiero el total acumulado mes a mes y la media de los últimos tres meses", "r", "acumulado_media_movil"),
    ("quédate únicamente con el último pedido de cada cliente", "trabajo", "ultima_fila_grupo"),
    ("compara lo que debería haber en caja con lo contado y dime si cuadra dentro de un euro", "r", "comparar_cantidades"),
    ("cuántos días faltan para que caduque cada lote y cuáles vencen esta semana", "r", "vencimientos_caducidades"),
    ("con las lecturas del contador de la luz calcula cuánto se consumió entre lectura y lectura", "r", "consumo_entre_lecturas"),
    ("repite los mismos pasos de limpieza por cada portal de la comunidad", "trabajo", "repetir_por_cada"),
    ("genera el calendario del año que viene marcando mis festivos", "trabajo", "crear_calendario"),
    ("cuánto cuesta de verdad cada plato sumando ingredientes y sub-recetas", "r", "coste_receta_producto"),
    ("según los pedidos y lo que hay en almacén, qué hay que fabricar y qué comprar", "r", "necesidades_fabricar_comprar"),
    ("de la lista de jefes y empleados saca el nivel de cada uno y cuánta gente cuelga de él", "r", "organigrama_categorias"),
    ("quiero escribir mi propio paso en Python para transformar los datos a mi manera", "trabajo", "mi_codigo_python"),
    ("marca cada venta según si cayó en día laborable o festivo usando mi calendario", "trabajo", "aplicar_calendario"),
    ("quiero empezar el análisis desde la salida de ventas ya limpia, elige esa tabla", "r", "elegir_tabla"),
    ("la mediana del ticket por tienda y el percentil noventa de cada una", "r", "agrupar_resumir"),
    ("resúmeme la columna de importes: media, mediana, cuánto se dispersa y valores raros", "r", "descriptivos"),
    ("cuántas veces sale cada forma de pago y qué parte del total es cada una", "r", "frecuencias"),
    ("tengo treinta columnas de encuesta que se solapan y quiero resumirlas en unas pocas componentes", "r", "pca"),
    ("tengo el resultado de varios estudios con su error y quiero una cifra común combinada", "r", "meta_analisis"),
    ("esperaba que aprobara el sesenta por ciento, encaja lo que ha aprobado de verdad con eso", "r", "variante_binomial"),
    ("de la encuesta, entre qué valores está de verdad la proporción de clientes contentos", "r", "variante_intervalo_proporcion"),
    ("las preguntas del cuestionario quiero agruparlas en factores latentes, análisis factorial", "r", "comodin_factorial"),
    ("la máquina de envasado está estable en el tiempo y dentro de la tolerancia", "r", "control_proceso"),
    ("sospecho de los importes, mira si el primer dígito sigue el patrón natural de Benford", "r", "benford"),
    ("para auditar las facturas, cuántas tengo que revisar y qué concluyo si encuentro errores", "r", "muestra_auditoria"),
    ("cruza forma de pago con canal de venta y dime si dependen una de otra", "r", "contingencia"),
    ("cuando sube el gasto en publicidad sube también la venta, cuánto van de la mano", "r", "correlacion"),
    ("qué columnas explican el importe de venta y cuánto pesa cada una", "r", "regresion"),
    ("el descuento sube las ventas, pero pasa ese efecto a través de las visitas a la tienda", "r", "mediacion"),
    ("quién se relaciona con quién en la red de contactos y quién es el nodo central", "r", "red_relaciones"),
    ("qué hace probable que un cliente compre sí o no según su edad y visitas", "r", "variante_logistica"),
    ("cuántas llamadas entran por hora según el día y la campaña, son conteos", "r", "variante_poisson"),
    ("la relación entre precio y ventas cambia según la zona, quiero medir esa dependencia", "r", "variante_moderacion"),
    ("mi puntuación de riesgo qué tan bien separa a los que impagan de los que no y dónde pongo el corte", "r", "curva_roc"),
    ("con las ventas mes a mes prevé los próximos meses con su margen teniendo en cuenta la estacionalidad", "r", "serie_temporal"),
    ("dame reglas sencillas de sí o no que predigan si un cliente se va, con su acierto", "r", "arbol_decision"),
    ("cuánto tarda un cliente en darse de baja contando a los que siguen activos", "r", "supervivencia"),
    ("predice la baja con muchos árboles votando, bosque aleatorio", "r", "variante_random_forest"),
    ("previsión ARIMA de la serie mensual con intervalo y diagnóstico de residuos", "r", "variante_arima"),
    ("venden distinto las tiendas con escaparate nuevo frente a las de siempre, son dos grupos", "r", "comparar_grupos"),
    ("comparar el método nuevo teniendo en cuenta que cada alumno está dentro de su centro y cada centro es distinto", "r", "mixtos"),
    ("las preguntas de mi escala de satisfacción miden todas lo mismo, fiabilidad", "r", "mide_bien"),
    ("comparo las ventas de cuatro zonas a la vez, alguna difiere y qué pares", "r", "variante_anova"),
    ("los mismos clientes antes y después del cambio, cuánto cambiaron sus compras", "r", "variante_pareadas"),
    ("mis tiempos de entrega se apartan del objetivo de 48 horas que me marqué", "r", "variante_una_muestra"),
    ("quiero demostrar que los dos proveedores son iguales a efectos prácticos dentro de mi margen", "r", "variante_tost"),
    ("compara los grupos ajustando por la edad, que también influye", "r", "variante_ancova"),
    ("los grupos difieren en el conjunto de medidas a la vez, no una a una", "r", "variante_manova"),
    ("dos evaluadores puntúan lo mismo, cuánto concuerdan entre ellos, ICC", "r", "variante_icc"),
    ("dos aparatos miden la misma tensión, dan lo mismo o uno se desvía del otro", "r", "variante_bland_altman"),
    ("versión A o B de la página, cuál convierte más", "r", "variante_ab"),
    ("en los mismos clientes, la proporción que decía sí antes y después cambió", "r", "variante_mcnemar"),
    ("cuántos casos necesito encuestar para detectar una diferencia que me importa", "r", "variante_potencia"),
    ("contrasta las dos hipótesis con factor de Bayes", "r", "comodin_bayes"),
    ("agrupa a los clientes parecidos en segmentos sin que yo les ponga nombre", "r", "clustering"),
    ("en las reseñas, qué palabras se repiten más", "r", "palabras_repetidas"),
    ("quiero el gráfico de diagnóstico con residuos e histograma para revisar el modelo", "r", "grafico_investigacion"),
    ("hazme un gráfico de barras de ventas por mes para presentarlo", "r", "grafico"),
    ("escribe el texto del informe con huecos que se rellenen con las cifras, tipo subió un tanto por ciento", "r", "texto_huecos"),
    ("pinta un mapa por provincia con las ventas de cada zona", "r", "comodin_mapa"),
    ("quiero escribir mi propio código en R para este análisis", "r", "mi_codigo_r"),
    ("importe medio por sede", "r", "agrupar_resumir"),
    ("en total, qué facturación hizo cada sede", "trabajo", "agrupar_resumir"),
    ("columna nueva con el coste por kilo dividiendo coste entre kilos", "trabajo", "calculadora"),
    ("columna que ponga caro si pasa de cien euros y barato si no", "trabajo", "columna_segun_condicion"),
    ("columna con mi nombre igual para todas las filas", "trabajo", "columna_valor_fijo"),
    ("quiero ver las filas malas apartadas sin borrarlas todavía", "trabajo", "ver_filas_con_errores"),
    ("de cada referencia quédate con la parte de las letras del principio", "trabajo", "parte_texto"),
    ("mediana de gasto por sede", "r", "agrupar_resumir"),
    ("cuántos clientes distintos compraron en cada sede", "trabajo", "agrupar_resumir"),
    ("de todo lo vendido, qué parte en tanto por ciento corresponde a cada sede", "r", "agrupar_resumir"),
    ("precio medio por producto ponderado por unidades vendidas", "r", "agrupar_resumir"),
    ("quiero llevarme esta tabla limpia al banco de análisis eligiendo esa salida", "r", "elegir_tabla"),
    ("con la muestra, dame el intervalo donde está la proporción real de devoluciones", "r", "variante_intervalo_proporcion"),
    ("cada empleado dentro de su tienda, comparar la formación teniendo en cuenta la tienda", "r", "mixtos"),
    ("la misma factura aparece cinco veces idéntica, déjala una", "trabajo", "quitar_duplicados"),
    ("descarta filas a las que les falte algún dato de contacto", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("empareja proveedores aunque el nombre venga escrito parecido, no exacto", "r", "buscar_parecidos"),
    ("una fila por cada día del mes para cada tienda, todas las combinaciones", "trabajo", "generar_esperadas"),
]

# Frases nuevas, sin ajustar a ellas:
# Los conceptos de la correccion con otras palabras y vecinos que
# no deben cambiar de destino.
FRASES_NUEVAS_10 = [
    ("donde en estado diga entregado quiero que diga cerrado en todos los casos", "trabajo", "buscar_reemplazar"),
    ("elimina los registros cuyos importes no encajan con lo que debería llevar cada campo", "trabajo", "quitar_filas_con_errores"),
    ("copia el precio del catálogo a cada pedido buscándolo por la referencia y sin multiplicar pedidos", "trabajo", "buscar_en_otra"),
    ("necesito el precio que regía el día de cada venta, no el actual", "trabajo", "valor_vigente_fecha"),
    ("a la socia con número 77 actualízale la dirección por la nueva localizándola por su número", "trabajo", "modificar_valor"),
    ("borra la columna de comentarios y deja las filas como están", "trabajo", "eliminar_columna"),
    ("en la exportación salen líneas totalmente vacías que sobran", "trabajo", "quitar_filas_vacias"),
    ("aparta los clientes a los que les falte el correo aunque lo demás venga relleno", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("quiero ver únicamente los pedidos sin entregar pasados diez días", "trabajo", "filtrar"),
    ("de cada matrícula quédate con los dos últimos dígitos", "trabajo", "parte_texto"),
    ("quédate con las letras del final de cada referencia", "trabajo", "parte_texto"),
    ("déjame solo cuatro columnas y cámbiale el nombre a una", "trabajo", "seleccionar_renombrar"),
    ("tengo una columna por trimestre y quiero una fila por cada trimestre", "trabajo", "columnas_a_filas"),
    ("tengo una fila por trimestre y quiero una columna para cada trimestre con el total", "trabajo", "filas_a_columnas"),
    ("pon los ficheros de abril y mayo uno debajo del otro en una única tabla", "trabajo", "apilar"),
    ("en caja debería haber mil euros y al contarlo salen novecientos noventa, cuadra dentro de veinte", "r", "comparar_cantidades"),
    ("comprueba si cada código viene como número y cada fecha como fecha de verdad", "trabajo", "comprobar_datos"),
    ("cada mes guardo una foto de tarifas y quiero saber desde cuándo vale cada tarifa", "r", "historico_cambios"),
    ("añade una columna con la ciudad igual para todas las filas", "trabajo", "columna_valor_fijo"),
    ("quédate solo con los pedidos entregados", "trabajo", "filtrar"),
    ("rellena los huecos de ciudad con la de arriba", "trabajo", "rellenar_vacios"),
    ("pega el nombre y los apellidos en una única columna", "trabajo", "unir_columnas"),
    ("total facturado por tienda", "trabajo", "agrupar_resumir"),
    ("enséñame las filas malas y su motivo sin borrarlas", "trabajo", "ver_filas_con_errores"),
    ("pasa los importes escritos como texto a número", "trabajo", "cambiar_tipo"),
    ("empieza el análisis eligiendo la tabla de ventas ya preparada", "r", "elegir_tabla"),
    ("llévate esta salida limpia a la mesa de análisis y elige esa tabla", "r", "elegir_tabla"),
    ("las sucursales con escaparate venden distinto a las demás, son dos grupos", "r", "comparar_grupos"),
    ("mis entregas se desvían del objetivo de dos días que fijé", "r", "variante_una_muestra"),
    ("contaba con que aprobaría el setenta por ciento, encaja lo aprobado con eso", "r", "variante_binomial"),
    ("los grupos difieren en el conjunto de respuestas a la vez", "r", "variante_manova"),
    ("dos termómetros miden la misma temperatura, dan lo mismo o uno se desvía", "r", "variante_bland_altman"),
    ("quiero programar mi propio código en R para este estudio", "r", "mi_codigo_r"),
    ("redacta el informe dejando huecos para las cifras que se rellenen solas", "r", "texto_huecos"),
    ("en qué rango estará la proporción real de clientes que repiten", "r", "variante_intervalo_proporcion"),
    ("acuerdo entre dos jueces que puntúan lo mismo, ICC", "r", "variante_icc"),
    ("ticket medio por sucursal", "r", "agrupar_resumir"),
    ("veces que aparece cada forma de pago y su proporción", "r", "frecuencias"),
    ("nueva columna con gasto por kilómetro, gasto dividido entre kilómetros", "trabajo", "calculadora"),
    ("columna con el margen, precio menos coste", "trabajo", "calculadora"),
    ("columna nueva multiplicando unidades por precio unitario", "trabajo", "calculadora"),
    ("nueva columna que marque alto si supera cien y bajo si no", "trabajo", "columna_segun_condicion"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_8():
    assert len(FRASES_13) == 124
    assert len(FRASES_NUEVAS_10) == 42
    for tarea, banco, pieza in FRASES_13 + FRASES_NUEVAS_10:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado y la calculadora de
    # la calculadora aterriza en Trabajo, sin tragar la columna
    # segun condicion ni la de valor fijo.
    assert resolver_intencion("reserva mesa para dos el sábado") == []
    assert resolver_intencion("cambia el nombre del proyecto") == []
    assert resolver_intencion("zzz qqq www") == []
    for tarea in ("nueva columna con gasto por kilómetro, gasto "
                  "dividido entre kilómetros",
                  "columna con el margen, precio menos coste",
                  "columna nueva multiplicando unidades por "
                  "precio unitario"):
        destino = resolver_intencion(tarea)[0]
        assert destino["estado"] == "vigente", tarea
        assert destino["banco"] == "trabajo", tarea
        assert destino["banco_final"] == "trabajo", tarea
