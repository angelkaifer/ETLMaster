"""Catálogo de acciones de limpieza del lienzo."""


from etlmaster.dominio.tipos import (
    TIPOS,
)

from .nodos_catalogo_base import (
    _OPCIONES_OPERADOR,
    _accion,
    _opciones,
    _parametro,
)

_ACCIONES_LIMPIAR: tuple[dict, ...] = (
    # --- Limpiar (14) ---
    _accion(
        "filtrar",
        "Limpiar",
        "Filtrar filas",
        "Se queda solo con las filas que cumplen las condiciones que digas. "
        "Cada condición puede comparar contra un valor escrito, contra otra "
        "columna, contra hoy o contra vacío; «es distinto de» nunca se queda "
        "con las filas vacías. En texto se compara sin distinguir "
        "mayúsculas ni espacios de los extremos, salvo que marques "
        "«Comparar tal cual» en la condición: entonces cuentan. Las que "
        "no cumplen salen por la salida incorrecta, para guardarlas "
        "como rechazadas o seguir trabajando con ellas.",
        "Facturas con vencimiento antes de hoy y sin fecha de cobro.",
        "⏷",
        1,
        [
            _parametro(
                "condiciones",
                "Condiciones",
                "condiciones",
                ayuda="Una o varias condiciones: columna, condición y valor "
                "escrito, otra columna, hoy o vacío. En texto, «Comparar tal "
                "cual» hace que mayúsculas y espacios extremos cuenten.",
            ),
            _parametro(
                "conjuncion",
                "Deben cumplirse",
                "seleccion",
                opciones=_opciones(("todas", "todas las condiciones"), ("alguna", "alguna")),
                por_defecto="todas",
            ),
            _parametro("columna", "Columna (una sola condición)", "columna"),
            _parametro(
                "operador",
                "Condición",
                "seleccion",
                opciones=_OPCIONES_OPERADOR,
                por_defecto="igual",
            ),
            _parametro(
                "valor",
                "Valor",
                "texto",
                por_defecto="",
                ayuda="No hace falta si la condición es «está vacío» o «no está vacío».",
            ),
        ],
    ),
    _accion(
        "quitar_duplicados",
        "Limpiar",
        "Quitar repetidos",
        "Deja una sola fila de cada grupo de filas repetidas. Las filas con "
        "la clave vacía no se consideran repetidas entre sí: dos clientes "
        "sin NIF no son el mismo cliente. Las repetidas que sobran salen "
        "por la salida incorrecta, para guardarlas como rechazadas o "
        "seguir trabajando con ellas.",
        "La misma compra repetida dos veces queda una sola vez.",
        "⧉",
        1,
        [
            _parametro(
                "columnas",
                "Columnas que definen el duplicado",
                "columnas",
                ayuda="Vacío: se comparan todas las columnas.",
            )
        ],
    ),
    _accion(
        "quitar_filas_vacias",
        "Limpiar",
        "Quitar filas vacías",
        "Quita las filas que no tienen ningún dato.",
        "La fila «,,,,,,» desaparece.",
        "∅",
        1,
        [],
    ),
    _accion(
        "quitar_filas_con_celdas_vacias",
        "Limpiar",
        "Quitar filas incompletas",
        "Quita las filas que tienen alguna celda vacía en las columnas que "
        "marques. Una celda está vacía si no tiene valor o solo tiene "
        "espacios. Si no marcas ninguna columna no se quita nada: nunca se "
        "borra por defecto.",
        "Si marcas «telefono», la fila de Ana, sin teléfono, desaparece; "
        "la de Lucía, completa, se queda.",
        "⌫",
        1,
        [
            _parametro(
                "columnas",
                "Columnas que no pueden estar vacías",
                "columnas",
                ayuda="Marca las columnas obligatorias. Sin marcar ninguna, "
                "no se quita ninguna fila.",
            )
        ],
    ),
    _accion(
        "cambiar_tipo",
        "Limpiar",
        "Cambiar el tipo",
        "Convierte los valores de una o varias columnas a otro tipo. Las "
        "filas que no se puedan convertir van a la salida de error, y las "
        "que el paso anterior apartó por esas columnas vuelven con las "
        "buenas si con el tipo nuevo ya encajan.",
        "«05/02/2026» y «05/02» (sin año vale el año en curso) pasan a la "
        "fecha «2026-02-05»; «1.234,56» y «1,234.56» al número 1234,56; "
        "«7:30» a duración, a 7,5 horas decimales o a 450 minutos. "
        "Fechas: día/mes siempre (05/02 es 5 de febrero), con guiones, "
        "puntos, año de dos cifras o mes en texto («5 feb 2026»). "
        "Números: decimal con coma o con punto, miles con el otro "
        "signo o con espacio («1 234,56»); «1.200» en una columna con "
        "formato español se lee como mil doscientos avisando, y sin "
        "ese contexto como decimal, también avisando.",
        "⇄",
        1,
        [
            _parametro("columnas", "Columnas", "columnas", ayuda="Puedes marcar varias."),
            _parametro("columna", "Columna", "columna"),
            _parametro(
                "tipo_nuevo",
                "Tipo nuevo",
                "seleccion",
                opciones=[*TIPOS, "horas_decimales", "minutos"],
                por_defecto="texto",
                ayuda="A fecha valen 05/02/2026, 05/02 (sin año, el año "
                "en curso), 2026-02-05 y 5 de febrero de 2026. A número "
                "valen 45,99, 45.99, 1.234,56, 1,234.56 y 1 234,56.",
            ),
        ],
    ),
    _accion(
        "recortar_espacios",
        "Limpiar",
        "Limpiar espacios",
        "Quita los espacios de los extremos, deja un solo espacio entre "
        "palabras, o las dos cosas, en las columnas que marques.",
        "«  Lucía  Fernández » pasa a «Lucía Fernández».",
        "✂",
        1,
        [
            _parametro(
                "columnas",
                "Columnas",
                "columnas",
                ayuda="Puedes marcar varias. Sin marcar ninguna se limpian todas.",
            ),
            _parametro(
                "columna",
                "Columna",
                "columna",
                por_defecto="todas",
                ayuda="Elige «todas» para limpiar todas las columnas.",
            ),
            _parametro(
                "modo",
                "Qué espacios limpiar",
                "seleccion",
                opciones=_opciones(
                    ("extremos", "los de los extremos"),
                    ("dobles", "los dobles entre palabras"),
                    ("ambos", "los dos"),
                ),
                por_defecto="extremos",
            ),
        ],
    ),
    _accion(
        "buscar_reemplazar",
        "Limpiar",
        "Buscar y reemplazar",
        "Cambia cada aparición de un texto por otro en una columna.",
        "Buscar «S.A.» y poner «SL»: «Acme S.A.» pasa a «Acme SL».",
        "⌕",
        1,
        [
            _parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"]),
            _parametro("buscar", "Buscar", "texto"),
            _parametro("reemplazo", "Reemplazar por", "texto", por_defecto=""),
        ],
    ),
    _accion(
        "modificar_unico_valor",
        "Limpiar",
        "Cambiar valores",
        "Cambia celdas concretas viendo la tabla: pulsa la celda que "
        "quieres corregir (o elige su columna de la lista y su fila) y "
        "escribe el valor nuevo. Puedes juntar varios cambios en el "
        "mismo paso. Cada cambio se guarda con la fila elegida y el "
        "valor que tenía al elegirla: si al ejecutar esa fila ya no "
        "existe o ya no tiene ese valor, o el valor nuevo no encaja "
        "con el tipo de la columna, el paso da un error en llano con "
        "las cifras y no cambia ni una celda, ni siquiera las de los "
        "cambios que sí encajaban. Los pasos guardados del antiguo "
        "«Modificar un único valor» siguen ejecutando igual: localizan "
        "su fila por la columna y el valor de referencia, y al "
        "editarlos ese cambio se ve ya en la lista nueva. Para cambiar "
        "el mismo texto en muchas filas sigue estando «Buscar y "
        "reemplazar».",
        "En la tabla que llega, pulsa el precio de la fila de «A-123» "
        "y pon 45,99; añade otro cambio para el nombre de otra fila.",
        "✎",
        1,
        [
            _parametro(
                "cambios",
                "Cambios",
                "cambios",
                ayuda="Pulsa una celda de la tabla de abajo para rellenar "
                "el cambio que estás editando, o elige columna y fila "
                "en las listas. La columna siempre se elige de la "
                "lista, nunca se escribe a mano.",
            ),
            _parametro(
                "columna",
                "Columna que quieres modificar",
                "columna",
                ayuda="Parámetro del antiguo «Modificar un único valor»; "
                "los cambios nuevos van en la lista de arriba.",
            ),
            _parametro(
                "columna_referencia",
                "Columna que identifica la fila",
                "columna",
                opcional=True,
                etiqueta_vacia="la misma columna que se modifica",
            ),
            _parametro("valor_referencia", "Valor que identifica la fila", "texto", por_defecto=""),
            _parametro("valor_nuevo", "Valor nuevo", "texto", por_defecto=""),
        ],
    ),
    _accion(
        "rellenar_vacios",
        "Limpiar",
        "Rellenar vacíos",
        "Rellena las celdas vacías de una o varias columnas con un valor "
        "fijo o con el valor anterior o siguiente de cada columna.",
        "El teléfono vacío se rellena con «sin teléfono».",
        "✎",
        1,
        [
            _parametro("columnas", "Columnas", "columnas", ayuda="Puedes marcar varias."),
            _parametro("columna", "Columna", "columna"),
            _parametro(
                "modo",
                "Cómo rellenar",
                "seleccion",
                opciones=_opciones(
                    ("valor_fijo", "con un valor fijo"),
                    ("anterior", "con el valor de arriba"),
                    ("siguiente", "con el valor de abajo"),
                ),
                por_defecto="valor_fijo",
            ),
            _parametro(
                "valor",
                "Valor fijo",
                "texto",
                por_defecto="",
                ayuda="Solo si rellenas con un valor fijo.",
            ),
        ],
    ),
    _accion(
        "mayusculas",
        "Limpiar",
        "Poner mayúsculas o minúsculas",
        "Pasa los textos de una o varias columnas a mayúsculas, a "
        "minúsculas o con la primera letra de cada palabra en mayúscula "
        "(las partículas «de», «la», «y»… quedan en minúscula y «S.L.» o "
        "«S.A.» se respetan).",
        "«LUCÍA DE LA CRUZ S.L.» capitalizado pasa a «Lucía de la Cruz S.L.».",
        "Aa",
        1,
        [
            _parametro(
                "columnas",
                "Columnas",
                "columnas",
                tipos_columna=["texto", "email", "url"],
                ayuda="Puedes marcar varias.",
            ),
            _parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"]),
            _parametro(
                "modo",
                "Cómo ponerlas",
                "seleccion",
                opciones=_opciones(
                    ("mayusculas", "TODO EN MAYÚSCULAS"),
                    ("minusculas", "todo en minúsculas"),
                    ("capitalizar", "Primera Letra De Cada Palabra"),
                ),
                por_defecto="mayusculas",
            ),
        ],
    ),
    _accion(
        "quitar_acentos",
        "Limpiar",
        "Quitar acentos",
        "Quita acentos y diéresis de una o varias columnas. La ñ se "
        "conserva. Úsalo para cruzar datos, no para el nombre legal.",
        "«José» pasa a «Jose» y «niño» se queda «niño».",
        "á",
        1,
        [
            _parametro(
                "columnas",
                "Columnas",
                "columnas",
                tipos_columna=["texto", "email", "url"],
                ayuda="Puedes marcar varias.",
            ),
            _parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"]),
        ],
    ),
    _accion(
        "quitar_filas_con_errores",
        "Limpiar",
        "Quitar filas con errores",
        "Descarta las filas con valores que no encajan con el tipo de su "
        "columna, en vez de mandarlas a la salida de error.",
        "La fila con el importe «NO ES UN NÚMERO» se descarta y se cuenta.",
        "⚠",
        1,
        [],
    ),
    _accion(
        "ver_filas_con_errores",
        "Limpiar",
        "Ver filas con errores",
        "Recoge las filas con errores que tú dirijas aquí y las enseña "
        "tal cual, con una columna final «motivo del error» que dice "
        "por qué apartó cada fila el paso de origen. No transforma "
        "nada: es el paso para mirar las filas apartadas y, si "
        "quieres, conectarlas a una Salida y exportarlas como "
        "cualquier tabla, con su motivo visible. Para dirigirle los "
        "errores de un paso, clic derecho sobre ese paso y «Dirigir "
        "errores a…», o arrastra su flecha hasta aquí y elige "
        "«Error». Puedes dirigir aquí los errores de varios pasos: "
        "se juntan uno debajo de otro uniendo sus columnas. Esto es "
        "una elección tuya en el lienzo: si nadie recoge los errores, "
        "todo sigue como hasta ahora, y las filas que no encajan en "
        "una salida tipada se siguen rechazando sin dejar rastro tras "
        "el aviso.",
        "El importe «NO ES UN NÚMERO» sale aquí con su motivo, listo "
        "para exportarlo y corregirlo en origen.",
        "✕",
        1,
        [],
        max_entradas=12,
    ),
    _accion(
        "comprobar_datos",
        "Limpiar",
        "Comprobar datos",
        "Comprueba que cada valor sea del tipo o del formato que "
        "eliges. Puedes definir una o más comprobaciones, cada una "
        "sobre una columna: por ejemplo el DNI en una columna y el "
        "correo en otra, o dos comprobaciones sobre la misma columna. "
        "Cada comprobación elige entre un tipo (texto, entero, número, "
        "fecha, hora o sí/no), un formato exacto de ese tipo (fecha "
        "día/mes/año como 31/12/2026, número español como 1.234,56, "
        "texto en mayúsculas, hora con segundos como 09:30:05 o true "
        "o false), un documento con su forma visible (DNI: 8 cifras y "
        "letra de control, como 12345678Z; correo: nombre@dominio.es; "
        "teléfono español: 9 cifras empezando por 6, 7, 8 o 9, como "
        "612 345 678; teléfono: con prefijo de país, como "
        "+34 612 345 678) o tu propio formato libre, escrito como "
        "expresión regular (por ejemplo \\d{5} para cinco cifras; la "
        "guía completa está en Ajustes y ayuda). Las opciones cambian "
        "según el tipo de la columna elegida en cada comprobación: a "
        "un número no se le pide forma de correo y a un texto no se le "
        "piden decimales. Nunca borra nada: marca cada comprobación "
        "en su columna nueva o manda a la salida de error las filas "
        "que no pasen alguna, con el motivo de cada una. Una celda "
        "vacía no es un error: al marcar queda vacía y al mandar a "
        "error no aparta la fila por esa comprobación. Se comprueba "
        "la forma y el control, sin consultar ningún registro oficial.",
        "El DNI «12345678Z» es válido y «12345678A» queda marcado como "
        "no, y a la vez el correo de otra columna se comprueba en su "
        "propia marca.",
        "✓",
        1,
        [
            _parametro(
                "comprobaciones",
                "Comprobaciones (una o más, cada una en su columna)",
                "comprobaciones_datos",
                opciones=_opciones(
                    ("texto", "texto (cualquier texto)"),
                    (
                        "texto_mayusculas",
                        "texto en mayúsculas (todo, como «SEVILLA»)",
                    ),
                    (
                        "texto_minusculas",
                        "texto en minúsculas (todo, como «sevilla»)",
                    ),
                    (
                        "texto_titulo",
                        "texto con mayúscula inicial (cada palabra, como «Sevilla Norte»)",
                    ),
                    ("entero", "entero (sin decimales, como 1234)"),
                    ("numero", "número (con decimales, como 1.234,56)"),
                    (
                        "numero_es",
                        "número español (exacto, como 1.234,56)",
                    ),
                    (
                        "numero_en",
                        "número inglés (exacto, como 1,234.56)",
                    ),
                    ("porcentaje", "porcentaje (como 12,5 %)"),
                    (
                        "numero_porcentaje",
                        "porcentaje con signo % (exacto, como 28,5 %)",
                    ),
                    (
                        "numero_moneda",
                        "moneda en euros (exacta, como 1.234,56 €)",
                    ),
                    ("fecha", "fecha (como 31/12/2026)"),
                    (
                        "fecha_dd_mm_aaaa",
                        "fecha día/mes/año (exacta, como 31/12/2026)",
                    ),
                    (
                        "fecha_aaaa_mm_dd",
                        "fecha año-mes-día ISO (exacta, como 2026-12-31)",
                    ),
                    ("fecha_hora", "fecha y hora (como 31/12/2026 09:30)"),
                    (
                        "fecha_con_hora",
                        "fecha y hora día/mes/año (exacta, como 31/12/2026 09:30)",
                    ),
                    ("hora", "hora (como 09:30)"),
                    (
                        "hora_hh_mm",
                        "hora con dos cifras (exacta, como 09:30)",
                    ),
                    (
                        "hora_hh_mm_ss",
                        "hora con segundos (exacta, como 09:30:05)",
                    ),
                    ("duracion", "duración (horas:minutos, como 02:30)"),
                    ("si_no", "sí o no (como sí)"),
                    (
                        "bool_si_no",
                        "sí o no (solo esas dos palabras, como «sí»)",
                    ),
                    (
                        "bool_true_false",
                        "true o false (solo esas dos palabras, como «true»)",
                    ),
                    ("bool_1_0", "1 o 0 (solo esas dos cifras, como «1»)"),
                    ("dni", "DNI (8 cifras y letra, como 12345678Z)"),
                    ("nif", "NIF (DNI o de empresa, como 12345678Z)"),
                    ("nie", "NIE (X, Y o Z, 7 cifras y letra, como X1234567L)"),
                    ("cif", "CIF de empresa (letra, 7 cifras y control, como B12345678)"),
                    ("iban", "IBAN (como ES91 2100 0418 4502 0005 1332)"),
                    ("correo", "correo (nombre@dominio.es)"),
                    ("telefono", "teléfono (con prefijo de país, como +34 612 345 678)"),
                    (
                        "telefono_es",
                        "teléfono español (9 cifras desde 6, 7, 8 o 9, como 612 345 678)",
                    ),
                    ("codigo_postal", "código postal (5 cifras, como 41001)"),
                    ("matricula", "matrícula española (4 cifras y 3 letras, como 1234BCD)"),
                    ("ean13", "código de barras EAN-13 (13 cifras con control)"),
                    ("isbn13", "ISBN-13 de libro (978 o 979 y 10 cifras más)"),
                    ("uuid", "UUID (como 123e4567-e89b-12d3-a456-426614174000)"),
                    ("url", "dirección web (https://ejemplo.es)"),
                    ("ip", "dirección IP (como 192.168.0.15)"),
                    (
                        "formato_libre",
                        "formato libre (tu propio patrón, escrito como "
                        "expresión regular: \\d es una cifra y {5} "
                        "repite cinco veces, como \\d{5} para «41001»)",
                    ),
                ),
                ayuda="Añade una comprobación por cada dato que quieras "
                "juzgar: columna y qué debe ser cada valor. Las opciones "
                "se ajustan al tipo de la columna de cada comprobación y "
                "cada una enseña la forma que se exige, con un ejemplo. "
                "El formato libre se escribe como expresión regular "
                "(\\d{5} son cinco cifras); en Ajustes y ayuda tienes "
                "la guía completa de cómo se anota un formato.",
            ),
            _parametro(
                "modo",
                "Qué hacer con los que no valen",
                "seleccion",
                opciones=_opciones(
                    ("marcar", "marcarlos en una columna nueva por comprobación"),
                    ("error", "mandarlos a la salida de error"),
                ),
                por_defecto="marcar",
            ),
        ],
    ),
    _accion(
        "comprobar_calidad",
        "Limpiar",
        "Comprobar calidad",
        "Comprueba que los datos sirvan para tu trabajo con reglas de "
        "negocio que tú defines: varias reglas a la vez, cada una en su "
        "columna, y las opciones cambian según el tipo de la columna. "
        "Obligatoria, rango, valores permitidos, patrón, "
        "longitud, decimales, que no se repita, signo, comparada con "
        "otra columna (la fecha de fin no antes que la de inicio, el "
        "importe no mayor que el presupuesto) u obligatoria solo cuando "
        "otra columna vale algo (si el estado es «pagada», la fecha de "
        "pago no puede faltar). Cada regla puede apartar la fila o solo "
        "avisar. Nunca borra en silencio: "
        "las filas buenas siguen y las que incumplen van a la salida de "
        "error con el motivo de cada regla, o quedan marcadas con su "
        "motivo en una columna nueva. Una celda vacía solo incumple la "
        "regla de obligatoria; las demás no la juzgan. La lista de "
        "valores, la obligatoria según otra columna y la de no repetirse "
        "comparan el texto sin distinguir mayúsculas ni espacios "
        "extremos, salvo que marques «Comparar tal cual» en la regla: "
        "entonces cuentan.",
        "El importe está entre 0 y 10.000, el estado es «pendiente» o "
        "«pagada» y la fecha de pago viene si el estado es «pagada»: "
        "lo que no, a la salida de error con su motivo.",
        "☑",
        1,
        [
            _parametro(
                "reglas_calidad",
                "Reglas de calidad",
                "reglas_calidad",
                ayuda="Una regla por fila: columna, qué debe cumplir y, "
                "cuando toca, el valor. En la lista de valores sepáralos "
                "con «;». «Comparar tal cual» hace que mayúsculas y "
                "espacios extremos cuenten en la lista, en la obligatoria "
                "según otra columna y en la de no repetirse.",
            ),
            _parametro(
                "modo",
                "Qué hacer con las filas que incumplen",
                "seleccion",
                opciones=_opciones(
                    ("error", "mandarlas a la salida de error con su motivo"),
                    ("marcar", "marcarlas con su motivo en una columna nueva"),
                ),
                por_defecto="error",
            ),
            _parametro(
                "nueva_columna",
                "Nombre de la columna de motivo",
                "texto",
                por_defecto="",
                ayuda="Solo al marcar. Vacío: «motivo de calidad».",
            ),
        ],
    ),
    # --- Unir tablas (6) ---
)
