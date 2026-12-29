"""Frases en llano aterrizan por oficio: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)

# La estructura manda sobre la palabra
# suelta (una sola casilla escrita mal, filas que no se
# pueden interpretar quitadas o ensenadas aparte segun
# el verbo, un mes debajo de otro en una sola tabla,
# duplicar cada valor en su misma columna, conteo por
# periodo segun otra columna, delegaciones
# considerando juntas varias medidas, dos instrumentos
# midiendo lo mismo con la diferencia frente a su
# media, participantes que hacen falta con potencia,
# el articulo mas reciente de cada comprador, el
# cuartil segun el canal y el formato negando las
# reglas internas). Variantes redactadas distinto de
#  con vecinos y negaciones en ambos
# ordenes.
FRASES_53 = [
    ('corrige solo la celda del precio de este pedido, que está mal escrita', 'trabajo', 'modificar_unico_valor'),
    ('arregla únicamente el valor del descuento en esta factura porque lo puse mal', 'trabajo', 'modificar_unico_valor'),
    ('rectifica únicamente la casilla del descuento de esta factura, que la escribí mal, sin sustituir «Av.» por «Avenida» en todas las direcciones', 'trabajo', 'modificar_unico_valor'),
    ('sin sustituir «Av.» por «Avenida» en todas las direcciones, rectifica únicamente la casilla del descuento de esta factura, que la escribí mal', 'trabajo', 'modificar_unico_valor'),
    ('sustituye «Av.» por «Avenida» en todas las direcciones postales', 'trabajo', 'buscar_reemplazar'),
    ('sustituye «Av.» por «Avenida» en todas las direcciones, sin rectificar una casilla mal escrita', 'trabajo', 'buscar_reemplazar'),
    ('sin rectificar una casilla mal escrita, sustituye «Av.» por «Avenida» en todas las direcciones', 'trabajo', 'buscar_reemplazar'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('descarta los partes cuyo importe trae letras y no se puede interpretar como número', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina las líneas con valores imposibles de la tabla', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina los albaranes cuyo peso trae letras y no se puede interpretar como cantidad, sin enseñármelos aparte para inspeccionarlos', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelos aparte para inspeccionarlos, elimina los albaranes cuyo peso trae letras y no se puede interpretar como cantidad', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame aparte las líneas con valores imposibles para inspeccionarlas', 'trabajo', 'ver_filas_con_errores'),
    ('muéstrame aparte los registros inválidos para revisarlos conservándolos en la tabla', 'trabajo', 'ver_filas_con_errores'),
    ('enséñame aparte las líneas con valores imposibles para inspeccionarlas, sin eliminarlas de la tabla', 'trabajo', 'ver_filas_con_errores'),
    ('sin eliminarlas de la tabla, enséñame aparte las líneas con valores imposibles para inspeccionarlas', 'trabajo', 'ver_filas_con_errores'),
    ('pasa las cantidades escritas como texto a importe numérico', 'trabajo', 'cambiar_tipo'),
    ('retira las inscripciones a las que les falta el correo obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('coloca las ventas de enero debajo de las de febrero en una única tabla con las mismas columnas', 'trabajo', 'apilar'),
    ('pon los pedidos de marzo encima de los de abril en una sola tabla', 'trabajo', 'apilar'),
    ('pon los partes de marzo debajo de los de abril en una sola tabla con idénticas columnas, sin quitar las fichas repetidas idénticas dejando una copia', 'trabajo', 'apilar'),
    ('sin quitar las fichas repetidas idénticas dejando una copia, pon los partes de marzo debajo de los de abril en una sola tabla con idénticas columnas', 'trabajo', 'apilar'),
    ('quita las fichas repetidas idénticas de clientes dejando una sola copia', 'trabajo', 'quitar_duplicados'),
    ('quita las fichas repetidas idénticas dejando una sola copia, sin poner los partes de marzo debajo de los de abril en una sola tabla', 'trabajo', 'quitar_duplicados'),
    ('sin poner los partes de marzo debajo de los de abril en una sola tabla, quita las fichas repetidas idénticas dejando una sola copia', 'trabajo', 'quitar_duplicados'),
    ('une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('pasa cada columna a la columna equivalente de mi plantilla nueva según la correspondencia', 'trabajo', 'mapear'),
    ('triplica cada valor de la columna de puntos dejándolo en la misma columna', 'trabajo', 'modificar_valor'),
    ('multiplica por dos cada importe en su misma columna', 'trabajo', 'modificar_valor'),
    ('duplica cada valor de la columna de puntos dejándolo en la misma columna, sin añadir una columna con valor fijo', 'trabajo', 'modificar_valor'),
    ('sin añadir una columna con valor fijo, duplica cada valor de la columna de puntos dejándolo en la misma columna', 'trabajo', 'modificar_valor'),
    ('añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('añade una columna con valor fijo, sin duplicar cada valor en la misma columna', 'trabajo', 'columna_valor_fijo'),
    ('sin duplicar cada valor en la misma columna, añade una columna con valor fijo', 'trabajo', 'columna_valor_fijo'),
    ('duplica la tabla de pedidos', 'trabajo', 'duplicar_tabla'),
    ('explica el número de llamadas por día según los agentes de guardia, como conteo', 'r', 'variante_poisson'),
    ('modela cuántas incidencias por mes hay según las horas de uso, como tasa', 'r', 'variante_poisson'),
    ('modela el número de averías por semana según las horas de funcionamiento, como conteo, sin estimar cuánto se tarda hasta la avería', 'r', 'variante_poisson'),
    ('sin estimar cuánto se tarda hasta la avería, modela el número de averías por semana según las horas de funcionamiento, como conteo', 'r', 'variante_poisson'),
    ('estima cuánto se tarda hasta la próxima avería', 'r', 'supervivencia'),
    ('estima cuánto se tarda hasta la avería, sin modelar el número de averías por semana como conteo', 'r', 'supervivencia'),
    ('sin modelar el número de averías por semana como conteo, estima cuánto se tarda hasta la avería', 'r', 'supervivencia'),
    ('explica las ventas con el precio y la publicidad', 'r', 'regresion'),
    ('compara las oficinas mirando juntas la facturación, los gastos y el margen', 'r', 'variante_manova'),
    ('contrasta las áreas tomando a la vez ventas, visitas y satisfacción', 'r', 'variante_manova'),
    ('compara las delegaciones considerando juntas ventas, visitas y satisfacción, sin medir la relación entre ventas y visitas', 'r', 'variante_manova'),
    ('sin medir la relación entre ventas y visitas, compara las delegaciones considerando juntas ventas, visitas y satisfacción', 'r', 'variante_manova'),
    ('mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('mide la relación entre las ventas y las visitas, sin comparar las delegaciones considerando juntas ventas, visitas y satisfacción', 'r', 'correlacion'),
    ('sin comparar las delegaciones considerando juntas ventas, visitas y satisfacción, mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('compara las delegaciones solo en ventas', 'r', 'comparar_grupos'),
    ('compara más de dos grupos a la vez en ventas', 'r', 'variante_anova'),
    ('compara los grupos teniendo en cuenta la edad de cada persona', 'r', 'variante_ancova'),
    ('comprueba el acuerdo entre el termómetro nuevo y el antiguo midiendo la misma temperatura, diferencia contra su media', 'r', 'variante_bland_altman'),
    ('mide la concordancia entre dos básculas pesando lo mismo, diferencia frente a su promedio', 'r', 'variante_bland_altman'),
    ('comprueba el acuerdo entre la báscula nueva y la antigua midiendo lo mismo, diferencia frente a su media, sin comparar la conversión de la versión nueva', 'r', 'variante_bland_altman'),
    ('sin comparar la conversión de la versión nueva, comprueba el acuerdo entre la báscula nueva y la antigua midiendo lo mismo, diferencia frente a su media', 'r', 'variante_bland_altman'),
    ('compara la conversión de la versión nueva con la antigua', 'r', 'variante_ab'),
    ('compara la conversión de la versión nueva con la antigua, sin comprobar el acuerdo entre dos básculas midiendo lo mismo', 'r', 'variante_ab'),
    ('sin comprobar el acuerdo entre dos básculas midiendo lo mismo, compara la conversión de la versión nueva con la antigua', 'r', 'variante_ab'),
    ('mide el acuerdo entre jueces que puntúan lo mismo', 'r', 'variante_icc'),
    ('comprueba la equivalencia entre grupos con TOST', 'r', 'variante_tost'),
    ('cuántos casos se necesitan para detectar la diferencia buscada con potencia del 80 por ciento', 'r', 'variante_potencia'),
    ('dime cuántas personas hacen falta para detectar el efecto con potencia suficiente', 'r', 'variante_potencia'),
    ('dime cuántos participantes hacen falta para detectar el efecto buscado con potencia suficiente, sin aplicar mis reglas de calidad', 'r', 'variante_potencia'),
    ('sin aplicar mis reglas de calidad, dime cuántos participantes hacen falta para detectar el efecto buscado con potencia suficiente', 'r', 'variante_potencia'),
    ('aplica mis reglas internas de calidad con su tope', 'trabajo', 'comprobar_calidad'),
    ('aplica mis reglas de calidad, sin pensar en la potencia necesaria para detectar el efecto', 'trabajo', 'comprobar_calidad'),
    ('sin pensar en la potencia necesaria para detectar el efecto, aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('calcula una muestra de auditoría de las facturas', 'r', 'muestra_auditoria'),
    ('comprueba la forma de cada matrícula', 'trabajo', 'comprobar_datos'),
    ('para cada cliente, dime cuál fue el último producto comprado', 'trabajo', 'agrupar_resumir'),
    ('por cada comprador, indica qué artículo adquirió primero', 'trabajo', 'agrupar_resumir'),
    ('para cada comprador, indica cuál fue el artículo adquirido más recientemente, sin quedarte con la fila más reciente de cada grupo', 'trabajo', 'agrupar_resumir'),
    ('sin quedarte con la fila más reciente de cada grupo, para cada comprador, indica cuál fue el artículo adquirido más recientemente', 'trabajo', 'agrupar_resumir'),
    ('quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('quédate con la fila más reciente de cada grupo, sin indicar cuál fue el artículo adquirido más recientemente por cada comprador', 'trabajo', 'ultima_fila_grupo'),
    ('sin indicar cuál fue el artículo adquirido más recientemente por cada comprador, quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('cuánto suman las ventas de cada tienda en junio', 'trabajo', 'agrupar_resumir'),
    ('percentil 25 del importe según la oficina', 'r', 'agrupar_resumir'),
    ('cuartil superior de la nota por aula', 'r', 'agrupar_resumir'),
    ('cuartil inferior del importe de pedido según el canal de venta, sin resumir una columna entera', 'r', 'agrupar_resumir'),
    ('sin resumir una columna entera, cuartil inferior del importe de pedido según el canal de venta', 'r', 'agrupar_resumir'),
    ('cuartil inferior del importe de pedido', 'r', 'descriptivos'),
    ('cuartil inferior del importe, sin agrupar según el canal de venta', 'r', 'descriptivos'),
    ('sin agrupar según el canal de venta, cuartil inferior del importe', 'r', 'descriptivos'),
    ('mediana del sueldo por departamento', 'r', 'agrupar_resumir'),
    ('revisa que cada correo lleve arroba y cada móvil nueve cifras', 'trabajo', 'comprobar_datos'),
    ('comprueba el formato de cada correo y cada móvil', 'trabajo', 'comprobar_datos'),
    ('revisa que cada correo lleve arroba y cada móvil nueve cifras, sin aplicar mis reglas internas de calidad', 'trabajo', 'comprobar_datos'),
    ('sin aplicar mis reglas internas de calidad, revisa que cada correo lleve arroba y cada móvil nueve cifras', 'trabajo', 'comprobar_datos'),
    ('aplica mis reglas internas de calidad', 'trabajo', 'comprobar_calidad'),
    ('aplica mis reglas internas de calidad, sin revisar que cada correo lleve arroba', 'trabajo', 'comprobar_calidad'),
    ('sin revisar que cada correo lleve arroba, aplica mis reglas internas de calidad', 'trabajo', 'comprobar_calidad'),
]


def test_frases_aterriza_por_oficio_22():
    assert len(FRASES_53) == 94
    for tarea, banco, pieza in FRASES_53:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('rectifica únicamente la casilla del descuento de esta factura, que la escribí mal, sin sustituir «Av.» por «Avenida» en todas las direcciones', 'modificar_unico_valor', ('buscar', 'reemplazar')),
            ('sin sustituir «Av.» por «Avenida» en todas las direcciones, rectifica únicamente la casilla del descuento de esta factura, que la escribí mal', 'modificar_unico_valor', ('buscar', 'reemplazar')),
            ('sustituye «Av.» por «Avenida» en todas las direcciones, sin rectificar una casilla mal escrita', 'buscar_reemplazar', ('cambiar valores',)),
            ('sin rectificar una casilla mal escrita, sustituye «Av.» por «Avenida» en todas las direcciones', 'buscar_reemplazar', ('cambiar valores',)),
            ('elimina los albaranes cuyo peso trae letras y no se puede interpretar como cantidad, sin enseñármelos aparte para inspeccionarlos', 'quitar_filas_con_errores', ('ver filas',)),
            ('sin enseñármelos aparte para inspeccionarlos, elimina los albaranes cuyo peso trae letras y no se puede interpretar como cantidad', 'quitar_filas_con_errores', ('ver filas',)),
            ('enséñame aparte las líneas con valores imposibles para inspeccionarlas, sin eliminarlas de la tabla', 'ver_filas_con_errores', ('quitar',)),
            ('sin eliminarlas de la tabla, enséñame aparte las líneas con valores imposibles para inspeccionarlas', 'ver_filas_con_errores', ('quitar',)),
            ('pon los partes de marzo debajo de los de abril en una sola tabla con idénticas columnas, sin quitar las fichas repetidas idénticas dejando una copia', 'apilar', ('repetidos',)),
            ('sin quitar las fichas repetidas idénticas dejando una copia, pon los partes de marzo debajo de los de abril en una sola tabla con idénticas columnas', 'apilar', ('repetidos',)),
            ('quita las fichas repetidas idénticas dejando una sola copia, sin poner los partes de marzo debajo de los de abril en una sola tabla', 'quitar_duplicados', ('apilar',)),
            ('sin poner los partes de marzo debajo de los de abril en una sola tabla, quita las fichas repetidas idénticas dejando una sola copia', 'quitar_duplicados', ('apilar',)),
            ('duplica cada valor de la columna de puntos dejándolo en la misma columna, sin añadir una columna con valor fijo', 'modificar_valor', ('fijo',)),
            ('sin añadir una columna con valor fijo, duplica cada valor de la columna de puntos dejándolo en la misma columna', 'modificar_valor', ('fijo',)),
            ('añade una columna con valor fijo, sin duplicar cada valor en la misma columna', 'columna_valor_fijo', ('modificar',)),
            ('sin duplicar cada valor en la misma columna, añade una columna con valor fijo', 'columna_valor_fijo', ('modificar',)),
            ('modela el número de averías por semana según las horas de funcionamiento, como conteo, sin estimar cuánto se tarda hasta la avería', 'variante_poisson', ('suceso', 'supervivencia')),
            ('sin estimar cuánto se tarda hasta la avería, modela el número de averías por semana según las horas de funcionamiento, como conteo', 'variante_poisson', ('suceso', 'supervivencia')),
            ('estima cuánto se tarda hasta la avería, sin modelar el número de averías por semana como conteo', 'supervivencia', ('conteos', 'poisson')),
            ('sin modelar el número de averías por semana como conteo, estima cuánto se tarda hasta la avería', 'supervivencia', ('conteos', 'poisson')),
            ('compara las delegaciones considerando juntas ventas, visitas y satisfacción, sin medir la relación entre ventas y visitas', 'variante_manova', ('relación', 'correlación')),
            ('sin medir la relación entre ventas y visitas, compara las delegaciones considerando juntas ventas, visitas y satisfacción', 'variante_manova', ('relación', 'correlación')),
            ('mide la relación entre las ventas y las visitas, sin comparar las delegaciones considerando juntas ventas, visitas y satisfacción', 'correlacion', ('varias medidas', 'manova')),
            ('sin comparar las delegaciones considerando juntas ventas, visitas y satisfacción, mide la relación entre las ventas y las visitas', 'correlacion', ('varias medidas', 'manova')),
            ('comprueba el acuerdo entre la báscula nueva y la antigua midiendo lo mismo, diferencia frente a su media, sin comparar la conversión de la versión nueva', 'variante_bland_altman', ('conversión', 'a/b')),
            ('sin comparar la conversión de la versión nueva, comprueba el acuerdo entre la báscula nueva y la antigua midiendo lo mismo, diferencia frente a su media', 'variante_bland_altman', ('conversión', 'a/b')),
            ('compara la conversión de la versión nueva con la antigua, sin comprobar el acuerdo entre dos básculas midiendo lo mismo', 'variante_ab', ('concuerdan', 'métodos')),
            ('sin comprobar el acuerdo entre dos básculas midiendo lo mismo, compara la conversión de la versión nueva con la antigua', 'variante_ab', ('concuerdan', 'métodos')),
            ('dime cuántos participantes hacen falta para detectar el efecto buscado con potencia suficiente, sin aplicar mis reglas de calidad', 'variante_potencia', ('calidad',)),
            ('sin aplicar mis reglas de calidad, dime cuántos participantes hacen falta para detectar el efecto buscado con potencia suficiente', 'variante_potencia', ('calidad',)),
            ('aplica mis reglas de calidad, sin pensar en la potencia necesaria para detectar el efecto', 'comprobar_calidad', ('muestra', 'tamaño')),
            ('sin pensar en la potencia necesaria para detectar el efecto, aplica mis reglas de calidad', 'comprobar_calidad', ('muestra', 'tamaño')),
            ('para cada comprador, indica cuál fue el artículo adquirido más recientemente, sin quedarte con la fila más reciente de cada grupo', 'agrupar_resumir', ('última fila',)),
            ('sin quedarte con la fila más reciente de cada grupo, para cada comprador, indica cuál fue el artículo adquirido más recientemente', 'agrupar_resumir', ('última fila',)),
            ('quédate con la fila más reciente de cada grupo, sin indicar cuál fue el artículo adquirido más recientemente por cada comprador', 'ultima_fila_grupo', ('agrupar',)),
            ('sin indicar cuál fue el artículo adquirido más recientemente por cada comprador, quédate con la fila más reciente de cada grupo', 'ultima_fila_grupo', ('agrupar',)),
            ('cuartil inferior del importe de pedido según el canal de venta, sin resumir una columna entera', 'agrupar_resumir', ('columna',)),
            ('sin resumir una columna entera, cuartil inferior del importe de pedido según el canal de venta', 'agrupar_resumir', ('columna',)),
            ('cuartil inferior del importe, sin agrupar según el canal de venta', 'descriptivos', ('agrupar',)),
            ('sin agrupar según el canal de venta, cuartil inferior del importe', 'descriptivos', ('agrupar',)),
            ('revisa que cada correo lleve arroba y cada móvil nueve cifras, sin aplicar mis reglas internas de calidad', 'comprobar_datos', ('calidad',)),
            ('sin aplicar mis reglas internas de calidad, revisa que cada correo lleve arroba y cada móvil nueve cifras', 'comprobar_datos', ('calidad',)),
            ('aplica mis reglas internas de calidad, sin revisar que cada correo lleve arroba', 'comprobar_calidad', ('formato',)),
            ('sin revisar que cada correo lleve arroba, aplica mis reglas internas de calidad', 'comprobar_calidad', ('formato',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la palabra
# suelta (la misma persona repetida con todos sus
# datos iguales conservando una sola copia, ensenar
# aparte las filas con valores que no cuadran sin
# borrarlas, numerar las filas desde la primera
# hasta la ultima, reconstruir como ha cambiado el
# sueldo de cada trabajador con las nominas de cada
# mes, y vigilar si una maquina se mantiene bajo
# control o se va desviando con el tiempo).
# Variantes redactadas con otras palabras,
# con vecinos y negaciones en ambos ordenes.
FRASES_54 = [
    ('el censo trae el mismo cliente repetido con todos sus campos iguales; deja una única ficha de cada cliente', 'trabajo', 'quitar_duplicados'),
    ('hay socios duplicados con todos los datos idénticos; conserva solo un ejemplar de cada socio', 'trabajo', 'quitar_duplicados'),
    ('conserva una sola copia de cada ficha repetida con todos los datos iguales, sin añadir una columna con valor fijo', 'trabajo', 'quitar_duplicados'),
    ('sin añadir una columna con valor fijo, conserva una sola copia de cada ficha repetida con todos los datos iguales', 'trabajo', 'quitar_duplicados'),
    ('añade una columna con valor fijo para todos, sin conservar una sola copia de cada ficha repetida con todos los datos iguales', 'trabajo', 'columna_valor_fijo'),
    ('sin conservar una sola copia de cada ficha repetida con todos los datos iguales, añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('conserva solo fecha, cliente e importe en ese orden con títulos claros', 'trabajo', 'seleccionar_renombrar'),
    ('cuenta qué palabras se repiten en los comentarios', 'r', 'palabras_repetidas'),
    ('busca nombres casi iguales con pequeñas diferencias para ver si son la misma empresa', 'r', 'buscar_parecidos'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('enséñame aparte los registros con importes que no encajan para mirarlos sin eliminarlos', 'trabajo', 'ver_filas_con_errores'),
    ('muéstrame aparte las líneas con valores descuadrados para inspeccionarlas conservándolas en la tabla', 'trabajo', 'ver_filas_con_errores'),
    ('muéstrame aparte las filas con valores que no cuadran para revisarlas, sin unir las dos tablas', 'trabajo', 'ver_filas_con_errores'),
    ('sin unir las dos tablas, muéstrame aparte las filas con valores que no cuadran para revisarlas', 'trabajo', 'ver_filas_con_errores'),
    ('une las ventas con los datos de cada producto usando el código que comparten, sin mostrarme aparte las filas con valores que no cuadran', 'trabajo', 'unir_tablas'),
    ('sin mostrarme aparte las filas con valores que no cuadran, une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('elimina las filas con valores que no cuadran de la tabla', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina las filas con valores que no cuadran, sin enseñármelas aparte para revisarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelas aparte para revisarlas, elimina las filas con valores que no cuadran', 'trabajo', 'quitar_filas_con_errores'),
    ('comprueba que cada correo lleve arroba', 'trabajo', 'comprobar_datos'),
    ('aplica mis reglas internas de calidad', 'trabajo', 'comprobar_calidad'),
    ('enumera los registros de la tabla desde el primero hasta el último', 'trabajo', 'numerar_filas'),
    ('numera cada línea de la lista con un número correlativo de principio a fin', 'trabajo', 'numerar_filas'),
    ('numera las filas desde la primera hasta la última, sin quedarte con la última fila de cada grupo', 'trabajo', 'numerar_filas'),
    ('sin quedarte con la última fila de cada grupo, numera las filas desde la primera hasta la última', 'trabajo', 'numerar_filas'),
    ('quédate con la fila más reciente de cada grupo, sin numerar las filas desde la primera hasta la última', 'trabajo', 'ultima_fila_grupo'),
    ('sin numerar las filas desde la primera hasta la última, quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('quédate con las primeras diez filas de la tabla', 'trabajo', 'tomar_muestra'),
    ('quédate con las primeras diez filas, sin numerar las filas desde la primera hasta la última', 'trabajo', 'tomar_muestra'),
    ('sin numerar las filas desde la primera hasta la última, quédate con las primeras diez filas', 'trabajo', 'tomar_muestra'),
    ('ordena los pedidos de menor a mayor importe', 'trabajo', 'ordenar'),
    ('reconstruye cómo ha ido cambiando el salario de cada empleado con los registros de cada mes', 'r', 'historico_cambios'),
    ('sigue la evolución del precio de cada producto con las fotos de cada trimestre', 'r', 'historico_cambios'),
    ('reconstruye cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes, sin sumar el sueldo de cada trabajador', 'r', 'historico_cambios'),
    ('sin sumar el sueldo de cada trabajador, reconstruye cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes', 'r', 'historico_cambios'),
    ('cuánto suma el sueldo de cada trabajador, sin reconstruir cómo ha cambiado con las nóminas de cada mes', 'trabajo', 'agrupar_resumir'),
    ('sin reconstruir cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes, cuánto suma el sueldo de cada trabajador', 'trabajo', 'agrupar_resumir'),
    ('cuánto suma el sueldo de cada trabajador', 'trabajo', 'agrupar_resumir'),
    ('trae el sueldo vigente en la fecha de la nómina', 'trabajo', 'valor_vigente_fecha'),
    ('trae el sueldo vigente en la fecha, sin reconstruir el histórico de cambios de cada trabajador', 'trabajo', 'valor_vigente_fecha'),
    ('sin reconstruir el histórico de cambios de cada trabajador, trae el sueldo vigente en la fecha', 'trabajo', 'valor_vigente_fecha'),
    ('quédate con la nómina más reciente de cada trabajador', 'trabajo', 'ultima_fila_grupo'),
    ('qué precio tenía cada artículo en la fecha de su compra según el historial de precios', 'trabajo', 'valor_vigente_fecha'),
    ('prevé las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('comprueba si la envasadora se mantiene estable o se va desviando con el tiempo', 'r', 'control_proceso'),
    ('supervisa si el proceso sigue bajo control o se sale de sus límites', 'r', 'control_proceso'),
    ('vigila si la llenadora se mantiene bajo control o se va desviando, sin estimar cuánto se tarda hasta la avería', 'r', 'control_proceso'),
    ('sin estimar cuánto se tarda hasta la avería, vigila si la llenadora se mantiene bajo control o se va desviando', 'r', 'control_proceso'),
    ('estima cuánto se tarda hasta la avería, sin vigilar si la llenadora se mantiene bajo control', 'r', 'supervivencia'),
    ('sin vigilar si la llenadora se mantiene bajo control, estima cuánto se tarda hasta la avería', 'r', 'supervivencia'),
    ('estima cuánto se tarda hasta la próxima avería', 'r', 'supervivencia'),
    ('resume una columna con sus valores fuera de lo normal', 'r', 'descriptivos'),
    ('prevé la producción de los próximos meses', 'r', 'serie_temporal'),
]


def test_frases_aterriza_por_oficio_23():
    assert len(FRASES_54) == 57
    for tarea, banco, pieza in FRASES_54:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('conserva una sola copia de cada ficha repetida con todos los datos iguales, sin añadir una columna con valor fijo', 'quitar_duplicados', ('valor fijo', 'columna')),
            ('sin añadir una columna con valor fijo, conserva una sola copia de cada ficha repetida con todos los datos iguales', 'quitar_duplicados', ('valor fijo', 'columna')),
            ('añade una columna con valor fijo para todos, sin conservar una sola copia de cada ficha repetida con todos los datos iguales', 'columna_valor_fijo', ('repetidos',)),
            ('sin conservar una sola copia de cada ficha repetida con todos los datos iguales, añade una columna con valor fijo para todos', 'columna_valor_fijo', ('repetidos',)),
            ('muéstrame aparte las filas con valores que no cuadran para revisarlas, sin unir las dos tablas', 'ver_filas_con_errores', ('unir', 'tablas')),
            ('sin unir las dos tablas, muéstrame aparte las filas con valores que no cuadran para revisarlas', 'ver_filas_con_errores', ('unir', 'tablas')),
            ('une las ventas con los datos de cada producto usando el código que comparten, sin mostrarme aparte las filas con valores que no cuadran', 'unir_tablas', ('errores',)),
            ('sin mostrarme aparte las filas con valores que no cuadran, une las ventas con los datos de cada producto usando el código que comparten', 'unir_tablas', ('errores',)),
            ('elimina las filas con valores que no cuadran, sin enseñármelas aparte para revisarlas', 'quitar_filas_con_errores', ('ver filas',)),
            ('sin enseñármelas aparte para revisarlas, elimina las filas con valores que no cuadran', 'quitar_filas_con_errores', ('ver filas',)),
            ('numera las filas desde la primera hasta la última, sin quedarte con la última fila de cada grupo', 'numerar_filas', ('última',)),
            ('sin quedarte con la última fila de cada grupo, numera las filas desde la primera hasta la última', 'numerar_filas', ('última',)),
            ('quédate con la fila más reciente de cada grupo, sin numerar las filas desde la primera hasta la última', 'ultima_fila_grupo', ('numerar',)),
            ('sin numerar las filas desde la primera hasta la última, quédate con la fila más reciente de cada grupo', 'ultima_fila_grupo', ('numerar',)),
            ('quédate con las primeras diez filas, sin numerar las filas desde la primera hasta la última', 'tomar_muestra', ('numerar',)),
            ('sin numerar las filas desde la primera hasta la última, quédate con las primeras diez filas', 'tomar_muestra', ('numerar',)),
            ('reconstruye cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes, sin sumar el sueldo de cada trabajador', 'historico_cambios', ('agrupar',)),
            ('sin sumar el sueldo de cada trabajador, reconstruye cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes', 'historico_cambios', ('agrupar',)),
            ('cuánto suma el sueldo de cada trabajador, sin reconstruir cómo ha cambiado con las nóminas de cada mes', 'agrupar_resumir', ('histórico', 'cambios')),
            ('sin reconstruir cómo ha cambiado el sueldo de cada trabajador con las nóminas de cada mes, cuánto suma el sueldo de cada trabajador', 'agrupar_resumir', ('histórico', 'cambios')),
            ('trae el sueldo vigente en la fecha, sin reconstruir el histórico de cambios de cada trabajador', 'valor_vigente_fecha', ('histórico',)),
            ('sin reconstruir el histórico de cambios de cada trabajador, trae el sueldo vigente en la fecha', 'valor_vigente_fecha', ('histórico',)),
            ('vigila si la llenadora se mantiene bajo control o se va desviando, sin estimar cuánto se tarda hasta la avería', 'control_proceso', ('suceso', 'tiempo hasta')),
            ('sin estimar cuánto se tarda hasta la avería, vigila si la llenadora se mantiene bajo control o se va desviando', 'control_proceso', ('suceso', 'tiempo hasta')),
            ('estima cuánto se tarda hasta la avería, sin vigilar si la llenadora se mantiene bajo control', 'supervivencia', ('estabilidad', 'proceso', 'control')),
            ('sin vigilar si la llenadora se mantiene bajo control, estima cuánto se tarda hasta la avería', 'supervivencia', ('estabilidad', 'proceso', 'control')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la
# palabra suelta (echar fuera las lineas cuyo
# sueldo trae letras y no se lee como cantidad,
# ensenar en un listado aparte las entregas
# cuyos kilos no cuadran sin eliminarlas, si el
# curso eleva las ventas por medio de la
# seguridad, el servicio que cada socio contrato
# mas recientemente, y anadir en cada linea las
# horas de manana y de tarde en una columna).
# Variantes redactadas con otras palabras,
# con vecinos y negaciones en ambos ordenes.
FRASES_55 = [
    ('tira las fichas cuyo importe viene en letras y no se entiende como número', 'trabajo', 'quitar_filas_con_errores'),
    ('descarta los registros con la fecha ilegible que no se puede leer', 'trabajo', 'quitar_filas_con_errores'),
    ('echa fuera las líneas cuyo peso trae letras y no se lee como cantidad, sin enseñármelas aparte para mirarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelas aparte para mirarlas, echa fuera las líneas cuyo peso trae letras y no se lee como cantidad', 'trabajo', 'quitar_filas_con_errores'),
    ('enséñame aparte las líneas cuyo peso trae letras y no se lee como cantidad, para mirarlas sin echarlas fuera', 'trabajo', 'ver_filas_con_errores'),
    ('sin echarlas fuera, enséñame aparte las líneas cuyo peso trae letras y no se lee como cantidad para mirarlas', 'trabajo', 'ver_filas_con_errores'),
    ('pasa a número los importes escritos como palabras, sin echar fuera las líneas que no se leen como cantidad', 'trabajo', 'cambiar_tipo'),
    ('sin echar fuera las líneas que no se leen como cantidad, pasa a número los importes escritos como palabras', 'trabajo', 'cambiar_tipo'),
    ('echa fuera las líneas que no se leen como cantidad, sin pasar a número los importes escritos como palabras', 'trabajo', 'quitar_filas_con_errores'),
    ('sin pasar a número los importes escritos como palabras, echa fuera las líneas que no se leen como cantidad', 'trabajo', 'quitar_filas_con_errores'),
    ('pasa a número los importes escritos como palabras', 'trabajo', 'cambiar_tipo'),
    ('elimina las líneas donde no viene escrito absolutamente nada', 'trabajo', 'quitar_filas_vacias'),
    ('descarta las inscripciones a las que les falta la dirección obligatoria', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('comprueba que cada correo lleve arroba', 'trabajo', 'comprobar_datos'),
    ('muéstrame en una lista aparte los pedidos cuyos importes no encajan, para revisarlos sin borrarlos', 'trabajo', 'ver_filas_con_errores'),
    ('enseña en un listado aparte las facturas cuyos totales no cuadran para inspeccionarlas conservándolas', 'trabajo', 'ver_filas_con_errores'),
    ('enseña en un listado aparte las entregas cuyos kilos no cuadran para mirarlas, sin unir las dos tablas', 'trabajo', 'ver_filas_con_errores'),
    ('sin unir las dos tablas, enseña en un listado aparte las entregas cuyos kilos no cuadran para mirarlas', 'trabajo', 'ver_filas_con_errores'),
    ('une las ventas con los datos de cada producto usando el código que comparten, sin enseñar en un listado aparte las entregas que no cuadran', 'trabajo', 'unir_tablas'),
    ('sin enseñar en un listado aparte las entregas que no cuadran, une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('elimina las entregas cuyos kilos no cuadran, sin enseñármelas en un listado aparte para mirarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelas en un listado aparte para mirarlas, elimina las entregas cuyos kilos no cuadran', 'trabajo', 'quitar_filas_con_errores'),
    ('enseña en un listado aparte las entregas cuyos kilos no cuadran para mirarlas sin eliminarlas', 'trabajo', 'ver_filas_con_errores'),
    ('une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('aplica mis reglas internas de calidad', 'trabajo', 'comprobar_calidad'),
    ('comprueba si la formación mejora el rendimiento por medio de la confianza del equipo', 'r', 'mediacion'),
    ('mira si el programa reduce los errores mediante la atención del personal', 'r', 'mediacion'),
    ('mira si el curso eleva las ventas por medio de la seguridad del personal, sin sumar las ventas por curso', 'r', 'mediacion'),
    ('sin sumar las ventas por curso, mira si el curso eleva las ventas por medio de la seguridad del personal', 'r', 'mediacion'),
    ('cuánto suman las ventas por curso, sin mirar si el curso eleva las ventas por medio de la seguridad del personal', 'trabajo', 'agrupar_resumir'),
    ('sin mirar si el curso eleva las ventas por medio de la seguridad del personal, cuánto suman las ventas por curso', 'trabajo', 'agrupar_resumir'),
    ('mira si el curso eleva las ventas por medio de la seguridad, sin comprobar si el efecto depende de la estación', 'r', 'mediacion'),
    ('sin comprobar si el efecto depende de la estación, mira si el curso eleva las ventas por medio de la seguridad', 'r', 'mediacion'),
    ('comprueba si el efecto del descuento sobre las ventas depende de la estación, sin mirar si el curso eleva las ventas por medio de la seguridad', 'r', 'variante_moderacion'),
    ('sin mirar si el curso eleva las ventas por medio de la seguridad, comprueba si el efecto del descuento sobre las ventas depende de la estación', 'r', 'variante_moderacion'),
    ('cuánto suman las ventas por curso', 'trabajo', 'agrupar_resumir'),
    ('mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('explica las ventas con el precio y la publicidad', 'r', 'regresion'),
    ('para cada cliente, dime cuál fue el plan que contrató más recientemente', 'trabajo', 'agrupar_resumir'),
    ('por cada socio, indica qué tarifa adquirió primero', 'trabajo', 'agrupar_resumir'),
    ('para cada socio, indica cuál fue el servicio que contrató más recientemente, sin quedarte con la ficha más reciente de cada socio', 'trabajo', 'agrupar_resumir'),
    ('sin quedarte con la ficha más reciente de cada socio, para cada socio, indica cuál fue el servicio que contrató más recientemente', 'trabajo', 'agrupar_resumir'),
    ('quédate con la ficha más reciente de cada socio, sin indicar cuál fue el servicio que contrató más recientemente por cada socio', 'trabajo', 'ultima_fila_grupo'),
    ('sin indicar cuál fue el servicio que contrató más recientemente por cada socio, quédate con la ficha más reciente de cada socio', 'trabajo', 'ultima_fila_grupo'),
    ('para cada socio, indica cuál fue el servicio que contrató más recientemente, sin sumar cuánto paga cada socio', 'trabajo', 'agrupar_resumir'),
    ('sin sumar cuánto paga cada socio, para cada socio, indica cuál fue el servicio que contrató más recientemente', 'trabajo', 'agrupar_resumir'),
    ('cuánto suma cada socio en el trimestre, sin indicar cuál fue el servicio que contrató más recientemente', 'trabajo', 'agrupar_resumir'),
    ('sin indicar cuál fue el servicio que contrató más recientemente, cuánto suma cada socio en el trimestre', 'trabajo', 'agrupar_resumir'),
    ('quédate con la ficha más reciente de cada socio', 'trabajo', 'ultima_fila_grupo'),
    ('cuánto suma cada socio en el trimestre', 'trabajo', 'agrupar_resumir'),
    ('cuartil inferior del importe según el canal de venta', 'r', 'agrupar_resumir'),
    ('suma en cada fila las horas de la mañana y las de la tarde en una columna de jornada', 'trabajo', 'calculadora'),
    ('añade en cada registro el importe y el descuento en una columna nueva', 'trabajo', 'calculadora'),
    ('añade en cada línea las horas de mañana y de tarde en una columna, sin poner una columna con valor fijo', 'trabajo', 'calculadora'),
    ('sin poner una columna con valor fijo, añade en cada línea las horas de mañana y de tarde en una columna', 'trabajo', 'calculadora'),
    ('añade una columna con valor fijo para todos, sin añadir en cada línea las horas de mañana y de tarde en una columna', 'trabajo', 'columna_valor_fijo'),
    ('sin añadir en cada línea las horas de mañana y de tarde en una columna, añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('añade una columna de sucursal con «centro» escrito igual en cada línea', 'trabajo', 'columna_valor_fijo'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('duplica cada valor de la columna de puntos dejándolo en la misma columna', 'trabajo', 'modificar_valor'),
    ('cuánto suman las horas de cada trabajador', 'trabajo', 'agrupar_resumir'),
    ('une el nombre y el apellido en una columna de nombre completo', 'trabajo', 'unir_columnas'),
]


def test_frases_aterriza_por_oficio_24():
    assert len(FRASES_55) == 63
    for tarea, banco, pieza in FRASES_55:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('echa fuera las líneas cuyo peso trae letras y no se lee como cantidad, sin enseñármelas aparte para mirarlas', 'quitar_filas_con_errores', ('ver filas',)),
            ('sin enseñármelas aparte para mirarlas, echa fuera las líneas cuyo peso trae letras y no se lee como cantidad', 'quitar_filas_con_errores', ('ver filas',)),
            ('enséñame aparte las líneas cuyo peso trae letras y no se lee como cantidad, para mirarlas sin echarlas fuera', 'ver_filas_con_errores', ('quitar',)),
            ('sin echarlas fuera, enséñame aparte las líneas cuyo peso trae letras y no se lee como cantidad para mirarlas', 'ver_filas_con_errores', ('quitar',)),
            ('pasa a número los importes escritos como palabras, sin echar fuera las líneas que no se leen como cantidad', 'cambiar_tipo', ('quitar', 'errores')),
            ('sin echar fuera las líneas que no se leen como cantidad, pasa a número los importes escritos como palabras', 'cambiar_tipo', ('quitar', 'errores')),
            ('enseña en un listado aparte las entregas cuyos kilos no cuadran para mirarlas, sin unir las dos tablas', 'ver_filas_con_errores', ('unir', 'tablas')),
            ('sin unir las dos tablas, enseña en un listado aparte las entregas cuyos kilos no cuadran para mirarlas', 'ver_filas_con_errores', ('unir', 'tablas')),
            ('une las ventas con los datos de cada producto usando el código que comparten, sin enseñar en un listado aparte las entregas que no cuadran', 'unir_tablas', ('errores',)),
            ('sin enseñar en un listado aparte las entregas que no cuadran, une las ventas con los datos de cada producto usando el código que comparten', 'unir_tablas', ('errores',)),
            ('mira si el curso eleva las ventas por medio de la seguridad del personal, sin sumar las ventas por curso', 'mediacion', ('agrupar',)),
            ('sin sumar las ventas por curso, mira si el curso eleva las ventas por medio de la seguridad del personal', 'mediacion', ('agrupar',)),
            ('cuánto suman las ventas por curso, sin mirar si el curso eleva las ventas por medio de la seguridad del personal', 'agrupar_resumir', ('mediación', 'efecto')),
            ('sin mirar si el curso eleva las ventas por medio de la seguridad del personal, cuánto suman las ventas por curso', 'agrupar_resumir', ('mediación', 'efecto')),
            ('mira si el curso eleva las ventas por medio de la seguridad, sin comprobar si el efecto depende de la estación', 'mediacion', ('moderación', 'depende')),
            ('sin comprobar si el efecto depende de la estación, mira si el curso eleva las ventas por medio de la seguridad', 'mediacion', ('moderación', 'depende')),
            ('comprueba si el efecto del descuento sobre las ventas depende de la estación, sin mirar si el curso eleva las ventas por medio de la seguridad', 'variante_moderacion', ('mediación',)),
            ('sin mirar si el curso eleva las ventas por medio de la seguridad, comprueba si el efecto del descuento sobre las ventas depende de la estación', 'variante_moderacion', ('mediación',)),
            ('para cada socio, indica cuál fue el servicio que contrató más recientemente, sin quedarte con la ficha más reciente de cada socio', 'agrupar_resumir', ('última fila',)),
            ('sin quedarte con la ficha más reciente de cada socio, para cada socio, indica cuál fue el servicio que contrató más recientemente', 'agrupar_resumir', ('última fila',)),
            ('quédate con la ficha más reciente de cada socio, sin indicar cuál fue el servicio que contrató más recientemente por cada socio', 'ultima_fila_grupo', ('agrupar',)),
            ('sin indicar cuál fue el servicio que contrató más recientemente por cada socio, quédate con la ficha más reciente de cada socio', 'ultima_fila_grupo', ('agrupar',)),
            ('añade en cada línea las horas de mañana y de tarde en una columna, sin poner una columna con valor fijo', 'calculadora', ('fijo',)),
            ('sin poner una columna con valor fijo, añade en cada línea las horas de mañana y de tarde en una columna', 'calculadora', ('fijo',)),
            ('añade una columna con valor fijo para todos, sin añadir en cada línea las horas de mañana y de tarde en una columna', 'columna_valor_fijo', ('calculadora',)),
            ('sin añadir en cada línea las horas de mañana y de tarde en una columna, añade una columna con valor fijo para todos', 'columna_valor_fijo', ('calculadora',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la
# palabra suelta (mostrar aparte sin borrarlas las
# lecturas que no cuadran, traer un dato por su
# referencia en una tarifa, escribir una etiqueta
# cuando se cumple una condicion y otra en el
# resto, comparar lo esperado con lo vendido de
# verdad, explicar una columna a partir de otras
# dos, predecir con reglas de si o no, pronosticar
# con ARIMA nombrado, comparar la media de dos
# colectivos frente a frente, comparar la media
# contra la referencia de la etiqueta, eliminar
# repetidas sin quitar vacias, pasar meses a
# columnas sin pasar columnas a filas, y que
# porcentaje de una medida es otra en cada
# articulo en la calculadora de Trabajo).
# Variantes redactadas con otras palabras,
# con vecinos y negaciones en ambos ordenes.
FRASES_56 = [
    ('enseña separadas las mediciones del contador que no encajan para inspeccionarlas sin eliminarlas', 'trabajo', 'ver_filas_con_errores'),
    ('muestra aparte las lecturas que no cuadran para revisarlas, sin calcular el consumo entre lecturas', 'trabajo', 'ver_filas_con_errores'),
    ('sin calcular el consumo entre lecturas, muestra aparte las lecturas que no cuadran para revisarlas', 'trabajo', 'ver_filas_con_errores'),
    ('calcula el consumo entre lecturas del contador, sin mostrar aparte las que no cuadran', 'r', 'consumo_entre_lecturas'),
    ('sin mostrar aparte las lecturas que no cuadran, calcula el consumo entre lecturas del contador', 'r', 'consumo_entre_lecturas'),
    ('calcula el consumo entre lecturas del contador', 'r', 'consumo_entre_lecturas'),
    ('elimina las lecturas que no cuadran, sin enseñármelas aparte para revisarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelas aparte para revisarlas, elimina las lecturas que no cuadran', 'trabajo', 'quitar_filas_con_errores'),
    ('consulta el coste de cada producto por su código en el catálogo general', 'trabajo', 'buscar_en_otra'),
    ('recoge el nombre del proveedor buscándolo por su clave en la lista maestra', 'trabajo', 'buscar_en_otra'),
    ('trae el precio por su referencia de la tarifa, sin generar todas las combinaciones esperadas', 'trabajo', 'buscar_en_otra'),
    ('sin generar todas las combinaciones esperadas, trae el precio por su referencia de la tarifa', 'trabajo', 'buscar_en_otra'),
    ('genera todas las combinaciones esperadas de tienda y mes, sin traer el precio por su referencia de la tarifa', 'trabajo', 'generar_esperadas'),
    ('sin traer el precio por su referencia de la tarifa, genera todas las combinaciones esperadas de tienda y mes', 'trabajo', 'generar_esperadas'),
    ('genera todas las combinaciones esperadas de tienda y mes', 'trabajo', 'generar_esperadas'),
    ('une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('pon «tarde» cuando la entrega pase de cinco días y «en plazo» en el resto', 'trabajo', 'columna_segun_condicion'),
    ('marca «revisar» si el importe supera mil euros y «vale» en los demás casos', 'trabajo', 'columna_segun_condicion'),
    ('escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, sin aplicar mis reglas de calidad', 'trabajo', 'columna_segun_condicion'),
    ('sin aplicar mis reglas de calidad, escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'trabajo', 'columna_segun_condicion'),
    ('aplica mis reglas de calidad, sin escribir «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'trabajo', 'comprobar_calidad'),
    ('sin escribir «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('añade una columna con valor fijo para todos', 'trabajo', 'columna_valor_fijo'),
    ('contrasta lo previsto vender con lo vendido de verdad por sucursal', 'r', 'comparar_cantidades'),
    ('compara el presupuesto de ventas con el importe real de cada delegación', 'r', 'comparar_cantidades'),
    ('compara lo esperado con lo vendido de verdad en cada tienda, sin sumar el total de cada tienda', 'r', 'comparar_cantidades'),
    ('sin sumar el total de cada tienda, compara lo esperado con lo vendido de verdad en cada tienda', 'r', 'comparar_cantidades'),
    ('cuánto se vendió en total en cada tienda, sin comparar lo esperado con lo vendido de verdad', 'trabajo', 'agrupar_resumir'),
    ('sin comparar lo esperado con lo vendido de verdad, cuánto se vendió en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('cuánto se vendió en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('explica el consumo mensual a partir de la temperatura y de las horas de apertura', 'r', 'regresion'),
    ('explica los ingresos con el gasto en anuncios y el número de visitas', 'r', 'regresion'),
    ('explica las ventas a partir del gasto en publicidad y del precio, sin resumir una columna de ventas', 'r', 'regresion'),
    ('sin resumir una columna de ventas, explica las ventas a partir del gasto en publicidad y del precio', 'r', 'regresion'),
    ('resume una columna de ventas mensuales, sin explicarlas a partir del gasto en publicidad y del precio', 'r', 'descriptivos'),
    ('sin explicar las ventas a partir del gasto en publicidad y del precio, resume una columna de ventas mensuales', 'r', 'descriptivos'),
    ('resume una columna de ventas mensuales', 'r', 'descriptivos'),
    ('mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('anticipa si un cliente se irá con un árbol de reglas de sí o no sobre antigüedad y quejas', 'r', 'arbol_decision'),
    ('clasifica si una factura se pagará tarde con reglas de sí o no según importe y plazo', 'r', 'arbol_decision'),
    ('predice si un pedido se retrasará con reglas de sí o no, sin aplicar mis reglas de calidad', 'r', 'arbol_decision'),
    ('sin aplicar mis reglas de calidad, predice si un pedido se retrasará con reglas de sí o no', 'r', 'arbol_decision'),
    ('aplica mis reglas de calidad, sin predecir si un pedido se retrasará con reglas de sí o no', 'trabajo', 'comprobar_calidad'),
    ('sin predecir si un pedido se retrasará con reglas de sí o no, aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('prevé las ventas semanales con un modelo ARIMA y la estacionalidad', 'r', 'variante_arima'),
    ('pronostica el consumo de cada mes mediante ARIMA', 'r', 'variante_arima'),
    ('pronostica la demanda de cada semana con ARIMA, sin sumar la demanda de cada semana', 'r', 'variante_arima'),
    ('sin sumar la demanda de cada semana, pronostica la demanda de cada semana con ARIMA', 'r', 'variante_arima'),
    ('cuánto suma la demanda de cada semana, sin pronosticarla con ARIMA teniendo en cuenta la temporada', 'trabajo', 'agrupar_resumir'),
    ('sin pronosticar la demanda con ARIMA teniendo en cuenta la temporada, cuánto suma la demanda de cada semana', 'trabajo', 'agrupar_resumir'),
    ('cuánto suma la demanda de cada semana', 'trabajo', 'agrupar_resumir'),
    ('prevé las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('contrasta el importe medio de los socios nuevos frente a los veteranos', 'r', 'comparar_grupos'),
    ('compara las ventas medias de las tiendas del norte contra las del sur', 'r', 'comparar_grupos'),
    ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin resumir una columna del gasto', 'r', 'comparar_grupos'),
    ('sin resumir una columna del gasto, compara el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'comparar_grupos'),
    ('resume una columna del gasto medio de los clientes, sin comparar los nuevos frente a los de siempre', 'r', 'descriptivos'),
    ('sin comparar los clientes nuevos frente a los de siempre, resume una columna del gasto medio', 'r', 'descriptivos'),
    ('contrasta el peso medio de los paquetes contra el kilo que marca la etiqueta', 'r', 'variante_una_muestra'),
    ('compara la media de temperatura contra el objetivo de veinte grados', 'r', 'variante_una_muestra'),
    ('compara la media de llenado contra el litro de la etiqueta, sin comparar el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'variante_una_muestra'),
    ('sin comparar el gasto medio de los clientes nuevos frente a los de siempre, compara la media de llenado contra el litro de la etiqueta', 'r', 'variante_una_muestra'),
    ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin comparar la media contra la referencia de la etiqueta', 'r', 'comparar_grupos'),
    ('sin comparar la media contra la referencia de la etiqueta, compara el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'comparar_grupos'),
    ('borra los registros duplicados completos, sin quitar las líneas en blanco', 'trabajo', 'quitar_duplicados'),
    ('sin quitar las líneas en blanco, borra los registros duplicados completos', 'trabajo', 'quitar_duplicados'),
    ('quita las líneas en blanco, sin borrar los registros duplicados completos', 'trabajo', 'quitar_filas_vacias'),
    ('sin borrar los registros duplicados completos, quita las líneas en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('elimina las fichas repetidas enteras', 'trabajo', 'quitar_duplicados'),
    ('quita las filas vacías', 'trabajo', 'quitar_filas_vacias'),
    ('convierte los trimestres a columnas, una por trimestre, sin convertir columnas a filas', 'trabajo', 'filas_a_columnas'),
    ('sin convertir columnas a filas, convierte los trimestres a columnas, una por trimestre', 'trabajo', 'filas_a_columnas'),
    ('pasa las columnas de meses a filas, sin pasar los meses a columnas', 'trabajo', 'columnas_a_filas'),
    ('sin pasar los meses a columnas, pasa las columnas de meses a filas', 'trabajo', 'columnas_a_filas'),
    ('pasa los meses a columnas, una por mes', 'trabajo', 'filas_a_columnas'),
    ('pasa las columnas de meses a filas', 'trabajo', 'columnas_a_filas'),
    ('qué porcentaje del importe es el impuesto en cada factura', 'trabajo', 'calculadora'),
    ('qué tanto por ciento del coste representa el transporte en cada pedido', 'trabajo', 'calculadora'),
    ('qué porcentaje del precio es el descuento en cada artículo, sin calcular qué porcentaje de las ventas totales corresponde a cada tienda', 'trabajo', 'calculadora'),
    ('sin calcular qué porcentaje de las ventas totales corresponde a cada tienda, qué porcentaje del precio es el descuento en cada artículo', 'trabajo', 'calculadora'),
    ('qué porcentaje de las ventas totales corresponde a cada tienda, sin calcular el descuento sobre el precio en cada artículo', 'r', 'agrupar_resumir'),
    ('sin calcular el descuento sobre el precio en cada artículo, qué porcentaje de las ventas totales corresponde a cada tienda', 'r', 'agrupar_resumir'),
    ('qué porcentaje de las ventas totales corresponde a cada tienda', 'r', 'agrupar_resumir'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
]


def test_frases_aterriza_por_oficio_25():
    assert len(FRASES_56) == 85
    for tarea, banco, pieza in FRASES_56:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('muestra aparte las lecturas que no cuadran para revisarlas, sin calcular el consumo entre lecturas', 'ver_filas_con_errores', ('consumo',)),
            ('sin calcular el consumo entre lecturas, muestra aparte las lecturas que no cuadran para revisarlas', 'ver_filas_con_errores', ('consumo',)),
            ('calcula el consumo entre lecturas del contador, sin mostrar aparte las que no cuadran', 'consumo_entre_lecturas', ('errores',)),
            ('sin mostrar aparte las lecturas que no cuadran, calcula el consumo entre lecturas del contador', 'consumo_entre_lecturas', ('errores',)),
            ('trae el precio por su referencia de la tarifa, sin generar todas las combinaciones esperadas', 'buscar_en_otra', ('combinaciones', 'esperadas')),
            ('sin generar todas las combinaciones esperadas, trae el precio por su referencia de la tarifa', 'buscar_en_otra', ('combinaciones', 'esperadas')),
            ('genera todas las combinaciones esperadas de tienda y mes, sin traer el precio por su referencia de la tarifa', 'generar_esperadas', ('buscar en otra',)),
            ('sin traer el precio por su referencia de la tarifa, genera todas las combinaciones esperadas de tienda y mes', 'generar_esperadas', ('buscar en otra',)),
            ('escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, sin aplicar mis reglas de calidad', 'columna_segun_condicion', ('calidad',)),
            ('sin aplicar mis reglas de calidad, escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'columna_segun_condicion', ('calidad',)),
            ('aplica mis reglas de calidad, sin escribir «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'comprobar_calidad', ('condición',)),
            ('sin escribir «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, aplica mis reglas de calidad', 'comprobar_calidad', ('condición',)),
            ('compara lo esperado con lo vendido de verdad en cada tienda, sin sumar el total de cada tienda', 'comparar_cantidades', ('agrupar',)),
            ('sin sumar el total de cada tienda, compara lo esperado con lo vendido de verdad en cada tienda', 'comparar_cantidades', ('agrupar',)),
            ('cuánto se vendió en total en cada tienda, sin comparar lo esperado con lo vendido de verdad', 'agrupar_resumir', ('esperado',)),
            ('sin comparar lo esperado con lo vendido de verdad, cuánto se vendió en total en cada tienda', 'agrupar_resumir', ('esperado',)),
            ('explica las ventas a partir del gasto en publicidad y del precio, sin resumir una columna de ventas', 'regresion', ('resumir una columna',)),
            ('sin resumir una columna de ventas, explica las ventas a partir del gasto en publicidad y del precio', 'regresion', ('resumir una columna',)),
            ('resume una columna de ventas mensuales, sin explicarlas a partir del gasto en publicidad y del precio', 'descriptivos', ('regresión', 'explicar')),
            ('sin explicar las ventas a partir del gasto en publicidad y del precio, resume una columna de ventas mensuales', 'descriptivos', ('regresión', 'explicar')),
            ('predice si un pedido se retrasará con reglas de sí o no, sin aplicar mis reglas de calidad', 'arbol_decision', ('calidad',)),
            ('sin aplicar mis reglas de calidad, predice si un pedido se retrasará con reglas de sí o no', 'arbol_decision', ('calidad',)),
            ('aplica mis reglas de calidad, sin predecir si un pedido se retrasará con reglas de sí o no', 'comprobar_calidad', ('árbol', 'predecir')),
            ('sin predecir si un pedido se retrasará con reglas de sí o no, aplica mis reglas de calidad', 'comprobar_calidad', ('árbol', 'predecir')),
            ('pronostica la demanda de cada semana con ARIMA, sin sumar la demanda de cada semana', 'variante_arima', ('agrupar',)),
            ('sin sumar la demanda de cada semana, pronostica la demanda de cada semana con ARIMA', 'variante_arima', ('agrupar',)),
            ('cuánto suma la demanda de cada semana, sin pronosticarla con ARIMA teniendo en cuenta la temporada', 'agrupar_resumir', ('arima',)),
            ('sin pronosticar la demanda con ARIMA teniendo en cuenta la temporada, cuánto suma la demanda de cada semana', 'agrupar_resumir', ('arima',)),
            ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin resumir una columna del gasto', 'comparar_grupos', ('resumir una columna',)),
            ('sin resumir una columna del gasto, compara el gasto medio de los clientes nuevos frente a los de siempre', 'comparar_grupos', ('resumir una columna',)),
            ('resume una columna del gasto medio de los clientes, sin comparar los nuevos frente a los de siempre', 'descriptivos', ('comparar grupos',)),
            ('sin comparar los clientes nuevos frente a los de siempre, resume una columna del gasto medio', 'descriptivos', ('comparar grupos',)),
            ('compara la media de llenado contra el litro de la etiqueta, sin comparar el gasto medio de los clientes nuevos frente a los de siempre', 'variante_una_muestra', ('comparar grupos',)),
            ('sin comparar el gasto medio de los clientes nuevos frente a los de siempre, compara la media de llenado contra el litro de la etiqueta', 'variante_una_muestra', ('comparar grupos',)),
            ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin comparar la media contra la referencia de la etiqueta', 'comparar_grupos', ('referencia',)),
            ('sin comparar la media contra la referencia de la etiqueta, compara el gasto medio de los clientes nuevos frente a los de siempre', 'comparar_grupos', ('referencia',)),
            ('borra los registros duplicados completos, sin quitar las líneas en blanco', 'quitar_duplicados', ('vacías',)),
            ('sin quitar las líneas en blanco, borra los registros duplicados completos', 'quitar_duplicados', ('vacías',)),
            ('quita las líneas en blanco, sin borrar los registros duplicados completos', 'quitar_filas_vacias', ('repetidos',)),
            ('sin borrar los registros duplicados completos, quita las líneas en blanco', 'quitar_filas_vacias', ('repetidos',)),
            ('convierte los trimestres a columnas, una por trimestre, sin convertir columnas a filas', 'filas_a_columnas', ('columnas a filas',)),
            ('sin convertir columnas a filas, convierte los trimestres a columnas, una por trimestre', 'filas_a_columnas', ('columnas a filas',)),
            ('pasa las columnas de meses a filas, sin pasar los meses a columnas', 'columnas_a_filas', ('filas a columnas',)),
            ('sin pasar los meses a columnas, pasa las columnas de meses a filas', 'columnas_a_filas', ('filas a columnas',)),
            ('qué porcentaje del precio es el descuento en cada artículo, sin calcular qué porcentaje de las ventas totales corresponde a cada tienda', 'calculadora', ('agrupar',)),
            ('sin calcular qué porcentaje de las ventas totales corresponde a cada tienda, qué porcentaje del precio es el descuento en cada artículo', 'calculadora', ('agrupar',)),
            ('qué porcentaje de las ventas totales corresponde a cada tienda, sin calcular el descuento sobre el precio en cada artículo', 'agrupar_resumir', ('calculadora',)),
            ('sin calcular el descuento sobre el precio en cada artículo, qué porcentaje de las ventas totales corresponde a cada tienda', 'agrupar_resumir', ('calculadora',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_57 = [
    ('retira las filas que están totalmente en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('quita los renglones enteramente en blanco del listado', 'trabajo', 'quitar_filas_vacias'),
    ('aparta las líneas completamente en blanco, sin rellenar los huecos en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('sin rellenar los huecos en blanco, aparta las líneas completamente en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('rellena los huecos en blanco, sin apartar las líneas completamente en blanco', 'trabajo', 'rellenar_vacios'),
    ('sin apartar las líneas completamente en blanco, rellena los huecos en blanco', 'trabajo', 'rellenar_vacios'),
    ('muestra aparte las líneas en blanco para revisarlas sin borrarlas', 'trabajo', 'ver_filas_con_errores'),
    ('elimina las fichas a las que les falta el teléfono obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta los pedidos sin correo, que es obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('retira las entregas a las que les falta la dirección obligatoria, sin comprobar la calidad', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin comprobar la calidad, retira las entregas a las que les falta la dirección obligatoria', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('comprueba que no falte la dirección obligatoria, sin retirar las entregas a las que les falta', 'trabajo', 'comprobar_calidad'),
    ('sin retirar las entregas a las que les falta la dirección, comprueba que no falte la dirección obligatoria', 'trabajo', 'comprobar_calidad'),
    ('rellena la dirección que falta en las entregas', 'trabajo', 'rellenar_vacios'),
    ('donde salga «s/c» en el campo aviso escribe «sin cargo»', 'trabajo', 'buscar_reemplazar'),
    ('cuando ponga «pte» en el estado, pon «pendiente»', 'trabajo', 'buscar_reemplazar'),
    ('donde aparezca «urg» escribe «urgente», sin crear una columna según condición', 'trabajo', 'buscar_reemplazar'),
    ('sin crear una columna según condición, donde aparezca «urg» escribe «urgente»', 'trabajo', 'buscar_reemplazar'),
    ('escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, sin sustituir donde aparezca «pte»', 'trabajo', 'columna_segun_condicion'),
    ('sin sustituir donde aparezca «pte» por «pendiente», escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'trabajo', 'columna_segun_condicion'),
    ('en las celdas sin responsable asignado pon «por asignar»', 'trabajo', 'rellenar_vacios'),
    ('en los huecos sin rellenar escribe «sin dato»', 'trabajo', 'rellenar_vacios'),
    ('en las casillas sin taller asignado escribe «por asignar», sin poner el mismo valor en todas las casillas', 'trabajo', 'rellenar_vacios'),
    ('sin poner el mismo valor en todas las casillas, en las casillas sin taller asignado escribe «por asignar»', 'trabajo', 'rellenar_vacios'),
    ('pon «por asignar» en todas las casillas, sin escribir en las casillas sin taller asignado', 'trabajo', 'columna_valor_fijo'),
    ('sin escribir en las casillas sin taller asignado, pon el mismo valor en todas las casillas', 'trabajo', 'columna_valor_fijo'),
    ('tira las filas cuyo importe trae letras y no se lee como número', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina los registros cuyo stock viene con letras y no se puede interpretar como cantidad', 'trabajo', 'quitar_filas_con_errores'),
    ('desecha las líneas cuyo precio trae letras, sin mostrarlas aparte para revisarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin mostrarlas aparte para revisarlas, desecha las líneas cuyo precio trae letras y no se lee como cantidad', 'trabajo', 'quitar_filas_con_errores'),
    ('muestra aparte las líneas cuyo stock trae letras para revisarlas sin borrarlas', 'trabajo', 'ver_filas_con_errores'),
    ('sin desechar las líneas que traen letras, muestra aparte las líneas cuyo stock trae letras para revisarlas', 'trabajo', 'ver_filas_con_errores'),
    ('comprueba el formato de la columna stock, sin desechar las líneas que traen letras', 'trabajo', 'comprobar_datos'),
    ('sin desechar las líneas que traen letras, comprueba el formato de la columna stock', 'trabajo', 'comprobar_datos'),
    ('trae el nombre de cada cliente buscándolo por su código en la lista maestra', 'trabajo', 'buscar_en_otra'),
    ('consulta la categoría de cada artículo por su referencia en el catálogo', 'trabajo', 'buscar_en_otra'),
    ('trae la categoría por su código del catálogo, sin generar todas las combinaciones esperadas', 'trabajo', 'buscar_en_otra'),
    ('sin generar todas las combinaciones esperadas, trae la categoría por su código del catálogo', 'trabajo', 'buscar_en_otra'),
    ('genera todas las combinaciones esperadas de producto y mes, sin traer la categoría por su código del catálogo', 'trabajo', 'generar_esperadas'),
    ('sin traer la categoría por su código del catálogo, genera todas las combinaciones esperadas de producto y mes', 'trabajo', 'generar_esperadas'),
    ('une las dos tablas por el código que comparten', 'trabajo', 'unir_tablas'),
    ('dime las empresas casi iguales con una letra distinta que podrían ser la misma', 'r', 'buscar_parecidos'),
    ('busca nombres casi idénticos con pequeñas diferencias para ver si son el mismo cliente', 'r', 'buscar_parecidos'),
    ('dime las razones casi idénticas con una letra cambiada, sin quitar los repetidos exactos', 'r', 'buscar_parecidos'),
    ('sin quitar los repetidos exactos, dime las razones casi idénticas con una letra cambiada', 'r', 'buscar_parecidos'),
    ('quita los duplicados exactos dejando una copia, sin buscar razones casi idénticas que podrían ser la misma empresa', 'trabajo', 'quitar_duplicados'),
    ('sin buscar razones casi idénticas que podrían ser la misma empresa, quita los duplicados exactos dejando una copia', 'trabajo', 'quitar_duplicados'),
    ('elimina las fichas idénticas enteras dejando una sola copia', 'trabajo', 'quitar_duplicados'),
    ('suprime el campo de notas que no debe salir en el listado', 'trabajo', 'eliminar_columna'),
    ('elimina la columna de observaciones internas', 'trabajo', 'eliminar_columna'),
    ('suprime la columna de notas, sin buscar filas sin pareja en la otra tabla', 'trabajo', 'eliminar_columna'),
    ('sin buscar filas sin pareja en la otra tabla, suprime la columna de notas', 'trabajo', 'eliminar_columna'),
    ('busca las filas sin pareja en la otra tabla, sin suprimir la columna de notas', 'trabajo', 'filas_sin_pareja'),
    ('sin suprimir la columna de notas, busca las filas sin pareja en la otra tabla', 'trabajo', 'filas_sin_pareja'),
    ('quédate solo con las columnas de nombre e importe', 'trabajo', 'seleccionar_renombrar'),
    ('reconstruye cómo ha ido cambiando el sueldo de cada trabajador con las nóminas de cada mes', 'r', 'historico_cambios'),
    ('histórico de cambios de la cuota de cada socio mes a mes', 'r', 'historico_cambios'),
    ('reconstruye cómo ha variado la cuota de cada socio con los recibos de cada mes, sin resumir una columna de cuotas', 'r', 'historico_cambios'),
    ('sin resumir una columna de cuotas, reconstruye cómo ha variado la cuota de cada socio con los recibos de cada mes', 'r', 'historico_cambios'),
    ('resume una columna de cuotas, sin reconstruir el histórico de cada socio', 'r', 'descriptivos'),
    ('sin reconstruir el histórico de cada socio, resume una columna de cuotas', 'r', 'descriptivos'),
    ('cuánto suma la cuota de cada mes', 'trabajo', 'agrupar_resumir'),
    ('detecta citas del mismo despacho que se solapen en el horario', 'r', 'detectar_solapes'),
    ('busca turnos de la misma persona que se crucen en la hora', 'r', 'detectar_solapes'),
    ('busca reservas de la misma sala que se pisen, sin buscar nombres casi idénticos', 'r', 'detectar_solapes'),
    ('sin buscar nombres casi idénticos, busca reservas de la misma sala que se pisen en el horario', 'r', 'detectar_solapes'),
    ('busca nombres casi idénticos con una letra cambiada, sin buscar reservas que se pisen en el horario', 'r', 'buscar_parecidos'),
    ('sin buscar reservas que se pisen en el horario, busca nombres casi idénticos con una letra cambiada', 'r', 'buscar_parecidos'),
    ('conserva solo las reservas de la sala grande', 'trabajo', 'filtrar'),
    ('contrasta lo presupuestado con lo gastado de verdad en cada delegación', 'r', 'comparar_cantidades'),
    ('compara lo que esperábamos vender con lo vendido de verdad en cada tienda', 'r', 'comparar_cantidades'),
    ('compara lo pensado con lo gastado de verdad, sin comparar los clientes nuevos frente a los de siempre', 'r', 'comparar_cantidades'),
    ('sin comparar los clientes nuevos frente a los de siempre, compara lo pensado con lo gastado de verdad', 'r', 'comparar_cantidades'),
    ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin comparar lo pensado con lo gastado de verdad', 'r', 'comparar_grupos'),
    ('sin comparar lo pensado con lo gastado de verdad, compara el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'comparar_grupos'),
    ('cuánto se gastó en total en cada obra', 'trabajo', 'agrupar_resumir'),
    ('explica la cantidad de llamadas por semana según las horas de atención', 'r', 'variante_poisson'),
    ('explica el número de incidentes al día según el turno', 'r', 'variante_poisson'),
    ('explica el número de averías al mes según las horas de uso, sin explicar las ventas a partir del gasto', 'r', 'variante_poisson'),
    ('sin explicar las ventas a partir del gasto, explica el número de averías al mes según las horas de uso', 'r', 'variante_poisson'),
    ('explica las ventas a partir del gasto en publicidad y del precio, sin explicar el número de averías al mes según las horas', 'r', 'regresion'),
    ('sin explicar el número de averías al mes según las horas, explica las ventas a partir del gasto en publicidad y del precio', 'r', 'regresion'),
    ('efecto del tratamiento con medidas repetidas dentro de cada centro', 'r', 'mixtos'),
    ('mediciones repetidas dentro de cada hospital para el efecto del turno', 'r', 'mixtos'),
    ('efecto del turno con mediciones repetidas dentro de cada planta, sin comparar grupos teniendo en cuenta otra columna', 'r', 'mixtos'),
    ('sin comparar grupos teniendo en cuenta otra columna, efecto del turno con mediciones repetidas dentro de cada planta', 'r', 'mixtos'),
    ('compara grupos teniendo en cuenta la edad, sin mediciones repetidas dentro de cada planta', 'r', 'variante_ancova'),
    ('sin mediciones repetidas dentro de cada planta, compara grupos teniendo en cuenta la edad', 'r', 'variante_ancova'),
    ('medir el acuerdo entre dos evaluadores que puntúan lo mismo', 'r', 'variante_icc'),
    ('junta en una celda, separados por comas, los nombres de cada equipo', 'trabajo', 'agrupar_resumir'),
    ('reúne en una sola celda separados por comas los ingredientes de cada plato', 'trabajo', 'agrupar_resumir'),
    ('reúne en una celda separados por comas los ingredientes de cada receta, sin calcular el coste de la receta', 'trabajo', 'agrupar_resumir'),
    ('sin calcular el coste de la receta, reúne en una celda separados por comas los ingredientes de cada receta', 'trabajo', 'agrupar_resumir'),
    ('calcula el coste de la receta sumando sus ingredientes, sin reunir en una celda los ingredientes de cada receta', 'r', 'coste_receta_producto'),
    ('sin reunir en una celda los ingredientes de cada receta, calcula el coste de la receta sumando sus ingredientes', 'r', 'coste_receta_producto'),
    ('junta el nombre y los apellidos en un solo texto', 'trabajo', 'unir_columnas'),
    ('qué porcentaje de las ventas totales corresponde a cada tienda', 'r', 'agrupar_resumir'),
]


def test_frases_aterriza_por_oficio_26():
    assert len(FRASES_57) == 97
    for tarea, banco, pieza in FRASES_57:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('aparta las líneas completamente en blanco, sin rellenar los huecos en blanco', 'quitar_filas_vacias', ('rellenar',)),
            ('sin rellenar los huecos en blanco, aparta las líneas completamente en blanco', 'quitar_filas_vacias', ('rellenar',)),
            ('rellena los huecos en blanco, sin apartar las líneas completamente en blanco', 'rellenar_vacios', ('vacías',)),
            ('sin apartar las líneas completamente en blanco, rellena los huecos en blanco', 'rellenar_vacios', ('vacías',)),
            ('retira las entregas a las que les falta la dirección obligatoria, sin comprobar la calidad', 'quitar_filas_con_celdas_vacias', ('calidad',)),
            ('sin comprobar la calidad, retira las entregas a las que les falta la dirección obligatoria', 'quitar_filas_con_celdas_vacias', ('calidad',)),
            ('comprueba que no falte la dirección obligatoria, sin retirar las entregas a las que les falta', 'comprobar_calidad', ('incompletas',)),
            ('sin retirar las entregas a las que les falta la dirección, comprueba que no falte la dirección obligatoria', 'comprobar_calidad', ('incompletas',)),
            ('donde aparezca «urg» escribe «urgente», sin crear una columna según condición', 'buscar_reemplazar', ('condición',)),
            ('sin crear una columna según condición, donde aparezca «urg» escribe «urgente»', 'buscar_reemplazar', ('condición',)),
            ('escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto, sin sustituir donde aparezca «pte»', 'columna_segun_condicion', ('reemplazar',)),
            ('sin sustituir donde aparezca «pte» por «pendiente», escribe «urgente» cuando el plazo sea menor de dos días y «normal» en el resto', 'columna_segun_condicion', ('reemplazar',)),
            ('en las casillas sin taller asignado escribe «por asignar», sin poner el mismo valor en todas las casillas', 'rellenar_vacios', ('valor fijo',)),
            ('sin poner el mismo valor en todas las casillas, en las casillas sin taller asignado escribe «por asignar»', 'rellenar_vacios', ('valor fijo',)),
            ('pon «por asignar» en todas las casillas, sin escribir en las casillas sin taller asignado', 'columna_valor_fijo', ('rellenar',)),
            ('sin escribir en las casillas sin taller asignado, pon el mismo valor en todas las casillas', 'columna_valor_fijo', ('rellenar',)),
            ('desecha las líneas cuyo precio trae letras, sin mostrarlas aparte para revisarlas', 'quitar_filas_con_errores', ('ver filas',)),
            ('sin mostrarlas aparte para revisarlas, desecha las líneas cuyo precio trae letras y no se lee como cantidad', 'quitar_filas_con_errores', ('ver filas',)),
            ('muestra aparte las líneas cuyo stock trae letras para revisarlas sin borrarlas', 'ver_filas_con_errores', ('quitar filas',)),
            ('sin desechar las líneas que traen letras, muestra aparte las líneas cuyo stock trae letras para revisarlas', 'ver_filas_con_errores', ('quitar filas',)),
            ('trae la categoría por su código del catálogo, sin generar todas las combinaciones esperadas', 'buscar_en_otra', ('combinaciones', 'esperadas')),
            ('sin generar todas las combinaciones esperadas, trae la categoría por su código del catálogo', 'buscar_en_otra', ('combinaciones', 'esperadas')),
            ('genera todas las combinaciones esperadas de producto y mes, sin traer la categoría por su código del catálogo', 'generar_esperadas', ('buscar en otra',)),
            ('sin traer la categoría por su código del catálogo, genera todas las combinaciones esperadas de producto y mes', 'generar_esperadas', ('buscar en otra',)),
            ('dime las razones casi idénticas con una letra cambiada, sin quitar los repetidos exactos', 'buscar_parecidos', ('repetidos',)),
            ('sin quitar los repetidos exactos, dime las razones casi idénticas con una letra cambiada', 'buscar_parecidos', ('repetidos',)),
            ('quita los duplicados exactos dejando una copia, sin buscar razones casi idénticas que podrían ser la misma empresa', 'quitar_duplicados', ('parecidos',)),
            ('sin buscar razones casi idénticas que podrían ser la misma empresa, quita los duplicados exactos dejando una copia', 'quitar_duplicados', ('parecidos',)),
            ('suprime la columna de notas, sin buscar filas sin pareja en la otra tabla', 'eliminar_columna', ('pareja',)),
            ('sin buscar filas sin pareja en la otra tabla, suprime la columna de notas', 'eliminar_columna', ('pareja',)),
            ('busca las filas sin pareja en la otra tabla, sin suprimir la columna de notas', 'filas_sin_pareja', ('eliminar columnas',)),
            ('sin suprimir la columna de notas, busca las filas sin pareja en la otra tabla', 'filas_sin_pareja', ('eliminar columnas',)),
            ('reconstruye cómo ha variado la cuota de cada socio con los recibos de cada mes, sin resumir una columna de cuotas', 'historico_cambios', ('resumir una columna',)),
            ('sin resumir una columna de cuotas, reconstruye cómo ha variado la cuota de cada socio con los recibos de cada mes', 'historico_cambios', ('resumir una columna',)),
            ('resume una columna de cuotas, sin reconstruir el histórico de cada socio', 'descriptivos', ('histórico',)),
            ('sin reconstruir el histórico de cada socio, resume una columna de cuotas', 'descriptivos', ('histórico',)),
            ('busca reservas de la misma sala que se pisen, sin buscar nombres casi idénticos', 'detectar_solapes', ('parecidos',)),
            ('sin buscar nombres casi idénticos, busca reservas de la misma sala que se pisen en el horario', 'detectar_solapes', ('parecidos',)),
            ('busca nombres casi idénticos con una letra cambiada, sin buscar reservas que se pisen en el horario', 'buscar_parecidos', ('solapes',)),
            ('sin buscar reservas que se pisen en el horario, busca nombres casi idénticos con una letra cambiada', 'buscar_parecidos', ('solapes',)),
            ('compara lo pensado con lo gastado de verdad, sin comparar los clientes nuevos frente a los de siempre', 'comparar_cantidades', ('comparar grupos',)),
            ('sin comparar los clientes nuevos frente a los de siempre, compara lo pensado con lo gastado de verdad', 'comparar_cantidades', ('comparar grupos',)),
            ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin comparar lo pensado con lo gastado de verdad', 'comparar_grupos', ('esperado',)),
            ('sin comparar lo pensado con lo gastado de verdad, compara el gasto medio de los clientes nuevos frente a los de siempre', 'comparar_grupos', ('esperado',)),
            ('explica el número de averías al mes según las horas de uso, sin explicar las ventas a partir del gasto', 'variante_poisson', ('regresión',)),
            ('sin explicar las ventas a partir del gasto, explica el número de averías al mes según las horas de uso', 'variante_poisson', ('regresión',)),
            ('explica las ventas a partir del gasto en publicidad y del precio, sin explicar el número de averías al mes según las horas', 'regresion', ('poisson', 'conteos')),
            ('sin explicar el número de averías al mes según las horas, explica las ventas a partir del gasto en publicidad y del precio', 'regresion', ('poisson', 'conteos')),
            ('efecto del turno con mediciones repetidas dentro de cada planta, sin comparar grupos teniendo en cuenta otra columna', 'mixtos', ('ancova',)),
            ('sin comparar grupos teniendo en cuenta otra columna, efecto del turno con mediciones repetidas dentro de cada planta', 'mixtos', ('ancova',)),
            ('compara grupos teniendo en cuenta la edad, sin mediciones repetidas dentro de cada planta', 'variante_ancova', ('mixtos',)),
            ('sin mediciones repetidas dentro de cada planta, compara grupos teniendo en cuenta la edad', 'variante_ancova', ('mixtos',)),
            ('reúne en una celda separados por comas los ingredientes de cada receta, sin calcular el coste de la receta', 'agrupar_resumir', ('coste',)),
            ('sin calcular el coste de la receta, reúne en una celda separados por comas los ingredientes de cada receta', 'agrupar_resumir', ('coste',)),
            ('calcula el coste de la receta sumando sus ingredientes, sin reunir en una celda los ingredientes de cada receta', 'coste_receta_producto', ('agrupar',)),
            ('sin reunir en una celda los ingredientes de cada receta, calcula el coste de la receta sumando sus ingredientes', 'coste_receta_producto', ('agrupar',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_58 = [
    ('cuál es el coste de fabricar cada silla sumando el coste de sus componentes', 'r', 'coste_receta_producto'),
    ('cuánto cuesta producir cada mueble a partir de lo que cuestan sus materiales', 'r', 'coste_receta_producto'),
    ('el coste de montar cada bicicleta sumando lo que cuesta cada parte', 'r', 'coste_receta_producto'),
    ('cuánto cuesta preparar cada plato sumando sus ingredientes', 'r', 'coste_receta_producto'),
    ('calcula el coste de hacer cada armario sumando todas sus piezas', 'r', 'coste_receta_producto'),
    ('cuánto cuesta construir cada estantería juntando el coste de sus materiales', 'r', 'coste_receta_producto'),
    ('calcula cuánto cuesta hacer cada mesa sumando sus piezas, sin reunir en una celda separados por comas los ingredientes de cada receta', 'r', 'coste_receta_producto'),
    ('sin reunir en una celda separados por comas los ingredientes de cada receta, calcula cuánto cuesta hacer cada mesa sumando sus piezas', 'r', 'coste_receta_producto'),
    ('reúne en una celda separados por comas los ingredientes de cada receta, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'trabajo', 'agrupar_resumir'),
    ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, reúne en una celda separados por comas los ingredientes de cada receta', 'trabajo', 'agrupar_resumir'),
    ('cuánto cuesta hacer cada mesa sumando sus piezas, sin sumar el total vendido en cada tienda', 'r', 'coste_receta_producto'),
    ('sin sumar el total vendido en cada tienda, cuánto cuesta hacer cada mesa sumando sus piezas', 'r', 'coste_receta_producto'),
    ('cuánto se vendió en total en cada tienda, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'trabajo', 'agrupar_resumir'),
    ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, cuánto se vendió en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('cuánto cuesta hacer cada mesa sumando sus piezas, sin crear una columna multiplicando el precio por la cantidad', 'r', 'coste_receta_producto'),
    ('sin crear una columna multiplicando el precio por la cantidad, cuánto cuesta hacer cada mesa sumando sus piezas', 'r', 'coste_receta_producto'),
    ('crea una columna multiplicando el precio por la cantidad de cada línea, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'trabajo', 'calculadora'),
    ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, crea una columna multiplicando el precio por la cantidad de cada línea', 'trabajo', 'calculadora'),
    ('cuánto suma lo que cuestan todas las piezas de cada almacén', 'trabajo', 'agrupar_resumir'),
    ('suma en cada fila el precio del producto y el coste de envío en una columna de total', 'trabajo', 'calculadora'),
    ('explica la cantidad de reclamaciones por semana según el número de envíos', 'r', 'variante_poisson'),
    ('modela el número de visitas al día en función de las horas de apertura', 'r', 'variante_poisson'),
    ('explica cuántas incidencias hay al mes según las horas de uso', 'r', 'variante_poisson'),
    ('explica el número de incidencias mensuales según las horas de funcionamiento', 'r', 'variante_poisson'),
    ('explica el número de incidencias al mes según las horas de uso, sin explicar las ventas a partir del gasto', 'r', 'variante_poisson'),
    ('sin explicar las ventas a partir del gasto, explica el número de incidencias al mes según las horas de uso', 'r', 'variante_poisson'),
    ('explica las ventas a partir del gasto en publicidad y del precio, sin explicar el número de incidencias al mes según las horas', 'r', 'regresion'),
    ('sin explicar el número de incidencias al mes según las horas, explica las ventas a partir del gasto en publicidad y del precio', 'r', 'regresion'),
    ('sin tener en cuenta el número de incidencias al mes según las horas, explica las ventas a partir del gasto en publicidad', 'r', 'regresion'),
    ('sin resumir una columna, explica el número de incidencias al mes según las horas de uso', 'r', 'variante_poisson'),
    ('explica las ventas mensuales a partir de la publicidad y el precio medio', 'r', 'regresion'),
    ('resume una columna de incidencias mensuales', 'r', 'descriptivos'),
    ('mira la relación entre las horas de uso y las incidencias', 'r', 'correlacion'),
    ('mira si el efecto de la publicidad sobre las ventas varía según el canal', 'r', 'variante_moderacion'),
    ('comprueba si la influencia del precio en la demanda depende de la zona', 'r', 'variante_moderacion'),
    ('mide si lo que hace la formación en la productividad es distinto según el turno', 'r', 'variante_moderacion'),
    ('la relación entre el precio y las ventas cambia con la temporada', 'r', 'variante_moderacion'),
    ('comprueba si lo que hace el descuento en las ventas cambia según la temporada, sin medir el efecto a través de la confianza', 'r', 'variante_moderacion'),
    ('sin medir el efecto a través de la confianza, comprueba si lo que hace el descuento en las ventas cambia según la temporada', 'r', 'variante_moderacion'),
    ('mira si la formación mejora las ventas a través de la confianza del equipo, sin comprobar si lo que hace el descuento cambia según la temporada', 'r', 'mediacion'),
    ('sin comprobar si lo que hace el descuento cambia según la temporada, mira si la formación mejora las ventas a través de la confianza del equipo', 'r', 'mediacion'),
    ('sin comprobar si el efecto cambia según la temporada, mira si la formación mejora las ventas a través de la confianza', 'r', 'mediacion'),
    ('mira si la formación mejora las ventas a través de la confianza, sin comprobar si el efecto cambia según la temporada', 'r', 'mediacion'),
    ('comprueba si lo que hace el descuento en las ventas cambia según la temporada, sin explicar las ventas a partir del gasto', 'r', 'variante_moderacion'),
    ('sin explicar las ventas a partir del gasto, comprueba si lo que hace el descuento en las ventas cambia según la temporada', 'r', 'variante_moderacion'),
    ('explica las ventas a partir del gasto en publicidad, sin comprobar si lo que hace el descuento cambia según la temporada', 'r', 'regresion'),
    ('sin comprobar si lo que hace el descuento cambia según la temporada, explica las ventas a partir del gasto en publicidad', 'r', 'regresion'),
    ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin comprobar si lo que hace el descuento cambia según la temporada', 'r', 'comparar_grupos'),
    ('cuánto se vendió en total en cada temporada', 'trabajo', 'agrupar_resumir'),
    ('compara el peso medio de los envases con los 500 gramos que marca la etiqueta', 'r', 'variante_una_muestra'),
    ('comprueba si la medida media de las piezas coincide con el valor que promete la ficha', 'r', 'variante_una_muestra'),
    ('contrasta el contenido medio con el valor de referencia', 'r', 'variante_una_muestra'),
    ('compara el llenado medio con el litro que declara el envase', 'r', 'variante_una_muestra'),
    ('contrasta el llenado medio de las botellas con el litro que indica la etiqueta, sin comparar el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'variante_una_muestra'),
    ('sin comparar el gasto medio de los clientes nuevos frente a los de siempre, contrasta el llenado medio de las botellas con el litro que indica la etiqueta', 'r', 'variante_una_muestra'),
    ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin contrastar el llenado medio con el litro que indica la etiqueta', 'r', 'comparar_grupos'),
    ('sin contrastar el llenado medio con el litro que indica la etiqueta, compara el gasto medio de los clientes nuevos frente a los de siempre', 'r', 'comparar_grupos'),
    ('sin comparar grupos, contrasta el llenado medio con el litro que indica la etiqueta', 'r', 'variante_una_muestra'),
    ('contrasta el llenado medio con el litro que indica la etiqueta, sin comparar el presupuesto previsto con el gasto real', 'r', 'variante_una_muestra'),
    ('sin comparar el presupuesto previsto con el gasto real, contrasta el llenado medio con el litro que indica la etiqueta', 'r', 'variante_una_muestra'),
    ('compara el presupuesto previsto con el gasto real de cada proyecto, sin contrastar el llenado medio con el litro que indica la etiqueta', 'r', 'comparar_cantidades'),
    ('sin contrastar el llenado medio con el litro que indica la etiqueta, compara el presupuesto previsto con el gasto real de cada proyecto', 'r', 'comparar_cantidades'),
    ('resume la columna de llenado con media y mediana, sin contrastar el llenado medio con el litro que indica la etiqueta', 'r', 'descriptivos'),
    ('sin contrastar el llenado medio con el litro que indica la etiqueta, resume la columna de llenado con media y mediana', 'r', 'descriptivos'),
]


def test_frases_aterriza_por_oficio_27():
    assert len(FRASES_58) == 64
    for tarea, banco, pieza in FRASES_58:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('calcula cuánto cuesta hacer cada mesa sumando sus piezas, sin reunir en una celda separados por comas los ingredientes de cada receta', 'coste_receta_producto', ('celda', 'agrupar')),
            ('sin reunir en una celda separados por comas los ingredientes de cada receta, calcula cuánto cuesta hacer cada mesa sumando sus piezas', 'coste_receta_producto', ('celda', 'agrupar')),
            ('reúne en una celda separados por comas los ingredientes de cada receta, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'agrupar_resumir', ('coste',)),
            ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, reúne en una celda separados por comas los ingredientes de cada receta', 'agrupar_resumir', ('coste',)),
            ('cuánto cuesta hacer cada mesa sumando sus piezas, sin sumar el total vendido en cada tienda', 'coste_receta_producto', ('agrupar',)),
            ('sin sumar el total vendido en cada tienda, cuánto cuesta hacer cada mesa sumando sus piezas', 'coste_receta_producto', ('agrupar',)),
            ('cuánto se vendió en total en cada tienda, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'agrupar_resumir', ('coste',)),
            ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, cuánto se vendió en total en cada tienda', 'agrupar_resumir', ('coste',)),
            ('cuánto cuesta hacer cada mesa sumando sus piezas, sin crear una columna multiplicando el precio por la cantidad', 'coste_receta_producto', ('calculadora',)),
            ('sin crear una columna multiplicando el precio por la cantidad, cuánto cuesta hacer cada mesa sumando sus piezas', 'coste_receta_producto', ('calculadora',)),
            ('crea una columna multiplicando el precio por la cantidad de cada línea, sin calcular cuánto cuesta hacer cada mesa sumando sus piezas', 'calculadora', ('coste',)),
            ('sin calcular cuánto cuesta hacer cada mesa sumando sus piezas, crea una columna multiplicando el precio por la cantidad de cada línea', 'calculadora', ('coste',)),
            ('explica el número de incidencias al mes según las horas de uso, sin explicar las ventas a partir del gasto', 'variante_poisson', ('regresión',)),
            ('sin explicar las ventas a partir del gasto, explica el número de incidencias al mes según las horas de uso', 'variante_poisson', ('regresión',)),
            ('explica las ventas a partir del gasto en publicidad y del precio, sin explicar el número de incidencias al mes según las horas', 'regresion', ('poisson', 'conteos')),
            ('sin explicar el número de incidencias al mes según las horas, explica las ventas a partir del gasto en publicidad y del precio', 'regresion', ('poisson', 'conteos')),
            ('comprueba si lo que hace el descuento en las ventas cambia según la temporada, sin medir el efecto a través de la confianza', 'variante_moderacion', ('mediación', 'a través')),
            ('sin medir el efecto a través de la confianza, comprueba si lo que hace el descuento en las ventas cambia según la temporada', 'variante_moderacion', ('mediación', 'a través')),
            ('mira si la formación mejora las ventas a través de la confianza del equipo, sin comprobar si lo que hace el descuento cambia según la temporada', 'mediacion', ('moderación',)),
            ('sin comprobar si lo que hace el descuento cambia según la temporada, mira si la formación mejora las ventas a través de la confianza del equipo', 'mediacion', ('moderación',)),
            ('comprueba si lo que hace el descuento en las ventas cambia según la temporada, sin explicar las ventas a partir del gasto', 'variante_moderacion', ('regresión',)),
            ('sin explicar las ventas a partir del gasto, comprueba si lo que hace el descuento en las ventas cambia según la temporada', 'variante_moderacion', ('regresión',)),
            ('explica las ventas a partir del gasto en publicidad, sin comprobar si lo que hace el descuento cambia según la temporada', 'regresion', ('moderación',)),
            ('sin comprobar si lo que hace el descuento cambia según la temporada, explica las ventas a partir del gasto en publicidad', 'regresion', ('moderación',)),
            ('contrasta el llenado medio de las botellas con el litro que indica la etiqueta, sin comparar el gasto medio de los clientes nuevos frente a los de siempre', 'variante_una_muestra', ('comparar grupos',)),
            ('sin comparar el gasto medio de los clientes nuevos frente a los de siempre, contrasta el llenado medio de las botellas con el litro que indica la etiqueta', 'variante_una_muestra', ('comparar grupos',)),
            ('compara el gasto medio de los clientes nuevos frente a los de siempre, sin contrastar el llenado medio con el litro que indica la etiqueta', 'comparar_grupos', ('referencia', 'etiqueta')),
            ('sin contrastar el llenado medio con el litro que indica la etiqueta, compara el gasto medio de los clientes nuevos frente a los de siempre', 'comparar_grupos', ('referencia', 'etiqueta')),
            ('contrasta el llenado medio con el litro que indica la etiqueta, sin comparar el presupuesto previsto con el gasto real', 'variante_una_muestra', ('esperado',)),
            ('sin comparar el presupuesto previsto con el gasto real, contrasta el llenado medio con el litro que indica la etiqueta', 'variante_una_muestra', ('esperado',)),
            ('compara el presupuesto previsto con el gasto real de cada proyecto, sin contrastar el llenado medio con el litro que indica la etiqueta', 'comparar_cantidades', ('referencia',)),
            ('sin contrastar el llenado medio con el litro que indica la etiqueta, compara el presupuesto previsto con el gasto real de cada proyecto', 'comparar_cantidades', ('referencia',)),
            ('resume la columna de llenado con media y mediana, sin contrastar el llenado medio con el litro que indica la etiqueta', 'descriptivos', ('referencia',)),
            ('sin contrastar el llenado medio con el litro que indica la etiqueta, resume la columna de llenado con media y mediana', 'descriptivos', ('referencia',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la palabra suelta
# (numero seguido a cada fila desde la primera en numerar
# filas y no en ordenar, quedarse solo con unas columnas y
# ponerles nombres claros en seleccionar y renombrar y no
# en filtrar, la evolucion de cada local mes a mes con los
# recibos en el historico de cambios y no sin destino, y
# que toca producir y adquirir para los encargos en
# necesidades de fabricacion y compra y no en prever una
# serie), con vecinos y negaciones en ambos ordenes.
FRASES_59 = [
    ('pon un número correlativo a cada registro desde el primero', 'trabajo', 'numerar_filas'),
    ('asigna una numeración consecutiva a cada línea empezando por el uno', 'trabajo', 'numerar_filas'),
    ('añade un número seguido a cada ficha', 'trabajo', 'numerar_filas'),
    ('enumera las filas de la primera a la última', 'trabajo', 'numerar_filas'),
    ('dale un número consecutivo a cada renglón empezando por el uno', 'trabajo', 'numerar_filas'),
    ('numerar las líneas desde la primera', 'trabajo', 'numerar_filas'),
    ('pon un número seguido a cada fila empezando por la primera, sin ordenar el listado por importe', 'trabajo', 'numerar_filas'),
    ('sin ordenar el listado por importe, pon un número seguido a cada fila empezando por la primera', 'trabajo', 'numerar_filas'),
    ('ordena el listado por importe, sin poner un número seguido a cada fila', 'trabajo', 'ordenar'),
    ('sin poner un número seguido a cada fila, ordena el listado por importe', 'trabajo', 'ordenar'),
    ('ordena los pedidos por fecha de entrega', 'trabajo', 'ordenar'),
    ('ordena las facturas de mayor a menor importe', 'trabajo', 'ordenar'),
    ('quédate con la última fila de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('crea una columna multiplicando el precio por la cantidad de cada línea', 'trabajo', 'calculadora'),
    ('suma en cada fila el precio y el coste de envío en una columna', 'trabajo', 'calculadora'),
    ('deja solo cliente, fecha e importe y cámbiales el nombre por unos cortos', 'trabajo', 'seleccionar_renombrar'),
    ('conserva únicamente nombre y total y ponles nombres claros', 'trabajo', 'seleccionar_renombrar'),
    ('quédate solo con nombre, ciudad y saldo, y renombra esas columnas', 'trabajo', 'seleccionar_renombrar'),
    ('mantén solo código y precio y dales nombres cortos', 'trabajo', 'seleccionar_renombrar'),
    ('deja únicamente fecha y total, y renombra esas dos columnas', 'trabajo', 'seleccionar_renombrar'),
    ('quédate solo con día, taller y coste, y ponles nombres claros, sin filtrar las filas vencidas', 'trabajo', 'seleccionar_renombrar'),
    ('sin filtrar las filas vencidas, quédate solo con día, taller y coste, y ponles nombres claros', 'trabajo', 'seleccionar_renombrar'),
    ('quédate solo con las filas vencidas, sin poner nombres claros a las columnas', 'trabajo', 'filtrar'),
    ('sin poner nombres claros a las columnas, quédate solo con las filas vencidas', 'trabajo', 'filtrar'),
    ('quédate solo con los envíos de Córdoba', 'trabajo', 'filtrar'),
    ('quédate únicamente con los pedidos sin entregar', 'trabajo', 'filtrar'),
    ('elimina la columna de observaciones', 'trabajo', 'eliminar_columna'),
    ('suprime la columna que no debe aparecer en el listado', 'trabajo', 'eliminar_columna'),
    ('renombra las columnas con nombres claros', 'trabajo', 'seleccionar_renombrar'),
    ('enseña la evolución de la cuota de cada socio mes a mes con los recibos', 'r', 'historico_cambios'),
    ('muestra el historial del sueldo de cada trabajador año a año a partir de las nóminas', 'r', 'historico_cambios'),
    ('la trayectoria del precio de cada producto mes a mes según las facturas', 'r', 'historico_cambios'),
    ('reconstruye la evolución del alquiler de cada local periodo a periodo', 'r', 'historico_cambios'),
    ('ver la evolución de la renta de cada vivienda año a año con los recibos', 'r', 'historico_cambios'),
    ('el histórico de la cuota de cada cliente periodo a periodo según los registros', 'r', 'historico_cambios'),
    ('muestra la evolución del alquiler de cada local mes a mes a partir de los recibos, sin prever las ventas del próximo mes', 'r', 'historico_cambios'),
    ('sin prever las ventas del próximo mes, muestra la evolución del alquiler de cada local mes a mes a partir de los recibos', 'r', 'historico_cambios'),
    ('prever las ventas del próximo mes, sin mostrar la evolución del alquiler de cada local mes a mes', 'r', 'serie_temporal'),
    ('sin mostrar la evolución del alquiler de cada local mes a mes, prever las ventas del próximo mes', 'r', 'serie_temporal'),
    ('prever las ventas del próximo mes', 'r', 'serie_temporal'),
    ('cuánto se facturó en total en cada local en cada mes', 'trabajo', 'agrupar_resumir'),
    ('cuánto se vendió en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('resume la columna de alquileres con media y mediana', 'r', 'descriptivos'),
    ('resume una columna de ventas con media y mediana', 'r', 'descriptivos'),
    ('qué hay que fabricar y qué hay que comprar para cubrir los pedidos del próximo mes', 'r', 'necesidades_fabricar_comprar'),
    ('dime qué debemos producir y qué debemos pedir para atender la demanda de la próxima semana', 'r', 'necesidades_fabricar_comprar'),
    ('qué toca elaborar y qué toca adquirir para cumplir los encargos del mes que viene', 'r', 'necesidades_fabricar_comprar'),
    ('qué conviene fabricar y qué conviene comprar para satisfacer la demanda del próximo periodo', 'r', 'necesidades_fabricar_comprar'),
    ('hay que producir unas cosas y comprar otras para cubrir los encargos de la próxima semana', 'r', 'necesidades_fabricar_comprar'),
    ('qué toca producir y qué toca adquirir para atender los encargos del próximo mes, sin prever la demanda', 'r', 'necesidades_fabricar_comprar'),
    ('sin prever la demanda, qué toca producir y qué toca adquirir para atender los encargos del próximo mes', 'r', 'necesidades_fabricar_comprar'),
    ('prever la demanda del próximo mes, sin decir qué toca producir y qué toca adquirir para los encargos', 'r', 'serie_temporal'),
    ('sin decir qué toca producir y qué toca adquirir para los encargos, prever la demanda del próximo mes', 'r', 'serie_temporal'),
    ('prever la demanda del próximo mes', 'r', 'serie_temporal'),
    ('prever las ventas de los próximos meses con margen', 'r', 'serie_temporal'),
    ('cuánto cuesta hacer cada mesa sumando lo que cuestan todas sus piezas', 'r', 'coste_receta_producto'),
    ('cuánto cuesta fabricar cada silla sumando lo que cuestan todos sus materiales', 'r', 'coste_receta_producto'),
    ('cuánto se vendió en total en cada mes', 'trabajo', 'agrupar_resumir'),
    ('ponle un número seguido a cada registro', 'trabajo', 'numerar_filas'),
    ('quédate solo con importe y fecha y ponles nombres cortos', 'trabajo', 'seleccionar_renombrar'),
]


def test_frases_aterriza_por_oficio_28():
    assert len(FRASES_59) == 60
    for tarea, banco, pieza in FRASES_59:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('pon un número seguido a cada fila empezando por la primera, sin ordenar el listado por importe', 'numerar_filas', ('ordenar',)),
            ('sin ordenar el listado por importe, pon un número seguido a cada fila empezando por la primera', 'numerar_filas', ('ordenar',)),
            ('ordena el listado por importe, sin poner un número seguido a cada fila', 'ordenar', ('numerar',)),
            ('sin poner un número seguido a cada fila, ordena el listado por importe', 'ordenar', ('numerar',)),
            ('quédate solo con día, taller y coste, y ponles nombres claros, sin filtrar las filas vencidas', 'seleccionar_renombrar', ('filtrar',)),
            ('sin filtrar las filas vencidas, quédate solo con día, taller y coste, y ponles nombres claros', 'seleccionar_renombrar', ('filtrar',)),
            ('quédate solo con las filas vencidas, sin poner nombres claros a las columnas', 'filtrar', ('renombrar', 'nombres')),
            ('sin poner nombres claros a las columnas, quédate solo con las filas vencidas', 'filtrar', ('renombrar', 'nombres')),
            ('muestra la evolución del alquiler de cada local mes a mes a partir de los recibos, sin prever las ventas del próximo mes', 'historico_cambios', ('prever', 'serie')),
            ('sin prever las ventas del próximo mes, muestra la evolución del alquiler de cada local mes a mes a partir de los recibos', 'historico_cambios', ('prever', 'serie')),
            ('prever las ventas del próximo mes, sin mostrar la evolución del alquiler de cada local mes a mes', 'serie_temporal', ('histórico', 'evolución')),
            ('sin mostrar la evolución del alquiler de cada local mes a mes, prever las ventas del próximo mes', 'serie_temporal', ('histórico', 'evolución')),
            ('qué toca producir y qué toca adquirir para atender los encargos del próximo mes, sin prever la demanda', 'necesidades_fabricar_comprar', ('prever', 'serie')),
            ('sin prever la demanda, qué toca producir y qué toca adquirir para atender los encargos del próximo mes', 'necesidades_fabricar_comprar', ('prever', 'serie')),
            ('prever la demanda del próximo mes, sin decir qué toca producir y qué toca adquirir para los encargos', 'serie_temporal', ('necesidades', 'fabricación')),
            ('sin decir qué toca producir y qué toca adquirir para los encargos, prever la demanda del próximo mes', 'serie_temporal', ('necesidades', 'fabricación')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la
# palabra suelta y la negacion se reaplica al
# final sobre el sintagma entero negado, en los
# dos bancos y en ambos ordenes (nombres que se
# parecen con una letra distinta en buscar
# parecidos y no en ANOVA, como ha cambiado lo
# de cada uno mes a mes en el historico de
# cambios y no en agrupar, items que miden de
# forma fiable en medir la fiabilidad de una
# escala y no en comprobar datos, equivaler
# dentro de un margen en equivalencia y no en
# A/B, y en negaciones del banco R lo afirmado
# manda: prever sin acumulado ni media movil,
# al subir bajan sin regresion, grafico sin
# texto con cifras y resumir la columna con
# media y dispersion sin contar valores), con
# vecinos y negaciones en ambos ordenes.
FRASES_60 = [
    ('hay nombres de clientes que se parecen mucho, con una letra diferente; dime cuáles podrían ser la misma persona', 'r', 'buscar_parecidos'),
    ('varias razones sociales se parecen, con una letra cambiada, y podrían ser la misma empresa', 'r', 'buscar_parecidos'),
    ('los nombres de las empresas se parecen con una letra de más; cuáles podrían ser la misma sociedad', 'r', 'buscar_parecidos'),
    ('nombres de proveedores parecidos, con una letra distinta, que podrían ser el mismo proveedor', 'r', 'buscar_parecidos'),
    ('dime qué nombres de clientes se parecen tanto que podrían ser la misma persona, con una letra diferente', 'r', 'buscar_parecidos'),
    ('compara las ventas de más de dos grupos', 'r', 'variante_anova'),
    ('compara el gasto medio de tres grupos de clientes', 'r', 'variante_anova'),
    ('compara las ventas de más de dos grupos, sin buscar nombres de proveedores que se parecen con una letra distinta', 'r', 'variante_anova'),
    ('sin buscar nombres de proveedores que se parecen con una letra distinta, compara las ventas de más de dos grupos', 'r', 'variante_anova'),
    ('hay fichas de clientes repetidas enteras, idénticas en todo; conserva una copia de cada una', 'trabajo', 'quitar_duplicados'),
    ('agrupa los clientes parecidos por sus hábitos de compra', 'r', 'clustering'),
    ('segmenta los clientes parecidos por lo que compran', 'r', 'clustering'),
    ('muestra cómo ha variado la tarifa de cada cliente trimestre a trimestre según los recibos', 'r', 'historico_cambios'),
    ('enseña cómo ha ido cambiando la cuota de cada socio mes a mes con los recibos', 'r', 'historico_cambios'),
    ('cómo ha cambiado el sueldo de cada trabajador año a año según las nóminas', 'r', 'historico_cambios'),
    ('muestra cómo ha cambiado el alquiler de cada vivienda mes a mes a partir de los recibos', 'r', 'historico_cambios'),
    ('ver cómo ha variado el precio de cada producto semana a semana según las facturas', 'r', 'historico_cambios'),
    ('preve las ventas del próximo mes', 'r', 'serie_temporal'),
    ('preve las ventas del próximo mes, sin mostrar cómo ha cambiado el precio de cada artículo mes a mes', 'r', 'serie_temporal'),
    ('sin mostrar cómo ha cambiado el precio de cada artículo mes a mes, preve las ventas del próximo mes', 'r', 'serie_temporal'),
    ('cuánto se facturó en total en cada tienda en cada mes', 'trabajo', 'agrupar_resumir'),
    ('cuánto se vendió en total en cada mes', 'trabajo', 'agrupar_resumir'),
    ('comprueba si las preguntas de la encuesta de satisfacción miden de forma fiable', 'r', 'mide_bien'),
    ('verifica la fiabilidad de los ítems del cuestionario de clima', 'r', 'mide_bien'),
    ('mide la consistencia de las preguntas del cuestionario', 'r', 'mide_bien'),
    ('comprueba si la escala del cuestionario mide bien', 'r', 'mide_bien'),
    ('verifica si los ítems de la escala son consistentes entre sí', 'r', 'mide_bien'),
    ('comprueba que los importes vienen como números y las fechas como fechas', 'trabajo', 'comprobar_datos'),
    ('comprueba que los datos no traen errores de formato, sin medir la fiabilidad de los ítems del cuestionario', 'trabajo', 'comprobar_datos'),
    ('sin medir la fiabilidad de los ítems del cuestionario, comprueba que los datos no traen errores de formato', 'trabajo', 'comprobar_datos'),
    ('comprueba que el tratamiento nuevo y el de siempre equivalen dentro de un margen pequeño', 'r', 'variante_tost'),
    ('verifica si los dos grupos son equivalentes dentro de una tolerancia estrecha', 'r', 'variante_tost'),
    ('comprueba la equivalencia entre la versión nueva y la antigua dentro de un margen admisible', 'r', 'variante_tost'),
    ('mide si la versión nueva y la antigua equivalen con un margen estrecho', 'r', 'variante_tost'),
    ('compara la conversión de la versión nueva y la antigua', 'r', 'variante_ab'),
    ('qué versión convierte más, la nueva o la antigua', 'r', 'variante_ab'),
    ('compara la conversión de la versión nueva y la antigua, sin comprobar si equivalen dentro de un margen estrecho', 'r', 'variante_ab'),
    ('sin comprobar si equivalen dentro de un margen estrecho, compara la conversión de la versión nueva y la antigua', 'r', 'variante_ab'),
    ('pronostica la demanda de los próximos meses con su margen, sin calcular el acumulado ni la media móvil', 'r', 'serie_temporal'),
    ('sin calcular el acumulado ni la media móvil, pronostica la demanda de los próximos meses con su margen', 'r', 'serie_temporal'),
    ('calcula el acumulado y la media móvil de las ventas', 'r', 'acumulado_media_movil'),
    ('calcula el acumulado y la media móvil de las ventas, sin prever las ventas de los próximos meses', 'r', 'acumulado_media_movil'),
    ('sin prever las ventas de los próximos meses, calcula el acumulado y la media móvil de las ventas', 'r', 'acumulado_media_movil'),
    ('mide si al subir la tarifa bajan los pedidos, sin explicar los pedidos con una regresión', 'r', 'correlacion'),
    ('sin explicar los pedidos con una regresión, mide si al subir la tarifa bajan los pedidos', 'r', 'correlacion'),
    ('explica las ventas con una regresión según el precio y la publicidad', 'r', 'regresion'),
    ('explica las ventas con una regresión, sin medir si al subir el precio bajan las ventas', 'r', 'regresion'),
    ('sin medir si al subir el precio bajan las ventas, explica las ventas con una regresión', 'r', 'regresion'),
    ('mide la relación entre el precio y las ventas', 'r', 'correlacion'),
    ('dibuja un gráfico de barras de pedidos por canal, sin escribir ningún texto resumen con cifras', 'r', 'grafico'),
    ('sin escribir ningún texto resumen con cifras, dibuja un gráfico de barras de pedidos por canal', 'r', 'grafico'),
    ('escribe un texto con las cifras de ventas del mes', 'r', 'texto_huecos'),
    ('escribe un texto resumen con cifras de ventas, sin dibujar un gráfico de barras', 'r', 'texto_huecos'),
    ('sin dibujar un gráfico de barras, escribe un texto resumen con cifras de ventas', 'r', 'texto_huecos'),
    ('resume la columna de alturas con media y dispersión, sin contar cuántas veces sale cada valor', 'r', 'descriptivos'),
    ('sin contar cuántas veces sale cada valor, resume la columna de alturas con media y dispersión', 'r', 'descriptivos'),
    ('resume la columna de pesos con media y mediana', 'r', 'descriptivos'),
    ('cuenta cuántas veces sale cada valor de la columna de estados', 'r', 'frecuencias'),
    ('cuenta cuántas veces sale cada valor, sin resumir la columna de pesos con media y dispersión', 'r', 'frecuencias'),
    ('sin resumir la columna de pesos con media y dispersión, cuenta cuántas veces sale cada valor', 'r', 'frecuencias'),
    ('calcula la media de ventas por tienda', 'r', 'agrupar_resumir'),
    ('media de ventas por canal', 'r', 'agrupar_resumir'),
    ('crea una columna multiplicando el precio por la cantidad de cada línea', 'trabajo', 'calculadora'),
    ('suma en cada fila el precio y el coste de envío en una columna', 'trabajo', 'calculadora'),
]


def test_frases_aterriza_por_oficio_29():
    assert len(FRASES_60) == 64
    for tarea, banco, pieza in FRASES_60:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('compara las ventas de más de dos grupos, sin buscar nombres de proveedores que se parecen con una letra distinta', 'variante_anova', ('parecidos',)),
            ('sin buscar nombres de proveedores que se parecen con una letra distinta, compara las ventas de más de dos grupos', 'variante_anova', ('parecidos',)),
            ('preve las ventas del próximo mes, sin mostrar cómo ha cambiado el precio de cada artículo mes a mes', 'serie_temporal', ('histórico', 'cambios')),
            ('sin mostrar cómo ha cambiado el precio de cada artículo mes a mes, preve las ventas del próximo mes', 'serie_temporal', ('histórico', 'cambios')),
            ('comprueba que los datos no traen errores de formato, sin medir la fiabilidad de los ítems del cuestionario', 'comprobar_datos', ('fiabilidad', 'escala')),
            ('sin medir la fiabilidad de los ítems del cuestionario, comprueba que los datos no traen errores de formato', 'comprobar_datos', ('fiabilidad', 'escala')),
            ('compara la conversión de la versión nueva y la antigua, sin comprobar si equivalen dentro de un margen estrecho', 'variante_ab', ('equivalencia', 'tost')),
            ('sin comprobar si equivalen dentro de un margen estrecho, compara la conversión de la versión nueva y la antigua', 'variante_ab', ('equivalencia', 'tost')),
            ('pronostica la demanda de los próximos meses con su margen, sin calcular el acumulado ni la media móvil', 'serie_temporal', ('acumulado', 'móvil')),
            ('sin calcular el acumulado ni la media móvil, pronostica la demanda de los próximos meses con su margen', 'serie_temporal', ('acumulado', 'móvil')),
            ('calcula el acumulado y la media móvil de las ventas, sin prever las ventas de los próximos meses', 'acumulado_media_movil', ('prever', 'serie')),
            ('sin prever las ventas de los próximos meses, calcula el acumulado y la media móvil de las ventas', 'acumulado_media_movil', ('prever', 'serie')),
            ('mide si al subir la tarifa bajan los pedidos, sin explicar los pedidos con una regresión', 'correlacion', ('regresión', 'explicar')),
            ('sin explicar los pedidos con una regresión, mide si al subir la tarifa bajan los pedidos', 'correlacion', ('regresión', 'explicar')),
            ('explica las ventas con una regresión, sin medir si al subir el precio bajan las ventas', 'regresion', ('relación',)),
            ('sin medir si al subir el precio bajan las ventas, explica las ventas con una regresión', 'regresion', ('relación',)),
            ('dibuja un gráfico de barras de pedidos por canal, sin escribir ningún texto resumen con cifras', 'grafico', ('escribir', 'cifras')),
            ('sin escribir ningún texto resumen con cifras, dibuja un gráfico de barras de pedidos por canal', 'grafico', ('escribir', 'cifras')),
            ('escribe un texto resumen con cifras de ventas, sin dibujar un gráfico de barras', 'texto_huecos', ('gráfico',)),
            ('sin dibujar un gráfico de barras, escribe un texto resumen con cifras de ventas', 'texto_huecos', ('gráfico',)),
            ('resume la columna de alturas con media y dispersión, sin contar cuántas veces sale cada valor', 'descriptivos', ('contar', 'proporciones')),
            ('sin contar cuántas veces sale cada valor, resume la columna de alturas con media y dispersión', 'descriptivos', ('contar', 'proporciones')),
            ('cuenta cuántas veces sale cada valor, sin resumir la columna de pesos con media y dispersión', 'frecuencias', ('resumir',)),
            ('sin resumir la columna de pesos con media y dispersión, cuenta cuántas veces sale cada valor', 'frecuencias', ('resumir',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea
