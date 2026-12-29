"""Bases generales por problema: duplicados, sin pareja, totales."""


from .plantillas_base import (
    _hueco,
    _paso,
    _secundaria,
)

# --- Bases generales por operación y problema ---
# Cada una resuelve un problema que las guías de sector listan como
# secundario; se encuentra con las palabras del problema y del sector,
# y el flujo se parametriza cambiando las columnas del hueco.


_PLANTILLAS_GENERALES_1 = (
    _secundaria(
        "sec-duplicados-calidad",
        "Quitar repetidos y filas imposibles",
        [
            "repetidos",
            "duplicados",
            "dos veces",
            "exportado dos veces",
            "filas vacias",
            "sin importe",
            "cuotas duplicadas",
            "leads repetidos",
            "fichajes repetidos",
            "poliza dos veces",
            "avisos repetidos",
        ],
        "Tu archivo tal cual llega, con entidad, fecha e importe.",
        "Una fila por entidad, fecha e importe; lo incompleto apartado y contado.",
        "Aparta filas sin entidad o sin importe y quita repetidos exactos "
        "por entidad, fecha e importe. Espera columnas: entidad, fecha, importe.",
        "No decide qué repetido es el bueno si difieren: esos quedan para que los mires.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "completas",
                "quitar_filas_con_celdas_vacias",
                "Apartar filas incompletas",
                {"columnas": ["entidad", "importe"]},
                ["principal"],
            ),
            _paso(
                "sin_repetidos",
                "quitar_duplicados",
                "Quitar repetidos exactos",
                {"columnas": ["entidad", "fecha", "importe"]},
                ["completas"],
            ),
        ],
        "Sin repetidos ni incompletas",
        {
            "nombre": "Filas que quedan por entidad",
            "agrupar": ["entidad"],
            "medida": "contar",
            "campo_medida": None,
        },
        (
            "Archivo ficticio con la misma fila dos veces y una sin importe.",
            "Queda una vez la fila buena; la incompleta queda apartada y contada.",
        ),
    ),
    _secundaria(
        "sec-variantes-limpieza",
        "Unificar nombres y estados escritos de varias formas",
        [
            "escrito de varias formas",
            "mayusculas",
            "espacios",
            "mismo canal",
            "misma sede",
            "matricula dos maneras",
            "estado pagada pagado",
            "nombre distinto",
            "variantes",
        ],
        "Tu archivo tal cual, con entidad y estado.",
        "Entidad y estado en una sola forma, sin partir el mismo en tres.",
        "Limpia espacios y pasa entidad y estado a mayúsculas para que la "
        "misma cosa escrita de varias formas cuente una. Espera: entidad, estado, importe.",
        "No adivina que dos nombres distintos son la misma persona: eso lo confirmas tú.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("estado", "texto"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "espacios",
                "recortar_espacios",
                "Limpiar espacios",
                {"columna": "todas"},
                ["principal"],
            ),
            _paso(
                "entidad",
                "mayusculas",
                "Entidad en una sola forma",
                {"columna": "entidad", "modo": "mayusculas"},
                ["espacios"],
            ),
            _paso(
                "estado",
                "mayusculas",
                "Estado en una sola forma",
                {"columna": "estado", "modo": "mayusculas"},
                ["entidad"],
            ),
        ],
        "Nombres y estados unificados",
        {
            "nombre": "Importe por estado unificado",
            "agrupar": ["estado"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Archivo ficticio con «web», « WEB » y «Web» como canal.",
            "Los tres quedan como WEB y suman juntos.",
        ),
    ),
    _secundaria(
        "sec-texto-a-numeros",
        "Importes y cantidades que vienen como texto",
        [
            "importe como texto",
            "coma decimal",
            "simbolo euro",
            "no suma",
            "kwh texto",
            "horas texto",
            "primas texto",
            "stock texto",
        ],
        "Tu archivo con el importe como texto, con coma o símbolo.",
        "Importe como número de verdad, listo para sumar; lo que no encaja apartado.",
        "Cambia el tipo de importe a número. Espera columnas: entidad, importe "
        "(texto con coma decimal o símbolo de euro).",
        "No inventa el importe de una fila ilegible: queda apartada con su motivo.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "texto")])],
        [
            _paso(
                "numero",
                "cambiar_tipo",
                "Importe a número",
                {"columna": "importe", "tipo_nuevo": "numero"},
                ["principal"],
            )
        ],
        "Importes como números",
        {
            "nombre": "Total por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Archivo ficticio con importes «1.234,56 €» y «80,00».",
            "Salen como números 1234.56 y 80, sumables.",
        ),
    ),
    _secundaria(
        "sec-sin-pareja",
        "Filas que no tienen pareja en la otra lista",
        [
            "sin pareja",
            "no esta en la otra lista",
            "huerfanos",
            "sin cuota",
            "sin pareja banco",
            "producto no esta inventario",
            "sin coste plato",
            "recibos devueltos",
            "clientes dados de baja",
        ],
        "Tu lista principal + la lista con la que debe cuadrar, por entidad.",
        "Las filas de tu lista que no aparecen en la otra, para revisarlas.",
        "Busca filas de la principal sin pareja en la maestra por entidad. "
        "Espera en ambas: entidad, importe.",
        "No borra ni crea la pareja que falta: solo enseña cuáles faltan.",
        [
            _hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")]),
            _hueco("maestra", "lista-maestra.csv", [("entidad", "texto"), ("importe", "numero")]),
        ],
        [
            _paso(
                "sin_pareja",
                "filas_sin_pareja",
                "Filas sin pareja",
                {
                    "claves": [{"principal": "entidad", "secundaria": "entidad"}],
                    "lado": "principal",
                },
                ["principal", "maestra"],
            )
        ],
        "Filas sin pareja",
        {
            "nombre": "Sin pareja por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Listas ficticias: tres entidades en la principal, dos en la maestra.",
            "Sale la entidad que falta en la maestra, con su importe.",
        ),
    ),
    _secundaria(
        "sec-agrupar-total",
        "Total por cliente, comunidad, sede o producto",
        [
            "total por cliente",
            "cuanto debe cada uno",
            "sumar por entidad",
            "deuda total",
            "total por comunidad",
            "total por sede",
            "quien debe mas",
            "resumen por grupo",
        ],
        "Tu archivo con entidad e importe.",
        "Total y número de filas por entidad, de mayor a menor.",
        "Agrupa y suma importe por entidad y ordena de mayor a menor. "
        "Espera columnas: entidad, importe.",
        "No reparte ni reclama: solo suma lo que hay.",
        [_hueco("principal", "principal.csv", [("entidad", "texto"), ("importe", "numero")])],
        [
            _paso(
                "totales",
                "agrupar_resumir",
                "Total por entidad",
                {
                    "agrupar": ["entidad"],
                    "medidas": [
                        {"campo": "importe", "medida": "sumar", "nombre": "importe_total"},
                        {"campo": "entidad", "medida": "contar", "nombre": "filas"},
                    ],
                },
                ["principal"],
            ),
            _paso(
                "orden",
                "ordenar",
                "De mayor a menor",
                {"columna": "importe_total", "direccion": "descendente"},
                ["totales"],
            ),
        ],
        "Total por entidad",
        {
            "nombre": "Importe total por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
        (
            "Archivo ficticio con tres filas de dos entidades.",
            "Sale el total de cada entidad, la mayor primero.",
        ),
    ),
    _secundaria(
        "sec-arqueo-parcial",
        "Pagos parciales: cuánto falta de verdad",
        [
            "pago parcial",
            "paga una parte",
            "arqueo",
            "esperado cobrado",
            "resto pendiente",
            "no cuadra banco",
            "descuadre dinero",
        ],
        "Tu archivo con lo esperado y lo cobrado por entidad.",
        "Cada fila con su estado de arqueo y la diferencia exacta.",
        "Compara esperado frente a cobrado con tolerancia de redondeo. "
        "Espera columnas: entidad, esperado, cobrado.",
        "No reclama la diferencia: dice cuánto falta y en qué fila.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("esperado", "numero"), ("cobrado", "numero")],
            )
        ],
        [
            _paso(
                "arqueo",
                "comparar_cantidades",
                "Arqueo esperado frente a cobrado",
                {"columna_esperada": "esperado", "columna_real": "cobrado"},
                ["principal"],
            )
        ],
        "Arqueo con resto pendiente",
        {
            "nombre": "Filas por estado del arqueo",
            "agrupar": ["estado del arqueo"],
            "medida": "contar",
            "campo_medida": None,
        },
        (
            "Archivo ficticio: cuota de 100 con 60 cobrados y otra de 50 pagada entera.",
            "La primera sale «no cuadra» con su diferencia; la segunda cuadra.",
        ),
    ),
    _secundaria(
        "sec-vencimientos-proximos",
        "Vencimientos por urgencia: vencido, esta semana, próximo",
        [
            "vencimientos proximos",
            "vence esta semana",
            "caducan lotes",
            "avisar antes venza",
            "renovaciones vencidas",
            "certificaciones plazo",
        ],
        "Tu archivo con entidad, importe y fecha de vencimiento.",
        "Lo vencido primero, con días de retraso y tramo de urgencia.",
        "Ordena por urgencia de vencimiento y marca el tramo. Espera "
        "columnas: entidad, importe, vencimiento.",
        "No avisa ni reclama a nadie: deja la lista ordenada para que actúes.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("importe", "numero"), ("vencimiento", "fecha")],
            )
        ],
        [
            _paso(
                "urgencia",
                "vencimientos_caducidades",
                "Ordenar por urgencia de vencimiento",
                {"columna": "vencimiento"},
                ["principal"],
            )
        ],
        "Vencimientos por urgencia",
        {
            "nombre": "Importe por tramo de vencimiento",
            "agrupar": ["estado del vencimiento"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Archivo ficticio con un vencimiento pasado y otro futuro.",
            "El vencido sale primero con sus días de retraso.",
        ),
    ),
    _secundaria(
        "sec-excepciones-reglas",
        "Excepciones que rompen la regla, apartadas con motivo",
        [
            "excepciones",
            "supera presupuesto",
            "cero conversiones",
            "cancelados devueltos",
            "stock negativo",
            "consumo raro",
            "pagadas mezcladas pendientes",
            "fuera de regla",
        ],
        "Tu archivo con entidad, estado e importe.",
        "Solo las filas que incumplen la regla, para revisarlas primero.",
        "Se queda con lo no pagado o en excepción y lo ordena por importe. "
        "Espera columnas: entidad, estado, importe. Ajusta la regla en el paso.",
        "No corrige la excepción: la señala para que decidas.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("estado", "texto"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "excepciones",
                "filtrar",
                "Quedarse con las excepciones",
                {"columna": "estado", "operador": "distinto", "valor": "pagada"},
                ["principal"],
            ),
            _paso(
                "orden",
                "ordenar",
                "Mayor importe primero",
                {"columna": "importe", "direccion": "descendente"},
                ["excepciones"],
            ),
        ],
        "Excepciones por revisar",
        {
            "nombre": "Importe en excepción por estado",
            "agrupar": ["estado"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Archivo ficticio con filas pagadas y pendientes mezcladas.",
            "Salen solo las pendientes, la mayor primero.",
        ),
    ),
    _secundaria(
        "sec-apilar-archivos",
        "Juntar archivos de cada plataforma, conductor o centro",
        [
            "apilar archivos",
            "cada plataforma archivo distinto",
            "partes cada conductor",
            "juntar exportaciones",
            "un archivo por centro",
        ],
        "Un archivo por origen, con las mismas columnas.",
        "Una sola tabla con la procedencia de cada fila.",
        "Apila los dos archivos y marca el origen. Espera en ambos: "
        "entidad, fecha, importe. Añade más orígenes en el lienzo si hace falta.",
        "No mezcla columnas distintas a la fuerza: lo que no encaja queda apartado.",
        [
            _hueco(
                "origen_a",
                "origen-a.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            ),
            _hueco(
                "origen_b",
                "origen-b.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            ),
        ],
        [
            _paso(
                "apilado",
                "apilar",
                "Apilar archivos con procedencia",
                {"columna_origen": True, "origenes": ["origen A", "origen B"]},
                ["origen_a", "origen_b"],
            )
        ],
        "Archivos apilados",
        {
            "nombre": "Importe por origen",
            "agrupar": ["origen"],
            "medida": "sumar",
            "campo_medida": "importe",
        },
        (
            "Dos archivos ficticios de dos plataformas con dos filas cada uno.",
            "Sale una tabla de cuatro filas con su origen.",
        ),
    ),
    _secundaria(
        "sec-mes-nuevo-repetir",
        "Repetir el cierre con el archivo del mes nuevo",
        [
            "mes nuevo repetir",
            "archivo nuevo cada mes",
            "rehacer resumen",
            "canal nuevo",
            "comunidad nueva",
            "empleado nuevo",
            "cada semana repito",
        ],
        "El archivo del periodo nuevo, con entidad, fecha e importe.",
        "El mismo resumen de siempre sin rehacerlo, repetidos fuera.",
        "Quita repetidos del solape y resume por entidad: el flujo queda "
        "guardado para recargar el mes siguiente. Espera: entidad, fecha, importe.",
        "No guarda tus datos precargados: cada periodo sueltas tu archivo.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "sin_repetidos",
                "quitar_duplicados",
                "Quitar el solape con el periodo anterior",
                {"columnas": ["entidad", "fecha", "importe"]},
                ["principal"],
            ),
            _paso(
                "resumen",
                "agrupar_resumir",
                "Resumen del periodo",
                {
                    "agrupar": ["entidad"],
                    "medidas": [{"campo": "importe", "medida": "sumar", "nombre": "importe_total"}],
                },
                ["sin_repetidos"],
            ),
        ],
        "Resumen del periodo nuevo",
        {
            "nombre": "Importe del periodo por entidad",
            "agrupar": ["entidad"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
        (
            "Archivo ficticio del mes nuevo con un día solapado repetido.",
            "El solape cuenta una vez y el resumen cuadra.",
        ),
    ),
    _secundaria(
        "sec-serie-temporal",
        "Evolución mes a mes: sube, baja o se dispara",
        [
            "evolucion mes a mes",
            "comparar mes anterior",
            "temporada anterior",
            "morosidad sube baja",
            "consumo mes pasado",
            "historico meses",
        ],
        "Tu archivo con entidad, fecha e importe de varios meses.",
        "Total por mes y entidad para ver la evolución y comparar.",
        "Saca el mes de la fecha y resume por mes y entidad. Espera "
        "columnas: entidad, fecha, importe.",
        "No predice el mes que viene: enseña lo que ya pasó, mes a mes.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("entidad", "texto"), ("fecha", "fecha"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "mes",
                "sacar_parte_fecha",
                "Sacar el mes",
                {"columna": "fecha", "parte": "mes_anno", "nueva_columna": "mes"},
                ["principal"],
            ),
            _paso(
                "serie",
                "agrupar_resumir",
                "Total por mes y entidad",
                {
                    "agrupar": ["mes", "entidad"],
                    "medidas": [{"campo": "importe", "medida": "sumar", "nombre": "importe_total"}],
                },
                ["mes"],
            ),
        ],
        "Evolución mes a mes",
        {
            "nombre": "Importe por mes",
            "agrupar": ["mes"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
        (
            "Archivo ficticio con filas de enero y febrero.",
            "Sale el total de cada mes para comparar de un vistazo.",
        ),
    ),
    _secundaria(
        "sec-repetir-por-grupo",
        "El mismo resumen separado por sede, cliente o responsable",
        [
            "separado por sede",
            "lista por comunidad",
            "resumen por tecnico",
            "cada responsable lo suyo",
            "por centro",
            "por cliente separado",
            "varias obras",
            "varios locales",
        ],
        "Tu archivo con grupo, entidad e importe.",
        "Total por grupo y entidad, listo para repartir a cada responsable.",
        "Agrupa por grupo y entidad con el mismo criterio para todos. "
        "Espera columnas: grupo, entidad, importe.",
        "No envía nada a nadie: prepara cada lista para que la repartas tú.",
        [
            _hueco(
                "principal",
                "principal.csv",
                [("grupo", "texto"), ("entidad", "texto"), ("importe", "numero")],
            )
        ],
        [
            _paso(
                "por_grupo",
                "agrupar_resumir",
                "Total por grupo y entidad",
                {
                    "agrupar": ["grupo", "entidad"],
                    "medidas": [{"campo": "importe", "medida": "sumar", "nombre": "importe_total"}],
                },
                ["principal"],
            ),
            _paso(
                "orden",
                "ordenar",
                "Ordenar por grupo",
                {"columna": "grupo", "direccion": "ascendente"},
                ["por_grupo"],
            ),
        ],
        "Resumen separado por grupo",
        {
            "nombre": "Importe por grupo",
            "agrupar": ["grupo"],
            "medida": "sumar",
            "campo_medida": "importe_total",
        },
        (
            "Archivo ficticio con dos sedes y tres filas.",
            "Sale el total de cada entidad dentro de su sede.",
        ),
    ),
)
