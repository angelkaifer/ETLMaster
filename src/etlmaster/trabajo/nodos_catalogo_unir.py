"""Catálogo de acciones para unir y cruzar tablas."""


from .nodos_catalogo_base import (
    _accion,
    _opciones,
    _parametro,
)

_ACCIONES_UNIR: tuple[dict, ...] = (
    _accion(
        "unir_tablas",
        "Unir tablas",
        "Unir dos tablas",
        "Sirve para completar una tabla con datos que ya tienes en otra, "
        "sin teclearlos ni copiarlos a mano fila a fila. Ejemplo de una "
        "pyme: tu tabla de pedidos tiene pedido, cliente e importe —sabes "
        "cuánto es cada pedido, pero no cómo se llama el cliente ni su "
        "teléfono— y tu tabla de clientes tiene cliente, nombre y "
        "teléfono. Como cada pedido comparte una clave con tu tabla de "
        "clientes, el cliente (los mismos clientes, pedidos o fechas), "
        "la unión busca el cliente "
        "de cada pedido en la tabla de clientes y le añade su nombre y "
        "su teléfono a esa fila; si un teléfono cambia, lo cambias una "
        "vez en clientes y sale bien en todos sus pedidos. Es la unión "
        "que en SQL se llama JOIN, pero no necesitas saber SQL: solo "
        "decir qué columna coincide en las dos tablas y qué columnas de "
        "la otra quieres traer. Si un pedido no empareja con ningún "
        "cliente, depende de «Qué filas se quedan»: con «todas las de la "
        "principal» (la de partida) el pedido se queda y el nombre y el "
        "teléfono salen vacíos, para que veas que ese cliente falta en "
        "tu lista; con «solo las que coinciden en las dos» ese pedido no "
        "sale; con «todas las de las dos» se quedan también los clientes "
        "sin pedidos, con el pedido y el importe vacíos; y las opciones "
        "«solo las… sin coincidencia» dejan justo las filas que no "
        "emparejan, para cazarlas. Junta dos tablas por una o "
        "varias condiciones entre columnas: a cada fila de la principal "
        "le añade solo las columnas de la otra tabla que marques "
        "(puedes no marcar ninguna: el resultado es la principal con "
        "las filas emparejadas según la clave y el tipo de unión, sin "
        "columnas añadidas) de las filas "
        "que cumplan todas las condiciones, por ejemplo que la zona sea "
        "igual, el precio sea menor o igual que el presupuesto y las "
        "habitaciones sean mayor o igual que las pedidas. Cada pareja "
        "que cumple crea una fila. Los valores vacíos nunca emparejan. "
        "No sirve para juntar dos tablas totalmente distintas poniendo "
        "sus filas una debajo de otra: para eso está «Apilar tablas». "
        "En modo conciliar "
        "empareja uno a uno importes iguales, con el signo contrario o "
        "con el mismo signo según cómo vengan en cada tabla (o según un "
        "valor de la principal, por ejemplo «emitida» frente a "
        "«recibida»), con tolerancia de días y de céntimos, y añade la "
        "columna «está en». "
        "Si eliges una columna de grupo (por ejemplo el cliente), cada "
        "valor se concilia por separado y un importe nunca se cruza con "
        "otro grupo. "
        "Con «un cobro puede pagar varias facturas» el importe se "
        "reparte: una fila por asignación, con el estado del cobro, lo "
        "asignado y lo pendiente, también si el pago es parcial.",
        "Pedidos (pedido, cliente, importe) completados con el nombre y "
        "el teléfono de clientes (cliente, nombre, teléfono), uniendo "
        "por el cliente que comparten; o el banco contra la "
        "contabilidad en modo conciliar.",
        "⇋",
        2,
        [
            _parametro(
                "claves",
                "Condiciones que deben cumplirse todas",
                "claves",
                ayuda="Cada condición compara una columna de esta tabla "
                "con una de la otra: es igual a, es menor o igual que, "
                "es mayor o igual que, contiene… Deben cumplirse todas. "
                "Por ejemplo, para cruzar cartera y demanda: zona es "
                "igual a zona, precio es menor o igual que presupuesto "
                "y habitaciones es mayor o igual que habitaciones "
                "pedidas. Los valores vacíos nunca emparejan.",
            ),
            _parametro("clave_principal", "Clave en la tabla principal", "columna"),
            _parametro("clave_secundaria", "Clave en la otra tabla", "columna"),
            _parametro(
                "columnas_secundaria_a_anadir",
                "Columnas de la otra tabla que se añaden a la principal",
                "columnas",
                opcional=True,
                ayuda="Marca solo las que quieres añadir; las que no "
                "marques no salen. Si una marcada se llama igual que una "
                "de la principal, se añade con sufijo, por ejemplo "
                "«nombre (2)», para no pisarla. La columna de la otra "
                "tabla que compares por igualdad no se duplica aunque "
                "la marques: ya está representada por la columna de la "
                "principal con la que se compara. En modo conciliar no "
                "aplica: conciliar trae sus columnas como siempre.",
            ),
            _parametro(
                "modo",
                "Qué filas se quedan",
                "seleccion",
                opciones=_opciones(
                    ("conservar_todas_principal", "todas las de la principal"),
                    ("conservar_todas_secundaria", "todas las de la secundaria"),
                    ("conservar_todas_ambas", "todas las de las dos"),
                    ("solo_coinciden", "solo las que coinciden en las dos"),
                    (
                        "solo_sin_coincidencia_principal",
                        "solo las de la principal sin coincidencia",
                    ),
                    (
                        "solo_sin_coincidencia_secundaria",
                        "solo las de la secundaria sin coincidencia",
                    ),
                    ("conciliar", "conciliar (uno a uno por importe)"),
                ),
                por_defecto="conservar_todas_principal",
                ayuda="Qué pasa con las filas que no emparejan. Ejemplo: "
                "un pedido cuyo cliente no está en tu tabla de clientes. "
                "Con «todas las de la principal» el pedido se queda y el "
                "nombre y el teléfono salen vacíos; con «solo las que "
                "coinciden en las dos» ese pedido no sale; con «todas las "
                "de las dos» se quedan también los clientes sin pedidos. "
                "Las opciones «solo las… sin coincidencia» dejan justo "
                "las que no emparejan, para cazarlas.",
            ),
            _parametro(
                "conciliar",
                "Modo conciliar",
                "si_no",
                por_defecto=False,
                ayuda="Empareja por importe. Sin reparto, uno a uno: un "
                "cobro que paga varias facturas queda fuera.",
            ),
            _parametro(
                "reparto",
                "Un cobro puede pagar varias facturas y una factura "
                "puede pagarse en partes (conciliar)",
                "si_no",
                por_defecto=False,
                ayuda="Reparte el importe entre varias filas: un cobro "
                "de 620,00 puede pagar dos facturas de 500,00 y 120,00, "
                "y un cobro de 400,00 deja una factura de 500,00 pagada "
                "en parte, con 100,00 pendientes. Sale una fila por "
                "asignación, con «estado del cobro», «importe asignado» "
                "e «importe pendiente». Primero cuadran las parejas "
                "exactas y después se reparte por orden de fecha; si "
                "había varias formas de repartir, el aviso lo dice.",
            ),
            _parametro(
                "signo_importes",
                "Cómo vienen los importes (conciliar)",
                "seleccion",
                opciones=_opciones(
                    (
                        "contrario",
                        "con el signo contrario en la otra tabla (factura 500,00 y banco -500,00)",
                    ),
                    (
                        "mismo",
                        "con el mismo signo en las dos tablas (factura 500,00 y banco 500,00)",
                    ),
                    (
                        "segun_valor",
                        "según un valor de la principal (emitidas y recibidas en la misma tabla)",
                    ),
                ),
                por_defecto="contrario",
                ayuda="Cómo se comparan los importes. Banco contra "
                "contabilidad suele venir con el signo contrario; si en "
                "las dos tablas un cobro es positivo, elige el mismo "
                "signo. Si la principal mezcla facturas emitidas y "
                "recibidas con el total siempre positivo, elige según "
                "un valor y di qué valor va con el signo cambiado: no "
                "hacen falta columnas de signo ni calculadora.",
            ),
            _parametro(
                "columna_signo_principal",
                "Columna que dice el tipo (conciliar)",
                "columna",
                opcional=True,
                ayuda="Solo con «según un valor»: la columna de la "
                "principal que distingue, por ejemplo «tipo».",
            ),
            _parametro(
                "valor_signo_cambiado",
                "Valor que va con el signo cambiado (conciliar)",
                "texto",
                por_defecto="",
                ayuda="Solo con «según un valor»: el valor de esa "
                "columna cuyos importes se comparan con el signo "
                "cambiado, por ejemplo «emitida» (su total positivo "
                "cuadra con el cobro positivo del banco). Varios "
                "valores, separados por comas.",
            ),
            _parametro(
                "columna_importe_principal",
                "Importe en la principal (conciliar)",
                "columna",
            ),
            _parametro(
                "columna_importe_secundaria",
                "Importe en la secundaria (conciliar)",
                "columna",
            ),
            _parametro(
                "columna_fecha_principal",
                "Fecha en la principal (conciliar)",
                "columna",
            ),
            _parametro(
                "columna_fecha_secundaria",
                "Fecha en la secundaria (conciliar)",
                "columna",
            ),
            _parametro(
                "columna_grupo_principal",
                "Conciliar por separado para cada valor de… (principal)",
                "columna",
                opcional=True,
                ayuda="Opcional. Por ejemplo el cliente: cada cliente se "
                "concilia por separado y un importe de un cliente nunca "
                "se cruza con otro. Vacío: todas las filas juntas. Si lo "
                "eliges aquí, elige también la columna equivalente en la "
                "otra tabla.",
            ),
            _parametro(
                "columna_grupo_secundaria",
                "…y en la otra tabla (conciliar)",
                "columna",
                opcional=True,
                ayuda="La columna equivalente en la otra tabla, por "
                "ejemplo el cliente en el extracto del banco.",
            ),
            _parametro(
                "tolerancia_dias",
                "Tolerancia de días (conciliar)",
                "numero",
                por_defecto=0,
            ),
            _parametro(
                "tolerancia_centimos",
                "Tolerancia de céntimos (conciliar)",
                "numero",
                por_defecto=0,
            ),
            _parametro(
                "etiqueta_principal",
                "Etiqueta «está en» solo principal",
                "texto",
                por_defecto="principal",
            ),
            _parametro(
                "etiqueta_secundaria",
                "Etiqueta «está en» solo secundaria",
                "texto",
                por_defecto="secundaria",
            ),
            _parametro(
                "etiqueta_ambas",
                "Etiqueta «está en» en las dos",
                "texto",
                por_defecto="las dos",
            ),
        ],
    ),
    _accion(
        "buscar_en_otra",
        "Unir tablas",
        "Buscar en otra tabla",
        "Busca cada fila en otra tabla por una clave y trae las columnas "
        "que elijas de la primera fila que coincida, como BUSCARV: no "
        "multiplica filas.",
        "Traer el teléfono del cliente a cada pedido.",
        "⌕",
        2,
        [
            _parametro("clave_principal", "Clave en la tabla principal", "columna"),
            _parametro("clave_secundaria", "Clave en la otra tabla", "columna"),
            _parametro("columnas_a_traer", "Columnas a traer", "columnas"),
            _parametro(
                "si_no_encuentra",
                "Si no encuentra",
                "seleccion",
                opciones=_opciones(
                    ("vacio", "dejar vacío"),
                    ("cero", "poner 0 en las columnas de número"),
                    ("error", "mandar la fila a la salida de error"),
                ),
                por_defecto="vacio",
            ),
        ],
    ),
    _accion(
        "buscar_parecidos",
        "Unir tablas",
        "Buscar parecidos en otra tabla",
        "Propone la pareja más parecida de cada nombre o texto en la "
        "otra tabla, aunque venga con acentos, mayúsculas, abreviaturas "
        "o alguna letra cambiada: añade el candidato propuesto, su "
        "parecido en % y un estado («seguro», «revisar» o «sin "
        "pareja»). Nunca fusiona ni asigna en silencio: las columnas a "
        "traer solo se rellenan cuando el estado es «seguro»; si hay "
        "otro candidato casi igual de parecido, sale también para que "
        "decidas tú y las columnas traídas quedan vacías.",
        "Cruzar «J. GARCÍA LÓPEZ» del banco con «Juan García López» de clientes.",
        "≈",
        2,
        [
            _parametro(
                "columna_principal",
                "Nombre o texto en la tabla principal",
                "columna",
                tipos_columna=["texto", "email", "url"],
                ayuda="Por ejemplo el nombre tal como viene en el banco.",
            ),
            _parametro(
                "columna_secundaria",
                "Nombre o texto en la otra tabla",
                "columna",
                tipos_columna=["texto", "email", "url"],
                ayuda="Por ejemplo el nombre en tu tabla de clientes.",
            ),
            _parametro(
                "columnas_a_traer",
                "Columnas a traer solo si es seguro",
                "columnas",
                opcional=True,
                ayuda="Opcional. Solo se rellenan con estado «seguro»; "
                "en «revisar» y «sin pareja» quedan vacías para que "
                "nadie dé por buena una pareja dudosa.",
            ),
            _parametro(
                "umbral",
                "Parecido mínimo para proponer (%)",
                "numero",
                por_defecto=85,
                ayuda="85 es un buen punto de partida. Súbelo si "
                "propone parejas que no son; bájalo si se le escapan "
                "nombres muy abreviados. «Seguro» exige además 90 % o "
                "más y que ningún otro candidato quede cerca del mejor "
                "(a menos de 5 puntos, o por encima del 90 % a 10 "
                "puntos o menos).",
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "valor_vigente_fecha",
        "Unir tablas",
        "Traer el valor vigente en la fecha",
        "Trae de la otra tabla el valor que valía en la fecha de "
        "cada fila: por ejemplo, el precio que tenía un producto el "
        "día de cada pedido, aunque el precio cambiara a mitad de "
        "mes. Conecta primero la tabla de los hechos (pedidos, con "
        "su fecha y su clave) y después la de los valores con su "
        "vigencia: desde cuándo vale cada uno y, si la tienes, hasta "
        "cuándo (la salida de «Histórico de cambios» encaja tal "
        "cual, con su «válido desde» y su «válido hasta»). Sin fecha "
        "de fin, vale el último cambio anterior o del mismo día. "
        "Añade las columnas que elijas, «valor vigente desde» y un "
        "«estado vigencia» en llano. Si en esa fecha no valía "
        "ninguno, las columnas traídas quedan vacías y el aviso lo "
        "cuenta; si dos valores distintos valían a la vez, es un "
        "conflicto y no se elige ninguno en silencio. Puedes poner "
        "una antigüedad máxima: un valor que empezó a valer hace "
        "más días de los que digas no se trae, por si es un dato "
        "viejo que ya no debería aplicar.",
        "Cada pedido con el precio que valía el día del pedido.",
        "⧗",
        2,
        [
            _parametro(
                "claves_principal",
                "Clave en la tabla principal",
                "columnas",
                ayuda="Lo que identifica a cada uno en los hechos, "
                "por ejemplo el código de producto del pedido. "
                "Marca las mismas, en el mismo orden, en las dos "
                "tablas.",
            ),
            _parametro(
                "fecha_principal",
                "Fecha de cada fila",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
                ayuda="La fecha en la que quieres saber qué valía: "
                "por ejemplo la fecha del pedido.",
            ),
            _parametro(
                "claves_secundaria",
                "Clave en la tabla de vigencias",
                "columnas",
                ayuda="La misma clave en la otra tabla, en el mismo orden que en la principal.",
            ),
            _parametro(
                "vigencia_desde_secundaria",
                "Desde cuándo vale cada valor",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
                ayuda="Por ejemplo «válido desde» del histórico, o "
                "la fecha en la que cambió el precio.",
            ),
            _parametro(
                "vigencia_hasta_secundaria",
                "Hasta cuándo vale (si la tienes)",
                "columna",
                tipos_columna=["fecha", "fecha_hora"],
                opcional=True,
                etiqueta_vacia="Sin fecha de fin: vale hasta el siguiente cambio",
                ayuda="Opcional. Si la marcas, un valor solo vale "
                "entre su desde y su hasta (vacío = sigue "
                "vigente), como «válido hasta» del histórico. Si "
                "no la marcas, vale el último cambio anterior o "
                "del mismo día.",
            ),
            _parametro(
                "columnas_a_traer",
                "Columnas a traer",
                "columnas",
                ayuda="Lo que quieres traer del valor vigente, por ejemplo el precio o la tarifa.",
            ),
            _parametro(
                "antiguedad_maxima_dias",
                "Antigüedad máxima en días (opcional)",
                "numero",
                opcional=True,
                ayuda="Opcional. Vacío = sin límite. Si escribes "
                "90, un valor que empezó a valer más de 90 días "
                "antes de la fecha de la fila no se trae y el "
                "aviso lo cuenta como demasiado antiguo.",
            ),
        ],
    ),
    _accion(
        "filas_sin_pareja",
        "Unir tablas",
        "Filas sin pareja en la otra tabla",
        "Se queda solo con las filas que no tienen pareja en la otra "
        "tabla según las condiciones que elijas (por ejemplo, los "
        "clientes que no han pagado este mes o las facturas sin cobro "
        "en el banco). Es el «lo esperado que falta»: conecta primero "
        "la tabla de lo que esperas y después la de lo que ha llegado, "
        "y salen solo los que faltan, con sus columnas tal cual. Una "
        "clave vacía nunca tiene pareja, así que esas filas salen "
        "también y el aviso lo dice. Los espacios al principio y al "
        "final de la clave no cuentan; las mayúsculas sí.",
        "Clientes sin pago este mes, o pedidos sin factura.",
        "∅",
        2,
        [
            _parametro(
                "claves",
                "Condiciones para tener pareja (deben cumplirse todas)",
                "claves",
                ayuda="Una fila tiene pareja si alguna fila de la otra "
                "tabla cumple todas las condiciones con ella. Por "
                "ejemplo, cliente es igual a cliente y mes es igual a "
                "mes. Los valores vacíos nunca emparejan.",
            ),
            _parametro("clave_principal", "Clave en la tabla principal", "columna"),
            _parametro("clave_secundaria", "Clave en la otra tabla", "columna"),
            _parametro(
                "lado",
                "Qué filas quieres ver",
                "seleccion",
                opciones=_opciones(
                    (
                        "principal",
                        "las de la principal sin pareja en la otra tabla",
                    ),
                    (
                        "secundaria",
                        "las de la otra tabla sin pareja en la principal",
                    ),
                ),
                por_defecto="principal",
                ayuda="La principal es la primera tabla conectada. "
                "Para «lo esperado que falta», conecta primero lo "
                "esperado (clientes, o las combinaciones esperadas) y "
                "después lo que ha llegado (pagos).",
            ),
        ],
    ),
    _accion(
        "generar_esperadas",
        "Unir tablas",
        "Generar combinaciones esperadas",
        "Combina cada valor distinto de la primera tabla con cada "
        "valor distinto de la segunda: por ejemplo, cada cliente con "
        "cada mes, para saber qué pagos deberían llegar. Después "
        "cruza el resultado con lo que ha llegado usando «Filas sin "
        "pareja en la otra tabla» y salen los que faltan. Los valores "
        "repetidos cuentan una sola vez y las filas con la columna "
        "elegida vacía no generan combinación.",
        "Cada cliente × cada mes del trimestre, para ver quién no ha pagado qué mes.",
        "▦",
        2,
        [
            _parametro(
                "columnas_principal",
                "Columnas de la primera tabla",
                "columnas",
                ayuda="Por ejemplo el cliente. Cada combinación "
                "distinta de estas columnas entra una sola vez.",
            ),
            _parametro(
                "columnas_secundaria",
                "Columnas de la segunda tabla",
                "columnas",
                ayuda="Por ejemplo el mes. Se combina cada valor de "
                "la primera tabla con cada valor de esta.",
            ),
        ],
    ),
    _accion(
        "apilar",
        "Unir tablas",
        "Apilar tablas",
        "Pone las filas de dos o más tablas una debajo de otra, uniendo "
        "las columnas de todas: lo que una tabla no tenga queda vacío. "
        "Puede añadir una columna de origen que diga de qué tabla viene "
        "cada fila. Si la misma limpieza se repite por fuente (los leads "
        "de cada portal, por ejemplo), apila primero con columna de "
        "origen y limpia una sola vez sobre la tabla junta.",
        "Las ventas de enero, febrero y marzo en una sola tabla; o los "
        "leads de tres portales con su origen.",
        "☰",
        2,
        [
            _parametro(
                "columna_origen",
                "Añadir columna de origen",
                "si_no",
                por_defecto=False,
                ayuda="Dice de qué tabla viene cada fila.",
            ),
            _parametro(
                "origenes",
                "Nombres de origen",
                "origenes",
                ayuda="Un nombre por tabla, en orden: enero, febrero…",
            ),
            _parametro(
                "nombre_columna_origen",
                "Nombre de la columna de origen",
                "texto",
                por_defecto="origen",
            ),
        ],
        max_entradas=12,
    ),
    _accion(
        "mapear",
        "Unir tablas",
        "Volcar en otra tabla",
        "Vuelca una tabla en otra: la tabla de destino (segunda "
        "entrada) conserva sus filas tal cual y recibe debajo las "
        "filas volcadas de la tabla de origen (primera entrada), "
        "colocadas en las columnas de destino según el mapeo de "
        "columnas de este paso: eliges de qué columna de origen "
        "sale cada columna de destino (o un valor fijo, o vacío). "
        "El mapeo es una función dentro de este paso, no un paso "
        "«mapear» suelto. Las "
        "columnas de origen que no especifiques se descartan y no "
        "salen; las de destino sin asignación quedan vacías en las "
        "filas importadas. El formato que manda es el de destino, con "
        "sus columnas y sus tipos: una fila importada cuyo valor no "
        "encaje en el tipo de destino no pasa, va apartada y, al "
        "conectar a Salida o al ejecutar, el aviso pequeño ofrece "
        "Deshacer u Omitir; tras Omitir o cerrarse el aviso no queda "
        "rastro de ella en la salida. El resultado es la tabla de "
        "destino con sus filas más las volcadas. No confundir con "
        "«Unir dos tablas», que es el JOIN de SQL: añade valores de "
        "otra tabla que comparte clave con la principal.",
        "Pedidos nuevos volcados debajo de la tabla de pedidos de "
        "siempre, descartando las columnas que no se especifican.",
        "→",
        2,
        [
            _parametro(
                "asignaciones",
                "Mapeo de columnas: dónde va cada columna en las filas volcadas",
                "asignaciones",
                ayuda="Por cada columna de destino: de qué columna de "
                "origen sale en las filas importadas, un valor fijo o "
                "vacío. Las columnas de origen que no especifiques se "
                "descartan y las de destino sin asignación quedan "
                "vacías en las filas importadas. Las filas que ya "
                "tenía la tabla de destino se conservan tal cual.",
            )
        ],
    ),
    # --- Operaciones: Crear columnas (11) ---
)
