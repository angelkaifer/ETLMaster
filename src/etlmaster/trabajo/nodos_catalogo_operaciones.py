"""Catálogo de operaciones sobre columnas, fechas y valores."""


from .nodos_catalogo_base import (
    _OPCIONES_UNIDAD,
    _accion,
    _opciones,
    _parametro,
)

_ACCIONES_OPERACIONES: tuple[dict, ...] = (
    _accion(
        "calculadora",
        "Operaciones",
        "Calculadora",
        "Crea una columna nueva calculada con otras columnas entre "
        "corchetes. Admite + - * / % **, paréntesis y abs(…) para quitar "
        "el signo.",
        "«[importe] * 1.21» crea el importe con IVA; «abs([importe])» le quita el signo.",
        "ƒx",
        1,
        [
            _parametro(
                "nombre_nueva", "Nombre de la columna nueva", "texto", por_defecto="resultado"
            ),
            _parametro(
                "expresion",
                "Expresión",
                "texto",
                ayuda="Columnas entre corchetes: [importe] * 1.21. "
                "Admite + - * / % **, paréntesis y abs(…).",
            ),
        ],
    ),
    _accion(
        "columna_segun_condicion",
        "Operaciones",
        "Columna según condición",
        "Crea una columna nueva con reglas «si… entonces…»: se aplica la "
        "primera regla que se cumple y, si ninguna se cumple, el valor por "
        "defecto. Cada regla compara contra un valor escrito, otra "
        "columna, hoy o vacío.",
        "«vencida» si el vencimiento es antes de hoy, «por vencer» si es "
        "esta semana y «al día» en caso contrario.",
        "SI",
        1,
        [
            _parametro("nueva_columna", "Nombre de la columna nueva", "texto"),
            _parametro(
                "reglas",
                "Reglas",
                "reglas",
                ayuda="En orden: si la columna cumple la condición, el "
                "resultado. Manda la primera que se cumple.",
            ),
            _parametro(
                "valor_defecto",
                "Si ninguna regla se cumple",
                "texto",
                por_defecto="",
                ayuda="Vacío: la celda queda vacía.",
            ),
        ],
    ),
    _accion(
        "columna_valor_fijo",
        "Operaciones",
        "Añadir columna con valor fijo",
        "Añade una columna nueva con el mismo valor en todas las filas, "
        "como texto, número, fecha o sí/no. En una fecha puedes escribir "
        "«hoy».",
        "Añadir «mes» igual a «enero» antes de apilar los doce meses.",
        "＋",
        1,
        [
            _parametro("nueva_columna", "Nombre de la columna nueva", "texto"),
            _parametro("valor", "Valor fijo", "texto", por_defecto=""),
            _parametro(
                "tipo",
                "Tipo del valor",
                "seleccion",
                opciones=_opciones(
                    ("texto", "texto"),
                    ("numero", "número"),
                    ("fecha", "fecha"),
                    ("si_no", "sí o no"),
                ),
                por_defecto="texto",
            ),
        ],
    ),
    _accion(
        "unir_columnas",
        "Operaciones",
        "Unir columnas",
        "Junta dos o más columnas en una nueva, con un separador entre "
        "medias. Las originales se quedan.",
        "«Ana» + « » + «Torres» crea «nombre completo».",
        "A+B",
        1,
        [
            _parametro("columnas", "Columnas a unir", "columnas", ayuda="Dos o más, en orden."),
            _parametro("separador", "Separador", "texto", por_defecto=" "),
            _parametro(
                "ignorar_vacios",
                "Ignorar las celdas vacías",
                "si_no",
                por_defecto=False,
                ayuda="Si no, una celda vacía deja su hueco con el separador.",
            ),
            _parametro("nueva_columna", "Columna nueva", "texto", por_defecto="unidas"),
        ],
    ),
    _accion(
        "dividir_columna",
        "Operaciones",
        "Dividir una columna",
        "Parte una columna por un separador en dos columnas nuevas. La columna original se queda.",
        "«Ana Torres» por un espacio se parte en «Ana» y «Torres».",
        "A|B",
        1,
        [
            _parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"]),
            _parametro("separador", "Separador", "texto", por_defecto=" "),
            _parametro("nueva_columna_1", "Primera columna nueva", "texto", por_defecto="parte_1"),
            _parametro("nueva_columna_2", "Segunda columna nueva", "texto", por_defecto="parte_2"),
        ],
    ),
    _accion(
        "parte_texto",
        "Operaciones",
        "Quedarse con una parte del texto",
        "Crea una columna nueva con una parte de un texto: lo de antes o "
        "después de un separador, las primeras o últimas letras, o lo que "
        "hay entre dos separadores. Si el separador no aparece, la celda "
        "queda vacía y se avisa de cuántas; no es un error.",
        "De «F-2026/001» quedarse con la serie «F» (antes de «-»), o del "
        "correo quedarse con el dominio (después de «@»).",
        "✂",
        1,
        [
            _parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"]),
            _parametro(
                "modo",
                "Qué parte",
                "seleccion",
                opciones=_opciones(
                    ("antes_de", "lo de antes de un separador"),
                    ("despues_de", "lo de después de un separador"),
                    ("primeros", "las primeras letras"),
                    ("ultimos", "las últimas letras"),
                    ("entre", "lo que hay entre dos separadores"),
                ),
                por_defecto="antes_de",
            ),
            _parametro("separador", "Separador", "texto", por_defecto=""),
            _parametro(
                "separador2",
                "Segundo separador",
                "texto",
                por_defecto="",
                ayuda="Solo para «entre dos separadores».",
            ),
            _parametro(
                "cantidad",
                "Cuántas letras",
                "numero",
                por_defecto=1,
                ayuda="Solo para las primeras o últimas letras.",
            ),
            _parametro(
                "nueva_columna",
                "Nombre de la columna nueva",
                "texto",
                por_defecto="",
                ayuda="Vacío: «parte de <columna>».",
            ),
        ],
    ),
    _accion(
        "sacar_parte_fecha",
        "Operaciones",
        "Sacar parte de la fecha",
        "Crea una columna nueva con el año, el mes, el día, el trimestre, "
        "el mes y año o el trimestre y año de una fecha. La fecha "
        "original se queda tal cual.",
        "Del vencimiento «2026-02-05» sacar el trimestre para el modelo 303.",
        "🗓",
        1,
        [
            _parametro(
                "columna", "Columna de fecha", "columna", tipos_columna=["fecha", "fecha_hora"]
            ),
            _parametro(
                "parte",
                "Qué parte sacar",
                "seleccion",
                opciones=_opciones(
                    ("anno", "el año"),
                    ("mes", "el mes"),
                    ("dia", "el día"),
                    ("trimestre", "el trimestre"),
                    ("mes_anno", "el mes y el año"),
                    ("trimestre_anno", "el trimestre y el año"),
                ),
                por_defecto="anno",
            ),
            _parametro(
                "nueva_columna",
                "Nombre de la columna nueva",
                "texto",
                por_defecto="",
                ayuda="Vacío: «año de <columna>», «mes de <columna>»…",
            ),
        ],
    ),
    _accion(
        "calcular_fechas",
        "Operaciones",
        "Calcular con fechas",
        "Crea una columna nueva sumando o restando días a una fecha, con "
        "los días entre dos fechas, los días desde una fecha hasta hoy o "
        "el último día del mes. Una fecha que no vale va a la salida de "
        "error con el motivo; una vacía queda vacía.",
        "La fecha de vencimiento es la de la factura más 30 días; los "
        "días hasta hoy dicen cuánto lleva vencida.",
        "📅",
        1,
        [
            _parametro(
                "columna", "Columna de fecha", "columna", tipos_columna=["fecha", "fecha_hora"]
            ),
            _parametro(
                "operacion",
                "Qué calcular",
                "seleccion",
                opciones=_opciones(
                    ("sumar_dias", "sumar días"),
                    ("restar_dias", "restar días"),
                    ("dias_entre", "días entre dos fechas"),
                    ("dias_hasta_hoy", "días desde la fecha hasta hoy"),
                    ("fin_de_mes", "último día del mes"),
                ),
                por_defecto="sumar_dias",
            ),
            _parametro(
                "cantidad",
                "Cuántos días",
                "numero",
                por_defecto=30,
                ayuda="Solo para sumar o restar días.",
            ),
            _parametro(
                "columna_hasta",
                "Fecha hasta (días entre)",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
            ),
            _parametro(
                "nueva_columna",
                "Nombre de la columna nueva",
                "texto",
                por_defecto="",
                ayuda="Vacío: un nombre según el cálculo.",
            ),
        ],
        # Trasladada al banco R (comparar/segmentar/texto y fechas):
        # fuera del menú de Trabajo; el nodo guardado sigue
        # ejecutando igual.
        retirada=True,
    ),
    _accion(
        "modificar_valor",
        "Operaciones",
        "Modificar valor",
        "Elige dos o más valores concretos de la tabla por una clave "
        "estable —la columna clave, el valor de esa clave en su fila y "
        "la columna del valor, nunca por el número de fila, para que el "
        "mes siguiente siga valiendo aunque las filas vengan en otro "
        "orden—, opera con ellos según sus tipos y rellena la celda "
        "destino elegida también por su clave, o una columna nueva. "
        "Números: sumar, restar, multiplicar, dividir, porcentaje de "
        "cambio del primero al segundo, media, mínimo y máximo. Fechas: "
        "días entre dos fechas (la segunda menos la primera) o sumar "
        "días a una fecha con el segundo valor. Texto: unir con un "
        "separador. Sí/no: y (todas sí) u o (alguna sí). Todo o nada: "
        "si una clave no aparece o aparece más de una vez, los tipos no "
        "encajan con la operación, se divide entre cero, el destino "
        "está repetido o el destino es una de las celdas elegidas, da "
        "un error en llano y no cambia ni una celda.",
        "Sumar el importe de «A-123» y el de «B-200» y poner el total "
        "en el importe de la fila «TOTAL».",
        "✎±",
        1,
        [
            _parametro(
                "columna_clave",
                "Columna clave que identifica cada fila",
                "columna",
                ayuda="La columna estable que identifica la fila cada "
                "mes, por ejemplo «codigo». Nunca el número de fila.",
            ),
            _parametro(
                "operandos",
                "Valores elegidos (dos o más)",
                "operandos",
                ayuda="Cada valor se elige por el valor de la clave "
                "de su fila y su columna, nunca por el número de fila.",
            ),
            _parametro(
                "operacion",
                "Operación",
                "seleccion",
                opciones=_opciones(
                    ("sumar", "sumar (números)"),
                    ("restar", "restar, en orden (números)"),
                    ("multiplicar", "multiplicar (números)"),
                    ("dividir", "dividir, en orden (números)"),
                    ("porcentaje_cambio", "porcentaje de cambio del primero al segundo"),
                    ("media", "media (números)"),
                    ("minimo", "mínimo (números)"),
                    ("maximo", "máximo (números)"),
                    ("dias_entre", "días entre dos fechas (segunda menos primera)"),
                    ("sumar_dias", "sumar días: fecha más el segundo valor"),
                    ("unir", "unir textos con el separador"),
                    ("y", "y: sí solo si todas son sí"),
                    ("o", "o: sí si alguna es sí"),
                ),
                por_defecto="sumar",
            ),
            _parametro(
                "separador",
                "Separador al unir textos",
                "texto",
                por_defecto=" ",
                ayuda="Solo para unir textos. Puede quedar vacío.",
            ),
            _parametro(
                "destino",
                "Celda destino",
                "celda_destino",
                opcional=True,
                ayuda="La fila destino por su clave y su columna "
                "existente. Sin columna y con columna nueva, el "
                "resultado va solo a esa fila en la columna nueva.",
            ),
            _parametro(
                "columna_destino",
                "Columna nueva de destino (opcional)",
                "texto",
                por_defecto="",
                opcional=True,
                ayuda="Nombre de una columna que aún no existe. Con "
                "celda destino sin columna, solo esa fila lleva el "
                "resultado y las demás quedan vacías; sin celda "
                "destino, todas las filas llevan el mismo resultado. "
                "No vale a la vez que una columna destino existente.",
            ),
        ],
    ),
    _accion(
        "redondear",
        "Operaciones",
        "Redondear",
        "Redondea los números de una o varias columnas a tantos decimales como digas.",
        "«25.418» con 2 decimales pasa a 25.42.",
        "≈",
        1,
        [
            _parametro(
                "columnas",
                "Columnas",
                "columnas",
                tipos_columna=["entero", "numero", "porcentaje", "duracion"],
                ayuda="Puedes marcar varias.",
            ),
            _parametro(
                "columna",
                "Columna",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje", "duracion"],
            ),
            _parametro("decimales", "Decimales", "numero", por_defecto=2),
        ],
    ),
    _accion(
        "numerar_filas",
        "Operaciones",
        "Numerar filas",
        "Añade 1, 2, 3… como primera columna (identificador) o como "
        "última (número de fila). El número depende del orden actual: "
        "ordena antes si el orden importa.",
        "Cada fila con su número único empezando en 1.",
        "#",
        1,
        [
            _parametro(
                "modo",
                "Dónde va el número",
                "seleccion",
                opciones=_opciones(
                    ("id", "al principio, como identificador"),
                    ("numero", "al final, como número de fila"),
                ),
                por_defecto="id",
            ),
            _parametro(
                "nombre",
                "Nombre de la columna",
                "texto",
                por_defecto="",
                ayuda="Vacío: «id» al principio y «nº de fila» al final.",
            ),
            _parametro("empezar_en", "Empezar en", "numero", por_defecto=1),
        ],
    ),
    _accion(
        "convertir_unidades",
        "Operaciones",
        "Convertir unidades",
        "Pasa una cantidad de una unidad a otra de la misma familia: "
        "gramos a kilos, litros a metros cúbicos, metros a "
        "kilómetros, metros cuadrados a hectáreas, vatios hora a "
        "kilovatios hora o minutos a horas. La unidad de origen "
        "puede ser la misma para todas las filas o venir en una "
        "columna, fila a fila («g», «kg», «litros»…), para cuando "
        "cada proveedor manda en su unidad. Para lo que no está en "
        "la lista (cajas a unidades, docenas) declaras tu factor: "
        "por cuánto se multiplica. Añade una columna nueva con la "
        "cantidad convertida; la original se conserva si quieres. "
        "Unidad desconocida o de otra familia va a la salida de "
        "error con su motivo, nunca se adivina.",
        "Pesos mezclados en gramos y kilos: todo a kilos para sumar.",
        "⇄",
        1,
        [
            _parametro(
                "columna",
                "Columna con la cantidad",
                "columna",
                tipos_columna=["entero", "numero"],
                ayuda="La cantidad a convertir, tal como viene.",
            ),
            _parametro(
                "modo_origen",
                "La unidad de origen",
                "seleccion",
                opciones=_opciones(
                    ("fija", "es la misma en todas las filas"),
                    ("columna", "viene en una columna, fila a fila"),
                ),
                por_defecto="fija",
            ),
            _parametro(
                "unidad_origen",
                "Unidad de origen (todas las filas)",
                "seleccion",
                opciones=_OPCIONES_UNIDAD,
                por_defecto="g",
            ),
            _parametro(
                "columna_unidad",
                "Columna con la unidad de cada fila",
                "columna",
                tipos_columna=["texto"],
                opcional=True,
                etiqueta_vacia="(sin columna de unidad)",
                ayuda="Solo si la unidad viene fila a fila: «g», "
                "«kg», «litros», «m³»… Lo que no se reconozca va a "
                "la salida de error con su motivo.",
            ),
            _parametro(
                "unidad_destino",
                "Convertir a",
                "seleccion",
                opciones=_OPCIONES_UNIDAD,
                por_defecto="kg",
            ),
            _parametro(
                "factor_propio",
                "Mi factor (solo con «otra unidad»)",
                "numero",
                por_defecto=0,
                ayuda="Si eliges «otra unidad» en el origen o en "
                "el destino, escribe por cuánto se multiplica la "
                "cantidad: cajas de 12 a unidades, factor 12; "
                "unidades a docenas, factor 0,0833333. Sin factor "
                "no se inventa la conversión.",
            ),
            _parametro(
                "nombre_unidad_propia",
                "Nombre de mi unidad",
                "texto",
                por_defecto="",
                ayuda="Para el nombre de la columna nueva si el "
                "destino es tu unidad: «unidades», «docenas»…",
            ),
            _parametro(
                "conservar_original",
                "Conservar la columna original",
                "si_no",
                por_defecto=True,
                ayuda="La convertida sale en una columna nueva, "
                "por ejemplo «peso (kg)». Si no conservas la "
                "original, esa columna desaparece de la salida.",
            ),
        ],
    ),
    # --- Operaciones: Dar forma (7) ---
    _accion(
        "seleccionar_renombrar",
        "Operaciones",
        "Seleccionar y renombrar columnas",
        "Elige qué columnas se quedan, en qué orden y con qué nombre.",
        "nombre|edad|correo pasa a Años|Email|Nombre.",
        "☑",
        1,
        [_parametro("columnas", "Columnas que se quedan", "seleccion_columnas")],
    ),
    _accion(
        "eliminar_columna",
        "Operaciones",
        "Eliminar columnas",
        "Elimina las columnas que marques, una o varias. Las demás "
        "columnas y todas las filas se quedan igual: no se quita "
        "ninguna fila por eliminar columnas. Si alguna columna "
        "marcada ya no existe, el paso da un error en llano y no "
        "cambia nada. Para renombrar o reordenar, «Seleccionar y "
        "renombrar columnas».",
        "Eliminar las columnas «telefono» y «notas» y quedarse con el resto tal cual.",
        "⌫",
        1,
        [
            _parametro(
                "columnas",
                "Columnas que se eliminan",
                "columnas",
                ayuda="Marca una o varias; solo esas desaparecen y las filas no se tocan.",
            ),
            # Compatibilidad: pasos guardados con la columna única.
            _parametro("columna", "Columna que se elimina", "columna"),
        ],
    ),
    _accion(
        "ordenar",
        "Operaciones",
        "Ordenar",
        "Ordena las filas por una o varias columnas, cada una en su "
        "dirección; los vacíos van siempre al final.",
        "Ventas de la más reciente a la más antigua y, a igual fecha, por importe.",
        "⇅",
        1,
        [
            _parametro(
                "orden",
                "Orden",
                "orden",
                ayuda="Columnas en orden de importancia, cada una ascendente o descendente.",
            ),
            _parametro("columna", "Columna", "columna"),
            _parametro(
                "direccion",
                "Dirección",
                "seleccion",
                opciones=_opciones(("ascendente", "ascendente"), ("descendente", "descendente")),
                por_defecto="ascendente",
            ),
        ],
    ),
    _accion(
        "columnas_a_filas",
        "Operaciones",
        "Columnas a filas",
        "Convierte varias columnas en filas: las columnas que no marques "
        "se quedan como datos fijos de cada fila y cada columna marcada "
        "se vuelve una fila con su nombre y su valor. Las celdas vacías "
        "no crean fila.",
        "Las columnas «ene»…«dic» de cada cliente se vuelven 12 filas con «mes» e «importe».",
        "⇵",
        1,
        [
            _parametro(
                "columnas",
                "Columnas que pasan a filas",
                "columnas",
                ayuda="Por ejemplo los meses. Las demás se quedan como datos fijos.",
            ),
            _parametro(
                "nombre_concepto",
                "Nombre de la columna del concepto",
                "texto",
                por_defecto="concepto",
                ayuda="Ahí irá el nombre de cada columna convertida, por ejemplo «mes».",
            ),
            _parametro(
                "nombre_valor",
                "Nombre de la columna del valor",
                "texto",
                por_defecto="valor",
                ayuda="Por ejemplo «importe».",
            ),
        ],
    ),
    _accion(
        "filas_a_columnas",
        "Operaciones",
        "Filas a columnas",
        "Convierte los valores de una columna en columnas nuevas, como una "
        "tabla dinámica: agrupa por unas columnas y cada valor distinto "
        "de la columna clave se vuelve una columna con su importe "
        "sumado, contado o el primero. Como mucho salen 200 columnas "
        "nuevas.",
        "Importe por mes (filas) y canal de venta (columnas).",
        "⇄",
        1,
        [
            _parametro(
                "agrupar",
                "Agrupar por",
                "columnas",
                ayuda="Las filas del resultado, por ejemplo el mes.",
            ),
            _parametro(
                "columna_clave",
                "Columna cuyos valores se vuelven columnas",
                "columna",
                ayuda="Por ejemplo el canal: web, tienda…",
            ),
            _parametro("columna_valor", "Columna de los valores", "columna"),
            _parametro(
                "medida",
                "Si un valor se repite",
                "seleccion",
                opciones=_opciones(
                    ("sumar", "sumarlo"),
                    ("contar", "contar las filas"),
                    ("primero", "quedarse con el primero"),
                ),
                por_defecto="primero",
            ),
        ],
    ),
    _accion(
        "tomar_muestra",
        "Operaciones",
        "Quedarse con las primeras filas",
        "Se queda con las primeras filas. Ordena antes si quieres las mayores.",
        "Las primeras 100 filas de un archivo grande.",
        "◐",
        1,
        [_parametro("cantidad", "Cuántas filas", "numero", por_defecto=100)],
    ),
    _accion(
        "duplicar_tabla",
        "Operaciones",
        "Duplicar tabla",
        "Copia la tabla tal cual para seguir por una rama independiente. La original no se toca.",
        "Una rama para exportar y otra para seguir limpiando.",
        "⧉",
        1,
        [],
    ),
    # --- Operaciones: Resumir (1) ---
    _accion(
        "agrupar_resumir",
        "Operaciones",
        "Agrupar",
        "Agrupa por una o varias columnas: cuenta, suma, mínimo, "
        "máximo, distintos, primero, último o junta textos. La media, "
        "la mediana, los percentiles y los porcentajes viven en el "
        "banco R, en «Agrupar y resumir con cálculo». Las filas con la "
        "clave vacía no forman un grupo entre sí: cada una va por su "
        "lado.",
        "Total de importe y pedidos distintos por canal de venta.",
        "Σ",
        1,
        [
            _parametro("agrupar", "Agrupar por", "columnas"),
            _parametro(
                "medidas",
                "Medidas",
                "asignaciones",
                ayuda="Cada medida: campo, qué se calcula y nombre de la columna resultante.",
            ),
        ],
    ),
    _accion(
        "historico_cambios",
        "Operaciones",
        "Histórico de cambios",
        "Convierte fotos repetidas de lo mismo (por ejemplo, los "
        "clientes de enero, febrero y marzo apilados, con la fecha de "
        "cada foto) en una fila por versión: qué valía, «válido "
        "desde», «válido hasta» (el día anterior al cambio; vacío si "
        "sigue vigente), «vigente» sí o no y «cambios» en llano "
        "(«ciudad: Madrid → Valencia»). Si una foto no cambia nada de "
        "lo vigilado no crea versión nueva. Dos valores distintos "
        "para la misma clave el mismo día son un conflicto: van a la "
        "salida de error con su motivo, nunca se elige uno en "
        "silencio. Si una clave desaparece de una foto puedes dejar "
        "su versión vigente (por defecto, puede ser solo un hueco) o "
        "cerrarla como baja en esa fecha; si vuelve a aparecer, abre "
        "versión nueva aunque no haya cambiado.",
        "Clientes mes a mes: qué ciudad y tarifa tenía cada uno y desde cuándo.",
        "◷",
        1,
        [
            _parametro(
                "columnas_clave",
                "Columnas que identifican a cada uno",
                "columnas",
                ayuda="Por ejemplo el código de cliente. Cada "
                "combinación distinta tiene su propio histórico.",
            ),
            _parametro(
                "columnas_vigilar",
                "Columnas que vigilar",
                "columnas",
                opcional=True,
                ayuda="Opcional. Solo un cambio en estas columnas "
                "abre versión nueva. Vacío: todas menos la clave y "
                "la fecha.",
            ),
            _parametro(
                "columna_fecha",
                "Columna con la fecha de cada foto",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
                ayuda="La fecha en la que valían esos datos: el mes "
                "de la foto apilada o la fecha del cambio.",
            ),
            _parametro(
                "si_desaparece",
                "Si una clave desaparece de una foto",
                "seleccion",
                opciones=_opciones(
                    ("mantener", "dejar su versión vigente (puede ser un hueco)"),
                    ("cerrar", "cerrarla como baja en esa fecha"),
                ),
                por_defecto="mantener",
                ayuda="Solo tiene sentido si cada foto trae a todos: "
                "quien no está en la foto de febrero se da de baja "
                "en febrero. Si tus filas son solo cambios sueltos, "
                "déjalo en mantener.",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
)
