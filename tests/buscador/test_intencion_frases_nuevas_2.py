"""Frases nuevas en su pieza: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)


def test_frases_tarjetas_2():
    # Frases: los tres graves de banco
    # equivocado y los dos menores caen en su pieza
    # destacada por los huecos: sacar filas con formato
    # erroneo no extrae patrones, verificar segun mis
    # reglas comprueba la calidad, revisar que el fichero
    # traiga las columnas previstas comprueba los datos
    # que llegan, restar en cada fila es la calculadora
    # aunque un operando se llame total y restar la fecha
    # prevista de la real en cada fila no preve ni compara.
    for tarea, banco, pieza in (
            ("Saca los movimientos que traen el importe con "
             "formato erróneo", "trabajo",
             "quitar_filas_con_errores"),
            ("Verifica según mis reglas que ninguna edad "
             "pase de ciento veinte y que el NIF tenga letra",
             "trabajo", "comprobar_calidad"),
            ("Antes de empezar, revisa que el fichero traiga "
             "las columnas previstas y cada una con su tipo",
             "trabajo", "comprobar_datos"),
            ("Resta en cada saco el peso del envase del peso "
             "total para el peso neto", "trabajo",
             "calculadora"),
            ("En cada préstamo calcula los días de demora "
             "restando la fecha de devolución prevista de la "
             "real", "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
        assert destinos[0]["destacada"] is True, tarea
    # La misma estructura de huecos con otras palabras.
    for tarea, banco, pieza in (
            ("Retira los apuntes que vienen con la fecha en "
             "formato erróneo", "trabajo",
             "quitar_filas_con_errores"),
            ("Elimina las líneas con errores de formato en "
             "el importe", "trabajo",
             "quitar_filas_con_errores"),
            ("Comprueba con mis reglas que la edad no pase "
             "de ciento veinte", "trabajo",
             "comprobar_calidad"),
            ("Revisa que el archivo tenga las columnas "
             "previstas y su tipo", "trabajo",
             "comprobar_datos"),
            ("Antes de tocar nada verifica que la tabla "
             "traiga los campos previstos", "trabajo",
             "comprobar_datos"),
            ("Resta en cada caja el peso del cartón del peso "
             "total", "trabajo", "calculadora"),
            ("En cada pedido resta el descuento del importe "
             "total", "trabajo", "calculadora"),
            ("En cada envío calcula los días de demora "
             "restando la fecha prevista de la real",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Vecinas que no deben cambiar de destino: extraer de
    # un texto y ensenar las filas con errores no las
    # quita, la estructura que llega y el patron sin
    # reglas son comprobar datos, traer de otra tabla
    # busca en otra, contar veces es frecuencias, el
    # total por cada ruta agrupa clasico, los dias entre
    # fechas sin resta afirmada y sumar dias a una fecha
    # son del banco R, y prever y comparar a secas siguen
    # en su pieza.
    for tarea, banco, pieza in (
            ("Extrae los códigos postales del texto de las "
             "direcciones", "r", "extraer_patrones"),
            ("Saca los correos electrónicos de las notas de "
             "los clientes", "r", "extraer_patrones"),
            ("Enséñame las filas con errores de formato",
             "trabajo", "ver_filas_con_errores"),
            ("muéstrame las filas apartadas con el motivo "
             "del error", "trabajo", "ver_filas_con_errores"),
            ("no quiero quitar las filas con errores, quiero "
             "verlas apartadas con su motivo", "trabajo",
             "ver_filas_con_errores"),
            ("Comprueba que ningún importe sea negativo y "
             "que el correo tenga arroba, según mis reglas",
             "trabajo", "comprobar_calidad"),
            ("Revisa si la tabla que acaba de llegar trae "
             "las columnas y los tipos que espero",
             "trabajo", "comprobar_datos"),
            ("revisa el patrón de cada referencia, sin "
             "reglas de calidad", "trabajo",
             "comprobar_datos"),
            ("Trae la tarifa del catálogo de servicios a "
             "cada parte según su código de servicio",
             "trabajo", "buscar_en_otra"),
            ("Cuenta cuántas veces aparece cada valor de "
             "peso", "r", "frecuencias"),
            ("Total de kilos recogidos por cada ruta de "
             "reparto", "trabajo", "agrupar_resumir"),
            ("Suma en cada pedido el importe y los gastos "
             "de envío para el total a pagar", "trabajo",
             "calculadora"),
            ("Cuántos días pasan entre la fecha del pedido "
             "y la de entrega en cada fila", "r",
             "calcular_fechas"),
            ("Suma treinta días a la fecha de emisión para "
             "sacar la fecha de vencimiento de cada factura",
             "r", "calcular_fechas"),
            ("Prevé las reservas de los próximos seis meses "
             "a partir de la serie mensual que tengo", "r",
             "serie_temporal"),
            ("Compara el gasto medio entre las dos tiendas",
             "r", "comparar_grupos"),
            ("Media de consumo por tarifa, no el total "
             "agrupado clásico", "r", "agrupar_resumir"),
            ("Cuenta las visitas por museo sin filtrar "
             "ningún tipo de entrada", "trabajo",
             "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea


def test_frases_tarjetas_3():
    # La estructura afirmada manda sobre la vecina del
    # banco equivocado:
    # mediar entre dos columnas y los días sin registro
    # son del banco R, restar para cada fila y las noches
    # restando fechas son la calculadora de Trabajo, y
    # las combinaciones, lo pedido frente a lo recibido,
    # traer el dato que corresponde a cada fila, la
    # subida a todos los precios y la mediana por grupo
    # en R aterrizan en su pieza.
    for tarea, banco, pieza in (
            ("Comprueba si la satisfacción media entre la "
             "calidad percibida y la intención de recompra",
             "r", "mediacion"),
            ("Señala los días sin ningún registro de ventas "
             "en cada tienda durante el trimestre",
             "r", "huecos_ausencia"),
            ("Para cada saco de pienso, resta el peso del "
             "envase del peso total y deja el peso neto",
             "trabajo", "calculadora"),
            ("En cada habitación del hotel, calcula las "
             "noches restando la fecha de entrada de la de "
             "salida", "trabajo", "calculadora"),
            ("Una visita por técnico y día laborable: "
             "genera todas las combinaciones posibles y "
             "señala las que faltan",
             "trabajo", "generar_esperadas"),
            ("Compara las cantidades pedidas con las "
             "recibidas y señala las diferencias por "
             "artículo", "r", "comparar_cantidades"),
            ("Trae de la tabla de proveedores el plazo de "
             "pago que corresponde a cada artículo del "
             "almacén", "trabajo", "buscar_en_otra"),
            ("Aplica de una vez una subida del tres por "
             "ciento a todos los precios de la carta del "
             "restaurante", "trabajo", "modificar_valor"),
            ("Quiero la mediana de edad por curso calculada "
             "en el banco R, sin agrupar en Trabajo",
             "r", "agrupar_resumir"),
            ("Para cada empleado, calcula el salario neto "
             "restando las retenciones del salario bruto",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
        assert destinos[0]["destacada"] is True, tarea
    # La misma estructura de huecos con otras palabras.
    for tarea, banco, pieza in (
            ("Comprueba si la confianza media entre el "
             "precio y la compra repetida", "r", "mediacion"),
            ("Mira si el apoyo del equipo hace de puente "
             "entre la carga de trabajo y el agotamiento",
             "r", "mediacion"),
            ("Señala las semanas sin ningún pedido en cada "
             "delegación durante el año",
             "r", "huecos_ausencia"),
            ("Marca los días sin movimientos de la cuenta "
             "en el trimestre", "r", "huecos_ausencia"),
            ("Para cada caja, resta el peso del cartón del "
             "peso total y deja el peso neto",
             "trabajo", "calculadora"),
            ("Para cada estancia calcula las noches "
             "restando la fecha de llegada de la de salida",
             "trabajo", "calculadora"),
            ("Genera todas las combinaciones de tienda y "
             "mes y señala las que faltan",
             "trabajo", "generar_esperadas"),
            ("Señala las diferencias entre lo facturado y "
             "lo cobrado por cliente",
             "r", "comparar_cantidades"),
            ("Busca en la lista de tarifas el precio que "
             "corresponde a cada servicio",
             "trabajo", "buscar_en_otra"),
            ("Rebaja todos los precios un cinco por ciento",
             "trabajo", "modificar_valor")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Vecinas que no deben cambiar de destino: comparar
    # la media entre grupos y la media por canal no
    # median, comprobar la calidad sigue en Trabajo, las
    # filas sin pareja emparejan con otra tabla, contar
    # veces es frecuencias, los días entre fechas sin
    # resta y sumar días a una fecha son del banco R,
    # crear el calendario no genera combinaciones,
    # revisar la estructura que llega comprueba datos,
    # la columna nueva con descuento es calculadora y
    # la mediana de la columna entera sin separar es
    # descriptivos.
    for tarea, banco, pieza in (
            ("Compara la media entre las dos tiendas",
             "r", "comparar_grupos"),
            ("Media de ventas por canal",
             "r", "agrupar_resumir"),
            ("Comprueba la calidad de los datos según mis "
             "reglas", "trabajo", "comprobar_calidad"),
            ("Filas de pedidos sin pareja en la otra tabla "
             "de cobros", "trabajo", "filas_sin_pareja"),
            ("Cuenta cuántas veces aparece cada valor de "
             "peso", "r", "frecuencias"),
            ("Cuántos días pasan entre la fecha del pedido "
             "y la de entrega en cada fila",
             "r", "calcular_fechas"),
            ("Suma treinta días a la fecha de emisión para "
             "sacar la fecha de vencimiento de cada "
             "factura", "r", "calcular_fechas"),
            ("Haz una tabla con todos los días del año que "
             "viene, uno por fila",
             "trabajo", "crear_calendario"),
            ("Revisa que el fichero traiga las columnas "
             "previstas y cada una con su tipo",
             "trabajo", "comprobar_datos"),
            ("Calcula una columna nueva con el precio con "
             "un diez por ciento de descuento en cada fila",
             "trabajo", "calculadora"),
            ("Quiero la media y la mediana de todos los "
             "importes juntos, sin separar por tienda",
             "r", "descriptivos"),
            ("Mediana de gasto por canal",
             "r", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea


def test_frases_seis_menores():
    # Los 6 menores de  corregidos por la
    # ficha de cada pieza, con vecinas no probadas de la
    # misma familia y las vecinas que no deben cambiar.
    for tarea, banco, pieza in (
            ("Separa las inscripciones a las que les falta "
             "el correo electrónico para pedirlo",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Aparta los clientes sin teléfono para "
             "llamarlos luego",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Excluye los apuntes cuyo importe no tiene un "
             "formato válido",
             "trabajo", "quitar_filas_con_errores"),
            ("Elimina los registros con el IBAN mal formado",
             "trabajo", "quitar_filas_con_errores"),
            ("Combina ventas y vendedores por el código de "
             "vendedor en una sola tabla",
             "trabajo", "unir_tablas"),
            ("Fusiona pedidos y clientes por el código de "
             "cliente", "trabajo", "unir_tablas"),
            ("Contrasta si el peso medio de las bolsas "
             "difiere de los 250 gramos anunciados",
             "r", "variante_una_muestra"),
            ("Comprueba si el contenido medio difiere de "
             "los 500 ml de la etiqueta",
             "r", "variante_una_muestra"),
            ("Segmenta usuarios por frecuencia de compra y "
             "recencia de la última visita",
             "r", "segmentar_por_comportamiento"),
            ("Agrupa clientes por hábitos y última compra",
             "r", "segmentar_por_comportamiento"),
            ("Cuánto se ha ingresado en cada caja este mes",
             "trabajo", "agrupar_resumir"),
            ("Total cobrado por caja esta semana",
             "trabajo", "agrupar_resumir"),
            # Vecinas que no deben cambiar de destino.
            ("Compara la media entre las dos tiendas",
             "r", "comparar_grupos"),
            ("Comprueba el formato del correo de cada "
             "cliente", "trabajo", "comprobar_datos"),
            ("Genera todas las combinaciones esperadas de "
             "sede y mes", "trabajo", "generar_esperadas"),
            ("Segmenta las filas por parecido entre sí",
             "r", "clustering"),
            ("Segmenta por tramos de gasto anual, sin "
             "clustering de comportamiento",
             "r", "segmentar_por_valor"),
            ("Repite los mismos pasos de limpieza para "
             "cada sede por separado",
             "trabajo", "repetir_por_cada"),
            ("Arqueo de caja: cuánto falta frente a lo "
             "esperado", "r", "comparar_cantidades"),
            ("Rellena el correo que falta en las "
             "inscripciones", "trabajo", "rellenar_vacios"),
            ("Para cada caja, resta el peso del embalaje "
             "del peso total y deja el neto",
             "trabajo", "calculadora"),
            ("Ordena las inscripciones sin separar las que "
             "les falta el correo", "trabajo", "ordenar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_tarjetas_4():
    # Las 11 falladas  (4 graves y 7
    # menores), corregidas por la ficha de cada pieza,
    # con vecinas no probadas de la misma familia y las
    # vecinas que no deben cambiar.
    for tarea, banco, pieza in (
            ("Une en una sola lista, una tras otra, las "
             "altas de marzo y las de abril del gimnasio",
             "trabajo", "apilar"),
            ("Pon las ventas de enero y febrero una tras "
             "otra en una sola tabla", "trabajo", "apilar"),
            ("Une nombre y apellidos en una sola columna",
             "trabajo", "unir_columnas"),
            ("Crea una tabla con un día por fila entre el "
             "1 de enero y el 31 de diciembre",
             "trabajo", "crear_calendario"),
            ("Genera una lista con un mes por fila entre "
             "enero y diciembre",
             "trabajo", "crear_calendario"),
            ("Cuántos días pasan entre el 3 de enero y el "
             "20 de febrero", "r", "calcular_fechas"),
            ("Crea una columna con el prefijo de dos "
             "letras de cada referencia",
             "trabajo", "parte_texto"),
            ("Saca una columna con el sufijo de tres "
             "dígitos de cada código",
             "trabajo", "parte_texto"),
            ("Crea una columna nueva multiplicando precio "
             "por cantidad", "trabajo", "calculadora"),
            ("Compara a la vez peso, altura y tensión "
             "entre los dos programas de entrenamiento",
             "r", "variante_manova"),
            ("Compara al mismo tiempo ingresos, gastos y "
             "margen entre las dos tiendas",
             "r", "variante_manova"),
            ("Compara la media entre las dos tiendas",
             "r", "comparar_grupos"),
            ("Peso total entregado por cada furgoneta "
             "esta semana", "trabajo", "agrupar_resumir"),
            ("Peso total cargado por cada camión esta "
             "semana", "trabajo", "agrupar_resumir"),
            ("Qué peso tiene cada canal en el total de "
             "ventas", "r", "agrupar_resumir"),
            ("Cuánto se gastó en cada obra durante el año",
             "trabajo", "agrupar_resumir"),
            ("Cuánto se facturó en cada proyecto este "
             "trimestre", "trabajo", "agrupar_resumir"),
            ("Media de gasto en cada obra",
             "r", "agrupar_resumir"),
            ("Deja los nombres de pueblos sin tildes "
             "manteniendo las mayúsculas como están",
             "trabajo", "quitar_acentos"),
            ("Deja los apellidos sin acentos manteniendo "
             "las minúsculas como están",
             "trabajo", "quitar_acentos"),
            ("Pasa los nombres a mayúsculas conservando "
             "las tildes", "trabajo", "mayusculas"),
            ("Pon todos los productos ordenados por "
             "unidades vendidas, sin recortar a los diez "
             "primeros", "trabajo", "ordenar"),
            ("Ordena los clientes por gasto, sin limitar "
             "a los veinte primeros",
             "trabajo", "ordenar"),
            ("Quédate con los diez productos más vendidos",
             "r", "ranking_top_n"),
            ("En cada saco, peso neto quitando la tara "
             "del peso bruto", "trabajo", "calculadora"),
            ("En cada paquete, neto quitando el embalaje "
             "del bruto", "trabajo", "calculadora"),
            ("En cada sueldo, neto igual a bruto menos "
             "retenciones y cotizaciones",
             "trabajo", "calculadora"),
            ("En cada factura, total igual a base más IVA",
             "trabajo", "calculadora"),
            ("En cada estancia, duración en noches entre "
             "llegada y salida", "trabajo", "calculadora"),
            ("En cada reserva, duración en noches entre "
             "entrada y salida", "trabajo", "calculadora"),
            ("Duración media de cada estancia por hotel",
             "r", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    # Lo negado no se propone: el recorte a los diez
    # primeros vetado no deja entrar el ranking.
    destinos = resolver_intencion(
        "Pon todos los productos ordenados por unidades "
        "vendidas, sin recortar a los diez primeros")
    assert "ranking_top_n" not in [
        d["pieza_id"] for d in destinos]


def test_frases_comprobar_con_mis_normas_es_calidad():
    # Comprobar con mis normas
    # es comprobar calidad aunque la norma hable de
    # solapes; sin normas, los solapes siguen en R y lo
    # negado no se propone.
    for tarea, banco, pieza in (
            ("Comprueba con mis normas que ninguna cita se "
             "solape con otra del mismo sillón",
             "trabajo", "comprobar_calidad"),
            ("Verifica según mis reglas que ningún importe "
             "sea negativo", "trabajo", "comprobar_calidad"),
            ("Valida con tus criterios que no haya "
             "duplicados", "trabajo", "comprobar_calidad"),
            ("Qué citas se pisan en el horario del sillón",
             "r", "detectar_solapes"),
            ("Comprueba el formato de los correos",
             "trabajo", "comprobar_datos")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Sin comprobar con mis normas, dime qué citas se "
        "solapan")
    assert "comprobar_calidad" not in [
        d["pieza_id"] for d in destinos]


def test_frases_cuantas_y_que_porcentaje_es_frecuencias():
    # Cuantas por cada canal y
    # que porcentaje representa cada uno es contar
    # valores y proporciones; el porcentaje por grupo
    # sin conteo sigue en agrupar en R.
    for tarea, banco, pieza in (
            ("Cuántas reservas entran por cada canal del "
             "hotel y qué porcentaje representa cada uno",
             "r", "frecuencias"),
            ("Cuántos pedidos llegan por cada tienda y qué "
             "proporción supone cada una",
             "r", "frecuencias"),
            ("Porcentaje de ventas por cada canal",
             "r", "agrupar_resumir"),
            ("Media de gasto por cada canal",
             "r", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_ocho_fichas_en_su_pieza():
    # Cada tienda en su
    # columna, contra lo prometido, A/B, necesidades,
    # segmentos por tramos, texto con huecos y
    # calculadora de dias y de mas/menos, con vecinas.
    for tarea, banco, pieza in (
            ("Deja cada tienda en su columna con las "
             "ventas de cada mes en filas",
             "trabajo", "filas_a_columnas"),
            ("Las notas de cada trimestre vienen en "
             "columnas y las quiero en filas",
             "trabajo", "columnas_a_filas"),
            ("¿Difiere el llenado medio de las botellas "
             "del litro prometido? Contrástalo",
             "r", "variante_una_muestra"),
            ("A/B entre dos asuntos de correo: cuál abre "
             "más y si la diferencia es real",
             "r", "variante_ab"),
            ("Necesidades de compra de piezas según stock "
             "y pedidos previstos",
             "r", "necesidades_fabricar_comprar"),
            ("Prever las ventas del mes que viene",
             "r", "serie_temporal"),
            ("Segmentos de socios por tramos de cuota: "
             "baja, media y alta",
             "r", "segmentar_por_valor"),
            ("Segmenta clientes por frecuencia y recencia "
             "de compra",
             "r", "segmentar_por_comportamiento"),
            ("Escribe el resumen de ventas con los huecos "
             "rellenados, sin gráficos",
             "r", "texto_huecos"),
            ("Rellena los huecos de la tabla con cero",
             "trabajo", "rellenar_vacios"),
            ("En cada factura, días de retraso entre "
             "vencimiento y cobro real",
             "trabajo", "calculadora"),
            ("Días transcurridos entre la solicitud y la "
             "resolución de cada expediente",
             "r", "calcular_fechas"),
            ("En cada producto, existencias al cierre: "
             "inicial más compras menos ventas",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Escribe el resumen de ventas con los huecos "
        "rellenados, sin gráficos")
    assert "grafico" not in [
        d["pieza_id"] for d in destinos]


def test_frases_trece_fichas_en_su_pieza():
    # Sin dato, sin pareja,
    # lista tras otra, columnas que exige, duplicar la
    # hoja, parte de la fecha, ranking con mayor, A/B
    # con significacion, historico, saltos, elegir
    # tabla, segmentos por nivel y recorte negado.
    for tarea, banco, pieza in (
            ("Aparta los alumnos sin número de cuenta "
             "para pedírselo",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Deja solo los envíos cuya ruta no existe en "
             "la tabla de rutas",
             "trabajo", "filas_sin_pareja"),
            ("Junta en una sola tabla, una lista tras "
             "otra, las reservas de las dos salas",
             "trabajo", "apilar"),
            ("Une las dos tablas por el código de cliente",
             "trabajo", "unir_tablas"),
            ("Deja el listado de socios con las columnas "
             "que exige la federación, en su orden",
             "trabajo", "mapear"),
            ("Duplica la hoja de pedidos y trabaja sobre "
             "la copia", "trabajo", "duplicar_tabla"),
            ("Quita las filas duplicadas de clientes",
             "trabajo", "quitar_duplicados"),
            ("Extrae el día de la semana de cada cita en "
             "una columna nueva",
             "trabajo", "sacar_parte_fecha"),
            ("Las tres tiendas con mayor facturación del "
             "trimestre, en orden", "r", "ranking_top_n"),
            ("Ordena todas las tiendas por facturación",
             "trabajo", "ordenar"),
            ("Experimento A/B con dos precios para ver "
             "cuál vende más y su significación",
             "r", "variante_ab"),
            ("Cambios de cuota de cada socio a lo largo "
             "del tiempo, con desde y hasta",
             "r", "historico_cambios"),
            ("Detecta saltos repentinos en la ocupación "
             "del hotel", "r", "cambios_bruscos"),
            ("Qué tabla de productos conviene usar según "
             "su calidad y cobertura", "r", "elegir_tabla"),
            ("Segmentos por nivel de cuota, sin "
             "clustering de uso",
             "r", "segmentar_por_valor"),
            ("Pon todos los vendedores ordenados por "
             "ventas, sin quedarte con los cinco primeros",
             "trabajo", "ordenar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Pon todos los vendedores ordenados por ventas, "
        "sin quedarte con los cinco primeros")
    assert "ranking_top_n" not in [
        d["pieza_id"] for d in destinos]


def test_frases_trece_fichas_en_su_pieza_2():
    # Valor que tocaba,
    # comprobar tipos, numerar, valor fijo, corregir
    # valores y una celda, metaanalisis, red, tiempo
    # transcurrido, patrones en texto, huecos de
    # ausencia y calculadora de retraso y margen.
    for tarea, banco, pieza in (
            ("Para cada cuota, qué importe tocaba ese mes "
             "según el histórico de cuotas",
             "trabajo", "valor_vigente_fecha"),
            ("Comprueba que la hoja de inventario trae "
             "referencia, unidades y precio con su tipo "
             "correcto", "trabajo", "comprobar_datos"),
            ("Numera los alumnos de la lista desde el uno "
             "en adelante", "trabajo", "numerar_filas"),
            ("Crea una columna que diga «curso 2026» en "
             "cada matrícula",
             "trabajo", "columna_valor_fijo"),
            ("Corrige las unidades de los pedidos P-512 y "
             "P-519 según el albarán",
             "trabajo", "modificar_valor"),
            ("Solo esta celda de la nota del alumno 12 "
             "está mal; pon la correcta",
             "trabajo", "modificar_unico_valor"),
            ("Metaanálisis de las pruebas de cada tienda "
             "sobre la nueva disposición",
             "r", "meta_analisis"),
            ("Red de productos que suelen ir en el mismo "
             "pedido", "r", "red_relaciones"),
            ("Tiempo transcurrido entre la avería y su "
             "reparación en días laborables",
             "r", "calcular_fechas"),
            ("Extrae las matrículas escondidas en el "
             "texto de los partes",
             "r", "extraer_patrones"),
            ("Señala las semanas sin partes de trabajo, "
             "sin rellenar los huecos",
             "r", "huecos_ausencia"),
            ("En cada obra, días de retraso entre fin "
             "previsto y fin real",
             "trabajo", "calculadora"),
            ("En cada plato, margen quitando el coste de "
             "la receta al precio",
             "trabajo", "calculadora"),
            ("Coste de la receta de cada plato con sus "
             "ingredientes", "r", "coste_receta_producto")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Señala las semanas sin partes de trabajo, sin "
        "rellenar los huecos")
    assert "rellenar_vacios" not in [
        d["pieza_id"] for d in destinos]


def test_frases_trece_fichas_en_su_pieza_3():
    # Deja aparte sin dato,
    # numero de orden, duplicar inventario, hora de
    # cada registro, vencen pronto, cambios bruscos,
    # huecos de ausencia, tramos bajo/alto, clustering
    # nombrado, documento con huecos, colocar todas y
    # existencias tras entradas y salidas.
    for tarea, banco, pieza in (
            ("Deja aparte los partes de avería sin "
             "matrícula del vehículo",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Pon número de orden a cada reserva "
             "empezando en 1", "trabajo", "numerar_filas"),
            ("Duplica el inventario para hacer pruebas de "
             "ajuste sin alterar el original",
             "trabajo", "duplicar_tabla"),
            ("Saca la hora de cada registro de entrada en "
             "una columna aparte",
             "trabajo", "sacar_parte_fecha"),
            ("Contratos que vencen pronto con fecha y "
             "días restantes",
             "r", "vencimientos_caducidades"),
            ("Suma 30 días a la fecha de factura para el "
             "vencimiento", "r", "calcular_fechas"),
            ("Cambios bruscos en la temperatura de la "
             "cámara que pasen del límite",
             "r", "cambios_bruscos"),
            ("Huecos de ausencia: qué meses no hay "
             "registros de consumo en cada local",
             "r", "huecos_ausencia"),
            ("Tramos de gasto de los socios en bajo, "
             "medio y alto, sin segmentos de "
             "comportamiento", "r", "segmentar_por_valor"),
            ("Clustering de alumnos por notas y "
             "asistencia, sin segmentar por nota en "
             "tramos", "r", "clustering"),
            ("Prepara el documento de resultados "
             "rellenando huecos, sin gráficos",
             "r", "texto_huecos"),
            ("Coloca todas las rutas por entregas, sin "
             "limitar a las tres mejores",
             "trabajo", "ordenar"),
            ("En cada referencia de tienda, existencias "
             "finales tras entradas y salidas",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_once_fichas_en_su_pieza():
    # Formato no valido, haz
    # un calendario, calendario laboral, primera letra,
    # facturado contra cobrado, mismo equipo a la vez,
    # compras segun existencias, peso total recibido,
    # cuantos atendio cada uno, cuanto se invirtio y
    # dias sin citas.
    for tarea, banco, pieza in (
            ("Descarta las facturas cuyo total viene con "
             "formato no válido",
             "trabajo", "quitar_filas_con_errores"),
            ("Haz un calendario con un día por fila desde "
             "el 1 de septiembre al 31 de mayo",
             "trabajo", "crear_calendario"),
            ("Cruza las rutas de reparto con el "
             "calendario laboral y marca los días no "
             "laborables", "trabajo", "aplicar_calendario"),
            ("Crea una columna con la primera letra de "
             "cada nombre de cliente",
             "trabajo", "parte_texto"),
            ("Contrasta lo facturado con lo cobrado por "
             "cliente y di si cuadra",
             "r", "comparar_cantidades"),
            ("Detecta obras con el mismo equipo asignado "
             "a la vez en dos sitios",
             "r", "detectar_solapes"),
            ("Calcula las compras de bebidas según "
             "existencias y reservas previstas",
             "r", "necesidades_fabricar_comprar"),
            ("Peso total de mercancía recibida por cada "
             "almacén", "trabajo", "agrupar_resumir"),
            ("Cuántos clientes atendió cada dependiente "
             "el sábado", "trabajo", "agrupar_resumir"),
            ("Cuánto se invirtió en cada curso de "
             "formación", "trabajo", "agrupar_resumir"),
            ("Marca los días sin citas en cada clínica, "
             "sin rellenar huecos", "r", "huecos_ausencia")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_dieciseis_fichas_en_su_pieza():
    # Unir por numero, fechas
    # dia a dia, seleccionar y renombrar, copiar tal
    # cual, Fahrenheit, cuenta y porcentaje, palanca,
    # correo con huecos, minutos previstos, teniendo en
    # cuenta kilometros, factores, parecen duplicados,
    # mejor base, suma por cada, entregas de hoy y
    # columnas mas vacias.
    for tarea, banco, pieza in (
            ("Junta nóminas y empleados por el número de "
             "empleado en una sola tabla",
             "trabajo", "unir_tablas"),
            ("Genera una lista de fechas día a día para "
             "la temporada de verano",
             "trabajo", "crear_calendario"),
            ("Selecciona solo obra, partida e importe, y "
             "cambia partida por concepto",
             "trabajo", "seleccionar_renombrar"),
            ("Copia el parte de horas tal cual y sigue "
             "por otro camino con la copia",
             "trabajo", "duplicar_tabla"),
            ("Pasa la temperatura de Fahrenheit a Celsius "
             "en el registro de la cámara",
             "trabajo", "convertir_unidades"),
            ("Cuenta los envíos por provincia y el "
             "porcentaje de cada provincia",
             "r", "frecuencias"),
            ("Haz el histograma de la variable y el "
             "gráfico de palanca del modelo",
             "r", "grafico_investigacion"),
            ("Redacta el correo de cierre con huecos que "
             "se rellenen con ventas y pedidos",
             "r", "texto_huecos"),
            ("Contrasta si la duración media de la cita "
             "difiere de los 30 minutos previstos",
             "r", "variante_una_muestra"),
            ("Compara el consumo de los vehículos "
             "teniendo en cuenta los kilómetros "
             "recorridos", "r", "variante_ancova"),
            ("Factores detrás de las variables de compra "
             "de los clientes", "r", "comodin_factorial"),
            ("Señala pedidos que parecen duplicados por "
             "cliente, importe y hora cercana",
             "r", "duplicados_estadisticos"),
            ("Cuál de las dos tablas de ventas es mejor "
             "base según calidad", "r", "elegir_tabla"),
            ("Suma de horas de máquina por cada línea de "
             "producción", "trabajo", "agrupar_resumir"),
            ("En cada factura, suma el IVA al importe "
             "neto para el total",
             "trabajo", "calculadora"),
            ("Deja las entregas de hoy, sin ordenarlas "
             "por ruta", "trabajo", "filtrar"),
            ("Qué columnas vienen más vacías, sin "
             "completarlas con ningún valor",
             "r", "huecos_ausencia")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_nueve_fichas_en_su_pieza():
    # Les falta el codigo,
    # adapta a la plantilla, al azar para auditoria,
    # filas con error a la vista, anuncio A y B, tardan
    # en recaer, correlacion con probabilidad, tramos
    # de ticket y dias de retraso en cada alquiler.
    for tarea, banco, pieza in (
            ("Aísla los envíos a los que les falta el "
             "código postal de destino",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Adapta el parte de horas a la plantilla de "
             "nóminas, columna a columna",
             "trabajo", "mapear"),
            ("Toma al azar treinta y cinco expedientes "
             "para la auditoría interna",
             "trabajo", "tomar_muestra"),
            ("Deja a la vista las filas con error del "
             "parte de horas",
             "trabajo", "ver_filas_con_errores"),
            ("Diferencia de clics entre el anuncio A y "
             "el B en el experimento", "r", "variante_ab"),
            ("Cuánto tardan los pacientes en recaer "
             "contando a los que siguen bien",
             "r", "supervivencia"),
            ("Correlación entre satisfacción y "
             "probabilidad de recomendar, en medida de "
             "relación", "r", "correlacion"),
            ("Segmentos por tramos de ticket, sin "
             "comportamiento de compra",
             "r", "segmentar_por_valor"),
            ("En cada alquiler, días de retraso en la "
             "devolución del vehículo",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_dieciseis_fichas_en_su_pieza_2():
    # Sin profesional,
    # calendario diario, contador de fila, cambia el
    # estado, salieron mal, cinco con mayor gasto, dias
    # medios entre dos, efecto aleatorio, cuantas
    # auditar, declarado contra pesado, ingredientes
    # comprar, historial de cambios, caidas repentinas,
    # frecuencia y no vienen, datos que faltan mas y
    # elimina tildes conservando mayusculas.
    for tarea, banco, pieza in (
            ("Aparta las citas sin profesional asignado "
             "para repartirlas",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Haz un calendario diario entre el 15 de "
             "enero y el 15 de abril",
             "trabajo", "crear_calendario"),
            ("Pon un contador de fila a cada parte del "
             "taller empezando en 1",
             "trabajo", "numerar_filas"),
            ("Cambia el estado de las reservas R-330 y "
             "R-341 a confirmadas",
             "trabajo", "modificar_valor"),
            ("Enséñame las citas que salieron mal y por "
             "qué, sin tocarlas",
             "trabajo", "ver_filas_con_errores"),
            ("Las cinco obras con mayor gasto, de mayor "
             "a menor, y nada más", "r", "ranking_top_n"),
            ("Contrasta si los días medios de entrega "
             "difieren entre las dos empresas de reparto",
             "r", "comparar_grupos"),
            ("Compara los cursos teniendo en cuenta el "
             "profesor de cada grupo como efecto "
             "aleatorio", "r", "mixtos"),
            ("Cuántas reservas conviene auditar y qué se "
             "concluye de las diferencias",
             "r", "muestra_auditoria"),
            ("Compara el peso declarado con el pesado en "
             "cada envío y señala diferencias",
             "r", "comparar_cantidades"),
            ("Qué ingredientes comprar descontando lo "
             "que hay en la despensa y la demanda",
             "r", "necesidades_fabricar_comprar"),
            ("Reconstruye el historial de cambios de "
             "proveedor de cada artículo",
             "r", "historico_cambios"),
            ("Detecta caídas repentinas de producción "
             "entre turnos", "r", "cambios_bruscos"),
            ("Segmenta abonados por frecuencia de uso y "
             "cuánto hace que no vienen",
             "r", "segmentar_por_comportamiento"),
            ("Qué datos faltan más en las fichas y si se "
             "amontonan en un curso", "r", "huecos_ausencia"),
            ("Elimina las tildes de los municipios "
             "conservando las mayúsculas",
             "trabajo", "quitar_acentos"),
            ("Pon los nombres en mayúsculas conservando "
             "las tildes, sin quitar acentos",
             "trabajo", "mayusculas")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Elimina las tildes de los municipios "
        "conservando las mayúsculas")
    assert "mayusculas" not in [
        d["pieza_id"] for d in destinos]


def test_frases_en_su_pieza():
    # Contrastar la media
    # contra un valor numerico y segmentar en tramos de
    # gasto sin segmentar por frecuencia.
    for tarea, banco, pieza in (
            ("¿Me ayudas a contrastar la temperatura "
             "media de la cámara frigorífica contra "
             "los 4 grados?",
             "r", "variante_una_muestra"),
            ("Compara el gasto medio contra los 100 "
             "euros previstos",
             "r", "variante_una_muestra"),
            ("Contrasta la media de ventas entre las "
             "dos tiendas",
             "r", "comparar_grupos"),
            ("Compara el peso declarado con el pesado "
             "en cada envío",
             "r", "comparar_cantidades"),
            ("Dos aparatos miden la misma tensión, mira "
             "si concuerdan comparando su diferencia "
             "contra su media",
             "r", "variante_bland_altman"),
            ("Antes de la reunión con el cliente, "
             "quiero segmentar clientes de la "
             "floristería en tres tramos de gasto, sin "
             "segmentarlos por frecuencia ni por "
             "cuánto hace que no vienen",
             "r", "segmentar_por_valor"),
            ("Segmenta clientes en tres tramos de "
             "gasto", "r", "segmentar_por_valor"),
            ("Segmenta abonados por frecuencia de uso "
             "y cuánto hace que no vienen",
             "r", "segmentar_por_comportamiento")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Antes de la reunión con el cliente, quiero "
        "segmentar clientes de la floristería en tres "
        "tramos de gasto, sin segmentarlos por "
        "frecuencia ni por cuánto hace que no vienen")
    assert "segmentar_por_comportamiento" not in [
        d["pieza_id"] for d in destinos]


def test_frases_cinco_fichas_en_su_pieza():
    # Pedir descontando la
    # camara, coste de cada ramo con sus flores, sacar
    # el codigo de la descripcion, rellenar sin
    # eliminar incompletas y contar dias sin reservas.
    for tarea, banco, pieza in (
            ("Antes de la reunión con el cliente, "
             "quiero calcular qué flores pedir para la "
             "floristería descontando la cámara, "
             "teniendo en cuenta la demanda prevista",
             "r", "necesidades_fabricar_comprar"),
            ("Prevé la demanda de flores del mes que "
             "viene", "r", "serie_temporal"),
            ("De cara al informe de mañana, necesito "
             "calcular el coste de cada ramo de la "
             "floristería con sus flores",
             "r", "coste_receta_producto"),
            ("En cada plato, margen quitando el coste "
             "al precio", "trabajo", "calculadora"),
            ("Resume las columnas en componentes que "
             "recojan la variación, sin calcular el "
             "coste de cada producto",
             "r", "pca"),
            ("Divide el gasto de cada envío entre sus "
             "kilos para el coste por kilo de cada "
             "fila", "trabajo", "calculadora"),
            ("Para cerrar la semana, necesito sacar de "
             "cada descripción libre de los encargos "
             "de la imprenta el código de referencia "
             "que lleve", "r", "extraer_patrones"),
            ("Saca la hora de cada registro en una "
             "columna nueva",
             "trabajo", "sacar_parte_fecha"),
            ("¿Me ayudas a poner «sin asignar» en los "
             "grupos vacíos de la academia, sin "
             "eliminar filas incompletas?",
             "trabajo", "rellenar_vacios"),
            ("Tengo que contar los días sin reservas "
             "por hotel del grupo rural durante el "
             "mes, sin rellenar ningún hueco hoy mismo",
             "r", "huecos_ausencia"),
            ("Contar pedidos por cliente",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "¿Me ayudas a poner «sin asignar» en los "
        "grupos vacíos de la academia, sin eliminar "
        "filas incompletas?")
    assert "quitar_filas_con_celdas_vacias" not in [
        d["pieza_id"] for d in destinos]


def test_frases_en_su_pieza_2():
    # Cambiar donde diga,
    # cambiar el estado de unas citas concretas, poner
    # por planta y dentro por habitacion y el camino
    # indirecto.
    for tarea, banco, pieza in (
            ("Antes de la reunión con el cliente, "
             "quiero cambiar donde el estado de la "
             "reparación diga «en curso» por «en "
             "taller»", "trabajo", "buscar_reemplazar"),
            ("Cambia donde el canal diga «teléfono» "
             "por «llamada» en todos los pedidos",
             "trabajo", "buscar_reemplazar"),
            ("Antes de la reunión con el cliente, "
             "quiero cambiar el estado de las citas "
             "de la clínica C-204 y C-209 a "
             "confirmadas", "trabajo", "modificar_valor"),
            ("Quiero poner las reservas del hotel por "
             "planta y dentro de cada planta por "
             "habitación", "trabajo", "ordenar"),
            ("Pon las citas por día y dentro de cada "
             "día por hora", "trabajo", "ordenar"),
            ("En la hoja de este mes, quiero medir el "
             "camino indirecto: si la nueva ruta de "
             "mensajería reduce retrasos porque "
             "primero acorta kilómetros",
             "r", "mediacion"),
            ("Mide el efecto indirecto del descuento "
             "sobre las ventas a través de la "
             "fidelidad", "r", "mediacion")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_cinco_fichas_en_su_pieza_2():
    # Agencia no registrada,
    # primera palabra, dias hasta la renovacion, coste
    # con su papel y categorias vacias.
    for tarea, banco, pieza in (
            ("Necesito ver las reservas del hotel cuya "
             "agencia no está registrada en agencias",
             "trabajo", "filas_sin_pareja"),
            ("Quiero ver los pedidos cuyo cliente no "
             "está dado de alta en clientes",
             "trabajo", "filas_sin_pareja"),
            ("¿Puedes crear una columna con la primera "
             "palabra de cada descripción de la "
             "ferretería?", "trabajo", "parte_texto"),
            ("De cara al informe de mañana, necesito "
             "calcular los días que quedan hasta la "
             "renovación de cada abono del gimnasio y "
             "su estado", "r", "vencimientos_caducidades"),
            ("Para cerrar la semana, necesito calcular "
             "el coste de cada encargo de la imprenta "
             "con su papel y tinta",
             "r", "coste_receta_producto"),
            ("Quiero poner «general» en las categorías "
             "vacías de la óptica, sin eliminar filas "
             "incompletas", "trabajo", "rellenar_vacios")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
    destinos = resolver_intencion(
        "Quiero poner «general» en las categorías "
        "vacías de la óptica, sin eliminar filas "
        "incompletas")
    assert "quitar_filas_con_celdas_vacias" not in [
        d["pieza_id"] for d in destinos]
