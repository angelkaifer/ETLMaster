"""Catálogo de recetas, código propio y acciones de cierre."""


from .codigo_python import PLANTILLA_CODIGO_PYTHON
from .nodos_catalogo_base import (
    _accion,
    _opciones,
    _parametro,
)

_ACCIONES_RECETAS_CODIGO: tuple[dict, ...] = (
    _accion(
        "aplicar_calendario",
        "Unir tablas",
        "Aplicar un calendario",
        "Cruza tus datos con una tabla de calendario (la de «Crear "
        "un calendario» o la tuya importada en CSV o Excel con una "
        "columna de fecha y, si las trae, nombre, tipo, es "
        "laborable, periodo y ámbito) y marca cada fila: si es "
        "laborable, el nombre y tipo del día y su periodo. Por "
        "defecto marca y no quita nada; excluir los no laborables "
        "es una opción y el aviso dice cuántas filas se excluyeron. "
        "Una fecha fuera del calendario queda «sin comprobar», "
        "nunca laborable por defecto, y el aviso cuenta los huecos "
        "de cobertura. Si el calendario se contradice ese día "
        "(dos capas o dos filas distintas), la fila sale marcada "
        "«conflicto en el calendario» y no se elige en silencio. "
        "Puedes desplazar la fecha al siguiente o anterior día "
        "laborable en una columna nueva, con la original intacta, "
        "y contar los días laborables entre dos fechas de la fila.",
        "Vencimientos que caen en festivo, días laborables de unas "
        "vacaciones o el periodo P1–P6 de cada hora de consumo.",
        "🗓",
        2,
        [
            _parametro(
                "columna",
                "Columna con la fecha en tus datos",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "texto"],
                ayuda="La fecha que se comprueba contra el calendario.",
            ),
            _parametro(
                "fecha_secundaria",
                "Columna de fecha en el calendario",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "texto"],
                opcional=True,
                etiqueta_vacia="La que se llame «fecha»",
                ayuda="Vacío: se usa la columna «fecha» del "
                "calendario. Si tu calendario importado la llama "
                "«día» o «festivo», elígela aquí.",
            ),
            _parametro(
                "ambito",
                "Aplicar solo el ámbito…",
                "texto",
                por_defecto="",
                ayuda="Si el calendario lleva varias localidades o "
                "centros en su columna «ámbito», escribe el tuyo. "
                "Vacío: se aplican todos y una contradicción entre "
                "ámbitos sale como conflicto.",
            ),
            _parametro(
                "modo",
                "Qué hacer con los días no laborables",
                "seleccion",
                opciones=_opciones(
                    ("marcar", "marcarlos y conservar todas las filas"),
                    ("excluir", "excluir las filas de días no laborables"),
                ),
                por_defecto="marcar",
                ayuda="Marcar es lo seguro: excluir esconde "
                "esperados. Lo sin comprobar nunca se excluye.",
            ),
            _parametro(
                "desplazar",
                "Si cae en no laborable, la fecha ajustada va…",
                "seleccion",
                opciones=_opciones(
                    ("no", "sin desplazar"),
                    ("siguiente", "al siguiente día laborable"),
                    ("anterior", "al anterior día laborable"),
                ),
                por_defecto="no",
                ayuda="Añade «fecha ajustada» sin tocar la original. "
                "Si el calendario no llega a un laborable, queda "
                "vacía y el aviso lo cuenta: nunca se inventa.",
            ),
            _parametro(
                "columna_hasta",
                "Contar días laborables hasta esta otra fecha",
                "columna",
                tipos_columna=["fecha", "fecha_hora", "texto"],
                opcional=True,
                etiqueta_vacia="Sin conteo entre fechas",
                ayuda="Por ejemplo vacaciones desde/hasta: añade "
                "los días laborables entre ambas, contando los dos "
                "extremos, y los días sin comprobar del rango.",
            ),
        ],
    ),
    _accion(
        "coste_receta_producto",
        "Operaciones",
        "Coste de una receta o producto",
        "Calcula el coste de un plato o producto sumando todo lo que "
        "cuelga de él: la primera tabla dice qué lleva cada cosa "
        "(padre, hijo y cantidad) y la segunda trae los artículos con "
        "su precio y su unidad. Una sub-receta se valora una vez y se "
        "cuenta en cada uso: si dos platos llevan la misma salsa, su "
        "coste entra en los dos. Si un semielaborado tiene precio de "
        "compra y también receta, eliges cuál manda; nunca se suman "
        "los dos. Ingrediente sin precio: el coste sale parcial y "
        "declarado, nunca como total bueno. Un ciclo («la salsa se "
        "contiene a sí misma») va a la salida de error con su camino.",
        "Coste del plato de pasta con su salsa: 1,86 € de ingredientes.",
        "🍳",
        2,
        [
            _parametro("columna_padre", "Columna del producto o plato", "columna"),
            _parametro("columna_hijo", "Columna del ingrediente o componente", "columna"),
            _parametro(
                "columna_cantidad",
                "Columna de la cantidad por unidad",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="1 por cada uso",
                ayuda="Cuánto ingrediente lleva una unidad del plato, "
                "por ejemplo 0,12 kg de pasta por plato.",
            ),
            _parametro(
                "columna_unidad",
                "Columna de la unidad de esa cantidad",
                "columna",
                tipos_columna=["texto"],
                opcional=True,
                etiqueta_vacia="Sin unidad declarada",
                ayuda="kg, g, l, ml… Si la receta va en gramos y el "
                "precio en kilos, se convierte; mezclar sin declarar, "
                "a error.",
            ),
            _parametro(
                "columna_merma",
                "Columna de la merma (%)",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje", "texto"],
                opcional=True,
                etiqueta_vacia="Sin merma",
                ayuda="Lo que se pierde al preparar: con 20 % de "
                "merma, para 0,8 kg útiles hay que tener 1 kg. "
                "Declarada, nunca escondida en la cantidad.",
            ),
            _parametro(
                "columna_articulo_secundaria",
                "Columna del artículo en la tabla de precios",
                "columna",
            ),
            _parametro(
                "columna_precio_secundaria",
                "Columna del precio de compra",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="Sin precios (solo receta)",
                ayuda="Precio por unidad. Vacío en un semielaborado que se fabrica con su receta.",
            ),
            _parametro(
                "columna_unidad_secundaria",
                "Columna de la unidad del artículo",
                "columna",
                tipos_columna=["texto"],
                opcional=True,
                etiqueta_vacia="Sin unidad declarada",
                ayuda="La unidad en la que van el precio y la salida "
                "de la receta: la salsa se hace por litro, el queso "
                "se compra por kilo.",
            ),
            _parametro(
                "columna_coste_propio_secundaria",
                "Columna del coste propio por unidad",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="Sin coste propio",
                ayuda="Mano de obra o coste añadido de fabricar una "
                "unidad, declarado aparte de los ingredientes.",
            ),
            _parametro(
                "que_manda",
                "Si algo tiene precio y también receta, manda…",
                "seleccion",
                opciones=_opciones(
                    ("calculado", "la receta (coste calculado)"),
                    ("comprado", "el precio de compra"),
                ),
                por_defecto="calculado",
                ayuda="Sumar los dos sería contar dos veces lo mismo.",
            ),
            _parametro(
                "alcance",
                "Calcular el coste de…",
                "seleccion",
                opciones=_opciones(
                    ("productos", "los productos finales"),
                    ("todos", "todo, también las sub-recetas"),
                ),
                por_defecto="productos",
            ),
            _parametro(
                "profundidad_maxima",
                "Profundidad máxima (niveles)",
                "numero",
                por_defecto=20,
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "necesidades_fabricar_comprar",
        "Operaciones",
        "Calcular necesidades de fabricación y compra",
        "Explota la lista de materiales de un pedido hasta la última "
        "pieza: la primera tabla dice qué lleva cada producto y la "
        "segunda trae los artículos con su almacén. Lo que se repite "
        "se suma por cada uso (50 bicicletas piden 100 ruedas y "
        "3.600 radios), el almacén descuenta en cada nivel —si ya "
        "hay ruedas hechas, sus piezas solo se piden por las que "
        "faltan fabricar— y sale necesidad bruta, en almacén y a "
        "comprar. Es explosión de necesidades, no planificación: sin "
        "plazos de entrega, capacidad ni lote mínimo.",
        "Fabricar 50 bicicletas: a comprar 30 llantas y 38 cuadros.",
        "🏭",
        2,
        [
            _parametro("producto", "Producto del pedido", "texto", por_defecto=""),
            _parametro(
                "cantidad_pedida",
                "Cantidad pedida",
                "numero",
                por_defecto=1,
            ),
            _parametro(
                "unidad_pedida",
                "Unidad del pedido",
                "texto",
                por_defecto="",
                ayuda="Vacío: la unidad del artículo. Escríbela si "
                "pides en otra, por ejemplo docenas.",
            ),
            _parametro("columna_padre", "Columna del producto", "columna"),
            _parametro("columna_hijo", "Columna del componente", "columna"),
            _parametro(
                "columna_cantidad",
                "Columna de la cantidad por unidad",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="1 por cada uso",
            ),
            _parametro(
                "columna_unidad",
                "Columna de la unidad de esa cantidad",
                "columna",
                tipos_columna=["texto"],
                opcional=True,
                etiqueta_vacia="Sin unidad declarada",
            ),
            _parametro(
                "columna_merma",
                "Columna de la merma o desperdicio (%)",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje", "texto"],
                opcional=True,
                etiqueta_vacia="Sin merma",
            ),
            _parametro(
                "columna_articulo_secundaria",
                "Columna del artículo en la tabla de almacén",
                "columna",
            ),
            _parametro(
                "columna_almacen_secundaria",
                "Columna de existencias en almacén",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="Sin almacén (todo a comprar)",
            ),
            _parametro(
                "columna_unidad_secundaria",
                "Columna de la unidad del artículo",
                "columna",
                tipos_columna=["texto"],
                opcional=True,
                etiqueta_vacia="Sin unidad declarada",
            ),
            _parametro(
                "columna_precio_secundaria",
                "Columna del precio (para valorar lo que falta)",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="Sin valorar",
            ),
            _parametro(
                "descontar_almacen",
                "Descontar el almacén en cada nivel",
                "seleccion",
                opciones=_opciones(
                    ("si", "sí: lo que ya hay no se fabrica ni se compra"),
                    ("no", "no: necesidad bruta de todo"),
                ),
                por_defecto="si",
            ),
            _parametro(
                "alcance",
                "Enseñar…",
                "seleccion",
                opciones=_opciones(
                    ("compradas", "solo las piezas a comprar"),
                    ("todo", "todo, también lo que se fabrica"),
                ),
                por_defecto="compradas",
            ),
            _parametro(
                "profundidad_maxima",
                "Profundidad máxima (niveles)",
                "numero",
                por_defecto=20,
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    _accion(
        "organigrama_categorias",
        "Operaciones",
        "Organigrama y categorías",
        "De una tabla de personas con su jefe (o categorías con su "
        "categoría madre) saca la ruta completa («Dirección › Ventas "
        "› Comercial 1»), el nivel, cuántos dependen de cada uno "
        "directamente y en total, y la suma de lo que cuelga: el "
        "coste del equipo o las ventas de la categoría con sus "
        "subcategorías. Quien tiene un jefe que no está en la tabla "
        "queda marcado como huérfano, sin inventar una raíz; quien "
        "aparece dos veces con dos jefes va a error, no se elige un "
        "jefe en silencio; un ciclo de jefes va a error con su camino.",
        "Equipo de Ventas: 9.900 €/mes con sus dos comerciales.",
        "🌳",
        1,
        [
            _parametro("columna_nombre", "Columna de la persona o categoría", "columna"),
            _parametro(
                "columna_padre",
                "Columna de quién depende (jefe o categoría madre)",
                "columna",
                ayuda="Vacío en quien no depende de nadie: la raíz.",
            ),
            _parametro(
                "columna_valor",
                "Columna a sumar de lo que cuelga",
                "columna",
                tipos_columna=["entero", "numero", "texto"],
                opcional=True,
                etiqueta_vacia="Sin suma (solo ruta y conteos)",
                ayuda="Coste mensual de cada persona, ventas de cada categoría…",
            ),
            _parametro(
                "suma_incluye_propio",
                "La suma incluye…",
                "seleccion",
                opciones=_opciones(
                    ("si", "a la persona y a todo su equipo"),
                    ("no", "solo a los que cuelgan de ella"),
                ),
                por_defecto="si",
            ),
            _parametro(
                "profundidad_maxima",
                "Profundidad máxima (niveles)",
                "numero",
                por_defecto=20,
            ),
        ],
        # Trasladada al banco R (resumir/detectar): fuera del menú de
        # Trabajo; el nodo guardado sigue ejecutando igual.
        retirada=True,
    ),
    # --- Operaciones: Avanzado (1) ---
    _accion(
        "mi_codigo_python",
        "Operaciones",
        "Mi código Python",
        "Paso avanzado: escribe tu transformación en Python con pandas. "
        "Contrato estricto: entra una "
        "tabla en «datos» (un DataFrame, con «pd» y «np» cargados) y "
        "sale una tabla en «resultado» (otro DataFrame). Sin archivos, "
        "sin red y sin sistema operativo: el código corre en un proceso "
        "aislado con límites de tiempo y memoria, y si falla, el error "
        "queda en este paso y el resto del flujo sigue igual. Las "
        "cuentas dicen cuántas filas entraron, cuántas salieron y "
        "cuántas quedaron apartadas.",
        '«resultado = datos[datos["importe"] > 100]» se queda con las '
        "filas de importe mayor que 100.",
        "Py",
        1,
        [
            _parametro(
                "codigo",
                "Tu código Python (con pandas)",
                "codigo",
                por_defecto=PLANTILLA_CODIGO_PYTHON,
                ayuda="Entra «datos» y debe salir «resultado», una tabla. "
                "Sin archivos, red ni sistema; solo pandas, numpy y "
                "módulos seguros. La previa no corre al teclear: pulsa "
                "«Probar mi código con la muestra».",
            )
        ],
        avanzado=True,
    ),
    # --- Retiradas: fuera del menú, ejecutables para flujos guardados ---
    _accion(
        "eliminar_filas",
        "Limpiar",
        "Eliminar filas",
        "Quita las filas que digas por su número, contando desde 1 en el orden actual.",
        "Eliminar «2, 3» quita la segunda y la tercera fila.",
        "✕",
        1,
        [
            _parametro(
                "filas",
                "Filas a eliminar",
                "texto",
                ayuda="Números de fila separados por comas, por ejemplo: 2, 3.",
            )
        ],
        retirada=True,
    ),
    _accion(
        "quitar_espacios_dobles",
        "Limpiar",
        "Quitar espacios dobles",
        "Deja un solo espacio entre palabras en una columna.",
        "«Ana  Torres» pasa a «Ana Torres».",
        "␣",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"])],
        retirada=True,
    ),
    _accion(
        "minusculas",
        "Limpiar",
        "Pasar a minúsculas",
        "Pasa los textos de una columna a minúsculas.",
        "«JUAN@EJEMPLO.COM» pasa a «juan@ejemplo.com».",
        "aa",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["texto", "email", "url"])],
        retirada=True,
    ),
    _accion(
        "extraer_anno",
        "Operaciones",
        "Quedarse con el año",
        "De una fecha saca solo el año y lo deja en la misma columna.",
        "«2026-01-05» pasa a 2026.",
        "🗓",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["fecha", "fecha_hora"])],
        retirada=True,
    ),
    _accion(
        "extraer_mes",
        "Operaciones",
        "Quedarse con el mes",
        "De una fecha saca solo el mes (1 a 12) y lo deja en la misma columna.",
        "«2026-01-05» pasa a 1.",
        "🗓",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["fecha", "fecha_hora"])],
        retirada=True,
    ),
    _accion(
        "extraer_dia",
        "Operaciones",
        "Quedarse con el día",
        "De una fecha saca solo el día (1 a 31) y lo deja en la misma columna.",
        "«2026-01-05» pasa a 5.",
        "🗓",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["fecha", "fecha_hora"])],
        retirada=True,
    ),
    _accion(
        "anadir_id",
        "Operaciones",
        "Añadir Id",
        "Añade una columna de identificador 1, 2, 3… como primera columna.",
        "Cada fila con su número único empezando en 1.",
        "#",
        1,
        [_parametro("nombre", "Nombre de la columna", "texto", por_defecto="id")],
        retirada=True,
    ),
    _accion(
        "anadir_numero_fila",
        "Operaciones",
        "Añadir número de fila",
        "Añade el número de fila 1, 2, 3… como última columna.",
        "Para saber en qué posición venía cada fila.",
        "№",
        1,
        [_parametro("nombre", "Nombre de la columna", "texto", por_defecto="nº de fila")],
        retirada=True,
    ),
    _accion(
        "absoluto",
        "Operaciones",
        "Valor absoluto",
        "Quita el signo a los números de una columna.",
        "«-5» pasa a 5.",
        "|x|",
        1,
        [
            _parametro(
                "columna",
                "Columna",
                "columna",
                tipos_columna=["entero", "numero", "porcentaje", "duracion"],
            )
        ],
        retirada=True,
    ),
    _accion(
        "invertir",
        "Operaciones",
        "Invertir sí/no",
        "Cambia sí por no y no por sí en una columna.",
        "«sí» pasa a «no».",
        "⇄",
        1,
        [_parametro("columna", "Columna", "columna", tipos_columna=["si_no"])],
        retirada=True,
    ),
    _accion(
        "columna_por_ejemplos",
        "Operaciones",
        "Columna por ejemplos",
        "Crea una columna nueva a partir de 2 o 3 ejemplos de cómo la quieres: "
        "la app deduce la transformación y la aplica a todas las filas. "
        "Si no puede deducirla con seguridad, lo dice y no inventa nada.",
        "Escribes «LUCÍA FERNÁNDEZ» para la primera fila y deduce poner «nombre» en mayúsculas.",
        "✎",
        1,
        [
            _parametro("nueva_columna", "Nombre de la columna nueva", "texto", por_defecto="nueva"),
            _parametro(
                "ejemplos",
                "Ejemplos",
                "ejemplos",
                ayuda="Qué quieres ver en las primeras filas.",
            ),
        ],
        retirada=True,
    ),
)
