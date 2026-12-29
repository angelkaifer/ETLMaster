"""Frases nuevas en su pieza: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)


def test_tarjetas_n_tarjetas_por_probabilidad():
    # N tarjetas: compatibles ordenadas por
    # probabilidad, la mas probable destacada y las demas
    # visibles, con oficio en llano y que pasara. La
    # correcta va entre las ensenadas aunque no sea la
    # primera.
    destinos = resolver_intencion(
        "pronóstico ARIMA de las ventas de cada mes")
    assert len(destinos) == 2
    assert {(d["banco"], d["pieza_id"]) for d in destinos} == {
        ("trabajo", "agrupar_resumir"),
        ("r", "variante_arima"),
    }
    assert {d["oficio"] for d in destinos} == {
        "Preparar los datos", "Calcular e informar"}
    assert all(d["duda"] and d["que_pasara"] for d in destinos)
    assert destinos[0]["destacada"] is True
    assert all(d["destacada"] is False for d in destinos[1:])
    probabilidades = [d["probabilidad"] for d in destinos]
    assert probabilidades == sorted(probabilidades, reverse=True)
    assert len(destinos) <= 8
    # Unica probable: una sola propuesta y sin estorbar.
    for tarea, banco, pieza in (
            ("quita las filas duplicadas",
             "trabajo", "quitar_duplicados"),
            ("cuánto vendí por sede",
             "trabajo", "agrupar_resumir"),
            ("media de ventas por canal",
             "r", "agrupar_resumir"),
            ("margen por cada euro vendido",
             "trabajo", "calculadora")):
        destinos = resolver_intencion(tarea)
        assert len(destinos) == 1, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza), tarea
        assert destinos[0]["duda"] is False
    # Los cinco graves de la la pieza correcta
    # esta entre lo ensenado y lo negado no se propone ni
    # se nombra en titulo, familia o que pasara.
    for tarea, banco, pieza, negada in (
            ("qué citas de mañana siguen sin confirmar "
             "en la clínica", "trabajo", "filtrar", None),
            ("solo necesito las columnas de socio, cuota "
             "y vencimiento, con nombres más claros",
             "trabajo", "seleccionar_renombrar", None),
            ("pronóstico ARIMA de las ventas de cada mes",
             "r", "variante_arima", None),
            ("días que van del alta a la primera visita "
             "de cada socio", "r", "calcular_fechas", None),
            ("sin redactar texto con cifras, altas por "
             "mes en gráfico de líneas",
             "r", "grafico", "redactar")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"]) for d in destinos}, tarea
        if negada:
            for d in destinos:
                texto = " ".join(
                    str(d.get(clave, "")) for clave in
                    ("titulo", "familia", "que_pasara"))
                assert negada not in texto.lower(), tarea


def test_frases():
    # Estas frases, por su estructura:
    # con conceptos generales:
    # la pieza la pieza
    # correcta esta entre lo ensenado, lo negado no
    # se propone ni se nombra como tarea, la familia
    # nunca queda vacia y el que-pasara es frase
    # completa, no un fragmento recortado.
    for tarea, banco, pieza in (
            ("pasa los códigos de provincia a su nombre "
             "completo según la tabla de equivalencias",
             "trabajo", "mapear"),
            ("detecta registros duplicados aunque no sean "
             "idénticos del todo, con parecido estadístico",
             "r", "duplicados_estadisticos"),
            ("qué días faltan datos de ventas en cada "
             "tienda, los huecos de ausencia",
             "r", "huecos_ausencia"),
            ("sin rellenar los huecos, dime dónde faltan "
             "datos de contacto", "r", "huecos_ausencia"),
            ("dime dónde faltan datos de contacto, sin "
             "rellenar nada", "r", "huecos_ausencia"),
            ("sin quitar duplicados, detecta qué registros "
             "están repetidos aunque varíen un poco",
             "r", "duplicados_estadisticos"),
            ("detecta qué registros están repetidos aunque "
             "varíen un poco, sin quitar ninguno",
             "r", "duplicados_estadisticos"),
            ("calcula en cada fila los días entre la fecha "
             "de pedido y la de entrega restando fechas",
             "trabajo", "calculadora"),
            ("desviación típica del gasto por cada segmento",
             "r", "agrupar_resumir"),
            ("calcula el porcentaje de descuento de cada "
             "línea dividiendo rebaja entre precio",
             "trabajo", "calculadora"),
            ("hay renglones sin nada escrito entre los "
             "datos, bórralos", "trabajo",
             "quitar_filas_vacias"),
            ("dime qué tan fiables y completos están estos "
             "datos en general", "trabajo",
             "comprobar_calidad"),
            ("repite cada producto una vez por cada talla "
             "que tenga", "trabajo", "repetir_por_cada"),
            ("encuentra clientes parecidos a este en su "
             "forma de comprar", "r", "buscar_parecidos"),
            ("saca una muestra para auditar facturas, "
             "elegida con criterio estadístico",
             "r", "muestra_auditoria"),
            ("regresión logística para predecir si un "
             "cliente se dará de baja o no",
             "r", "variante_logistica"),
            ("compara las cantidades vendidas antes y "
             "después del cambio de precio",
             "r", "comparar_cantidades"),
            ("prueba de una muestra: si la media de "
             "llenado se aparta de los 500 gramos "
             "prometidos", "r", "variante_una_muestra"),
            ("McNemar para el cambio de opinión de las "
             "mismas personas antes y después",
             "r", "variante_mcnemar"),
            ("gráfico de investigación para explorar la "
             "relación entre dos medidas con su ajuste",
             "r", "grafico_investigacion")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"]) for d in destinos}, tarea
        for d in destinos:
            assert d["familia"], tarea
            assert d["que_pasara"], tarea
            assert not d["que_pasara"][0].islower(), tarea
    # En las negaciones:
    # D10 y D13 el que-pasara llega entero y la
    # familia no queda vacia; la tarea negada no se
    # nombra en titulo, familia ni que-pasara.
    for tarea, negada in (
            ("sin recortar el texto, saca los códigos "
             "postales que aparecen dentro de las "
             "direcciones", "recortar"),
            ("saca los códigos postales que aparecen "
             "dentro de las direcciones, sin recortar "
             "el texto", "recortar"),
            ("sin agrupar por parecido, segmenta los "
             "clientes por tramos de gasto", "agrupar"),
            ("sin redactar texto, gráfico de líneas con "
             "la evolución de visitas por semana",
             "redactar"),
            ("gráfico de líneas con la evolución de "
             "visitas por semana, sin redactar texto",
             "redactar"),
            ("sin filtrar ninguna fila, ordena los "
             "clientes por apellido", "filtrar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        for d in destinos:
            assert d["familia"], tarea
            assert not d["que_pasara"][0].islower(), tarea
            texto = " ".join(
                str(d.get(clave, "")) for clave in
                ("titulo", "familia", "que_pasara"))
            assert negada not in texto.lower(), tarea
    # Lo negado nunca se propone, tampoco como
    # ganadora: rellenar y quitar negados no salen.
    for tarea, prohibida in (
            ("dime dónde faltan datos de contacto, sin "
             "rellenar nada", "rellenar_vacios"),
            ("sin quitar duplicados, detecta qué registros "
             "están repetidos aunque varíen un poco",
             "quitar_duplicados")):
        assert prohibida not in {
            d["pieza_id"] for d in resolver_intencion(tarea)}
    # Concordancia de ambos buscadores: tocar la
    # tarjeta o el banner del otro banco arrastra la
    # frase y la re-pregunta alli, en ambos sentidos.


def test_frases_2():
    # Estas frases, por su estructura:
    # con conceptos generales:
    # la pieza la pieza
    # correcta esta entre lo ensenado, lo negado no
    # se propone ni se nombra como tarea en titulo,
    # familia ni que-pasara, la familia es la real y
    # el que-pasara es frase completa.
    for tarea, banco, pieza in (
            ("qué envíos no tienen cliente "
             "correspondiente en la otra tabla",
             "trabajo", "filas_sin_pareja"),
            ("crea las filas que debería haber para "
             "cada aula y cada día lectivo aunque no "
             "haya clase", "trabajo",
             "generar_esperadas"),
            ("convierte las siglas de cada "
             "departamento en su nombre entero usando "
             "la tabla de equivalencias",
             "trabajo", "mapear"),
            ("quédate solo con día, tienda y total, "
             "con nombres que se entiendan",
             "trabajo", "seleccionar_renombrar"),
            ("cuánta tela hay que comprar para los "
             "encargos pendientes contando la que "
             "queda en el taller", "r",
             "necesidades_fabricar_comprar"),
            ("resume muchas medidas que van juntas en "
             "unos pocos componentes principales",
             "r", "pca"),
            ("cómo ha ido variando la cuota de cada "
             "servicio con el paso de los años",
             "r", "historico_cambios"),
            ("segmenta los clientes por su manera de "
             "comprar durante el año", "r",
             "segmentar_por_comportamiento"),
            ("desviación típica de la nota por cada "
             "aula", "r", "agrupar_resumir"),
            ("sin dibujar gráficos, lleva las cifras "
             "al Dashboard", "r", "salida_dashboard"),
            ("lleva las cifras al Dashboard, sin "
             "dibujar gráficos", "r",
             "salida_dashboard"),
            ("una columna con la diferencia entre lo "
             "cobrado y lo facturado", "trabajo",
             "calculadora")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
        for d in destinos:
            assert d["familia"], tarea
            assert d["que_pasara"], tarea
            assert not d["que_pasara"][0].islower(), tarea
    # El que-pasara de Salida a
    # Dashboard se adapta y no nombra los graficos
    # negados, en ninguno de los dos ordenes.
    for tarea in (
            "sin dibujar gráficos, lleva las cifras "
            "al Dashboard",
            "lleva las cifras al Dashboard, sin "
            "dibujar gráficos"):
        for d in resolver_intencion(tarea):
            texto = " ".join(
                str(d.get(clave, "")) for clave in
                ("titulo", "familia", "que_pasara"))
            assert "gráfic" not in texto.lower(), tarea
            assert "dibuj" not in texto.lower(), tarea
    # La familia real se
    # ensena, no el oficio, sin nombrar la tarea
    # negada (recortar o redactar).
    for tarea, familia, negada in (
            ("sin recortar el texto, saca los códigos "
             "postales escritos dentro de las "
             "direcciones", "Texto y fechas",
             "recortar"),
            ("saca los códigos postales escritos "
             "dentro de las direcciones, sin recortar "
             "el texto", "Texto y fechas", "recortar"),
            ("sin redactar texto, gráfico de líneas "
             "con la evolución de socios por mes",
             "Gráficos y texto", "redactar"),
            ("gráfico de líneas con la evolución de "
             "socios por mes, sin redactar texto",
             "Gráficos y texto", "redactar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert destinos[0]["familia"] == familia, tarea
        for d in destinos:
            texto = " ".join(
                str(d.get(clave, "")) for clave in
                ("titulo", "familia", "que_pasara"))
            assert negada not in texto.lower(), tarea
    # Vecinos que no se mueven: la diferencia entre
    # grupos y entre lo esperado y lo real sigue en
    # el banco R, la desviacion sin grupo en resumir
    # una columna, unir tablas y la equivalencia con
    # margen en las suyas, quedarse solo con filas
    # en filtrar, el coste de fabricar en su pieza,
    # la relacion sin componentes en correlacion, el
    # grafico de evolucion en dibujar, segmentar por
    # tramos en segmentar por valor y la familia
    # «Prever» negada se tapa con el oficio.
    for tarea, banco, pieza in (
            ("qué diferencia hay entre los dos grupos "
             "de clientes", "r", "comparar_grupos"),
            ("columna con la diferencia entre lo "
             "esperado y lo real", "r",
             "comparar_cantidades"),
            ("desviación típica de la nota de toda la "
             "clase", "r", "descriptivos"),
            ("une los pedidos con los clientes de la "
             "otra tabla", "trabajo", "unir_tablas"),
            ("equivalencia entre los dos grupos dentro "
             "de un margen", "r", "variante_tost"),
            ("quédate solo con las filas confirmadas",
             "trabajo", "filtrar"),
            ("coste de fabricar cada mueble según sus "
             "materiales", "r",
             "coste_receta_producto"),
            ("relación entre precio y demanda", "r",
             "correlacion"),
            ("gráfico de líneas con la evolución de "
             "socios por mes", "r", "grafico"),
            ("segmenta los clientes por tramos de "
             "gasto", "r", "segmentar_por_valor"),
            ("columna nueva con el jornal menos los "
             "descuentos", "trabajo", "calculadora"),
            ("varianza del gasto por cada sede", "r",
             "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
    destino = resolver_intencion(
        "sin prever nada, enséñame el acumulado "
        "mes a mes")[0]
    assert destino["pieza_id"] ==\
        "acumulado_media_movil"
    assert destino["familia"] == "Calcular e informar"


def test_frases_3():
    # Frases que fallaban, por su estructura:
    # La estructura manda:
    # estructura: codigo a texto con equivalencias
    # y muestra al azar en Trabajo, el que-pasara
    # de Salida sin nombrar el grafico negado con
    # «sin hacer ningun», diferencia de dias en
    # cada fila en la calculadora y los cuatro
    # menores por su concepto general.
    for tarea, banco, pieza in (
            ("traduce cada código de estado a su "
             "texto completo según la tabla de "
             "equivalencias", "trabajo", "mapear"),
            ("coge al azar veinte expedientes para "
             "comprobarlos a mano", "trabajo",
             "tomar_muestra"),
            ("sin hacer ningún gráfico, manda las "
             "tablas al Dashboard", "r",
             "salida_dashboard"),
            ("manda las tablas al Dashboard, sin "
             "hacer ningún gráfico", "r",
             "salida_dashboard"),
            ("calcula en cada fila la diferencia de "
             "días restando la fecha de inicio de "
             "la de fin", "trabajo", "calculadora"),
            ("elimina las líneas que están "
             "completamente sin rellenar en la hoja "
             "de turnos", "trabajo",
             "quitar_filas_vacias"),
            ("cuando no haya localidad escrita, "
             "escribe «pendiente» en ese hueco",
             "trabajo", "rellenar_vacios"),
            ("quiero saber en conjunto si esta tabla "
             "está completa y es de fiar", "trabajo",
             "comprobar_calidad"),
            ("cómo ha cambiado el precio de cada "
             "servicio a lo largo de los años", "r",
             "historico_cambios")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
        for d in destinos:
            assert d["familia"], tarea
            assert d["que_pasara"], tarea
            assert not d["que_pasara"][0].islower(), tarea
    # El producto negado («sin
    # hacer ningun grafico») no se nombra como
    # incluido en titulo, familia ni que-pasara,
    # en ninguno de los dos ordenes, y la
    # enumeracion podada deja frase completa.
    for tarea in (
            "sin hacer ningún gráfico, manda las "
            "tablas al Dashboard",
            "manda las tablas al Dashboard, sin "
            "hacer ningún gráfico",
            "sin gráficos, manda las cifras al "
            "Dashboard",
            "sin hacer ninguna tabla, manda los "
            "gráficos al Dashboard"):
        for d in resolver_intencion(tarea):
            texto = " ".join(
                str(d.get(clave, "")) for clave in
                ("titulo", "familia", "que_pasara"))
            if "tabla" in tarea.split("sin")[-1]\
                    and "gráficos al" in tarea:
                assert "tablas" not in texto.lower(), tarea
            else:
                assert "gráfic" not in texto.lower(), tarea
                assert "dibuj" not in texto.lower(), tarea
    # Vecinos que no se mueven: TOST con margen,
    # traer por clave de otra tabla, muestra de
    # auditoria y potencia en el banco R, comparar
    # grupos, pareadas antes y despues literal,
    # dias entre fechas sin cada fila, columna
    # segun condicion con dos salidas, grafico de
    # evolucion, copia completa de la tabla y
    # huecos sin rellenar en detectar huecos.
    for tarea, banco, pieza in (
            ("comprueba si los dos turnos son "
             "equivalentes a efectos prácticos "
             "dentro de mi margen", "r",
             "variante_tost"),
            ("trae el nombre de cada provincia desde "
             "la otra tabla por su código",
             "trabajo", "buscar_en_otra"),
            ("calcula una muestra de auditoría de "
             "facturas con criterio estadístico",
             "r", "muestra_auditoria"),
            ("potencia estadística: cuántas personas "
             "hacen falta para detectar una "
             "diferencia de este tamaño", "r",
             "variante_potencia"),
            ("compara el gasto medio de dos grupos "
             "de clientes para ver si difieren de "
             "verdad", "r", "comparar_grupos"),
            ("prueba pareada con la tensión de cada "
             "paciente antes y después del "
             "tratamiento", "r", "variante_pareadas"),
            ("cuántos días hay entre la fecha de "
             "pedido y la de entrega", "r",
             "calcular_fechas"),
            ("añade una columna que ponga «urgente» "
             "si quedan menos de tres días y "
             "«normal» si no", "trabajo",
             "columna_segun_condicion"),
            ("gráfico de líneas con la evolución de "
             "socios por mes", "r", "grafico"),
            ("haz una copia completa de esta tabla "
             "para probar cambios sin tocar la "
             "original", "trabajo", "duplicar_tabla"),
            ("dime dónde faltan datos de ventas por "
             "tienda, sin rellenar los huecos", "r",
             "huecos_ausencia"),
            ("sin redactar ningún texto, dibuja un "
             "gráfico de barras de ventas por mes",
             "r", "grafico")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
    # La familia real de la negacion de texto se
    # sigue ensenando, no el oficio.
    destino = resolver_intencion(
        "sin redactar ningún texto, dibuja un "
        "gráfico de barras de ventas por mes")[0]
    assert destino["familia"] == "Gráficos y texto"
    # Observacion visual: el panel de pasos reserva
    # el pie para que la pastilla flotante no tape
    # el boton de la tarjeta derecha a 900px.


def test_frases_4():
    # Frases que fallaban, por su estructura:
    # La estructura manda:
    # estructura: categorias por niveles y ramas
    # con totales y meses sin datos de cada tienda
    # en el banco R, separar por tramos negando el
    # parecido en segmentar por valor y no en
    # clustering, y los siete menores por su
    # concepto general.
    for tarea, banco, pieza in (
            ("organiza las categorías de mayor a "
             "menor nivel con los totales de cada "
             "rama", "r", "organigrama_categorias"),
            ("en qué meses no hay datos de cada "
             "tienda, señala esos huecos", "r",
             "huecos_ausencia"),
            ("sin hacer grupos por parecido, separa "
             "los socios por tramos de cuota", "r",
             "segmentar_por_valor"),
            ("separa los socios por tramos de cuota, "
             "sin hacer grupos por parecido", "r",
             "segmentar_por_valor"),
            ("comprueba que toda edad esté entre "
             "cero y ciento diez y ningún alta sea "
             "futura", "trabajo", "comprobar_datos"),
            ("duplica cada taller tantas veces como "
             "monitores tenga asignados", "trabajo",
             "repetir_por_cada"),
            ("cómo ha ido cambiando la cuota de "
             "cada socio con los años", "r",
             "historico_cambios"),
            ("mide la correlación entre temperatura "
             "y consumo eléctrico", "r",
             "correlacion"),
            ("red de productos que suelen aparecer "
             "juntos en la misma cesta", "r",
             "red_relaciones"),
            ("segmenta los socios según cómo se "
             "comportan durante el año", "r",
             "segmentar_por_comportamiento"),
            ("sin recortar los textos, extrae los "
             "correos escritos en las notas", "r",
             "extraer_patrones")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
        for d in destinos:
            assert d["familia"], tarea
            assert d["que_pasara"], tarea
            assert not d["que_pasara"][0].islower(), tarea
    # Graves D7/D8: lo negado (grupos por parecido,
    # clustering) no se propone ni se nombra como
    # incluido en titulo, familia ni que-pasara, en
    # ninguno de los dos ordenes.
    for tarea in (
            "sin hacer grupos por parecido, separa "
            "los socios por tramos de cuota",
            "separa los socios por tramos de cuota, "
            "sin hacer grupos por parecido"):
        destinos = resolver_intencion(tarea)
        assert [d["pieza_id"] for d in destinos] == [
            "segmentar_por_valor"], tarea
        for d in destinos:
            texto = " ".join(
                str(d.get(clave, "")) for clave in
                ("titulo", "familia", "que_pasara"))
            assert "parecid" not in texto.lower(), tarea
            assert "clustering" not in texto.lower(), tarea
    # Vecinos que no se mueven: total clasico por
    # categoria y ordenar de mayor a menor en
    # Trabajo, rellenar huecos y quitar filas
    # incompletas, agrupar parecidos en
    # clustering, separar una columna por comas,
    # calidad en conjunto, diferencia
    # significativa, quitar duplicados,
    # frecuencias, grafico de evolucion, consumo
    # entre lecturas, correlacion intraclase,
    # relacion entre dos columnas, cesta en una
    # celda en Agrupar, tramos de gasto en
    # segmentar por valor, extraer negado pegado
    # al negador y sacar el mes de la fecha.
    for tarea, banco, pieza in (
            ("suma el total de ventas por cada "
             "categoría", "trabajo",
             "agrupar_resumir"),
            ("ordena las categorías de mayor a "
             "menor por ventas", "trabajo",
             "ordenar"),
            ("rellena los huecos de ventas de cada "
             "tienda con cero", "trabajo",
             "rellenar_vacios"),
            ("descarta las solicitudes donde falta "
             "el número de teléfono", "trabajo",
             "quitar_filas_con_celdas_vacias"),
            ("agrupa los clientes parecidos en "
             "segmentos", "r", "clustering"),
            ("separa la columna de nombres por "
             "comas", "trabajo", "dividir_columna"),
            ("quiero saber en conjunto si esta "
             "tabla está completa y es de fiar",
             "trabajo", "comprobar_calidad"),
            ("comprueba si la diferencia entre los "
             "dos grupos es significativa", "r",
             "comparar_grupos"),
            ("quita los clientes duplicados y deja "
             "uno solo", "trabajo",
             "quitar_duplicados"),
            ("frecuencia de cada talla con su "
             "porcentaje sobre el total", "r",
             "frecuencias"),
            ("gráfico de líneas con la evolución "
             "de socios por mes", "r", "grafico"),
            ("calcula el consumo entre dos "
             "lecturas del contador", "r",
             "consumo_entre_lecturas"),
            ("correlación intraclase ICC entre dos "
             "jueces que puntúan lo mismo", "r",
             "variante_icc"),
            ("si sube el precio bajan las ventas, "
             "mide esa relación entre las dos "
             "columnas", "r", "correlacion"),
            ("texto junto por grupo: los artículos "
             "de cada cesta en una sola celda "
             "separados por comas", "trabajo",
             "agrupar_resumir"),
            ("segmenta los clientes por tramos de "
             "gasto", "r", "segmentar_por_valor"),
            ("sin extraer los correos, recorta los "
             "espacios de los textos", "trabajo",
             "recortar_espacios"),
            ("extrae el mes de cada fecha de alta "
             "en una columna nueva", "trabajo",
             "sacar_parte_fecha")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea


def test_frases_5():
    # Frases que fallaban, por su estructura:
    # La estructura manda:
    # estructura: quitar la columna con palabras
    # en medio, margen de error de una proporcion
    # y dispersion de cada grupo en el banco R, lo
    # negado sin proponerse y ordenar con
    # direccion en Trabajo, y los tres menores por
    # su concepto general.
    for tarea, banco, pieza in (
            ("quita del listado la columna de notas "
             "internas antes de compartirlo",
             "trabajo", "eliminar_columna"),
            ("dame el margen de error de la "
             "proporción de clientes que vuelven a "
             "comprar", "r",
             "variante_intervalo_proporcion"),
            ("el coeficiente de variación de las "
             "ventas mensuales de cada comercial",
             "r", "agrupar_resumir"),
            ("cuánto se dispersan los importes "
             "dentro de cada sede, con su "
             "desviación", "r", "agrupar_resumir"),
            ("extrae los correos electrónicos del "
             "texto de las notas sin reemplazar ni "
             "cambiar el texto original", "r",
             "extraer_patrones"),
            ("sin reemplazar ni cambiar el texto "
             "original, extrae los correos "
             "electrónicos del texto de las notas",
             "r", "extraer_patrones"),
            ("ordena las facturas por importe de "
             "mayor a menor sin filtrar ni quitar "
             "ninguna", "trabajo", "ordenar"),
            ("sin filtrar ni quitar ninguna, ordena "
             "las facturas por importe de mayor a "
             "menor", "trabajo", "ordenar"),
            ("si una misma factura aparece repetida "
             "tal cual varias veces, quédate con "
             "una sola copia", "trabajo",
             "quitar_duplicados"),
            ("cambia los valores de estas tres "
             "celdas concretas que te señalo por "
             "su clave, no toda la columna",
             "trabajo", "modificar_valor"),
            ("de cada cliente déjame solo su pedido "
             "más reciente, el de fecha más alta",
             "trabajo", "ultima_fila_grupo"),
            # Vecinos de guarda de cada regla.
            ("quita las filas a las que les falta "
             "el dato de la columna correo",
             "trabajo",
             "quitar_filas_con_celdas_vacias"),
            ("sin quitar la columna de notas, "
             "ordena por fecha", "trabajo",
             "ordenar"),
            ("qué proporción de clientes repite "
             "compra", "r", "frecuencias"),
            ("cuánto se dispersan los importes de "
             "toda la tabla, con su desviación",
             "r", "descriptivos"),
            ("la suma de ventas de cada comercial",
             "trabajo", "agrupar_resumir"),
            ("busca y reemplaza los guiones por "
             "espacios en los teléfonos", "trabajo",
             "buscar_reemplazar"),
            ("sin extraer nada, busca y reemplaza "
             "las comas por puntos", "trabajo",
             "buscar_reemplazar"),
            ("corrige esta celda concreta a mano, "
             "la del cliente 44", "trabajo",
             "modificar_unico_valor"),
            ("la fecha más alta de cada cliente",
             "trabajo", "agrupar_resumir"),
            ("quédate con los tres últimos dígitos "
             "de cada código de barras", "trabajo",
             "parte_texto")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
    # Lo negado no se propone en ninguna tarjeta.
    for tarea, negada in (
            ("extrae los correos electrónicos del "
             "texto de las notas sin reemplazar ni "
             "cambiar el texto original",
             "buscar_reemplazar"),
            ("sin reemplazar ni cambiar el texto "
             "original, extrae los correos "
             "electrónicos del texto de las notas",
             "buscar_reemplazar"),
            ("ordena las facturas por importe de "
             "mayor a menor sin filtrar ni quitar "
             "ninguna", "filtrar"),
            ("sin filtrar ni quitar ninguna, ordena "
             "las facturas por importe de mayor a "
             "menor", "filtrar")):
        assert negada not in {
            d["pieza_id"]
            for d in resolver_intencion(tarea)}, tarea


def test_frases_6():
    # Frases que fallaban, por su estructura:
    # La estructura manda:
    # estructura: calidad general con problemas
    # enumerados, unico valor concreto con su
    # condicion, ausencia con dias sin registros
    # y lo afirmado tras lo negado (resumen sin
    # agrupar, grafico tras el mapa negado,
    # regresion tras la probabilidad negada y
    # suma clasica tras la media por grupo
    # negada); los dos menores sin segunda
    # tarjeta de paso.
    for tarea, banco, pieza in (
            ("mirar la calidad general de la tabla "
             "huecos repetidos y valores raros "
             "antes de usarla",
             "trabajo", "comprobar_calidad"),
            ("cambiar un único valor concreto donde "
             "el cliente sea Talleres Sur poner "
             "Talleres Sur SL",
             "trabajo", "modificar_unico_valor"),
            ("huecos y patrones de ausencia días "
             "sin registros de cada empleado",
             "r", "huecos_ausencia"),
            ("sin agrupar por tienda el resumen de "
             "la columna de importes media y "
             "mediana", "r", "descriptivos"),
            ("no quiero un mapa un gráfico de "
             "barras por mes", "r", "grafico"),
            ("no quiero la probabilidad sí o no de "
             "la logística explica las ventas con "
             "regresión lineal", "r", "regresion"),
            ("sin calcular la media por grupo suma "
             "el total de ventas por provincia "
             "agrupando",
             "trabajo", "agrupar_resumir"),
            ("quitar las filas que traen errores "
             "de lectura",
             "trabajo", "quitar_filas_con_errores"),
            ("sacar el mes de la fecha de venta en "
             "una columna aparte",
             "trabajo", "sacar_parte_fecha"),
            # Variantes de la misma estructura.
            ("revisar la calidad de los datos "
             "huecos y duplicados antes de "
             "entregarlos",
             "trabajo", "comprobar_calidad"),
            ("corregir una única celda donde el "
             "pedido sea 44 poner pagado",
             "trabajo", "modificar_unico_valor"),
            ("patrones de ausencia huecos días sin "
             "fichar de cada turno",
             "r", "huecos_ausencia"),
            ("sin separar por sede el resumen de "
             "la columna de sueldos mediana",
             "r", "descriptivos"),
            ("nada de mapa un gráfico de líneas "
             "por mes", "r", "grafico"),
            ("no quiero un gráfico un mapa por "
             "provincia", "r", "comodin_mapa"),
            ("no busco la probabilidad explica las "
             "ventas con regresión lineal",
             "r", "regresion"),
            ("sin calcular la mediana por grupo "
             "cuenta los pedidos por provincia "
             "agrupando",
             "trabajo", "agrupar_resumir"),
            ("sin calcular la media qué porcentaje "
             "del total representa cada provincia",
             "r", "agrupar_resumir"),
            # Vecinos de guarda de cada regla.
            ("rellenar los huecos de provincia con "
             "el texto Sin dato",
             "trabajo", "rellenar_vacios"),
            ("borrar las filas repetidas exactas "
             "dejando solo una de cada",
             "trabajo", "quitar_duplicados"),
            ("resumen de la columna de importes "
             "con sus valores raros",
             "r", "descriptivos"),
            ("sustituir donde ponga pendiente por "
             "en curso en la columna de estado",
             "trabajo", "buscar_reemplazar"),
            ("modificar el valor de todos los "
             "precios sumándoles un cinco por "
             "ciento", "trabajo", "modificar_valor"),
            ("qué clientes salen en ventas y no "
             "aparecen en la lista de clientes",
             "trabajo", "filas_sin_pareja"),
            ("la media de ventas de cada tienda",
             "r", "agrupar_resumir"),
            ("sin hacer ningún gráfico dime "
             "cuántas veces aparece cada estado",
             "r", "frecuencias"),
            ("sin gráfico ni mapa dime cuántas "
             "veces aparece cada estado",
             "r", "frecuencias"),
            ("un mapa por provincia coloreado "
             "según las ventas de cada zona",
             "r", "comodin_mapa"),
            ("la probabilidad de que un cliente "
             "compre sí o no según sus visitas",
             "r", "variante_logistica"),
            ("regresión logística para la "
             "probabilidad de impago sí o no",
             "r", "variante_logistica"),
            ("suma el total de ventas por "
             "provincia agrupando",
             "trabajo", "agrupar_resumir"),
            ("qué porcentaje del total de ventas "
             "representa cada provincia",
             "r", "agrupar_resumir"),
            ("el consumo de electricidad entre "
             "lecturas del contador",
             "r", "consumo_entre_lecturas"),
            ("extraer los códigos postales que "
             "van dentro del texto de las "
             "direcciones", "r", "extraer_patrones"),
            ("enseñarme las filas que tienen "
             "errores de lectura para revisarlas",
             "trabajo", "ver_filas_con_errores"),
            ("sacar el año de la fecha de alta en "
             "una columna aparte",
             "trabajo", "sacar_parte_fecha"),
            ("no quiero un gráfico para enseñar, "
             "quiero uno de diagnóstico con "
             "residuos", "r", "grafico_investigacion"),
            ("no quiero un gráfico de diagnóstico, "
             "quiero barras para presentar a "
             "dirección", "r", "grafico")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
    # Los dos menores ya no enseñan segunda
    # tarjeta y lo negado no se propone.
    for tarea in (
            "quitar las filas que traen errores "
            "de lectura",
            "sacar el mes de la fecha de venta en "
            "una columna aparte"):
        assert len(resolver_intencion(tarea)) == 1,\
            tarea
    for tarea, negada in (
            ("no quiero un mapa un gráfico de "
             "barras por mes", "comodin_mapa"),
            ("no quiero un gráfico un mapa por "
             "provincia", "grafico"),
            ("no quiero la probabilidad sí o no "
             "de la logística explica las ventas "
             "con regresión lineal",
             "variante_logistica"),
            ("sin calcular la media por grupo "
             "suma el total de ventas por "
             "provincia agrupando",
             "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        if negada == "agrupar_resumir":
            assert ("r", negada) not in {
                (d["banco"], d["pieza_id"])
                for d in destinos}, tarea
        else:
            assert negada not in {
                d["pieza_id"] for d in destinos}, tarea
    assert resolver_intencion(
        "no quiero un mapa") == []


def test_tarjetas_leer_por_partes_y_veto():
    # Los 5 graves de la muestra de la manera A: la lectura
    # por partes (que, sobre que, condicion, negacion con
    # veto) aterriza en su pieza y lo negado no se propone
    # ni se nombra en ninguna tarjeta.
    for tarea, banco, pieza, negada in (
            ("Quita del listado la columna de notas internas "
             "antes de compartirlo",
             "trabajo", "eliminar_columna", None),
            ("Dame el margen de error de la proporción de "
             "clientes que vuelven a comprar",
             "r", "variante_intervalo_proporcion", None),
            ("El coeficiente de variación de las ventas "
             "mensuales de cada comercial",
             "r", "agrupar_resumir", None),
            ("Extrae los correos electrónicos del texto de "
             "las notas sin reemplazar ni cambiar el texto "
             "original", "r", "extraer_patrones",
             "buscar_reemplazar"),
            ("Ordena las facturas por importe de mayor a "
             "menor sin filtrar ni quitar ninguna",
             "trabajo", "ordenar", "filtrar")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"]) for d in destinos}, tarea
        assert 1 <= len(destinos) <= 8, tarea
        assert destinos[0]["destacada"] is True, tarea
        lectura = destinos[0]["lectura"]
        assert set(lectura) == {
            "que", "sobre_que", "condicion", "negacion",
            "medida", "banco_medida"}, tarea
        if negada:
            assert negada not in {
                d["pieza_id"] for d in destinos}, tarea
            assert lectura["negacion"], tarea
    # La medida decide el banco: total y contar por grupo
    # es Trabajo; media y porcentaje por grupo es banco R,
    # y la incompatible no se ensena como posible.
    destinos = resolver_intencion("cuenta los pedidos por cliente")
    assert ("trabajo", "agrupar_resumir") in {
        (d["banco"], d["pieza_id"]) for d in destinos}
    assert ("r", "agrupar_resumir") not in {
        (d["banco"], d["pieza_id"]) for d in destinos}
    destinos = resolver_intencion("media de ventas por canal")
    assert [(d["banco"], d["pieza_id"]) for d in destinos] == [
        ("r", "agrupar_resumir")]
    # Variantes de la misma estructura de huecos.
    for tarea, banco, pieza in (
            ("sin agrupar por parecido, parte los socios por "
             "tramos de cuota", "r", "segmentar_por_valor"),
            ("agrupa los socios parecidos entre sí, sin "
             "segmentar por tramos de gasto", "r", "clustering"),
            ("cuenta los pedidos de cada cliente sin filtrar "
             "ninguna fila", "trabajo", "agrupar_resumir"),
            ("en cada línea, resta el coste del precio",
             "trabajo", "calculadora"),
            ("cruza sexo y producto en una tabla y contrasta "
             "si están asociados", "r", "contingencia"),
            ("completa cada venta con la ciudad de la tienda "
             "que está en la tabla de tiendas",
             "trabajo", "unir_tablas")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"]) for d in destinos}, tarea
        assert len(destinos) <= 8, tarea


def test_frases_diez_graves_tarjetas():
    # Frases: las diez graves caen en su
    # pieza destacada por los huecos (accion afirmada,
    # objeto concreto, condicion y negacion que veta),
    # no por la frase suelta. Lo negado no se propone.
    for tarea, banco, pieza, negada in (
            ("En la fila de la factura F-207 cambia el "
             "importe a 340 euros, que estaba mal tecleado",
             "trabajo", "modificar_valor", None),
            ("Corrige el teléfono de la ficha de Lucía "
             "Ruiz poniendo el número nuevo que me ha dado",
             "trabajo", "modificar_unico_valor", None),
            ("Fuera las fichas de alumnos a los que les "
             "falte el correo, que sin correo no les mando "
             "el aviso", "trabajo",
             "quitar_filas_con_celdas_vacias", None),
            ("Revisa si la tabla que acaba de llegar trae "
             "las columnas y los tipos que espero antes de "
             "tocar nada", "trabajo", "comprobar_datos",
             None),
            ("Calcula el coeficiente de correlación "
             "intraclase entre las mediciones de dos "
             "evaluadores", "r", "variante_icc", None),
            ("Saca el porcentaje de ocupación de cada "
             "turno dividiendo plazas ocupadas entre "
             "plazas totales", "trabajo", "calculadora",
             None),
            ("Hazme una tabla con todos los días del año "
             "que viene, uno por fila", "trabajo",
             "crear_calendario", None),
            ("Suma treinta días a la fecha de emisión "
             "para sacar la fecha de vencimiento de cada "
             "factura", "r", "calcular_fechas", None),
            ("Total de kilos recogidos por cada ruta de "
             "reparto", "trabajo", "agrupar_resumir", None),
            ("Ordena toda la tabla por importe de mayor "
             "a menor, sin quedarte solo con los primeros",
             "trabajo", "ordenar", "ranking_top_n")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
        assert destinos[0]["destacada"] is True, tarea
        if negada:
            assert negada not in {
                d["pieza_id"] for d in destinos}, tarea
            assert destinos[0]["lectura"]["negacion"], tarea
    # La misma estructura de huecos con otras palabras:
    # la correcta va entre las tarjetas ensenadas.
    for tarea, banco, pieza in (
            ("En la fila del pedido P-118 cambia el "
             "precio a 25 euros, que venía mal",
             "trabajo", "modificar_valor"),
            ("Actualiza la dirección de la ficha de Luis "
             "poniendo la nueva que te ha pasado",
             "trabajo", "modificar_unico_valor"),
            ("Descarta las fichas de clientes a las que "
             "les falte el teléfono, que sin teléfono no "
             "les llamo", "trabajo",
             "quitar_filas_con_celdas_vacias"),
            ("Comprueba si el fichero que acaba de llegar "
             "trae los campos y tipos que espero",
             "trabajo", "comprobar_datos"),
            ("Calcula el ICC entre las mediciones "
             "repetidas de tres evaluadores",
             "r", "variante_icc"),
            ("Saca el porcentaje de aciertos de cada "
             "alumno dividiendo aciertos entre preguntas",
             "trabajo", "calculadora"),
            ("Genera una lista con todos los días del "
             "año próximo, uno por fila",
             "trabajo", "crear_calendario"),
            ("Añade quince días a la fecha de pedido "
             "para sacar la fecha de entrega de cada "
             "venta", "r", "calcular_fechas"),
            ("Suma de litros entregados por cada ruta "
             "de reparto", "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert (banco, pieza) in {
            (d["banco"], d["pieza_id"])
            for d in destinos}, tarea
    # Vecinas que no deben cambiar de destino.
    for tarea, banco, pieza in (
            ("quita las filas que están totalmente en "
             "blanco", "trabajo", "quitar_filas_vacias"),
            ("fuera las filas cuyos valores no encajan "
             "con lo que debería ser cada columna",
             "trabajo", "quitar_filas_con_errores"),
            ("Señala los pedidos donde la fecha de "
             "entrega sea anterior a la fecha de compra, "
             "porque eso es imposible",
             "trabajo", "comprobar_calidad"),
            ("Busca en la lista de tarifas el precio que "
             "le toca a cada servicio según su código y "
             "tráelo aquí", "trabajo", "buscar_en_otra"),
            ("dos métodos de medición concuerdan entre "
             "sí", "r", "variante_bland_altman"),
            ("Mide si a más horas de estudio, más nota: "
             "la relación entre esas dos columnas",
             "r", "correlacion"),
            ("Qué porcentaje de pedidos llega tarde en "
             "cada zona", "r", "agrupar_resumir"),
            ("Calcula los días que faltan hasta que "
             "caduca cada lote del almacén",
             "r", "vencimientos_caducidades"),
            ("marca si cada fecha es laborable según el "
             "calendario de festivos",
             "trabajo", "aplicar_calendario"),
            ("Prevé las reservas de los próximos seis "
             "meses a partir de la serie mensual que "
             "tengo", "r", "serie_temporal"),
            ("Distribuye la factura del ascensor entre "
             "los pisos en proporción a su coeficiente",
             "r", "repartir_total"),
            ("Haz el ranking de comerciales por ventas "
             "y quédate con los cinco primeros",
             "r", "ranking_top_n"),
            ("quiero corregir esta celda concreta que "
             "estoy viendo, no cambiarlo por clave "
             "estable", "trabajo",
             "modificar_unico_valor"),
            ("a la socia con número 77 actualízale la "
             "dirección por la nueva localizándola por "
             "su número", "trabajo", "modificar_valor"),
            ("el efecto del precio sobre las ventas "
             "cambia según sea cliente nuevo o de "
             "siempre", "r", "variante_moderacion")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea


def test_frases_tarjetas():
    # Frases: las dos graves de banco
    # equivocado y los tres menores caen en su pieza
    # destacada por los huecos: la tecnica o condicion
    # afirmada (ANCOVA teniendo en cuenta la experiencia
    # previa, modera la relacion, segun mis reglas, restar
    # dos fechas en cada fila, apartar y trabajar solo
    # con el resto) manda sobre la palabra suelta vecina.
    for tarea, banco, pieza in (
            ("Compara el rendimiento entre turnos teniendo "
             "en cuenta la experiencia previa, ANCOVA",
             "r", "variante_ancova"),
            ("En cada factura calcula los días de retraso "
             "restando la fecha de vencimiento de la de "
             "pago", "trabajo", "calculadora"),
            ("Comprueba que ningún importe sea negativo y "
             "que el correo tenga arroba, según mis reglas",
             "trabajo", "comprobar_calidad"),
            ("Mide si el canal modera la relación entre "
             "descuento y ventas", "r", "variante_moderacion"),
            ("Aparta los pedidos cancelados y trabaja solo "
             "con los entregados", "trabajo", "filtrar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
        assert destinos[0]["destacada"] is True, tarea
    # La misma estructura de huecos con otras palabras.
    for tarea, banco, pieza in (
            ("Compara las notas entre clases teniendo en "
             "cuenta el nivel previo de cada alumno, ANCOVA",
             "r", "variante_ancova"),
            ("En cada envío saca los días de demora "
             "restando la fecha prometida de la de entrega",
             "trabajo", "calculadora"),
            ("Revisa que ningún precio sea negativo según "
             "mis reglas de la tienda",
             "trabajo", "comprobar_calidad"),
            ("Mira si la temporada modera el efecto del "
             "descuento sobre las ventas",
             "r", "variante_moderacion"),
            ("Aparta las facturas anuladas y trabaja solo "
             "con las cobradas", "trabajo", "filtrar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
    # Vecinas que no deben cambiar de destino: sumar
    # dias a una fecha y los dias que pasan entre fechas
    # sin resta afirmada son del banco R, la estructura
    # que llega y el patron sin reglas son comprobar
    # datos, la relacion a secas es correlacion, la
    # moderacion descartada no veta la mediacion,
    # quedarse con las primeras es tomar muestra,
    # apartar a quien le falta un dato quita incompletas
    # y tener en cuenta la sede de cada uno es mixtos.
    for tarea, banco, pieza in (
            ("Suma treinta días a la fecha de emisión para "
             "sacar la fecha de vencimiento de cada factura",
             "r", "calcular_fechas"),
            ("Cuántos días pasan entre la fecha del pedido "
             "y la de entrega en cada fila",
             "r", "calcular_fechas"),
            ("Revisa si la tabla que acaba de llegar trae "
             "las columnas y los tipos que espero",
             "trabajo", "comprobar_datos"),
            ("revisa el patrón de cada referencia, sin "
             "reglas de calidad", "trabajo", "comprobar_datos"),
            ("Mide si a más horas de estudio, más nota: la "
             "relación entre esas dos columnas",
             "r", "correlacion"),
            ("descarta la moderacion y dime si el efecto se "
             "transmite a traves de la confianza",
             "r", "mediacion"),
            ("quédate únicamente con las diez primeras "
             "líneas de la lista tal como viene",
             "trabajo", "tomar_muestra"),
            ("aparta los clientes a los que les falte el "
             "correo aunque lo demás venga relleno",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Compara el rendimiento teniendo en cuenta que "
             "cada empleado está dentro de una sede",
             "r", "mixtos")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (destinos[0]["banco"],
                destinos[0]["pieza_id"]) == (banco, pieza),\
            tarea
