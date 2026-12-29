"""Frases en llano aterrizan por oficio: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)

FRASES_44 = [
("la misma factura entró dos veces idéntica y déjame un solo ejemplar de cada una","trabajo","quitar_duplicados"),
("se registró calcado el mismo pedido y quiero una única copia de cada uno","trabajo","quitar_duplicados"),
("deja una sola línea por cliente, la de su pedido más reciente","trabajo","ultima_fila_grupo"),
("suma el importe total por tienda","trabajo","agrupar_resumir"),
("quiero un único ejemplar de lo que se grabó calcado dos veces, no agrupar por cliente","trabajo","quitar_duplicados"),
("no agrupar por cliente; quiero un único ejemplar de lo que se grabó calcado dos veces","trabajo","quitar_duplicados"),
("agrupa el total por cliente, no quitar lo grabado calcado dos veces","trabajo","agrupar_resumir"),
("no quitar lo grabado calcado dos veces; agrupa el total por cliente","trabajo","agrupar_resumir"),
("saca el trimestre y el día de cada fecha de entrega en campos separados","trabajo","sacar_parte_fecha"),
("obtén el año de cada fecha de alta en una columna distinta","trabajo","sacar_parte_fecha"),
("suma las ventas por año","trabajo","agrupar_resumir"),
("cuántos días pasan entre la fecha de pedido y la de entrega","r","calcular_fechas"),
("extrae el mes de cada fecha en una columna distinta, no agrupar por mes","trabajo","sacar_parte_fecha"),
("no agrupar por mes; extrae el mes de cada fecha en una columna distinta","trabajo","sacar_parte_fecha"),
("agrupa el total por mes, no extraer el mes de cada fecha","trabajo","agrupar_resumir"),
("no extraer el mes de cada fecha; agrupa el total por mes","trabajo","agrupar_resumir"),
("arranca el análisis en la mesa de cálculo con la tabla lista de Trabajo","r","elegir_tabla"),
("abre la mesa de cálculo empezando con la tabla que dejé preparada en Trabajo","r","elegir_tabla"),
("quédate solo con las columnas de nombre y ciudad","trabajo","seleccionar_renombrar"),
("une la tabla de clientes con la de pedidos por el código","trabajo","unir_tablas"),
("empieza en la mesa de cálculo con la tabla preparada en Trabajo, no elegir columnas","r","elegir_tabla"),
("no elegir columnas; empieza en la mesa de cálculo con la tabla preparada en Trabajo","r","elegir_tabla"),
("elige solo las columnas de nombre y ciudad, no empezar en la mesa de cálculo","trabajo","seleccionar_renombrar"),
("no empezar en la mesa de cálculo; elige solo las columnas de nombre y ciudad","trabajo","seleccionar_renombrar"),
("gasto medio de los clientes que compraron en tienda comparado con los que compraron por internet","r","comparar_grupos"),
("importe medio de quienes pagaron con tarjeta frente a quienes pagaron en efectivo","r","comparar_grupos"),
("media de la columna de importes","r","descriptivos"),
("compara el gasto medio de tres grupos de tiendas","r","variante_anova"),
("ticket medio de quienes usaron vale comparado con quienes no, no resumir una columna","r","comparar_grupos"),
("no resumir una columna; ticket medio de quienes usaron vale comparado con quienes no","r","comparar_grupos"),
("resume la columna de importes con su media, no comparar grupos","r","descriptivos"),
("no comparar grupos; resume la columna de importes con su media","r","descriptivos"),
("compara la conversión de la variante A con la variante B de la prueba","r","variante_ab"),
("qué proporción convierte mejor, la versión A o la versión B del experimento","r","variante_ab"),
("qué proporción de pedidos llega tarde","r","frecuencias"),
("compara el gasto medio de los clientes nuevos con el de los antiguos","r","comparar_grupos"),
("compara la proporción de clics de la versión A con la B, no contar valores","r","variante_ab"),
("no contar valores; compara la proporción de clics de la versión A con la B","r","variante_ab"),
("cuenta qué proporción de pedidos llega tarde, no comparar la versión A con la B","r","frecuencias"),
("no comparar la versión A con la B; cuenta qué proporción de pedidos llega tarde","r","frecuencias"),
("cuántas personas necesito en la muestra para detectar una diferencia pequeña","r","variante_potencia"),
("tamaño de muestra necesario para encontrar el efecto buscado","r","variante_potencia"),
("calcula una muestra de auditoría de las facturas","r","muestra_auditoria"),
("comprueba si los datos cumplen mis reglas de calidad","trabajo","comprobar_calidad"),
("qué tamaño de muestra hace falta para detectar el efecto, no comprobar la calidad","r","variante_potencia"),
("no comprobar la calidad; qué tamaño de muestra hace falta para detectar el efecto","r","variante_potencia"),
("comprueba si los datos cumplen mis normas de calidad, no el tamaño de muestra para detectar el efecto","trabajo","comprobar_calidad"),
("no el tamaño de muestra para detectar el efecto; comprueba si los datos cumplen mis normas de calidad","trabajo","comprobar_calidad"),
("pon los nombres de calles en mayúsculas manteniendo sus tildes","trabajo","mayusculas"),
("respetando los acentos, pasa los apellidos a minúsculas","trabajo","mayusculas"),
("quita los acentos de los nombres de pueblos","trabajo","quitar_acentos"),
("pasa los nombres a mayúsculas conservando los acentos, no quitar acentos","trabajo","mayusculas"),
("no quitar acentos; pasa los nombres a mayúsculas conservando los acentos","trabajo","mayusculas"),
("quita los acentos de los nombres, no pasarlos a mayúsculas","trabajo","quitar_acentos"),
("no pasarlos a mayúsculas; quita los acentos de los nombres","trabajo","quitar_acentos"),
("mira el formato de cada código de cliente sin usar mis reglas de calidad","trabajo","comprobar_datos"),
("sin aplicar las normas de calidad, revisa la estructura de cada código postal","trabajo","comprobar_datos"),
("aplica mis normas de calidad a los datos","trabajo","comprobar_calidad"),
("revisa si cada código postal tiene cinco cifras","trabajo","comprobar_datos"),
("aplica mis reglas de calidad, no revisar la forma de cada código","trabajo","comprobar_calidad"),
("no revisar la forma de cada código; aplica mis reglas de calidad","trabajo","comprobar_calidad"),
("en cada fila calcula el importe sumando precio, transporte y embalaje","trabajo","calculadora"),
("en cada línea suma base, IVA y portes para el total","trabajo","calculadora"),
("suma el total de ventas por sede","trabajo","agrupar_resumir"),
("en cada renglón suma base, envío y seguro, no agrupar por sede","trabajo","calculadora"),
("no agrupar por sede; en cada renglón suma base, envío y seguro","trabajo","calculadora"),
("agrupa el total por sede, no sumar base y envío en cada renglón","trabajo","agrupar_resumir"),
("no sumar base y envío en cada renglón; agrupa el total por sede","trabajo","agrupar_resumir"),
]


def test_frases_aterriza_por_oficio_13():
    assert len(FRASES_44) == 68
    for tarea, banco, pieza in FRASES_44:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ("quiero un único ejemplar de lo que se grabó calcado dos veces, no agrupar por cliente", "quitar_duplicados",
             ("agrupar",)),
            ("no agrupar por cliente; quiero un único ejemplar de lo que se grabó calcado dos veces", "quitar_duplicados",
             ("agrupar",)),
            ("agrupa el total por cliente, no quitar lo grabado calcado dos veces", "agrupar_resumir",
             ("calcado", "repetid")),
            ("no quitar lo grabado calcado dos veces; agrupa el total por cliente", "agrupar_resumir",
             ("calcado", "repetid")),
            ("extrae el mes de cada fecha en una columna distinta, no agrupar por mes", "sacar_parte_fecha",
             ("agrupar",)),
            ("no agrupar por mes; extrae el mes de cada fecha en una columna distinta", "sacar_parte_fecha",
             ("agrupar",)),
            ("agrupa el total por mes, no extraer el mes de cada fecha", "agrupar_resumir",
             ("extraer", "fecha")),
            ("no extraer el mes de cada fecha; agrupa el total por mes", "agrupar_resumir",
             ("extraer", "fecha")),
            ("empieza en la mesa de cálculo con la tabla preparada en Trabajo, no elegir columnas", "elegir_tabla",
             ("columna",)),
            ("no elegir columnas; empieza en la mesa de cálculo con la tabla preparada en Trabajo", "elegir_tabla",
             ("columna",)),
            ("elige solo las columnas de nombre y ciudad, no empezar en la mesa de cálculo", "seleccionar_renombrar",
             ("mesa", "cálculo")),
            ("no empezar en la mesa de cálculo; elige solo las columnas de nombre y ciudad", "seleccionar_renombrar",
             ("mesa", "cálculo")),
            ("ticket medio de quienes usaron vale comparado con quienes no, no resumir una columna", "comparar_grupos",
             ("resumir", "columna")),
            ("no resumir una columna; ticket medio de quienes usaron vale comparado con quienes no", "comparar_grupos",
             ("resumir", "columna")),
            ("resume la columna de importes con su media, no comparar grupos", "descriptivos",
             ("comparar", "grupos")),
            ("no comparar grupos; resume la columna de importes con su media", "descriptivos",
             ("comparar", "grupos")),
            ("compara la proporción de clics de la versión A con la B, no contar valores", "variante_ab",
             ("contar", "valores")),
            ("no contar valores; compara la proporción de clics de la versión A con la B", "variante_ab",
             ("contar", "valores")),
            ("cuenta qué proporción de pedidos llega tarde, no comparar la versión A con la B", "frecuencias",
             ("versión",)),
            ("no comparar la versión A con la B; cuenta qué proporción de pedidos llega tarde", "frecuencias",
             ("versión",)),
            ("qué tamaño de muestra hace falta para detectar el efecto, no comprobar la calidad", "variante_potencia",
             ("calidad",)),
            ("no comprobar la calidad; qué tamaño de muestra hace falta para detectar el efecto", "variante_potencia",
             ("calidad",)),
            ("comprueba si los datos cumplen mis normas de calidad, no el tamaño de muestra para detectar el efecto", "comprobar_calidad",
             ("muestra", "tamaño")),
            ("no el tamaño de muestra para detectar el efecto; comprueba si los datos cumplen mis normas de calidad", "comprobar_calidad",
             ("muestra", "tamaño")),
            ("pasa los nombres a mayúsculas conservando los acentos, no quitar acentos", "mayusculas",
             ("quitar",)),
            ("no quitar acentos; pasa los nombres a mayúsculas conservando los acentos", "mayusculas",
             ("quitar",)),
            ("quita los acentos de los nombres, no pasarlos a mayúsculas", "quitar_acentos",
             ("mayúsculas",)),
            ("no pasarlos a mayúsculas; quita los acentos de los nombres", "quitar_acentos",
             ("mayúsculas",)),
            ("mira el formato de cada código de cliente sin usar mis reglas de calidad", "comprobar_datos",
             ("calidad", "reglas")),
            ("sin aplicar las normas de calidad, revisa la estructura de cada código postal", "comprobar_datos",
             ("calidad", "normas")),
            ("aplica mis reglas de calidad, no revisar la forma de cada código", "comprobar_calidad",
             ("forma", "código")),
            ("no revisar la forma de cada código; aplica mis reglas de calidad", "comprobar_calidad",
             ("forma", "código")),
            ("en cada renglón suma base, envío y seguro, no agrupar por sede", "calculadora",
             ("agrupar",)),
            ("no agrupar por sede; en cada renglón suma base, envío y seguro", "calculadora",
             ("agrupar",)),
            ("agrupa el total por sede, no sumar base y envío en cada renglón", "agrupar_resumir",
             ("renglón", "sumar")),
            ("no sumar base y envío en cada renglón; agrupa el total por sede", "agrupar_resumir",
             ("renglón", "sumar")),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_45 = [
("elimina las líneas que no tienen ningún dato de la tabla de clientes","trabajo","quitar_filas_vacias"),
("descarta las fichas completamente vacías del listado de socios","trabajo","quitar_filas_vacias"),
("borra los registros sin ningún valor en ninguna casilla","trabajo","quitar_filas_vacias"),
("quita los renglones totalmente en blanco de la hoja de pedidos","trabajo","quitar_filas_vacias"),
("descarta las filas con alguna casilla vacía en las columnas necesarias","trabajo","quitar_filas_con_celdas_vacias"),
("quita las filas con alguna celda en blanco en los campos obligatorios","trabajo","quitar_filas_con_celdas_vacias"),
("rellena las casillas en blanco de la ciudad poniendo Málaga donde no haya nada","trabajo","rellenar_vacios"),
("quita las filas completamente vacías, no las que tienen alguna casilla vacía","trabajo","quitar_filas_vacias"),
("no las que tienen alguna casilla vacía; quita las filas completamente vacías","trabajo","quitar_filas_vacias"),
("descarta las filas con alguna casilla vacía, sin quitar las completamente vacías","trabajo","quitar_filas_con_celdas_vacias"),
("sin quitar las filas completamente vacías, descarta las que tienen alguna casilla vacía","trabajo","quitar_filas_con_celdas_vacias"),
("mira si el termómetro nuevo y el de siempre coinciden midiendo lo mismo, con la diferencia frente a su promedio","r","variante_bland_altman"),
("comprueba si los dos aparatos de tensión concuerdan midiendo lo mismo","r","variante_bland_altman"),
("compara la proporción de clics de la versión A con la de la versión B del experimento","r","variante_ab"),
("mira el acuerdo entre los dos jueces que puntúan lo mismo","r","variante_icc"),
("comprueba si los dos métodos concuerdan midiendo lo mismo, no comparar la versión A con la B","r","variante_bland_altman"),
("no comparar la versión A con la B; comprueba si los dos métodos concuerdan midiendo lo mismo","r","variante_bland_altman"),
("compara la conversión de la versión A con la B, sin comprobar si dos métodos concuerdan","r","variante_ab"),
("sin comprobar si dos métodos concuerdan, compara la conversión de la versión A con la B","r","variante_ab"),
("cuántas personas necesito en el ensayo para poder ver la diferencia que espero","r","variante_potencia"),
("cuántos participantes hay que reunir para detectar el efecto del tratamiento","r","variante_potencia"),
("calcula cuánta gente se necesita en el estudio para encontrar la mejora buscada","r","variante_potencia"),
("calcula una muestra de auditoría de las facturas","r","muestra_auditoria"),
("comprueba si los datos cumplen mis reglas de calidad","trabajo","comprobar_calidad"),
("quédate con las primeras filas del listado","trabajo","tomar_muestra"),
("calcula cuánta gente hace falta para detectar la mejora, no comprobar la calidad","r","variante_potencia"),
("no comprobar la calidad; calcula cuánta gente hace falta para detectar la mejora","r","variante_potencia"),
("comprueba si los datos cumplen mis reglas de calidad, no cuánta gente hace falta para detectar la mejora","trabajo","comprobar_calidad"),
("no cuánta gente hace falta para detectar la mejora; comprueba si los datos cumplen mis reglas de calidad","trabajo","comprobar_calidad"),
("sustituye cada «C/» por «Calle» sin contar qué palabras se repiten en las direcciones","trabajo","buscar_reemplazar"),
("sin contar qué palabras se repiten en las direcciones, sustituye cada «C/» por «Calle»","trabajo","buscar_reemplazar"),
("cambia cada «Dto.» por «Descuento» sin contar qué palabras se repiten en las notas","trabajo","buscar_reemplazar"),
("cuenta qué palabras se repiten en los textos de las reseñas","r","palabras_repetidas"),
("suma el total de ventas por sede","trabajo","agrupar_resumir"),
("cuenta qué palabras se repiten en los textos, sin cambiar cada «Av.» por «Avenida»","r","palabras_repetidas"),
("sin cambiar cada «Av.» por «Avenida», cuenta qué palabras se repiten en los textos","r","palabras_repetidas"),
("sin convertir columnas en filas, pasa las sedes de filas a columnas, una por sede","trabajo","filas_a_columnas"),
("pasa las sedes de filas a columnas, una por sede, sin convertir columnas en filas","trabajo","filas_a_columnas"),
("convierte las columnas de meses en filas, una fila por mes","trabajo","columnas_a_filas"),
("convierte las columnas en filas, sin pasar los meses de filas a columnas","trabajo","columnas_a_filas"),
("sin pasar los meses de filas a columnas, convierte las columnas en filas","trabajo","columnas_a_filas"),
("pasa los meses de filas a columnas, una por mes","trabajo","filas_a_columnas"),
("en cada renglón calcula el total sumando base, envío y seguro","trabajo","calculadora"),
("suma las ventas por mes","trabajo","agrupar_resumir"),
]


def test_frases_aterriza_por_oficio_14():
    assert len(FRASES_45) == 44
    for tarea, banco, pieza in FRASES_45:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ("quita las filas completamente vacías, no las que tienen alguna casilla vacía", "quitar_filas_vacias",
             ("incompletas",)),
            ("no las que tienen alguna casilla vacía; quita las filas completamente vacías", "quitar_filas_vacias",
             ("incompletas",)),
            ("descarta las filas con alguna casilla vacía, sin quitar las completamente vacías", "quitar_filas_con_celdas_vacias",
             ("vacías",)),
            ("sin quitar las filas completamente vacías, descarta las que tienen alguna casilla vacía", "quitar_filas_con_celdas_vacias",
             ("vacías",)),
            ("comprueba si los dos métodos concuerdan midiendo lo mismo, no comparar la versión A con la B", "variante_bland_altman",
             ("versión", "conversión")),
            ("no comparar la versión A con la B; comprueba si los dos métodos concuerdan midiendo lo mismo", "variante_bland_altman",
             ("versión", "conversión")),
            ("compara la conversión de la versión A con la B, sin comprobar si dos métodos concuerdan", "variante_ab",
             ("concuerdan", "métodos")),
            ("sin comprobar si dos métodos concuerdan, compara la conversión de la versión A con la B", "variante_ab",
             ("concuerdan", "métodos")),
            ("calcula cuánta gente hace falta para detectar la mejora, no comprobar la calidad", "variante_potencia",
             ("calidad",)),
            ("no comprobar la calidad; calcula cuánta gente hace falta para detectar la mejora", "variante_potencia",
             ("calidad",)),
            ("comprueba si los datos cumplen mis reglas de calidad, no cuánta gente hace falta para detectar la mejora", "comprobar_calidad",
             ("muestra", "tamaño", "gente")),
            ("no cuánta gente hace falta para detectar la mejora; comprueba si los datos cumplen mis reglas de calidad", "comprobar_calidad",
             ("muestra", "tamaño", "gente")),
            ("sustituye cada «C/» por «Calle» sin contar qué palabras se repiten en las direcciones", "buscar_reemplazar",
             ("palabras", "agrupar")),
            ("sin contar qué palabras se repiten en las direcciones, sustituye cada «C/» por «Calle»", "buscar_reemplazar",
             ("palabras", "agrupar")),
            ("cuenta qué palabras se repiten en los textos, sin cambiar cada «Av.» por «Avenida»", "palabras_repetidas",
             ("reemplazar", "buscar", "avenida")),
            ("sin cambiar cada «Av.» por «Avenida», cuenta qué palabras se repiten en los textos", "palabras_repetidas",
             ("reemplazar", "buscar", "avenida")),
            ("sin convertir columnas en filas, pasa las sedes de filas a columnas, una por sede", "filas_a_columnas",
             ("columnas a filas",)),
            ("pasa las sedes de filas a columnas, una por sede, sin convertir columnas en filas", "filas_a_columnas",
             ("columnas a filas",)),
            ("convierte las columnas en filas, sin pasar los meses de filas a columnas", "columnas_a_filas",
             ("filas a columnas",)),
            ("sin pasar los meses de filas a columnas, convierte las columnas en filas", "columnas_a_filas",
             ("filas a columnas",)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_46 = [
("elimina los registros cuya fecha no se entiende como fecha","trabajo","quitar_filas_con_errores"),
("descarta las fichas con importes que no se pueden leer como número","trabajo","quitar_filas_con_errores"),
("borra los renglones cuyo total viene ilegible","trabajo","quitar_filas_con_errores"),
("muestra las líneas cuyo importe no se puede interpretar como número, sin retirarlas","trabajo","ver_filas_con_errores"),
("sin retirar las líneas que no se pueden interpretar, muéstralas con su motivo","trabajo","ver_filas_con_errores"),
("retira las líneas cuyo importe no se puede interpretar, sin mostrarlas con su motivo","trabajo","quitar_filas_con_errores"),
("sin mostrarlas con su motivo, retira las líneas cuyo importe no se puede interpretar como número","trabajo","quitar_filas_con_errores"),
("convierte a número los importes que vienen como texto","trabajo","cambiar_tipo"),
("revisa mis reglas: ninguna factura puede pasar de tres mil euros y todo cliente debe estar en mi lista permitida","trabajo","comprobar_calidad"),
("valida nuestras normas: el descuento no puede superar el quince por ciento","trabajo","comprobar_calidad"),
("comprueba la forma de cada código, sin aplicar mis normas de calidad","trabajo","comprobar_datos"),
("sin aplicar mis normas de calidad, comprueba la forma de cada código","trabajo","comprobar_datos"),
("comprueba mis normas: ningún descuento supera el veinte por ciento, sin mirar la forma de cada código","trabajo","comprobar_calidad"),
("sin mirar la forma de cada código, comprueba mis normas: ningún descuento supera el veinte por ciento","trabajo","comprobar_calidad"),
("saca una muestra de auditoría de los albaranes","r","muestra_auditoria"),
("vuelca cada campo del archivo de nóminas en el campo correspondiente de mi tabla de personal","trabajo","mapear"),
("pasa los datos del fichero del proveedor a las columnas equivalentes de mi tabla de compras","trabajo","mapear"),
("comprueba si los dos grupos son equivalentes dentro del margen tolerado","r","variante_tost"),
("coloca cada dato del fichero en la columna equivalente de mi tabla, sin comprobar la equivalencia entre grupos","trabajo","mapear"),
("sin comprobar la equivalencia entre grupos, coloca cada dato del fichero en la columna equivalente de mi tabla","trabajo","mapear"),
("comprueba si los dos grupos son equivalentes dentro del margen, sin colocar cada dato en la columna equivalente de otra tabla","r","variante_tost"),
("sin colocar cada dato en la columna equivalente de otra tabla, comprueba si los dos grupos son equivalentes dentro del margen","r","variante_tost"),
("une el fichero del banco con mi tabla de movimientos por la referencia","trabajo","unir_tablas"),
("marca si cada fecha de pago cae en día laborable o festivo según el calendario","trabajo","aplicar_calendario"),
("etiqueta cada vencimiento según sea día hábil o fiesta con nuestro calendario","trabajo","aplicar_calendario"),
("calcula los días que faltan hasta cada vencimiento","r","vencimientos_caducidades"),
("genera el calendario del año con los días festivos y laborables","trabajo","crear_calendario"),
("señala si cada fecha de vencimiento cae en laborable o festivo según el calendario, sin calcular los días hasta el vencimiento","trabajo","aplicar_calendario"),
("sin calcular los días hasta el vencimiento, señala si cada fecha cae en laborable o festivo según el calendario","trabajo","aplicar_calendario"),
("calcula los días hasta cada vencimiento, sin señalar si cae en laborable o festivo según el calendario","r","vencimientos_caducidades"),
("sin señalar si cae en laborable o festivo según el calendario, calcula los días hasta cada vencimiento","r","vencimientos_caducidades"),
("contrasta las existencias previstas con las inventariadas en cada almacén, con la diferencia y si cuadra en la tolerancia","r","comparar_cantidades"),
("compara el presupuesto con lo gastado en cada departamento y la desviación","r","comparar_cantidades"),
("compara las unidades esperadas con las registradas en cada sede, con la diferencia","r","comparar_cantidades"),
("concilia los movimientos del banco con las facturas y mira el descuadre","trabajo","unir_tablas"),
("compara el stock previsto con el contado en cada tienda, sin unir las dos tablas","r","comparar_cantidades"),
("sin unir las dos tablas por la tienda, compara el stock previsto con el contado y la diferencia","r","comparar_cantidades"),
("une las dos tablas por la tienda, sin comparar el stock previsto con el contado","trabajo","unir_tablas"),
("sin comparar el stock previsto con el contado, une las dos tablas por la tienda","trabajo","unir_tablas"),
("compara los grupos al mismo tiempo en ventas, devoluciones y margen","r","variante_manova"),
("mira si los grupos difieren a la vez en varias medidas","r","variante_manova"),
("compara a la vez la nota y la asistencia entre los grupos","r","variante_manova"),
("compara la nota media de los dos grupos","r","comparar_grupos"),
("compara la nota media entre tres grupos distintos","r","variante_anova"),
("compara los grupos a la vez en nota, asistencia y satisfacción, sin comparar solo la nota media","r","variante_manova"),
("sin comparar solo la nota media, compara los grupos a la vez en nota, asistencia y satisfacción","r","variante_manova"),
("compara los grupos en la nota media, sin mirar varias medidas a la vez","r","comparar_grupos"),
("sin mirar varias medidas a la vez, compara los grupos en la nota media","r","comparar_grupos"),
("mira si la báscula nueva y la de referencia coinciden midiendo lo mismo, con la diferencia frente a su promedio","r","variante_bland_altman"),
("comprueba si el tensiómetro nuevo y el de siempre concuerdan midiendo lo mismo","r","variante_bland_altman"),
("compara la media de la muestra contra el valor de referencia","r","variante_una_muestra"),
("comprueba si el termómetro nuevo y el de referencia concuerdan midiendo lo mismo, sin comparar la media contra una referencia","r","variante_bland_altman"),
("sin comparar la media contra una referencia, comprueba si el termómetro nuevo y el de referencia concuerdan midiendo lo mismo","r","variante_bland_altman"),
("compara la media de la muestra contra el valor de referencia, sin comprobar si dos métodos concuerdan midiendo lo mismo","r","variante_una_muestra"),
("sin comprobar si dos métodos concuerdan midiendo lo mismo, compara la media de la muestra contra el valor de referencia","r","variante_una_muestra"),
("mira el acuerdo entre los dos jueces que puntúan lo mismo","r","variante_icc"),
("en cada renglón calcula el total sumando base, envío y seguro","trabajo","calculadora"),
]


def test_frases_aterriza_por_oficio_15():
    assert len(FRASES_46) == 57
    for tarea, banco, pieza in FRASES_46:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ("retira las líneas cuyo importe no se puede interpretar, sin mostrarlas con su motivo", "quitar_filas_con_errores",
             ("mostrar", "motivo")),
            ("sin mostrarlas con su motivo, retira las líneas cuyo importe no se puede interpretar como número", "quitar_filas_con_errores",
             ("mostrar", "motivo")),
            ("muestra las líneas cuyo importe no se puede interpretar como número, sin retirarlas", "ver_filas_con_errores",
             ("quitar", "retirar")),
            ("sin retirar las líneas que no se pueden interpretar, muéstralas con su motivo", "ver_filas_con_errores",
             ("quitar", "retirar")),
            ("comprueba mis normas: ningún descuento supera el veinte por ciento, sin mirar la forma de cada código", "comprobar_calidad",
             ("forma", "código")),
            ("sin mirar la forma de cada código, comprueba mis normas: ningún descuento supera el veinte por ciento", "comprobar_calidad",
             ("forma", "código")),
            ("comprueba la forma de cada código, sin aplicar mis normas de calidad", "comprobar_datos",
             ("calidad", "normas")),
            ("sin aplicar mis normas de calidad, comprueba la forma de cada código", "comprobar_datos",
             ("calidad", "normas")),
            ("coloca cada dato del fichero en la columna equivalente de mi tabla, sin comprobar la equivalencia entre grupos", "mapear",
             ("equivalencia", "grupos")),
            ("sin comprobar la equivalencia entre grupos, coloca cada dato del fichero en la columna equivalente de mi tabla", "mapear",
             ("equivalencia", "grupos")),
            ("comprueba si los dos grupos son equivalentes dentro del margen, sin colocar cada dato en la columna equivalente de otra tabla", "variante_tost",
             ("volcar", "columna")),
            ("sin colocar cada dato en la columna equivalente de otra tabla, comprueba si los dos grupos son equivalentes dentro del margen", "variante_tost",
             ("volcar", "columna")),
            ("señala si cada fecha de vencimiento cae en laborable o festivo según el calendario, sin calcular los días hasta el vencimiento", "aplicar_calendario",
             ("vencimiento",)),
            ("sin calcular los días hasta el vencimiento, señala si cada fecha cae en laborable o festivo según el calendario", "aplicar_calendario",
             ("vencimiento",)),
            ("calcula los días hasta cada vencimiento, sin señalar si cae en laborable o festivo según el calendario", "vencimientos_caducidades",
             ("calendario", "laborable", "festivo")),
            ("sin señalar si cae en laborable o festivo según el calendario, calcula los días hasta cada vencimiento", "vencimientos_caducidades",
             ("calendario", "laborable", "festivo")),
            ("compara el stock previsto con el contado en cada tienda, sin unir las dos tablas", "comparar_cantidades",
             ("unir",)),
            ("sin unir las dos tablas por la tienda, compara el stock previsto con el contado y la diferencia", "comparar_cantidades",
             ("unir",)),
            ("une las dos tablas por la tienda, sin comparar el stock previsto con el contado", "unir_tablas",
             ("previsto", "contado", "esperado")),
            ("sin comparar el stock previsto con el contado, une las dos tablas por la tienda", "unir_tablas",
             ("previsto", "contado", "esperado")),
            ("compara los grupos a la vez en nota, asistencia y satisfacción, sin comparar solo la nota media", "variante_manova",
             ("solo",)),
            ("sin comparar solo la nota media, compara los grupos a la vez en nota, asistencia y satisfacción", "variante_manova",
             ("solo",)),
            ("compara los grupos en la nota media, sin mirar varias medidas a la vez", "comparar_grupos",
             ("varias", "manova")),
            ("sin mirar varias medidas a la vez, compara los grupos en la nota media", "comparar_grupos",
             ("varias", "manova")),
            ("comprueba si el termómetro nuevo y el de referencia concuerdan midiendo lo mismo, sin comparar la media contra una referencia", "variante_bland_altman",
             ("referencia", "muestra")),
            ("sin comparar la media contra una referencia, comprueba si el termómetro nuevo y el de referencia concuerdan midiendo lo mismo", "variante_bland_altman",
             ("referencia", "muestra")),
            ("compara la media de la muestra contra el valor de referencia, sin comprobar si dos métodos concuerdan midiendo lo mismo", "variante_una_muestra",
             ("concuerdan", "métodos")),
            ("sin comprobar si dos métodos concuerdan midiendo lo mismo, compara la media de la muestra contra el valor de referencia", "variante_una_muestra",
             ("concuerdan", "métodos")),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_47 = [
("genera todas las combinaciones posibles de marca y modelo para saber qué variantes deberían existir","trabajo","generar_esperadas"),
("monta cada color con cada talla para ver qué combinaciones faltan","trabajo","generar_esperadas"),
("crea todos los cruces posibles de sede y turno que deberían estar en la tabla","trabajo","generar_esperadas"),
("resume la columna de precios con su media y su dispersión","r","descriptivos"),
("compara la conversión de la versión A con la versión B","r","variante_ab"),
("qué filas no tienen pareja en la otra tabla","trabajo","filas_sin_pareja"),
("crea todas las combinaciones posibles de color y talla, sin resumir la columna de precios","trabajo","generar_esperadas"),
("sin resumir la columna de precios, crea todas las combinaciones posibles de color y talla","trabajo","generar_esperadas"),
("resume la columna de precios con su dispersión, sin crear las combinaciones posibles de color y talla","r","descriptivos"),
("sin crear las combinaciones posibles de color y talla, resume la columna de precios con su dispersión","r","descriptivos"),
("añade un campo llamado almacén con «norte» puesto en cada registro","trabajo","columna_valor_fijo"),
("agrega una columna nueva con el mismo texto en todas las filas","trabajo","columna_valor_fijo"),
("pon una columna llamada campaña con «verano» repetido en cada línea","trabajo","columna_valor_fijo"),
("renombra la columna origen a procedencia","trabajo","seleccionar_renombrar"),
("crea una columna con el total de cada fila sumando base e IVA","trabajo","calculadora"),
("añade una columna llamada origen con «feria» en cada fila, sin renombrar las columnas que ya tengo","trabajo","columna_valor_fijo"),
("sin renombrar las columnas que ya tengo, añade una columna llamada origen con «feria» en cada fila","trabajo","columna_valor_fijo"),
("renombra la columna origen a procedencia, sin añadir una columna con valor fijo en cada fila","trabajo","seleccionar_renombrar"),
("sin añadir una columna con valor fijo en cada fila, renombra la columna origen a procedencia","trabajo","seleccionar_renombrar"),
("deja solo las columnas de fecha y cliente, en ese orden","trabajo","seleccionar_renombrar"),
("muestra únicamente nombre, teléfono y correo con títulos más claros","trabajo","seleccionar_renombrar"),
("quédate solo con los campos producto, precio y cantidad en ese orden y con nombres nuevos","trabajo","seleccionar_renombrar"),
("deja solo las reservas confirmadas de mañana con pago recibido","trabajo","filtrar"),
("ordena las filas por fecha de la más antigua a la más reciente","trabajo","ordenar"),
("conserva solo fecha, cliente e importe en ese orden, sin filtrar las filas por fecha","trabajo","seleccionar_renombrar"),
("sin filtrar las filas por fecha, conserva solo fecha, cliente e importe en ese orden","trabajo","seleccionar_renombrar"),
("filtra las filas de mañana, sin quedarte solo con las columnas fecha e importe","trabajo","filtrar"),
("sin quedarte solo con las columnas fecha e importe, filtra las filas de mañana","trabajo","filtrar"),
("cuánto se recaudó por mostrador en total","trabajo","agrupar_resumir"),
("cuánto se cobró por terminal en total este mes","trabajo","agrupar_resumir"),
("total de ventas por caja registradora","trabajo","agrupar_resumir"),
("compara lo esperado en caja con lo contado y mira el descuadre","r","comparar_cantidades"),
("qué porcentaje de lo ingresado representa cada sede","r","agrupar_resumir"),
("cuánto se ingresó por caja registradora en total, sin comparar lo esperado con lo contado","trabajo","agrupar_resumir"),
("sin comparar lo esperado con lo contado, cuánto se ingresó por caja registradora en total","trabajo","agrupar_resumir"),
("compara lo esperado en caja con lo contado, sin sumar lo ingresado por caja registradora","r","comparar_cantidades"),
("sin sumar lo ingresado por caja registradora, compara lo esperado en caja con lo contado","r","comparar_cantidades"),
("cuántas veces sale cada provincia y qué porcentaje del total representa","r","frecuencias"),
("cuenta cuántas veces se repite cada estado y su proporción sobre el total","r","frecuencias"),
("qué porcentaje del total representa cada canal y cuántas veces aparece","r","frecuencias"),
("suma el importe por canal y qué porcentaje del total representa cada canal","r","agrupar_resumir"),
("calcula en cada fila qué porcentaje es el descuento sobre el precio","trabajo","calculadora"),
("cuántas veces aparece cada canal y qué porcentaje del total representa, sin sumar el importe por canal","r","frecuencias"),
("sin sumar el importe por canal, cuántas veces aparece cada canal y qué porcentaje del total representa","r","frecuencias"),
("suma el importe por canal y qué porcentaje del total representa cada canal, sin contar cuántas veces aparece cada uno","r","agrupar_resumir"),
("sin contar cuántas veces aparece cada uno, suma el importe por canal y qué porcentaje del total representa cada canal","r","agrupar_resumir"),
("muestra quién está conectado con quién en la red de proveedores y con qué intensidad","r","red_relaciones"),
("mide la red de colaboración entre equipos y la fuerza de cada enlace","r","red_relaciones"),
("enseña los nodos y enlaces de la red de personas y su centralidad","r","red_relaciones"),
("calcula los niveles y totales de la jerarquía de categorías","r","organigrama_categorias"),
("mide la relación entre el precio y las ventas, si suben a la vez","r","correlacion"),
("enseña quién colabora con quién en la red de equipos y con qué fuerza, sin calcular los niveles de la jerarquía","r","red_relaciones"),
("sin calcular los niveles de la jerarquía, enseña quién colabora con quién en la red de equipos y con qué fuerza","r","red_relaciones"),
("calcula los niveles y totales de la jerarquía de categorías, sin medir la red de equipos","r","organigrama_categorias"),
("sin medir la red de equipos, calcula los niveles y totales de la jerarquía de categorías","r","organigrama_categorias"),
("divide el gasto total entre las piezas de cada fila para obtener el gasto por pieza","trabajo","calculadora"),
("en cada renglón calcula el total sumando base, envío y seguro","trabajo","calculadora"),
]


def test_frases_aterriza_por_oficio_16():
    assert len(FRASES_47) == 57
    for tarea, banco, pieza in FRASES_47:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ("crea todas las combinaciones posibles de color y talla, sin resumir la columna de precios", "generar_esperadas",
             ("resumir", "columna")),
            ("sin resumir la columna de precios, crea todas las combinaciones posibles de color y talla", "generar_esperadas",
             ("resumir", "columna")),
            ("resume la columna de precios con su dispersión, sin crear las combinaciones posibles de color y talla", "descriptivos",
             ("combinaciones", "esperadas")),
            ("sin crear las combinaciones posibles de color y talla, resume la columna de precios con su dispersión", "descriptivos",
             ("combinaciones", "esperadas")),
            ("añade una columna llamada origen con «feria» en cada fila, sin renombrar las columnas que ya tengo", "columna_valor_fijo",
             ("renombrar", "seleccionar")),
            ("sin renombrar las columnas que ya tengo, añade una columna llamada origen con «feria» en cada fila", "columna_valor_fijo",
             ("renombrar", "seleccionar")),
            ("renombra la columna origen a procedencia, sin añadir una columna con valor fijo en cada fila", "seleccionar_renombrar",
             ("fijo",)),
            ("sin añadir una columna con valor fijo en cada fila, renombra la columna origen a procedencia", "seleccionar_renombrar",
             ("fijo",)),
            ("conserva solo fecha, cliente e importe en ese orden, sin filtrar las filas por fecha", "seleccionar_renombrar",
             ("filtrar", "filas")),
            ("sin filtrar las filas por fecha, conserva solo fecha, cliente e importe en ese orden", "seleccionar_renombrar",
             ("filtrar", "filas")),
            ("filtra las filas de mañana, sin quedarte solo con las columnas fecha e importe", "filtrar",
             ("columnas", "renombrar")),
            ("sin quedarte solo con las columnas fecha e importe, filtra las filas de mañana", "filtrar",
             ("columnas", "renombrar")),
            ("cuánto se ingresó por caja registradora en total, sin comparar lo esperado con lo contado", "agrupar_resumir",
             ("esperado", "contado")),
            ("sin comparar lo esperado con lo contado, cuánto se ingresó por caja registradora en total", "agrupar_resumir",
             ("esperado", "contado")),
            ("compara lo esperado en caja con lo contado, sin sumar lo ingresado por caja registradora", "comparar_cantidades",
             ("agrupar",)),
            ("sin sumar lo ingresado por caja registradora, compara lo esperado en caja con lo contado", "comparar_cantidades",
             ("agrupar",)),
            ("cuántas veces aparece cada canal y qué porcentaje del total representa, sin sumar el importe por canal", "frecuencias",
             ("agrupar", "cálculo")),
            ("sin sumar el importe por canal, cuántas veces aparece cada canal y qué porcentaje del total representa", "frecuencias",
             ("agrupar", "cálculo")),
            ("suma el importe por canal y qué porcentaje del total representa cada canal, sin contar cuántas veces aparece cada uno", "agrupar_resumir",
             ("contar valores", "proporciones")),
            ("sin contar cuántas veces aparece cada uno, suma el importe por canal y qué porcentaje del total representa cada canal", "agrupar_resumir",
             ("contar valores", "proporciones")),
            ("enseña quién colabora con quién en la red de equipos y con qué fuerza, sin calcular los niveles de la jerarquía", "red_relaciones",
             ("jerarquía", "niveles")),
            ("sin calcular los niveles de la jerarquía, enseña quién colabora con quién en la red de equipos y con qué fuerza", "red_relaciones",
             ("jerarquía", "niveles")),
            ("calcula los niveles y totales de la jerarquía de categorías, sin medir la red de equipos", "organigrama_categorias",
             ("red", "relaciones")),
            ("sin medir la red de equipos, calcula los niveles y totales de la jerarquía de categorías", "organigrama_categorias",
             ("red", "relaciones")),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea

# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos
# ordenes.
FRASES_48 = [
    ('elimina los registros a los que les falta el correo obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('quita las líneas sin teléfono obligatorio del listado', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aparta las fichas sin dirección obligatoria', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis normas: ninguna factura supera los 60 días y cada proveedor debe estar en mi lista aprobada', 'trabajo', 'comprobar_calidad'),
    ('pon «sin asignar» donde la casilla de ciudad esté en blanco', 'trabajo', 'rellenar_vacios'),
    ('retira los renglones completamente en blanco del listado de socios', 'trabajo', 'quitar_filas_vacias'),
    ('descarta las fichas a las que les falta el NIF, sin aplicar mis normas de calidad', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin aplicar mis normas de calidad, descarta las fichas a las que les falta el NIF', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis normas de calidad, sin descartar las fichas a las que les falta el NIF', 'trabajo', 'comprobar_calidad'),
    ('sin descartar las fichas a las que les falta el NIF, aplica mis normas de calidad', 'trabajo', 'comprobar_calidad'),
    ('combina los resultados de varios estudios en un efecto conjunto ponderando el peso de cada estudio', 'r', 'meta_analisis'),
    ('junta los estudios sobre la misma vacuna en un efecto común según la precisión de cada uno', 'r', 'meta_analisis'),
    ('qué dicen varios estudios juntos sobre el tratamiento', 'r', 'meta_analisis'),
    ('repite estos pasos por cada sede al cerrar el mes', 'trabajo', 'repetir_por_cada'),
    ('fusiona los estudios en un efecto común ponderando su precisión, sin repetir pasos por cada sede', 'r', 'meta_analisis'),
    ('sin repetir pasos por cada sede, fusiona los estudios en un efecto común ponderando su precisión', 'r', 'meta_analisis'),
    ('repite estos pasos por cada sede, sin fusionar los estudios en un efecto común', 'trabajo', 'repetir_por_cada'),
    ('sin fusionar los estudios en un efecto común, repite estos pasos por cada sede', 'trabajo', 'repetir_por_cada'),
    ('compara los grupos considerando juntas la nota, la asistencia y la satisfacción', 'r', 'variante_manova'),
    ('diferencias entre grupos mirando a la vez ventas, visitas y satisfacción', 'r', 'variante_manova'),
    ('la diferencia entre grupos en las ventas del trimestre', 'r', 'comparar_grupos'),
    ('compara los grupos teniendo en cuenta la edad inicial de cada persona', 'r', 'variante_ancova'),
    ('diferencias entre grupos considerando juntas ventas, visitas y satisfacción, sin comparar solo las ventas', 'r', 'variante_manova'),
    ('sin comparar solo las ventas, diferencias entre grupos considerando juntas ventas, visitas y satisfacción', 'r', 'variante_manova'),
    ('compara los grupos en las ventas, sin considerar juntas las demás medidas', 'r', 'comparar_grupos'),
    ('sin considerar juntas las demás medidas, compara los grupos en las ventas', 'r', 'comparar_grupos'),
    ('acuerdo entre el termómetro nuevo y el viejo midiendo lo mismo, diferencia contra su promedio', 'r', 'variante_bland_altman'),
    ('concordancia entre dos aparatos que miden lo mismo, con la diferencia contra su media', 'r', 'variante_bland_altman'),
    ('acuerdo entre los jueces que puntúan cada trabajo', 'r', 'variante_icc'),
    ('ordena los productos de mayor a menor precio', 'trabajo', 'ordenar'),
    ('acuerdo entre la báscula nueva y la vieja midiendo lo mismo, sin ordenar las mediciones', 'r', 'variante_bland_altman'),
    ('sin ordenar las mediciones, acuerdo entre la báscula nueva y la vieja midiendo lo mismo', 'r', 'variante_bland_altman'),
    ('ordena las mediciones por fecha, sin medir el acuerdo entre la báscula nueva y la vieja', 'trabajo', 'ordenar'),
    ('sin medir el acuerdo entre la báscula nueva y la vieja, ordena las mediciones por fecha', 'trabajo', 'ordenar'),
    ('en cada tienda, qué parte de cada cien euros vendidos se va en personal', 'r', 'agrupar_resumir'),
    ('en cada sede, cuánto de cada cien euros ingresados se destina a alquiler', 'r', 'agrupar_resumir'),
    ('cuántas veces aparece cada canal y qué porcentaje del total representa', 'r', 'frecuencias'),
    ('calcula en cada fila qué porcentaje es el descuento sobre el precio', 'trabajo', 'calculadora'),
    ('en cada local, qué parte de cada cien euros ingresados se va en alquiler, sin contar cuántas veces aparece cada canal', 'r', 'agrupar_resumir'),
    ('sin contar cuántas veces aparece cada canal, en cada local, qué parte de cada cien euros ingresados se va en alquiler', 'r', 'agrupar_resumir'),
    ('cuenta cuántas veces aparece cada canal y su porcentaje del total, sin calcular qué parte de cada cien euros ingresados se va en alquiler en cada local', 'r', 'frecuencias'),
    ('sin calcular qué parte de cada cien euros ingresados se va en alquiler en cada local, cuenta cuántas veces aparece cada canal y su porcentaje del total', 'r', 'frecuencias'),
    ('comprueba el formato de cada código postal, sin aplicar mis normas de calidad', 'trabajo', 'comprobar_datos'),
    ('sin aplicar mis normas de calidad, comprueba el formato de cada código postal', 'trabajo', 'comprobar_datos'),
    ('revisa el patrón de cada referencia, sin reglas de calidad', 'trabajo', 'comprobar_datos'),
    ('comprueba que cada código postal tenga cinco dígitos', 'trabajo', 'comprobar_datos'),
    ('aplica mis normas de calidad con su tope y su lista permitida', 'trabajo', 'comprobar_calidad'),
    ('aplica mis normas de calidad, sin comprobar la forma de cada matrícula', 'trabajo', 'comprobar_calidad'),
    ('sin comprobar la forma de cada matrícula, aplica mis normas de calidad', 'trabajo', 'comprobar_calidad'),
    ('calcula en cada fila el precio sumando un 10 por ciento sobre el coste', 'trabajo', 'calculadora'),
    ('en cada línea calcula el importe restando el descuento sobre el precio', 'trabajo', 'calculadora'),
    ('fila a fila añade un recargo del 15 por ciento sobre el coste para sacar el precio', 'trabajo', 'calculadora'),
    ('suma el importe por canal y qué porcentaje del total representa cada canal', 'r', 'agrupar_resumir'),
    ('añade una columna llamada origen con «feria» escrito en cada fila', 'trabajo', 'columna_valor_fijo'),
    ('calcula fila a fila el precio añadiendo un porcentaje sobre el coste, sin sumar el importe por canal', 'trabajo', 'calculadora'),
    ('sin sumar el importe por canal, calcula fila a fila el precio añadiendo un porcentaje sobre el coste', 'trabajo', 'calculadora'),
    ('suma el importe por canal y qué porcentaje del total representa, sin calcular fila a fila el precio añadiendo un porcentaje sobre el coste', 'r', 'agrupar_resumir'),
    ('sin calcular fila a fila el precio añadiendo un porcentaje sobre el coste, suma el importe por canal y qué porcentaje del total representa', 'r', 'agrupar_resumir'),
]


def test_frases_aterriza_por_oficio_17():
    assert len(FRASES_48) == 58
    for tarea, banco, pieza in FRASES_48:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('descarta las fichas a las que les falta el NIF, sin aplicar mis normas de calidad', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'normas')),
            ('sin aplicar mis normas de calidad, descarta las fichas a las que les falta el NIF', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'normas')),
            ('aplica mis normas de calidad, sin descartar las fichas a las que les falta el NIF', 'comprobar_calidad',
             ('incompletas',)),
            ('sin descartar las fichas a las que les falta el NIF, aplica mis normas de calidad', 'comprobar_calidad',
             ('incompletas',)),
            ('fusiona los estudios en un efecto común ponderando su precisión, sin repetir pasos por cada sede', 'meta_analisis',
             ('repetir',)),
            ('sin repetir pasos por cada sede, fusiona los estudios en un efecto común ponderando su precisión', 'meta_analisis',
             ('repetir',)),
            ('repite estos pasos por cada sede, sin fusionar los estudios en un efecto común', 'repetir_por_cada',
             ('estudios',)),
            ('sin fusionar los estudios en un efecto común, repite estos pasos por cada sede', 'repetir_por_cada',
             ('estudios',)),
            ('diferencias entre grupos considerando juntas ventas, visitas y satisfacción, sin comparar solo las ventas', 'variante_manova',
             ()),
            ('compara los grupos en las ventas, sin considerar juntas las demás medidas', 'comparar_grupos',
             ('varias medidas', 'manova')),
            ('sin considerar juntas las demás medidas, compara los grupos en las ventas', 'comparar_grupos',
             ('varias medidas', 'manova')),
            ('acuerdo entre la báscula nueva y la vieja midiendo lo mismo, sin ordenar las mediciones', 'variante_bland_altman',
             ('ordenar',)),
            ('sin ordenar las mediciones, acuerdo entre la báscula nueva y la vieja midiendo lo mismo', 'variante_bland_altman',
             ('ordenar',)),
            ('ordena las mediciones por fecha, sin medir el acuerdo entre la báscula nueva y la vieja', 'ordenar',
             ('concuerdan', 'métodos')),
            ('sin medir el acuerdo entre la báscula nueva y la vieja, ordena las mediciones por fecha', 'ordenar',
             ('concuerdan', 'métodos')),
            ('en cada local, qué parte de cada cien euros ingresados se va en alquiler, sin contar cuántas veces aparece cada canal', 'agrupar_resumir',
             ('contar valores', 'proporciones')),
            ('sin contar cuántas veces aparece cada canal, en cada local, qué parte de cada cien euros ingresados se va en alquiler', 'agrupar_resumir',
             ('contar valores', 'proporciones')),
            ('cuenta cuántas veces aparece cada canal y su porcentaje del total, sin calcular qué parte de cada cien euros ingresados se va en alquiler en cada local', 'frecuencias',
             ('agrupar', 'cálculo')),
            ('sin calcular qué parte de cada cien euros ingresados se va en alquiler en cada local, cuenta cuántas veces aparece cada canal y su porcentaje del total', 'frecuencias',
             ('agrupar', 'cálculo')),
            ('comprueba el formato de cada código postal, sin aplicar mis normas de calidad', 'comprobar_datos',
             ('calidad', 'normas')),
            ('sin aplicar mis normas de calidad, comprueba el formato de cada código postal', 'comprobar_datos',
             ('calidad', 'normas')),
            ('aplica mis normas de calidad, sin comprobar la forma de cada matrícula', 'comprobar_calidad',
             ()),
            ('calcula fila a fila el precio añadiendo un porcentaje sobre el coste, sin sumar el importe por canal', 'calculadora',
             ('agrupar',)),
            ('sin sumar el importe por canal, calcula fila a fila el precio añadiendo un porcentaje sobre el coste', 'calculadora',
             ('agrupar',)),
            ('suma el importe por canal y qué porcentaje del total representa, sin calcular fila a fila el precio añadiendo un porcentaje sobre el coste', 'agrupar_resumir',
             ('calculadora',)),
            ('sin calcular fila a fila el precio añadiendo un porcentaje sobre el coste, suma el importe por canal y qué porcentaje del total representa', 'agrupar_resumir',
             ('calculadora',)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea

# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos
# ordenes.
FRASES_49 = [
    ('retira los pedidos donde falta la dirección de entrega obligatoria', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('elimina las reservas cuando falta el nombre o el teléfono', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta las altas sin correo obligatorio del listado', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis normas: ninguna factura pasa de 60 días y cada proveedor debe estar en mi lista aprobada', 'trabajo', 'comprobar_calidad'),
    ('pon «sin asignar» donde la casilla de ciudad esté en blanco', 'trabajo', 'rellenar_vacios'),
    ('retira los renglones completamente en blanco del listado de socios', 'trabajo', 'quitar_filas_vacias'),
    ('aparta las solicitudes donde falta el correo, sin aplicar mis reglas de calidad', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin aplicar mis reglas de calidad, aparta las solicitudes donde falta el correo', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis reglas de calidad, sin apartar las solicitudes donde falta el correo', 'trabajo', 'comprobar_calidad'),
    ('sin apartar las solicitudes donde falta el correo, aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('comprueba mis reglas: ningún precio supera el tope y cada canal debe estar en la lista permitida', 'trabajo', 'comprobar_calidad'),
    ('revisa mis normas con su límite y mi lista autorizada de proveedores', 'trabajo', 'comprobar_calidad'),
    ('aplica la regla: si el importe pasa de 100, marca «alto» en una columna nueva', 'trabajo', 'columna_segun_condicion'),
    ('predice con reglas sí/no quién comprará el mes que viene', 'r', 'arbol_decision'),
    ('comprueba la forma de cada matrícula', 'trabajo', 'comprobar_datos'),
    ('aplica mis reglas con su tope, sin comprobar la forma de cada matrícula', 'trabajo', 'comprobar_calidad'),
    ('sin comprobar la forma de cada matrícula, aplica mis reglas con su tope', 'trabajo', 'comprobar_calidad'),
    ('comprueba la forma de cada matrícula, sin aplicar mis reglas con su tope', 'trabajo', 'comprobar_datos'),
    ('sin aplicar mis reglas con su tope, comprueba la forma de cada matrícula', 'trabajo', 'comprobar_datos'),
    ('cuánto se vendió por cada tienda el fin de semana', 'trabajo', 'agrupar_resumir'),
    ('cuánto se facturó por cada sede en marzo', 'trabajo', 'agrupar_resumir'),
    ('cuánta venta se cobró por cada caja el sábado', 'trabajo', 'agrupar_resumir'),
    ('repite estos pasos por cada sede al cerrar el mes', 'trabajo', 'repetir_por_cada'),
    ('cuánto se ingresó por cada sede y qué porcentaje del total representa', 'r', 'agrupar_resumir'),
    ('la media de lo ingresado por cada sede', 'r', 'agrupar_resumir'),
    ('cuántas veces aparece cada canal y qué porcentaje del total representa', 'r', 'frecuencias'),
    ('cuánto se ingresó por cada caja, sin repetir pasos por cada sede', 'trabajo', 'agrupar_resumir'),
    ('sin repetir pasos por cada sede, cuánto se ingresó por cada caja', 'trabajo', 'agrupar_resumir'),
    ('repite estos pasos por cada sede, sin sumar lo ingresado por cada caja', 'trabajo', 'repetir_por_cada'),
    ('sin sumar lo ingresado por cada caja, repite estos pasos por cada sede', 'trabajo', 'repetir_por_cada'),
    ('calcula el coste de cada plato combinando elaboraciones que a su vez se elaboran con otros ingredientes', 'r', 'coste_receta_producto'),
    ('saca el coste de cada producto sumando componentes que llevan otros componentes dentro', 'r', 'coste_receta_producto'),
    ('coste de cada menú juntando preparaciones que a su vez se hacen con otras preparaciones', 'r', 'coste_receta_producto'),
    ('resume muchas columnas de la encuesta en pocos componentes que recojan la variación', 'r', 'pca'),
    ('calcula los niveles y totales de la jerarquía de categorías', 'r', 'organigrama_categorias'),
    ('qué hay que comprar descontando lo que ya hay en almacén para fabricar', 'r', 'necesidades_fabricar_comprar'),
    ('suma el coste por sede de este mes', 'trabajo', 'agrupar_resumir'),
    ('calcula el coste de cada producto combinando componentes que se fabrican con otros, sin resumir columnas en componentes', 'r', 'coste_receta_producto'),
    ('sin resumir columnas en componentes, calcula el coste de cada producto combinando componentes que se fabrican con otros', 'r', 'coste_receta_producto'),
    ('resume las columnas en componentes que recojan la variación, sin calcular el coste de cada producto', 'r', 'pca'),
    ('sin calcular el coste de cada producto, resume las columnas en componentes que recojan la variación', 'r', 'pca'),
    ('calcula fila a fila el precio añadiendo un 21 por ciento sobre el coste', 'trabajo', 'calculadora'),
    ('margen por cada euro vendido en cada producto', 'trabajo', 'calculadora'),
]


def test_frases_aterriza_por_oficio_18():
    assert len(FRASES_49) == 43
    for tarea, banco, pieza in FRASES_49:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('aparta las solicitudes donde falta el correo, sin aplicar mis reglas de calidad', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'reglas')),
            ('sin aplicar mis reglas de calidad, aparta las solicitudes donde falta el correo', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'reglas')),
            ('aplica mis reglas de calidad, sin apartar las solicitudes donde falta el correo', 'comprobar_calidad',
             ('incompletas',)),
            ('sin apartar las solicitudes donde falta el correo, aplica mis reglas de calidad', 'comprobar_calidad',
             ('incompletas',)),
            ('aplica mis reglas con su tope, sin comprobar la forma de cada matrícula', 'comprobar_calidad',
             ('forma', 'matrícula')),
            ('sin comprobar la forma de cada matrícula, aplica mis reglas con su tope', 'comprobar_calidad',
             ('forma', 'matrícula')),
            ('comprueba la forma de cada matrícula, sin aplicar mis reglas con su tope', 'comprobar_datos',
             ('calidad', 'reglas')),
            ('sin aplicar mis reglas con su tope, comprueba la forma de cada matrícula', 'comprobar_datos',
             ('calidad', 'reglas')),
            ('cuánto se ingresó por cada caja, sin repetir pasos por cada sede', 'agrupar_resumir',
             ('repetir', 'pasos')),
            ('sin repetir pasos por cada sede, cuánto se ingresó por cada caja', 'agrupar_resumir',
             ('repetir', 'pasos')),
            ('repite estos pasos por cada sede, sin sumar lo ingresado por cada caja', 'repetir_por_cada',
             ('agrupar',)),
            ('sin sumar lo ingresado por cada caja, repite estos pasos por cada sede', 'repetir_por_cada',
             ('agrupar',)),
            ('calcula el coste de cada producto combinando componentes que se fabrican con otros, sin resumir columnas en componentes', 'coste_receta_producto',
             ('pca', 'columnas')),
            ('sin resumir columnas en componentes, calcula el coste de cada producto combinando componentes que se fabrican con otros', 'coste_receta_producto',
             ('pca', 'columnas')),
            ('resume las columnas en componentes que recojan la variación, sin calcular el coste de cada producto', 'pca',
             ('coste', 'receta')),
            ('sin calcular el coste de cada producto, resume las columnas en componentes que recojan la variación', 'pca',
             ('coste', 'receta')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea

# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos
# ordenes.
FRASES_50 = [
    ('aparta los expedientes a los que les falta la firma obligatoria', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('elimina los formularios donde falta el correo o el teléfono', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('descarta las solicitudes sin DNI obligatorio del listado', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis reglas con su tope y su lista autorizada', 'trabajo', 'comprobar_calidad'),
    ('pon «sin asignar» donde la casilla de ciudad esté en blanco', 'trabajo', 'rellenar_vacios'),
    ('retira los renglones completamente en blanco del listado de socios', 'trabajo', 'quitar_filas_vacias'),
    ('avísame si falta un dato obligatorio según mis normas', 'trabajo', 'comprobar_calidad'),
    ('aparta los formularios a los que les falta el correo, sin aplicar mis reglas de calidad', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin aplicar mis reglas de calidad, aparta los formularios a los que les falta el correo', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('aplica mis reglas de calidad, sin apartar los formularios a los que les falta el correo', 'trabajo', 'comprobar_calidad'),
    ('sin apartar los formularios a los que les falta el correo, aplica mis reglas de calidad', 'trabajo', 'comprobar_calidad'),
    ('cuáles clientes no tienen su pago correspondiente en la otra lista', 'trabajo', 'filas_sin_pareja'),
    ('qué facturas no aparecen en la otra tabla de cobros', 'trabajo', 'filas_sin_pareja'),
    ('dime qué pedidos quedan sin su albarán en la otra hoja', 'trabajo', 'filas_sin_pareja'),
    ('trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('une las dos tablas por el código de cliente', 'trabajo', 'unir_tablas'),
    ('busca nombres parecidos en la otra tabla', 'r', 'buscar_parecidos'),
    ('qué pedidos no tienen su factura en la otra tabla, sin traer el nombre del cliente desde la otra tabla', 'trabajo', 'filas_sin_pareja'),
    ('sin traer el nombre del cliente desde la otra tabla, qué pedidos no tienen su factura en la otra tabla', 'trabajo', 'filas_sin_pareja'),
    ('trae el nombre del cliente desde la otra tabla, sin buscar qué pedidos no tienen su factura en la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('sin buscar qué pedidos no tienen su factura en la otra tabla, trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('vuelca cada campo en la columna correspondiente de la plantilla según el mapa que te paso', 'trabajo', 'mapear'),
    ('traslada cada dato al campo equivalente del formato destino según la correspondencia', 'trabajo', 'mapear'),
    ('pasa cada columna a la columna equivalente de mi plantilla nueva según la correspondencia', 'trabajo', 'mapear'),
    ('comprueba si los dos grupos son equivalentes dentro de un margen', 'r', 'variante_tost'),
    ('renombra las columnas con títulos claros', 'trabajo', 'seleccionar_renombrar'),
    ('apila las tablas de enero y febrero', 'trabajo', 'apilar'),
    ('pasa las columnas a filas', 'trabajo', 'columnas_a_filas'),
    ('pasa cada dato a la columna equivalente de la plantilla según la correspondencia, sin comprobar si los grupos son equivalentes', 'trabajo', 'mapear'),
    ('sin comprobar si los grupos son equivalentes, pasa cada dato a la columna equivalente de la plantilla según la correspondencia', 'trabajo', 'mapear'),
    ('comprueba si los dos grupos son equivalentes dentro de un margen, sin pasar cada dato a la columna equivalente de la plantilla', 'r', 'variante_tost'),
    ('sin pasar cada dato a la columna equivalente de la plantilla, comprueba si los dos grupos son equivalentes dentro de un margen', 'r', 'variante_tost'),
    ('divide entre mil los valores de la columna de importe y déjalos en la misma columna', 'trabajo', 'modificar_valor'),
    ('suma dos a los valores del campo de puntos guardándolos en el mismo campo', 'trabajo', 'modificar_valor'),
    ('multiplica por 100 los valores de la columna de tanto por uno en la misma columna', 'trabajo', 'modificar_valor'),
    ('crea una columna nueva multiplicando el precio por la cantidad en cada fila', 'trabajo', 'calculadora'),
    ('convierte los kilómetros a millas', 'trabajo', 'convertir_unidades'),
    ('redondea los importes a dos decimales', 'trabajo', 'redondear'),
    ('corrige solo esta celda concreta del precio', 'trabajo', 'modificar_unico_valor'),
    ('multiplica por cien los valores de la columna de proporción en la misma columna, sin crear una columna nueva', 'trabajo', 'modificar_valor'),
    ('sin crear una columna nueva, multiplica por cien los valores de la columna de proporción en la misma columna', 'trabajo', 'modificar_valor'),
    ('crea una columna nueva multiplicando el precio por la cantidad, sin multiplicar los valores en la misma columna', 'trabajo', 'calculadora'),
    ('sin multiplicar los valores en la misma columna, crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('distribuye el coste total de la nave entre los centros según la superficie de cada uno', 'r', 'repartir_total'),
    ('prorratea el importe común entre los clientes en proporción a las ventas de cada uno', 'r', 'repartir_total'),
    ('reparte el gasto total entre las sedes según las horas de cada una', 'r', 'repartir_total'),
    ('cuántas veces aparece cada canal y qué porcentaje del total representa', 'r', 'frecuencias'),
    ('segmenta los clientes en grupos según su parecido', 'r', 'clustering'),
    ('en cada local, qué parte de cada cien euros ingresados se va en alquiler', 'r', 'agrupar_resumir'),
    ('suma el gasto por sede de este mes', 'trabajo', 'agrupar_resumir'),
    ('reparte el gasto total entre los pedidos según el peso de cada uno, sin contar cuántas veces aparece cada canal', 'r', 'repartir_total'),
    ('sin contar cuántas veces aparece cada canal, reparte el gasto total entre los pedidos según el peso de cada uno', 'r', 'repartir_total'),
    ('cuenta cuántas veces aparece cada canal y su porcentaje del total, sin repartir el gasto total según el peso', 'r', 'frecuencias'),
    ('sin repartir el gasto total según el peso, cuenta cuántas veces aparece cada canal y su porcentaje del total', 'r', 'frecuencias'),
    ('contrasta las existencias que debería haber según el sistema con las contadas en el almacén', 'r', 'comparar_cantidades'),
    ('compara el saldo esperado con el saldo real de cada cuenta', 'r', 'comparar_cantidades'),
    ('compara lo que dice el sistema que hay con lo observado en la estantería', 'r', 'comparar_cantidades'),
    ('compara las ventas entre las dos sedes', 'r', 'comparar_grupos'),
    ('la diferencia entre grupos en las ventas del trimestre', 'r', 'comparar_grupos'),
    ('haz el arqueo de caja comparando lo esperado con lo contado', 'r', 'comparar_cantidades'),
    ('compara el stock que debería haber con el contado, sin comparar las ventas entre las dos sedes', 'r', 'comparar_cantidades'),
    ('sin comparar las ventas entre las dos sedes, compara el stock que debería haber con el contado', 'r', 'comparar_cantidades'),
    ('compara las ventas entre las dos sedes, sin comparar lo esperado con lo contado', 'r', 'comparar_grupos'),
    ('sin comparar lo esperado con lo contado, compara las ventas entre las dos sedes', 'r', 'comparar_grupos'),
    ('lleva la lista de ventas a la mesa para empezar a calcular', 'r', 'elegir_tabla'),
    ('pon la tabla de clientes en la mesa del banco R', 'r', 'elegir_tabla'),
    ('elige la tabla de pedidos para calcular en la mesa', 'r', 'elegir_tabla'),
    ('trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('une las dos tablas por el código de cliente', 'trabajo', 'unir_tablas'),
    ('trae la tabla de pedidos a la mesa para calcular, sin traer el nombre del cliente desde la otra tabla', 'r', 'elegir_tabla'),
    ('sin traer el nombre del cliente desde la otra tabla, trae la tabla de pedidos a la mesa para calcular', 'r', 'elegir_tabla'),
    ('trae el nombre del cliente desde la otra tabla, sin traer la tabla de pedidos a la mesa', 'trabajo', 'buscar_en_otra'),
    ('sin traer la tabla de pedidos a la mesa, trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('mide la diferencia entre grupos con criterio bayesiano', 'r', 'comodin_bayes'),
    ('compara el efecto entre grupos usando el factor de Bayes', 'r', 'comodin_bayes'),
    ('la diferencia entre grupos en las ventas del trimestre', 'r', 'comparar_grupos'),
    ('comprueba la equivalencia entre grupos con TOST', 'r', 'variante_tost'),
    ('compara más de dos grupos a la vez', 'r', 'variante_anova'),
    ('contrasta la diferencia entre grupos con un factor de Bayes, sin comparar solo las ventas entre sedes', 'r', 'comodin_bayes'),
    ('sin comparar solo las ventas entre sedes, contrasta la diferencia entre grupos con un factor de Bayes', 'r', 'comodin_bayes'),
    ('compara la diferencia entre grupos en las ventas, sin factor de Bayes', 'r', 'comparar_grupos'),
    ('sin factor de Bayes, compara la diferencia entre grupos en las ventas', 'r', 'comparar_grupos'),
    ('reemplaza «C/» por «Calle» en las direcciones', 'trabajo', 'buscar_reemplazar'),
    ('cambia «S.L.» por «Sociedad Limitada» en los nombres', 'trabajo', 'buscar_reemplazar'),
    ('sustituye «Avda.» por «Avenida» en todas las filas', 'trabajo', 'buscar_reemplazar'),
    ('cuenta qué palabras se repiten en los comentarios', 'r', 'palabras_repetidas'),
    ('donde no haya comercial asignado, escribe «sin asignar»', 'trabajo', 'rellenar_vacios'),
    ('cuánto vendí por sede', 'trabajo', 'agrupar_resumir'),
    ('el importe viene como texto, conviértelo en número', 'trabajo', 'cambiar_tipo'),
    ('sustituye «Avda.» por «Avenida», sin contar qué palabras se repiten', 'trabajo', 'buscar_reemplazar'),
    ('sin contar qué palabras se repiten, sustituye «Avda.» por «Avenida»', 'trabajo', 'buscar_reemplazar'),
    ('cuenta qué palabras se repiten en los comentarios, sin sustituir «Avda.» por «Avenida»', 'r', 'palabras_repetidas'),
    ('sin sustituir «Avda.» por «Avenida», cuenta qué palabras se repiten en los comentarios', 'r', 'palabras_repetidas'),
]


def test_frases_aterriza_por_oficio_19():
    assert len(FRASES_50) == 93
    for tarea, banco, pieza in FRASES_50:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('aparta los formularios a los que les falta el correo, sin aplicar mis reglas de calidad', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'reglas')),
            ('sin aplicar mis reglas de calidad, aparta los formularios a los que les falta el correo', 'quitar_filas_con_celdas_vacias',
             ('calidad', 'reglas')),
            ('aplica mis reglas de calidad, sin apartar los formularios a los que les falta el correo', 'comprobar_calidad',
             ('incompletas',)),
            ('sin apartar los formularios a los que les falta el correo, aplica mis reglas de calidad', 'comprobar_calidad',
             ('incompletas',)),
            ('qué pedidos no tienen su factura en la otra tabla, sin traer el nombre del cliente desde la otra tabla', 'filas_sin_pareja',
             ('buscar en otra',)),
            ('sin traer el nombre del cliente desde la otra tabla, qué pedidos no tienen su factura en la otra tabla', 'filas_sin_pareja',
             ('buscar en otra',)),
            ('trae el nombre del cliente desde la otra tabla, sin buscar qué pedidos no tienen su factura en la otra tabla', 'buscar_en_otra',
             ('sin pareja',)),
            ('sin buscar qué pedidos no tienen su factura en la otra tabla, trae el nombre del cliente desde la otra tabla', 'buscar_en_otra',
             ('sin pareja',)),
            ('pasa cada dato a la columna equivalente de la plantilla según la correspondencia, sin comprobar si los grupos son equivalentes', 'mapear',
             ('equivalencia', 'tost')),
            ('sin comprobar si los grupos son equivalentes, pasa cada dato a la columna equivalente de la plantilla según la correspondencia', 'mapear',
             ('equivalencia', 'tost')),
            ('comprueba si los dos grupos son equivalentes dentro de un margen, sin pasar cada dato a la columna equivalente de la plantilla', 'variante_tost',
             ('volcar', 'plantilla')),
            ('sin pasar cada dato a la columna equivalente de la plantilla, comprueba si los dos grupos son equivalentes dentro de un margen', 'variante_tost',
             ('volcar', 'plantilla')),
            ('multiplica por cien los valores de la columna de proporción en la misma columna, sin crear una columna nueva', 'modificar_valor',
             ('calculadora',)),
            ('sin crear una columna nueva, multiplica por cien los valores de la columna de proporción en la misma columna', 'modificar_valor',
             ('calculadora',)),
            ('crea una columna nueva multiplicando el precio por la cantidad, sin multiplicar los valores en la misma columna', 'calculadora',
             ('modificar valor',)),
            ('sin multiplicar los valores en la misma columna, crea una columna nueva multiplicando el precio por la cantidad', 'calculadora',
             ('modificar valor',)),
            ('reparte el gasto total entre los pedidos según el peso de cada uno, sin contar cuántas veces aparece cada canal', 'repartir_total',
             ('contar valores', 'proporciones')),
            ('sin contar cuántas veces aparece cada canal, reparte el gasto total entre los pedidos según el peso de cada uno', 'repartir_total',
             ('contar valores', 'proporciones')),
            ('cuenta cuántas veces aparece cada canal y su porcentaje del total, sin repartir el gasto total según el peso', 'frecuencias',
             ('repartir',)),
            ('sin repartir el gasto total según el peso, cuenta cuántas veces aparece cada canal y su porcentaje del total', 'frecuencias',
             ('repartir',)),
            ('compara el stock que debería haber con el contado, sin comparar las ventas entre las dos sedes', 'comparar_cantidades',
             ('grupos',)),
            ('sin comparar las ventas entre las dos sedes, compara el stock que debería haber con el contado', 'comparar_cantidades',
             ('grupos',)),
            ('compara las ventas entre las dos sedes, sin comparar lo esperado con lo contado', 'comparar_grupos',
             ('esperado', 'real')),
            ('sin comparar lo esperado con lo contado, compara las ventas entre las dos sedes', 'comparar_grupos',
             ('esperado', 'real')),
            ('trae la tabla de pedidos a la mesa para calcular, sin traer el nombre del cliente desde la otra tabla', 'elegir_tabla',
             ('buscar en otra',)),
            ('sin traer el nombre del cliente desde la otra tabla, trae la tabla de pedidos a la mesa para calcular', 'elegir_tabla',
             ('buscar en otra',)),
            ('trae el nombre del cliente desde la otra tabla, sin traer la tabla de pedidos a la mesa', 'buscar_en_otra',
             ('elegir tabla', 'mesa')),
            ('sin traer la tabla de pedidos a la mesa, trae el nombre del cliente desde la otra tabla', 'buscar_en_otra',
             ('elegir tabla', 'mesa')),
            ('contrasta la diferencia entre grupos con un factor de Bayes, sin comparar solo las ventas entre sedes', 'comodin_bayes',
             ('comparar grupos',)),
            ('sin comparar solo las ventas entre sedes, contrasta la diferencia entre grupos con un factor de Bayes', 'comodin_bayes',
             ('comparar grupos',)),
            ('compara la diferencia entre grupos en las ventas, sin factor de Bayes', 'comparar_grupos',
             ('bayes',)),
            ('sin factor de Bayes, compara la diferencia entre grupos en las ventas', 'comparar_grupos',
             ('bayes',)),
            ('sustituye «Avda.» por «Avenida», sin contar qué palabras se repiten', 'buscar_reemplazar',
             ('palabras', 'agrupar')),
            ('sin contar qué palabras se repiten, sustituye «Avda.» por «Avenida»', 'buscar_reemplazar',
             ('palabras', 'agrupar')),
            ('cuenta qué palabras se repiten en los comentarios, sin sustituir «Avda.» por «Avenida»', 'palabras_repetidas',
             ('reemplazar', 'avda')),
            ('sin sustituir «Avda.» por «Avenida», cuenta qué palabras se repiten en los comentarios', 'palabras_repetidas',
             ('reemplazar', 'avda')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la palabra
# suelta (repetidos iguales dejando una unica ficha,
# ensenar aparte las filas con datos erroneos sin
# eliminarlas, unir con los datos de la otra por el
# codigo que comparten, coste de fabricar sumando sus
# piezas, preguntas en factores latentes y mediciones
# que se repiten dentro de cada grupo). Variantes
# redactadas con otras palabras, con vecinos y
# negaciones en ambos ordenes.
FRASES_51 = [
    ('hay socios duplicados con todos los datos idénticos; conserva una sola ficha de cada uno', 'trabajo', 'quitar_duplicados'),
    ('clientes repetidos con la misma ficha repetida y todos los datos iguales, deja una única copia de cada uno', 'trabajo', 'quitar_duplicados'),
    ('deja una sola copia de cada cliente repetido con los datos idénticos, sin agrupar por sede', 'trabajo', 'quitar_duplicados'),
    ('sin agrupar por sede, deja una única ficha de cada cliente repetido con todos los datos iguales', 'trabajo', 'quitar_duplicados'),
    ('cuánto vendí por sede', 'trabajo', 'agrupar_resumir'),
    ('cuánto vendí por sede, sin dejar una única ficha de cada cliente repetido con todos los datos iguales', 'trabajo', 'agrupar_resumir'),
    ('sin dejar una única ficha de cada cliente repetido con todos los datos iguales, cuánto vendí por sede', 'trabajo', 'agrupar_resumir'),
    ('quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('cuenta qué palabras se repiten en los comentarios', 'r', 'palabras_repetidas'),
    ('muéstrame aparte las líneas que traen errores para revisarlas, sin borrarlas', 'trabajo', 'ver_filas_con_errores'),
    ('enséñame los registros con datos erróneos para mirarlos, sin eliminarlos', 'trabajo', 'ver_filas_con_errores'),
    ('sin eliminarlas de la tabla, enséñame aparte las filas con datos erróneos para revisarlas', 'trabajo', 'ver_filas_con_errores'),
    ('enséñame aparte las filas con datos erróneos para revisarlas, sin eliminarlas de la tabla', 'trabajo', 'ver_filas_con_errores'),
    ('elimina las filas que traen datos erróneos', 'trabajo', 'quitar_filas_con_errores'),
    ('elimina las filas con errores, sin enseñármelas aparte para revisarlas', 'trabajo', 'quitar_filas_con_errores'),
    ('sin enseñármelas aparte para revisarlas, elimina las filas con errores', 'trabajo', 'quitar_filas_con_errores'),
    ('comprueba la forma de cada matrícula', 'trabajo', 'comprobar_datos'),
    ('aplica mis reglas de calidad con su tope', 'trabajo', 'comprobar_calidad'),
    ('junta los pedidos con los datos de cada cliente por el código que comparten', 'trabajo', 'unir_tablas'),
    ('cruza las ventas con la tabla de productos usando la clave común', 'trabajo', 'unir_tablas'),
    ('une las ventas con los datos de cada producto usando el código que comparten, sin agrupar por producto', 'trabajo', 'unir_tablas'),
    ('sin agrupar por producto, une las ventas con los datos de cada producto usando el código que comparten', 'trabajo', 'unir_tablas'),
    ('cuánto vendí por código de producto', 'trabajo', 'agrupar_resumir'),
    ('cuánto vendí por código de producto, sin unir las ventas con los datos de cada producto', 'trabajo', 'agrupar_resumir'),
    ('sin unir las ventas con los datos de cada producto, cuánto vendí por código de producto', 'trabajo', 'agrupar_resumir'),
    ('trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('qué pedidos no tienen su factura en la otra tabla', 'trabajo', 'filas_sin_pareja'),
    ('une el nombre y los apellidos en una columna', 'trabajo', 'unir_columnas'),
    ('calcula cuánto cuesta elaborar cada plato sumando el coste de sus ingredientes', 'r', 'coste_receta_producto'),
    ('cuánto cuesta fabricar cada silla juntando el coste de sus partes', 'r', 'coste_receta_producto'),
    ('calcula cuánto cuesta fabricar cada mueble sumando el coste de sus piezas, sin sumar el coste por sede', 'r', 'coste_receta_producto'),
    ('sin sumar el coste por sede, calcula cuánto cuesta fabricar cada mueble sumando el coste de sus piezas', 'r', 'coste_receta_producto'),
    ('suma el coste por sede', 'trabajo', 'agrupar_resumir'),
    ('suma el coste por sede, sin calcular cuánto cuesta fabricar cada mueble sumando el coste de sus piezas', 'trabajo', 'agrupar_resumir'),
    ('sin calcular cuánto cuesta fabricar cada mueble sumando el coste de sus piezas, suma el coste por sede', 'trabajo', 'agrupar_resumir'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
    ('qué hay que comprar para fabricar los pedidos de la semana', 'r', 'necesidades_fabricar_comprar'),
    ('reduce las preguntas del cuestionario a factores latentes según cómo se relacionan', 'r', 'comodin_factorial'),
    ('qué factores latentes hay detrás de las preguntas de la encuesta', 'r', 'comodin_factorial'),
    ('agrupa las preguntas de la encuesta en factores latentes, sin medir la red de relaciones', 'r', 'comodin_factorial'),
    ('sin medir la red de relaciones entre equipos, agrupa las preguntas de la encuesta en factores latentes', 'r', 'comodin_factorial'),
    ('quién colabora con quién en la red de equipos y con qué fuerza', 'r', 'red_relaciones'),
    ('mide quién colabora con quién en la red, sin agrupar las preguntas de la encuesta en factores latentes', 'r', 'red_relaciones'),
    ('sin agrupar las preguntas de la encuesta en factores latentes, mide quién colabora con quién en la red', 'r', 'red_relaciones'),
    ('resume las columnas en componentes principales', 'r', 'pca'),
    ('contrasta la diferencia entre grupos con un factor de Bayes', 'r', 'comodin_bayes'),
    ('compara el efecto del tratamiento teniendo en cuenta que las observaciones se repiten dentro de cada paciente', 'r', 'mixtos'),
    ('mide el efecto del profesor sabiendo que las medidas son repetidas dentro de cada aula', 'r', 'mixtos'),
    ('compara el efecto del turno teniendo en cuenta que las mediciones se repiten dentro de cada fábrica, sin explicar las ventas con el precio', 'r', 'mixtos'),
    ('sin explicar las ventas con el precio y la publicidad, compara el efecto del turno teniendo en cuenta que las mediciones se repiten dentro de cada fábrica', 'r', 'mixtos'),
    ('explica las ventas con el precio y la publicidad', 'r', 'regresion'),
    ('explica las ventas con el precio y la publicidad, sin tener en cuenta que las mediciones se repiten dentro de cada fábrica', 'r', 'regresion'),
    ('sin tener en cuenta que las mediciones se repiten dentro de cada fábrica, explica las ventas con el precio y la publicidad', 'r', 'regresion'),
    ('compara los grupos teniendo en cuenta la edad de cada persona', 'r', 'variante_ancova'),
    ('compara las ventas entre los dos grupos', 'r', 'comparar_grupos'),
]


def test_frases_aterriza_por_oficio_20():
    assert len(FRASES_51) == 55
    for tarea, banco, pieza in FRASES_51:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('deja una sola copia de cada cliente repetido con los datos idénticos, sin agrupar por sede', 'quitar_duplicados', ('agrupar',)),
            ('sin agrupar por sede, deja una única ficha de cada cliente repetido con todos los datos iguales', 'quitar_duplicados', ('agrupar',)),
            ('cuánto vendí por sede, sin dejar una única ficha de cada cliente repetido con todos los datos iguales', 'agrupar_resumir', ('repetidos',)),
            ('sin dejar una única ficha de cada cliente repetido con todos los datos iguales, cuánto vendí por sede', 'agrupar_resumir', ('repetidos',)),
            ('enséñame aparte las filas con datos erróneos para revisarlas, sin eliminarlas de la tabla', 'ver_filas_con_errores', ('quitar',)),
            ('sin eliminarlas de la tabla, enséñame aparte las filas con datos erróneos para revisarlas', 'ver_filas_con_errores', ('quitar',)),
            ('elimina las filas con errores, sin enseñármelas aparte para revisarlas', 'quitar_filas_con_errores', ('ver filas',)),
            ('sin enseñármelas aparte para revisarlas, elimina las filas con errores', 'quitar_filas_con_errores', ('ver filas',)),
            ('une las ventas con los datos de cada producto usando el código que comparten, sin agrupar por producto', 'unir_tablas', ('agrupar',)),
            ('sin agrupar por producto, une las ventas con los datos de cada producto usando el código que comparten', 'unir_tablas', ('agrupar',)),
            ('cuánto vendí por código de producto, sin unir las ventas con los datos de cada producto', 'agrupar_resumir', ('unir',)),
            ('sin unir las ventas con los datos de cada producto, cuánto vendí por código de producto', 'agrupar_resumir', ('unir',)),
            ('calcula cuánto cuesta fabricar cada mueble sumando el coste de sus piezas, sin sumar el coste por sede', 'coste_receta_producto', ('agrupar',)),
            ('sin sumar el coste por sede, calcula cuánto cuesta fabricar cada mueble sumando el coste de sus piezas', 'coste_receta_producto', ('agrupar',)),
            ('suma el coste por sede, sin calcular cuánto cuesta fabricar cada mueble sumando el coste de sus piezas', 'agrupar_resumir', ('receta',)),
            ('sin calcular cuánto cuesta fabricar cada mueble sumando el coste de sus piezas, suma el coste por sede', 'agrupar_resumir', ('receta',)),
            ('agrupa las preguntas de la encuesta en factores latentes, sin medir la red de relaciones', 'comodin_factorial', ('red',)),
            ('sin medir la red de relaciones entre equipos, agrupa las preguntas de la encuesta en factores latentes', 'comodin_factorial', ('red',)),
            ('mide quién colabora con quién en la red, sin agrupar las preguntas de la encuesta en factores latentes', 'red_relaciones', ('factorial', 'factores')),
            ('sin agrupar las preguntas de la encuesta en factores latentes, mide quién colabora con quién en la red', 'red_relaciones', ('factorial', 'factores')),
            ('compara el efecto del turno teniendo en cuenta que las mediciones se repiten dentro de cada fábrica, sin explicar las ventas con el precio', 'mixtos', ('regresión',)),
            ('sin explicar las ventas con el precio y la publicidad, compara el efecto del turno teniendo en cuenta que las mediciones se repiten dentro de cada fábrica', 'mixtos', ('regresión',)),
            ('explica las ventas con el precio y la publicidad, sin tener en cuenta que las mediciones se repiten dentro de cada fábrica', 'regresion', ('mixtos', 'dentro')),
            ('sin tener en cuenta que las mediciones se repiten dentro de cada fábrica, explica las ventas con el precio y la publicidad', 'regresion', ('mixtos', 'dentro')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# La estructura manda sobre la palabra
# suelta (repetidas identicas en todos sus campos
# conservando solo una copia, nombres casi identicos
# con pequenas diferencias para comprobar si son la
# misma empresa, solo los primeros caracteres de un
# codigo en una columna aparte, equipos considerando
# juntas varias medidas y acumulado y media movil sin
# pronosticar). Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_52 = [
    ('hay registros duplicados idénticos en todos sus datos; deja solo una copia de cada uno', 'trabajo', 'quitar_duplicados'),
    ('las fichas de clientes están repetidas con todos los campos iguales, quédate con una sola ficha de cada cliente', 'trabajo', 'quitar_duplicados'),
    ('conserva solo una copia de cada ficha repetida idéntica en todos sus campos, sin cambiar los títulos de las columnas', 'trabajo', 'quitar_duplicados'),
    ('sin cambiar los títulos de las columnas, conserva solo una copia de cada ficha repetida idéntica en todos sus campos', 'trabajo', 'quitar_duplicados'),
    ('conserva solo fecha, cliente e importe en ese orden con títulos claros', 'trabajo', 'seleccionar_renombrar'),
    ('conserva solo fecha, cliente e importe en ese orden con títulos claros, sin dejar una única ficha de cada socio repetido con todos los datos iguales', 'trabajo', 'seleccionar_renombrar'),
    ('sin dejar una única ficha de cada socio repetido con todos los datos iguales, conserva solo fecha, cliente e importe en ese orden con títulos claros', 'trabajo', 'seleccionar_renombrar'),
    ('quédate con la fila más reciente de cada grupo', 'trabajo', 'ultima_fila_grupo'),
    ('cuenta qué palabras se repiten en los comentarios', 'r', 'palabras_repetidas'),
    ('cuánto vendí por sede', 'trabajo', 'agrupar_resumir'),
    ('busca clientes casi idénticos escritos con leves diferencias para comprobar si es el mismo cliente', 'r', 'buscar_parecidos'),
    ('detecta empresas con nombres casi iguales y variantes de grafía que en realidad son la misma empresa', 'r', 'buscar_parecidos'),
    ('localiza nombres de proveedor casi iguales con leves diferencias para ver si son el mismo proveedor, sin eliminar las fichas repetidas idénticas en todos sus campos', 'r', 'buscar_parecidos'),
    ('sin eliminar las fichas repetidas idénticas en todos sus campos, localiza nombres de proveedor casi iguales con leves diferencias para ver si son el mismo proveedor', 'r', 'buscar_parecidos'),
    ('elimina las fichas repetidas idénticas en todos sus campos dejando una sola copia', 'trabajo', 'quitar_duplicados'),
    ('elimina las fichas repetidas idénticas en todos sus campos dejando una sola copia, sin localizar nombres de empresa casi idénticos con pequeñas diferencias', 'trabajo', 'quitar_duplicados'),
    ('sin localizar nombres de empresa casi idénticos con pequeñas diferencias, elimina las fichas repetidas idénticas en todos sus campos dejando una sola copia', 'trabajo', 'quitar_duplicados'),
    ('segmenta los clientes en grupos parecidos según sus hábitos de compra', 'r', 'clustering'),
    ('trae el nombre del cliente desde la otra tabla', 'trabajo', 'buscar_en_otra'),
    ('quédate con las tres primeras letras del código postal en otra columna', 'trabajo', 'parte_texto'),
    ('extrae los dos últimos dígitos de la matrícula en una columna aparte', 'trabajo', 'parte_texto'),
    ('conserva solo los tres primeros caracteres del código de almacén en otra columna, sin seleccionar las columnas con títulos claros', 'trabajo', 'parte_texto'),
    ('sin seleccionar las columnas con títulos claros, conserva solo los tres primeros caracteres del código de almacén en otra columna', 'trabajo', 'parte_texto'),
    ('deja solo fecha, cliente e importe en ese orden con títulos claros, sin quedarte con los dos primeros caracteres del código', 'trabajo', 'seleccionar_renombrar'),
    ('sin quedarte con los dos primeros caracteres del código, deja solo fecha, cliente e importe en ese orden con títulos claros', 'trabajo', 'seleccionar_renombrar'),
    ('quédate con las primeras diez filas de la tabla', 'trabajo', 'tomar_muestra'),
    ('divide la columna de la dirección en calle y número', 'trabajo', 'dividir_columna'),
    ('saca el año de la fecha en una columna aparte', 'trabajo', 'sacar_parte_fecha'),
    ('compara las sedes mirando juntas la facturación, los gastos y el margen', 'r', 'variante_manova'),
    ('contrasta los centros tomando a la vez en ventas, visitas y satisfacción', 'r', 'variante_manova'),
    ('compara los departamentos considerando juntas las ventas, las visitas y la satisfacción, sin medir la relación entre ventas y visitas', 'r', 'variante_manova'),
    ('sin medir la relación entre ventas y visitas, compara los departamentos considerando juntas las ventas, las visitas y la satisfacción', 'r', 'variante_manova'),
    ('mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('mide la relación entre las ventas y las visitas, sin comparar los equipos considerando juntas las ventas, las visitas y la satisfacción', 'r', 'correlacion'),
    ('sin comparar los equipos considerando juntas las ventas, las visitas y la satisfacción, mide la relación entre las ventas y las visitas', 'r', 'correlacion'),
    ('compara los equipos solo en ventas', 'r', 'comparar_grupos'),
    ('compara más de dos grupos a la vez en ventas', 'r', 'variante_anova'),
    ('compara los grupos teniendo en cuenta la edad de cada persona', 'r', 'variante_ancova'),
    ('calcula la suma acumulada de ingresos y su promedio móvil trimestral, sin pronosticar el trimestre siguiente', 'r', 'acumulado_media_movil'),
    ('quiero el acumulado mensual de pedidos y la media móvil de tres meses', 'r', 'acumulado_media_movil'),
    ('saca el acumulado de ventas y su media móvil, sin quitar las filas incompletas', 'r', 'acumulado_media_movil'),
    ('sin quitar las filas a las que les falta el correo obligatorio, saca el acumulado de ventas y su media móvil', 'r', 'acumulado_media_movil'),
    ('retira las inscripciones a las que les falta el correo obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('retira las inscripciones a las que les falta el correo obligatorio, sin sacar el acumulado ni la media móvil de ventas', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('sin sacar el acumulado ni la media móvil de ventas, retira las inscripciones a las que les falta el correo obligatorio', 'trabajo', 'quitar_filas_con_celdas_vacias'),
    ('prevé las ventas de los próximos meses', 'r', 'serie_temporal'),
    ('suma las ventas por sede', 'trabajo', 'agrupar_resumir'),
    ('crea una columna nueva multiplicando el precio por la cantidad', 'trabajo', 'calculadora'),
]


def test_frases_aterriza_por_oficio_21():
    assert len(FRASES_52) == 48
    for tarea, banco, pieza in FRASES_52:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # Ordenes, en cada par.
    for tarea, pieza, negado in (
            ('conserva solo una copia de cada ficha repetida idéntica en todos sus campos, sin cambiar los títulos de las columnas', 'quitar_duplicados', ('seleccionar', 'renombrar', 'títulos')),
            ('sin cambiar los títulos de las columnas, conserva solo una copia de cada ficha repetida idéntica en todos sus campos', 'quitar_duplicados', ('seleccionar', 'renombrar', 'títulos')),
            ('conserva solo fecha, cliente e importe en ese orden con títulos claros, sin dejar una única ficha de cada socio repetido con todos los datos iguales', 'seleccionar_renombrar', ('repetidos',)),
            ('sin dejar una única ficha de cada socio repetido con todos los datos iguales, conserva solo fecha, cliente e importe en ese orden con títulos claros', 'seleccionar_renombrar', ('repetidos',)),
            ('localiza nombres de proveedor casi iguales con leves diferencias para ver si son el mismo proveedor, sin eliminar las fichas repetidas idénticas en todos sus campos', 'buscar_parecidos', ('repetidos', 'quitar')),
            ('sin eliminar las fichas repetidas idénticas en todos sus campos, localiza nombres de proveedor casi iguales con leves diferencias para ver si son el mismo proveedor', 'buscar_parecidos', ('repetidos', 'quitar')),
            ('elimina las fichas repetidas idénticas en todos sus campos dejando una sola copia, sin localizar nombres de empresa casi idénticos con pequeñas diferencias', 'quitar_duplicados', ('parecidos',)),
            ('sin localizar nombres de empresa casi idénticos con pequeñas diferencias, elimina las fichas repetidas idénticas en todos sus campos dejando una sola copia', 'quitar_duplicados', ('parecidos',)),
            ('conserva solo los tres primeros caracteres del código de almacén en otra columna, sin seleccionar las columnas con títulos claros', 'parte_texto', ('seleccionar', 'renombrar')),
            ('sin seleccionar las columnas con títulos claros, conserva solo los tres primeros caracteres del código de almacén en otra columna', 'parte_texto', ('seleccionar', 'renombrar')),
            ('deja solo fecha, cliente e importe en ese orden con títulos claros, sin quedarte con los dos primeros caracteres del código', 'seleccionar_renombrar', ('parte del texto', 'caracteres')),
            ('sin quedarte con los dos primeros caracteres del código, deja solo fecha, cliente e importe en ese orden con títulos claros', 'seleccionar_renombrar', ('parte del texto', 'caracteres')),
            ('compara los departamentos considerando juntas las ventas, las visitas y la satisfacción, sin medir la relación entre ventas y visitas', 'variante_manova', ('relación', 'correlación')),
            ('sin medir la relación entre ventas y visitas, compara los departamentos considerando juntas las ventas, las visitas y la satisfacción', 'variante_manova', ('relación', 'correlación')),
            ('mide la relación entre las ventas y las visitas, sin comparar los equipos considerando juntas las ventas, las visitas y la satisfacción', 'correlacion', ('varias medidas', 'manova')),
            ('sin comparar los equipos considerando juntas las ventas, las visitas y la satisfacción, mide la relación entre las ventas y las visitas', 'correlacion', ('varias medidas', 'manova')),
            ('calcula la suma acumulada de ingresos y su promedio móvil trimestral, sin pronosticar el trimestre siguiente', 'acumulado_media_movil', ('pronostic',)),
            ('saca el acumulado de ventas y su media móvil, sin quitar las filas incompletas', 'acumulado_media_movil', ('incompletas',)),
            ('sin quitar las filas a las que les falta el correo obligatorio, saca el acumulado de ventas y su media móvil', 'acumulado_media_movil', ('incompletas',)),
            ('retira las inscripciones a las que les falta el correo obligatorio, sin sacar el acumulado ni la media móvil de ventas', 'quitar_filas_con_celdas_vacias', ('acumulado', 'media móvil')),
            ('sin sacar el acumulado ni la media móvil de ventas, retira las inscripciones a las que les falta el correo obligatorio', 'quitar_filas_con_celdas_vacias', ('acumulado', 'media móvil')),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea
