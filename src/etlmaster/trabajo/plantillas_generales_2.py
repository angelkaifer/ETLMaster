"""Bases generales por operación y las de informe, ratio y reparto."""


from .plantillas_base import (
    _hueco,
    _paso,
    _secundaria,
)

_PLANTILLAS_GENERALES_2 = (
    _secundaria(
        "sec-informe-direccion",
        "Informe para enseñar, sin pasar la tabla entera",
        [
            "informe para direccion",
            "ensenar a mi socio",
            "informe propietario",
            "foto para junta",
            "resumen para ensenar",
            "informe cliente solo lo suyo",
        ],
        "Tu archivo con entidad e importe ya limpio.",
        "Resumen por entidad listo para enviar a dashboard y congelar en PDF.",
        "Resume por entidad y deja el informe preparado en Informes para "
        "congelarlo con título y fecha. Espera columnas: entidad, importe.",
        "No envía el informe a nadie: lo prepara para que lo enseñes tú.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")])],
        [
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumen para enseñar",
                {
                    "agrupar": ["entidad"],
                    "medidas": [
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_total"},
                        {"campo": "importe", "medida": "contar", "nombre": "filas"},
                    ],
                },
                ["principal"],
            )
        ],
        "Informe resumido por entidad",
        {
            "nombre": "Importe por entidad para enseñar",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
        (
            "Archivo ficticio con filas de dos entidades.",
            "Sale el resumen por entidad, sin la tabla entera.",
        ),
    ),
    _secundaria(
        "sec-ratio-rendimiento",
        "Rendimiento por unidad: coste, margen o conversión",
        [
            "ratio rendimiento",
            "coste por unidad",
            "por superficie",
            "que portal trae demanda",
            "margen por plato",
            "rendimiento parcela",
        ],
        "Tu archivo con entidad, importe y base de comparación.",
        "Ratio por entidad ordenado, para ver quién rinde más.",
        "Calcula importe entre base por fila y ordena de mayor a menor. "
        "Espera columnas: entidad, importe, base.",
        "No dice por qué rinde más: pone el número comparable delante.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("importe", "numero"), ("base", "numero")],
            )
        ],
        [
            _paso(
                "ratio",
                "calculadora",
                "Ratio por unidad",
                {"nombre_nueva": "ratio", "expresion": "[importe] / [base]"},
                ["principal"],
            ),
            _paso(
                "orden",
                "ordenar",
                "Mayor rendimiento primero",
                {"columna": "ratio", "direccion": "descendente"},
                ["ratio"],
            ),
        ],
        "Rendimiento por unidad",
        {
            "nombre": "Ratio medio por entidad",
            "agrupar": ["entidad"],
            "medida": "media",
            "campo_medida": "ratio",
        },
        (
            "Archivo ficticio con importe y base de dos entidades.",
            "Sale el ratio de cada una, el mayor primero.",
        ),
    ),
    _secundaria(
        "sec-reponer-fabricar",
        "Qué hay que reponer o fabricar, y cuánto",
        [
            "reponer stock",
            "bajo minimo",
            "lista reposicion",
            "fabricar comprar",
            "cuanto pedir",
            "stock minimo",
        ],
        "Tu archivo con producto, stock actual y stock mínimo.",
        "Solo lo que está bajo mínimo, con la cantidad que falta.",
        "Calcula mínimo menos stock y se queda con lo que falta. Espera "
        "columnas: entidad, stock, stock_minimo.",
        "No hace el pedido: deja la lista de reposición preparada.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("stock", "numero"), ("stock_minimo", "numero")],
            )
        ],
        [
            _paso(
                "falta",
                "calculadora",
                "Cuánto falta hasta el mínimo",
                {"nombre_nueva": "cantidad_a_reponer", "expresion": "[stock_minimo] - [stock]"},
                ["principal"],
            ),
            _paso(
                "reponer",
                "filtrar",
                "Solo lo que hay que reponer",
                {"columna": "cantidad_a_reponer", "operador": "mayor", "valor": "0"},
                ["falta"],
            ),
        ],
        "Lista de reposición",
        {
            "nombre": "Cantidad a reponer por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "cantidad_a_reponer",
        },
        (
            "Archivo ficticio con un producto bajo mínimo y otro sobrado.",
            "Sale solo el que falta, con su cantidad a reponer.",
        ),
    ),
    _secundaria(
        "sec-prorrateo-reparto",
        "Repartir un gasto entre socios, obras o platos",
        [
            "prorrateo",
            "repartir gasto",
            "reparto proporcional",
            "gasto entre socios",
            "anticipo repartir",
            "cuadre reparto",
        ],
        "Tu archivo con entidad y peso de reparto; el total se ajusta en el paso.",
        "La parte de cada entidad, cuadrando el total al céntimo.",
        "Reparte un total fijo en proporción al peso de cada entidad. "
        "Espera columnas: entidad, peso. Cambia el total en el paso.",
        "No cobra ni paga las partes: calcula el reparto exacto.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("peso", "numero")])],
        [
            _paso(
                "reparto",
                "repartir_total",
                "Repartir el total por peso",
                {"columna_peso": "peso", "origen_total": "fijo", "total_fijo": "1000"},
                ["principal"],
            )
        ],
        "Reparto proporcional",
        {
            "nombre": "Parte por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "parte del total",
        },
        (
            "Archivo ficticio con pesos 1, 2 y 2 para repartir 1.000.",
            "Salen partes de 200, 400 y 400 que suman el total exacto.",
        ),
    ),
    _secundaria(
        "sec-solapes",
        "Fechas que se pisan: pólizas, reservas o turnos solapados",
        [
            "solapes fechas",
            "se pisan",
            "polizas solapadas",
            "reservas solapadas",
            "turnos solapados",
            "doble reserva",
        ],
        "Tu archivo con entidad, inicio y fin de cada periodo.",
        "Cada fila con cuántos solapes tiene y con cuál se pisa.",
        "Detecta periodos que se pisan dentro de la misma entidad. Espera "
        "columnas: entidad, inicio, fin.",
        "No anula ninguna fecha: señala el solape para que lo resuelvas.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("inicio", "fecha"), ("fin", "fecha")],
            )
        ],
        [
            _paso(
                "solapes",
                "detectar_solapes",
                "Detectar fechas que se pisan",
                {"columnas_grupo": ["entidad"], "columna_inicio": "inicio", "columna_fin": "fin"},
                ["principal"],
            )
        ],
        "Solapes detectados",
        {
            "nombre": "Solapes por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "nº de solapes",
        },
        (
            "Archivo ficticio con dos periodos que se pisan y uno que no.",
            "Los que se pisan salen marcados con su pareja.",
        ),
    ),
    _secundaria(
        "sec-relacionar-externa",
        "Cruzar tu consumo con clima, precios u otra serie",
        [
            "relacionar externa",
            "consumo clima",
            "serie externa",
            "cruzar precios fecha",
            "correlacion consumo temperatura",
        ],
        "Tu archivo por fecha + la serie externa por la misma fecha.",
        "Cada fecha con tu valor y el externo al lado, para comparar.",
        "Trae el valor externo de cada fecha a tu tabla. Espera en la "
        "principal: fecha, importe; en la externa: fecha, valor_externo.",
        "No afirma que una cosa cause la otra: pone ambas series juntas.",
        [
            _hueco("principal", "principal.csv", [("fecha", "fecha"), ("importe", "numero")]),
            _hueco(
                "externa", "serie-externa.csv", [("fecha", "fecha"), ("valor_externo", "numero")]
            ),
        ],
        [
            _paso(
                "cruce",
                "buscar_en_otra",
                "Traer la serie externa por fecha",
                {
                    "clave_principal": "fecha",
                    "clave_secundaria": "fecha",
                    "columnas_a_traer": ["valor_externo"],
                },
                ["principal", "externa"],
            )
        ],
        "Tu serie con la externa",
        {
            "nombre": "Importe por fecha",
            "agrupar": ["fecha"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Archivos ficticios de consumo y temperatura por fecha.",
            "Cada fecha sale con consumo y temperatura al lado.",
        ),
    ),
    _secundaria(
        "gen-juntar-dos-archivos",
        "Juntar dos archivos por una columna común",
        [
            "juntar dos archivos",
            "unir dos archivos",
            "solo coincidencias",
            "todo lo del primer archivo",
            "lo que no tiene pareja",
            "cruzar archivos",
        ],
        "Dos archivos con una columna común, por ejemplo entidad.",
        "Las filas juntadas según la variante elegida, con cuentas de coincidencias y sin pareja.",
        "Une principal y secundaria por entidad. Espera entidad e importe en ambas.",
        "No adivina parejas parecidas: para nombres casi iguales usa Buscar parecidos.",
        [
            _hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")]),
            _hueco(
                "secundaria",
                "secundaria.csv",
                [("entidad", "texto"), ("importe_secundario", "numero")],
            ),
        ],
        [
            _paso(
                "juntar",
                "unir_tablas",
                "Juntar por la columna común",
                {
                    "clave_principal": "entidad",
                    "clave_secundaria": "entidad",
                    "columnas_secundaria_a_anadir": ["importe_secundario"],
                    "modo": "solo_coinciden",
                },
                ["principal", "secundaria"],
            )
        ],
        "Archivos juntados",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Dos archivos ficticios con entidades comunes y alguna sin pareja.",
            "Salen las coincidencias y las cuentas dicen cuántas quedaron fuera.",
        ),
    ),
    _secundaria(
        "gen-traer-datos-otra-lista",
        "Traer datos de otra lista",
        ["traer datos", "buscarv", "buscar en otra lista", "añadir columna de otra tabla"],
        "Tu tabla + la lista maestra con la clave y el dato a traer.",
        "Tu tabla con el dato traído al lado.",
        "Busca entidad en la maestra y trae descripcion. "
        "Espera entidad/importe y entidad/descripcion.",
        "No inventa el dato si la clave no está: queda vacío y contado.",
        [
            _hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")]),
            _hueco("maestra", "maestra.csv", [("entidad", "texto"), ("descripcion", "texto")]),
        ],
        [
            _paso(
                "traer",
                "buscar_en_otra",
                "Traer la descripción",
                {
                    "clave_principal": "entidad",
                    "clave_secundaria": "entidad",
                    "columnas_a_traer": ["descripcion"],
                },
                ["principal", "maestra"],
            )
        ],
        "Datos traídos",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Ventas ficticias sin nombre de cliente y maestra con nombres.",
            "Cada venta sale con su nombre al lado.",
        ),
    ),
    _secundaria(
        "gen-buscar-parecidos",
        "Buscar parecidos cuando el nombre no coincide exacto",
        ["nombres parecidos", "casi igual", "mismo cliente escrito distinto", "fuzzy"],
        "Tu lista + la lista buena de nombres.",
        "Parejas propuestas con su parecido para confirmar.",
        "Propone parecidos por entidad con umbral 85. Espera entidad/importe en ambas.",
        "No fusiona sola: propone y tú confirmas.",
        [
            _hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")]),
            _hueco("maestra", "maestra.csv", [("entidad", "texto"), ("descripcion", "texto")]),
        ],
        [
            _paso(
                "parecidos",
                "buscar_parecidos",
                "Proponer parecidos",
                {
                    "columna_principal": "entidad",
                    "columna_secundaria": "entidad",
                    "columnas_a_traer": ["descripcion"],
                    "umbral": 85,
                },
                ["principal", "maestra"],
            )
        ],
        "Parecidos propuestos",
        {
            "nombre": "Filas por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        (
            "«Acme SL» y «ACME S.L.» ficticios.",
            "La pareja se propone con su parecido, sin fusionar.",
        ),
    ),
    _secundaria(
        "gen-volcar-otra-tabla",
        "Volcar filas en otra tabla con mapeo",
        ["volcar en otra tabla", "mapear columnas", "pasar filas a otra tabla"],
        "Archivo de origen + tabla destino con sus columnas.",
        "Destino con sus filas más las volcadas según el mapeo.",
        "Vuelca entidad e importe al destino. Espera entidad/importe en ambas.",
        "No conserva lo no especificado: se descarta y se dice.",
        [
            _hueco("origen", "origen.csv", [("entidad", "texto"), ("importe", "numero")]),
            _hueco("destino", "destino.csv", [("entidad", "texto"), ("importe", "numero")]),
        ],
        [
            _paso(
                "volcar",
                "mapear",
                "Volcar según el mapeo",
                {
                    "asignaciones": [
                        {"campo_receptor": "entidad", "origen": "campo", "valor": "entidad"},
                        {"campo_receptor": "importe", "origen": "campo", "valor": "importe"},
                    ]
                },
                ["origen", "destino"],
            )
        ],
        "Tabla destino completada",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Origen y destino ficticios.", "El destino conserva lo suyo y recibe lo volcado."),
    ),
    _secundaria(
        "gen-combinaciones-esperadas",
        "Qué debería haber y falta",
        ["combinaciones esperadas", "deberia haber", "cliente por mes falta"],
        "Lista de entidades + lista de periodos.",
        "Todas las combinaciones esperadas para cruzar con lo llegado.",
        "Combina entidad con periodo. Espera entidad y periodo.",
        "No afirma que falte hasta cruzar con lo real.",
        [
            _hueco("entidades", "entidades.csv", [("entidad", "texto")]),
            _hueco("periodos", "periodos.csv", [("periodo", "texto")]),
        ],
        [
            _paso(
                "esperadas",
                "generar_esperadas",
                "Generar esperadas",
                {"columnas_principal": ["entidad"], "columnas_secundaria": ["periodo"]},
                ["entidades", "periodos"],
            )
        ],
        "Combinaciones esperadas",
        {
            "nombre": "Esperadas por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        ("3 clientes y 4 meses ficticios.", "Salen 12 combinaciones esperadas."),
    ),
    _secundaria(
        "gen-valor-vigente-fecha",
        "Valor que valía en cada fecha",
        ["precio vigente", "tarifa en la fecha", "valor de entonces"],
        "Movimientos con fecha + tarifas con vigencia desde.",
        "Cada movimiento con el valor vigente en su fecha.",
        "Trae tarifa vigente por entidad y fecha. "
        "Espera entidad/fecha/importe y entidad/desde/tarifa.",
        "No inventa precio sin vigencia comprobable: precio.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            ),
            _hueco(
                "tarifas",
                "tarifas.csv",
                [("entidad", "texto"), ("desde", "fecha"), ("tarifa", "numero")],
            ),
        ],
        [
            _paso(
                "vigente",
                "valor_vigente_fecha",
                "Traer el valor vigente",
                {
                    "claves_principal": ["entidad"],
                    "fecha_principal": "fecha",
                    "claves_secundaria": ["entidad"],
                    "vigencia_desde_secundaria": "desde",
                    "columnas_a_traer": ["tarifa"],
                },
                ["principal", "tarifas"],
            )
        ],
        "Valor vigente aplicado",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Precio ficticio que cambia en marzo.", "Febrero usa el viejo y abril el nuevo."),
    ),
    _secundaria(
        "gen-calendario",
        "Aplicar un calendario",
        ["dias laborables", "festivos", "calendario laboral", "turnos"],
        "Tus fechas + un calendario creado o importado con procedencia.",
        "Fechas marcadas según el calendario declarado.",
        "Aplica el calendario a fecha. Espera fecha/importe y fecha del calendario.",
        "No trae festivos oficiales precargados: fuera de vigencia, sin comprobar.",
        [
            _hueco("principal", "principal.csv", [("fecha", "fecha"), ("importe", "numero")]),
            _hueco("calendario", "calendario.csv", [("fecha", "fecha"), ("laborable", "texto")]),
        ],
        [
            _paso(
                "aplicar",
                "aplicar_calendario",
                "Aplicar el calendario",
                {"columna": "fecha", "fecha_secundaria": "fecha", "modo": "marcar"},
                ["principal", "calendario"],
            )
        ],
        "Fechas con calendario",
        {
            "nombre": "Importe por fecha",
            "agrupar": ["fecha"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Fechas ficticias y calendario declarado.",
            "Cada fecha queda marcada con su procedencia.",
        ),
    ),
    _secundaria(
        "gen-rellenar-huecos",
        "Rellenar huecos con el valor anterior o uno fijo",
        ["rellenar vacios", "huecos", "valor anterior", "completar celdas"],
        "Tu archivo con huecos en una columna.",
        "Huecos rellenados según la regla elegida y contados.",
        "Rellena descripcion con el valor anterior. Espera entidad/descripcion/importe.",
        "No rellena a ciegas: la regla queda en el paso.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("descripcion", "texto"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "rellenar",
                "rellenar_vacios",
                "Rellenar con el anterior",
                {"columnas": ["descripcion"], "modo": "anterior"},
                ["principal"],
            )
        ],
        "Huecos rellenados",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Descripción ficticia solo en la primera fila del grupo.",
            "Las siguientes heredan ese valor.",
        ),
    ),
    _secundaria(
        "gen-filtrar-filas",
        "Quedarme solo con las filas que cumplen…",
        ["filtrar filas", "solo las que", "quedarme con", "condicion"],
        "Tu archivo tal cual.",
        "Solo las filas que cumplen la condición, con cuentas.",
        "Filtra importe mayor que cero. Espera entidad/importe.",
        "No borra el original: el filtro es un paso visible.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")])],
        [
            _paso(
                "filtrar",
                "filtrar",
                "Quedarme con importe positivo",
                {"columna": "importe", "operador": "mayor", "valor": "0"},
                ["principal"],
            )
        ],
        "Filas filtradas",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Importes ficticios positivos y negativos.",
            "Quedan los positivos y se cuentan los fuera.",
        ),
    ),
    _secundaria(
        "gen-comparar-dos-archivos",
        "Comparar dos meses o dos archivos: qué cambió",
        ["comparar dos meses", "que cambio", "diferencias entre archivos", "historico cambios"],
        "Archivo nuevo con clave, fecha e importe.",
        "Cambios por clave con vigencia, sin pisar el anterior.",
        "Histórico de cambios por entidad vigilando importe. Espera entidad/fecha/importe.",
        "No decide cuál es correcto: enseña el cambio.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "cambios",
                "historico_cambios",
                "Ver qué cambió",
                {
                    "columnas_clave": ["entidad"],
                    "columnas_vigilar": ["importe"],
                    "columna_fecha": "fecha",
                },
                ["principal"],
            )
        ],
        "Cambios entre archivos",
        {
            "nombre": "Filas por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        (
            "Misma entidad ficticia con importe distinto en dos meses.",
            "Salen las dos vigencias y el cambio.",
        ),
    ),
    _secundaria(
        "gen-acumulado-media-movil",
        "Acumulado y media móvil",
        ["acumulado", "media movil", "running total", "tendencia suavizada"],
        "Serie por fecha e importe.",
        "Acumulado y media móvil junto a cada fecha.",
        "Calcula acumulado y media móvil de importe por fecha. Espera fecha/importe.",
        "No rellena bordes sin ventana completa: se declaran.",
        [_hueco("principal", "principal.csv", [("fecha", "fecha"), ("importe", "numero")])],
        [
            _paso(
                "acumulado",
                "acumulado_media_movil",
                "Acumulado y media móvil",
                {
                    "columna_fecha": "fecha",
                    "columna_valor": "importe",
                    "ventana_tipo": "filas",
                    "ventana_n": 3,
                },
                ["principal"],
            )
        ],
        "Serie acumulada",
        {
            "nombre": "Importe por fecha",
            "agrupar": ["fecha"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Importes mensuales ficticios.", "Cada mes lleva acumulado y media de tres."),
    ),
    _secundaria(
        "gen-ultima-fila-grupo",
        "Última fila de cada grupo",
        ["ultima fila por grupo", "ultimo estado", "foto actual"],
        "Historial por entidad y fecha.",
        "La fila más reciente de cada entidad.",
        "Se queda con la última por entidad según fecha. Espera entidad/fecha/importe.",
        "No resuelve empates en silencio: quedan declarados en silencio.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "ultima",
                "ultima_fila_grupo",
                "Última de cada entidad",
                {"columnas_grupo": ["entidad"], "columna_orden": "fecha", "modo": "ultima"},
                ["principal"],
            )
        ],
        "Última fila por grupo",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Estados ficticios repetidos por entidad.", "Queda el estado más reciente de cada una."),
    ),
    _secundaria(
        "gen-ranking-n-primeros",
        "Los N primeros: ranking",
        ["ranking", "top 10", "n mayores", "primeros"],
        "Tu tabla con entidad e importe.",
        "Ordenada de mayor a menor y recortada a N.",
        "Ordena por importe descendente y toma 10. Espera entidad/importe.",
        "No esconde empates en el corte: quedan visibles al ordenar.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")])],
        [
            _paso(
                "ordenar",
                "ordenar",
                "Ordenar de mayor a menor",
                {"columna": "importe", "direccion": "descendente"},
                ["principal"],
            ),
            _paso(
                "primeros",
                "tomar_muestra",
                "Quedarme con los 10 primeros",
                {"cantidad": 10},
                ["ordenar"],
            ),
        ],
        "Ranking",
        {
            "nombre": "Importe por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Importes ficticios desordenados.", "Salen los diez mayores en orden."),
    ),
    _secundaria(
        "gen-columna-calculada",
        "Calcular una columna nueva",
        ["columna calculada", "formula", "iva", "porcentaje", "calcular columna"],
        "Tu tabla con importe.",
        "Columna nueva calculada fila a fila.",
        "Calcula importe con IVA como ejemplo editable. Espera entidad/importe.",
        "No esconde la fórmula: queda visible en el paso.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")])],
        [
            _paso(
                "calcular",
                "calculadora",
                "Calcular importe con IVA",
                {"nombre_nueva": "importe_con_iva", "expresion": "[importe] * 1.21"},
                ["principal"],
            )
        ],
        "Columna calculada",
        {
            "nombre": "Total con IVA por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe_con_iva",
        },
        ("Importe ficticio 100.", "Sale 121 en la columna nueva."),
    ),
    _secundaria(
        "gen-consumo-entre-lecturas",
        "Consumo entre lecturas",
        ["consumo entre lecturas", "contador", "lectura anterior", "diferencia contador"],
        "Lecturas por entidad y fecha.",
        "Consumo entre cada lectura y la anterior.",
        "Calcula consumo por entidad desde lectura. Espera entidad/fecha/lectura.",
        "No esconde bajadas de contador: se declaran según la regla elegida.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("lectura", "numero")],
            )
        ],
        [
            _paso(
                "consumo",
                "consumo_entre_lecturas",
                "Consumo entre lecturas",
                {
                    "columnas_grupo": ["entidad"],
                    "columna_fecha": "fecha",
                    "columna_lectura": "lectura",
                },
                ["principal"],
            )
        ],
        "Consumo calculado",
        {
            "nombre": "Filas por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        ("Contador ficticio 100, 130, 175.", "Consumos 30 y 45."),
    ),
    _secundaria(
        "gen-girar-tabla",
        "Columnas a filas y filas a columnas: girar la tabla",
        ["girar tabla", "columnas a filas", "filas a columnas", "pivot", "unpivote"],
        "Tabla ancha por entidad y meses.",
        "Tabla larga entidad/concepto/valor lista para agrupar.",
        "Pasa enero y febrero a filas. Espera entidad/enero/febrero.",
        "No pierde celdas: cada una sale como fila contada.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("enero", "numero"), ("febrero", "numero")],
            )
        ],
        [
            _paso(
                "girar",
                "columnas_a_filas",
                "Columnas a filas",
                {
                    "columnas": ["enero", "febrero"],
                    "nombre_concepto": "mes",
                    "nombre_valor": "importe",
                },
                ["principal"],
            )
        ],
        "Tabla girada",
        {
            "nombre": "Importe por mes",
            "agrupar": ["mes"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        ("Una fila ficticia con enero y febrero.", "Salen dos filas, una por mes."),
    ),
    _secundaria(
        "gen-partir-unir-texto",
        "Partir o unir columnas de texto",
        ["partir texto", "unir columnas", "separar nombre", "concatenar"],
        "Tu tabla con una columna de texto compuesto, otra de texto y un importe.",
        "Texto partido en nombre y apellidos, unido con la ciudad o "
        "reducido a su primera parte, según la variante.",
        "Parte «entidad» por el primer espacio en nombre y apellidos; "
        "la variante de unir junta entidad y ciudad. Espera "
        "entidad/ciudad/importe.",
        "No inventa un corte donde no hay espacio: apellidos queda "
        "vacío y se cuenta.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("ciudad", "texto"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "espacios",
                "recortar_espacios",
                "Recortar espacios",
                {"columna": "todas"},
                ["principal"],
            ),
            _paso(
                "partir",
                "dividir_columna",
                "Partir el texto",
                {
                    "columna": "entidad",
                    "separador": " ",
                    "nueva_columna_1": "nombre",
                    "nueva_columna_2": "apellidos",
                },
                ["espacios"],
            )
        ],
        "Texto partido",
        {
            "nombre": "Importe por nombre",
            "agrupar": ["nombre"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "«Ana García» ficticio en una sola columna.",
            "«Ana García» → nombre «Ana» y apellidos «García», en dos columnas.",
        ),
    ),
    _secundaria(
        "gen-calcular-fechas",
        "Calcular con fechas",
        ["dias entre fechas", "sumar meses", "sumar dias", "fin de mes", "calcular fechas"],
        "Tu tabla con fecha.",
        "Fecha calculada o días entre fechas en columna nueva.",
        "Suma 30 días como ejemplo editable. Espera entidad/fecha.",
        "No esconde la operación: queda escrita en el paso.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("fecha", "fecha")])],
        [
            _paso(
                "fechas",
                "calcular_fechas",
                "Sumar 30 días",
                {
                    "columna": "fecha",
                    "operacion": "sumar_dias",
                    "cantidad": 30,
                    "nueva_columna": "fecha_mas_30",
                },
                ["principal"],
            )
        ],
        "Fechas calculadas",
        {
            "nombre": "Filas por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        ("Fecha ficticia 1 de enero.", "Sale 31 de enero."),
    ),
    _secundaria(
        "gen-descriptivos-frecuencias",
        "Cómo es una columna: descriptivos y frecuencias",
        ["descriptivos", "media mediana", "frecuencias", "como es una columna", "atipicos"],
        "Tu tabla limpia con grupo e importe.",
        "Resumen por grupo y banco preparado con descriptivos y frecuencias.",
        "Agrupa por grupo para la salida y prepara piezas de análisis. Espera grupo/importe.",
        "No inventa contraste sin R; descriptivos sí.",
        [_hueco("principal", "principal.csv", [("grupo", "texto"), ("importe", "numero")])],
        [
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumen por grupo",
                {
                    "agrupar": ["grupo"],
                    "medidas": [
                        {"campo": "importe", "medida": "media", "nombre": "media"},
                        {"campo": "importe", "medida": "mediana", "nombre": "mediana"},
                    ],
                },
                ["principal"],
            )
        ],
        "Resumen descriptivo",
        {
            "nombre": "Media por grupo",
            "agrupar": ["grupo"],
            "medida": "media",
            "campo_medida": "media",
        },
        ("Importes ficticios por grupo.", "Media y mediana por grupo con cuentas."),
    ),
    _secundaria(
        "gen-estadistica-comparada",
        "Comparar grupos y relaciones: estadística",
        ["comparar grupos", "estadistica", "correlacion", "regresion", "diferencias grupos"],
        "Tu tabla limpia con grupo, importe y otra cantidad.",
        "Salida lista y banco preparado para comparar y relacionar con R.",
        "Resume por grupo y prepara Comparar grupos, Correlación y Regresión. "
        "Espera grupo/importe/otra.",
        "No inventa ningún p sin R: el banco queda en gris, con el enlace "
        "oficial de la última versión de R y «Comprobar R»; ningún p inventado.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("grupo", "texto"), ("importe", "numero"), ("otra", "numero")],
            )
        ],
        [
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumen por grupo",
                {
                    "agrupar": ["grupo"],
                    "medidas": [{"campo": "importe", "medida": "media", "nombre": "media"}],
                },
                ["principal"],
            )
        ],
        "Base para estadística",
        {
            "nombre": "Media por grupo",
            "agrupar": ["grupo"],
            "medida": "media",
            "campo_medida": "media",
        },
        ("Dos grupos ficticios.", "Medias primero; contraste con R después."),
    ),
    _secundaria(
        "gen-limpiar-excel",
        "Limpiar un Excel",
        [
            "limpiar un excel",
            "limpiar excel",
            "excel sucio",
            "hoja de calculo sucia",
            "arreglar excel",
            "limpiar hoja",
            "excel de cada mes",
            "xlsx",
            "limpiar xlsx",
        ],
        "Tu Excel o CSV tal cual llega, con entidad, fecha e importe como texto.",
        "El archivo limpio: espacios recortados, importe como número, "
        "incompletas apartadas y repetidos fuera, con sus cuentas.",
        "Recorta espacios, pasa el importe a número y la fecha a fecha, "
        "aparta las filas sin entidad, fecha o importe y quita repetidos exactos en "
        "todas las columnas. Espera columnas: entidad, fecha, importe.",
        "No decide qué repetido es el bueno si difieren en algo más: "
        "esos quedan para que los mires, y lo apartado nunca desaparece "
        "en silencio.",
        [
            _hueco(
                "principal",
                "excel-sucio.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "texto")],
            )
        ],
        [
            _paso(
                "espacios",
                "recortar_espacios",
                "Recortar espacios",
                {"columna": "todas"},
                ["principal"],
            ),
            _paso(
                "numero",
                "cambiar_tipo",
                "Importe a número",
                {"columna": "importe", "tipo_nuevo": "numero"},
                ["espacios"],
            ),
            _paso(
                "fecha",
                "cambiar_tipo",
                "Fecha a fecha",
                {"columna": "fecha", "tipo_nuevo": "fecha"},
                ["numero"],
            ),
            _paso(
                "completas",
                "quitar_filas_con_celdas_vacias",
                "Apartar filas incompletas",
                {"columnas": ["entidad", "fecha", "importe"]},
                ["fecha"],
            ),
            _paso(
                "sin_repetidos",
                "quitar_duplicados",
                "Quitar repetidos exactos",
                {"columnas": []},  # repetido exacto: todas las columnas
                ["completas"],
            ),
        ],
        "Excel limpio",
        {
            "nombre": "Importe limpio por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Excel ficticio con « Ana García » repetida, importe «1.234,56 €» "
            "como texto y una fila sin importe.",
            "Queda Ana García una vez con 1.234,56 como número; la fila "
            "sin importe queda apartada y contada.",
        ),
        para_quien="Para quien recibe cada mes un Excel o CSV sucio con "
        "espacios, importes como texto, repetidos y filas incompletas.",
    ),
    _secundaria(
        "gen-hacer-grafico",
        "Hacer un gráfico de tus datos",
        [
            "hacer un grafico",
            "grafico de tus datos",
            "grafico",
            "grafico de barras",
            "ensenar un grafico",
            "dibujar datos",
            "grafica",
        ],
        "Tu tabla con una columna de grupo y una cantidad.",
        "El total por grupo ordenado, su informe con gráfico y la pieza "
        "«Gráfico» del banco preparada sobre la salida.",
        "Agrupa y suma importe por grupo, ordena de mayor a menor y "
        "prepara el informe y el gráfico de barras. Espera columnas: "
        "grupo, importe.",
        "No inventa el gráfico sin datos: sin cargar tu archivo, el "
        "proyecto queda montado con su hueco y nada calculado.",
        [_hueco("principal", "datos.csv", [("grupo", "texto"), ("importe", "numero")])],
        [
            _paso(
                "espacios",
                "recortar_espacios",
                "Recortar espacios del grupo",
                {"columna": "grupo"},
                ["principal"],
            ),
            _paso(
                "con_grupo",
                "quitar_filas_con_celdas_vacias",
                "Apartar filas sin grupo",
                {"columnas": ["grupo"]},
                ["espacios"],
            ),
            _paso(
                "totales",
                "agrupar_resumir",
                "Total por grupo",
                {
                    "agrupar": ["grupo"],
                    "medidas": [
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_total"},
                        {"campo": "grupo", "medida": "contar", "nombre": "filas"},
                    ],
                },
                ["con_grupo"],
            ),
            _paso(
                "orden",
                "ordenar",
                "De mayor a menor",
                {"columna": "importe_total", "direccion": "descendente"},
                ["totales"],
            ),
        ],
        "Datos para el gráfico",
        {
            "nombre": "Gráfico: importe total por grupo",
            "agrupar": ["grupo"],
            "medida": "sumar",
            "campo_medida": "importe_total",
            "orden": "medida_desc",
        },
        (
            "Datos ficticios: Tienda 100, Online 50 y Tienda 25.",
            "El gráfico enseña Tienda 125 primero y Online 50 después, con su tabla exacta detrás.",
        ),
        para_quien="Para quien tiene una tabla por grupos y quiere "
        "enseñar el total de cada grupo en un gráfico con su tabla exacta.",
    ),
)
