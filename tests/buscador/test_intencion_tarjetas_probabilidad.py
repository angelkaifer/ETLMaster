"""Tarjetas por probabilidad: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    DESTINO_BASE_PLANTILLA,
    PREGUNTAS_GUIADAS,
    resolver_intencion,
)

# La estructura manda sobre la
# palabra suelta (nombrar la calculadora o su
# formula es la calculadora de Trabajo sea cual
# sea el verbo, modificar el valor de una
# columna existente sin nombrarla es modificar
# valor, corregir solo un dato concreto es
# cambiar valores y no Benford por digito,
# juntar la tabla de una cosa con la de otra
# por su clave es unir tablas y no unir
# columnas, partir la columna en partes
# nombradas es dividir una columna, la curva
# ROC o la puntuacion que acierta
# distinguiendo dos clases es curva ROC y no
# filtrar, y la regresion afirmada manda sobre
# el a partir de), con vecinos y negaciones en
# ambos ordenes.
FRASES_61 = [
    ('usa la calculadora para sacar el precio con el descuento de cada artículo', 'trabajo', 'calculadora'),
    ('con la calculadora, suma el importe y los gastos de envío de cada pedido', 'trabajo', 'calculadora'),
    ('aplica la calculadora y multiplica las unidades por el precio de cada línea', 'trabajo', 'calculadora'),
    ('calculadora: resta el coste del precio para ver lo que queda en cada venta', 'trabajo', 'calculadora'),
    ('con una fórmula calcula el importe de cada línea con su IVA', 'trabajo', 'calculadora'),
    ('con la calculadora calcula los puntos de cada socio según lo que ha comprado', 'trabajo', 'calculadora'),
    ('modifica el valor de la columna de precio sumándole un euro a cada fila', 'trabajo', 'modificar_valor'),
    ('actualiza el valor de la columna de descuento en todas las filas', 'trabajo', 'modificar_valor'),
    ('modifica la columna de tarifa restándole dos puntos a cada registro', 'trabajo', 'modificar_valor'),
    ('ajusta el valor de la columna de recargo sumando un porcentaje a cada fila', 'trabajo', 'modificar_valor'),
    ('cambia el valor de la columna de comisión sumándole un punto a cada venta', 'trabajo', 'modificar_valor'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('cuánto se ha vendido en total en cada tienda', 'trabajo', 'agrupar_resumir'),
    ('cambia el tipo de la columna de importe a número', 'trabajo', 'cambiar_tipo'),
    ('redondea el valor de la columna de precio a dos decimales', 'trabajo', 'redondear'),
    ('con la calculadora calcula el total de cada pedido, sin agrupar por tienda', 'trabajo', 'calculadora'),
    ('sin agrupar por tienda, con la calculadora calcula el total de cada pedido', 'trabajo', 'calculadora'),
    ('modifica el valor de la columna de precio sumándole un euro a cada fila, sin usar la calculadora', 'trabajo', 'modificar_valor'),
    ('sin usar la calculadora, modifica el valor de la columna de precio sumándole un euro a cada fila', 'trabajo', 'modificar_valor'),
    ('con la calculadora suma el precio y el envío de cada pedido, sin modificar el valor de ninguna columna', 'trabajo', 'calculadora'),
    ('sin modificar el valor de ninguna columna, con la calculadora suma el precio y el envío de cada pedido', 'trabajo', 'calculadora'),
    ('agrupa las ventas en total por tienda, sin usar la calculadora', 'trabajo', 'agrupar_resumir'),
    ('sin usar la calculadora, agrupa las ventas en total por tienda', 'trabajo', 'agrupar_resumir'),
    ('corrige solo el teléfono de este proveedor concreto, que lo escribí con un dígito cambiado', 'trabajo', 'modificar_unico_valor'),
    ('arregla únicamente el correo de esta socia, que lo apunté mal', 'trabajo', 'modificar_unico_valor'),
    ('rectifica solo la fecha de esta factura concreta, que está mal apuntada', 'trabajo', 'modificar_unico_valor'),
    ('corrige el número de cuenta de este cliente concreto, que tiene un dígito equivocado', 'trabajo', 'modificar_unico_valor'),
    ('comprueba si los primeros dígitos de los importes siguen la ley de Benford', 'r', 'benford'),
    ('mira si los dígitos de las facturas parecen inventados con Benford', 'r', 'benford'),
    ('corrige solo el móvil de esta clienta concreta, sin comprobar los dígitos de los importes con Benford', 'trabajo', 'modificar_unico_valor'),
    ('sin comprobar los dígitos de los importes con Benford, corrige solo el móvil de esta clienta concreta', 'trabajo', 'modificar_unico_valor'),
    ('comprueba los primeros dígitos de los importes con Benford, sin corregir solo el móvil de esta clienta', 'r', 'benford'),
    ('sin corregir solo el móvil de esta clienta, comprueba los primeros dígitos de los importes con Benford', 'r', 'benford'),
    ('junta la tabla de ventas con la de tiendas por el código de tienda', 'trabajo', 'unir_tablas'),
    ('une la tabla de pedidos con la otra tabla de clientes por la clave de cliente', 'trabajo', 'unir_tablas'),
    ('cruza el listado de facturas con el de cobros por la referencia, trayendo las columnas de ambas', 'trabajo', 'unir_tablas'),
    ('enlaza la tabla de socios con la de cuotas por el código de socio', 'trabajo', 'unir_tablas'),
    ('une el nombre y el apellido en una sola columna', 'trabajo', 'unir_columnas'),
    ('junta la calle y el número en una sola columna separados por un espacio', 'trabajo', 'unir_columnas'),
    ('apila las ventas de enero y febrero una debajo de otra en una sola tabla', 'trabajo', 'apilar'),
    ('junta en una sola celda, separados por comas, los autores de cada libro', 'trabajo', 'agrupar_resumir'),
    ('junta la tabla de pedidos con la de clientes por el código, sin unir ninguna columna', 'trabajo', 'unir_tablas'),
    ('sin unir ninguna columna, junta la tabla de pedidos con la de clientes por el código', 'trabajo', 'unir_tablas'),
    ('une la calle y el número en una sola columna, sin juntar ninguna tabla', 'trabajo', 'unir_columnas'),
    ('sin juntar ninguna tabla, une la calle y el número en una sola columna', 'trabajo', 'unir_columnas'),
    ('parte la columna de la dirección en calle, número y ciudad', 'trabajo', 'dividir_columna'),
    ('divide la columna del nombre completo en nombre y apellidos', 'trabajo', 'dividir_columna'),
    ('separa la columna del domicilio en vía, portal y localidad', 'trabajo', 'dividir_columna'),
    ('la columna de la dirección, pártela en calle y número', 'trabajo', 'dividir_columna'),
    ('quédate con una parte del texto de las notas, los primeros caracteres', 'trabajo', 'parte_texto'),
    ('saca el mes de la fecha de compra en una columna aparte', 'trabajo', 'sacar_parte_fecha'),
    ('divide el gasto entre los días del mes en una columna nueva', 'trabajo', 'calculadora'),
    ('parte la columna de la dirección en calle y ciudad, sin unir ninguna columna', 'trabajo', 'dividir_columna'),
    ('sin unir ninguna columna, parte la columna de la dirección en calle y ciudad', 'trabajo', 'dividir_columna'),
    ('une el nombre y el apellido en una sola columna, sin dividir ninguna columna', 'trabajo', 'unir_columnas'),
    ('sin dividir ninguna columna, une el nombre y el apellido en una sola columna', 'trabajo', 'unir_columnas'),
    ('mide con su curva ROC qué tan bien acierta esta puntuación distinguiendo los que compran de los que no', 'r', 'curva_roc'),
    ('comprueba el acierto de esta puntuación con la curva ROC', 'r', 'curva_roc'),
    ('qué tan bien distingue esta puntuación a los clientes que se van, con su curva ROC', 'r', 'curva_roc'),
    ('mide si esta puntuación acierta distinguiendo positivos de negativos', 'r', 'curva_roc'),
    ('quédate solo con los clientes que se quedan este mes', 'trabajo', 'filtrar'),
    ('filtra los pedidos de los clientes que se van', 'trabajo', 'filtrar'),
    ('estima la probabilidad de que un cliente se vaya según su antigüedad', 'r', 'variante_logistica'),
    ('mide el acierto de esta puntuación con su curva ROC, sin filtrar ninguna fila', 'r', 'curva_roc'),
    ('sin filtrar ninguna fila, mide el acierto de esta puntuación con su curva ROC', 'r', 'curva_roc'),
    ('quédate solo con los clientes que se quedan, sin medir ninguna curva ROC', 'trabajo', 'filtrar'),
    ('sin medir ninguna curva ROC, quédate solo con los clientes que se quedan', 'trabajo', 'filtrar'),
    ('explica las ventas a partir del precio y la publicidad con una regresión', 'r', 'regresion'),
    ('explica el gasto a partir de los ingresos y la edad', 'r', 'regresion'),
    ('con una regresión explica el consumo a partir de la temperatura y la humedad', 'r', 'regresion'),
    ('mide la relación entre el precio y las ventas', 'r', 'correlacion'),
    ('mide si al bajar el precio suben las ventas, sin explicarlas con una regresión', 'r', 'correlacion'),
    ('sin explicar las ventas con una regresión, mide si al bajar el precio suben', 'r', 'correlacion'),
    ('explica las ventas a partir del precio con una regresión, sin medir la relación entre dos columnas', 'r', 'regresion'),
    ('sin medir la relación entre dos columnas, explica las ventas a partir del precio con una regresión', 'r', 'regresion'),
    ('parte la columna de la dirección en calle y ciudad, sin explicar nada con una regresión', 'trabajo', 'dividir_columna'),
    ('sin explicar nada con una regresión, parte la columna de la dirección en calle y ciudad', 'trabajo', 'dividir_columna'),
]


def test_frases_aterriza_por_oficio_30():
    assert len(FRASES_61) == 77
    for tarea, banco, pieza in FRASES_61:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('con la calculadora calcula el total de cada pedido, sin agrupar por tienda', 'calculadora', ('agrupar',)),
            ('sin agrupar por tienda, con la calculadora calcula el total de cada pedido', 'calculadora', ('agrupar',)),
            ('modifica el valor de la columna de precio sumándole un euro a cada fila, sin usar la calculadora', 'modificar_valor', ('calculadora',)),
            ('sin usar la calculadora, modifica el valor de la columna de precio sumándole un euro a cada fila', 'modificar_valor', ('calculadora',)),
            ('con la calculadora suma el precio y el envío de cada pedido, sin modificar el valor de ninguna columna', 'calculadora', ('modificar',)),
            ('sin modificar el valor de ninguna columna, con la calculadora suma el precio y el envío de cada pedido', 'calculadora', ('modificar',)),
            ('agrupa las ventas en total por tienda, sin usar la calculadora', 'agrupar_resumir', ('calculadora',)),
            ('sin usar la calculadora, agrupa las ventas en total por tienda', 'agrupar_resumir', ('calculadora',)),
            ('corrige solo el móvil de esta clienta concreta, sin comprobar los dígitos de los importes con Benford', 'modificar_unico_valor', ('benford', 'dígitos')),
            ('sin comprobar los dígitos de los importes con Benford, corrige solo el móvil de esta clienta concreta', 'modificar_unico_valor', ('benford', 'dígitos')),
            ('comprueba los primeros dígitos de los importes con Benford, sin corregir solo el móvil de esta clienta', 'benford', ('corregir', 'móvil')),
            ('sin corregir solo el móvil de esta clienta, comprueba los primeros dígitos de los importes con Benford', 'benford', ('corregir', 'móvil')),
            ('junta la tabla de pedidos con la de clientes por el código, sin unir ninguna columna', 'unir_tablas', ('columnas',)),
            ('sin unir ninguna columna, junta la tabla de pedidos con la de clientes por el código', 'unir_tablas', ('columnas',)),
            ('une la calle y el número en una sola columna, sin juntar ninguna tabla', 'unir_columnas', ('tabla', 'juntar')),
            ('sin juntar ninguna tabla, une la calle y el número en una sola columna', 'unir_columnas', ('tabla', 'juntar')),
            ('parte la columna de la dirección en calle y ciudad, sin unir ninguna columna', 'dividir_columna', ('unir',)),
            ('sin unir ninguna columna, parte la columna de la dirección en calle y ciudad', 'dividir_columna', ('unir',)),
            ('une el nombre y el apellido en una sola columna, sin dividir ninguna columna', 'unir_columnas', ('dividir',)),
            ('sin dividir ninguna columna, une el nombre y el apellido en una sola columna', 'unir_columnas', ('dividir',)),
            ('mide el acierto de esta puntuación con su curva ROC, sin filtrar ninguna fila', 'curva_roc', ('filtrar',)),
            ('sin filtrar ninguna fila, mide el acierto de esta puntuación con su curva ROC', 'curva_roc', ('filtrar',)),
            ('quédate solo con los clientes que se quedan, sin medir ninguna curva ROC', 'filtrar', ('roc', 'curva')),
            ('sin medir ninguna curva ROC, quédate solo con los clientes que se quedan', 'filtrar', ('roc', 'curva')),
            ('mide si al bajar el precio suben las ventas, sin explicarlas con una regresión', 'correlacion', ('regresión', 'explicar')),
            ('sin explicar las ventas con una regresión, mide si al bajar el precio suben', 'correlacion', ('regresión', 'explicar')),
            ('explica las ventas a partir del precio con una regresión, sin medir la relación entre dos columnas', 'regresion', ('relación',)),
            ('sin medir la relación entre dos columnas, explica las ventas a partir del precio con una regresión', 'regresion', ('relación',)),
            ('parte la columna de la dirección en calle y ciudad, sin explicar nada con una regresión', 'dividir_columna', ('regresión', 'explicar')),
            ('sin explicar nada con una regresión, parte la columna de la dirección en calle y ciudad', 'dividir_columna', ('regresión', 'explicar')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_62 = [
    ('sube el valor de la columna de precio sumándole un euro a cada fila', 'trabajo', 'modificar_valor'),
    ('baja el valor de la columna de tarifa restándole dos euros a cada registro', 'trabajo', 'modificar_valor'),
    ('aumenta el valor de la columna de recargo sumando un porcentaje a cada fila', 'trabajo', 'modificar_valor'),
    ('reduce el valor de la columna de descuento restándole un punto a cada venta', 'trabajo', 'modificar_valor'),
    ('incrementa el valor de la columna de comisión añadiendo un euro a cada línea', 'trabajo', 'modificar_valor'),
    ('crea una columna nueva sumando el precio y el envío de cada pedido', 'trabajo', 'calculadora'),
    ('mide si al bajar el precio suben las ventas', 'r', 'correlacion'),
    ('con la calculadora sube el precio de cada artículo un euro', 'trabajo', 'calculadora'),
    ('sube el valor de la columna de precio sumándole un euro a cada fila, sin usar la calculadora', 'trabajo', 'modificar_valor'),
    ('sin usar la calculadora, sube el valor de la columna de precio sumándole un euro a cada fila', 'trabajo', 'modificar_valor'),
    ('con la calculadora calcula el precio con el descuento de cada artículo, sin subir el valor de ninguna columna', 'trabajo', 'calculadora'),
    ('sin subir el valor de ninguna columna, con la calculadora calcula el precio con el descuento de cada artículo', 'trabajo', 'calculadora'),
    ('arregla únicamente la matrícula de este coche concreto, que la tecleé con una letra cambiada', 'trabajo', 'modificar_unico_valor'),
    ('corrige solo el número de cuenta de esta clienta, que lo escribí con un dígito equivocado', 'trabajo', 'modificar_unico_valor'),
    ('rectifica únicamente la referencia de este pedido concreto, que la apunté mal', 'trabajo', 'modificar_unico_valor'),
    ('arregla solo el código de este artículo, que tiene una letra cambiada', 'trabajo', 'modificar_unico_valor'),
    ('comprueba si los primeros dígitos de los importes siguen la ley de Benford', 'r', 'benford'),
    ('corrige solo la matrícula de este coche, sin comprobar los dígitos de los importes con Benford', 'trabajo', 'modificar_unico_valor'),
    ('sin comprobar los dígitos de los importes con Benford, corrige solo la matrícula de este coche', 'trabajo', 'modificar_unico_valor'),
    ('comprueba los primeros dígitos de los importes con Benford, sin corregir la matrícula de ningún coche', 'r', 'benford'),
    ('sin corregir la matrícula de ningún coche, comprueba los primeros dígitos de los importes con Benford', 'r', 'benford'),
    ('pega la tabla de líneas de pedido a la de pedidos por el número de pedido, con todas las columnas de las dos', 'trabajo', 'unir_tablas'),
    ('añade la tabla de clientes a la de ventas por el código de cliente', 'trabajo', 'unir_tablas'),
    ('pega el listado de cobros al de facturas por la referencia, con las columnas de ambas', 'trabajo', 'unir_tablas'),
    ('agrega la tabla de tiendas a la de pedidos por el código de tienda', 'trabajo', 'unir_tablas'),
    ('pega el nombre y el apellido en una sola columna', 'trabajo', 'unir_columnas'),
    ('añade una columna nueva con el precio más el envío de cada pedido', 'trabajo', 'calculadora'),
    ('apila las ventas de enero y febrero una debajo de otra en una sola tabla', 'trabajo', 'apilar'),
    ('pega la tabla de pedidos a la de clientes por el código, sin unir ninguna columna', 'trabajo', 'unir_tablas'),
    ('sin unir ninguna columna, pega la tabla de pedidos a la de clientes por el código', 'trabajo', 'unir_tablas'),
    ('une el nombre y el apellido en una sola columna, sin pegar ninguna tabla', 'trabajo', 'unir_columnas'),
    ('sin pegar ninguna tabla, une el nombre y el apellido en una sola columna', 'trabajo', 'unir_columnas'),
    ('mide qué tan bien acierta esta puntuación distinguiendo clientes que cancelan de los que continúan, con su curva ROC', 'r', 'curva_roc'),
    ('comprueba con la curva ROC si esta puntuación distingue a los que cancelan de los que siguen', 'r', 'curva_roc'),
    ('mide si esta puntuación acierta distinguiendo a los clientes que cancelan de los que continúan', 'r', 'curva_roc'),
    ('estima cuánto tardan los clientes en cancelar desde que se dan de alta', 'r', 'supervivencia'),
    ('mide el acierto de esta puntuación con su curva ROC, sin estimar cuánto tardan en cancelar', 'r', 'curva_roc'),
    ('sin estimar cuánto tardan en cancelar, mide el acierto de esta puntuación con su curva ROC', 'r', 'curva_roc'),
    ('estima cuánto tardan los clientes en cancelar, sin medir ninguna curva ROC', 'r', 'supervivencia'),
    ('sin medir ninguna curva ROC, estima cuánto tardan los clientes en cancelar', 'r', 'supervivencia'),
    ('calcula cuántos pacientes hacen falta en cada grupo para detectar una mejora de este tamaño', 'r', 'variante_potencia'),
    ('cuántos voluntarios se necesitan por grupo para detectar una diferencia de este tamaño', 'r', 'variante_potencia'),
    ('calcula cuántas personas hacen falta en cada grupo para ver un efecto de este tamaño con buena potencia', 'r', 'variante_potencia'),
    ('cuántos pacientes hay en cada grupo de tratamiento', 'trabajo', 'agrupar_resumir'),
    ('calcula cuántos pacientes hacen falta en cada grupo para detectar una mejora, sin agrupar por grupo', 'r', 'variante_potencia'),
    ('sin agrupar por grupo, calcula cuántos pacientes hacen falta en cada grupo para detectar una mejora', 'r', 'variante_potencia'),
    ('cuenta cuántos pacientes hay en cada grupo, sin calcular cuántos hacen falta para detectar una mejora', 'trabajo', 'agrupar_resumir'),
    ('sin calcular cuántos hacen falta para detectar una mejora, cuenta cuántos pacientes hay en cada grupo', 'trabajo', 'agrupar_resumir'),
    ('deja una sola copia de cada ficha repetida, sin rellenar los huecos', 'trabajo', 'quitar_duplicados'),
    ('sin rellenar los huecos, deja una sola copia de cada ficha repetida', 'trabajo', 'quitar_duplicados'),
    ('conserva una sola de cada fila repetida, sin rellenar los blancos', 'trabajo', 'quitar_duplicados'),
    ('sin rellenar los blancos, conserva una sola de cada fila repetida', 'trabajo', 'quitar_duplicados'),
    ('rellena los huecos de la columna de ciudad con el valor anterior', 'trabajo', 'rellenar_vacios'),
    ('rellena los huecos de la columna de ciudad, sin quitar duplicados', 'trabajo', 'rellenar_vacios'),
    ('sin quitar duplicados, rellena los huecos de la columna de ciudad', 'trabajo', 'rellenar_vacios'),
    ('deja una sola copia de cada ficha repetida, sin rellenar los vacíos', 'trabajo', 'quitar_duplicados'),
    ('sin rellenar los vacíos, deja una sola copia de cada ficha repetida', 'trabajo', 'quitar_duplicados'),
]


def test_frases_aterriza_por_oficio_31():
    assert len(FRASES_62) == 57
    for tarea, banco, pieza in FRASES_62:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('sube el valor de la columna de precio sumándole un euro a cada fila, sin usar la calculadora', 'modificar_valor', ('calculadora',)),
            ('sin usar la calculadora, sube el valor de la columna de precio sumándole un euro a cada fila', 'modificar_valor', ('calculadora',)),
            ('con la calculadora calcula el precio con el descuento de cada artículo, sin subir el valor de ninguna columna', 'calculadora', ('modificar',)),
            ('sin subir el valor de ninguna columna, con la calculadora calcula el precio con el descuento de cada artículo', 'calculadora', ('modificar',)),
            ('corrige solo la matrícula de este coche, sin comprobar los dígitos de los importes con Benford', 'modificar_unico_valor', ('benford', 'dígitos')),
            ('sin comprobar los dígitos de los importes con Benford, corrige solo la matrícula de este coche', 'modificar_unico_valor', ('benford', 'dígitos')),
            ('comprueba los primeros dígitos de los importes con Benford, sin corregir la matrícula de ningún coche', 'benford', ('corregir', 'matrícula')),
            ('sin corregir la matrícula de ningún coche, comprueba los primeros dígitos de los importes con Benford', 'benford', ('corregir', 'matrícula')),
            ('pega la tabla de pedidos a la de clientes por el código, sin unir ninguna columna', 'unir_tablas', ('columnas',)),
            ('sin unir ninguna columna, pega la tabla de pedidos a la de clientes por el código', 'unir_tablas', ('columnas',)),
            ('une el nombre y el apellido en una sola columna, sin pegar ninguna tabla', 'unir_columnas', ('tabla', 'pegar')),
            ('sin pegar ninguna tabla, une el nombre y el apellido en una sola columna', 'unir_columnas', ('tabla', 'pegar')),
            ('mide el acierto de esta puntuación con su curva ROC, sin estimar cuánto tardan en cancelar', 'curva_roc', ('suceso', 'cancelar')),
            ('sin estimar cuánto tardan en cancelar, mide el acierto de esta puntuación con su curva ROC', 'curva_roc', ('suceso', 'cancelar')),
            ('estima cuánto tardan los clientes en cancelar, sin medir ninguna curva ROC', 'supervivencia', ('roc', 'curva')),
            ('sin medir ninguna curva ROC, estima cuánto tardan los clientes en cancelar', 'supervivencia', ('roc', 'curva')),
            ('calcula cuántos pacientes hacen falta en cada grupo para detectar una mejora, sin agrupar por grupo', 'variante_potencia', ('agrupar', 'agrupación')),
            ('sin agrupar por grupo, calcula cuántos pacientes hacen falta en cada grupo para detectar una mejora', 'variante_potencia', ('agrupar', 'agrupación')),
            ('cuenta cuántos pacientes hay en cada grupo, sin calcular cuántos hacen falta para detectar una mejora', 'agrupar_resumir', ('muestra', 'potencia')),
            ('sin calcular cuántos hacen falta para detectar una mejora, cuenta cuántos pacientes hay en cada grupo', 'agrupar_resumir', ('muestra', 'potencia')),
            ('deja una sola copia de cada ficha repetida, sin rellenar los huecos', 'quitar_duplicados', ('rellenar', 'vacíos')),
            ('sin rellenar los huecos, deja una sola copia de cada ficha repetida', 'quitar_duplicados', ('rellenar', 'vacíos')),
            ('rellena los huecos de la columna de ciudad, sin quitar duplicados', 'rellenar_vacios', ('duplicados', 'repetidos')),
            ('sin quitar duplicados, rellena los huecos de la columna de ciudad', 'rellenar_vacios', ('duplicados', 'repetidos')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_63 = [
    ('calcula cuántos días hay entre la fecha de entrada y la de salida de cada vehículo', 'r', 'calcular_fechas'),
    ('cuántos días pasan entre la fecha de apertura y la de cierre de cada incidencia', 'r', 'calcular_fechas'),
    ('saca la diferencia en días entre la fecha de pedido y la fecha de entrega', 'r', 'calcular_fechas'),
    ('resta la fecha de ingreso a la fecha de egreso de cada paciente', 'r', 'calcular_fechas'),
    ('cuántos días transcurren entre el alta y la baja de cada socio', 'r', 'calcular_fechas'),
    ('estima cuánto tardan los socios en darse de baja contando a los que siguen activos', 'r', 'supervivencia'),
    ('cuánto tiempo pasa hasta que un cliente se da de baja y qué lo acelera', 'r', 'supervivencia'),
    ('qué productos caducan pronto y cuántos días quedan para cada uno', 'r', 'vencimientos_caducidades'),
    ('saca el año de la fecha de alta en una columna', 'trabajo', 'sacar_parte_fecha'),
    ('calcula cuántos días pasan entre la fecha de alta y la de baja, sin estimar el tiempo hasta que se dan de baja', 'r', 'calcular_fechas'),
    ('sin estimar el tiempo hasta que se dan de baja, calcula cuántos días pasan entre la fecha de alta y la de baja', 'r', 'calcular_fechas'),
    ('estima cuánto tardan los socios en darse de baja contando a los que siguen, sin calcular los días entre la fecha de alta y la de baja', 'r', 'supervivencia'),
    ('sin calcular los días entre la fecha de alta y la de baja, estima cuánto tardan los socios en darse de baja contando a los que siguen', 'r', 'supervivencia'),
    ('pasa a kilos los pesos que vienen en libras', 'trabajo', 'convertir_unidades'),
    ('convierte las distancias de millas a kilómetros', 'trabajo', 'convertir_unidades'),
    ('expresa en metros las longitudes que vienen en yardas', 'trabajo', 'convertir_unidades'),
    ('las cantidades vienen en galones y las necesito en litros', 'trabajo', 'convertir_unidades'),
    ('pasa los barriles a litros en toda la lista', 'trabajo', 'convertir_unidades'),
    ('pasa a minutos las duraciones que vienen en horas', 'trabajo', 'convertir_unidades'),
    ('pasa a litros las cantidades del depósito', 'trabajo', 'convertir_unidades'),
    ('convierte la columna de galones a litros', 'trabajo', 'convertir_unidades'),
    ('convierte a mayúsculas las siglas de cada departamento', 'trabajo', 'mayusculas'),
    ('los importes llegan escritos como texto y necesito tratarlos como cantidades numéricas', 'trabajo', 'cambiar_tipo'),
    ('calcula los litros por kilómetro de cada ruta', 'trabajo', 'calculadora'),
    ('con la calculadora pasa los galones a litros', 'trabajo', 'calculadora'),
    ('pasa a litros las cantidades que vienen en galones, sin usar la calculadora', 'trabajo', 'convertir_unidades'),
    ('sin usar la calculadora, pasa a litros las cantidades que vienen en galones', 'trabajo', 'convertir_unidades'),
    ('con la calculadora calcula el precio con el descuento de cada artículo, sin convertir ninguna unidad de galones a litros', 'trabajo', 'calculadora'),
    ('sin convertir ninguna unidad de galones a litros, con la calculadora calcula el precio con el descuento de cada artículo', 'trabajo', 'calculadora'),
    ('cuántas facturas hay que revisar en la muestra de auditoría para detectar errores de cobro', 'r', 'muestra_auditoria'),
    ('cuántos expedientes tengo que examinar para auditar los pagos y concluir si hay errores', 'r', 'muestra_auditoria'),
    ('para la auditoría, cuántas nóminas debo mostrar al auditor', 'r', 'muestra_auditoria'),
    ('calcula cuántas facturas revisar en la muestra de auditoría', 'r', 'muestra_auditoria'),
    ('enséñame las filas con errores y el motivo de cada una', 'trabajo', 'ver_filas_con_errores'),
    ('quiero ver aparte las filas malas y por qué fallan, sin borrarlas', 'trabajo', 'ver_filas_con_errores'),
    ('cuántos pacientes hacen falta en cada grupo para detectar una mejora de este tamaño', 'r', 'variante_potencia'),
    ('quédate solo con las diez primeras filas nada más', 'trabajo', 'tomar_muestra'),
    ('cuántas nóminas hay que revisar en la muestra de auditoría para detectar errores, sin ver las filas con errores', 'r', 'muestra_auditoria'),
    ('sin ver las filas con errores, cuántas nóminas hay que revisar en la muestra de auditoría para detectar errores de pago', 'r', 'muestra_auditoria'),
    ('enséñame las filas con errores, sin calcular ninguna muestra de auditoría', 'trabajo', 'ver_filas_con_errores'),
    ('sin calcular ninguna muestra de auditoría, enséñame las filas con errores y el motivo de cada una', 'trabajo', 'ver_filas_con_errores'),
]


def test_frases_aterriza_por_oficio_32():
    assert len(FRASES_63) == 41
    for tarea, banco, pieza in FRASES_63:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('calcula cuántos días pasan entre la fecha de alta y la de baja, sin estimar el tiempo hasta que se dan de baja', 'calcular_fechas', ('suceso', 'estimar')),
            ('sin estimar el tiempo hasta que se dan de baja, calcula cuántos días pasan entre la fecha de alta y la de baja', 'calcular_fechas', ('suceso', 'estimar')),
            ('estima cuánto tardan los socios en darse de baja contando a los que siguen, sin calcular los días entre la fecha de alta y la de baja', 'supervivencia', ('fechas', 'calcular con')),
            ('sin calcular los días entre la fecha de alta y la de baja, estima cuánto tardan los socios en darse de baja contando a los que siguen', 'supervivencia', ('fechas', 'calcular con')),
            ('pasa a litros las cantidades que vienen en galones, sin usar la calculadora', 'convertir_unidades', ('calculadora',)),
            ('sin usar la calculadora, pasa a litros las cantidades que vienen en galones', 'convertir_unidades', ('calculadora',)),
            ('con la calculadora calcula el precio con el descuento de cada artículo, sin convertir ninguna unidad de galones a litros', 'calculadora', ('unidades', 'convertir')),
            ('sin convertir ninguna unidad de galones a litros, con la calculadora calcula el precio con el descuento de cada artículo', 'calculadora', ('unidades', 'convertir')),
            ('cuántas nóminas hay que revisar en la muestra de auditoría para detectar errores, sin ver las filas con errores', 'muestra_auditoria', ('filas con errores', 'ver filas')),
            ('sin ver las filas con errores, cuántas nóminas hay que revisar en la muestra de auditoría para detectar errores de pago', 'muestra_auditoria', ('filas con errores', 'ver filas')),
            ('enséñame las filas con errores, sin calcular ninguna muestra de auditoría', 'ver_filas_con_errores', ('auditoría', 'muestra')),
            ('sin calcular ninguna muestra de auditoría, enséñame las filas con errores y el motivo de cada una', 'ver_filas_con_errores', ('auditoría', 'muestra')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_64 = [
    ('elimina las filas en blanco de la hoja de pedidos', 'trabajo', 'quitar_filas_vacias'),
    ('borra los renglones vacíos del listado de socios', 'trabajo', 'quitar_filas_vacias'),
    ('retira las líneas en blanco del registro de llamadas', 'trabajo', 'quitar_filas_vacias'),
    ('suprime las filas sin nada escrito de la tabla', 'trabajo', 'quitar_filas_vacias'),
    ('descarta las fichas a las que les falta un dato obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('rellena los huecos de la columna de ciudad con un guion', 'trabajo', 'rellenar_vacios'),
    ('deja una sola copia de cada cliente repetido', 'trabajo', 'quitar_duplicados'),
    ('suprime los renglones en blanco, sin rellenar ningún hueco', 'trabajo', 'quitar_filas_vacias'),
    ('sin rellenar ningún hueco, suprime los renglones en blanco', 'trabajo', 'quitar_filas_vacias'),
    ('rellena los huecos de la columna de ciudad, sin suprimir ningún renglón en blanco', 'trabajo', 'rellenar_vacios'),
    ('sin suprimir ningún renglón en blanco, rellena los huecos de la columna de ciudad', 'trabajo', 'rellenar_vacios'),
    ('en las celdas sin ciudad pon «sin ciudad»', 'trabajo', 'rellenar_vacios'),
    ('pon «desconocido» en las casillas sin provincia', 'trabajo', 'rellenar_vacios'),
    ('en las celdas vacías escribe cero', 'trabajo', 'rellenar_vacios'),
    ('anota «sin teléfono» en las celdas sin teléfono', 'trabajo', 'rellenar_vacios'),
    ('escribe un informe con las cifras de ventas del mes', 'r', 'texto_huecos'),
    ('corrige solo la matrícula de este coche', 'trabajo', 'modificar_unico_valor'),
    ('escribe «sin provincia» en las celdas sin provincia, sin redactar ningún informe', 'trabajo', 'rellenar_vacios'),
    ('sin redactar ningún informe, escribe «sin provincia» en las celdas sin provincia', 'trabajo', 'rellenar_vacios'),
    ('redacta un informe con las cifras del trimestre, sin escribir en ninguna celda vacía', 'r', 'texto_huecos'),
    ('sin escribir en ninguna celda vacía, redacta un informe con las cifras del trimestre', 'r', 'texto_huecos'),
    ('predice qué clientes se irán con un bosque aleatorio', 'r', 'variante_random_forest'),
    ('estima el gasto de cada cliente con un bosque aleatorio de muchos árboles', 'r', 'variante_random_forest'),
    ('clasifica los impagos con un random forest', 'r', 'variante_random_forest'),
    ('agrupa el gasto de cada cliente por sucursal', 'trabajo', 'agrupar_resumir'),
    ('predice el gasto de cada cliente con una regresión', 'r', 'regresion'),
    ('predice el gasto de cada cliente con un bosque aleatorio, sin agrupar por cliente', 'r', 'variante_random_forest'),
    ('sin agrupar por cliente, predice el gasto de cada cliente con un bosque aleatorio', 'r', 'variante_random_forest'),
    ('agrupa el gasto de cada cliente por sucursal, sin predecir con ningún bosque aleatorio', 'trabajo', 'agrupar_resumir'),
    ('sin predecir con ningún bosque aleatorio, agrupa el gasto de cada cliente por sucursal', 'trabajo', 'agrupar_resumir'),
    ('compara el gasto medio entre clientes con tarjeta y clientes sin tarjeta', 'r', 'comparar_grupos'),
    ('compara la media de edad entre hombres y mujeres', 'r', 'comparar_grupos'),
    ('compara el tiempo medio de espera entre las dos sucursales', 'r', 'comparar_grupos'),
    ('compara el ingreso medio entre socios con cuota y socios sin cuota', 'r', 'comparar_grupos'),
    ('resume el gasto medio de los clientes', 'r', 'descriptivos'),
    ('compara el gasto medio entre clientes con tarjeta y clientes sin tarjeta, sin resumir una sola columna', 'r', 'comparar_grupos'),
    ('sin resumir ninguna columna, compara el gasto medio entre clientes con tarjeta y clientes sin tarjeta', 'r', 'comparar_grupos'),
    ('resume el gasto medio de los clientes, sin comparar ningún grupo', 'r', 'descriptivos'),
    ('sin comparar ningún grupo, resume el gasto medio de los clientes', 'r', 'descriptivos'),
    ('compara si el tensiómetro nuevo concuerda con el de referencia midiendo a las mismas personas', 'r', 'variante_bland_altman'),
    ('mide si la báscula nueva concuerda con la antigua pesando los mismos paquetes', 'r', 'variante_bland_altman'),
    ('comprueba si el termómetro nuevo concuerda con el de referencia midiendo a los mismos pacientes', 'r', 'variante_bland_altman'),
    ('compara la media de peso contra el valor de referencia de la ficha técnica', 'r', 'variante_una_muestra'),
    ('mide si el tensiómetro nuevo concuerda con el de referencia midiendo a las mismas personas, sin comparar contra ningún valor de referencia', 'r', 'variante_bland_altman'),
    ('sin comparar contra ningún valor de referencia, mide si el tensiómetro nuevo concuerda con el de referencia midiendo a las mismas personas', 'r', 'variante_bland_altman'),
    ('compara la media de peso contra el valor de referencia, sin medir si concuerdan dos aparatos', 'r', 'variante_una_muestra'),
    ('sin medir si concuerdan dos aparatos, compara la media de peso contra el valor de referencia', 'r', 'variante_una_muestra'),
    ('cuál es la nota más pequeña de cada clase', 'trabajo', 'agrupar_resumir'),
    ('cuál es la nota mínima de cada clase', 'trabajo', 'agrupar_resumir'),
    ('cuál es la nota más alta de cada clase', 'trabajo', 'agrupar_resumir'),
    ('dime el importe más grande de cada sucursal', 'trabajo', 'agrupar_resumir'),
    ('cuál es la edad más pequeña de cada equipo', 'trabajo', 'agrupar_resumir'),
    ('cuántos alumnos hay de cada clase', 'trabajo', 'agrupar_resumir'),
    ('qué porcentaje de alumnos hay en cada clase', 'r', 'frecuencias'),
    ('cuál es la nota media de cada clase', 'r', 'agrupar_resumir'),
    ('cuál es la nota más pequeña de cada clase, sin contar valores', 'trabajo', 'agrupar_resumir'),
    ('sin contar valores, cuál es la nota más pequeña de cada clase', 'trabajo', 'agrupar_resumir'),
    ('cuenta cuántos alumnos hay en cada clase, sin buscar la nota más pequeña', 'trabajo', 'agrupar_resumir'),
    ('sin buscar la nota más pequeña de cada clase, cuenta cuántos alumnos hay en cada clase', 'trabajo', 'agrupar_resumir'),
]


def test_frases_aterriza_por_oficio_33():
    assert len(FRASES_64) == 59
    for tarea, banco, pieza in FRASES_64:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('suprime los renglones en blanco, sin rellenar ningún hueco', 'quitar_filas_vacias', ('rellenar', 'hueco')),
            ('sin rellenar ningún hueco, suprime los renglones en blanco', 'quitar_filas_vacias', ('rellenar', 'hueco')),
            ('rellena los huecos de la columna de ciudad, sin suprimir ningún renglón en blanco', 'rellenar_vacios', ('suprimir', 'renglón', 'blanco')),
            ('sin suprimir ningún renglón en blanco, rellena los huecos de la columna de ciudad', 'rellenar_vacios', ('suprimir', 'renglón', 'blanco')),
            ('escribe «sin provincia» en las celdas sin provincia, sin redactar ningún informe', 'rellenar_vacios', ('informe', 'redactar')),
            ('sin redactar ningún informe, escribe «sin provincia» en las celdas sin provincia', 'rellenar_vacios', ('informe', 'redactar')),
            ('redacta un informe con las cifras del trimestre, sin escribir en ninguna celda vacía', 'texto_huecos', ('celda', 'vacía')),
            ('sin escribir en ninguna celda vacía, redacta un informe con las cifras del trimestre', 'texto_huecos', ('celda', 'vacía')),
            ('predice el gasto de cada cliente con un bosque aleatorio, sin agrupar por cliente', 'variante_random_forest', ('agrupar', 'agrupación')),
            ('sin agrupar por cliente, predice el gasto de cada cliente con un bosque aleatorio', 'variante_random_forest', ('agrupar', 'agrupación')),
            ('agrupa el gasto de cada cliente por sucursal, sin predecir con ningún bosque aleatorio', 'agrupar_resumir', ('bosque', 'predecir')),
            ('sin predecir con ningún bosque aleatorio, agrupa el gasto de cada cliente por sucursal', 'agrupar_resumir', ('bosque', 'predecir')),
            ('compara el gasto medio entre clientes con tarjeta y clientes sin tarjeta, sin resumir una sola columna', 'comparar_grupos', ('resumir', 'columna')),
            ('sin resumir ninguna columna, compara el gasto medio entre clientes con tarjeta y clientes sin tarjeta', 'comparar_grupos', ('resumir', 'columna')),
            ('resume el gasto medio de los clientes, sin comparar ningún grupo', 'descriptivos', ('comparar', 'grupos')),
            ('sin comparar ningún grupo, resume el gasto medio de los clientes', 'descriptivos', ('comparar', 'grupos')),
            ('mide si el tensiómetro nuevo concuerda con el de referencia midiendo a las mismas personas, sin comparar contra ningún valor de referencia', 'variante_bland_altman', ('valor', 'referencia')),
            ('sin comparar contra ningún valor de referencia, mide si el tensiómetro nuevo concuerda con el de referencia midiendo a las mismas personas', 'variante_bland_altman', ('valor', 'referencia')),
            ('compara la media de peso contra el valor de referencia, sin medir si concuerdan dos aparatos', 'variante_una_muestra', ('concuerdan', 'aparatos', 'métodos')),
            ('sin medir si concuerdan dos aparatos, compara la media de peso contra el valor de referencia', 'variante_una_muestra', ('concuerdan', 'aparatos', 'métodos')),
            ('cuál es la nota más pequeña de cada clase, sin contar valores', 'agrupar_resumir', ('contar', 'valores')),
            ('sin contar valores, cuál es la nota más pequeña de cada clase', 'agrupar_resumir', ('contar', 'valores')),
            ('cuenta cuántos alumnos hay en cada clase, sin buscar la nota más pequeña', 'agrupar_resumir', ('pequeña', 'nota')),
            ('sin buscar la nota más pequeña de cada clase, cuenta cuántos alumnos hay en cada clase', 'agrupar_resumir', ('pequeña', 'nota')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_65 = [
    ('cada cliente sale repetido en el listado; deja una sola ficha por cliente', 'trabajo', 'quitar_duplicados'),
    ('los socios están duplicados; conserva un único registro por socio', 'trabajo', 'quitar_duplicados'),
    ('hay productos repetidos; quédate con una única fila por producto', 'trabajo', 'quitar_duplicados'),
    ('agrupa las ventas de cada socio por sucursal', 'trabajo', 'agrupar_resumir'),
    ('cuenta las palabras repetidas de los comentarios', 'r', 'palabras_repetidas'),
    ('conserva una única ficha por socio repetido, sin agrupar por sucursal', 'trabajo', 'quitar_duplicados'),
    ('sin agrupar por sucursal, conserva una única ficha por socio repetido', 'trabajo', 'quitar_duplicados'),
    ('agrupa las ventas por sucursal, sin conservar una única ficha por socio repetido', 'trabajo', 'agrupar_resumir'),
    ('sin conservar una única ficha por socio repetido, agrupa las ventas por sucursal', 'trabajo', 'agrupar_resumir'),
    ('elimina los registros que entraron con fallo al cargar el archivo', 'trabajo', 'quitar_filas_con_errores'),
    ('descarta las filas que llegaron con error en la importación', 'trabajo', 'quitar_filas_con_errores'),
    ('quita los pedidos con defecto en la carga del fichero', 'trabajo', 'quitar_filas_con_errores'),
    ('quédate solo con los pedidos de hoy', 'trabajo', 'filtrar'),
    ('enséñame los registros que entraron con fallo en la carga', 'trabajo', 'ver_filas_con_errores'),
    ('descarta los registros que entraron con fallo en la carga, sin filtrar por fecha', 'trabajo', 'quitar_filas_con_errores'),
    ('sin filtrar por fecha, descarta los registros que entraron con fallo en la carga', 'trabajo', 'quitar_filas_con_errores'),
    ('filtra los pedidos de hoy, sin descartar los registros que entraron con fallo', 'trabajo', 'filtrar'),
    ('sin descartar los registros que entraron con fallo, filtra los pedidos de hoy', 'trabajo', 'filtrar'),
    ('hay clientes escritos de forma casi igual; dime cuáles podrían ser la misma persona', 'r', 'buscar_parecidos'),
    ('varios proveedores están escritos casi idénticos; cuáles podrían ser el mismo', 'r', 'buscar_parecidos'),
    ('los nombres de las empresas se escriben de forma muy parecida; dime cuáles podrían ser la misma empresa', 'r', 'buscar_parecidos'),
    ('elimina los clientes repetidos exactos y deja uno por cliente', 'trabajo', 'quitar_duplicados'),
    ('busca el teléfono de cada cliente en la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('dime qué proveedores escritos casi idénticos podrían ser el mismo, sin quitar ningún repetido', 'r', 'buscar_parecidos'),
    ('sin quitar ningún repetido, dime qué proveedores escritos casi idénticos podrían ser el mismo', 'r', 'buscar_parecidos'),
    ('quita los repetidos exactos, sin buscar proveedores casi idénticos que podrían ser el mismo', 'trabajo', 'quitar_duplicados'),
    ('sin buscar proveedores casi idénticos que podrían ser el mismo, quita los repetidos exactos', 'trabajo', 'quitar_duplicados'),
    ('combina los resultados de varios estudios en una estimación conjunta', 'r', 'meta_analisis'),
    ('junta los resultados de distintos ensayos en una sola estimación', 'r', 'meta_analisis'),
    ('reúne el efecto medido en varios ensayos clínicos en una estimación global', 'r', 'meta_analisis'),
    ('prever las ventas de los próximos meses siguiendo la tendencia', 'r', 'serie_temporal'),
    ('apila las tablas de ventas de cada mes una debajo de otra', 'trabajo', 'apilar'),
    ('reúne los resultados de varios ensayos en una estimación conjunta, sin prever ninguna serie en el tiempo', 'r', 'meta_analisis'),
    ('sin prever ninguna serie en el tiempo, reúne los resultados de varios ensayos en una estimación conjunta', 'r', 'meta_analisis'),
    ('prever las ventas de los próximos meses, sin reunir resultados de ensayos en una estimación conjunta', 'r', 'serie_temporal'),
    ('sin reunir resultados de ensayos en una estimación conjunta, prever las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('predice si un cliente se irá siguiendo reglas de sí o no ramificadas', 'r', 'arbol_decision'),
    ('anticipa qué clientes impagarán con reglas ramificadas de sí o no', 'r', 'arbol_decision'),
    ('clasifica a los clientes que abandonarán mediante reglas de sí o no que se ramifican', 'r', 'arbol_decision'),
    ('estima cuánto tiempo pasará hasta que un cliente abandone', 'r', 'supervivencia'),
    ('predice si un cliente abandonará con un bosque aleatorio', 'r', 'variante_random_forest'),
    ('anticipa si un cliente abandonará siguiendo reglas de sí o no ramificadas, sin estimar el tiempo hasta que se vaya', 'r', 'arbol_decision'),
    ('sin estimar el tiempo hasta que se vaya, anticipa si un cliente abandonará siguiendo reglas de sí o no ramificadas', 'r', 'arbol_decision'),
    ('estima el tiempo hasta que un cliente abandone, sin seguir reglas de sí o no ramificadas', 'r', 'supervivencia'),
    ('sin seguir reglas de sí o no ramificadas, estima el tiempo hasta que un cliente abandone', 'r', 'supervivencia'),
    ('de cada cliente, cuál fue su última compra', 'trabajo', 'agrupar_resumir'),
    ('para cada sucursal, cuál fue la fecha de su última venta', 'trabajo', 'agrupar_resumir'),
    ('dime la última visita de cada socio', 'trabajo', 'agrupar_resumir'),
    ('cuál es el primer pedido de cada cliente', 'trabajo', 'agrupar_resumir'),
    ('quédate con la última fila de cada cliente y descarta las anteriores', 'trabajo', 'ultima_fila_grupo'),
    ('conserva la ficha más reciente de cada socio y borra las viejas', 'trabajo', 'ultima_fila_grupo'),
    ('de cada socio, cuál fue su última visita, sin quedarte con la última fila de cada grupo', 'trabajo', 'agrupar_resumir'),
    ('sin quedarte con la última fila de cada grupo, de cada socio, cuál fue su última visita', 'trabajo', 'agrupar_resumir'),
    ('quédate con la última fila de cada socio, sin resumir su última visita por socio', 'trabajo', 'ultima_fila_grupo'),
    ('sin resumir la última visita de cada socio, quédate con la última fila de cada socio', 'trabajo', 'ultima_fila_grupo'),
]


def test_frases_aterriza_por_oficio_34():
    assert len(FRASES_65) == 55
    for tarea, banco, pieza in FRASES_65:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('conserva una única ficha por socio repetido, sin agrupar por sucursal', 'quitar_duplicados', ('agrupar', 'agrupación')),
            ('sin agrupar por sucursal, conserva una única ficha por socio repetido', 'quitar_duplicados', ('agrupar', 'agrupación')),
            ('agrupa las ventas por sucursal, sin conservar una única ficha por socio repetido', 'agrupar_resumir', ('única', 'ficha', 'repetido')),
            ('sin conservar una única ficha por socio repetido, agrupa las ventas por sucursal', 'agrupar_resumir', ('única', 'ficha', 'repetido')),
            ('descarta los registros que entraron con fallo en la carga, sin filtrar por fecha', 'quitar_filas_con_errores', ('filtrar', 'fecha')),
            ('sin filtrar por fecha, descarta los registros que entraron con fallo en la carga', 'quitar_filas_con_errores', ('filtrar', 'fecha')),
            ('filtra los pedidos de hoy, sin descartar los registros que entraron con fallo', 'filtrar', ('descartar', 'fallo', 'errores')),
            ('sin descartar los registros que entraron con fallo, filtra los pedidos de hoy', 'filtrar', ('descartar', 'fallo', 'errores')),
            ('dime qué proveedores escritos casi idénticos podrían ser el mismo, sin quitar ningún repetido', 'buscar_parecidos', ('quitar', 'repetido')),
            ('sin quitar ningún repetido, dime qué proveedores escritos casi idénticos podrían ser el mismo', 'buscar_parecidos', ('quitar', 'repetido')),
            ('quita los repetidos exactos, sin buscar proveedores casi idénticos que podrían ser el mismo', 'quitar_duplicados', ('parecidos', 'buscar', 'idénticos')),
            ('sin buscar proveedores casi idénticos que podrían ser el mismo, quita los repetidos exactos', 'quitar_duplicados', ('parecidos', 'buscar', 'idénticos')),
            ('reúne los resultados de varios ensayos en una estimación conjunta, sin prever ninguna serie en el tiempo', 'meta_analisis', ('prever', 'serie', 'tiempo')),
            ('sin prever ninguna serie en el tiempo, reúne los resultados de varios ensayos en una estimación conjunta', 'meta_analisis', ('prever', 'serie', 'tiempo')),
            ('prever las ventas de los próximos meses, sin reunir resultados de ensayos en una estimación conjunta', 'serie_temporal', ('reunir', 'ensayos', 'estimación', 'conjunta')),
            ('sin reunir resultados de ensayos en una estimación conjunta, prever las ventas de los próximos meses', 'serie_temporal', ('reunir', 'ensayos', 'estimación', 'conjunta')),
            ('anticipa si un cliente abandonará siguiendo reglas de sí o no ramificadas, sin estimar el tiempo hasta que se vaya', 'arbol_decision', ('estimar', 'tiempo')),
            ('sin estimar el tiempo hasta que se vaya, anticipa si un cliente abandonará siguiendo reglas de sí o no ramificadas', 'arbol_decision', ('estimar', 'tiempo')),
            ('estima el tiempo hasta que un cliente abandone, sin seguir reglas de sí o no ramificadas', 'supervivencia', ('reglas', 'ramificadas', 'árbol')),
            ('sin seguir reglas de sí o no ramificadas, estima el tiempo hasta que un cliente abandone', 'supervivencia', ('reglas', 'ramificadas', 'árbol')),
            ('de cada socio, cuál fue su última visita, sin quedarte con la última fila de cada grupo', 'agrupar_resumir', ('fila', 'quedarte')),
            ('sin quedarte con la última fila de cada grupo, de cada socio, cuál fue su última visita', 'agrupar_resumir', ('fila', 'quedarte')),
            ('quédate con la última fila de cada socio, sin resumir su última visita por socio', 'ultima_fila_grupo', ('visita', 'resumir')),
            ('sin resumir la última visita de cada socio, quédate con la última fila de cada socio', 'ultima_fila_grupo', ('visita', 'resumir')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_66 = [
    ('elimina los socios a los que les falta el correo', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta los alumnos a los que les falta la fecha de nacimiento', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('quita las fichas a las que les falta el importe', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('rellena el teléfono que falta con un guion', 'trabajo', 'rellenar_vacios'),
    ('comprueba que a ningún cliente le falte el correo', 'trabajo', 'comprobar_datos'),
    ('elimina la columna del fax', 'trabajo', 'eliminar_columna'),
    ('retira los contactos a los que les falta el teléfono, sin rellenar ningún hueco', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin rellenar ningún hueco, retira los contactos a los que les falta el teléfono', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('rellena el teléfono que falta, sin retirar ningún contacto', 'trabajo', 'rellenar_vacios'),
    ('sin retirar ningún contacto, rellena el teléfono que falta', 'trabajo', 'rellenar_vacios'),
    ('baja un cinco por ciento el valor de la columna de tasas en cada registro', 'trabajo', 'modificar_valor'),
    ('aumenta el importe de la columna de sueldos sumándole cincuenta euros a todas las filas', 'trabajo', 'modificar_valor'),
    ('reduce un diez por ciento el precio de la columna de tarifas', 'trabajo', 'modificar_valor'),
    ('añade una columna nueva con un valor fijo para todas las filas', 'trabajo', 'columna_valor_fijo'),
    ('mide si cuando sube el precio bajan las ventas', 'r', 'correlacion'),
    ('con la calculadora, sube un dos por ciento el valor de la columna de precios', 'trabajo', 'calculadora'),
    ('sube un dos por ciento el valor de la columna de precios, sin añadir ninguna columna nueva', 'trabajo', 'modificar_valor'),
    ('sin añadir ninguna columna nueva, sube un dos por ciento el valor de la columna de precios', 'trabajo', 'modificar_valor'),
    ('añade una columna nueva con un valor fijo, sin subir el valor de la columna de precios', 'trabajo', 'columna_valor_fijo'),
    ('sin subir el valor de la columna de precios, añade una columna nueva con un valor fijo', 'trabajo', 'columna_valor_fijo'),
    ('conserva las columnas de código y saldo y ponles nombres cortos', 'trabajo', 'seleccionar_renombrar'),
    ('elige las columnas de nombre y ciudad y dales nombres más claros', 'trabajo', 'seleccionar_renombrar'),
    ('quédate con las columnas de fecha e importe y cámbiales los nombres', 'trabajo', 'seleccionar_renombrar'),
    ('quédate solo con los pedidos de hoy', 'trabajo', 'filtrar'),
    ('cambia el nombre de la columna de saldo por uno más claro', 'trabajo', 'seleccionar_renombrar'),
    ('elimina las columnas de fax y télex', 'trabajo', 'eliminar_columna'),
    ('quédate con las columnas de código y saldo y ponles nombres claros, sin filtrar ninguna fila', 'trabajo', 'seleccionar_renombrar'),
    ('sin filtrar ninguna fila, quédate con las columnas de código y saldo y ponles nombres claros', 'trabajo', 'seleccionar_renombrar'),
    ('filtra las filas de hoy, sin quedarte con columnas ni ponerles nombres nuevos', 'trabajo', 'filtrar'),
    ('sin quedarte con columnas ni ponerles nombres nuevos, filtra las filas de hoy', 'trabajo', 'filtrar'),
    ('con los pedidos del mes próximo, calcula qué producimos nosotros y qué adquirimos fuera', 'r', 'necesidades_fabricar_comprar'),
    ('para atender los encargos de la semana que viene, qué fabricamos y qué compramos fuera', 'r', 'necesidades_fabricar_comprar'),
    ('calcula qué elaboramos en casa y qué compramos fuera para la demanda del próximo mes', 'r', 'necesidades_fabricar_comprar'),
    ('prever la demanda de los próximos meses siguiendo la tendencia', 'r', 'serie_temporal'),
    ('cuánto cuesta fabricar cada plato sumando sus ingredientes', 'r', 'coste_receta_producto'),
    ('calcula qué fabricamos y qué compramos fuera para los encargos, sin prever la demanda', 'r', 'necesidades_fabricar_comprar'),
    ('sin prever la demanda, calcula qué fabricamos y qué compramos fuera para los encargos', 'r', 'necesidades_fabricar_comprar'),
    ('prever la demanda del mes próximo, sin calcular qué fabricamos ni qué compramos', 'r', 'serie_temporal'),
    ('sin calcular qué fabricamos ni qué compramos, prever la demanda del mes próximo', 'r', 'serie_temporal'),
    ('elige la tabla que va a entrar en la mesa de cálculo', 'r', 'elegir_tabla'),
    ('escoge la tabla que entra en la mesa de cálculo', 'r', 'elegir_tabla'),
    ('selecciona qué tabla vas a usar en el banco R', 'r', 'elegir_tabla'),
    ('selecciona las filas de los pedidos de hoy', 'trabajo', 'filtrar'),
    ('elige la tabla de clientes para unirla con la de pedidos', 'trabajo', 'unir_tablas'),
    ('selecciona la tabla que entra en la mesa de cálculo, sin filtrar ninguna fila', 'r', 'elegir_tabla'),
    ('sin filtrar ninguna fila, selecciona la tabla que entra en la mesa de cálculo', 'r', 'elegir_tabla'),
    ('filtra las filas de hoy, sin seleccionar la tabla de la mesa de cálculo', 'trabajo', 'filtrar'),
    ('sin seleccionar la tabla de la mesa de cálculo, filtra las filas de hoy', 'trabajo', 'filtrar'),
    ('mide la red de relaciones entre los autores que publican juntos', 'r', 'red_relaciones'),
    ('estudia la red que tejen las empresas que colaboran entre sí', 'r', 'red_relaciones'),
    ('qué red forman los socios que trabajan juntos en los proyectos', 'r', 'red_relaciones'),
    ('combina los resultados de varios estudios en una estimación conjunta', 'r', 'meta_analisis'),
    ('mide la relación entre el precio y las ventas', 'r', 'correlacion'),
    ('estudia la red que forman los investigadores que firman juntos, sin combinar resultados de estudios', 'r', 'red_relaciones'),
    ('sin combinar resultados de estudios, estudia la red que forman los investigadores que firman juntos', 'r', 'red_relaciones'),
    ('combina los resultados de varios estudios en una estimación conjunta, sin estudiar la red de investigadores que firman juntos', 'r', 'meta_analisis'),
    ('sin estudiar la red de investigadores que firman juntos, combina los resultados de varios estudios en una estimación conjunta', 'r', 'meta_analisis'),
]


def test_frases_aterriza_por_oficio_35():
    assert len(FRASES_66) == 57
    for tarea, banco, pieza in FRASES_66:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, la
    # explicacion, la familia ni las preguntas
    # guiadas que encajan con el destino, en
    # ambos ordenes, en cada par de la
    # Lista.
    for tarea, pieza, negado in (
            ('retira los contactos a los que les falta el teléfono, sin rellenar ningún hueco', 'quitar_filas_con_celdas_vacias', ('rellenar', 'hueco')),
            ('sin rellenar ningún hueco, retira los contactos a los que les falta el teléfono', 'quitar_filas_con_celdas_vacias', ('rellenar', 'hueco')),
            ('rellena el teléfono que falta, sin retirar ningún contacto', 'rellenar_vacios', ('retirar', 'contacto', 'incompletas')),
            ('sin retirar ningún contacto, rellena el teléfono que falta', 'rellenar_vacios', ('retirar', 'contacto', 'incompletas')),
            ('sube un dos por ciento el valor de la columna de precios, sin añadir ninguna columna nueva', 'modificar_valor', ('añadir', 'nueva', 'fijo')),
            ('sin añadir ninguna columna nueva, sube un dos por ciento el valor de la columna de precios', 'modificar_valor', ('añadir', 'nueva', 'fijo')),
            ('añade una columna nueva con un valor fijo, sin subir el valor de la columna de precios', 'columna_valor_fijo', ('subir', 'precios', 'modificar')),
            ('sin subir el valor de la columna de precios, añade una columna nueva con un valor fijo', 'columna_valor_fijo', ('subir', 'precios', 'modificar')),
            ('quédate con las columnas de código y saldo y ponles nombres claros, sin filtrar ninguna fila', 'seleccionar_renombrar', ('filtrar', 'fila')),
            ('sin filtrar ninguna fila, quédate con las columnas de código y saldo y ponles nombres claros', 'seleccionar_renombrar', ('filtrar', 'fila')),
            ('filtra las filas de hoy, sin quedarte con columnas ni ponerles nombres nuevos', 'filtrar', ('columnas', 'nombres', 'renombrar')),
            ('sin quedarte con columnas ni ponerles nombres nuevos, filtra las filas de hoy', 'filtrar', ('columnas', 'nombres', 'renombrar')),
            ('calcula qué fabricamos y qué compramos fuera para los encargos, sin prever la demanda', 'necesidades_fabricar_comprar', ('prever', 'demanda', 'serie')),
            ('sin prever la demanda, calcula qué fabricamos y qué compramos fuera para los encargos', 'necesidades_fabricar_comprar', ('prever', 'demanda', 'serie')),
            ('prever la demanda del mes próximo, sin calcular qué fabricamos ni qué compramos', 'serie_temporal', ('fabricamos', 'compramos', 'necesidades')),
            ('sin calcular qué fabricamos ni qué compramos, prever la demanda del mes próximo', 'serie_temporal', ('fabricamos', 'compramos', 'necesidades')),
            ('selecciona la tabla que entra en la mesa de cálculo, sin filtrar ninguna fila', 'elegir_tabla', ('filtrar', 'fila')),
            ('sin filtrar ninguna fila, selecciona la tabla que entra en la mesa de cálculo', 'elegir_tabla', ('filtrar', 'fila')),
            ('filtra las filas de hoy, sin seleccionar la tabla de la mesa de cálculo', 'filtrar', ('seleccionar', 'tabla', 'mesa')),
            ('sin seleccionar la tabla de la mesa de cálculo, filtra las filas de hoy', 'filtrar', ('seleccionar', 'tabla', 'mesa')),
            ('estudia la red que forman los investigadores que firman juntos, sin combinar resultados de estudios', 'red_relaciones', ('combinar', 'resultados', 'estudios')),
            ('sin combinar resultados de estudios, estudia la red que forman los investigadores que firman juntos', 'red_relaciones', ('combinar', 'resultados', 'estudios')),
            ('combina los resultados de varios estudios en una estimación conjunta, sin estudiar la red de investigadores que firman juntos', 'meta_analisis', ('red', 'investigadores', 'firman')),
            ('sin estudiar la red de investigadores que firman juntos, combina los resultados de varios estudios en una estimación conjunta', 'meta_analisis', ('red', 'investigadores', 'firman')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for pregunta in PREGUNTAS_GUIADAS:
            if any(d["pieza_id"] == destino["pieza_id"]
                   and d["banco"] == destino["banco"]
                   for d in pregunta["destinos"]):
                texto += " " + pregunta["pregunta"]
                texto += " " + pregunta["detalle"]
                texto += " " + pregunta["familia"]
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_67 = [
    ('quita los socios a los que no figura el correo', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta las fichas donde no aparece el importe', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('elimina los clientes a los que no se les conoce la dirección', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('rellena la fecha de nacimiento donde no consta con un guion', 'trabajo', 'rellenar_vacios'),
    ('elimina los registros marcados como erróneos en la importación', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina la columna del fax', 'trabajo', 'eliminar_columna'),
    ('elimina los registros a los que no consta la fecha, sin rellenar ningún hueco', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin rellenar ningún hueco, elimina los registros a los que no consta la fecha', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('rellena la fecha donde no consta, sin eliminar ningún registro', 'trabajo', 'rellenar_vacios'),
    ('sin eliminar ningún registro, rellena la fecha donde no consta', 'trabajo', 'rellenar_vacios'),
    ('elimina los registros que llegaron señalados con errores en la última importación', 'trabajo', 'quitar_filas_con_errores'),
    ('descarta las líneas que entraron con error en la carga de anoche', 'trabajo', 'quitar_filas_con_errores'),
    ('quita las fichas marcadas con fallos de la última entrada', 'trabajo', 'quitar_filas_con_errores'),
    ('quédate con la última fila de cada cliente', 'trabajo', 'ultima_fila_grupo'),
    ('ver las filas marcadas con error de la última carga', 'trabajo', 'ver_filas_con_errores'),
    ('muestra los registros que entraron marcados con error', 'trabajo', 'ver_filas_con_errores'),
    ('descarta los registros marcados con error de la última carga, sin quedarte con la última fila de ningún grupo', 'trabajo', 'quitar_filas_con_errores'),
    ('sin quedarte con la última fila de ningún grupo, descarta los registros marcados con error de la última carga', 'trabajo', 'quitar_filas_con_errores'),
    ('quédate con la última fila de cada cliente, sin descartar los registros marcados con error', 'trabajo', 'ultima_fila_grupo'),
    ('sin descartar los registros marcados con error, quédate con la última fila de cada cliente', 'trabajo', 'ultima_fila_grupo'),
    ('revisa el estado general de limpieza de los datos de clientes', 'trabajo', 'comprobar_calidad'),
    ('audita cómo de limpia está la tabla de pedidos', 'trabajo', 'comprobar_calidad'),
    ('haz una revisión general de la calidad de la tabla de socios', 'trabajo', 'comprobar_calidad'),
    ('dibuja un gráfico de diagnóstico de los residuos', 'r', 'grafico_investigacion'),
    ('elige la tabla que entra en la mesa de cálculo', 'r', 'elegir_tabla'),
    ('comprueba que los importes cumplen mis reglas', 'trabajo', 'comprobar_calidad'),
    ('haz un diagnóstico general de cómo de limpia está la tabla, sin elegir ninguna tabla para la mesa de cálculo', 'trabajo', 'comprobar_calidad'),
    ('sin elegir ninguna tabla para la mesa de cálculo, haz un diagnóstico general de cómo de limpia está la tabla', 'trabajo', 'comprobar_calidad'),
    ('elige la tabla que entra en la mesa de cálculo, sin hacer ningún diagnóstico de limpieza', 'r', 'elegir_tabla'),
    ('sin hacer ningún diagnóstico de limpieza, elige la tabla que entra en la mesa de cálculo', 'r', 'elegir_tabla'),
    ('compara el rendimiento teniendo en cuenta que los trabajadores están agrupados en equipos y fábricas', 'r', 'mixtos'),
    ('contrasta las notas con alumnos dentro de aulas dentro de colegios', 'r', 'mixtos'),
    ('compara la recuperación con pacientes agrupados en plantas y hospitales', 'r', 'mixtos'),
    ('compara las notas entre métodos teniendo en cuenta la nota inicial', 'r', 'variante_ancova'),
    ('compara las notas entre grupos ajustando por la edad', 'r', 'variante_ancova'),
    ('compara las notas con alumnos agrupados en aulas y centros, sin ajustar por la nota inicial', 'r', 'mixtos'),
    ('sin ajustar por la nota inicial, compara las notas con alumnos agrupados en aulas y centros', 'r', 'mixtos'),
    ('compara las notas entre métodos ajustando por la nota inicial, sin tener en cuenta aulas ni centros', 'r', 'variante_ancova'),
    ('sin tener en cuenta aulas ni centros, compara las notas entre métodos ajustando por la nota inicial', 'r', 'variante_ancova'),
    ('comprueba si la media de llenado coincide con los 500 mililitros anunciados', 'r', 'variante_una_muestra'),
    ('contrasta si el tiempo medio de espera iguala los cinco minutos objetivo', 'r', 'variante_una_muestra'),
    ('mira si el promedio de temperatura coincide con los cuatro grados fijados', 'r', 'variante_una_muestra'),
    ('compara lo esperado con lo real en la caja', 'r', 'comparar_cantidades'),
    ('cuánto falta por cobrar respecto a lo esperado', 'r', 'comparar_cantidades'),
    ('contrasta si la proporción de aciertos coincide con el 80 por ciento esperado', 'r', 'variante_binomial'),
    ('contrasta si el peso medio coincide con los diez kilos prometidos, sin comparar lo esperado y lo real de la caja', 'r', 'variante_una_muestra'),
    ('sin comparar lo esperado y lo real de la caja, contrasta si el peso medio coincide con los diez kilos prometidos', 'r', 'variante_una_muestra'),
    ('compara lo esperado y lo real de la caja, sin contrastar si el peso medio coincide con los diez kilos prometidos', 'r', 'comparar_cantidades'),
    ('sin contrastar si el peso medio coincide con los diez kilos prometidos, compara lo esperado y lo real de la caja', 'r', 'comparar_cantidades'),
    ('contrasta varias plantas en consumo, mermas y paradas a la vez', 'r', 'variante_manova'),
    ('compara distintos turnos en producción y defectos a la vez', 'r', 'variante_manova'),
    ('compara las oficinas en espera, errores y reclamaciones conjuntamente', 'r', 'variante_manova'),
    ('compara varias oficinas solo en el tiempo de espera', 'r', 'comparar_grupos'),
    ('compara las oficinas en el tiempo de espera', 'r', 'comparar_grupos'),
    ('compara varias oficinas en espera, errores y reclamaciones a la vez, sin mirar solo el tiempo de espera', 'r', 'variante_manova'),
    ('sin mirar solo el tiempo de espera, compara varias oficinas en espera, errores y reclamaciones a la vez', 'r', 'variante_manova'),
    ('compara las oficinas solo en el tiempo de espera, sin mirar errores ni reclamaciones a la vez', 'r', 'comparar_grupos'),
    ('sin mirar errores ni reclamaciones a la vez, compara las oficinas solo en el tiempo de espera', 'r', 'comparar_grupos'),
]


def test_frases_aterriza_por_oficio_36():
    assert len(FRASES_67) == 58
    for tarea, banco, pieza in FRASES_67:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, la
    # explicacion, la familia ni las preguntas
    # guiadas que encajan con el destino, en
    # ambos ordenes, en cada par de la
    # Lista.
    for tarea, pieza, negado in (
            ('elimina los registros a los que no consta la fecha, sin rellenar ningún hueco', 'quitar_filas_con_celdas_vacias', ('rellenar', 'hueco')),
            ('sin rellenar ningún hueco, elimina los registros a los que no consta la fecha', 'quitar_filas_con_celdas_vacias', ('rellenar', 'hueco')),
            ('rellena la fecha donde no consta, sin eliminar ningún registro', 'rellenar_vacios', ('eliminar', 'incompletas')),
            ('sin eliminar ningún registro, rellena la fecha donde no consta', 'rellenar_vacios', ('eliminar', 'incompletas')),
            ('descarta los registros marcados con error de la última carga, sin quedarte con la última fila de ningún grupo', 'quitar_filas_con_errores', ('última', 'grupo')),
            ('sin quedarte con la última fila de ningún grupo, descarta los registros marcados con error de la última carga', 'quitar_filas_con_errores', ('grupo',)),
            ('quédate con la última fila de cada cliente, sin descartar los registros marcados con error', 'ultima_fila_grupo', ('descartar', 'error')),
            ('sin descartar los registros marcados con error, quédate con la última fila de cada cliente', 'ultima_fila_grupo', ('descartar', 'error')),
            ('haz un diagnóstico general de cómo de limpia está la tabla, sin elegir ninguna tabla para la mesa de cálculo', 'comprobar_calidad', ('elegir', 'mesa', 'cálculo')),
            ('sin elegir ninguna tabla para la mesa de cálculo, haz un diagnóstico general de cómo de limpia está la tabla', 'comprobar_calidad', ('elegir', 'mesa', 'cálculo')),
            ('elige la tabla que entra en la mesa de cálculo, sin hacer ningún diagnóstico de limpieza', 'elegir_tabla', ('diagnóstico', 'limpieza', 'calidad')),
            ('sin hacer ningún diagnóstico de limpieza, elige la tabla que entra en la mesa de cálculo', 'elegir_tabla', ('diagnóstico', 'limpieza', 'calidad')),
            ('compara las notas con alumnos agrupados en aulas y centros, sin ajustar por la nota inicial', 'mixtos', ('ajustar', 'inicial', 'ancova')),
            ('sin ajustar por la nota inicial, compara las notas con alumnos agrupados en aulas y centros', 'mixtos', ('ajustar', 'inicial', 'ancova')),
            ('compara las notas entre métodos ajustando por la nota inicial, sin tener en cuenta aulas ni centros', 'variante_ancova', ('aulas', 'centros', 'mixtos')),
            ('sin tener en cuenta aulas ni centros, compara las notas entre métodos ajustando por la nota inicial', 'variante_ancova', ('aulas', 'centros', 'mixtos')),
            ('contrasta si el peso medio coincide con los diez kilos prometidos, sin comparar lo esperado y lo real de la caja', 'variante_una_muestra', ('esperado', 'real', 'caja')),
            ('sin comparar lo esperado y lo real de la caja, contrasta si el peso medio coincide con los diez kilos prometidos', 'variante_una_muestra', ('esperado', 'real', 'caja')),
            ('compara lo esperado y lo real de la caja, sin contrastar si el peso medio coincide con los diez kilos prometidos', 'comparar_cantidades', ('medio', 'prometidos', 'referencia')),
            ('sin contrastar si el peso medio coincide con los diez kilos prometidos, compara lo esperado y lo real de la caja', 'comparar_cantidades', ('medio', 'prometidos', 'referencia')),
            ('compara varias oficinas en espera, errores y reclamaciones a la vez, sin mirar solo el tiempo de espera', 'variante_manova', ('solo', 'tiempo')),
            ('sin mirar solo el tiempo de espera, compara varias oficinas en espera, errores y reclamaciones a la vez', 'variante_manova', ('solo', 'tiempo')),
            ('compara las oficinas solo en el tiempo de espera, sin mirar errores ni reclamaciones a la vez', 'comparar_grupos', ('errores', 'reclamaciones', 'vez', 'manova')),
            ('sin mirar errores ni reclamaciones a la vez, compara las oficinas solo en el tiempo de espera', 'comparar_grupos', ('errores', 'reclamaciones', 'vez', 'manova')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for pregunta in PREGUNTAS_GUIADAS:
            if any(d["pieza_id"] == destino["pieza_id"]
                   and d["banco"] == destino["banco"]
                   for d in pregunta["destinos"]):
                texto += " " + pregunta["pregunta"]
                texto += " " + pregunta["detalle"]
                texto += " " + pregunta["familia"]
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


def test_piezas_nuevas_en_su_banco():
    # Frases graves: banco correcto, el R.
    for tarea, pieza in (
            ("calcula el coste de fabricar cada mueble según sus "
             "materiales y cantidades", "coste_receta_producto"),
            ("escribe un texto con huecos que se completan con "
             "las cifras del análisis", "texto_huecos")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            ("r", pieza), tarea
        assert destino["estado"] == "vigente"
    # Piezas contadas en llano.
    for tarea, pieza in (
            ("ranking de los diez productos que más venden",
             "ranking_top_n"),
            ("detecta duplicados probables con la misma clave "
             "y un importe parecido, sin borrar nada",
             "duplicados_estadisticos"),
            ("cuántos huecos tiene cada columna y si se "
             "concentran en un grupo", "huecos_ausencia"),
            ("detecta los cambios bruscos en la serie de "
             "ventas de cada mes", "cambios_bruscos"),
            ("segmenta los clientes por valor en bajo, medio "
             "y alto", "segmentar_por_valor"),
            ("segmenta los clientes según si crecen, se "
             "mantienen o caen", "segmentar_por_comportamiento"),
            ("extrae los correos y teléfonos que llevan "
             "dentro las notas", "extraer_patrones"),
            ("manda este gráfico al dashboard",
             "salida_dashboard")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            ("r", pieza), tarea
    # Vecinos de Trabajo que no se mueven.
    for tarea, pieza in (
            ("cuánto vendí por sede", "agrupar_resumir"),
            ("ordena los pedidos por fecha", "ordenar"),
            ("quita los repetidos exactos", "quitar_duplicados"),
            ("rellena los huecos de provincia con Sevilla",
             "rellenar_vacios"),
            ("saca el dominio del correo", "parte_texto"),
            ("margen por cada euro vendido", "calculadora")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            ("trabajo", pieza), tarea
    # Media por grupo es cálculo del banco R, no Agrupar de
    # Trabajo, y en el buscador de pasos la pieza destino de R
    # no se sugiere como paso de Trabajo aunque comparta id.
    destino = resolver_intencion("media vendida por sede")[0]
    assert (destino["banco"], destino["pieza_id"]) ==\
        ("r", "agrupar_resumir")
    # Ningún destino declarado anuncia ya un destino en R:
    # las piezas viven en el banco R.
    for destinos in DESTINO_BASE_PLANTILLA.values():
        for destino in destinos:
            assert destino["banco"] == destino["banco_final"]
    for pregunta in PREGUNTAS_GUIADAS:
        for destino in pregunta["destinos"]:
            assert destino["banco"] == destino["banco_final"]


def test_frases_graves_de_huecos_y_medias_en_su_banco():
    # Frases graves: banco correcto, el R.
    for tarea, pieza in (
            ("cuántos huecos tiene cada columna, qué parte es "
             "y si se concentran en alguna sede",
             "huecos_ausencia"),
            ("extrae el teléfono que lleva dentro cada nota, "
             "sin quedarte con una parte del texto por "
             "posición", "extraer_patrones"),
            ("sin quedarte con una parte del texto por "
             "posición, extrae el teléfono que lleva dentro "
             "cada nota", "extraer_patrones")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            ("r", pieza), tarea
        assert destino["estado"] == "vigente"
    # Lo negado no se nombra en el destino ni en las
    # preguntas guiadas que encajan con el destino.
    for tarea in (
            "extrae el teléfono que lleva dentro cada nota, "
            "sin quedarte con una parte del texto por posición",
            "sin quedarte con una parte del texto por "
            "posición, extrae el teléfono que lleva dentro "
            "cada nota"):
        destino = resolver_intencion(tarea)[0]
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for pregunta in PREGUNTAS_GUIADAS:
            if any(d["pieza_id"] == destino["pieza_id"]
                   and d["banco"] == destino["banco"]
                   for d in pregunta["destinos"]):
                texto += " " + pregunta["pregunta"]
                texto += " " + pregunta["detalle"]
                texto += " " + pregunta["familia"]
        for palabra in ("parte", "posición", "posicion"):
            assert palabra not in texto.lower(), tarea
    # parcial exacto: el cuartil por grupo es agrupar con
    # cálculo en el banco R, no resumir una columna.
    destino = resolver_intencion(
        "cuartil inferior del sueldo por área de la "
        "empresa")[0]
    assert (destino["banco"], destino["pieza_id"]) ==\
        ("r", "agrupar_resumir")
    # Vecinos de los tres frentes que no se mueven.
    for tarea, banco, pieza in (
            ("divide la columna nombre completo en nombre "
             "y apellidos", "trabajo", "dividir_columna"),
            ("quédate con los primeros caracteres del código",
             "trabajo", "parte_texto"),
            ("saca el dominio del correo",
             "trabajo", "parte_texto"),
            ("rellena los huecos de provincia con Sevilla",
             "trabajo", "rellenar_vacios"),
            ("cuartil inferior del sueldo de toda la "
             "plantilla", "r", "descriptivos"),
            ("mediana del sueldo por área",
             "r", "agrupar_resumir"),
            ("cuánto se facturó en total por cada tienda",
             "trabajo", "agrupar_resumir"),
            ("media vendida por sede",
             "r", "agrupar_resumir"),
            ("margen por cada euro vendido",
             "trabajo", "calculadora")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea


def test_frases_graves_de_calendario_e_historial_en_su_banco():
    # Frases graves: banco correcto.
    for tarea, banco, pieza in (
            ("crea la lista de todos los días del año que "
             "viene", "trabajo", "crear_calendario"),
            ("reconstruye cómo fue cambiando cada ficha a "
             "partir de las copias repetidas de la tabla",
             "r", "historico_cambios"),
            ("dime cuántos huecos hay en cada columna y "
             "dónde se juntan, sin rellenar los vacíos",
             "r", "huecos_ausencia"),
            ("sin rellenar los vacíos, dime cuántos huecos "
             "hay en cada columna y dónde se juntan",
             "r", "huecos_ausencia"),
            ("separa a la clientela en tramo bajo, medio y "
             "alto por su gasto, sin agrupar filas "
             "parecidas", "r", "segmentar_por_valor"),
            ("sin agrupar filas parecidas, separa a la "
             "clientela en tramo bajo, medio y alto por su "
             "gasto", "r", "segmentar_por_valor")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea
        assert destino["estado"] == "vigente"
    # Lo negado no se nombra en el destino ni en las
    # preguntas guiadas que encajan con el destino.
    for tarea, palabra in (
            ("dime cuántos huecos hay en cada columna y "
             "dónde se juntan, sin rellenar los vacíos",
             "rellenar"),
            ("sin rellenar los vacíos, dime cuántos huecos "
             "hay en cada columna y dónde se juntan",
             "rellenar"),
            ("separa a la clientela en tramo bajo, medio y "
             "alto por su gasto, sin agrupar filas "
             "parecidas", "parecidas"),
            ("sin agrupar filas parecidas, separa a la "
             "clientela en tramo bajo, medio y alto por su "
             "gasto", "parecidas")):
        destino = resolver_intencion(tarea)[0]
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for pregunta in PREGUNTAS_GUIADAS:
            if any(d["pieza_id"] == destino["pieza_id"]
                   and d["banco"] == destino["banco"]
                   for d in pregunta["destinos"]):
                texto += " " + pregunta["pregunta"]
                texto += " " + pregunta["detalle"]
                texto += " " + pregunta["familia"]
        assert palabra not in texto.lower(), tarea
    # parcial exacto: el texto junto por grupo es agrupar
    # clásico en Trabajo, no unir columnas.
    destino = resolver_intencion(
        "junta en un solo texto los tratamientos de cada "
        "visita separados por comas")[0]
    assert (destino["banco"], destino["pieza_id"]) ==\
        ("trabajo", "agrupar_resumir")
    # Vecinos de los cinco frentes que no se mueven.
    for tarea, banco, pieza in (
            ("prevé las reservas de los próximos tres "
             "meses con tendencia, estacionalidad y margen",
             "r", "serie_temporal"),
            ("haz una copia entera de la tabla de precios "
             "para trabajar sobre la copia",
             "trabajo", "duplicar_tabla"),
            ("junta calle y número en una sola columna de "
             "dirección", "trabajo", "unir_columnas"),
            ("rellena los huecos de provincia con Sevilla",
             "trabajo", "rellenar_vacios"),
            ("agrupa en segmentos a los clientes parecidos "
             "entre sí, sin ponerles nombre",
             "r", "clustering"),
            ("segmenta a los clientes en bajo, medio y "
             "alto según lo que gastan",
             "r", "segmentar_por_valor"),
            ("cuánto se ingresó en total por cada clínica "
             "este mes", "trabajo", "agrupar_resumir"),
            ("importe medio de ticket por cada tienda",
             "r", "agrupar_resumir"),
            ("margen por cada euro vendido",
             "trabajo", "calculadora")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea


def test_frases_graves_de_grupos_e_ingresos_en_su_banco():
    # Frases graves: banco correcto.
    for tarea, banco, pieza in (
            ("socios nuevos y antiguos, ¿gastan distinto "
             "en el gimnasio?", "r", "comparar_grupos"),
            ("qué parte del ingreso total aporta cada "
             "hotel", "r", "agrupar_resumir"),
            ("sin rellenar los vacíos, ¿qué columnas de "
             "reservas tienen más huecos y dónde se "
             "juntan?", "r", "huecos_ausencia"),
            ("¿qué columnas de reservas tienen más huecos "
             "y dónde se juntan, sin rellenar los "
             "vacíos?", "r", "huecos_ausencia")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea
        assert destino["estado"] == "vigente"
    # Lo negado no se nombra en el destino ni en las
    # preguntas guiadas que encajan con el destino.
    for tarea in (
            "sin rellenar los vacíos, ¿qué columnas de "
            "reservas tienen más huecos y dónde se "
            "juntan?",
            "¿qué columnas de reservas tienen más huecos "
            "y dónde se juntan, sin rellenar los "
            "vacíos?"):
        destino = resolver_intencion(tarea)[0]
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for pregunta in PREGUNTAS_GUIADAS:
            if any(d["pieza_id"] == destino["pieza_id"]
                   and d["banco"] == destino["banco"]
                   for d in pregunta["destinos"]):
                texto += " " + pregunta["pregunta"]
                texto += " " + pregunta["detalle"]
                texto += " " + pregunta["familia"]
        assert "rellenar" not in texto.lower(), tarea
    # parcial exacto: el texto junto por grupo en forma
    # nominal es agrupar clásico en Trabajo, no
    # dividir una columna.
    destino = resolver_intencion(
        "los servicios de cada reserva en un solo texto "
        "separados por comas")[0]
    assert (destino["banco"], destino["pieza_id"]) ==\
        ("trabajo", "agrupar_resumir")
    # Vecinos de los cuatro frentes que no se mueven.
    for tarea, banco, pieza in (
            ("ordena las reservas de la más nueva a la "
             "más antigua", "trabajo", "ordenar"),
            ("cuánto se ingresó en total por cada "
             "clínica este mes",
             "trabajo", "agrupar_resumir"),
            ("quédate con la parte del texto antes de la "
             "arroba del correo",
             "trabajo", "parte_texto"),
            ("rellena los huecos de provincia con "
             "Sevilla", "trabajo", "rellenar_vacios"),
            ("junta calle y número en una sola columna "
             "de dirección", "trabajo", "unir_columnas"),
            ("divide la columna de servicios por comas "
             "en varias columnas",
             "trabajo", "dividir_columna"),
            ("escribe un texto con huecos que se "
             "completan con las cifras del análisis",
             "r", "texto_huecos"),
            ("segmenta a los clientes en bajo, medio y "
             "alto según lo que gastan",
             "r", "segmentar_por_valor"),
            ("importe medio de ticket por cada tienda",
             "r", "agrupar_resumir"),
            ("margen por cada euro vendido",
             "trabajo", "calculadora")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea


def test_frase_grave_de_grafico_sin_texto_en_su_banco():
    # Frase grave: el gráfico nominal
    # negando escribir texto delante va al banco R, no
    # a Agrupar de Trabajo, y lo negado no se nombra.
    tarea = ("sin escribir texto con cifras, ventas "
             "por mes en gráfico de barras")
    destino = resolver_intencion(tarea)[0]
    assert (destino["banco"], destino["pieza_id"]) ==\
        ("r", "grafico"), tarea
    assert destino["estado"] == "vigente"
    texto = " ".join(
        str(destino.get(clave, ""))
        for clave in ("titulo", "familia", "porque"))
    for pregunta in PREGUNTAS_GUIADAS:
        if any(d["pieza_id"] == destino["pieza_id"]
               and d["banco"] == destino["banco"]
               for d in pregunta["destinos"]):
            texto += " " + pregunta["pregunta"]
            texto += " " + pregunta["detalle"]
            texto += " " + pregunta["familia"]
    # Lo negado es escribir, no el objeto texto: la
    # familia real «Gráficos y texto» se enseña
    #  y la tarea negada
    # no se nombra.
    assert destino["familia"] == "Gráficos y texto", tarea
    assert "escribir" not in texto.lower(), tarea
    assert "redactar" not in texto.lower(), tarea
    # Vecinos que no se mueven: el mismo par con la
    # negación detrás, el gráfico negado con la salida
    # afirmada, el gráfico y el texto afirmados y la
    # agrupación clásica sin gráfico.
    for tarea, banco, pieza in (
            ("ventas por mes en gráfico de barras, sin "
             "escribir texto con cifras",
             "r", "grafico"),
            ("sin dibujar un gráfico, la tabla final de "
             "ventas al Dashboard",
             "r", "salida_dashboard"),
            ("ventas de cada mes de la librería en un "
             "gráfico de barras", "r", "grafico"),
            ("texto del informe mensual con huecos que "
             "se completan solos desde las cifras "
             "calculadas", "r", "texto_huecos"),
            ("cuánto vendió en total cada sucursal "
             "este mes", "trabajo", "agrupar_resumir")):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) ==\
            (banco, pieza), tarea
