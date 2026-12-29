"""Destinos, familias y preguntas guiadas: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from collections import Counter

from etlmaster.banco_r.catalogo_base import CATALOGO_PIEZAS
from etlmaster.banco_r.grafo import buscar_piezas_banco, pieza_catalogo
from etlmaster.buscador import (
    DESTINO_BASE_PLANTILLA,
    PREGUNTAS_GUIADAS,
    destino_de_base,
    resolver_intencion,
)
from etlmaster.trabajo.registro_tareas import TAREAS_ESTUDIADAS, destino_tarea

FRASES_1 = [
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("total de ventas por mes", "trabajo", "agrupar_resumir"),
    ("contar pedidos por cliente", "trabajo", "agrupar_resumir"),
    ("media de ventas por canal", "r", "agrupar_resumir"),
    ("qué parte del total es cada grupo", "r", "agrupar_resumir"),
    ("quedarme solo con las filas vencidas", "trabajo", "filtrar"),
    ("quitar repetidos de clientes", "trabajo", "quitar_duplicados"),
    ("unir dos tablas por cliente", "trabajo", "unir_tablas"),
    ("apilar los archivos de cada mes", "trabajo", "apilar"),
    ("limpiar espacios de los nombres", "trabajo", "recortar_espacios"),
    ("importes que vienen como texto a números", "trabajo", "cambiar_tipo"),
    ("qué canal vende más", "r", "ranking_top_n"),
    ("buscar parecidos en otra tabla", "r", "buscar_parecidos"),
    ("fechas que se pisan", "r", "detectar_solapes"),
    ("repartir un total entre sedes", "r", "repartir_total"),
    ("acumulado de ventas", "r", "acumulado_media_movil"),
    ("vencimientos próximos", "r", "vencimientos_caducidades"),
    ("días entre fechas", "r", "calcular_fechas"),
    ("hay valores raros", "r", "descriptivos"),
    ("cuántos hay de cada valor", "r", "frecuencias"),
    ("qué palabras se repiten en los comentarios", "r", "palabras_repetidas"),
    ("difieren dos grupos", "r", "comparar_grupos"),
    ("antes y después en los mismos clientes", "r", "variante_pareadas"),
    ("se relacionan precio y ventas", "r", "correlacion"),
    ("cuánto influye el precio en las ventas", "r", "regresion"),
    ("dependen dos categorías", "r", "contingencia"),
    ("segmentos de clientes parecidos", "r", "clustering"),
    ("prever ventas del mes que viene", "r", "serie_temporal"),
    ("cuánto tardan en irse los clientes", "r", "supervivencia"),
    ("el proceso está bajo control", "r", "control_proceso"),
    ("cifras inventadas en los importes", "r", "benford"),
    ("muestra de auditoría", "r", "muestra_auditoria"),
    ("qué dicen varios estudios juntos", "r", "meta_analisis"),
    ("la escala mide bien", "r", "mide_bien"),
    ("gráfico de barras de ventas", "r", "grafico"),
    ("ratio de rendimiento por unidad", "trabajo", "calculadora"),
    ("calcular una columna nueva", "trabajo", "calculadora"),
]


# Frases en llano (33 frases en llano con palabras de
# negocio): 17 que ya aterrizaban, 13 sin destino, 2 equivocadas
# (segmentos y margen por euro caían en Agrupar) y la calculadora de ratio.
FRASES_2 = [
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("total de ventas por mes", "trabajo", "agrupar_resumir"),
    ("media de ventas por sede", "r", "agrupar_resumir"),
    ("qué porcentaje del total vende cada sede", "r", "agrupar_resumir"),
    ("mediana del importe por cliente", "r", "agrupar_resumir"),
    ("quedarme solo con las facturas sin pagar", "trabajo", "filtrar"),
    ("ordenar los pedidos por fecha", "trabajo", "ordenar"),
    ("limpiar los espacios sobrantes de los nombres", "trabajo",
     "recortar_espacios"),
    ("detectar valores raros en los importes", "r", "descriptivos"),
    ("prever las ventas de los próximos meses con margen", "r",
     "serie_temporal"),
    ("comparar las ventas antes y después del cambio", "r",
     "variante_pareadas"),
    ("contar las palabras más repetidas en las reseñas", "r",
     "palabras_repetidas"),
    ("qué productos vencen pronto, días hasta el vencimiento", "r",
     "vencimientos_caducidades"),
    ("repartir un total entre las sedes", "r", "repartir_total"),
    ("acumulado de ventas mes a mes", "r", "acumulado_media_movil"),
    ("dibujar un gráfico de barras con las ventas", "r", "grafico"),
    ("resumir una columna con media y mediana", "r", "descriptivos"),
    ("porcentaje de ventas por sede", "r", "agrupar_resumir"),
    ("quitar filas repetidas exactas", "trabajo", "quitar_duplicados"),
    ("unir clientes con sus pedidos por el código", "trabajo",
     "unir_tablas"),
    ("comprobar que los importes cumplen mis reglas", "trabajo",
     "comprobar_calidad"),
    ("buscar nombres parecidos en otra tabla cuando no coinciden exacto",
     "r", "buscar_parecidos"),
    ("fechas de reserva que se pisan", "r", "detectar_solapes"),
    ("si sube el precio bajan las ventas, están relacionados", "r",
     "correlacion"),
    ("explicar las ventas según la publicidad y el precio", "r",
     "regresion"),
    ("qué versión convierte más, la A o la B", "r", "variante_ab"),
    ("cuántos días pasan entre el pedido y la entrega", "r",
     "calcular_fechas"),
    ("crear una columna precio por cantidad", "trabajo", "calculadora"),
    ("escribir un texto con las cifras de ventas", "r", "texto_huecos"),
    ("cuántas veces sale cada valor y su proporción", "r", "frecuencias"),
    ("agrupar clientes parecidos en segmentos", "r", "clustering"),
    ("margen por cada euro vendido", "trabajo", "calculadora"),
    ("ratio de coste por venta", "trabajo", "calculadora"),
]

# Las mismas tareas contadas con otras palabras, y vecinos que no
# deben cambiar de destino al ampliar los patrones.
VARIANTES = [
    ("porcentaje de ingresos por canal", "r", "agrupar_resumir"),
    ("eliminar filas duplicadas", "trabajo", "quitar_duplicados"),
    ("cruzar clientes con pedidos por código", "trabajo", "unir_tablas"),
    ("validar que cumplen las reglas de calidad", "trabajo",
     "comprobar_calidad"),
    ("nombres similares en otra tabla", "r", "buscar_parecidos"),
    ("reservas que se pisan", "r", "detectar_solapes"),
    ("cuando sube la publicidad bajan los costes", "r", "correlacion"),
    ("explicar los ingresos según el precio", "r", "regresion"),
    ("qué versión convierte mejor", "r", "variante_ab"),
    ("días entre la compra y la entrega", "r", "calcular_fechas"),
    ("crear una columna con el importe", "trabajo", "calculadora"),
    ("redactar un texto con las cifras", "r", "texto_huecos"),
    ("cuántas veces aparece cada valor y su proporción", "r",
     "frecuencias"),
    ("segmentar clientes parecidos", "r", "clustering"),
    ("beneficio por cada pedido", "trabajo", "calculadora"),
    ("cuántas veces sale cada palabra", "r", "palabras_repetidas"),
    ("total de ventas según la sede", "trabajo", "agrupar_resumir"),
    ("ventas según la sede", "trabajo", "agrupar_resumir"),
    ("media según sede", "r", "agrupar_resumir"),
    ("repetir el cierre por cada cliente", "trabajo", "repetir_por_cada"),
    ("unir columnas de nombre y apellidos", "trabajo", "unir_columnas"),
    ("repartir un total entre segmentos", "r", "repartir_total"),
]


# Frases en llano (36 frases distintas de las de las anteriores):
# 16 que ya aterrizaban, 18 sin destino y 2 equivocadas con las
# reglas por frase. La resolución por conceptos debe aterrizarlas
# todas sin memorizar ninguna.
FRASES_3 = [
    ("total facturado por comercial", "trabajo", "agrupar_resumir"),
    ("cuánto ingresé cada mes", "trabajo", "agrupar_resumir"),
    ("si gasto más en anuncios vendo más, van de la mano", "r",
     "correlacion"),
    ("anticipar la demanda del trimestre que viene y su incertidumbre",
     "r", "serie_temporal"),
    ("separar la clientela en grupos con hábitos parecidos", "r",
     "clustering"),
    ("qué palabras se repiten en las opiniones de clientes", "r",
     "palabras_repetidas"),
    ("hacer una gráfica de evolución mensual", "r", "grafico"),
    ("beneficio que dejo por cada pedido", "trabajo", "calculadora"),
    ("coste por cliente captado", "trabajo", "calculadora"),
    ("crear columna con el IVA incluido a partir del precio",
     "trabajo", "calculadora"),
    ("qué productos caducan esta semana", "r",
     "vencimientos_caducidades"),
    ("ir sumando ventas semana a semana en acumulado", "r",
     "acumulado_media_movil"),
    ("turnos de personal que se solapan el mismo día", "r",
     "detectar_solapes"),
    ("media ponderada de nota por número de reseñas", "r",
     "agrupar_resumir"),
    ("agrupar por sede y sacar la mediana", "r", "agrupar_resumir"),
    ("sumar ventas por sede y ordenar de mayor a menor", "trabajo",
     "agrupar_resumir"),
    ("importe medio de ticket por tienda", "r", "agrupar_resumir"),
    ("quedarme con pedidos de más de 100 euros", "trabajo", "filtrar"),
    ("poner las facturas de la más nueva a la más antigua", "trabajo",
     "ordenar"),
    ("borrar líneas idénticas que entraron dos veces", "trabajo",
     "quitar_duplicados"),
    ("juntar la lista de artículos con su precio de la otra hoja "
     "usando la referencia", "trabajo", "unir_tablas"),
    ("revisar que ningún importe sea negativo ni falte el cliente",
     "trabajo", "comprobar_calidad"),
    ("pasar los importes que vienen como texto a número", "trabajo",
     "cambiar_tipo"),
    ("hay importes disparatados que no encajan con el resto", "r",
     "descriptivos"),
    ("ha cambiado el ticket medio desde que subí precios, es real o "
     "casualidad", "r", "variante_pareadas"),
    ("la tienda nueva vende mejor que la antigua o es suerte", "r",
     "comparar_grupos"),
    ("redactar un resumen con las cifras clave para enviar", "r",
     "texto_huecos"),
    ("cuántos pedidos hay de cada estado y qué parte es cada uno", "r",
     "frecuencias"),
    ("días que tarda cada pedido desde que entra hasta que sale",
     "r", "calcular_fechas"),
    ("repartir el objetivo anual entre tiendas según su peso",
     "r", "repartir_total"),
    ("buscar en la otra lista clientes con nombre casi igual",
     "r", "buscar_parecidos"),
    ("la página nueva convierte mejor que la antigua", "r",
     "variante_ab"),
    ("los 10 productos más vendidos", "r", "ranking_top_n"),
    ("qué proporción de pedidos llega tarde", "r", "frecuencias"),
    ("qué parte de los ingresos aporta cada canal", "r",
     "agrupar_resumir"),
    ("cuánto de las ventas se explica por el precio y la temporada",
     "r", "regresion"),
]

# Frases nuevas, sin ajustar a ellas:
# por conceptos: las mismas tareas con otras palabras, no usado para
# ajustar reglas concretas.
FRASES_NUEVAS = [
    ("ticket promedio por sucursal", "r", "agrupar_resumir"),
    ("dejar únicamente las ventas cobradas", "trabajo", "filtrar"),
    ("mostrar solo pedidos entregados", "trabajo", "filtrar"),
    ("colocar los clientes de la A a la Z", "trabajo", "ordenar"),
    ("orden descendente por importe", "trabajo", "ordenar"),
    ("eliminar registros que están dos veces", "trabajo",
     "quitar_duplicados"),
    ("cruzar ventas con vendedores por su identificador", "trabajo",
     "unir_tablas"),
    ("detectar importes en negativo o clientes en blanco", "trabajo",
     "comprobar_calidad"),
    ("convertir las fechas que vienen como texto", "trabajo",
     "cambiar_tipo"),
    ("valores que se salen de lo normal en los precios", "r",
     "descriptivos"),
    ("la diferencia entre turnos es de verdad o puede ser azar", "r",
     "comparar_grupos"),
    ("redactar el párrafo del informe con los totales", "r",
     "texto_huecos"),
    ("cuántos de cada tipo y su peso en el total", "r", "frecuencias"),
    ("tiempo que pasa desde que se pide hasta que se entrega",
     "r", "calcular_fechas"),
    ("distribuir el presupuesto entre departamentos según su tamaño",
     "r", "repartir_total"),
    ("localizar en el otro fichero nombres escritos casi igual",
     "r", "buscar_parecidos"),
    ("cuál de las dos versiones vende más", "r", "variante_ab"),
    ("los cinco clientes que más compran", "r", "ranking_top_n"),
    ("qué fracción de envíos llega con retraso", "r", "frecuencias"),
    ("qué parte del gasto se lleva cada departamento", "r",
     "agrupar_resumir"),
    ("cuánto pesan el precio y la época en las ventas", "r",
     "regresion"),
    ("suma de ingresos por trimestre", "trabajo", "agrupar_resumir"),
    ("ventas acumuladas del año", "r", "acumulado_media_movil"),
    ("citas que coinciden en horario", "r", "detectar_solapes"),
    ("agrupar compradores por comportamiento parecido", "r",
     "clustering"),
    ("estimar las ventas del próximo trimestre", "r",
     "serie_temporal"),
    ("cuando baja el precio suben los pedidos", "r", "correlacion"),
    ("hacer un dibujo de barras con las ventas", "r", "grafico"),
    ("qué términos aparecen más en las reseñas", "r",
     "palabras_repetidas"),
    ("crear el campo importe con impuestos desde el precio",
     "trabajo", "calculadora"),
    ("ganancia por cada envío", "trabajo", "calculadora"),
    ("productos a punto de caducar", "r",
     "vencimientos_caducidades"),
    ("rellenar los huecos de la columna ciudad", "trabajo",
     "rellenar_vacios"),
]


def test_frases_nuevas_aterrizan_por_conceptos():
    assert len(FRASES_3) == 36
    assert len(FRASES_NUEVAS) == 33
    for tarea, banco, pieza in FRASES_3 + FRASES_NUEVAS:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # El calculadora en Trabajo y sin destino inventado cuando
    # no hay tarea que reconocer.
    destino = resolver_intencion("ganancia por cada envío")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert resolver_intencion("hola, buenas tardes") == []
    assert resolver_intencion("") == []


def test_frases_aterriza_en_su_pieza_y_banco():
    for tarea, banco, pieza in FRASES_1:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) == (banco, pieza), tarea


def test_frases_aterriza_entera():
    assert len(FRASES_2) == 33
    for tarea, banco, pieza in FRASES_2 + VARIANTES:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) == (banco, pieza), tarea
    # Segmentos y ratio no caen en la agrupación clásica, y la calculadora
    # aterriza en Trabajo.
    assert resolver_intencion(
        "agrupar clientes parecidos en segmentos")[0]["banco"] == "r"
    destino = resolver_intencion("margen por cada euro vendido")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    # En móvil el destino va tras el buscador, no enterrado tras las
    # preguntas guiadas y la paleta (orden flex de la envoltura).


def test_agrupacion_de_negocio_a_trabajo_y_con_calculo_a_r():
    assert resolver_intencion("cuánto vendí por sede")[0]["banco"] == "trabajo"
    assert resolver_intencion("media vendida por sede")[0]["banco"] == "r"


def test_calculadora_en_trabajo_con_explicacion_en_llano():
    destino = resolver_intencion("ratio por unidad")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"
    assert destino["banco_final"] == "trabajo"
    assert destino["familia"] == "Crear columnas"
    assert "columna nueva" in destino["porque"]
    assert "hueco" not in destino["porque"]
    assert "sin decidir" not in destino["porque"]


def test_familias_visibles_con_sus_piezas():
    cuentas = Counter(p["familia"] for p in CATALOGO_PIEZAS)
    assert cuentas == {
        "Entrada de la mesa": 1,
        "Resumir": 14,
        "Detectar": 9,
        "Relacionar": 8,
        "Prever": 7,
        "Comparar": 16,
        "Segmentar": 4,
        "Texto y fechas": 4,
        "Gráficos y texto": 4,
        "Salida": 1,
        "Avanzado": 1,
    }
    assert len(CATALOGO_PIEZAS) == 69  # pieza Salida a Dashboard
    # Filtrar ya no se ofrece en R, pero lo guardado sigue existiendo.
    assert "filtrar" not in {p["id"] for p in CATALOGO_PIEZAS}
    assert pieza_catalogo("filtrar") is not None
    assert buscar_piezas_banco("filtrar") == []


def test_ningun_nombre_es_pregunta_de_negocio():
    for pieza in CATALOGO_PIEZAS:
        assert "¿" not in pieza["titulo"], pieza
        assert "?" not in pieza["titulo"], pieza
        assert not pieza["titulo"].endswith("…"), pieza


def test_preguntas_guiadas_enlazadas_a_id():
    assert len(PREGUNTAS_GUIADAS) == 50
    ids_r = {p["id"] for p in CATALOGO_PIEZAS}
    for pregunta in PREGUNTAS_GUIADAS:
        assert pregunta["destinos"], pregunta["id"]
        for destino in pregunta["destinos"]:
            if destino["banco"] == "r" and destino["estado"] == "vigente":
                assert destino["pieza_id"] in ids_r, pregunta["id"]


def test_bases_y_tareas_con_destino_declarado():
    assert len(DESTINO_BASE_PLANTILLA) == 38
    assert destino_de_base("sec-ratio-rendimiento")[0]["estado"] == "vigente"
    cuentas = Counter()
    for tarea in TAREAS_ESTUDIADAS:
        destinos = destino_tarea(tarea)
        assert destinos, tarea["id"]
        cuentas[destinos[0]["pieza_id"]] += 1
    assert cuentas["calculadora"] == 16
    assert cuentas["ranking_top_n"] == 4
    assert sum(cuentas.values()) == 304


# Frases en llano (35 frases nuevas): 17 que ya
# aterrizaban, 13 sin destino, 3 equivocadas, la calculadora en sus dos
# variantes y dos sin destino que no deben inventarse. La
# corrección es de conceptos (ganar/cobrar/costar, mes que viene,
# diferencia en porcentaje, relación, tres sedes, segmentar,
# conciliar, panel), no de frases memorizadas.
FRASES_4 = [
    ("quiero ver de un vistazo cómo son los importes de las "
     "facturas, si se mueven mucho o poco", "r", "descriptivos"),
    ("qué parte de todo lo que entra se lleva cada canal", "r",
     "agrupar_resumir"),
    ("los cinco artículos que más dinero dejan", "r", "ranking_top_n"),
    ("hay días con cobros rarísimos que se salen de lo normal", "r",
     "descriptivos"),
    ("se me cuelan filas repetidas en el listado de clientes",
     "trabajo", "quitar_duplicados"),
    ("cuando subo el precio, ¿bajan las unidades que vendo?", "r",
     "correlacion"),
    ("qué hace que un cliente vuelva a comprar o no vuelva", "r",
     "variante_logistica"),
    ("con lo vendido estos meses, qué puedo esperar vender en "
     "septiembre", "r", "serie_temporal"),
    ("si sigue esta racha, cuándo me quedo sin stock", "r",
     "serie_temporal"),
    ("venden distinto la tienda y la web o es casualidad", "r",
     "comparar_grupos"),
    ("después del cambio de horario, ¿mejora el mismo equipo?", "r",
     "variante_pareadas"),
    ("las tres sedes rinden igual o una va por detrás", "r",
     "variante_anova"),
    ("separar clientes en grupos según cómo compran, sin decirle "
     "yo los grupos", "r", "clustering"),
    ("qué palabras se repiten en las opiniones que dejan los "
     "clientes", "r", "palabras_repetidas"),
    ("poner este resultado en el panel que mira mi socia cada "
     "mañana", "r", "salida_dashboard"),
    ("quitar los espacios y poner los nombres siempre igual, con "
     "la primera en mayúscula", "trabajo", "recortar_espacios"),
    ("dejar solo las filas de este año", "trabajo", "filtrar"),
    ("ordenar los pedidos del más reciente al más antiguo",
     "trabajo", "ordenar"),
    ("pegar el listado de clientes con el de pedidos usando el "
     "código de cliente", "trabajo", "unir_tablas"),
    ("emparejar cada cobro del banco con su factura para ver "
     "cuál falta", "trabajo", "unir_tablas"),
    ("suma lo cobrado en cada tienda", "trabajo", "agrupar_resumir"),
    ("cuántos pedidos ha hecho cada comercial", "trabajo",
     "agrupar_resumir"),
    ("total de kilos por proveedor", "trabajo", "agrupar_resumir"),
    ("ticket medio de cada sede", "r", "agrupar_resumir"),
    ("mediana de gasto por canal", "r", "agrupar_resumir"),
    ("cuánto gano por cada euro que vendo en cada producto",
     "trabajo", "calculadora"),
    ("crear una columna nueva multiplicando precio por unidades "
     "menos el descuento", "trabajo", "calculadora"),
    ("sumar dos columnas y guardar el resultado en otra",
     "trabajo", "calculadora"),
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("cuanto vendi por sede", "trabajo", "agrupar_resumir"),
    ("quiero saber si el mes que viene venderemos más que este",
     "r", "serie_temporal"),
    ("qué clientes se parecen entre sí por lo que compran", "r",
     "clustering"),
    ("la diferencia entre lo que cobro y lo que me cuesta, en "
     "porcentaje", "trabajo", "calculadora"),
]

# Las 8 del buscador de Trabajo : mismo resolver, mismo
# destino que en el banco R (antes 2/8, agrupación sin coincidir).
FRASES_5 = [
    ("quitar filas repetidas", "trabajo", "quitar_duplicados"),
    ("agrupar", "trabajo", "agrupar_resumir"),
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("suma lo cobrado en cada tienda", "trabajo", "agrupar_resumir"),
    ("dejar solo las de este año", "trabajo", "filtrar"),
    ("pegar clientes con pedidos", "trabajo", "unir_tablas"),
    ("emparejar cobros del banco con facturas", "trabajo",
     "unir_tablas"),
    ("ordenar del más reciente al más antiguo", "trabajo", "ordenar"),
]

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras.
FRASES_NUEVAS_2 = [
    ("quiero una foto general de cómo se mueven los gastos, si "
     "varían mucho", "r", "descriptivos"),
    ("cuando el envío sale más caro, piden menos: ¿están ligados?",
     "r", "correlacion"),
    ("al bajar el precio compran más unidades", "r", "correlacion"),
    ("qué empuja a un socio a renovar o dejarlo", "r",
     "variante_logistica"),
    ("qué hace que una factura se pague o se quede sin pagar", "r",
     "variante_logistica"),
    ("con las ventas de este año, qué cabe esperar en diciembre",
     "r", "serie_temporal"),
    ("a este ritmo, en qué mes se agota el almacén", "r",
     "serie_temporal"),
    ("estimar cuándo se acaba el género si sigue saliendo igual",
     "r", "serie_temporal"),
    ("el trimestre próximo venderemos más que este, ¿qué se "
     "espera?", "r", "serie_temporal"),
    ("qué venderemos el mes que viene si sigue la tendencia", "r",
     "serie_temporal"),
    ("tras cambiar el turno, ¿rinde mejor la misma cuadrilla?",
     "r", "variante_pareadas"),
    ("después de la obra, ¿atiende más rápido el mismo mostrador?",
     "r", "variante_pareadas"),
    ("cuatro oficinas venden parecido o alguna se queda atrás",
     "r", "variante_anova"),
    ("cinco delegaciones rinden lo mismo o hay una rezagada", "r",
     "variante_anova"),
    ("juntar compradores en perfiles según su forma de pedir, "
     "sin imponer yo los perfiles", "r", "clustering"),
    ("qué productos se parecen entre sí por quién los compra",
     "r", "clustering"),
    ("agrupar artículos por su comportamiento de venta parecido",
     "r", "clustering"),
    ("llevar este resumen al tablero que consulta dirección",
     "r", "salida_dashboard"),
    ("mostrar este resultado en el panel de dirección cada lunes",
     "r", "salida_dashboard"),
    ("conciliar los pagos de la pasarela con las ventas de la "
     "tienda", "trabajo", "unir_tablas"),
    ("emparejar albaranes con facturas para cazar el que falta",
     "trabajo", "unir_tablas"),
    ("cuánto queda por cada venta después de pagar el género",
     "trabajo", "calculadora"),
    ("beneficio que queda de cada euro facturado", "trabajo",
     "calculadora"),
    ("la brecha entre lo facturado y lo que cuesta servirlo, en "
     "tanto por ciento", "trabajo", "calculadora"),
    ("diferencia entre precio de venta y coste, en porcentaje",
     "trabajo", "calculadora"),
    ("restar el coste a lo cobrado y dejarlo guardado en otro "
     "campo", "trabajo", "calculadora"),
    ("dividir el gasto entre las ventas y guardarlo como campo "
     "nuevo", "trabajo", "calculadora"),
    ("importe típico y cuánto se dispersan los pedidos", "r",
     "descriptivos"),
    ("total cobrado por oficina", "trabajo", "agrupar_resumir"),
    ("cuánto gastamos en cada almacén", "trabajo", "agrupar_resumir"),
    ("quedarme con las ventas de la semana pasada", "trabajo",
     "filtrar"),
    ("colocar facturas de la más vieja a la más nueva", "trabajo",
     "ordenar"),
    ("cruzar almacenes con envíos usando la referencia", "trabajo",
     "unir_tablas"),
    ("las tres marcas que más facturan", "r", "ranking_top_n"),
]


def test_frases_trabajo_y_nuevas_aterrizan_por_conceptos():
    assert len(FRASES_4) == 33
    assert len(FRASES_5) == 8
    assert len(FRASES_NUEVAS_2) == 34
    for tarea, banco, pieza in (
            FRASES_4 + FRASES_5 + FRASES_NUEVAS_2):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado, y la calculadora sigue
    # en Trabajo en todas sus variantes.
    assert resolver_intencion(
        "quiero que me haga la contabilidad y me presente los "
        "impuestos") == []
    assert resolver_intencion("asdf qwer zxcv") == []
    assert resolver_intencion(
        "hazme la nómina y los seguros sociales") == []
    assert resolver_intencion("resérvame un vuelo a Sevilla") == []
    for tarea in ("sumar dos columnas y guardar el resultado en otra",
                  "cuánto gano por cada euro que vendo en cada "
                  "producto"):
        destino = resolver_intencion(tarea)[0]
        assert destino["estado"] == "vigente", tarea
        assert destino["banco"] == "trabajo", tarea
    # la pieza Salida a Dashboard ya existe en la mesa.
    destino = resolver_intencion(
        "poner este resultado en el panel que mira mi socia cada "
        "mañana")[0]
    assert destino["estado"] == "vigente"


# Frases en llano (40 frases nuevas, con las mismas piezas en
# los dos bancos): 26 que ya aterrizaban, 3 sin pieza hoy, 5 sin
# destino y 6 equivocadas. La corrección es de conceptos (parte de
# cada cien, causa de repetir, futuro estacional, casar con
# factura, valor central, margen en %, veces y peso, pinta
# barras), no de frases memorizadas.
FRASES_6 = [
    ("quiero una foto general de los importes, cuánto varían y "
     "dónde se concentran", "r", "descriptivos"),
    ("de cada cien euros que entran, cuántos vienen de la web y "
     "cuántos de tienda", "r", "agrupar_resumir"),
    ("qué tres productos dejan más dinero en total", "r",
     "ranking_top_n"),
    ("hay cobros desorbitados que no pegan con el resto, quiero "
     "verlos", "r", "descriptivos"),
    ("el mismo cliente me aparece dos veces clavado en la lista",
     "trabajo", "quitar_duplicados"),
    ("cuando encarece un artículo, se venden menos unidades o no "
     "tiene nada que ver", "r", "correlacion"),
    ("qué hace que un comprador repita y otro desaparezca", "r",
     "variante_logistica"),
    ("con la marcha de estos meses, cuánto venderé en otoño", "r",
     "serie_temporal"),
    ("a este ritmo de salidas, en qué fecha se vacía el almacén",
     "r", "serie_temporal"),
    ("la tienda física vende de verdad distinto que internet o es "
     "suerte", "r", "comparar_grupos"),
    ("tras cambiar el turno, el mismo equipo rinde mejor que "
     "antes", "r", "variante_pareadas"),
    ("las tres tiendas van parejas o alguna se queda atrás de "
     "verdad", "r", "variante_anova"),
    ("agrupa a los compradores por su forma de comprar sin que yo "
     "le diga los grupos", "r", "clustering"),
    ("qué palabras salen una y otra vez en las reseñas", "r",
     "palabras_repetidas"),
    ("quiero ver este resultado en el panel de cada mañana", "r",
     "salida_dashboard"),
    ("quita huecos sobrantes y deja los nombres siempre con la "
     "inicial grande", "trabajo", "recortar_espacios"),
    ("quédate únicamente con los pedidos de este año", "trabajo",
     "filtrar"),
    ("pon los pedidos de más nuevo a más viejo", "trabajo",
     "ordenar"),
    ("cruza clientes y pedidos por su código para verlos juntos",
     "trabajo", "unir_tablas"),
    ("casa cada ingreso del banco con su factura y dime cuál "
     "queda suelto", "trabajo", "unir_tablas"),
    ("cuánto dinero ha entrado en cada tienda", "trabajo",
     "agrupar_resumir"),
    ("cuántos pedidos lleva cada vendedor", "trabajo",
     "agrupar_resumir"),
    ("suma los kilos que nos trae cada proveedor", "trabajo",
     "agrupar_resumir"),
    ("gasto medio por compra en cada tienda", "r",
     "agrupar_resumir"),
    ("valor central del gasto según el canal", "r",
     "agrupar_resumir"),
    ("de cada euro vendido, cuánto me queda limpio en cada "
     "producto", "trabajo", "calculadora"),
    ("crea una columna con precio por unidades quitando el "
     "descuento", "trabajo", "calculadora"),
    ("suma importe y coste y guarda eso en una columna nueva",
     "trabajo", "calculadora"),
    ("cuánto vendí por sede", "trabajo", "agrupar_resumir"),
    ("cuanto dinero entro en cada sucursal", "trabajo",
     "agrupar_resumir"),
    ("el mes que viene venderemos más o menos que este", "r",
     "serie_temporal"),
    ("qué clientes se comportan parecido al comprar", "r",
     "clustering"),
    ("qué porcentaje me queda entre lo que cobro y lo que me "
     "cuesta", "trabajo", "calculadora"),
    ("qué versión de la página convierte mejor, la nueva o la "
     "antigua", "r", "variante_ab"),
    ("cuántos días tardan los pedidos en llegar desde que se "
     "hacen", "r", "calcular_fechas"),
    ("cuántas veces aparece cada producto y qué peso tiene", "r",
     "frecuencias"),
    ("pinta las ventas por sede en barras", "r", "grafico"),
    ("comprueba que ningún importe sea negativo ni falte la sede",
     "trabajo", "comprobar_calidad"),
]

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras y sus vecinos.
FRASES_NUEVAS_3 = [
    ("de cada 100 pedidos, cuántos salen de cada almacén", "r",
     "agrupar_resumir"),
    ("qué parte de cada cien ventas corresponde a cada canal",
     "r", "agrupar_resumir"),
    ("de cada cien clientes, cuántos repiten compra", "r",
     "frecuencias"),
    ("importes desmesurados que no cuadran con los demás", "r",
     "descriptivos"),
    ("cobros exagerados que no pegan con el resto del mes", "r",
     "descriptivos"),
    ("qué hace que un socio se quede o se marche", "r",
     "variante_logistica"),
    ("qué influye en que un cliente repita o no vuelva", "r",
     "variante_logistica"),
    ("qué hace que una factura se pague o quede sin pagar", "r",
     "variante_logistica"),
    ("cuánto venderemos en verano si sigue la marcha", "r",
     "serie_temporal"),
    ("qué ingresos cabe esperar en invierno con este ritmo", "r",
     "serie_temporal"),
    ("cuánto facturaremos en primavera", "r", "serie_temporal"),
    ("ventas de otoño por sede", "trabajo", "agrupar_resumir"),
    ("deja cada nombre con la primera letra en grande", "trabajo",
     "mayusculas"),
    ("pon los apellidos en minúsculas", "trabajo", "mayusculas"),
    ("recorta los blancos que sobran al principio y al final",
     "trabajo", "recortar_espacios"),
    ("rellena los huecos vacíos de la columna ciudad", "trabajo",
     "rellenar_vacios"),
    ("coloca los pedidos de más viejo a más nuevo", "trabajo",
     "ordenar"),
    ("ordena las facturas de la más antigua a la más reciente",
     "trabajo", "ordenar"),
    ("casa cada pago de la pasarela con su pedido y dime el que "
     "queda suelto", "trabajo", "unir_tablas"),
    ("casar los cobros del extracto con sus facturas", "trabajo",
     "unir_tablas"),
    ("ventas de la casa por sede", "trabajo", "agrupar_resumir"),
    ("importe central del ticket por tienda", "r",
     "agrupar_resumir"),
    ("valor central de los importes", "r", "descriptivos"),
    ("qué tanto por ciento me queda de lo que cobro tras pagar "
     "el género", "trabajo", "calculadora"),
    ("porcentaje que me queda entre precio de venta y coste",
     "trabajo", "calculadora"),
    ("qué porcentaje de pedidos llega tarde", "r", "frecuencias"),
    ("cuántas veces sale cada marca y su peso en el total", "r",
     "frecuencias"),
    ("cuántas veces aparece cada estado y qué parte es", "r",
     "frecuencias"),
    ("cuántos pedidos lleva cada vendedor", "trabajo",
     "agrupar_resumir"),
    ("pinta el gasto por mes en líneas", "r", "grafico"),
    ("muéstrame las ventas por canal en un gráfico", "r",
     "grafico"),
    ("ventas por sede", "trabajo", "agrupar_resumir"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos():
    assert len(FRASES_6) == 38
    assert len(FRASES_NUEVAS_3) == 32
    for tarea, banco, pieza in FRASES_6 + FRASES_NUEVAS_3:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado (las 2 que
    # completan las 40 ), y la calculadora aterriza en Trabajo
    # banco también en el margen contado en porcentaje.
    assert resolver_intencion(
        "hazme la declaración de la renta y preséntala") == []
    assert resolver_intencion("blorp zzz qqq") == []
    destino = resolver_intencion(
        "qué porcentaje me queda entre lo que cobro y lo que me "
        "cuesta")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"


# Frases en llano con las mismas piezas en los dos bancos: la causa
# de un sí/no contado como dos estados es relacionar, no prever, y
# el margen en % que sobrevive tras pagar la mercancía es la
# calculadora de Trabajo, no frecuencias. Lo que se prueba son los
# conceptos, no frases memorizadas.
FRASES_7 = [
    ("de cada cien euros cobrados, qué parte entra por internet y "
     "qué parte por la tienda", "r", "agrupar_resumir"),
    ("de cada cien socios, cuántos renuevan la cuota", "r",
     "frecuencias"),
    ("hay recibos disparatados que no encajan con los demás, "
     "enséñamelos", "r", "descriptivos"),
    ("pega la ficha de cada cliente con sus pedidos usando su "
     "código", "trabajo", "unir_tablas"),
    ("qué empuja a que un abonado se quede y otro se marche", "r",
     "variante_logistica"),
    ("qué influye en que una factura acabe pagada o quede "
     "pendiente", "r", "variante_logistica"),
    ("si sigue este ritmo, cuánto facturaremos cuando llegue el "
     "invierno", "r", "serie_temporal"),
    ("ventas del otoño pasado por cada tienda", "trabajo",
     "agrupar_resumir"),
    ("deja los apellidos con la primera letra en grande",
     "trabajo", "mayusculas"),
    ("recorta los blancos de sobra de los nombres", "trabajo",
     "recortar_espacios"),
    ("rellena los huecos vacíos de la ciudad con sin dato",
     "trabajo", "rellenar_vacios"),
    ("coloca las entregas de la más reciente a la más antigua",
     "trabajo", "ordenar"),
    ("coloca los pedidos del más viejo al más nuevo", "trabajo",
     "ordenar"),
    ("casa cada cobro de la pasarela con su pedido y señala el "
     "que quede suelto", "trabajo", "unir_tablas"),
    ("ventas de la casa separadas por sede", "trabajo",
     "agrupar_resumir"),
    ("cifra central de lo que gasta cada cliente según el canal",
     "r", "agrupar_resumir"),
    ("cifra central de los importes de toda la tabla", "r",
     "descriptivos"),
    ("de lo que facturo, qué porcentaje sobrevive tras pagar la "
     "mercancía", "trabajo", "calculadora"),
    ("crea una columna nueva con unidades por precio menos el "
     "descuento", "trabajo", "calculadora"),
    ("qué porcentaje de entregas llega con retraso", "r",
     "frecuencias"),
    ("cuántas veces sale cada marca y qué peso tiene en el "
     "conjunto", "r", "frecuencias"),
    ("cuántos pedidos atiende cada comercial", "trabajo",
     "agrupar_resumir"),
    ("dibuja el gasto de cada mes en líneas", "r", "grafico"),
    ("muéstrame en barras lo vendido en cada sede", "r",
     "grafico"),
    ("suma lo vendido en cada sede", "trabajo", "agrupar_resumir"),
    ("cuanto dinero entro en cada delegacion", "trabajo",
     "agrupar_resumir"),
    ("gasto medio de cada compra según la tienda", "r",
     "agrupar_resumir"),
    ("cuando sube el precio, bajan las unidades vendidas o no "
     "guarda relación", "r", "correlacion"),
    ("las cuatro sedes venden parecido o alguna destaca de "
     "verdad", "r", "variante_anova"),
    ("agrupa compradores por su manera de comprar sin decirte yo "
     "los grupos", "r", "clustering"),
    ("qué palabras se repiten en las opiniones de clientes", "r",
     "palabras_repetidas"),
    ("quiero este resultado en el panel que miro cada mañana",
     "r", "salida_dashboard"),
    ("el mismo cliente aparece repetido tal cual dos veces",
     "trabajo", "quitar_duplicados"),
    ("quédate solo con las ventas de este año", "trabajo",
     "filtrar"),
    ("comprueba que ningún importe venga en negativo y que "
     "siempre haya sede", "trabajo", "comprobar_calidad"),
    ("qué tres artículos dejan más dinero sumando todo",
     "r", "ranking_top_n"),
    ("cuántos días pasan entre hacer el pedido y recibirlo",
     "r", "calcular_fechas"),
    ("qué versión de la tienda en línea convierte mejor, la "
     "nueva o la anterior", "r", "variante_ab"),
]

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras y sus vecinos.
FRASES_NUEVAS_4 = [
    ("qué determina que un pedido salga entregado o devuelto",
     "r", "variante_logistica"),
    ("qué hace que una solicitud acabe aprobada o rechazada",
     "r", "variante_logistica"),
    ("qué influye en que un cliente compre o se vaya", "r",
     "variante_logistica"),
    ("qué empuja a que un socio siga o se borre", "r",
     "variante_logistica"),
    ("qué hace que un recibo se cobre o quede impagado", "r",
     "variante_logistica"),
    ("qué influye en que una cuota se renueve o se cancele",
     "r", "variante_logistica"),
    ("qué porcentaje sobrevive de lo vendido tras pagar el "
     "género", "trabajo", "calculadora"),
    ("de lo que ingreso, qué tanto por ciento aguanta después "
     "de pagar a proveedores", "trabajo", "calculadora"),
    ("qué parte de lo facturado resta una vez pagada la "
     "mercancía", "trabajo", "calculadora"),
    ("porcentaje que permanece de lo que vendo descontado el "
     "coste del producto", "trabajo", "calculadora"),
    ("de cada cien euros que facturo, cuántos sobreviven tras "
     "pagar la mercancía", "trabajo", "calculadora"),
    ("qué parte de lo que cobro se va en mercancía",
     "trabajo", "calculadora"),
    ("cuánto influye el precio en las ventas", "r", "regresion"),
    ("qué influye en el importe de la factura", "r",
     "regresion"),
    ("qué porcentaje de facturas queda pendiente", "r",
     "frecuencias"),
    ("qué porcentaje de clientes sobrevive al año", "r",
     "frecuencias"),
    ("qué porcentaje queda pendiente de cobro", "r",
     "frecuencias"),
    ("qué porcentaje de entregas llega con retraso", "r",
     "frecuencias"),
    ("de cada cien socios, cuántos renuevan la cuota", "r",
     "frecuencias"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_2():
    assert len(FRASES_7) == 38
    assert len(FRASES_NUEVAS_4) == 19
    for tarea, banco, pieza in FRASES_7 + FRASES_NUEVAS_4:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado (las 2 que
    # completan las 40 ), la causa de una cantidad no
    # es logística y la calculadora aterriza en Trabajo también en el
    # margen que sobrevive tras pagar la mercancía.
    assert resolver_intencion(
        "hazme la nómina de este mes y págala") == []
    assert resolver_intencion("zzz blorp qqq") == []
    assert resolver_intencion(
        "qué hace que suban las ventas") == []
    destino = resolver_intencion(
        "de lo que facturo, qué porcentaje sobrevive tras pagar "
        "la mercancía")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"


# Frases en llano (41 frases nuevas, con las mismas piezas en
# los dos bancos): 26 que ya aterrizaban, 3 sin pieza hoy, 2 sin
# destino correctos y 10 equivocadas (causa sí/no tarde/a su hora y
# acepte/rechace; cifra del centro con grupo y valor del medio sin
# grupo; donde falte, escribe pendiente; pinta en columnas;
# repetidos fila a fila dejando uno; avísame a cero o sin vendedor;
# cuántos compran frente a la antigua; veces y parte). La
# corrección es de conceptos, no de frases memorizadas.
FRASES_8 = [
    ("de cada cien pedidos, cuántos salen a tiempo", "r",
     "frecuencias"),
    ("qué parte de cada cien euros de venta se la lleva cada "
     "canal", "r", "agrupar_resumir"),
    ("hay importes rarísimos que se salen de lo normal, "
     "muéstramelos", "r", "descriptivos"),
    ("junta cada factura con su cliente por el número de "
     "cliente", "trabajo", "unir_tablas"),
    ("qué hace que un cliente repita compra o no vuelva nunca",
     "r", "variante_logistica"),
    ("qué empuja a que un envío llegue tarde o llegue a su hora",
     "r", "variante_logistica"),
    ("qué influye en que un presupuesto se acepte o se rechace",
     "r", "variante_logistica"),
    ("si el negocio sigue como va, cuánto venderemos cuando "
     "llegue Navidad", "r", "serie_temporal"),
    ("ventas de la primavera pasada por cada delegación",
     "trabajo", "agrupar_resumir"),
    ("pon los nombres de ciudad todo en mayúsculas", "trabajo",
     "mayusculas"),
    ("quita los espacios que sobran al principio y al final de "
     "cada nombre", "trabajo", "recortar_espacios"),
    ("donde falte el teléfono, escribe pendiente", "trabajo",
     "rellenar_vacios"),
    ("ordena las facturas de la más nueva a la más vieja",
     "trabajo", "ordenar"),
    ("pon los pedidos del más antiguo al más reciente",
     "trabajo", "ordenar"),
    ("cruza los cobros del banco con las facturas y dime cuál "
     "no tiene pareja", "trabajo", "filas_sin_pareja"),
    ("lo vendido en cada tienda, separado tienda a tienda",
     "trabajo", "agrupar_resumir"),
    ("el importe del centro, ni el mayor ni el menor, en cada "
     "canal", "r", "agrupar_resumir"),
    ("el valor del medio de los importes de todas las ventas",
     "r", "descriptivos"),
    ("de cada cien euros que cobro, cuántos me quedan después "
     "de pagar el género", "trabajo", "calculadora"),
    ("qué tanto por ciento de lo que vendo me queda limpio tras "
     "pagar la mercancía", "trabajo", "calculadora"),
    ("crea una columna con el precio por las unidades y "
     "réstale el porte", "trabajo", "calculadora"),
    ("qué porcentaje de clientes devuelve el producto", "r",
     "frecuencias"),
    ("cuántas veces aparece cada producto y qué parte del "
     "total supone", "r", "frecuencias"),
    ("cuántos pedidos despacha cada almacén", "trabajo",
     "agrupar_resumir"),
    ("pinta en columnas las ventas de cada mes", "r", "grafico"),
    ("suma las ventas de cada comercial", "trabajo",
     "agrupar_resumir"),
    ("cuanto se vendio en cada sucursal", "trabajo",
     "agrupar_resumir"),
    ("ticket medio de cada tienda", "r", "agrupar_resumir"),
    ("si subo el precio, se venden menos unidades o no tiene "
     "nada que ver", "r", "correlacion"),
    ("las tres tiendas facturan parecido o una se despega de "
     "verdad", "r", "variante_anova"),
    ("junta a los clientes en grupos parecidos sin que yo te "
     "diga cuáles", "r", "clustering"),
    ("qué palabras salen más en los comentarios de los "
     "clientes", "r", "palabras_repetidas"),
    ("deja este resultado fijo en el panel que miro cada "
     "mañana", "r", "salida_dashboard"),
    ("hay clientes repetidos fila a fila, deja uno de cada",
     "trabajo", "quitar_duplicados"),
    ("deja solo los pedidos de este trimestre", "trabajo",
     "filtrar"),
    ("avísame si alguna cantidad viene a cero o sin vendedor",
     "trabajo", "comprobar_calidad"),
    ("los cinco productos que más dinero dejan en total",
     "r", "ranking_top_n"),
    ("cuántos días tarda un pedido desde que entra hasta que "
     "se entrega", "r", "calcular_fechas"),
    ("de los que ven la página nueva, cuántos compran frente a "
     "los de la antigua", "r", "variante_ab"),
]

# Frases nuevas, sin ajustar a ellas:
# las mismas tareas con otras palabras y sus vecinos.
FRASES_NUEVAS_5 = [
    ("qué determina que una entrega llegue con retraso o "
     "puntual", "r", "variante_logistica"),
    ("qué hace que un envío llegue a tiempo o se retrase", "r",
     "variante_logistica"),
    ("qué empuja a que una oferta se apruebe o se deniegue",
     "r", "variante_logistica"),
    ("qué influye en que un cliente acepte la propuesta o la "
     "rechace", "r", "variante_logistica"),
    ("qué porcentaje de envíos llega tarde", "r", "frecuencias"),
    ("cuánto influye el precio en las ventas", "r", "regresion"),
    ("la cifra del centro de los gastos en cada tienda", "r",
     "agrupar_resumir"),
    ("el importe del medio de cada comercial, ni el más alto "
     "ni el más bajo", "r", "agrupar_resumir"),
    ("el gasto del centro de todas las compras", "r",
     "descriptivos"),
    ("si no hay correo, pon sin correo", "trabajo",
     "rellenar_vacios"),
    ("donde no venga la ciudad, escribe desconocida", "trabajo",
     "rellenar_vacios"),
    ("las celdas vacías del teléfono déjalas como pendiente",
     "trabajo", "rellenar_vacios"),
    ("avísame si falta el teléfono", "trabajo",
     "comprobar_calidad"),
    ("escribe un resumen con las cifras de ventas", "r",
     "texto_huecos"),
    ("dibuja en columnas lo vendido por canal", "r", "grafico"),
    ("muéstrame en columnas el gasto de cada mes", "r",
     "grafico"),
    ("representa las ventas de cada sede en columnas", "r",
     "grafico"),
    ("agrupa las ventas por mes en una tabla", "trabajo",
     "agrupar_resumir"),
    ("hay pedidos repetidos línea a línea, quédate con uno de "
     "cada", "trabajo", "quitar_duplicados"),
    ("clientes duplicados fila a fila, deja solo uno",
     "trabajo", "quitar_duplicados"),
    ("repetir el cierre por cada cliente", "trabajo",
     "repetir_por_cada"),
    ("dime si algún importe viene a cero o sin fecha",
     "trabajo", "comprobar_calidad"),
    ("avísame cuando una fila no tenga vendedor o traiga la "
     "cantidad en blanco", "trabajo", "comprobar_calidad"),
    ("mira si hay pedidos sin cliente o con importe negativo",
     "trabajo", "comprobar_calidad"),
    ("deja solo los pedidos sin vendedor", "trabajo", "filtrar"),
    ("qué porcentaje de pedidos viene sin vendedor", "r",
     "frecuencias"),
    ("de los que entran en la versión nueva, cuántos se "
     "registran frente a los de la vieja", "r", "variante_ab"),
    ("la página actual frente a la anterior, cuántos acaban "
     "comprando en cada una", "r", "variante_ab"),
    ("cuántos compran de los que ven el diseño nuevo contra el "
     "antiguo", "r", "variante_ab"),
    ("ordena las páginas de la más nueva a la más antigua",
     "trabajo", "ordenar"),
    ("cuántas veces sale cada marca y qué parte del total es",
     "r", "frecuencias"),
    ("cada estado, cuántas veces aparece y qué porcentaje "
     "supone", "r", "frecuencias"),
    ("qué parte del total es cada canal", "r",
     "agrupar_resumir"),
]


def test_frases_y_frases_nuevas_aterrizan_por_conceptos_3():
    assert len(FRASES_8) == 39
    assert len(FRASES_NUEVAS_5) == 33
    for tarea, banco, pieza in FRASES_8 + FRASES_NUEVAS_5:
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"], destinos[0]["pieza_id"]) ==\
            (banco, pieza), tarea
    # Sin tarea reconocible no hay destino inventado (las 2 que
    # completan las 41 ) y la calculadora aterriza en Trabajo
    # banco también en el margen de cada cien euros.
    assert resolver_intencion(
        "resérvame un vuelo a Madrid para mañana") == []
    assert resolver_intencion("asdf qwer zxcv") == []
    assert resolver_intencion("pídeme un taxi para mañana") == []
    assert resolver_intencion("qqq zzz blorp") == []
    destino = resolver_intencion(
        "de cada cien euros que cobro, cuántos me quedan "
        "después de pagar el género")[0]
    assert destino["estado"] == "vigente"
    assert destino["banco"] == "trabajo"


# Frases en llano (42 frases nuevas, con las mismas piezas en
# los dos bancos): 25 que ya aterrizaban, 3 sin pieza hoy, 2 sin
# destino correctos y 12 equivocadas (total cobrado por grupo al
# hueco; causa apruebe/tumbe y baja/siga; cifra típica del centro sin
# grupo; metida dos veces y filas calcadas; versión A y B;
# porcentaje del total por sede; no aparecen en el extracto; si
# seguimos así facturaremos; sube/suben; se repite en reseñas).
# La corrección es de conceptos, no de frases memorizadas.
FRASES_9 = [
    ("qué hace que una entrega se retrase o llegue puntual", "r",
     "variante_logistica"),
    ("qué pesa para que una oferta se apruebe o se tumbe", "r",
     "variante_logistica"),
    ("qué lleva a que un socio se dé de baja o siga con nosotros",
     "r", "variante_logistica"),
    ("la cifra que queda en el centro de los importes de cada "
     "vendedor", "r", "agrupar_resumir"),
    ("el importe típico del centro, sin separar por nada, de "
     "todos los pedidos", "r", "descriptivos"),
    ("si no hay correo, pon sin correo", "trabajo",
     "rellenar_vacios"),
    ("donde la casilla del descuento venga vacía, déjalo a cero",
     "trabajo", "rellenar_vacios"),
    ("dibújame unas barras con lo vendido mes a mes", "r",
     "grafico"),
    ("quiero ver en un gráfico cómo suben y bajan las ventas",
     "r", "grafico"),
    ("la misma venta está metida dos veces, quédate con una",
     "trabajo", "quitar_duplicados"),
    ("hay filas calcadas una a otra, borra las que sobran",
     "trabajo", "quitar_duplicados"),
    ("dime si algún importe viene vacío o algún cliente sin "
     "nombre", "trabajo", "comprobar_calidad"),
    ("revisa que no falte ningún dato ni venga nada raro",
     "trabajo", "comprobar_calidad"),
    ("con el diseño nuevo de la tienda, compra más gente que "
     "con el viejo", "r", "variante_ab"),
    ("cuántos de cada cien que entran acaban pagando, en la "
     "versión A y en la B", "r", "variante_ab"),
    ("cuántas veces sale cada talla y qué parte del total es",
     "r", "frecuencias"),
    ("de cada cien euros que entran, cuántos se me van en "
     "comprar el género y cuántos me quedan", "trabajo",
     "calculadora"),
    ("qué parte de lo que cobro me queda después de pagar lo "
     "que costó la mercancía", "trabajo", "calculadora"),
    ("añade una columna que multiplique unidades por precio y "
     "quite el descuento", "trabajo", "calculadora"),
    ("cuánto se ha vendido en cada provincia", "trabajo",
     "agrupar_resumir"),
    ("total cobrado por cada comercial este año", "trabajo",
     "agrupar_resumir"),
    ("la media de importe de cada canal de venta", "r",
     "agrupar_resumir"),
    ("qué tanto por ciento del total vende cada sede", "r",
     "agrupar_resumir"),
    ("quédate solo con las ventas de la sede Norte", "trabajo",
     "filtrar"),
    ("pon las ventas de la más reciente a la más antigua",
     "trabajo", "ordenar"),
    ("pega a cada pedido los datos de su cliente", "trabajo",
     "unir_tablas"),
    ("qué pedidos no aparecen en el extracto del banco",
     "trabajo", "filas_sin_pareja"),
    ("si seguimos así, cuánto facturaremos en diciembre", "r",
     "serie_temporal"),
    ("cuando sube el descuento, suben también las unidades "
     "vendidas", "r", "correlacion"),
    ("agrupa a los clientes en tipos parecidos sin decirte yo "
     "los tipos", "r", "clustering"),
    ("qué se repite más en las reseñas que dejan los clientes",
     "r", "palabras_repetidas"),
    ("quiero este número fijo en mi panel de cada mañana", "r",
     "salida_dashboard"),
    ("las diez referencias que más facturan", "r",
     "ranking_top_n"),
    ("cuántos días pasan entre que entra el pedido y se "
     "entrega", "r", "calcular_fechas"),
    ("hay importes desorbitados que no cuadran con el resto",
     "r", "descriptivos"),
    ("pasa los apellidos a mayúsculas", "trabajo", "mayusculas"),
    ("recorta los espacios sobrantes de los nombres", "trabajo",
     "recortar_espacios"),
    ("vende igual la tienda del norte que la del sur o hay "
     "diferencia de verdad", "r", "comparar_grupos"),
    ("qué porcentaje de pedidos llega con retraso", "r",
     "frecuencias"),
    ("cuanto vendio cada almacen el mes pasado", "trabajo",
     "agrupar_resumir"),
]
