"""Frases en llano aterrizan por oficio: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)

# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_34 = [
    ("fuera los registros que vienen sin ningún valor escrito", "trabajo", "quitar_filas_vacias"),
    ("tira las líneas donde no hay ni un dato apuntado", "trabajo", "quitar_filas_vacias"),
    ("borra las filas con todas las celdas vacías", "trabajo", "quitar_filas_vacias"),
    ("elimina los registros completamente en blanco", "trabajo", "quitar_filas_vacias"),
    ("descarta los clientes a los que les falte el correo", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("quita las filas donde falte algún campo obligatorio", "trabajo", "quitar_filas_con_celdas_vacias"),
    ("rellena los huecos copiando el valor de la fila anterior", "trabajo", "rellenar_vacios"),
    ("donde pone la sigla, escribe el nombre completo", "trabajo", "buscar_reemplazar"),
    ("cambia la abreviatura por la palabra desarrollada en toda la tabla", "trabajo", "buscar_reemplazar"),
    ("sustituye el texto abreviado por su forma entera", "trabajo", "buscar_reemplazar"),
    ("donde el parte trae «urg.», pon la palabra entera", "trabajo", "buscar_reemplazar"),
    ("contar qué palabras aparecen más en los comentarios", "r", "palabras_repetidas"),
    ("corrige a mano esa casilla concreta que quedó mal tecleada", "trabajo", "modificar_unico_valor"),
    ("comprueba que el DNI tenga ocho dígitos y una letra", "trabajo", "comprobar_datos"),
    ("revisa el formato del correo de cada cliente", "trabajo", "comprobar_datos"),
    ("valida que el teléfono tenga exactamente nueve dígitos", "trabajo", "comprobar_datos"),
    ("mira que el IBAN tenga la longitud que toca", "trabajo", "comprobar_datos"),
    ("comprueba mis reglas: precios nunca negativos y campos obligatorios", "trabajo", "comprobar_calidad"),
    ("comprobar si los primeros dígitos siguen la ley de Benford", "r", "benford"),
    ("señala qué fechas caen en festivo según el calendario laboral", "trabajo", "aplicar_calendario"),
    ("indica si cada día es laborable usando el calendario de la empresa", "trabajo", "aplicar_calendario"),
    ("aplica el calendario de festivos a las fechas de envío", "trabajo", "aplicar_calendario"),
    ("genera un calendario con todos los días del año próximo", "trabajo", "crear_calendario"),
    ("saca el mes y el año de la fecha de alta", "trabajo", "sacar_parte_fecha"),
    ("deja visibles solo fecha, cliente y total, y renombra la columna del total", "trabajo", "seleccionar_renombrar"),
    ("muestra únicamente nombre y ciudad y llama ciudad a la columna de población", "trabajo", "seleccionar_renombrar"),
    ("deja visibles solo código y precio", "trabajo", "seleccionar_renombrar"),
    ("quédate solo con las facturas vencidas", "trabajo", "filtrar"),
    ("filtra las filas con importe mayor que mil", "trabajo", "filtrar"),
    ("quita la columna de notas internas", "trabajo", "eliminar_columna"),
    ("cada comercial tiene una fila por trimestre y quiero una columna por trimestre", "trabajo", "filas_a_columnas"),
    ("hay una fila por producto y necesito una columna por producto junto al almacén", "trabajo", "filas_a_columnas"),
    ("cada sede trae filas por mes y quiero columnas por mes", "trabajo", "filas_a_columnas"),
    ("pega nombre y apellidos en una sola columna", "trabajo", "unir_columnas"),
    ("los meses vienen como columnas y deben bajar a filas, una por mes", "trabajo", "columnas_a_filas"),
    ("sin quitar los duplicados, ordena los pedidos por importe de mayor a menor", "trabajo", "ordenar"),
    ("no borres las repetidas, clasifica las facturas por fecha", "trabajo", "ordenar"),
    ("ordena los pedidos por importe, sin quitar los duplicados", "trabajo", "ordenar"),
    ("sin ordenar por importe, borra las filas duplicadas", "trabajo", "quitar_duplicados"),
    ("borra las filas duplicadas, sin ordenar por importe", "trabajo", "quitar_duplicados"),
    ("no me resumas la columna entera, agrupa contando por comercial", "trabajo", "agrupar_resumir"),
    ("sin resumir la columna de gastos, agrupa sumando por departamento", "trabajo", "agrupar_resumir"),
    ("agrupa contando por comercial, sin resumir la columna entera", "trabajo", "agrupar_resumir"),
    ("sin agrupar por comercial, resume la columna entera con su media", "r", "descriptivos"),
    ("resume la columna entera con media y cuartiles, sin agrupar por comercial", "r", "descriptivos"),
    ("no hagas una columna calculada, numera los registros en orden", "trabajo", "numerar_filas"),
    ("sin fórmula ninguna, numera las filas de forma correlativa", "trabajo", "numerar_filas"),
    ("numera los registros en orden, sin columna calculada", "trabajo", "numerar_filas"),
    ("sin numerar las filas, crea una columna calculada sumando precio y envío", "trabajo", "calculadora"),
    ("crea una columna con fórmula por fila, sin numerar nada", "trabajo", "calculadora"),
    ("cuánto se vendió en total en cada sede", "trabajo", "agrupar_resumir"),
    ("la media de importe por sede", "r", "agrupar_resumir"),
    ("columna calculada por fila multiplicando precio por cantidad", "trabajo", "calculadora"),
]


def test_frases_aterriza_por_oficio_3():
    assert len(FRASES_34) == 53
    for tarea, banco, pieza in FRASES_34:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado primero no se nombra en el destino:
    destino = resolver_intencion(
        "sin quitar los duplicados, ordena los pedidos "
        "por importe de mayor a menor")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "ordenar")
    assert "repetid" not in destino["titulo"].lower()
    assert "duplicad" not in destino["titulo"].lower()
    destino = resolver_intencion(
        "no me resumas la columna entera, agrupa "
        "contando por comercial")[0]
    assert (destino["banco"], destino["pieza_id"]) == (
        "trabajo", "agrupar_resumir")
    assert "eliminar" not in destino["titulo"].lower()


# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_35 = [
("suprime las fichas con todas las celdas en blanco","trabajo","quitar_filas_vacias"),
("retira las líneas completamente en blanco","trabajo","quitar_filas_vacias"),
("fuera los registros con todos los campos vacíos","trabajo","quitar_filas_vacias"),
("descarta los clientes a los que les falte el teléfono","trabajo","quitar_filas_con_celdas_vacias"),
("quita las filas donde falte alguna casilla obligatoria","trabajo","quitar_filas_con_celdas_vacias"),
("donde dice «dto.» escribe «descuento» con todas sus letras en las notas","trabajo","buscar_reemplazar"),
("reemplaza «cód.» por «código» en los nombres de almacén","trabajo","buscar_reemplazar"),
("donde ponga la sigla, pon el nombre completo en cada ficha","trabajo","buscar_reemplazar"),
("sin contar palabras repetidas, reemplaza «dto.» por «descuento» en las notas","trabajo","buscar_reemplazar"),
("reemplaza «dto.» por «descuento» en las notas, sin contar palabras repetidas","trabajo","buscar_reemplazar"),
("contar qué palabras aparecen más en los comentarios","r","palabras_repetidas"),
("corrige a mano esa casilla concreta que quedó mal tecleada","trabajo","modificar_unico_valor"),
("sin sustituir «dto.» por «descuento» en las notas, cuenta qué palabras se repiten","r","palabras_repetidas"),
("donde falte la ciudad, copia la de la fila de arriba","trabajo","rellenar_vacios"),
("si la provincia viene vacía, arrastra la última conocida","trabajo","rellenar_vacios"),
("rellena los huecos con el valor anterior","trabajo","rellenar_vacios"),
("si el mismo albarán aparece dos veces idéntico, deja una sola copia","trabajo","quitar_duplicados"),
("borra las filas duplicadas y deja una de cada","trabajo","quitar_duplicados"),
("repite estos mismos pasos por separado para cada portal","trabajo","repetir_por_cada"),
("pon los nombres en capitales para el certificado","trabajo","mayusculas"),
("pasa las ciudades a caja alta","trabajo","mayusculas"),
("deja los apellidos en minúsculas","trabajo","mayusculas"),
("elimina las tildes de los pueblos conservando la ñ","trabajo","quitar_acentos"),
("en los apellidos sobran espacios dobles, déjalos aseados","trabajo","recortar_espacios"),
("crea una columna con el precio menos el descuento calculado en cada fila","trabajo","calculadora"),
("añade una columna con la base más los complementos de cada empleado, calculado fila a fila","trabajo","calculadora"),
("una columna con la suma de sueldo, pluses y horas extra de cada trabajador","trabajo","calculadora"),
("columna nueva con la suma de material y mano de obra de cada pedido","trabajo","calculadora"),
("añade una columna que ponga «campaña de primavera» en todas las filas","trabajo","columna_valor_fijo"),
("nueva columna que diga «urgente» si quedan menos de tres días y «normal» en caso contrario","trabajo","columna_segun_condicion"),
("suma lo vendido agrupando por comercial","trabajo","agrupar_resumir"),
("el total facturado por cada delegación en el año","trabajo","agrupar_resumir"),
("junta calle, número y piso en una sola columna de dirección con comas","trabajo","unir_columnas"),
("combina los resultados de varios ensayos en una única estimación con su incertidumbre","r","meta_analisis"),
("sintetiza lo encontrado por distintas investigaciones en un solo efecto","r","meta_analisis"),
("explica el importe mensual a partir de publicidad, precio y temporada con una regresión lineal","r","regresion"),
("mide si a más visitas a la tienda, más ventas, y con qué fuerza se mueven juntas","r","correlacion"),
("si el tiempo de espera difiere entre turnos de mañana y de noche, revisando los supuestos","r","comparar_grupos"),
("¿difiere el gasto entre clientes nuevos y veteranos?","r","comparar_grupos"),
("compara los grupos ajustando por la edad que también influye, ANCOVA","r","variante_ancova"),
("compara las medias de los cuatro turnos a la vez, ANOVA, y qué pares difieren","r","variante_anova"),
("compara el rendimiento teniendo en cuenta la sede a la que pertenece cada empleado, grupos dentro de grupos","r","mixtos"),
("el rendimiento por hora de cada máquina, piezas divididas entre horas","trabajo","calculadora"),
("columna con la diferencia entre lo previsto y lo real en cada fila","trabajo","calculadora"),
("cada alumno medido al inicio y al final del curso, cuánto mejoró","r","variante_pareadas"),
("los mismos pacientes al ingreso y al alta, cuánto cambió su peso","r","variante_pareadas"),
("cada cliente antes y después de la campaña, cuánto varió su gasto","r","variante_pareadas"),
("si la proporción de sí cambió en los mismos casos antes y después, McNemar","r","variante_mcnemar"),
("estima cuánto dura un cliente hasta darse de baja contando a los que siguen activos","r","supervivencia"),
("el segundo cuartil de la espera en cada centro","r","agrupar_resumir"),
("el percentil 75 del salario dentro de cada departamento","r","agrupar_resumir"),
("el decil superior del importe por tienda","r","agrupar_resumir"),
("resume la columna de importes con su media, mediana, dispersión y cuartiles","r","descriptivos"),
("número de encargos cerrados por cada vendedor en el trimestre","trabajo","agrupar_resumir"),
("el importe mayor registrado por cada cajero","trabajo","agrupar_resumir"),
("la media de gasto por cliente en cada ciudad","r","agrupar_resumir"),
("comprueba que cada CIF tenga su formato de letra y dígitos, sin aplicar mis reglas de calidad","trabajo","comprobar_datos"),
("sin aplicar mis reglas de calidad, comprueba que cada CIF tenga su formato de letra y dígitos","trabajo","comprobar_datos"),
("verifica que cada DNI tenga ocho dígitos y una letra","trabajo","comprobar_datos"),
("comprueba mis reglas: ningún descuento por encima del treinta por ciento ni clientes sin código","trabajo","comprobar_calidad"),
("revisa si el primer dígito de los importes sigue el patrón natural de Benford","r","benford"),
("si los grupos difieren en el conjunto de varias medidas a la vez, MANOVA","r","variante_manova"),
("cada comercial tiene una fila por trimestre y quiero una columna por trimestre sumando el importe","trabajo","filas_a_columnas"),
]


def test_frases_aterriza_por_oficio_4():
    assert len(FRASES_35) == 63
    for tarea, banco, pieza in FRASES_35:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: el formato del NIF es comprobar datos
    # aunque la calidad venga negada.
    for tarea in (
            "comprueba que cada CIF tenga su formato de "
            "letra y dígitos, sin aplicar mis reglas de "
            "calidad",
            "sin aplicar mis reglas de calidad, "
            "comprueba que cada CIF tenga su formato de "
            "letra y dígitos"):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"], destino["pieza_id"]) == (
            "trabajo", "comprobar_datos")
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        assert "calidad" not in texto.lower()
        assert "regla" not in texto.lower()


# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_36 = [
("elimina los renglones sin ningún dato entre los pedidos","trabajo","quitar_filas_vacias"),
("fuera las fichas completamente sin contenido","trabajo","quitar_filas_vacias"),
("borra los renglones que no traen nada escrito","trabajo","quitar_filas_vacias"),
("quita las líneas que están sin nada entre los bloques","trabajo","quitar_filas_vacias"),
("descarta los clientes a los que les falte el teléfono","trabajo","quitar_filas_con_celdas_vacias"),
("aplica a cada factura el precio que regía en su fecha según la lista histórica de precios","trabajo","valor_vigente_fecha"),
("asigna a cada venta el descuento que estaba en vigor en su fecha","trabajo","valor_vigente_fecha"),
("qué precio tenía cada artículo en la fecha de su compra según el historial de precios","trabajo","valor_vigente_fecha"),
("trae el tipo de cambio que valía el día de cada operación desde el histórico","trabajo","valor_vigente_fecha"),
("quedarme con lo que va antes de la barra en la referencia","trabajo","parte_texto"),
("conserva la parte del nombre que va después del espacio","trabajo","parte_texto"),
("extrae el trozo del código anterior al guion bajo","trabajo","parte_texto"),
("conserva solo los primeros cuatro caracteres del código postal","trabajo","parte_texto"),
("extrae lo que va después de la arroba en cada correo","trabajo","parte_texto"),
("quédate con los clientes de Sevilla","trabajo","filtrar"),
("divide el código por el guion en dos columnas","trabajo","dividir_columna"),
("separa la parte del código antes del guion en otra columna","trabajo","dividir_columna"),
("saca el mes de la fecha de cada venta","trabajo","sacar_parte_fecha"),
("quita los espacios al principio y al final de los nombres","trabajo","recortar_espacios"),
("convierte los precios repetidos en una fila por versión con desde y hasta","r","historico_cambios"),
("deja una fila por cada cambio de precio con su fecha de inicio y de fin","r","historico_cambios"),
("una fila por cada estado con su vigencia desde y hasta","r","historico_cambios"),
("reconstruye los cambios de estado de cada cliente a lo largo del tiempo","r","historico_cambios"),
("compara qué versión convierte más, la A o la B","r","variante_ab"),
("qué versión de la página convierte más visitas en compras, la A o la B","r","variante_ab"),
("prepara el almanaque de festivos del taller para el año que viene","trabajo","crear_calendario"),
("monta el almanaque laboral del centro con sus festivos","trabajo","crear_calendario"),
("necesito el almanaque de días laborables y festivos del año","trabajo","crear_calendario"),
("genera un calendario laboral con los días festivos locales","trabajo","crear_calendario"),
("marca si cada fecha es laborable según el calendario de festivos","trabajo","aplicar_calendario"),
("aplica el almanaque laboral para marcar los festivos de cada fecha","trabajo","aplicar_calendario"),
("coste total de fabricar el producto sumando componentes que contienen otros componentes","r","coste_receta_producto"),
("cuánto cuesta de verdad el menú sumando las preparaciones que cuelgan de otras preparaciones","r","coste_receta_producto"),
("coste del plato sumando elaboraciones intermedias que a su vez llevan otras","r","coste_receta_producto"),
("suma el coste por sede agrupando los gastos","trabajo","agrupar_resumir"),
("niveles y totales de la jerarquía de categorías que cuelgan de otras","r","organigrama_categorias"),
("qué ingredientes hacen falta comprar para fabricar cien unidades","r","necesidades_fabricar_comprar"),
("numerar las fichas del archivo","trabajo","numerar_filas"),
("numera los registros de entrada","trabajo","numerar_filas"),
("enumera las fichas sin crear una columna con fórmula","trabajo","numerar_filas"),
("sin crear una columna con fórmula, enumera las fichas","trabajo","numerar_filas"),
("pon un número correlativo a cada registro del almacén","trabajo","numerar_filas"),
("sin numerar las filas, ordena los pedidos por fecha","trabajo","ordenar"),
("ordena los pedidos por fecha sin numerar las filas","trabajo","ordenar"),
("cuenta cuántas veces aparece cada categoría","r","frecuencias"),
("pasa los nombres a minúsculas sin eliminar las tildes","trabajo","mayusculas"),
("sin eliminar las tildes, pasa los nombres a minúsculas","trabajo","mayusculas"),
("quita las tildes sin pasar nada a mayúsculas","trabajo","quitar_acentos"),
("elimina los acentos de los apellidos","trabajo","quitar_acentos"),
("sin quitar los acentos ni pasar a mayúsculas, ordena por nombre","trabajo","ordenar"),
("sustituye todas las apariciones de la sigla antigua por el nombre actual sin contar palabras repetidas","trabajo","buscar_reemplazar"),
("sin contar palabras repetidas, sustituye todas las apariciones de la sigla antigua por el nombre actual","trabajo","buscar_reemplazar"),
("cambia cada vez que aparezca la abreviatura por su texto completo sin contar palabras repetidas","trabajo","buscar_reemplazar"),
("sin contar palabras repetidas, cambia cada vez que aparezca la abreviatura por su texto completo","trabajo","buscar_reemplazar"),
("reemplaza la abreviatura vieja por el texto nuevo en todas las notas","trabajo","buscar_reemplazar"),
("cuenta qué palabras se repiten en los comentarios","r","palabras_repetidas"),
("sin sustituir la sigla por el nombre actual, cuenta qué palabras se repiten","r","palabras_repetidas"),
("corrige a mano esa casilla concreta que quedó mal tecleada","trabajo","modificar_unico_valor"),
("cambia el tipo de la columna importe a número","trabajo","cambiar_tipo"),
]


def test_frases_aterriza_por_oficio_5():
    assert len(FRASES_36) == 59
    for tarea, banco, pieza in FRASES_36:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni los acentos con las mayusculas, ni
    # contar palabras con la sustitucion, ni la
    # formula con numerar.
    for tarea, pieza, negado in (
            ("pasa los nombres a minúsculas sin "
             "eliminar las tildes", "mayusculas",
             ("acento", "tilde")),
            ("sin eliminar las tildes, pasa los "
             "nombres a minúsculas", "mayusculas",
             ("acento", "tilde")),
            ("sustituye todas las apariciones de la "
             "sigla antigua por el nombre actual sin "
             "contar palabras repetidas",
             "buscar_reemplazar", ("contar", "palabra")),
            ("sin contar palabras repetidas, sustituye "
             "todas las apariciones de la sigla "
             "antigua por el nombre actual",
             "buscar_reemplazar", ("contar", "palabra")),
            ("enumera las fichas sin crear una "
             "columna con fórmula", "numerar_filas",
             ("formula", "fórmula", "crear")),
            ("sin crear una columna con fórmula, "
             "enumera las fichas", "numerar_filas",
             ("formula", "fórmula", "crear"))):
        destino = resolver_intencion(tarea)[0]
        assert (destino["banco"],
                destino["pieza_id"]) == (
                    "trabajo", pieza), tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


# Variantes redactadas distinto de la
#  con vecinos y negaciones en ambos ordenes.
FRASES_37 = [
("crea un campo llamado Canal con la misma etiqueta Feria en cada registro","trabajo","columna_valor_fijo"),
("añade una columna nueva, Zona, con un valor constante en todas las líneas","trabajo","columna_valor_fijo"),
("pon una columna llamada Origen que repita el mismo texto en cada fila","trabajo","columna_valor_fijo"),
("nueva columna, Turno, con la misma palabra Mañana en todos los registros","trabajo","columna_valor_fijo"),
("sin sumar fila a fila, añade una columna llamada Origen con el mismo texto en todas las filas","trabajo","columna_valor_fijo"),
("añade una columna llamada Origen con el mismo texto en todas las filas, sin sumar fila a fila","trabajo","columna_valor_fijo"),
("renombra la columna Origen a Canal","trabajo","seleccionar_renombrar"),
("quédate solo con las columnas nombre e importe","trabajo","seleccionar_renombrar"),
("añade una columna que diga urgente si quedan menos de tres días y normal en caso contrario","trabajo","columna_segun_condicion"),
("al agrupar por artículo, el último precio de cada artículo","trabajo","agrupar_resumir"),
("agrupando por cliente, la primera fecha de cada cliente","trabajo","agrupar_resumir"),
("quiero el último importe de cada comercial al agrupar por comercial","trabajo","agrupar_resumir"),
("al agrupar por pedido, el último estado de cada uno","trabajo","agrupar_resumir"),
("quedarme con la última fila de cada pedido","trabajo","ultima_fila_grupo"),
("quédate con la última ficha de cada cliente","trabajo","ultima_fila_grupo"),
("agrupar por pedido quedándome con la última fila entera de cada uno","trabajo","ultima_fila_grupo"),
("la media de importe por sede","r","agrupar_resumir"),
("el cuartil del importe por sede","r","agrupar_resumir"),
("cuenta los pedidos por comercial, sin resumir la columna completa","trabajo","agrupar_resumir"),
("sin hacer el resumen de la columna entera, suma los importes por zona","trabajo","agrupar_resumir"),
("el total por tienda, no el resumen general de la columna","trabajo","agrupar_resumir"),
("no el resumen general del campo, quiero el total por tienda","trabajo","agrupar_resumir"),
("suma lo vendido por canal sin resumir todo el campo entero","trabajo","agrupar_resumir"),
("no sumar por sede, quiero resumir la columna entera","r","descriptivos"),
("quiero resumir la columna entera, no sumar por sede","r","descriptivos"),
("sin agrupar por canal, resume la columna de importes entera","r","descriptivos"),
("resume la columna de importes entera con su media y dispersión","r","descriptivos"),
("elimina la columna de notas","trabajo","eliminar_columna"),
("borra las columnas que no uso","trabajo","eliminar_columna"),
("suma los importes por sede","trabajo","agrupar_resumir"),
("sin bajar los meses a filas, pasa cada mes a su propia columna sumando","trabajo","filas_a_columnas"),
("cada tipo en su propia columna con el total, no convertir las columnas en filas","trabajo","filas_a_columnas"),
("no pasar las columnas a filas; cada estado a su propia columna contando","trabajo","filas_a_columnas"),
("quiero cada categoría en una columna propia sumando importes, sin bajar las columnas a filas","trabajo","filas_a_columnas"),
("convierte cada estado en su propia columna sumando importes","trabajo","filas_a_columnas"),
("bajar las columnas de meses a filas","trabajo","columnas_a_filas"),
("pasa las columnas a filas","trabajo","columnas_a_filas"),
("no pasar cada categoría a su propia columna, quiero bajar las columnas a filas","trabajo","columnas_a_filas"),
("sin pasar cada categoría a su columna, baja las columnas a filas","trabajo","columnas_a_filas"),
("recorta los espacios de los apellidos sin eliminar los renglones vacíos","trabajo","recortar_espacios"),
("no borrar las filas vacías; recorta los espacios sobrantes de las ciudades","trabajo","recortar_espacios"),
("quita los espacios dobles de los nombres sin borrar las líneas vacías","trabajo","recortar_espacios"),
("sin quitar las líneas en blanco, limpia los espacios sobrantes de los nombres","trabajo","recortar_espacios"),
("limpia los espacios sobrantes de los nombres","trabajo","recortar_espacios"),
("borra las filas en blanco","trabajo","quitar_filas_vacias"),
("no limpiar los espacios, borra las filas en blanco","trabajo","quitar_filas_vacias"),
("sin recortar los espacios sobrantes, elimina las filas vacías","trabajo","quitar_filas_vacias"),
("quita las filas donde falte alguna casilla","trabajo","quitar_filas_con_celdas_vacias"),
("crea una columna que reste el descuento del precio en cada fila","trabajo","calculadora"),
("añade una columna que multiplique precio por cantidad fila a fila","trabajo","calculadora"),
("una columna nueva que divida el importe entre las unidades de cada pedido","trabajo","calculadora"),
("columna que sume el sueldo base y los pluses de cada trabajador","trabajo","calculadora"),
("no crear una columna con valor fijo, crea una que sume las horas y los extras fila a fila","trabajo","calculadora"),
("crea una columna que sume las horas y los extras fila a fila, no una con valor fijo","trabajo","calculadora"),
("añade una columna que ponga campaña en todas las filas","trabajo","columna_valor_fijo"),
("crear una columna que sume los importes por sede","trabajo","agrupar_resumir"),
("numerar las filas 1, 2, 3","trabajo","numerar_filas"),
("quiero numerar las filas, no crear una columna que sume horas y extras fila a fila","trabajo","numerar_filas"),
]


def test_frases_aterriza_por_oficio_6():
    assert len(FRASES_37) == 58
    for tarea, banco, pieza in FRASES_37:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni las filas en blanco con limpiar
    # espacios, ni resumir la columna entera con
    # sumar por grupo, ni bajar columnas a filas con
    # cada categoria a su columna, ni la suma fila a
    # fila con el valor fijo, ni el valor fijo con la
    # calculadora.
    for tarea, pieza, negado in (
            ("quita los espacios dobles de los nombres sin borrar las líneas vacías", "recortar_espacios",
             ("vacía", "vacia", "blanco", "borrar")),
            ("sin quitar las líneas en blanco, limpia los espacios sobrantes de los nombres", "recortar_espacios",
             ("vacía", "vacia", "blanco", "borrar")),
            ("cuenta los pedidos por comercial, sin resumir la columna completa", "agrupar_resumir",
             ("eliminar", "resumir")),
            ("sin hacer el resumen de la columna entera, suma los importes por zona", "agrupar_resumir",
             ("eliminar", "resumir")),
            ("cada tipo en su propia columna con el total, no convertir las columnas en filas", "filas_a_columnas",
             ("bajar", "convertir")),
            ("no pasar las columnas a filas; cada estado a su propia columna contando", "filas_a_columnas",
             ("bajar",)),
            ("sin sumar fila a fila, añade una columna llamada Origen con el mismo texto en todas las filas", "columna_valor_fijo",
             ("calculadora", "sumar")),
            ("no crear una columna con valor fijo, crea una que sume las horas y los extras fila a fila", "calculadora",
             ("fijo",)),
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
# Campo es columna y linea es fila.
FRASES_38 = [
("cuántos días transcurren entre la fecha del pedido y la de entrega","r","calcular_fechas"),
("el tiempo que pasa entre la fecha de salida y la de llegada","r","calcular_fechas"),
("desde la recogida hasta la entrega, cuántos días hay","r","calcular_fechas"),
("repartir el coste común entre las sedes según su tamaño","r","repartir_total"),
("añadir quince días a una fecha","r","calcular_fechas"),
("baja los campos de enero y febrero a renglones, uno por cada mes","trabajo","columnas_a_filas"),
("pasa las columnas de trimestres a filas","trabajo","columnas_a_filas"),
("los campos de abril y mayo a líneas, una por mes","trabajo","columnas_a_filas"),
("cada estado en un campo con su total","trabajo","filas_a_columnas"),
("pasa cada canal a su propio campo contando pedidos","trabajo","filas_a_columnas"),
("sin bajar los campos a líneas, cada estado a su propio campo sumando","trabajo","filas_a_columnas"),
("cada estado a su propio campo sumando, sin bajar los campos a líneas","trabajo","filas_a_columnas"),
("no pasar cada tipo a su propio campo, baja los campos a líneas","trabajo","columnas_a_filas"),
("baja los campos a líneas, no pasar cada tipo a su propio campo","trabajo","columnas_a_filas"),
("crea una columna que sume precio y cantidad fila a fila","trabajo","calculadora"),
("suma los importes por sede","trabajo","agrupar_resumir"),
("compacta las copias de cada cliente en un registro por cambio con inicio y fin","r","historico_cambios"),
("las fotos de cada artículo en una fila por versión con desde y hasta","r","historico_cambios"),
("qué versión de la página convierte más","r","variante_ab"),
("quitar las filas repetidas","trabajo","quitar_duplicados"),
("turnos de la misma enfermera que se pisan en el horario","r","detectar_solapes"),
("citas de la misma sala cuyas horas se superponen","r","detectar_solapes"),
("cruzar envíos con transportistas por su código común","trabajo","unir_tablas"),
("cruzar dos tablas por la misma fecha","trabajo","unir_tablas"),
("lo presupuestado frente a lo real, con la diferencia y la tolerancia","r","comparar_cantidades"),
("comparar lo esperado con lo ocurrido en cada tienda y si cuadra","r","comparar_cantidades"),
("comparar el gasto de dos grupos de clientes","r","comparar_grupos"),
("comprobar que el proceso sigue estable dentro de los límites","r","control_proceso"),
("vigilar la producción dentro de la tolerancia del proceso","r","control_proceso"),
("qué hay que fabricar y comprar según el almacén","r","necesidades_fabricar_comprar"),
("si el efecto del descuento sobre las ventas cambia según el canal","r","variante_moderacion"),
("la relación entre precio y demanda es distinta según la zona","r","variante_moderacion"),
("medir la relación entre precio y ventas","r","correlacion"),
("sumar las ventas por tipo de tienda","trabajo","agrupar_resumir"),
("estimar cuánto tarda un socio en darse de baja contando a los que continúan","r","supervivencia"),
("el tiempo hasta que una máquina falla, con las que siguen funcionando","r","supervivencia"),
("días entre la fecha de envío y la de entrega","r","calcular_fechas"),
("comparar el gasto de los clientes con descuento frente a los clientes sin descuento","r","comparar_grupos"),
("contrastar las ventas del grupo con cupón contra el grupo sin cupón","r","comparar_grupos"),
("contrastar la proporción de compras de la versión A frente a la B","r","variante_ab"),
("qué porcentaje de las ventas es beneficio en cada sede","r","agrupar_resumir"),
("cuánto por ciento del importe es impuesto por provincia","r","agrupar_resumir"),
("qué porcentaje de pedidos es de cada estado","r","frecuencias"),
("contar las apariciones de cada estado y el tanto por ciento sobre el total","r","frecuencias"),
("el total de ventas por familia","trabajo","agrupar_resumir"),
("colocar los pedidos por fecha sin borrar los repetidos","trabajo","ordenar"),
("sin borrar los repetidos, coloca los pedidos por fecha","trabajo","ordenar"),
("poner las filas por nombre, no quitar las repetidas","trabajo","ordenar"),
("no quitar las repetidas; pon las filas por nombre","trabajo","ordenar"),
("borrar las repetidas sin colocar las líneas por día","trabajo","quitar_duplicados"),
("sin colocar las líneas por día, borra las repetidas","trabajo","quitar_duplicados"),
("ordenar los pedidos por fecha","trabajo","ordenar"),
("junta calle y número en una columna, sin separar ningún campo","trabajo","unir_columnas"),
("no separar ningún campo; junta calle y número en una columna","trabajo","unir_columnas"),
("une el nombre y el apellido en un solo campo sin partir nada","trabajo","unir_columnas"),
("sin partir nada, une el nombre y el apellido en un solo campo","trabajo","unir_columnas"),
("partir el campo nombre completo en dos sin pegar nada","trabajo","dividir_columna"),
("sin pegar nada, parte el campo nombre completo en dos","trabajo","dividir_columna"),
("unir dos tablas por su código","trabajo","unir_tablas"),
]


def test_frases_aterriza_por_oficio_7():
    assert len(FRASES_38) == 59
    for tarea, banco, pieza in FRASES_38:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni las repetidas con ordenar, ni partir
    # con unir columnas, ni bajar campos a lineas con
    # cada categoria a su propio campo.
    for tarea, pieza, negado in (
            ("colocar los pedidos por fecha sin borrar "
             "los repetidos", "ordenar",
             ("repetid", "borrar")),
            ("sin borrar los repetidos, coloca los "
             "pedidos por fecha", "ordenar",
             ("repetid", "borrar")),
            ("junta calle y número en una columna, sin "
             "separar ningún campo", "unir_columnas",
             ("separar", "partir", "tabla")),
            ("no separar ningún campo; junta calle y "
             "número en una columna", "unir_columnas",
             ("separar", "partir", "tabla")),
            ("cada estado a su propio campo sumando, sin "
             "bajar los campos a líneas",
             "filas_a_columnas", ("bajar", "línea")),
            ("sin bajar los campos a líneas, cada estado "
             "a su propio campo sumando",
             "filas_a_columnas", ("bajar", "línea")),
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
# ordenes (renglones en blanco, fichas sin campo,
# emparejar con la mas parecida, apilar partes,
# volcar en plantilla, dias entre entrada y
# salida, borrar campo sin tocar lineas,
# presupuestado frente a gastado, vinculo distinto
# segun tipo, valor patron, estado final al
# agrupar y sustituir abreviatura sin contar
# palabras).
FRASES_39 = [
("quitar las líneas en blanco que quedan entre pedidos","trabajo","quitar_filas_vacias"),
("eliminar los registros vacíos del listado de socios","trabajo","quitar_filas_vacias"),
("limpiar los espacios de más de los nombres, sin borrar las líneas en blanco","trabajo","recortar_espacios"),
("sin borrar las líneas en blanco, limpia los espacios de más de los nombres","trabajo","recortar_espacios"),
("quita los espacios dobles de los nombres sin borrar las líneas vacías","trabajo","recortar_espacios"),
("completar los huecos del campo comercial con Sin asignar","trabajo","rellenar_vacios"),
("borra las filas con todas las celdas vacías","trabajo","quitar_filas_vacias"),
("descartar las filas a las que les falte el teléfono en los campos marcados","trabajo","quitar_filas_con_celdas_vacias"),
("eliminar los registros con celdas vacías en el correo","trabajo","quitar_filas_con_celdas_vacias"),
("aplicar mis reglas de campos obligatorios y edades entre cero y ciento veinte","trabajo","comprobar_calidad"),
("completar los huecos arrastrando el valor anterior, no quitar las líneas incompletas","trabajo","rellenar_vacios"),
("no quitar las líneas incompletas; completa los huecos arrastrando el valor anterior","trabajo","rellenar_vacios"),
("casar cada nombre escrito a mano con el más parecido del padrón y decirme la similitud","r","buscar_parecidos"),
("emparejar cada producto con el más parecido del catálogo en porcentaje de parecido","r","buscar_parecidos"),
("qué tanto por ciento de los ingresos es el alquiler en cada tienda","r","agrupar_resumir"),
("agrupar clientes semejantes en segmentos naturales","r","clustering"),
("conciliar dos listas por su código común","trabajo","unir_tablas"),
("apilar los listados de enero, febrero y marzo uno debajo de otro","trabajo","apilar"),
("poner los partes de la primera y la segunda tanda uno debajo de otro","trabajo","apilar"),
("sumar las ventas por semana","trabajo","agrupar_resumir"),
("cruzar dos categorías y ver si dependen","r","contingencia"),
("unir dos tablas por su código","trabajo","unir_tablas"),
("volcar estos datos en la plantilla de destino colocando cada dato en la columna que le corresponde","trabajo","mapear"),
("pasar las líneas a la tabla final con cada campo en su sitio que le corresponde","trabajo","mapear"),
("cada estado a su propio campo sumando los importes","trabajo","filas_a_columnas"),
("cuántos días pasan entre la fecha de llegada y la de partida de cada huésped","r","calcular_fechas"),
("el tiempo que transcurre entre el inicio y el fin de cada contrato en días","r","calcular_fechas"),
("medir el cambio de peso de cada paciente de la primera a la última visita","r","variante_pareadas"),
("comparar el gasto antes y después en los mismos clientes","r","variante_pareadas"),
("eliminar la columna de observaciones sin borrar ninguna fila","trabajo","eliminar_columna"),
("sin tocar ninguna línea, borra el campo de notas internas","trabajo","eliminar_columna"),
("borrar las líneas en blanco sin eliminar ningún campo","trabajo","quitar_filas_vacias"),
("sin eliminar ningún campo, borra las líneas en blanco","trabajo","quitar_filas_vacias"),
("contrastar lo previsto con lo realizado en cada sede y la desviación frente a mi margen","r","comparar_cantidades"),
("comparar el presupuesto con lo ejecutado y decirme la diferencia y la tolerancia","r","comparar_cantidades"),
("sumar lo gastado por tienda","trabajo","agrupar_resumir"),
("comparar el gasto de dos grupos de clientes","r","comparar_grupos"),
("si la relación entre descuento y ventas cambia según el canal de venta","r","variante_moderacion"),
("comprobar si el efecto del precio es distinto según la categoría de producto","r","variante_moderacion"),
("dibujar la red de quién se relaciona con quién entre mis contactos","r","red_relaciones"),
("medir la relación entre precio y ventas","r","correlacion"),
("el efecto del descuento a través de la fidelidad sobre las ventas","r","mediacion"),
("comparar las lecturas de mi termómetro con el valor de referencia que yo fije","r","variante_una_muestra"),
("contrastar las mediciones del laboratorio con el patrón que yo indique","r","variante_una_muestra"),
("ver si concuerdan dos métodos de medición entre sí","r","variante_bland_altman"),
("contrastar la proporción de aciertos con lo esperado","r","variante_binomial"),
("quedarme con el último estado de cada envío al agrupar por envío","trabajo","agrupar_resumir"),
("al agrupar por cliente, quedarme con el primer valor de cada cliente","trabajo","agrupar_resumir"),
("dejar una sola línea por cliente, la más reciente de cada cliente","trabajo","ultima_fila_grupo"),
("agrupar por pedido quedándome con la última fila entera de cada uno","trabajo","ultima_fila_grupo"),
("quedarme solo con las filas vencidas","trabajo","filtrar"),
("calcular la media del importe agrupando por tienda","r","agrupar_resumir"),
("quiero reemplazar la abreviatura por la palabra completa en cada celda, no contar palabras repetidas","trabajo","buscar_reemplazar"),
("no contar palabras repetidas; quiero reemplazar la abreviatura por la palabra completa en cada celda","trabajo","buscar_reemplazar"),
("contar las palabras más repetidas en las respuestas abiertas","r","palabras_repetidas"),
("completar los huecos del campo comercial con el texto Sin asignar","trabajo","rellenar_vacios"),
("cambiar el tipo de cada casilla de texto a número","trabajo","cambiar_tipo"),
]


def test_frases_aterriza_por_oficio_8():
    assert len(FRASES_39) == 57
    for tarea, banco, pieza in FRASES_39:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni las lineas al borrar el campo, ni
    # contar palabras al sustituir la abreviatura, ni
    # las lineas en blanco al limpiar espacios.
    for tarea, pieza, negado in (
            ("eliminar la columna de observaciones sin borrar ninguna fila", "eliminar_columna",
             ("fila", "vacía")),
            ("sin tocar ninguna línea, borra el campo de notas internas", "eliminar_columna",
             ("línea", "vacía")),
            ("quiero reemplazar la abreviatura por la palabra completa en cada celda, no contar palabras repetidas", "buscar_reemplazar",
             ("repetid", "contar")),
            ("no contar palabras repetidas; quiero reemplazar la abreviatura por la palabra completa en cada celda", "buscar_reemplazar",
             ("repetid", "contar")),
            ("limpiar los espacios de más de los nombres, sin borrar las líneas en blanco", "recortar_espacios",
             ("blanco", "borrar")),
            ("sin borrar las líneas en blanco, limpia los espacios de más de los nombres", "recortar_espacios",
             ("blanco", "borrar")),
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
# ordenes (todas las combinaciones que deberian
# existir, nivel y ruta y descendientes del arbol,
# grupo con frente al grupo sin o que no lo recibio,
# proporcion de sies en las mismas personas antes y
# despues, y tanto por ciento que se lleva otra
# cantidad en cada grupo).
FRASES_40 = [
("crear todas las combinaciones de sede y mes que deberían existir para detectar huecos","trabajo","generar_esperadas"),
("monta la rejilla completa de tienda y semana para ver qué combinaciones faltan","trabajo","generar_esperadas"),
("genera todas las parejas posibles de turno y máquina","trabajo","generar_esperadas"),
("buscar las filas sin pareja en la otra tabla","trabajo","filas_sin_pareja"),
("genera todas las combinaciones de aula y día, no buscar filas sin pareja","trabajo","generar_esperadas"),
("no buscar filas sin pareja; genera todas las combinaciones de aula y día","trabajo","generar_esperadas"),
("buscar las filas sin pareja en la otra tabla, no generar combinaciones","trabajo","filas_sin_pareja"),
("no generar combinaciones; busca las filas sin pareja en la otra tabla","trabajo","filas_sin_pareja"),
("emparejar cada calle con la más parecida del callejero y decirme la similitud","r","buscar_parecidos"),
("crear un calendario de festivos","trabajo","crear_calendario"),
("cruzar dos categorías y ver si dependen","r","contingencia"),
("calcular el nivel y los totales acumulados de cada nodo y sus hijos en la jerarquía de cuentas","r","organigrama_categorias"),
("la ruta completa de cada subcategoría y la suma de sus descendientes en el árbol de familias","r","organigrama_categorias"),
("obtén el nivel de cada categoría del árbol y el total de sus descendientes, no predecir con reglas","r","organigrama_categorias"),
("no predecir con reglas; obtén el nivel de cada categoría del árbol y el total de sus descendientes","r","organigrama_categorias"),
("predecir si comprará con un árbol de reglas sí o no","r","arbol_decision"),
("predecir si comprará con un árbol de reglas sí o no, no calcular niveles de la jerarquía","r","arbol_decision"),
("no calcular niveles de la jerarquía; predecir si comprará con un árbol de reglas sí o no","r","arbol_decision"),
("sumar las ventas por categoría","trabajo","agrupar_resumir"),
("dibujar la red de quién se relaciona con quién entre mis contactos","r","red_relaciones"),
("importe promedio de los clientes con descuento frente a los clientes sin descuento","r","comparar_grupos"),
("ventas medias del grupo que recibió el aviso contra el grupo que no lo recibió","r","comparar_grupos"),
("gasto medio del grupo con cupón frente al grupo sin cupón, no resumir la columna entera","r","comparar_grupos"),
("no resumir la columna entera; gasto medio del grupo con cupón frente al grupo sin cupón","r","comparar_grupos"),
("media de ventas por canal","r","agrupar_resumir"),
("resumir la columna del gasto con media y mediana","r","descriptivos"),
("resumir la columna del gasto con media y mediana, no comparar grupos","r","descriptivos"),
("no comparar grupos; resume la columna del gasto con media y mediana","r","descriptivos"),
("qué versión de la página convierte más","r","variante_ab"),
("comparar el gasto antes y después en los mismos clientes","r","variante_pareadas"),
("lo presupuestado frente a lo gastado con la diferencia y la tolerancia","r","comparar_cantidades"),
("¿subió el porcentaje de respuestas afirmativas en los mismos pacientes de antes a después del tratamiento?","r","variante_mcnemar"),
("proporción de aprobados en los mismos alumnos antes y después del curso, ¿cambió?","r","variante_mcnemar"),
("compara la proporción de síes en las mismas personas antes y después, no el cambio medio de la nota","r","variante_mcnemar"),
("no el cambio medio de la nota; compara la proporción de síes en las mismas personas antes y después","r","variante_mcnemar"),
("mide el cambio medio de la nota en los mismos alumnos antes y después","r","variante_pareadas"),
("mide el cambio medio de la nota en los mismos alumnos antes y después, sin mirar la proporción de aprobados","r","variante_pareadas"),
("sin mirar la proporción de aprobados, mide el cambio medio de la nota en los mismos alumnos antes y después","r","variante_pareadas"),
("contrastar la proporción de aciertos con lo esperado","r","variante_binomial"),
("cuántas veces sale cada valor y su proporción","r","frecuencias"),
("qué porcentaje de las ventas se queda la comisión en cada canal","r","agrupar_resumir"),
("cuánto por ciento del presupuesto consume el personal por departamento","r","agrupar_resumir"),
("qué tanto por ciento de los ingresos se lleva el alquiler en cada tienda, no contar apariciones de cada estado","r","agrupar_resumir"),
("no contar apariciones de cada estado; qué tanto por ciento de los ingresos se lleva el alquiler en cada tienda","r","agrupar_resumir"),
("qué porcentaje de pedidos es de cada estado","r","frecuencias"),
("contar las apariciones de cada estado y el tanto por ciento sobre el total","r","frecuencias"),
("contar las apariciones de cada estado y el tanto por ciento sobre el total, no qué parte se lleva el alquiler en cada tienda","r","frecuencias"),
("repartir un total entre las sedes","r","repartir_total"),
("sumar lo gastado por tienda","trabajo","agrupar_resumir"),
("crear una columna que sume precio y cantidad fila a fila","trabajo","calculadora"),
]


def test_frases_aterriza_por_oficio_9():
    assert len(FRASES_40) == 50
    for tarea, banco, pieza in FRASES_40:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni las filas sin pareja al generar
    # combinaciones ni al reves, ni predecir con
    # reglas al calcular niveles ni al reves, ni
    # resumir la columna al comparar grupos ni al
    # reves, ni el cambio medio al comparar la
    # proporcion ni la proporcion al medir el cambio,
    # ni contar apariciones al agrupar con calculo ni
    # la parte que se lleva al contar valores.
    for tarea, pieza, negado in (
            ("genera todas las combinaciones de aula y día, no buscar filas sin pareja", "generar_esperadas",
             ("pareja", "buscar")),
            ("no buscar filas sin pareja; genera todas las combinaciones de aula y día", "generar_esperadas",
             ("pareja", "buscar")),
            ("buscar las filas sin pareja en la otra tabla, no generar combinaciones", "filas_sin_pareja",
             ("generar", "combinaciones")),
            ("no generar combinaciones; busca las filas sin pareja en la otra tabla", "filas_sin_pareja",
             ("generar", "combinaciones")),
            ("obtén el nivel de cada categoría del árbol y el total de sus descendientes, no predecir con reglas", "organigrama_categorias",
             ("predecir", "reglas", "árbol")),
            ("no predecir con reglas; obtén el nivel de cada categoría del árbol y el total de sus descendientes", "organigrama_categorias",
             ("predecir", "reglas", "árbol")),
            ("predecir si comprará con un árbol de reglas sí o no, no calcular niveles de la jerarquía", "arbol_decision",
             ("niveles", "jerarquía")),
            ("no calcular niveles de la jerarquía; predecir si comprará con un árbol de reglas sí o no", "arbol_decision",
             ("niveles", "jerarquía")),
            ("gasto medio del grupo con cupón frente al grupo sin cupón, no resumir la columna entera", "comparar_grupos",
             ("resumir", "columna")),
            ("no resumir la columna entera; gasto medio del grupo con cupón frente al grupo sin cupón", "comparar_grupos",
             ("resumir", "columna")),
            ("resumir la columna del gasto con media y mediana, no comparar grupos", "descriptivos",
             ("comparar", "grupos")),
            ("no comparar grupos; resume la columna del gasto con media y mediana", "descriptivos",
             ("comparar", "grupos")),
            ("compara la proporción de síes en las mismas personas antes y después, no el cambio medio de la nota", "variante_mcnemar",
             ("medio", "nota")),
            ("no el cambio medio de la nota; compara la proporción de síes en las mismas personas antes y después", "variante_mcnemar",
             ("medio", "nota")),
            ("mide el cambio medio de la nota en los mismos alumnos antes y después, sin mirar la proporción de aprobados", "variante_pareadas",
             ("proporción", "aprobados")),
            ("sin mirar la proporción de aprobados, mide el cambio medio de la nota en los mismos alumnos antes y después", "variante_pareadas",
             ("proporción", "aprobados")),
            ("qué tanto por ciento de los ingresos se lleva el alquiler en cada tienda, no contar apariciones de cada estado", "agrupar_resumir",
             ("contar", "apariciones", "estado")),
            ("no contar apariciones de cada estado; qué tanto por ciento de los ingresos se lleva el alquiler en cada tienda", "agrupar_resumir",
             ("contar", "apariciones", "estado")),
            ("contar las apariciones de cada estado y el tanto por ciento sobre el total, no qué parte se lleva el alquiler en cada tienda", "frecuencias",
             ("alquiler", "tienda", "lleva")),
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
# ordenes (un ejemplar de lo calcado, fecha
# laborable o festiva con calendario, columna que
# pone etiqueta si y otra si no, columna llamada
# con texto en todas las filas, ordenar los
# repartos por criterio, personas que hacen falta
# en la muestra para detectar el efecto, y colocar
# por hora sin borrar repetidas).
FRASES_41 = [
("el mismo albarán sale cuatro veces idéntico y deja una sola copia","trabajo","quitar_duplicados"),
("cada cliente repetido tres veces calcado, conservar un ejemplar","trabajo","quitar_duplicados"),
("quedarme solo con las filas vencidas","trabajo","filtrar"),
("quedarme solo con las facturas vencidas, no quitar repetidos","trabajo","filtrar"),
("no quitar repetidos; quedarme solo con las facturas vencidas","trabajo","filtrar"),
("contar las palabras más repetidas de los comentarios","r","palabras_repetidas"),
("quedarse con la última fila de cada grupo","trabajo","ultima_fila_grupo"),
("marca cada día de entrega como hábil o festivo según el calendario de festivos","trabajo","aplicar_calendario"),
("etiquetar las fechas de visita como laborables con el calendario laboral","trabajo","aplicar_calendario"),
("crear un calendario de festivos del año","trabajo","crear_calendario"),
("marca cada fecha como laborable o festiva con el calendario, no crear un calendario nuevo","trabajo","aplicar_calendario"),
("no crear un calendario nuevo; marca cada fecha como laborable o festiva con el calendario","trabajo","aplicar_calendario"),
("repartir un total entre las sedes","r","repartir_total"),
("predecir con reglas sí o no si comprará","r","arbol_decision"),
("crea un campo que diga Urgente si el importe supera el límite y Normal si no","trabajo","columna_segun_condicion"),
("añade una columna que marque Vencida si la fecha pasó y Vigente en caso contrario","trabajo","columna_segun_condicion"),
("sacar el mes de la fecha de alta","trabajo","sacar_parte_fecha"),
("añade una columna que ponga Alto si el importe es mayor y Bajo si no, no sacar el mes de la fecha","trabajo","columna_segun_condicion"),
("no sacar el mes de la fecha; añade una columna que ponga Alto si el importe es mayor y Bajo si no","trabajo","columna_segun_condicion"),
("sacar el mes de la fecha, no una columna según condición","trabajo","sacar_parte_fecha"),
("no una columna según condición; saca el mes de la fecha","trabajo","sacar_parte_fecha"),
("crear una columna que sume precio y cantidad fila a fila","trabajo","calculadora"),
("cuántos días quedan hasta el vencimiento de cada factura","r","vencimientos_caducidades"),
("añade un campo llamado Canal con el valor Tienda en cada fila","trabajo","columna_valor_fijo"),
("crea una columna llamada Zona con el texto Norte en todas las líneas","trabajo","columna_valor_fijo"),
("renombrar la columna Origen a Procedencia","trabajo","seleccionar_renombrar"),
("añade una columna llamada Canal con el texto Web en todas las filas, no renombrar columnas","trabajo","columna_valor_fijo"),
("no renombrar columnas; añade una columna llamada Canal con el texto Web en todas las filas","trabajo","columna_valor_fijo"),
("renombrar la columna Canal a Origen, no añadir una columna con valor fijo","trabajo","seleccionar_renombrar"),
("no añadir una columna con valor fijo; renombra la columna Canal a Origen","trabajo","seleccionar_renombrar"),
("completa las casillas en blanco del almacén con el texto Central","trabajo","rellenar_vacios"),
("columna con fórmula que multiplique precio por cantidad","trabajo","calculadora"),
("ordena las entregas por fecha, primero las más recientes","trabajo","ordenar"),
("coloca los pedidos por día de más antiguo a más nuevo","trabajo","ordenar"),
("repartir un total entre las sedes según su peso","r","repartir_total"),
("ordena los repartos por hora, no repartir un total","trabajo","ordenar"),
("no repartir un total; ordena los repartos por hora","trabajo","ordenar"),
("repartir un total entre sedes, no ordenar los repartos","r","repartir_total"),
("no ordenar los repartos; reparte un total entre las sedes","r","repartir_total"),
("sumar lo gastado por tienda","trabajo","agrupar_resumir"),
("coloca las citas por hora sin quitar las repetidas","trabajo","ordenar"),
("sin quitar las repetidas, coloca las citas por hora","trabajo","ordenar"),
("visitas por hora de cada técnico","trabajo","calculadora"),
("calcular las visitas por hora, no ordenar las visitas","trabajo","calculadora"),
("no ordenar las visitas; calcula las visitas por hora","trabajo","calculadora"),
("borrar las repetidas de la lista de visitas","trabajo","quitar_duplicados"),
("volcar cada dato en su campo de la plantilla final","trabajo","mapear"),
("cuántos pacientes se necesitan en el estudio para detectar la diferencia esperada","r","variante_potencia"),
("cuántas personas hay que reclutar en la muestra para detectar un cambio","r","variante_potencia"),
("calcular una muestra de auditoría para revisar facturas","r","muestra_auditoria"),
("comprobar que no falten datos obligatorios","trabajo","comprobar_calidad"),
("cuántas personas hacen falta en la muestra para detectar el efecto, no comprobar la calidad","r","variante_potencia"),
("no comprobar la calidad; cuántas personas hacen falta en la muestra para detectar el efecto","r","variante_potencia"),
("comprobar que se cumplan las reglas de calidad, no calcular el tamaño de muestra","trabajo","comprobar_calidad"),
("no calcular el tamaño de muestra; comprueba que se cumplan las reglas de calidad","trabajo","comprobar_calidad"),
]


def test_frases_aterriza_por_oficio_10():
    assert len(FRASES_41) == 55
    for tarea, banco, pieza in FRASES_41:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni quitar repetidos al filtrar, ni
    # crear calendario al aplicar uno, ni sacar el
    # mes al crear la columna segun condicion ni al
    # reves, ni renombrar al anadir valor fijo ni al
    # reves, ni repartir al ordenar ni al reves, ni
    # las repetidas al colocar por hora, ni ordenar
    # al calcular el ratio, ni comprobar al calcular
    # el tamano de muestra ni al reves.
    for tarea, pieza, negado in (
            ("quedarme solo con las facturas vencidas, no quitar repetidos", "filtrar",
             ("repetid", "quitar")),
            ("no quitar repetidos; quedarme solo con las facturas vencidas", "filtrar",
             ("repetid", "quitar")),
            ("marca cada fecha como laborable o festiva con el calendario, no crear un calendario nuevo", "aplicar_calendario",
             ("crear", "nuevo")),
            ("no crear un calendario nuevo; marca cada fecha como laborable o festiva con el calendario", "aplicar_calendario",
             ("crear", "nuevo")),
            ("añade una columna que ponga Alto si el importe es mayor y Bajo si no, no sacar el mes de la fecha", "columna_segun_condicion",
             ("mes", "fecha", "sacar")),
            ("no sacar el mes de la fecha; añade una columna que ponga Alto si el importe es mayor y Bajo si no", "columna_segun_condicion",
             ("mes", "fecha", "sacar")),
            ("sacar el mes de la fecha, no una columna según condición", "sacar_parte_fecha",
             ("condición",)),
            ("no una columna según condición; saca el mes de la fecha", "sacar_parte_fecha",
             ("condición",)),
            ("añade una columna llamada Canal con el texto Web en todas las filas, no renombrar columnas", "columna_valor_fijo",
             ("renombrar", "seleccionar")),
            ("no renombrar columnas; añade una columna llamada Canal con el texto Web en todas las filas", "columna_valor_fijo",
             ("renombrar", "seleccionar")),
            ("renombrar la columna Canal a Origen, no añadir una columna con valor fijo", "seleccionar_renombrar",
             ("fijo", "añadir")),
            ("no añadir una columna con valor fijo; renombra la columna Canal a Origen", "seleccionar_renombrar",
             ("fijo", "añadir")),
            ("ordena los repartos por hora, no repartir un total", "ordenar",
             ("repartir", "total")),
            ("no repartir un total; ordena los repartos por hora", "ordenar",
             ("repartir", "total")),
            ("repartir un total entre sedes, no ordenar los repartos", "repartir_total",
             ("ordenar",)),
            ("no ordenar los repartos; reparte un total entre las sedes", "repartir_total",
             ("ordenar",)),
            ("coloca las citas por hora sin quitar las repetidas", "ordenar",
             ("repetid", "quitar")),
            ("sin quitar las repetidas, coloca las citas por hora", "ordenar",
             ("repetid", "quitar")),
            ("calcular las visitas por hora, no ordenar las visitas", "calculadora",
             ("ordenar",)),
            ("no ordenar las visitas; calcula las visitas por hora", "calculadora",
             ("ordenar",)),
            ("cuántas personas hacen falta en la muestra para detectar el efecto, no comprobar la calidad", "variante_potencia",
             ("comprobar", "calidad")),
            ("no comprobar la calidad; cuántas personas hacen falta en la muestra para detectar el efecto", "variante_potencia",
             ("comprobar", "calidad")),
            ("comprobar que se cumplan las reglas de calidad, no calcular el tamaño de muestra", "comprobar_calidad",
             ("muestra", "tamaño")),
            ("no calcular el tamaño de muestra; comprueba que se cumplan las reglas de calidad", "comprobar_calidad",
             ("muestra", "tamaño")),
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
# ordenes (conservar solo lo que cumple, huecos en
# blanco que se eliminan, codigo con sus cifras, sin
# correspondencia en la otra fuente, actualizar un
# dato localizado por su codigo, moverse a la par y
# coste medio ponderado por las unidades).
FRASES_42 = [
("conserva solo los pedidos ya pagados de este mes","trabajo","filtrar"),
("mantén únicamente los clientes activos","trabajo","filtrar"),
("conservar solo las reservas confirmadas","trabajo","filtrar"),
("deja solo las facturas vencidas","trabajo","filtrar"),
("deja solo una copia de cada cliente repetido","trabajo","quitar_duplicados"),
("conserva un ejemplar de cada factura duplicada","trabajo","quitar_duplicados"),
("deja solo la última fila de cada cliente","trabajo","ultima_fila_grupo"),
("deja solo las columnas nombre e importe","trabajo","seleccionar_renombrar"),
("conserva solo los pedidos pagados, no quitar repetidos","trabajo","filtrar"),
("no quitar repetidos; conserva solo los pedidos pagados","trabajo","filtrar"),
("quitar repetidos, no conservar solo los pedidos pagados","trabajo","quitar_duplicados"),
("no conservar solo los pedidos pagados; quita los repetidos","trabajo","quitar_duplicados"),
("borra los huecos en blanco entre asientos","trabajo","quitar_filas_vacias"),
("quita los renglones completamente vacíos entre pedidos","trabajo","quitar_filas_vacias"),
("elimina las líneas totalmente en blanco del listado","trabajo","quitar_filas_vacias"),
("rellena los huecos en blanco con cero","trabajo","rellenar_vacios"),
("completa las casillas vacías con Sin asignar","trabajo","rellenar_vacios"),
("limpia los espacios de más sin borrar las filas en blanco","trabajo","recortar_espacios"),
("elimina los huecos completamente en blanco, no rellenar vacíos","trabajo","quitar_filas_vacias"),
("no rellenar vacíos; elimina los huecos completamente en blanco","trabajo","quitar_filas_vacias"),
("rellena los huecos en blanco con cero, no eliminar las filas vacías","trabajo","rellenar_vacios"),
("no eliminar las filas vacías; rellena los huecos en blanco con cero","trabajo","rellenar_vacios"),
("descartar las filas a las que les falte el teléfono en los campos marcados","trabajo","quitar_filas_con_celdas_vacias"),
("comprueba que cada código postal tenga cinco cifras","trabajo","comprobar_datos"),
("revisa si cada teléfono tiene nueve dígitos","trabajo","comprobar_datos"),
("verifica que cada referencia tenga ocho caracteres","trabajo","comprobar_datos"),
("comprueba que no falten datos ni haya importes negativos según mis reglas","trabajo","comprobar_calidad"),
("revisa la calidad de los datos y que cumplan las reglas","trabajo","comprobar_calidad"),
("revisa si cada código tiene trece cifras, no comprobar la calidad","trabajo","comprobar_datos"),
("no comprobar la calidad; revisa si cada código tiene trece cifras","trabajo","comprobar_datos"),
("comprobar la calidad según mis reglas, no revisar las cifras del código","trabajo","comprobar_calidad"),
("no revisar las cifras del código; comprueba la calidad según mis reglas","trabajo","comprobar_calidad"),
("quédate con los productos que no aparecen en el catálogo nuevo","trabajo","filas_sin_pareja"),
("deja los productos que no tienen equivalente en el catálogo nuevo","trabajo","filas_sin_pareja"),
("muestra los artículos sin correspondencia en el catálogo","trabajo","filas_sin_pareja"),
("deja solo los clientes que no están en la lista de bajas","trabajo","filas_sin_pareja"),
("buscar parecidos en otra tabla","r","buscar_parecidos"),
("unir dos tablas por su código","trabajo","unir_tablas"),
("comprobar si los dos grupos son equivalentes","r","variante_tost"),
("quédate con los artículos que no tienen correspondencia en el catálogo, no filtrar por estado","trabajo","filas_sin_pareja"),
("no filtrar por estado; quédate con los artículos que no tienen correspondencia en el catálogo","trabajo","filas_sin_pareja"),
("filtrar solo los artículos en stock, no buscar los que no tienen correspondencia en el catálogo","trabajo","filtrar"),
("no buscar los que no tienen correspondencia en el catálogo; filtra solo los artículos en stock","trabajo","filtrar"),
("filtrar solo los artículos en stock, no buscar los que no están en el catálogo","trabajo","filtrar"),
("no buscar los que no están en el catálogo; filtra solo los artículos en stock","trabajo","filtrar"),
("actualiza la dirección del proveedor buscándolo por su código","trabajo","modificar_valor"),
("cambia el precio del artículo localizado por su referencia única","trabajo","modificar_valor"),
("modifica el correo de la clienta identificada por su código","trabajo","modificar_valor"),
("pon el nuevo teléfono al cliente de código único","trabajo","modificar_valor"),
("suma las ventas por código de tienda","trabajo","agrupar_resumir"),
("buscar en otra tabla el teléfono por el código del cliente","trabajo","buscar_en_otra"),
("corrige esta casilla concreta mal tecleada","trabajo","modificar_unico_valor"),
("actualiza el teléfono del cliente por su código, no agrupar por código","trabajo","modificar_valor"),
("no agrupar por código; actualiza el teléfono del cliente por su código","trabajo","modificar_valor"),
("suma las ventas por código de tienda, no actualizar el teléfono del cliente","trabajo","agrupar_resumir"),
("no actualizar el teléfono del cliente; suma las ventas por código de tienda","trabajo","agrupar_resumir"),
("¿se mueven a la par la temperatura y el gasto eléctrico y con qué fuerza?","r","correlacion"),
("¿van de la mano las visitas y las ventas, y con qué intensidad?","r","correlacion"),
("medir la relación entre humedad y consumo de agua","r","correlacion"),
("calcular el consumo entre lecturas del contador","r","consumo_entre_lecturas"),
("consumo de agua entre la lectura de enero y la de febrero","r","consumo_entre_lecturas"),
("¿se mueven a la par la humedad y el consumo de agua, no calcular el consumo entre lecturas?","r","correlacion"),
("no calcular el consumo entre lecturas; ¿se mueven a la par la humedad y el consumo de agua?","r","correlacion"),
("calcular el consumo entre lecturas del contador, no medir si se mueven a la par","r","consumo_entre_lecturas"),
("no medir si se mueven a la par; calcula el consumo entre lecturas del contador","r","consumo_entre_lecturas"),
("precio medio por producto ponderado por las unidades vendidas","r","agrupar_resumir"),
("coste medio ponderado por kilos comprados en cada almacén","r","agrupar_resumir"),
("media ponderada del precio por las cantidades","r","agrupar_resumir"),
("media de ventas por canal","r","agrupar_resumir"),
("suma lo facturado por cada tienda","trabajo","agrupar_resumir"),
("coste de la receta según los ingredientes","r","coste_receta_producto"),
("precio por unidad de cada artículo","trabajo","calculadora"),
("coste medio por artículo ponderado por las unidades, no la calculadora de precio por unidad","r","agrupar_resumir"),
("no la calculadora de precio por unidad; coste medio por artículo ponderado por las unidades","r","agrupar_resumir"),
("calcula el precio por unidad de cada artículo, no la media ponderada por unidades","trabajo","calculadora"),
("no la media ponderada por unidades; calcula el precio por unidad de cada artículo","trabajo","calculadora"),
]


def test_frases_aterriza_por_oficio_11():
    assert len(FRASES_42) == 76
    for tarea, banco, pieza in FRASES_42:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni quitar repetidos al conservar solo ni
    # al reves, ni rellenar al eliminar los huecos ni al
    # reves, ni la calidad al revisar las cifras ni al
    # reves, ni filtrar al quedarse sin correspondencia
    # ni al reves, ni agrupar al actualizar por codigo
    # ni al reves, ni las lecturas al moverse a la par
    # ni al reves, ni la calculadora al ponderar ni la
    # media ponderada al calcular el precio por unidad.
    for tarea, pieza, negado in (
            ("conserva solo los pedidos pagados, no quitar repetidos", "filtrar",
             ("repetid", "quitar")),
            ("no quitar repetidos; conserva solo los pedidos pagados", "filtrar",
             ("repetid", "quitar")),
            ("quitar repetidos, no conservar solo los pedidos pagados", "quitar_duplicados",
             ("conservar", "filtrar")),
            ("no conservar solo los pedidos pagados; quita los repetidos", "quitar_duplicados",
             ("conservar", "filtrar")),
            ("elimina los huecos completamente en blanco, no rellenar vacíos", "quitar_filas_vacias",
             ("rellenar",)),
            ("no rellenar vacíos; elimina los huecos completamente en blanco", "quitar_filas_vacias",
             ("rellenar",)),
            ("rellena los huecos en blanco con cero, no eliminar las filas vacías", "rellenar_vacios",
             ("eliminar", "filas")),
            ("no eliminar las filas vacías; rellena los huecos en blanco con cero", "rellenar_vacios",
             ("eliminar", "filas")),
            ("revisa si cada código tiene trece cifras, no comprobar la calidad", "comprobar_datos",
             ("calidad",)),
            ("no comprobar la calidad; revisa si cada código tiene trece cifras", "comprobar_datos",
             ("calidad",)),
            ("comprobar la calidad según mis reglas, no revisar las cifras del código", "comprobar_calidad",
             ("cifras", "código")),
            ("no revisar las cifras del código; comprueba la calidad según mis reglas", "comprobar_calidad",
             ("cifras", "código")),
            ("quédate con los artículos que no tienen correspondencia en el catálogo, no filtrar por estado", "filas_sin_pareja",
             ("filtrar",)),
            ("no filtrar por estado; quédate con los artículos que no tienen correspondencia en el catálogo", "filas_sin_pareja",
             ("filtrar",)),
            ("filtrar solo los artículos en stock, no buscar los que no tienen correspondencia en el catálogo", "filtrar",
             ("correspondencia", "catálogo")),
            ("no buscar los que no tienen correspondencia en el catálogo; filtra solo los artículos en stock", "filtrar",
             ("correspondencia", "catálogo")),
            ("filtrar solo los artículos en stock, no buscar los que no están en el catálogo", "filtrar",
             ("catálogo",)),
            ("no buscar los que no están en el catálogo; filtra solo los artículos en stock", "filtrar",
             ("catálogo",)),
            ("actualiza el teléfono del cliente por su código, no agrupar por código", "modificar_valor",
             ("agrupar",)),
            ("no agrupar por código; actualiza el teléfono del cliente por su código", "modificar_valor",
             ("agrupar",)),
            ("suma las ventas por código de tienda, no actualizar el teléfono del cliente", "agrupar_resumir",
             ("actualizar", "teléfono")),
            ("no actualizar el teléfono del cliente; suma las ventas por código de tienda", "agrupar_resumir",
             ("actualizar", "teléfono")),
            ("¿se mueven a la par la humedad y el consumo de agua, no calcular el consumo entre lecturas?", "correlacion",
             ("lecturas", "calcular")),
            ("no calcular el consumo entre lecturas; ¿se mueven a la par la humedad y el consumo de agua?", "correlacion",
             ("lecturas", "calcular")),
            ("calcular el consumo entre lecturas del contador, no medir si se mueven a la par", "consumo_entre_lecturas",
             ("mueven",)),
            ("no medir si se mueven a la par; calcula el consumo entre lecturas del contador", "consumo_entre_lecturas",
             ("mueven",)),
            ("coste medio por artículo ponderado por las unidades, no la calculadora de precio por unidad", "agrupar_resumir",
             ("calculadora",)),
            ("no la calculadora de precio por unidad; coste medio por artículo ponderado por las unidades", "agrupar_resumir",
             ("calculadora",)),
            ("calcula el precio por unidad de cada artículo, no la media ponderada por unidades", "calculadora",
             ("ponderada",)),
            ("no la media ponderada por unidades; calcula el precio por unidad de cada artículo", "calculadora",
             ("ponderada",)),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea


FRASES_43 = [
("quédate con un solo registro por cliente, el de su compra más reciente","trabajo","ultima_fila_grupo"),
("conserva una única ficha por socio, la de su visita más nueva","trabajo","ultima_fila_grupo"),
("una sola fila por tienda, la del cierre más reciente","trabajo","ultima_fila_grupo"),
("déjame un único renglón por artículo, el de su último movimiento","trabajo","ultima_fila_grupo"),
("de cada paciente deja una sola línea, la de su revisión más reciente","trabajo","ultima_fila_grupo"),
("deja solo las facturas pendientes de cobro","trabajo","filtrar"),
("conserva únicamente los pedidos pagados","trabajo","filtrar"),
("deja una sola copia de cada factura repetida","trabajo","quitar_duplicados"),
("quedarme con un ejemplar de lo que aparece calcado varias veces","trabajo","quitar_duplicados"),
("quédate con las diez primeras filas del listado","trabajo","tomar_muestra"),
("deja solo las columnas de nombre y teléfono","trabajo","seleccionar_renombrar"),
("deja una sola línea por proveedor, la más reciente, no filtrar por estado","trabajo","ultima_fila_grupo"),
("no filtrar por estado; deja una sola línea por proveedor, la más reciente","trabajo","ultima_fila_grupo"),
("filtra solo los proveedores activos, no quedarte con la línea más reciente de cada uno","trabajo","filtrar"),
("no quedarte con la línea más reciente de cada proveedor; filtra solo los activos","trabajo","filtrar"),
("quita las copias repetidas, no dejar una sola línea por proveedor con la más reciente","trabajo","quitar_duplicados"),
("no dejar una sola línea por proveedor con la más reciente; quita las copias repetidas","trabajo","quitar_duplicados"),
("deja una sola línea por proveedor, la más reciente, no quitar repetidos","trabajo","ultima_fila_grupo"),
("no quitar repetidos; deja una sola línea por proveedor, la más reciente","trabajo","ultima_fila_grupo"),
("qué porcentaje de lo facturado supone el alquiler en cada tienda","r","agrupar_resumir"),
("tanto por ciento de las ventas que se lleva el transporte por cada sede","r","agrupar_resumir"),
("qué parte en tanto por ciento de lo vendido representa cada canal en cada zona","r","agrupar_resumir"),
("porcentaje de los ingresos que aporta cada familia en cada local","r","agrupar_resumir"),
("de lo cobrado, qué tanto por ciento corresponde a comisiones en cada oficina","r","agrupar_resumir"),
("qué porcentaje de pedidos llega tarde","r","frecuencias"),
("qué tanto por ciento de entregas viene con retraso","r","frecuencias"),
("calcula en cada fila qué tanto por ciento es el descuento sobre el precio","trabajo","calculadora"),
("qué tanto por ciento me queda de lo que cobro tras pagar el coste","trabajo","calculadora"),
("qué porcentaje del total vende cada sede","r","agrupar_resumir"),
("cuántas veces sale cada estado y qué porcentaje es","r","frecuencias"),
("qué tanto por ciento de lo ingresado se lleva el alquiler en cada local, no contar valores","r","agrupar_resumir"),
("no contar valores; qué tanto por ciento de lo ingresado se lleva el alquiler en cada local","r","agrupar_resumir"),
("qué porcentaje de pedidos llega tarde, no el tanto por ciento de lo ingresado por local","r","frecuencias"),
("no el tanto por ciento de lo ingresado por local; qué porcentaje de pedidos llega tarde","r","frecuencias"),
("calcula en cada fila el tanto por ciento de descuento sobre el precio, no lo que se lleva el alquiler en cada local","trabajo","calculadora"),
("no lo que se lleva el alquiler en cada local; calcula en cada fila el tanto por ciento de descuento sobre el precio","trabajo","calculadora"),
]


def test_frases_aterriza_por_oficio_12():
    assert len(FRASES_43) == 36
    for tarea, banco, pieza in FRASES_43:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco_final"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Lo negado no se nombra en el destino, en ambos
    # ordenes: ni filtrar al dejar una sola linea, la
    # mas reciente, ni al reves, ni quitar repetidos al
    # dejarla ni al reves, ni contar valores al pedir el
    # tanto por ciento por local ni al reves, ni la
    # parte por local al calcular en cada fila ni al
    # reves.
    for tarea, pieza, negado in (
            ("deja una sola línea por proveedor, la más reciente, no filtrar por estado", "ultima_fila_grupo",
             ("filtrar",)),
            ("no filtrar por estado; deja una sola línea por proveedor, la más reciente", "ultima_fila_grupo",
             ("filtrar",)),
            ("filtra solo los proveedores activos, no quedarte con la línea más reciente de cada uno", "filtrar",
             ("última", "reciente")),
            ("no quedarte con la línea más reciente de cada proveedor; filtra solo los activos", "filtrar",
             ("última", "reciente")),
            ("deja una sola línea por proveedor, la más reciente, no quitar repetidos", "ultima_fila_grupo",
             ("repetid", "quitar")),
            ("no quitar repetidos; deja una sola línea por proveedor, la más reciente", "ultima_fila_grupo",
             ("repetid", "quitar")),
            ("quita las copias repetidas, no dejar una sola línea por proveedor con la más reciente", "quitar_duplicados",
             ("última", "reciente")),
            ("no dejar una sola línea por proveedor con la más reciente; quita las copias repetidas", "quitar_duplicados",
             ("última", "reciente")),
            ("qué tanto por ciento de lo ingresado se lleva el alquiler en cada local, no contar valores", "agrupar_resumir",
             ("contar", "valores")),
            ("no contar valores; qué tanto por ciento de lo ingresado se lleva el alquiler en cada local", "agrupar_resumir",
             ("contar", "valores")),
            ("qué porcentaje de pedidos llega tarde, no el tanto por ciento de lo ingresado por local", "frecuencias",
             ("ingresado", "local")),
            ("no el tanto por ciento de lo ingresado por local; qué porcentaje de pedidos llega tarde", "frecuencias",
             ("ingresado", "local")),
            ("calcula en cada fila el tanto por ciento de descuento sobre el precio, no lo que se lleva el alquiler en cada local", "calculadora",
             ("alquiler", "local")),
            ("no lo que se lleva el alquiler en cada local; calcula en cada fila el tanto por ciento de descuento sobre el precio", "calculadora",
             ("alquiler", "local")),
            ):
        destino = resolver_intencion(tarea)[0]
        assert destino["pieza_id"] == pieza, tarea
        texto = " ".join(
            str(destino.get(clave, ""))
            for clave in ("titulo", "familia", "porque"))
        for palabra in negado:
            assert palabra not in texto.lower(), tarea
