"""Catálogo de operaciones de cálculo, series y calendario."""


from .nodos_catalogo_base import (
    _accion,
    _opciones,
    _parametro,
)

_ACCIONES_CALCULO: tuple[dict, ...] = (
    _accion(
        "detectar_solapes",
        "Operaciones",
        "Detectar solapes",
        "Encuentra filas que se pisan en el tiempo dentro del mismo "
        "grupo: turnos de una persona que se solapan, reservas de la "
        "misma sala a la vez o contratos vigentes a la vez para el "
        "mismo cliente. Marca cada fila con cuántas se solapa, con "
        "cuáles y cuánto tiempo se pisan en total; o, si lo prefieres, "
        "saca solo las parejas en conflicto, una fila por pareja, con "
        "desde y hasta cuándo se pisan y el solape en minutos y en "
        "días. Dos filas que se tocan en un extremo no se solapan: un "
        "turno que termina a las 15:00 y otro que empieza a las 15:00 "
        "están bien, y una reserva del 1 al 3 y otra del 3 al 5 "
        "también, porque el fin es el momento en que termina. Si tu "
        "fin es el último día incluido (del 1 al 3 ocupa también el "
        "día 3), dilo en los parámetros. En vez de columna de fin "
        "puedes dar una duración: fin = inicio más duración. Filas "
        "con inicio o fin vacío o inválido, o que terminan antes de "
        "empezar, van a la salida de error con su motivo en llano.",
        "Turnos de Ana 7:00–15:00 y 14:00–22:00: se pisan 60 minutos.",
        "⧉",
        1,
        [
            _parametro(
                "columnas_grupo",
                "Grupo dentro del que comparar",
                "columnas",
                opcional=True,
                ayuda="Opcional. Solo se comparan filas del mismo "
                "grupo: la persona en turnos, la sala en reservas, "
                "el cliente en contratos. Vacío: todas las filas se "
                "comparan entre sí.",
            ),
            _parametro(
                "columna_inicio",
                "Cuándo empieza cada fila",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "hora"],
                ayuda="Fecha, fecha con hora u hora del día del "
                "inicio: por ejemplo la entrada del turno o el "
                "primer día de la reserva.",
            ),
            _parametro(
                "columna_fin",
                "Cuándo termina cada fila",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "hora"],
                opcional=True,
                etiqueta_vacia="Sin columna de fin: uso la duración",
                ayuda="El momento en que termina. Terminar justo "
                "cuando otra empieza no es solape. Con horas del "
                "día, un fin anterior al inicio es del día "
                "siguiente (turno de noche).",
            ),
            _parametro(
                "columna_duracion",
                "O cuánto dura cada fila",
                "columna",
                tipos_columna=["duracion", "numero", "entero"],
                opcional=True,
                etiqueta_vacia="Sin duración: uso la columna de fin",
                ayuda="Alternativa al fin: duración en horas:minutos "
                "(«7:30») o en minutos. El fin se calcula sumándola "
                "al inicio. Elige fin o duración, no las dos.",
            ),
            _parametro(
                "como_termina",
                "Cómo leer la fecha de fin",
                "seleccion",
                opciones=_opciones(
                    ("termina_en_fin", "termina en el fin (el 3 ya está libre)"),
                    ("fin_incluido", "el fin es el último día incluido (el 3 también ocupa)"),
                ),
                por_defecto="termina_en_fin",
                ayuda="Solo para fines que son fechas sin hora. Si "
                "una reserva «del 1 al 3» ocupa también el día 3, "
                "elige la segunda; si el 3 es el día de salida y "
                "ya puede entrar otra, deja la primera.",
            ),
            _parametro(
                "modo",
                "Qué sacar",
                "seleccion",
                opciones=_opciones(
                    ("todas", "todas las filas, marcadas con sus solapes"),
                    ("solo_conflictos", "solo las parejas que se pisan"),
                ),
                por_defecto="todas",
                ayuda="«Todas» conserva tus columnas y añade «nº de "
                "solapes», «solapa con» y el solape total. «Solo "
                "conflictos» saca una fila por pareja que se pisa, "
                "con desde y hasta cuándo y cuánto se pisan.",
            ),
            _parametro(
                "columnas_identificar",
                "Columnas que identifican cada fila (solo en parejas)",
                "columnas",
                opcional=True,
                ayuda="Opcional, para el modo de parejas: por ejemplo "
                "el código de reserva. Salen para las dos filas de "
                "la pareja, además del grupo y los números de fila.",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "repartir_total",
        "Operaciones",
        "Repartir un total",
        "Reparte un importe total entre las filas según el peso de "
        "cada una (prorrateo): por ejemplo, el coste común del mes "
        "entre centros según sus metros, o un descuento global entre "
        "líneas según su importe. El total puede ser un importe fijo "
        "que escribes, o venir en una columna (el total de cada "
        "grupo, repetido en sus filas: así cada grupo reparte el "
        "suyo; si el total está en otra tabla, tráelo antes con "
        "«Buscar en otra tabla»). Añade «parte del total», su "
        "porcentaje y «cómo se ha repartido» en llano. El reparto "
        "cuadra al céntimo: las partes suman exactamente el total, "
        "con el ajuste de un céntimo en las filas a las que más les "
        "faltaba para redondear, dicho en su explicación. Peso cero "
        "recibe cero; peso vacío, negativo o que no es número va a "
        "la salida de error con su motivo y no entra en el reparto. "
        "Si los pesos de un grupo suman cero y el total no es cero, "
        "no hay forma de repartir: esas filas van a error con el "
        "motivo, nunca se inventa un reparto a partes iguales.",
        "Repartir 100,00 entre tres filas con el mismo peso: 33,34, 33,33 y 33,33.",
        "÷",
        1,
        [
            _parametro(
                "columnas_grupo",
                "Repartir por separado para cada valor de…",
                "columnas",
                opcional=True,
                ayuda="Opcional. Por ejemplo el centro o el mes: "
                "cada grupo reparte su propio total entre sus filas "
                "y un peso de un grupo nunca cuenta en otro. Vacío: "
                "todas las filas reparten el mismo total.",
            ),
            _parametro(
                "columna_peso",
                "Peso de cada fila",
                "columna",
                tipos_columna=["numero", "entero", "porcentaje", "duracion"],
                ayuda="Según qué se reparte: metros, horas, ventas, "
                "importe de la línea… Quien tenga el doble de peso "
                "recibe el doble de parte.",
            ),
            _parametro(
                "origen_total",
                "De dónde sale el total a repartir",
                "seleccion",
                opciones=_opciones(
                    ("fijo", "un importe fijo que escribo"),
                    ("columna", "una columna con el total de cada grupo"),
                ),
                por_defecto="fijo",
                ayuda="Fijo: el mismo total para todas las filas (o "
                "para cada grupo, si agrupas). Columna: cada grupo "
                "reparte el total que traiga en esa columna, "
                "repetido en sus filas; si dentro de un grupo hay "
                "totales distintos, es un conflicto y esas filas van "
                "a error con el motivo.",
            ),
            _parametro(
                "total_fijo",
                "Importe total a repartir",
                "texto",
                opcional=True,
                ayuda="Solo si el total es fijo. Por ejemplo 100, "
                "1.234,56 o -250,00 para repartir un abono. Se "
                "reparte al céntimo: si trae más decimales, se "
                "redondea al céntimo y el aviso lo dice.",
            ),
            _parametro(
                "columna_total",
                "Columna con el total de cada grupo",
                "columna",
                tipos_columna=["numero", "entero"],
                opcional=True,
                etiqueta_vacia="Sin columna de total: uso el importe fijo",
                ayuda="Solo si el total viene en una columna. Debe "
                "traer el mismo total en todas las filas del grupo "
                "(por ejemplo, traído con «Buscar en otra tabla» "
                "desde la tabla de centros).",
            ),
            _parametro(
                "nombre_parte",
                "Nombre de la columna con la parte",
                "texto",
                por_defecto="parte del total",
                ayuda="Por ejemplo «coste repartido». A su lado "
                "salen también su porcentaje y la explicación del "
                "reparto fila a fila.",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "acumulado_media_movil",
        "Operaciones",
        "Acumulado y media móvil",
        "Para series en el tiempo (ventas por mes, visitas por día): "
        "ordena cada grupo por fecha y añade el acumulado hasta cada "
        "fila, la suma y la media de la ventana reciente (las últimas "
        "filas, los últimos días o los últimos meses calendario, "
        "incluida la fila actual) y la variación desde la fila "
        "anterior del grupo, también en porcentaje. Por ejemplo, con "
        "ventas de enero a abril y ventana de 3 meses, abril lleva el "
        "acumulado del año, la suma y la media de febrero a abril y "
        "cuánto ha cambiado desde marzo. La salida sale ordenada por "
        "grupo y fecha; si dos filas comparten fecha conservan el "
        "orden en que llegaron. Los huecos se declaran y no se "
        "inventan: si falta marzo, no aparece una fila de marzo a "
        "cero y la ventana cuenta solo las filas presentes. Filas "
        "sin grupo, sin fecha válida o sin valor válido van a la "
        "salida de error con su motivo y no entran en los cálculos.",
        "Ventas 100, 120, 90 y 150 por meses: acumulado 460 y media de los últimos 3 meses 120.",
        "∿",
        1,
        [
            _parametro(
                "columnas_grupo",
                "Calcular por separado para cada valor de…",
                "columnas",
                opcional=True,
                ayuda="Opcional. Por ejemplo la tienda o el cliente: "
                "cada grupo tiene su propio acumulado y su ventana, y "
                "una fila de un grupo nunca cuenta en otro. Vacío: "
                "toda la tabla es una sola serie.",
            ),
            _parametro(
                "columna_fecha",
                "Columna con la fecha de cada fila",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
                ayuda="El orden de la serie: el mes de las ventas o "
                "el día de las visitas. La salida sale ordenada por "
                "esta fecha dentro de cada grupo.",
            ),
            _parametro(
                "columna_valor",
                "Columna con el valor",
                "columna",
                tipos_columna=["numero", "entero", "porcentaje", "duracion"],
                ayuda="Lo que se acumula y se promedia: ventas, "
                "visitas, horas… El acumulado, la suma y la media "
                "conservan su tipo.",
            ),
            _parametro(
                "ventana_tipo",
                "Ventana reciente",
                "seleccion",
                opciones=_opciones(
                    ("filas", "las últimas filas"),
                    ("dias", "los últimos días"),
                    ("meses", "los últimos meses"),
                ),
                por_defecto="filas",
                ayuda="Filas: la fila actual y las anteriores hasta "
                "completar el número, haya huecos o no. Días y meses: "
                "ventana de calendario que incluye el día o el mes "
                "actual; si falta un periodo no se inventa una fila "
                "a cero, cuenta solo lo que hay.",
            ),
            _parametro(
                "ventana_n",
                "Cuántas filas, días o meses",
                "numero",
                por_defecto=3,
                ayuda="Por ejemplo 3 para la media de los últimos 3 "
                "meses o 7 para los últimos 7 días. Al principio de "
                "la serie la ventana lleva las filas que haya.",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "ultima_fila_grupo",
        "Operaciones",
        "Quedarse con la última fila de cada grupo",
        "Deja una fila por grupo: la de fecha o número más alto "
        "(la última) o más bajo (la primera), según elijas. Por "
        "ejemplo, el último pedido de cada cliente o la foto más "
        "reciente de cada centro. El grupo puede ser una o varias "
        "columnas; vacío, toda la tabla es un solo grupo. Si dos o "
        "más filas empatan en el valor elegido, por defecto se "
        "conservan todas las empatadas y el aviso lo dice: nunca se "
        "elige una en silencio. Si prefieres una sola, puedes decir "
        "que se quede la primera o la última que llegó, y también "
        "quedará dicho en el aviso. Las filas que no se quedan se "
        "cuentan como descartadas; fila sin grupo o sin fecha o "
        "número válido en la columna de orden va a la salida de "
        "error con su motivo y no compite. La salida conserva el "
        "orden en que llegaron las filas que se quedan.",
        "Pedidos de Ana en enero, marzo y febrero: se queda el de marzo.",
        "⤓",
        1,
        [
            _parametro(
                "columnas_grupo",
                "Una fila para cada valor de…",
                "columnas",
                opcional=True,
                ayuda="Por ejemplo el cliente o el centro. Puedes "
                "marcar varias columnas: el grupo es la combinación. "
                "Vacío: toda la tabla es un solo grupo y se queda "
                "una sola fila (o las empatadas).",
            ),
            _parametro(
                "columna_orden",
                "Columna que dice cuál es la última",
                "columna",
                tipos_columna=[
                    "fecha",
                    "fecha_hora",
                    "hora",
                    "entero",
                    "numero",
                    "porcentaje",
                    "duracion",
                ],
                ayuda="La fecha del pedido, el número de versión, "
                "la hora… Se comparan los valores de esta columna "
                "dentro de cada grupo.",
            ),
            _parametro(
                "modo",
                "Qué fila se queda",
                "seleccion",
                opciones=_opciones(
                    ("ultima", "la última (fecha o número más alto)"),
                    ("primera", "la primera (fecha o número más bajo)"),
                ),
                por_defecto="ultima",
            ),
            _parametro(
                "empates",
                "Si varias filas empatan",
                "seleccion",
                opciones=_opciones(
                    ("conservar", "conservar todas las empatadas"),
                    ("primera_llegada", "quedarse con la primera que llegó"),
                    ("ultima_llegada", "quedarse con la última que llegó"),
                ),
                por_defecto="conservar",
                ayuda="Conservar es lo seguro: si dos pedidos del "
                "mismo cliente son del mismo día y nada dice cuál "
                "manda, se quedan los dos y el aviso lo cuenta. "
                "Elegir por llegada solo si en tus datos la llegada "
                "significa algo.",
            ),
        ],
    ),
    _accion(
        "comparar_cantidades",
        "Operaciones",
        "Comparar dos cantidades (arqueo)",
        "Compara lo esperado con lo real de cada fila, por ejemplo "
        "la caja que debería haber con la contada en el arqueo. "
        "Añade la diferencia (real menos esperada), la diferencia "
        "en porcentaje y el estado: «cuadra», «cuadra con "
        "diferencia de redondeo» o «no cuadra». Una diferencia "
        "pequeña solo se da por buena si entra en la tolerancia "
        "que declares, en céntimos o en porcentaje de lo esperado; "
        "la diferencia nunca se esconde: queda en su columna y el "
        "aviso suma las diferencias aceptadas. Si lo esperado es "
        "cero, la tolerancia en porcentaje no perdona nada. Fila "
        "con alguna cantidad vacía o que no sea número va a la "
        "salida de error con su motivo.",
        "Caja esperada 1.250,00 y contada 1.249,99: cuadra con "
        "diferencia de redondeo de -0,01 con tolerancia de 1 céntimo.",
        "≈",
        1,
        [
            _parametro(
                "columna_esperada",
                "Cantidad esperada",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje"],
                ayuda="Lo que debería haber: la caja según el "
                "programa, el importe de la factura, el stock teórico.",
            ),
            _parametro(
                "columna_real",
                "Cantidad real",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje"],
                ayuda="Lo que hay de verdad: la caja contada, lo cobrado, el stock contado.",
            ),
            _parametro(
                "tolerancia_centimos",
                "Tolerancia de redondeo (céntimos)",
                "numero",
                por_defecto=1,
                ayuda="Diferencias de hasta estos céntimos se dan "
                "por buenas como redondeo, pero quedan escritas en "
                "la columna de diferencia y sumadas en el aviso. "
                "0: solo cuadra lo exacto.",
            ),
            _parametro(
                "tolerancia_porcentaje",
                "Tolerancia en porcentaje de lo esperado",
                "numero",
                por_defecto=0,
                ayuda="Opcional, para cantidades grandes: 0,5 "
                "perdona hasta un 0,5 % de lo esperado. Se suma a "
                "la de céntimos: basta que la diferencia entre en "
                "una de las dos. Si lo esperado es cero, esta no "
                "perdona nada.",
            ),
        ],
        # Trasladada al banco R (comparar/segmentar/texto y fechas):
        # fuera del menú de Trabajo; el nodo guardado sigue
        # ejecutando igual.
        retirada=True,
    ),
    _accion(
        "vencimientos_caducidades",
        "Operaciones",
        "Vencimientos y caducidades",
        "Dice cuánto falta para que caduque cada documento, contrato, "
        "seguro o producto: añade los días que quedan y el estado "
        "(«vencido», «vence hoy», «vence muy pronto», «próximo», "
        "«vigente» o «sin fecha») y ordena la lista por urgencia, "
        "lo más vencido primero, para renovar a tiempo. La fecha de "
        "referencia es hoy en España (Europe/Madrid) salvo que "
        "escribas otra, por ejemplo para preparar el cierre del mes. "
        "«Muy pronto» y «próximo» se declaran en días (7 y 30 por "
        "defecto). Es una lista para mirar y exportar: no envía "
        "correos ni alertas a nadie. Fecha que no vale va a la "
        "salida de error con su motivo; sin fecha queda marcada "
        "«sin fecha», nunca se inventa.",
        "Seguros que vencen: los vencidos y los de esta semana "
        "arriba, para llamar antes de que caduquen.",
        "⏰",
        1,
        [
            _parametro(
                "columna",
                "Columna con la fecha de vencimiento",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "texto"],
                ayuda="La fecha en que caduca o vence cada fila.",
            ),
            _parametro(
                "fecha_referencia",
                "Fecha de referencia (vacío: hoy)",
                "texto",
                por_defecto="",
                ayuda="Vacío: hoy en España. O escribe una fecha, "
                "por ejemplo 31/12/2026, para ver cómo estará la "
                "lista ese día.",
            ),
            _parametro(
                "umbral_urgente",
                "«Vence muy pronto» hasta (días)",
                "numero",
                por_defecto=7,
                ayuda="Vence en estos días o menos: «vence muy pronto».",
            ),
            _parametro(
                "umbral_proximo",
                "«Próximo» hasta (días)",
                "numero",
                por_defecto=30,
                ayuda="Vence en estos días o menos, sin ser muy "
                "pronto: «próximo». Más allá: «vigente».",
            ),
            _parametro(
                "ordenar_urgencia",
                "Ordenar por urgencia",
                "si_no",
                por_defecto=True,
                ayuda="Lo más vencido primero y lo sin fecha al "
                "final. Si no, se respeta el orden que traían.",
            ),
        ],
        # Trasladada al banco R (comparar/segmentar/texto y fechas):
        # fuera del menú de Trabajo; el nodo guardado sigue
        # ejecutando igual.
        retirada=True,
    ),
    _accion(
        "consumo_entre_lecturas",
        "Operaciones",
        "Consumo entre lecturas",
        "Para contadores que solo dan la lectura acumulada (luz, "
        "agua, gas, horas de máquina): ordena las lecturas de cada "
        "contador por fecha y añade el consumo del periodo (esta "
        "lectura menos la anterior), los días del periodo, el "
        "consumo por día y el estado de la lectura. La primera "
        "lectura de cada contador no tiene consumo: no se inventa "
        "desde cero. Si una lectura baja, por defecto va a la "
        "salida de error con su motivo, porque un contador no baja "
        "solo; si en tus datos baja porque se cambió el contador "
        "(reinicio desde cero) o porque dio la vuelta a sus "
        "dígitos (de 99999 a 00010), dilo en la opción y el "
        "consumo se calcula así, dicho en el estado. Los huecos "
        "no se inventan: un periodo largo queda con sus días y el "
        "aviso cuenta los periodos de más de 45 días. Fila sin "
        "contador, sin fecha válida o sin lectura válida va a la "
        "salida de error con su motivo.",
        "Contador de luz: 1.000 kWh el 1 de enero y 1.310 el 31: "
        "consumo 310 kWh en 30 días, 10,33 por día.",
        "🔌",
        1,
        [
            _parametro(
                "columnas_grupo",
                "Un contador para cada valor de…",
                "columnas",
                opcional=True,
                ayuda="Opcional. Por ejemplo el contador, el punto "
                "de suministro o la máquina: cada uno lleva su "
                "propia serie y una lectura nunca resta de otro. "
                "Vacío: toda la tabla es un solo contador.",
            ),
            _parametro(
                "columna_fecha",
                "Columna con la fecha de la lectura",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "texto"],
                ayuda="Cuándo se tomó cada lectura. La salida sale "
                "ordenada por esta fecha dentro de cada contador.",
            ),
            _parametro(
                "columna_lectura",
                "Columna con la lectura acumulada",
                "columna",
                tipos_columna=["entero", "numero"],
                ayuda="Lo que marca el contador en total: kWh "
                "acumulados, metros cúbicos, horas… El consumo es "
                "la diferencia entre lecturas seguidas.",
            ),
            _parametro(
                "si_baja",
                "Si una lectura es menor que la anterior",
                "seleccion",
                opciones=_opciones(
                    ("error", "es un error: a la salida de error con su motivo"),
                    ("reinicio", "se cambió el contador: empieza de cero"),
                    ("vuelta", "dio la vuelta a sus dígitos (99999 → 00010)"),
                ),
                por_defecto="error",
                ayuda="Un contador no baja solo. Error es lo seguro: "
                "la fila baja no entra y la siguiente resta de la "
                "última buena. Reinicio: el consumo del periodo es "
                "la lectura nueva entera. Vuelta: se suma lo que "
                "faltaba hasta el tope más la lectura nueva.",
            ),
            _parametro(
                "tope_contador",
                "Tope del contador si da la vuelta",
                "numero",
                por_defecto=99999,
                ayuda="Solo con la vuelta de dígitos: lo máximo que "
                "marca antes de volver a cero, por ejemplo 99999 "
                "en un contador de 5 dígitos o 9999,9 si lleva un "
                "decimal.",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "repetir_por_cada",
        "Operaciones",
        "Repetir pasos por cada…",
        "Monta una caja en el lienzo: los pasos que pongas dentro se "
        "hacen igual para cada cliente, portal u obra, y al final los "
        "resultados se juntan en una sola tabla. Cada tabla que entra "
        "en la caja se declara repartida por la columna (cada valor "
        "recibe solo sus filas) o compartida entera (una tabla de "
        "referencia igual para todos). Si un valor no puede completarse, "
        "los demás terminan y la caja avisa de que quedó parcial: nunca "
        "un resultado a medias disfrazado de bueno.",
        "Conciliar facturas y banco por cada cliente sin copiar los "
        "pasos 24 veces; o limpiar los leads igual por cada portal.",
        "↻",
        1,
        [
            _parametro(
                "columna",
                "Repetir por cada valor de…",
                "columna",
                ayuda="La columna que separa: cliente, portal, obra… "
                "Los pasos de dentro se hacen una vez por cada valor "
                "distinto y los resultados se juntan.",
            ),
            _parametro(
                "entradas",
                "Tablas que entran en la caja",
                "entradas_caja",
                ayuda="Cada tabla conectada a la caja: repartida (cada "
                "valor recibe solo sus filas) o compartida entera "
                "(referencia igual para todos), y a qué paso de dentro "
                "llega.",
            ),
            _parametro(
                "salida_desde",
                "El resultado de la caja sale de…",
                "salida_caja",
                ayuda="El paso de dentro cuyo resultado, juntado valor "
                "a valor, es la salida de la caja.",
            ),
        ],
        max_entradas=4,
    ),
    _accion(
        "crear_calendario",
        "Operaciones",
        "Crear un calendario",
        "Genera una tabla de calendario, una fila por día (por hora "
        "en el tarifario), entre las fechas que digas y con su "
        "procedencia en cada fila: nombre, ámbito, vigencia, fuente "
        "y versión. Tipos: laboral con tus festivos y cierres por "
        "tramo, turnos que se repiten con minutos planificados, "
        "periodos tarifarios P1–P6 como ejemplo ilustrativo no "
        "normativo, escolar por trimestres y ejercicio que no "
        "empieza en enero. No trae festivos de la casa ni fechas "
        "oficiales: los festivos los escribes tú o importas tu "
        "calendario como archivo y lo aplicas con «Aplicar un "
        "calendario». Lo que el calendario no dice no se supone: sin "
        "regla de días laborables declarada, un día queda sin "
        "comprobar, no laborable por defecto. Si dos festivos o "
        "tramos se solapan el mismo día, el aviso lo cuenta y la "
        "fila lleva ambos nombres.",
        "Festivos de tu localidad en 2027 para contar días laborables "
        "y ver qué vencimientos caen en festivo.",
        "📅",
        0,
        [
            _parametro(
                "nombre",
                "Nombre del calendario",
                "texto",
                por_defecto="Mi calendario",
                ayuda="Por ejemplo «Festivos de mi localidad 2027». "
                "Viaja en cada fila para saber qué calendario se aplicó.",
            ),
            _parametro(
                "ambito",
                "Ámbito (localidad, centro, convenio…)",
                "texto",
                por_defecto="",
                ayuda="A quién aplica: tu localidad, un centro, un convenio. Vacío si es general.",
            ),
            _parametro(
                "tipo_calendario",
                "Tipo de calendario",
                "seleccion",
                opciones=_opciones(
                    ("laboral", "laboral con festivos"),
                    ("turnos", "turnos que se repiten"),
                    ("tarifario", "periodos tarifarios P1–P6 (ejemplo ilustrativo)"),
                    ("escolar", "escolar por trimestres"),
                    ("ejercicio", "ejercicio que no empieza en enero"),
                ),
                por_defecto="laboral",
                ayuda="El tarifario y el escolar son estructuras de "
                "ejemplo: ajusta festivos y tramos a tu sitio antes "
                "de usarlos para decidir.",
            ),
            _parametro(
                "desde",
                "Desde (fecha)",
                "texto",
                por_defecto="",
                ayuda="Primera fecha del calendario, por ejemplo "
                "01/01/2027. Es también el inicio de su vigencia.",
            ),
            _parametro(
                "hasta",
                "Hasta (fecha)",
                "texto",
                por_defecto="",
                ayuda="Última fecha, por ejemplo 31/12/2027. Fuera de "
                "la vigencia, aplicar el calendario avisa de que esos "
                "días quedan sin comprobar.",
            ),
            _parametro(
                "dias_laborables",
                "Días laborables de la semana",
                "seleccion",
                opciones=_opciones(
                    ("lunes_viernes", "de lunes a viernes"),
                    ("lunes_sabado", "de lunes a sábado"),
                    ("todos", "todos los días"),
                    ("sin_declarar", "sin declarar (solo cuentan festivos y tramos)"),
                ),
                por_defecto="lunes_viernes",
                ayuda="La regla queda escrita aquí, no supuesta: si "
                "tu convenio trabaja el sábado, dilo. «Sin declarar» "
                "deja cada día sin comprobar salvo festivo o cierre.",
            ),
            _parametro(
                "festivos",
                "Festivos y tramos (uno por línea o separados por ;)",
                "texto",
                por_defecto="",
                ayuda="Por ejemplo: 01/01/2027 Año Nuevo; "
                "06/01/2027 Reyes; 01/08/2027..15/08/2027 Cierre de "
                "agosto. Un tramo se expande a una fila por día.",
            ),
            _parametro(
                "patron_turnos",
                "Patrón de turnos que se repite",
                "texto",
                por_defecto="mañana, mañana, tarde, tarde, noche, noche, descanso, descanso",
                ayuda="Solo en turnos: se repite desde la fecha de "
                "inicio. «Descanso» no es laborable; el resto sí.",
            ),
            _parametro(
                "minutos_turno",
                "Minutos de turno",
                "numero",
                por_defecto=480,
                ayuda="Solo en turnos: duración del turno para los "
                "minutos planificados del día (tiempo de planta).",
            ),
            _parametro(
                "minutos_descanso",
                "Minutos de descanso dentro del turno",
                "numero",
                por_defecto=30,
                ayuda="Se restan del turno: 480 − 30 = 450 minutos planificados por día trabajado.",
            ),
            _parametro(
                "inicio_ejercicio",
                "El ejercicio empieza el (día/mes)",
                "texto",
                por_defecto="01/07",
                ayuda="Solo en ejercicio: por ejemplo 01/07 si tu ejercicio va de julio a junio.",
            ),
            _parametro(
                "fuente",
                "Fuente de las fechas",
                "texto",
                por_defecto="",
                ayuda="De dónde salieron: «boletín de mi comunidad, "
                "consultado en enero» o «hoja de la asesoría». Vacío "
                "queda «sin fuente declarada» a la vista; nunca se "
                "llama oficial a lo que no lo declara.",
            ),
            _parametro(
                "version",
                "Versión del calendario",
                "texto",
                por_defecto="1",
                ayuda="Si corriges festivos, sube la versión: el "
                "flujo guardado dice qué versión aplicó.",
            ),
        ],
    ),
)
