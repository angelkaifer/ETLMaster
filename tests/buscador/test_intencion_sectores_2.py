"""Sectores contados en llano, en su pieza: buscador de intención.

Cada frase en llano aterriza en su pieza y su banco; la
agrupación de negocio va a Trabajo y la calculadora vive en
Trabajo. Lo negado no se propone.
"""
from etlmaster.buscador import (
    resolver_intencion,
)


def test_frases_piscifactoria():
    # La piscifactoria
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las alimentaciones de estanques "
             "de la piscifactoría sin acuicultor "
             "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las "
             "alimentaciones de estanques una columna "
             "con el valor «campaña de la "
             "piscifactoría»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "alimentaciones de estanques de la "
             "piscifactoría el código de referencia "
             "que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "acuicultor de la piscifactoría",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_marroquineria():
    # La marroquineria
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los encargos de bolsos de la "
             "marroquinería sin artesano asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los encargos de "
             "bolsos una columna con el valor "
             "«colección de la marroquinería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "encargos de bolsos de la marroquinería "
             "el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "artesano de la marroquinería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_cristaleria():
    # La cristaleria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los pedidos de vidrio de la "
             "cristalería sin cristalero asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los pedidos de "
             "vidrio una columna con el valor "
             "«temporada de la cristalería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "pedidos de vidrio de la cristalería el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "cristalero de la cristalería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_tapiceria():
    # La tapiceria aterriza
    # Entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los encargos de tapizado de la "
             "tapicería sin tapicero asignado para "
             "pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los encargos de "
             "tapizado una columna con el valor "
             "«temporada de la tapicería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "encargos de tapizado de la tapicería el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "tapicero de la tapicería",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_distribuir_coste_fijo():
    # Distribuir el coste
    # fijo entre hornos segun volumen es repartir el
    # total; el «sin falta» no lo apaga.
    for tarea, banco, pieza in (
            ("Con calma, pero sin falta, quiero "
             "distribuir el coste fijo de la "
             "alfarería entre hornos según su volumen "
             "de hornadas",
             "r", "repartir_total"),
            ("Cuánto falta por cobrar de las "
             "hornadas",
             "r", "comparar_cantidades"),
            ("Coste de cada receta de la alfarería "
             "con sus ingredientes",
             "r", "coste_receta_producto"),
            ("Añadir una columna con el valor "
             "«temporada de la alfarería»",
             "trabajo", "columna_valor_fijo")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_fotografo_no_es_foto():
    # El fotografo y el
    # estudio fotografico no encienden el historico de
    # cambios; reconstruir el historial sigue ahi.
    for tarea, banco, pieza in (
            ("Contar cuántas facturas emitió cada "
             "fotógrafo del estudio fotográfico este "
             "trimestre",
             "trabajo", "agrupar_resumir"),
            ("Reconstruir el historial de cambios de "
             "fotógrafo de cada registro de las "
             "sesiones fotográficas",
             "r", "historico_cambios"),
            ("Hacer una copia exacta de la tabla de "
             "las sesiones fotográficas para simular "
             "cambios sin tocar la original",
             "trabajo", "duplicar_tabla"),
            ("Qué precio tuvo cada artículo en cada "
             "tramo de fechas según las fotos "
             "semanales de la tarifa",
             "r", "historico_cambios")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_surf():
    # La escuela de surf
    # Aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las clases de surf de la "
             "escuela de surf sin instructor asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las clases de "
             "surf una columna con el valor "
             "«temporada de la escuela de surf»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "clases de surf de la escuela de surf el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "instructor de la escuela de surf",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_escalada():
    # La escuela de escalada aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las sesiones de escalada de la "
             "escuela de escalada sin monitor asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de "
             "escalada una columna con el valor "
             "«temporada de la escuela de escalada»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "sesiones de escalada de la escuela de "
             "escalada el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "monitor de la escuela de escalada este "
             "trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_academia_musica():
    # La academia de musica aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las clases de música de la "
             "academia de música sin profesor asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las clases de "
             "música una columna con el valor «temporada "
             "de la academia de música»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "clases de música de la academia de música "
             "el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("¿Puedes encargarte de contar cuántas "
             "facturas emitió cada profesor de la "
             "academia de música este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_cocina():
    # La escuela de cocina aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las clases de cocina de la escuela "
             "de cocina sin cocinero asignado para pedir "
             "el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las clases de "
             "cocina una columna con el valor «temporada "
             "de la escuela de cocina»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "clases de cocina de la escuela de cocina "
             "el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Otra cosa que necesito es contar cuántas "
             "facturas emitió cada cocinero de la "
             "escuela de cocina este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_clinica_acupuntura():
    # La clinica de acupuntura aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las sesiones de acupuntura de la "
             "clínica de acupuntura sin acupuntor "
             "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de "
             "acupuntura una columna con el valor "
             "«temporada de la clínica de acupuntura»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "sesiones de acupuntura de la clínica de "
             "acupuntura el código de referencia que "
             "lleve",
             "r", "extraer_patrones"),
            ("Anótate esto, por favor: contar cuántas "
             "facturas emitió cada acupuntor de la "
             "clínica de acupuntura este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_buceo():
    # La escuela de buceo aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Otra cosa que necesito es apartar las "
             "inmersiones de la escuela de buceo sin "
             "guía de buceo asignado para pedir el dato "
             "que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las inmersiones una "
             "columna con el valor «temporada de la "
             "escuela de buceo»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "inmersiones de la escuela de buceo el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Cuando tengas ocasión, quiero contar "
             "cuántas facturas emitió cada guía de buceo "
             "de la escuela de buceo este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_peso_neto_calculadora():
    # El peso neto es bruto menos embalaje en la calculadora; el coste de receta sigue en su pieza.
    for tarea, banco, pieza in (
            ("Anótate esto, por favor: apartar los "
             "servicios de catering de la empresa de "
             "catering sin cocinero asignado para pedir "
             "el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los servicios de "
             "catering una columna con el valor "
             "«temporada de la empresa de catering»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los "
             "servicios de catering de la empresa de "
             "catering el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "cocinero de la empresa de catering este "
             "trimestre",
             "trabajo", "agrupar_resumir"),
            ("En cada caja de ingredientes, peso neto "
             "igual a bruto menos la tara",
             "trabajo", "calculadora"),
            ("Coste de cada receta de la empresa de "
             "catering con sus ingredientes",
             "r", "coste_receta_producto")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_estudio_tatuajes():
    # El estudio de tatuajes aterriza entero sin correccion.
    for tarea, banco, pieza in (
            ("Cuando tengas ocasión, quiero apartar las "
             "sesiones de tatuaje del estudio de "
             "tatuajes sin tatuador asignado para pedir "
             "el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de "
             "tatuaje una columna con el valor "
             "«temporada del estudio de tatuajes»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las "
             "sesiones de tatuaje del estudio de "
             "tatuajes el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "tatuador del estudio de tatuajes este "
             "trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_equitacion():
    # La escuela de equitacion aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las clases de equitación de la "
             "escuela de equitación sin monitor asignado "
             "para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Otra cosa que necesito es añadir en cada "
             "fila de las clases de equitación una "
             "columna con el valor «temporada de la "
             "escuela de equitación»",
             "trabajo", "columna_valor_fijo"),
            ("Otra cosa que necesito es sacar de cada "
             "descripción libre de las clases de "
             "equitación de la escuela de equitación el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "monitor de la escuela de equitación este "
             "trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_combinar_unica_tabla():
    # Combinar por el codigo en una unica tabla es unir dos tablas; traer un dato de otra sigue en su pieza.
    for tarea, banco, pieza in (
            ("Apartar las consultas de nutrición de la "
             "clínica de nutrición sin nutricionista "
             "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Anótate esto, por favor: añadir en cada "
             "fila de las consultas de nutrición una "
             "columna con el valor «temporada de la "
             "clínica de nutrición»",
             "trabajo", "columna_valor_fijo"),
            ("Anótate esto, por favor: sacar de cada "
             "descripción libre de las consultas de "
             "nutrición de la clínica de nutrición el "
             "código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "nutricionista de la clínica de nutrición "
             "este trimestre",
             "trabajo", "agrupar_resumir"),
            ("Fusionar los pedidos y los clientes por la "
             "clave de cliente en una sola tabla",
             "trabajo", "unir_tablas"),
            ("Traer el nombre de cada cliente buscándolo "
             "en otra tabla por su código",
             "trabajo", "buscar_en_otra")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_pareada_continua():
    # La pareada con una medida continua es la de antes y despues en los mismos; McNemar sigue con la proporcion.
    for tarea, banco, pieza in (
            ("Apartar los encargos de encuadernación del "
             "taller de encuadernación sin encuadernador "
             "asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Cuando tengas ocasión, quiero añadir en "
             "cada fila de los encargos de "
             "encuadernación una columna con el valor "
             "«temporada del taller de encuadernación»",
             "trabajo", "columna_valor_fijo"),
            ("Cuando tengas ocasión, quiero sacar de "
             "cada descripción libre de los encargos de "
             "encuadernación del taller de "
             "encuadernación el código de referencia que "
             "lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada "
             "encuadernador del taller de encuadernación "
             "este trimestre",
             "trabajo", "agrupar_resumir"),
            ("Prueba pareada del importe por pedido de "
             "los mismos clientes antes y después",
             "r", "variante_pareadas"),
            ("Comparar la proporción de clientes que "
             "compran sí o no antes y después con "
             "McNemar en los mismos clientes",
             "r", "variante_mcnemar")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_ajedrez():
    # La escuela de ajedrez aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las partidas de ajedrez de la escuela de ajedrez sin entrenador asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las partidas de ajedrez una columna con el valor «temporada de la escuela de ajedrez»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las partidas de ajedrez de la escuela de ajedrez el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada entrenador de la escuela de ajedrez este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_escuela_teatro():
    # La escuela de teatro aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los ensayos de teatro de la escuela de teatro sin director asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los ensayos de teatro una columna con el valor «temporada de la escuela de teatro»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los ensayos de teatro de la escuela de teatro el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada director de la escuela de teatro este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_peluqueria_canina():
    # La peluqueria canina aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los servicios de peluquería canina de la peluquería canina sin peluquero asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los servicios de peluquería canina una columna con el valor «temporada de la peluquería canina»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los servicios de peluquería canina de la peluquería canina el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada peluquero de la peluquería canina este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_taller_ceramica():
    # El taller de ceramica aterriza entero sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las piezas de cerámica del taller de cerámica sin ceramista asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las piezas de cerámica una columna con el valor «temporada del taller de cerámica»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las piezas de cerámica del taller de cerámica el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada ceramista del taller de cerámica este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_academia_oposiciones():
    # La academia de oposiciones aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las clases de preparación de la academia de oposiciones sin preparador asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las clases de preparación una columna con el valor «temporada de la academia de oposiciones»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las clases de preparación de la academia de oposiciones el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada preparador de la academia de oposiciones este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_empresa_mensajeria():
    # La empresa de mensajeria aterriza entera sin correccion.
    for tarea, banco, pieza in (
            ("Apartar los envíos de mensajería de la empresa de mensajería sin repartidor asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de los envíos de mensajería una columna con el valor «temporada de la empresa de mensajería»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de los envíos de mensajería de la empresa de mensajería el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada repartidor de la empresa de mensajería este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_estudio_grabacion():
    # El estudio de grabacion aterriza entero sin correccion.
    for tarea, banco, pieza in (
            ("Apartar las sesiones de grabación del estudio de grabación sin técnico de sonido asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las sesiones de grabación una columna con el valor «temporada del estudio de grabación»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las sesiones de grabación del estudio de grabación el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada técnico de sonido del estudio de grabación este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea

def test_frases_centro_pilates():
    # El centro de pilates aterriza entero sin correccion y cierra la serie.
    for tarea, banco, pieza in (
            ("Apartar las clases de pilates del centro de pilates sin instructor asignado para pedir el dato que falta",
             "trabajo", "quitar_filas_con_celdas_vacias"),
            ("Añadir en cada fila de las clases de pilates una columna con el valor «temporada del centro de pilates»",
             "trabajo", "columna_valor_fijo"),
            ("Sacar de cada descripción libre de las clases de pilates del centro de pilates el código de referencia que lleve",
             "r", "extraer_patrones"),
            ("Contar cuántas facturas emitió cada instructor del centro de pilates este trimestre",
             "trabajo", "agrupar_resumir")):
        destinos = resolver_intencion(tarea)
        assert destinos, tarea
        assert (banco, pieza) in [
            (d["banco"], d["pieza_id"]) for d in destinos],\
            tarea
        assert len(destinos) <= 3, tarea
