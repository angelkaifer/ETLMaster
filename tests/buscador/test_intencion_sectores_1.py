"""Sectores contados en llano, en su pieza: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)


def test_frases_en_su_pieza_3():
    # Convertir a numero lo
    # que viene en texto y comparar reservados con los
    # que vinieron.
    for tarea, banco, pieza in (
            ("Quiero convertir a número las unidades "
             "vendidas de la frutería, ahora en texto",
             "trabajo", "cambiar_tipo"),
            ("Pasa a número los importes que vienen "
             "como texto", "trabajo", "cambiar_tipo"),
            ("Pasa la temperatura de Fahrenheit a "
             "Celsius", "trabajo", "convertir_unidades"),
            ("¿Sería posible comparar los comensales "
             "reservados con los que vinieron en el "
             "restaurante y señalar diferencias?",
             "r", "comparar_cantidades"),
            ("Compara lo previsto con lo que llegó a "
             "la tienda y señala diferencias",
             "r", "comparar_cantidades"),
            ("Contrasta si los días medios de entrega "
             "difieren entre las dos empresas de "
             "reparto", "r", "comparar_grupos")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_cinco_fichas_en_su_pieza_3():
    # Alumno que no esta en
    # alumnos, estado de matriculas concretas, comparar
    # a la vez varias medidas, ofertadas con ocupadas y
    # contar ventas por cada dependienta.
    for tarea, banco, pieza in (
            ("Tengo que ver las matrículas de la "
             "academia cuyo alumno no está en alumnos "
             "hoy mismo", "trabajo", "filas_sin_pareja"),
            ("Para cerrar la semana, necesito cambiar "
             "el estado de las matrículas de la "
             "academia M-540 y M-552 a activas",
             "trabajo", "modificar_valor"),
            ("Para cerrar la semana, necesito comparar "
             "a la vez entregas, tiempo medio e "
             "incidencias entre las rutas de "
             "mensajería", "r", "variante_manova"),
            ("¿Puedes comparar las plazas ofertadas "
             "con las ocupadas en cada clase del "
             "gimnasio y señalar diferencias?",
             "r", "comparar_cantidades"),
            ("Para cerrar la semana, necesito contar "
             "el número de ventas cerradas por cada "
             "dependienta de la tienda de ropa hoy",
             "trabajo", "agrupar_resumir"),
            ("Compara las ventas de cuatro zonas a la "
             "vez y dime qué pares de zonas difieren "
             "entre sí", "r", "variante_anova"),
            ("Contar el número de pedidos por cada "
             "tienda", "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_cinco_fichas_en_su_pieza_4():
    # Ultimo digito, extraer
    # el dia de cada entrega, estado de entregas
    # concretas, tiempo entre averia y reparacion y
    # cuantas reparaciones termino cada mecanico.
    for tarea, banco, pieza in (
            ("Quiero crear una columna con el último "
             "dígito de cada número de factura de la "
             "asesoría", "trabajo", "parte_texto"),
            ("¿Puedes extraer el día de cada entrega "
             "de la mensajería en una columna aparte?",
             "trabajo", "sacar_parte_fecha"),
            ("Tengo que cambiar el estado de las "
             "entregas de la mensajería D-890 y D-894 "
             "a repartidas hoy mismo",
             "trabajo", "modificar_valor"),
            ("Necesito calcular el tiempo entre la "
             "avería avisada y la reparación del "
             "taller, en días", "r", "calcular_fechas"),
            ("Cuánto tardan en recaer contando a los "
             "que siguen bien", "r", "supervivencia"),
            ("Para cerrar la semana, necesito contar "
             "cuántas reparaciones terminó cada "
             "mecánico del taller este trimestre",
             "trabajo", "agrupar_resumir"),
            ("Media de ventas diarias por tienda con "
             "variabilidad entre días",
             "r", "agrupar_resumir"),
            ("En cada entrega, días entre envío y "
             "entrega", "trabajo", "calculadora"),
            ("Contar cuántas entregas hay por zona y "
             "qué porcentaje representa cada grupo",
             "r", "frecuencias"),
            ("Con las lecturas del contador sacar el "
             "consumo de cada mes",
             "r", "consumo_entre_lecturas"),
            ("Contar cuántos tiques van en efectivo, "
             "tarjeta o bizum y el peso de cada vía",
             "r", "frecuencias"),
            ("Contar cuántos clientes atendió cada "
             "dependiente", "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_en_su_pieza_4():
    # Letras iniciales,
    # albaran mas reciente de cada proveedor, unica
    # celda, metaanalisis por oficina, reservadas con
    # dormidas y dias hasta la revision.
    for tarea, banco, pieza in (
            ("Antes de la reunión con el cliente, "
             "quiero crear una columna con las dos "
             "letras iniciales de cada provincia de "
             "los clientes", "trabajo", "parte_texto"),
            ("Tengo que conservar de cada proveedor "
             "de la ferretería su albarán más reciente "
             "hoy mismo",
             "trabajo", "ultima_fila_grupo"),
            ("Necesito corregir esta única celda: el "
             "código postal de la entrega de "
             "mensajería de la fila 46",
             "trabajo", "modificar_unico_valor"),
            ("Para cerrar la semana, necesito hacer el "
             "metaanálisis de los resultados de cobro "
             "de la asesoría por oficina en cada "
             "delegación", "r", "meta_analisis"),
            ("En la hoja de este mes, quiero comparar "
             "las noches reservadas con las dormidas "
             "en el hotel rural y señalar diferencias",
             "r", "comparar_cantidades"),
            ("Cambiar el teléfono del cliente "
             "buscándolo por su código estable, no por "
             "la celda que veo",
             "trabajo", "modificar_valor"),
            ("Quédate con los cuatro últimos dígitos "
             "de cada tarjeta para identificarla",
             "trabajo", "parte_texto"),
            ("Reúne en una sola celda separados por "
             "comas los ingredientes de cada plato",
             "trabajo", "agrupar_resumir"),
            ("¿Sería posible calcular los días que "
             "quedan hasta la revisión de cada "
             "vehículo del taller y su estado?",
             "r", "vencimientos_caducidades")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_en_su_pieza_5():
    # Direccion que no
    # consta en direcciones y estado de abonos
    # concretos.
    for tarea, banco, pieza in (
            ("¿Me ayudas a ver las entregas de la "
             "mensajería cuya dirección no consta en "
             "direcciones?",
             "trabajo", "filas_sin_pareja"),
            ("Ver los pedidos cuyo cliente no figura "
             "en clientes",
             "trabajo", "filas_sin_pareja"),
            ("¿Puedes cambiar el estado de los abonos "
             "del gimnasio G-66 y G-70 a renovados?",
             "trabajo", "modificar_valor")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_en_su_pieza_6():
    # Cada turno a su propia
    # columna, estado de ventas concretas, comparar
    # teniendo en cuenta la experiencia y existencias
    # inicial mas entradas menos usadas.
    for tarea, banco, pieza in (
            ("Antes de la reunión con el cliente, "
             "quiero pasar cada turno por día del "
             "restaurante a su propia columna",
             "trabajo", "filas_a_columnas"),
            ("¿Me ayudas a cambiar el estado de las "
             "ventas de la óptica V-412 y V-418 a "
             "entregadas?", "trabajo", "modificar_valor"),
            ("Antes de la reunión con el cliente, "
             "quiero comparar las citas de la clínica "
             "teniendo en cuenta la experiencia del "
             "profesional", "r", "variante_ancova"),
            ("Compara los cursos teniendo en cuenta el "
             "profesor de cada grupo como efecto "
             "aleatorio", "r", "mixtos"),
            ("Compara el método nuevo teniendo en "
             "cuenta en qué sede trabaja cada empleado",
             "r", "mixtos"),
            ("Cada empleado dentro de su tienda, "
             "comparar la formación teniendo en cuenta "
             "la tienda", "r", "mixtos"),
            ("En cada ingrediente de la panadería, "
             "existencias que quedan: inicial más "
             "entradas menos usadas",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_en_su_pieza_7():
    # Apartar sin responsable
    # asignado, estado de registros concretos y
    # cantidades anotadas con las entregadas.
    for tarea, banco, pieza in (
            ("¿Me ayudas a apartar los avisos de avería "
             "de la fontanería sin responsable asignado "
             "para pedir el dato que falta?",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Apartar las fichas sin teléfono asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Comprobar que ningún aviso quede sin "
             "responsable asignado",
             "trabajo", "comprobar_calidad"),
            ("Me urge cambiar el estado de los "
             "registros R-410 y R-416 de los avisos de "
             "avería a cerrados hoy mismo",
             "trabajo", "modificar_valor"),
            ("Cambiar el estado de los expedientes "
             "E-31 y E-35 a cerrados",
             "trabajo", "modificar_valor"),
            ("Cambiar donde el estado diga «en curso» "
             "por «en taller»",
             "trabajo", "buscar_reemplazar"),
            ("¿Sería posible comparar las cantidades "
             "anotadas con las entregadas de los avisos "
             "de avería en la fontanería y señalar "
             "diferencias?", "r", "comparar_cantidades"),
            ("Comparar las ventas entre sedes y señalar "
             "diferencias", "r", "comparar_grupos")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_en_su_pieza_8():
    # Contar cuantas por cada
    # responsable hoy mismo y ANOVA nombrado entre
    # talleres de la red.
    for tarea, banco, pieza in (
            ("Me urge contar cuántas facturas emitió "
             "cada responsable de la carpintería este "
             "trimestre hoy mismo",
             "trabajo", "agrupar_resumir"),
            ("Contar cuántas ventas cerró cada "
             "dependienta hoy mismo",
             "trabajo", "agrupar_resumir"),
            ("Poner el mismo responsable en todas las "
             "filas", "trabajo", "columna_valor_fijo"),
            ("En el listado que estoy preparando, "
             "necesito comparar el tiempo de "
             "fabricación entre los talleres de la red "
             "con ANOVA", "r", "variante_anova"),
            ("Medir la red de relaciones entre los "
             "talleres", "r", "red_relaciones"),
            ("Calcular las necesidades de fabricación "
             "y compra",
             "r", "necesidades_fabricar_comprar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_clases_practicas_no_son_tost():
    # Clases practicas del
    # dominio no son equivalencia a efectos practicos;
    # manda la medida del grupo.
    for tarea, banco, pieza in (
            ("Al revisar la hoja de este mes, quiero "
             "calcular en R el promedio mensual de "
             "clases prácticas por autoescuela de la "
             "autoescuela y cuánto varían",
             "r", "agrupar_resumir"),
            ("Para la reunión del lunes, necesito "
             "contar el número de registros de las "
             "clases prácticas por cada responsable de "
             "la autoescuela hoy",
             "trabajo", "agrupar_resumir"),
            ("Antes de abrir, quiero calcular en R la "
             "media mensual de clases prácticas por "
             "autoescuela de la autoescuela con "
             "desviación típica",
             "r", "agrupar_resumir"),
            ("Probar que los dos métodos son "
             "equivalentes a efectos prácticos dentro "
             "del margen que tolero",
             "r", "variante_tost"),
            ("Demostrar que rinden lo mismo en la "
             "práctica dentro de lo tolerado",
             "r", "variante_tost"),
            ("Comprobar equivalencia entre grupos con "
             "TOST", "r", "variante_tost")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_entera():
    # La libreria aterriza
    # Entera con las fichas de 110-112, sin correccion.
    for tarea, banco, pieza in (
            ("¿Puedes apartar los pedidos de libros de "
             "la librería sin responsable asignado para "
             "pedir el dato que falta?",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("¿Sería posible cambiar el estado de los "
             "registros R-449 y R-455 de los pedidos de "
             "libros a cerrados?",
             "trabajo", "modificar_valor"),
            ("En el listado que estoy preparando, "
             "necesito comparar las cantidades "
             "anotadas con las entregadas de los "
             "pedidos de libros en la librería y "
             "señalar diferencias",
             "r", "comparar_cantidades"),
            ("Para la reunión del lunes, necesito "
             "contar cuántas facturas emitió cada "
             "responsable de la librería este "
             "trimestre", "trabajo", "agrupar_resumir"),
            ("¿Puedes calcular en el banco R el "
             "promedio mensual de pedidos de libros "
             "por librería de la librería y cuánto "
             "varían?", "r", "agrupar_resumir"),
            ("Quiero poner «sin descuento» en los "
             "descuentos vacíos de los pedidos de "
             "libros de la librería, sin eliminar "
             "filas incompletas",
             "trabajo", "rellenar_vacios"),
            ("Comprobar que ningún pedido quede sin "
             "responsable asignado",
             "trabajo", "comprobar_calidad")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_entera_2():
    # La tintoreria aterriza
    # Entera con las fichas ya cerradas, sin correccion.
    for tarea, banco, pieza in (
            ("Antes de abrir, quiero apartar las "
             "prendas recibidas de la tintorería sin "
             "responsable asignado para pedir el dato "
             "que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Necesito cambiar el estado de los "
             "registros R-462 y R-468 de las prendas "
             "recibidas a cerrados",
             "trabajo", "modificar_valor"),
            ("Al revisar la hoja de este mes, quiero "
             "comparar las cantidades anotadas con las "
             "entregadas de las prendas recibidas en "
             "la tintorería y señalar diferencias",
             "r", "comparar_cantidades"),
            ("¿Sería posible contar cuántas facturas "
             "emitió cada responsable de la tintorería "
             "este trimestre?",
             "trabajo", "agrupar_resumir"),
            ("Para la reunión del lunes, necesito "
             "poner «sin descuento» en los descuentos "
             "vacíos de las prendas recibidas de la "
             "tintorería, sin eliminar filas "
             "incompletas", "trabajo", "rellenar_vacios"),
            ("Comprobar que ninguna prenda quede sin "
             "responsable asignado",
             "trabajo", "comprobar_calidad")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_entera_3():
    # La carniceria aterriza
    # Entera con las fichas ya cerradas, sin correccion.
    for tarea, banco, pieza in (
            ("Me urge apartar los pedidos de carne de "
             "la carnicería sin responsable asignado "
             "para pedir el dato que falta hoy mismo",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("¿Me ayudas a cambiar el estado de los "
             "registros R-475 y R-481 de los pedidos "
             "de carne a cerrados?",
             "trabajo", "modificar_valor"),
            ("¿Puedes comparar las cantidades anotadas "
             "con las entregadas de los pedidos de "
             "carne en la carnicería y señalar "
             "diferencias?", "r", "comparar_cantidades"),
            ("Necesito contar cuántas facturas emitió "
             "cada responsable de la carnicería este "
             "trimestre", "trabajo", "agrupar_resumir"),
            ("¿Sería posible poner «sin descuento» en "
             "los descuentos vacíos de los pedidos de "
             "carne de la carnicería, sin eliminar "
             "filas incompletas?",
             "trabajo", "rellenar_vacios"),
            ("Comprobar que ningún pedido quede sin "
             "responsable asignado",
             "trabajo", "comprobar_calidad")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_entera_4():
    # El camping aterriza
    # Entero con las fichas ya cerradas, sin correccion.
    for tarea, banco, pieza in (
            ("Quiero apartar las reservas de parcelas "
             "del camping sin responsable asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("En el listado que estoy preparando, "
             "necesito cambiar el estado de los "
             "registros R-488 y R-494 de las reservas "
             "de parcelas a cerrados",
             "trabajo", "modificar_valor"),
            ("Antes de abrir, quiero comparar las "
             "cantidades anotadas con las entregadas "
             "de las reservas de parcelas en el "
             "camping y señalar diferencias",
             "r", "comparar_cantidades"),
            ("¿Me ayudas a contar cuántas facturas "
             "emitió cada responsable del camping este "
             "trimestre?", "trabajo", "agrupar_resumir"),
            ("Necesito poner «sin descuento» en los "
             "descuentos vacíos de las reservas de "
             "parcelas del camping, sin eliminar filas "
             "incompletas", "trabajo", "rellenar_vacios"),
            ("Comprobar que ninguna reserva quede sin "
             "responsable asignado",
             "trabajo", "comprobar_calidad")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_duplicados_sin_borrar():
    # Detectar duplicados
    # probables sin borrar ninguno no propone duplicar
    # ni quitar; la escuela de baile aterriza entera.
    for tarea, banco, pieza in (
            ("Al revisar la hoja de este mes, quiero "
             "detectar registros duplicados probables "
             "en las inscripciones a clases de la "
             "escuela de baile sin borrar ninguno",
             "r", "duplicados_estadisticos"),
            ("Duplicar la tabla de inscripciones sin "
             "alterar el original",
             "trabajo", "duplicar_tabla"),
            ("Quitar las filas duplicadas dejando una "
             "sola copia", "trabajo", "quitar_duplicados"),
            ("Para la reunión del lunes, necesito "
             "apartar las inscripciones a clases de la "
             "escuela de baile sin responsable "
             "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Al revisar la hoja de este mes, quiero "
             "cambiar el estado de los registros "
             "R-501 y R-507 de las inscripciones a "
             "clases a cerrados",
             "trabajo", "modificar_valor"),
            ("Me urge comparar las cantidades anotadas "
             "con las entregadas de las inscripciones "
             "a clases en la escuela de baile y "
             "señalar diferencias hoy mismo",
             "r", "comparar_cantidades")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_revisar_la_hoja_no_es_auditoria():
    # Al revisar la hoja,
    # contar cuantas por cada responsable es agrupar en
    # Trabajo, no muestra de auditoria.
    for tarea, banco, pieza in (
            ("Al revisar la hoja de este mes, quiero "
             "contar cuántas facturas emitió cada "
             "responsable de la clínica de podología "
             "este trimestre",
             "trabajo", "agrupar_resumir"),
            ("Al revisar la hoja, contar cuántas "
             "ventas hizo cada sede",
             "trabajo", "agrupar_resumir"),
            ("Cuántas facturas revisar en la "
             "auditoría", "r", "muestra_auditoria"),
            ("Calcular una muestra de auditoría de "
             "facturas", "r", "muestra_auditoria")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_sumar_por_cada_y_juntar_fecha_hora():
    # Sumar dias por cada
    # equipo es agrupar en Trabajo y juntar fecha y
    # hora en una sola columna es unir columnas.
    for tarea, banco, pieza in (
            ("En el listado que estoy preparando, "
             "necesito sumar los días trabajados por "
             "cada equipo de la empresa de mudanzas "
             "este mes", "trabajo", "agrupar_resumir"),
            ("Crear un calendario con un día por fila "
             "entre dos fechas",
             "trabajo", "crear_calendario"),
            ("Generar fechas día a día",
             "trabajo", "crear_calendario"),
            ("Al revisar la hoja de este mes, quiero "
             "juntar la fecha y la hora de los "
             "servicios de mudanza de la empresa de "
             "mudanzas en una sola columna para el "
             "aviso", "trabajo", "unir_columnas"),
            ("Extraer el día de cada fecha en una "
             "columna aparte",
             "trabajo", "sacar_parte_fecha"),
            ("Apilar las hojas de cada mes una tras "
             "otra", "trabajo", "apilar"),
            ("Pasar cada turno a su propia columna",
             "trabajo", "filas_a_columnas")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_dependiente_y_describir_columna():
    # El dependiente de la
    # tienda no es dependencia, describir una columna
    # es descriptivos y la media por registro con
    # dispersion es agrupar con calculo en R.
    for tarea, banco, pieza in (
            ("Contar cuántas facturas emitió cada "
             "dependiente de la zapatería",
             "trabajo", "agrupar_resumir"),
            ("Sumar las horas totales trabajadas por "
             "cada dependiente",
             "trabajo", "agrupar_resumir"),
            ("Explicar con regresión las reclamaciones "
             "según plazo, dependiente y tipo",
             "r", "regresion"),
            ("Describir la columna de importe por "
             "venta: media, mediana y cuartiles",
             "r", "descriptivos"),
            ("Calcular la media de coste por registro "
             "con desviación típica y cuartiles",
             "r", "agrupar_resumir"),
            ("Calcular en R la media de importe por "
             "venta por tienda con desviación y "
             "cuartiles", "r", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_anova_y_pareada_por_pedido():
    # El importe por pedido
    # comparado con ANOVA o en prueba pareada no es
    # calculadora fila a fila.
    for tarea, banco, pieza in (
            ("Comparar el importe por pedido entre "
             "las tiendas de la mercería con ANOVA",
             "r", "variante_anova"),
            ("Hacer la prueba pareada con el importe "
             "por pedido de las mismas clientas antes "
             "y después", "r", "variante_pareadas"),
            ("Calcular el importe por pedido en una "
             "columna nueva", "trabajo", "calculadora"),
            ("Comparar el importe medio entre más de "
             "dos tiendas con ANOVA",
             "r", "variante_anova")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_tarifa_que_regia_historico():
    # La tarifa que regia
    # el dia del registro segun el historico es el
    # valor vigente, no agrupar.
    for tarea, banco, pieza in (
            ("Poner en cada registro la tarifa que "
             "regía el día del registro según el "
             "histórico de tarifas",
             "trabajo", "valor_vigente_fecha"),
            ("Poner en cada registro el precio que "
             "estaba en vigor ese día según el "
             "histórico de precios",
             "trabajo", "valor_vigente_fecha"),
            ("Sumar lo cobrado por cada tienda",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_jugueteria():
    # La jugueteria
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las ventas de juguetes de la "
             "juguetería sin dependiente asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Poner en cada registro de las ventas de "
             "juguetes la tarifa que regía el día del "
             "registro según el histórico de tarifas",
             "trabajo", "valor_vigente_fecha"),
            ("Comparar el importe por venta entre las "
             "tiendas de la juguetería con ANOVA",
             "r", "variante_anova"),
            ("Contar cuántas facturas emitió cada "
             "dependiente de la juguetería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_red_relaciones_escuela_infantil():
    # Dibujar en red las
    # relaciones no es grafico ni comparar grupos.
    for tarea, banco, pieza in (
            ("Dibujar en red las relaciones entre "
             "familias que comparten educadora en la "
             "escuela infantil", "r", "red_relaciones"),
            ("Apartar las asistencias diarias de la "
             "escuela infantil sin educadora asignada "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Dibujar un gráfico de barras de las "
             "ventas por mes", "r", "grafico")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_valor_comillas_y_combinar_codigo():
    # Columna con el valor
    # entre comillas es valor fijo y combinar por
    # codigo exacto es unir tablas.
    for tarea, banco, pieza in (
            ("Añadir en cada fila de los proyectos de "
             "obra una columna con el valor «campaña "
             "del estudio de arquitectura»",
             "trabajo", "columna_valor_fijo"),
            ("Combinar los proyectos de obra y los "
             "tipos de proyecto por código exacto, "
             "sin buscar parecidos",
             "trabajo", "unir_tablas"),
            ("Calcular en R el promedio de tiempo de "
             "diseño por proyecto por arquitecto con "
             "desviación y cuartiles",
             "r", "agrupar_resumir"),
            ("Crear una columna nueva con el importe "
             "dividido entre las unidades",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_residencia_canina():
    # La residencia canina
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las estancias de perros de la "
             "residencia canina sin cuidador asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las estancias de "
             "perros una columna con el valor "
             "«campaña de la residencia canina»",
             "trabajo", "columna_valor_fijo"),
            ("Comparar la estancia en noches por perro "
             "entre los centros de la residencia "
             "canina con ANOVA", "r", "variante_anova"),
            ("Contar cuántas facturas emitió cada "
             "cuidador de la residencia canina",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_jardineria():
    # La empresa de
    # Jardineria aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los servicios de jardinería sin "
             "jardinero asignado para pedir el dato "
             "que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los servicios de "
             "jardinería una columna con el valor "
             "«campaña de la empresa de jardinería»",
             "trabajo", "columna_valor_fijo"),
            ("Comparar la duración en horas de cada "
             "servicio entre las delegaciones con "
             "ANOVA", "r", "variante_anova"),
            ("Contar cuántas facturas emitió cada "
             "jardinero de la empresa de jardinería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_sacar_codigo_descripcion():
    # Sacar el codigo de
    # cada descripcion libre es extraer patrones.
    for tarea, banco, pieza in (
            ("Sacar de cada descripción libre de los "
             "pedidos de queso de la quesería el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Extraer el teléfono de la descripción "
             "de cada pedido", "r", "extraer_patrones"),
            ("Sumar lo cobrado por cada tienda",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea


def test_frases_sastreria():
    # La sastreria
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los encargos de trajes de la "
             "sastrería sin sastre asignado para pedir "
             "el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los encargos de "
             "trajes una columna con el valor "
             "«campaña de la sastrería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "encargos de trajes el código de "
             "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "sastre de la sastrería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_contador_fila():
    # Poner un contador de fila
    # a cada registro es numerar, sin consumo entre
    # lecturas ni calidad de paso.
    for tarea, banco, pieza in (
            ("Me hace falta poner un contador de "  "fila a cada registro de los avisos de "  "apertura de la cerrajería empezando en "  "1",
             "trabajo", "numerar_filas"),
            ("Calcular el consumo entre lecturas del "  "contador de la luz",
             "r", "consumo_entre_lecturas"),
            ("Rellenar los huecos vacíos con «sin "  "dato»",
             "trabajo", "rellenar_vacios"),
            ("Comprobar la calidad y ver qué datos "  "faltan",
             "trabajo", "comprobar_calidad")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_dias_trabajados_texto_reunion():
    # Sumar dias trabajados por
    # cada equipo es agrupar en Trabajo y escribir el
    # texto para la reunion con los totales es texto con
    # cifras.
    for tarea, banco, pieza in (
            ("En cuanto tengas un hueco, quiero "  "sumar los días trabajados por cada "  "equipo del herbolario este mes",
             "trabajo", "agrupar_resumir"),
            ("Me hace falta escribir el texto para "  "la reunión del herbolario con los "  "totales, sin gráficos",
             "r", "texto_huecos"),
            ("Contar los días sin registros por "  "taller durante el mes",
             "r", "huecos_ausencia"),
            ("Rellenar los huecos vacíos con «sin "  "dato»",
             "trabajo", "rellenar_vacios")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_perfumeria():
    # La perfumeria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las ventas de fragancias de la "  "perfumería sin asesor asignado para "  "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las ventas de "  "fragancias una columna con el valor "  "«campaña de la perfumería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "  "ventas de fragancias el código de "  "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "asesor de la perfumería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_muebleria():
    # La muebleria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los pedidos de muebles de la "  "mueblería sin montador asignado para "  "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los pedidos de "  "muebles una columna con el valor "  "«campaña de la mueblería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "  "pedidos de muebles el código de "  "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "montador de la mueblería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_cuantas_auditar():
    # Tendria que calcular
    # cuantas facturas conviene auditar es muestra de
    # auditoria.
    for tarea, banco, pieza in (
            ("Tendría que calcular cuántas facturas "  "de la notaría conviene auditar y qué "  "se concluye de las diferencias",
             "r", "muestra_auditoria"),
            ("Calcular cuántas facturas conviene "  "auditar y qué se concluye de las "  "diferencias",
             "r", "muestra_auditoria"),
            ("Calcular el tamaño de la muestra para "  "una encuesta",
             "r", "variante_potencia"),
            ("No auditar ninguna factura, contar "  "cuántas facturas emitió cada notario",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_funeraria():
    # La funeraria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los servicios funerarios de la "  "funeraria sin asesor asignado para "  "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los servicios "  "funerarios una columna con el valor "  "«campaña de la funeraria»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "  "servicios funerarios el código de "  "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "asesor de la funeraria",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_residencia_mayores():
    # La residencia de mayores
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las estancias de residentes de "  "la residencia de mayores sin cuidador "  "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las estancias "  "de residentes una columna con el valor "  "«campaña de la residencia de mayores»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "  "estancias de residentes el código de "  "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "cuidador de la residencia de mayores",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_fisioterapia():
    # El centro de fisioterapia
    # Aterriza entero sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las sesiones de rehabilitación "  "del centro de fisioterapia sin "  "fisioterapeuta asignado para pedir el "  "dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de "  "rehabilitación una columna con el "  "valor «campaña del centro de "  "fisioterapia»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "  "sesiones de rehabilitación el código "  "de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "fisioterapeuta del centro de "  "fisioterapia",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_logopedia():
    # La clinica de logopedia
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las sesiones de lenguaje de la "  "clínica de logopedia sin logopeda "  "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de "  "lenguaje una columna con el valor "  "«campaña de la clínica de logopedia»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "  "sesiones de lenguaje el código de "  "referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "  "logopeda de la clínica de logopedia",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_formato_separar_columnas():
    # Descartar lo que no sigue
    # el formato correcto es quitar errores y separar lo
    # que viene junto en dos columnas es dividir columna.
    for tarea, banco, pieza in (
            ("A ver si puedes descartar las entregas "  "de aceituna de la almazara cuya "  "referencia no sigue el formato "  "correcto",
             "trabajo", "quitar_filas_con_errores"),
            ("En cuanto tengas un hueco, quiero "  "separar el agricultor y su código en "  "las entregas de aceituna de la "  "almazara, que vienen juntos, en dos "  "columnas",
             "trabajo", "dividir_columna"),
            ("Filtrar las entregas de aceituna que "  "estén confirmadas",
             "trabajo", "filtrar"),
            ("Contar los días sin registros por "  "taller durante el mes",
             "r", "huecos_ausencia")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_destileria():
    # La destileria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las destilaciones de la "
             "destilería sin destilador asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las "
             "destilaciones una columna con el valor "
             "«campaña de la destilería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "destilaciones de la destilería el código "
             "de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "destilador de la destilería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_solapes_sin_ruido_de_paso():
    # Detectar registros que
    # se pisan en fechas es detectar solapes; el «sin
    # falta» y «extracciones» no encienden otra pieza.
    for tarea, banco, pieza in (
            ("Con calma, pero sin falta, quiero "
             "detectar registros de las extracciones "
             "de miel de la empresa apícola del mismo "
             "apicultor que se pisan en fechas",
             "r", "detectar_solapes"),
            ("Comprobar la calidad de las "
             "extracciones de miel",
             "trabajo", "comprobar_calidad"),
            ("Sacar de cada descripción de las "
             "extracciones el código de referencia",
             "r", "extraer_patrones"),
            ("Contar los días sin registros por "
             "apicultor durante el mes",
             "r", "huecos_ausencia")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_vivero():
    # El vivero aterriza
    # Entero sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los pedidos de plantas del "
             "vivero sin viverista asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los pedidos de "
             "plantas una columna con el valor "
             "«temporada del vivero»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "pedidos de plantas del vivero el código "
             "de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "viverista del vivero",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
