"""Plantillas por tipo de negocio, primera mitad del catálogo."""


from .plantillas_base import (
    _ejemplo,
    _fuente,
    _paso,
    _plantilla,
)

_PLANTILLAS_SECTORIALES_1 = (
    _plantilla(
        id="conciliar-banco-facturas",
        entornos=["autonomo", "gestoria"],
        nombre="Conciliar banco con facturas",
        sector="Autónomo y gestoría",
        tipos_negocio=["autónomo", "gestoría", "pyme", "asesoría"],
        ritmo="mensual",
        para_quien="Para quien cierra el mes cruzando el banco a mano.",
        necesitas="Extracto del banco + tus facturas emitidas y recibidas.",
        obtienes="Cobros y pagos conciliados y descuadres por revisar.",
        descripcion=(
            "Cruza tus facturas con los movimientos del banco por importe, "
            "con el signo según el tipo de factura. Espera en facturas: "
            "numero, cliente, tipo (emitida/recibida), fecha, total; en "
            "banco: fecha, concepto, importe."
        ),
        que_no_hace="No reclama ni paga nada: solo señala qué cuadra y qué no.",
        palabras_clave=["banco", "conciliar", "cobros", "pagos", "descuadre", "cierre"],
        fuentes=[
            _fuente(
                "facturas",
                "facturas.csv",
                "Suelta aquí tus facturas — CSV o Excel con numero, cliente, "
                "tipo, fecha y total. Aún sin cargar",
                [
                    ("numero", "texto"),
                    ("cliente", "texto"),
                    ("tipo", "texto"),
                    ("fecha", "fecha"),
                    ("total", "numero"),
                ],
            ),
            _fuente(
                "banco",
                "extracto-banco.csv",
                "Suelta aquí tu extracto del banco — CSV o Excel con fecha, "
                "concepto e importe. Aún sin cargar",
                [("fecha", "fecha"), ("concepto", "texto"), ("importe", "numero")],
            ),
        ],
        pasos=[
            _paso(
                "conciliar",
                "unir_tablas",
                "Conciliar facturas con el banco",
                {
                    "conciliar": True,
                    "columna_importe_principal": "total",
                    "columna_importe_secundaria": "importe",
                    "etiqueta_principal": "solo facturas",
                    "etiqueta_secundaria": "solo banco",
                    "etiqueta_ambas": "conciliada",
                    "signo_importes": "segun_valor",
                    "columna_signo_principal": "tipo",
                    "valor_signo_cambiado": "emitida",
                    "reparto": True,
                },
                ["facturas", "banco"],
            )
        ],
        salida={"nombre": "Conciliación banco y facturas", "entrada": "conciliar"},
        informe={
            "nombre": "Resultado de la conciliación",
            "agrupar": ["está en"],
            "medida": "contar",
            "campo_medida": None,
        },
    ),
    _plantilla(
        id="resumen-trimestral-autonomo",
        entornos=["autonomo", "gestoria"],
        nombre="Resumen trimestral del autónomo",
        sector="Autónomo y gestoría",
        tipos_negocio=["autónomo", "gestoría", "asesoría"],
        ritmo="trimestral",
        para_quien="Para preparar el trimestre sin sumar facturas a mano.",
        necesitas="Tus facturas emitidas y recibidas del trimestre.",
        obtienes="Base, IVA y total por trimestre y tipo de factura.",
        descripcion=(
            "Agrupa base, IVA y total por trimestre y tipo. Espera columnas: "
            "numero, tipo (emitida/recibida), fecha, base, iva, total."
        ),
        que_no_hace="No presenta impuestos ni calcula el modelo oficial: prepara las cifras.",
        palabras_clave=[
            "trimestre",
            "iva",
            "autonomo",
            "impuestos",
            "modelo",
            "asesoria",
            "fiscal",
            "gestoria",
            "nominas",
            "clientes",
        ],
        fuentes=[
            _fuente(
                "facturas",
                "facturas.csv",
                "Suelta aquí tus facturas — CSV o Excel con numero, tipo, "
                "fecha, base, iva y total. Aún sin cargar",
                [
                    ("numero", "texto"),
                    ("tipo", "texto"),
                    ("fecha", "fecha"),
                    ("base", "numero"),
                    ("iva", "numero"),
                    ("total", "numero"),
                ],
            )
        ],
        pasos=[
            _paso(
                "trimestre",
                "sacar_parte_fecha",
                "Sacar el trimestre",
                {"columna": "fecha", "parte": "trimestre_anno", "nueva_columna": "trimestre"},
                ["facturas"],
            ),
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumir por trimestre y tipo",
                {
                    "agrupar": ["trimestre", "tipo"],
                    "medidas": [
                        {"campo": "base", "medida": "sumar", "nombre": "base_total"},
                        {"campo": "iva", "medida": "sumar", "nombre": "iva_total"},
                        {"campo": "total", "medida": "sumar", "nombre": "total"},
                    ],
                },
                ["trimestre"],
            ),
        ],
        salida={"nombre": "Resumen trimestral", "entrada": "resumen"},
        informe={
            "nombre": "Total por tipo de factura",
            "agrupar": ["tipo"],
            "medida": "sumar",
            "campo_medida": "total",
        },
    ),
    _plantilla(
        id="ventas-stock-tienda",
        entornos=["tienda"],
        nombre="Ventas y stock de tienda",
        sector="Comercio",
        tipos_negocio=["tienda", "comercio", "retail"],
        ritmo="semanal",
        para_quien="Para ver qué se vende y qué está a punto de acabarse.",
        necesitas="Ventas por producto + tu inventario actual.",
        obtienes="Unidades e importe vendidos, stock y aviso de reposición.",
        descripcion=(
            "Resume ventas por producto y las cruza con el inventario. "
            "Espera en ventas: producto, unidades, importe; en inventario: "
            "producto, stock, stock_minimo, precio."
        ),
        que_no_hace="No hace pedidos al proveedor: señala qué conviene reponer.",
        palabras_clave=["tienda", "ventas", "stock", "inventario", "reposicion"],
        fuentes=[
            _fuente(
                "ventas",
                "ventas.csv",
                "Suelta aquí tus ventas — CSV o Excel con producto, "
                "unidades e importe. Aún sin cargar",
                [("producto", "texto"), ("unidades", "entero"), ("importe", "numero")],
            ),
            _fuente(
                "inventario",
                "inventario.csv",
                "Suelta aquí tu inventario — CSV o Excel con producto, "
                "stock, stock_minimo y precio. Aún sin cargar",
                [
                    ("producto", "texto"),
                    ("stock", "entero"),
                    ("stock_minimo", "entero"),
                    ("precio", "numero"),
                ],
            ),
        ],
        pasos=[
            _paso(
                "por_producto",
                "agrupar_resumir",
                "Ventas por producto",
                {
                    "agrupar": ["producto"],
                    "medidas": [
                        {"campo": "unidades", "medida": "sumar", "nombre": "unidades_vendidas"},
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_vendido"},
                    ],
                },
                ["ventas"],
            ),
            _paso(
                "con_stock",
                "buscar_en_otra",
                "Traer el stock de cada producto",
                {
                    "clave_principal": "producto",
                    "clave_secundaria": "producto",
                    "columnas_a_traer": ["stock", "stock_minimo", "precio"],
                },
                ["por_producto", "inventario"],
            ),
            _paso(
                "situacion",
                "columna_segun_condicion",
                "Marcar qué hay que reponer",
                {
                    "nueva_columna": "situación",
                    "reglas": [
                        {
                            "columna": "stock",
                            "operador": "igual",
                            "valor": "0",
                            "resultado": "sin stock",
                        },
                        {
                            "columna": "stock",
                            "operador": "menor",
                            "comparar_con": "columna",
                            "columna_comparar": "stock_minimo",
                            "resultado": "por debajo del mínimo",
                        },
                    ],
                    "valor_defecto": "correcto",
                },
                ["con_stock"],
            ),
        ],
        salida={"nombre": "Ventas y stock por producto", "entrada": "situacion"},
        informe={
            "nombre": "Productos por situación de stock",
            "agrupar": ["situación"],
            "medida": "contar",
            "campo_medida": None,
        },
    ),
    _plantilla(
        id="pedidos-tienda-online",
        entornos=["ecommerce"],
        nombre="Pedidos de tienda online",
        sector="Comercio",
        tipos_negocio=["tienda online", "ecommerce", "comercio"],
        ritmo="mensual",
        para_quien="Para ver ventas por mes y canal sin pelear con la exportación.",
        necesitas="La exportación de pedidos de tu tienda online.",
        obtienes="Pedidos e importe por mes y canal.",
        descripcion=(
            "Resume pedidos e importe por mes y canal. Espera columnas: "
            "id_pedido, fecha, canal, cliente, importe, estado."
        ),
        que_no_hace="No se conecta a tu tienda: trabaja con el archivo que exportes.",
        palabras_clave=["pedidos", "online", "ecommerce", "canal", "ventas"],
        fuentes=[
            _fuente(
                "pedidos",
                "pedidos.csv",
                "Suelta aquí tus pedidos — CSV o Excel con id_pedido, fecha, "
                "canal, cliente, importe y estado. Aún sin cargar",
                [
                    ("id_pedido", "texto"),
                    ("fecha", "fecha"),
                    ("canal", "texto"),
                    ("cliente", "texto"),
                    ("importe", "numero"),
                    ("estado", "texto"),
                ],
            )
        ],
        pasos=[
            _paso("limpiar", "quitar_filas_vacias", "Quitar filas vacías", {}, ["pedidos"]),
            _paso(
                "mes",
                "sacar_parte_fecha",
                "Sacar el mes",
                {"columna": "fecha", "parte": "mes_anno", "nueva_columna": "mes"},
                ["limpiar"],
            ),
            _paso(
                "resumen",
                "agrupar_resumir",
                "Pedidos por mes y canal",
                {
                    "agrupar": ["mes", "canal"],
                    "medidas": [
                        {"campo": None, "medida": "contar", "nombre": "pedidos"},
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_total"},
                    ],
                },
                ["mes"],
            ),
        ],
        salida={"nombre": "Pedidos por mes y canal", "entrada": "resumen"},
        informe={
            "nombre": "Importe por canal",
            "agrupar": ["canal"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
    ),
    _plantilla(
        id="informe-mensual-agencia",
        entornos=["agencia"],
        nombre="Informe mensual de agencia",
        sector="Agencia y marketing",
        tipos_negocio=["agencia", "marketing", "publicidad"],
        ritmo="mensual",
        para_quien="Para cerrar el mes de cada cliente con coste por conversión y retorno.",
        necesitas="Resultados de campañas por cliente y canal.",
        obtienes="Inversión, conversiones, ingresos, coste por conversión y retorno.",
        descripcion=(
            "Calcula coste por conversión y retorno por cliente y canal. "
            "Espera columnas: cliente, mes, canal, inversion, conversiones, ingresos."
        ),
        que_no_hace="No descarga datos de las plataformas: usa tu exportación.",
        palabras_clave=["agencia", "campanas", "marketing", "cpa", "roas", "clientes"],
        fuentes=[
            _fuente(
                "campanas",
                "campanas.csv",
                "Suelta aquí tus campañas — CSV o Excel con cliente, mes, "
                "canal, inversion, conversiones e ingresos. Aún sin cargar",
                [
                    ("cliente", "texto"),
                    ("mes", "texto"),
                    ("canal", "texto"),
                    ("inversion", "numero"),
                    ("conversiones", "entero"),
                    ("ingresos", "numero"),
                ],
            )
        ],
        pasos=[
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumir por cliente, mes y canal",
                {
                    "agrupar": ["cliente", "mes", "canal"],
                    "medidas": [
                        {"campo": "inversion", "medida": "sumar", "nombre": "inversion_total"},
                        {
                            "campo": "conversiones",
                            "medida": "sumar",
                            "nombre": "conversiones_total",
                        },
                        {"campo": "ingresos", "medida": "sumar", "nombre": "ingresos_total"},
                    ],
                },
                ["campanas"],
            ),
            _paso(
                "cpa",
                "calculadora",
                "Coste por conversión",
                {
                    "nombre_nueva": "coste_por_conversion",
                    "expresion": "[inversion_total] / [conversiones_total]",
                },
                ["resumen"],
            ),
            _paso(
                "retorno",
                "calculadora",
                "Retorno de la inversión",
                {
                    "nombre_nueva": "retorno",
                    "expresion": "[ingresos_total] / [inversion_total]",
                },
                ["cpa"],
            ),
        ],
        salida={"nombre": "Informe mensual por cliente", "entrada": "retorno"},
        informe={
            "nombre": "Inversión por cliente",
            "agrupar": ["cliente"],
            "medida": "sumar",
            "campo_medida": "inversion_total",
        },
    ),
    _plantilla(
        id="food-cost-restaurante",
        entornos=["restaurante"],
        nombre="Food cost de restaurante",
        sector="Hostelería",
        tipos_negocio=["restaurante", "bar", "hostelería", "cocina"],
        ritmo="mensual",
        para_quien="Para saber qué plato gana dinero y cuál se lo come.",
        necesitas="Ventas por plato + coste de cada plato.",
        obtienes="Ingreso, coste y porcentaje de coste por plato.",
        descripcion=(
            "Cruza ventas con el coste unitario de cada plato. Espera en "
            "ventas: plato, unidades, precio; en costes: plato, coste_unitario."
        ),
        que_no_hace="No calcula escandallos ni precios: usa el coste que ya tienes.",
        palabras_clave=["restaurante", "food cost", "platos", "cocina", "margen"],
        fuentes=[
            _fuente(
                "ventas",
                "ventas-platos.csv",
                "Suelta aquí tus ventas por plato — CSV o Excel con plato, "
                "unidades y precio. Aún sin cargar",
                [("plato", "texto"), ("unidades", "entero"), ("precio", "numero")],
            ),
            _fuente(
                "costes",
                "costes-platos.csv",
                "Suelta aquí el coste de cada plato — CSV o Excel con plato "
                "y coste_unitario. Aún sin cargar",
                [("plato", "texto"), ("coste_unitario", "numero")],
            ),
        ],
        pasos=[
            _paso(
                "ingreso_linea",
                "calculadora",
                "Ingreso de cada venta",
                {"nombre_nueva": "ingreso_linea", "expresion": "[unidades] * [precio]"},
                ["ventas"],
            ),
            _paso(
                "por_plato",
                "agrupar_resumir",
                "Ventas por plato",
                {
                    "agrupar": ["plato"],
                    "medidas": [
                        {"campo": "unidades", "medida": "sumar", "nombre": "unidades_vendidas"},
                        {"campo": "ingreso_linea", "medida": "sumar", "nombre": "ingreso"},
                    ],
                },
                ["ingreso_linea"],
            ),
            _paso(
                "con_coste",
                "buscar_en_otra",
                "Traer el coste de cada plato",
                {
                    "clave_principal": "plato",
                    "clave_secundaria": "plato",
                    "columnas_a_traer": ["coste_unitario"],
                },
                ["por_plato", "costes"],
            ),
            _paso(
                "coste",
                "calculadora",
                "Coste por plato",
                {
                    "nombre_nueva": "coste_total",
                    "expresion": "[unidades_vendidas] * [coste_unitario]",
                },
                ["con_coste"],
            ),
            _paso(
                "porcentaje",
                "calculadora",
                "Porcentaje de coste sobre ingreso",
                {
                    "nombre_nueva": "food_cost_porcentaje",
                    "expresion": "[coste_total] / [ingreso] * 100",
                },
                ["coste"],
            ),
        ],
        salida={"nombre": "Food cost por plato", "entrada": "porcentaje"},
        informe={
            "nombre": "Coste total por plato",
            "agrupar": ["plato"],
            "medida": "sumar",
            "campo_medida": "coste_total",
        },
    ),
    _plantilla(
        id="control-economico-obra",
        entornos=["constructora"],
        nombre="Control económico de obra",
        sector="Construcción",
        tipos_negocio=["constructora", "obra", "reformas"],
        ritmo="mensual",
        para_quien="Para ver por capítulo cuánto queda de presupuesto.",
        necesitas="Partidas con presupuesto y certificado hasta hoy.",
        obtienes="Presupuesto, certificado, pendiente y porcentaje ejecutado por capítulo.",
        descripcion=(
            "Resume por capítulo y calcula lo pendiente. Espera columnas: "
            "capitulo, partida, presupuesto, certificado."
        ),
        que_no_hace="No certifica ni factura: prepara el control para revisarlo.",
        palabras_clave=[
            "obra",
            "construccion",
            "constructora",
            "capitulos",
            "certificacion",
            "certificaciones",
            "mediciones",
            "subcontratas",
            "subcontratistas",
            "gremios",
            "jefe de obra",
            "encargado",
            "partidas",
            "presupuesto",
            "desviacion",
            "acopios",
            "materiales",
            "reformas",
            "edificacion",
            "promocion",
            "viviendas",
            "cuanto queda por certificar",
        ],
        tarea_llano="Soy una constructora y quiero ver cuánto queda por "
        "certificar en cada obra y capítulo.",
        ejemplo_guiado=_ejemplo(
            "Partidas ficticias: capítulo «Cimentación», "
            "presupuesto 10.000 € y certificado 6.000 €.",
            "Cimentación: pendiente 4.000 €, ejecutado el 60 %. Sin "
            "tus datos: solo para ver el recorrido.",
        ),
        fuentes=[
            _fuente(
                "partidas",
                "partidas-obra.csv",
                "Suelta aquí tus partidas — CSV o Excel con capitulo, "
                "partida, presupuesto y certificado. Aún sin cargar",
                [
                    ("capitulo", "texto"),
                    ("partida", "texto"),
                    ("presupuesto", "numero"),
                    ("certificado", "numero"),
                ],
            )
        ],
        pasos=[
            _paso(
                "por_capitulo",
                "agrupar_resumir",
                "Resumir por capítulo",
                {
                    "agrupar": ["capitulo"],
                    "medidas": [
                        {"campo": "presupuesto", "medida": "sumar", "nombre": "presupuesto_total"},
                        {"campo": "certificado", "medida": "sumar", "nombre": "certificado_total"},
                    ],
                },
                ["partidas"],
            ),
            _paso(
                "pendiente",
                "calculadora",
                "Pendiente por capítulo",
                {
                    "nombre_nueva": "pendiente",
                    "expresion": "[presupuesto_total] - [certificado_total]",
                },
                ["por_capitulo"],
            ),
            _paso(
                "ejecutado",
                "calculadora",
                "Porcentaje ejecutado",
                {
                    "nombre_nueva": "porcentaje_ejecutado",
                    "expresion": "[certificado_total] / [presupuesto_total] * 100",
                },
                ["pendiente"],
            ),
        ],
        salida={"nombre": "Control económico por capítulo", "entrada": "ejecutado"},
        informe={
            "nombre": "Presupuesto por capítulo",
            "agrupar": ["capitulo"],
            "medida": "sumar",
            "campo_medida": "presupuesto_total",
        },
    ),
    _plantilla(
        id="cobros-impagos",
        entornos=["clinica", "academia"],
        nombre="Cobros e impagos",
        sector="Academia y clínica",
        tipos_negocio=["academia", "clínica", "escuela", "consulta"],
        ritmo="semanal",
        para_quien="Para tener la lista de cuotas pendientes ordenada por urgencia.",
        necesitas="Cuotas con cliente, importe, vencimiento y estado.",
        obtienes="Impagos ordenados: vencidos primero, con días de retraso.",
        descripcion=(
            "Se queda con lo no pagado y lo ordena por vencimiento. Espera "
            "columnas: cliente, concepto, cuota, vencimiento, estado "
            "(en estado, «pagada» para las cobradas)."
        ),
        que_no_hace="No reclama ni envía avisos: prepara la lista para que la revises.",
        palabras_clave=["impagos", "cobros", "cuotas", "academia", "clinica", "vencidas"],
        fuentes=[
            _fuente(
                "cuotas",
                "cuotas.csv",
                "Suelta aquí tus cuotas — CSV o Excel con cliente, concepto, "
                "cuota, vencimiento y estado. Aún sin cargar",
                [
                    ("cliente", "texto"),
                    ("concepto", "texto"),
                    ("cuota", "numero"),
                    ("vencimiento", "fecha"),
                    ("estado", "texto"),
                ],
            )
        ],
        pasos=[
            _paso(
                "pendientes",
                "filtrar",
                "Quedarse con lo no pagado",
                {"columna": "estado", "operador": "distinto", "valor": "pagada"},
                ["cuotas"],
            ),
            _paso(
                "urgencia",
                "vencimientos_caducidades",
                "Ordenar por urgencia de vencimiento",
                {"columna": "vencimiento"},
                ["pendientes"],
            ),
        ],
        salida={"nombre": "Cobros pendientes por urgencia", "entrada": "urgencia"},
        informe={
            "nombre": "Importe pendiente por estado",
            "agrupar": ["estado del vencimiento"],
            "medida": "sumar",
            "campo_medida": "cuota",
        },
    ),
    _plantilla(
        id="consolidar-sedes-analista",
        entornos=["analista"],
        nombre="Consolidar ventas de varias sedes",
        sector="Empresa y análisis",
        tipos_negocio=[
            "analista de datos",
            "macroempresa",
            "empresa",
            "analista",
            "integrador de datos",
            "consultora de datos",
        ],
        ritmo="mensual",
        para_quien="Para consolidar exportaciones de varias sedes en un resumen mensual.",
        necesitas="Pedidos con sede, fecha e importe.",
        obtienes="Pedidos e importe por sede y mes.",
        descripcion=(
            "Resume pedidos e importe por sede y mes. Espera columnas: sede, fecha, importe."
        ),
        que_no_hace="No se conecta a tus sistemas: trabaja con las exportaciones que sueltes.",
        palabras_clave=[
            "sedes",
            "consolidar",
            "analista",
            "macroempresa",
            "mensual",
            "integrador",
            "integracion",
            "migracion",
            "sistemas",
            "erp",
        ],
        fuentes=[
            _fuente(
                "pedidos",
                "pedidos-sedes.csv",
                "Suelta aquí tus pedidos — CSV o Excel con sede, fecha e importe. Aún sin cargar",
                [("sede", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        pasos=[
            _paso(
                "mes",
                "sacar_parte_fecha",
                "Sacar el mes",
                {"columna": "fecha", "parte": "mes_anno", "nueva_columna": "mes"},
                ["pedidos"],
            ),
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumir por sede y mes",
                {
                    "agrupar": ["sede", "mes"],
                    "medidas": [
                        {"campo": None, "medida": "contar", "nombre": "pedidos"},
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_total"},
                    ],
                },
                ["mes"],
            ),
        ],
        salida={"nombre": "Ventas por sede y mes", "entrada": "resumen"},
        informe={
            "nombre": "Importe por sede",
            "agrupar": ["sede"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
    ),
    _plantilla(
        id="descuadres-almacen-distribuidora",
        entornos=["distribuidora"],
        nombre="Descuadres de almacén",
        sector="Distribución y almacén",
        tipos_negocio=["distribuidora", "almacén", "distribución", "logística"],
        ritmo="semanal",
        para_quien="Para cruzar el stock del programa con el recuento de estanterías.",
        necesitas="Stock del programa + recuento físico por referencia.",
        obtienes="Diferencia por referencia y qué cuadra o no.",
        descripcion=(
            "Cruza por referencia el stock del programa con el contado. "
            "Espera en programa: referencia, stock_sistema; en recuento: "
            "referencia, stock_contado."
        ),
        que_no_hace="No ajusta tu almacén ni tu programa: señala los descuadres.",
        palabras_clave=[
            "distribuidora",
            "distribucion",
            "mayorista",
            "almacen",
            "recuento",
            "descuadre",
            "stock",
            "existencias",
            "inventario",
            "reparto",
            "repartidor",
            "rutas",
            "albaranes",
            "albaran",
            "cajas",
            "palets",
            "pedidos",
            "clientes",
            "furgoneta",
            "entregas",
            "genero",
            "mercancia",
            "picking",
            "referencias",
            "roturas",
            "mermas",
            "lo que dice el programa no cuadra con las estanterias",
        ],
        tarea_llano="Somos una distribuidora y lo que dice el programa "
        "no cuadra con las estanterías.",
        ejemplo_guiado=_ejemplo(
            "Recuento ficticio: referencia A1, programa 10, contado 8.",
            "A1: diferencia −2, marcada «descuadre» para revisarla. "
            "Sin tus datos: solo para ver el recorrido.",
        ),
        fuentes=[
            _fuente(
                "sistema",
                "stock-programa.csv",
                "Suelta aquí el stock del programa — CSV o Excel con "
                "referencia y stock_sistema. Aún sin cargar",
                [("referencia", "texto"), ("stock_sistema", "entero")],
            ),
            _fuente(
                "recuento",
                "recuento.csv",
                "Suelta aquí tu recuento — CSV o Excel con referencia y "
                "stock_contado. Aún sin cargar",
                [("referencia", "texto"), ("stock_contado", "entero")],
            ),
        ],
        pasos=[
            _paso(
                "cruce",
                "buscar_en_otra",
                "Traer lo contado de cada referencia",
                {
                    "clave_principal": "referencia",
                    "clave_secundaria": "referencia",
                    "columnas_a_traer": ["stock_contado"],
                },
                ["sistema", "recuento"],
            ),
            _paso(
                "diferencia",
                "calculadora",
                "Diferencia contado menos programa",
                {
                    "nombre_nueva": "diferencia",
                    "expresion": "[stock_contado] - [stock_sistema]",
                },
                ["cruce"],
            ),
            _paso(
                "situacion",
                "columna_segun_condicion",
                "Marcar si cuadra",
                {
                    "nueva_columna": "situación",
                    "reglas": [
                        {
                            "columna": "diferencia",
                            "operador": "igual",
                            "valor": "0",
                            "resultado": "cuadra",
                        }
                    ],
                    "valor_defecto": "descuadre",
                },
                ["diferencia"],
            ),
        ],
        salida={"nombre": "Descuadres por referencia", "entrada": "situacion"},
        informe={
            "nombre": "Referencias por situación",
            "agrupar": ["situación"],
            "medida": "contar",
            "campo_medida": None,
        },
    ),
    _plantilla(
        id="leads-portales-inmobiliaria",
        entornos=["inmobiliaria"],
        nombre="Leads de portales sin repetidos",
        sector="Inmobiliaria",
        tipos_negocio=["inmobiliaria", "agencia inmobiliaria"],
        ritmo="semanal",
        para_quien="Para juntar leads de portales sin contar dos veces a la misma persona.",
        necesitas="Leads con portal, cliente, correo y fecha.",
        obtienes="Un lead por correo, ordenado por fecha, y conteo por portal.",
        descripcion=(
            "Quita repetidos exactos por correo y ordena por fecha. "
            "Espera columnas: portal, cliente, correo, fecha."
        ),
        que_no_hace="No contacta con nadie ni fusiona parecidos: solo repetidos exactos.",
        palabras_clave=["inmobiliaria", "leads", "portales", "clientes", "demanda"],
        fuentes=[
            _fuente(
                "leads",
                "leads.csv",
                "Suelta aquí tus leads — CSV o Excel con portal, cliente, "
                "correo y fecha. Aún sin cargar",
                [
                    ("portal", "texto"),
                    ("cliente", "texto"),
                    ("correo", "email"),
                    ("fecha", "fecha"),
                ],
            )
        ],
        pasos=[
            _paso(
                "repetidos",
                "quitar_duplicados",
                "Quitar repetidos por correo",
                {"columnas": ["correo"]},
                ["leads"],
            ),
            _paso(
                "ordenar",
                "ordenar",
                "Ordenar por fecha",
                {"columna": "fecha", "direccion": "ascendente"},
                ["repetidos"],
            ),
        ],
        salida={"nombre": "Leads sin repetidos", "entrada": "ordenar"},
        informe={
            "nombre": "Leads por portal",
            "agrupar": ["portal"],
            "medida": "contar",
            "campo_medida": None,
        },
    ),
    _plantilla(
        id="produccion-calidad-fabrica",
        entornos=["fabrica"],
        nombre="Producción y calidad por orden",
        sector="Fábrica e industria",
        tipos_negocio=["fábrica", "industria", "producción"],
        ritmo="semanal",
        para_quien="Para ver por orden cuánto se fabricó bien y cuánto se desechó.",
        necesitas="Partes de turno con orden, piezas buenas y malas.",
        obtienes="Piezas buenas, malas, total y porcentaje bueno por orden.",
        descripcion=(
            "Resume los partes por orden y calcula el porcentaje bueno. "
            "Espera columnas: orden, turno, piezas_buenas, piezas_malas."
        ),
        que_no_hace="No para máquinas ni planifica producción: resume tus partes.",
        palabras_clave=["fabrica", "produccion", "calidad", "orden", "turno", "piezas"],
        fuentes=[
            _fuente(
                "partes",
                "partes-turno.csv",
                "Suelta aquí tus partes de turno — CSV o Excel con orden, "
                "turno, piezas_buenas y piezas_malas. Aún sin cargar",
                [
                    ("orden", "texto"),
                    ("turno", "texto"),
                    ("piezas_buenas", "entero"),
                    ("piezas_malas", "entero"),
                ],
            )
        ],
        pasos=[
            _paso(
                "por_orden",
                "agrupar_resumir",
                "Resumir por orden",
                {
                    "agrupar": ["orden"],
                    "medidas": [
                        {"campo": "piezas_buenas", "medida": "sumar", "nombre": "buenas"},
                        {"campo": "piezas_malas", "medida": "sumar", "nombre": "malas"},
                    ],
                },
                ["partes"],
            ),
            _paso(
                "total",
                "calculadora",
                "Total de piezas",
                {"nombre_nueva": "total", "expresion": "[buenas] + [malas]"},
                ["por_orden"],
            ),
            _paso(
                "porcentaje",
                "calculadora",
                "Porcentaje de piezas buenas",
                {
                    "nombre_nueva": "porcentaje_buenas",
                    "expresion": "[buenas] / [total] * 100",
                },
                ["total"],
            ),
        ],
        salida={"nombre": "Producción por orden", "entrada": "porcentaje"},
        informe={
            "nombre": "Piezas buenas por orden",
            "agrupar": ["orden"],
            "medida": "sumar",
            "campo_medida": "buenas",
        },
    ),
)
