"""Catálogo completo de acciones: menú, búsqueda por id y migración."""

import copy

from .nodos_catalogo_calculo import _ACCIONES_CALCULO
from .nodos_catalogo_limpiar import _ACCIONES_LIMPIAR
from .nodos_catalogo_operaciones import _ACCIONES_OPERACIONES
from .nodos_catalogo_recetas_codigo import _ACCIONES_RECETAS_CODIGO
from .nodos_catalogo_unir import _ACCIONES_UNIR
from .nodos_resultado import GRUPOS

_CATALOGO: tuple[dict, ...] = (
    _ACCIONES_LIMPIAR
    + _ACCIONES_UNIR
    + _ACCIONES_OPERACIONES
    + _ACCIONES_CALCULO
    + _ACCIONES_RECETAS_CODIGO
)


# Subgrupo de cada acción dentro de su grupo, para las columnas del panel
# superior. Solo presentación: no cambia qué hace cada
# acción ni su posición en el catálogo.
_SUBGRUPOS: dict[str, str] = {
    # Limpiar
    "filtrar": "Filas",
    "quitar_duplicados": "Filas",
    "quitar_filas_vacias": "Filas",
    "quitar_filas_con_celdas_vacias": "Filas",
    "quitar_filas_con_errores": "Filas",
    "eliminar_filas": "Filas",
    "cambiar_tipo": "Valores",
    "rellenar_vacios": "Valores",
    "comprobar_datos": "Valores",
    "comprobar_calidad": "Valores",
    "recortar_espacios": "Texto",
    "buscar_reemplazar": "Texto",
    "modificar_unico_valor": "Valores",
    "ver_filas_con_errores": "Filas",
    "mayusculas": "Texto",
    "quitar_acentos": "Texto",
    "quitar_espacios_dobles": "Texto",
    "minusculas": "Texto",
    # Unir tablas
    "unir_tablas": "Tablas",
    "buscar_en_otra": "Tablas",
    "buscar_parecidos": "Tablas",
    "valor_vigente_fecha": "Tablas",
    "filas_sin_pareja": "Tablas",
    "generar_esperadas": "Tablas",
    "apilar": "Tablas",
    "mapear": "Tablas",
    # Operaciones
    "calculadora": "Crear columnas",
    "columna_segun_condicion": "Crear columnas",
    "columna_valor_fijo": "Crear columnas",
    "unir_columnas": "Crear columnas",
    "dividir_columna": "Crear columnas",
    "parte_texto": "Crear columnas",
    "sacar_parte_fecha": "Crear columnas",
    "calcular_fechas": "Crear columnas",
    "modificar_valor": "Crear columnas",
    "redondear": "Crear columnas",
    "numerar_filas": "Crear columnas",
    "extraer_anno": "Crear columnas",
    "extraer_mes": "Crear columnas",
    "extraer_dia": "Crear columnas",
    "anadir_id": "Crear columnas",
    "anadir_numero_fila": "Crear columnas",
    "absoluto": "Crear columnas",
    "invertir": "Crear columnas",
    "columna_por_ejemplos": "Crear columnas",
    "seleccionar_renombrar": "Dar forma",
    "eliminar_columna": "Dar forma",
    "ordenar": "Dar forma",
    "columnas_a_filas": "Dar forma",
    "filas_a_columnas": "Dar forma",
    "tomar_muestra": "Dar forma",
    "duplicar_tabla": "Dar forma",
    "agrupar_resumir": "Resumir",
    "historico_cambios": "Resumir",
    "detectar_solapes": "Resumir",
    "repartir_total": "Resumir",
    "acumulado_media_movil": "Resumir",
    "ultima_fila_grupo": "Resumir",
    "comparar_cantidades": "Resumir",
    "vencimientos_caducidades": "Resumir",
    "consumo_entre_lecturas": "Resumir",
    "repetir_por_cada": "Resumir",
    "convertir_unidades": "Crear columnas",
    "crear_calendario": "Resumir",
    "aplicar_calendario": "Tablas",
    "coste_receta_producto": "Recetas y jerarquías",
    "necesidades_fabricar_comprar": "Recetas y jerarquías",
    "organigrama_categorias": "Recetas y jerarquías",
    "mi_codigo_python": "Avanzado",
}

# Palabras con las que la gente busca cada acción sin saber su nombre
# Lenguaje de tarea, de Excel y nombres antiguos. El
# buscador del panel superior las usa y dice con cuál ha coincidido.
_SINONIMOS: dict[str, tuple[str, ...]] = {
    "repetir_por_cada": (
        "repetir",
        "por cada cliente",
        "por cada portal",
        "por cada obra",
        "caja",
        "repetir pasos",
        "mismo paso para cada",
    ),
    "filtrar": ("quedarme con", "condicion", "solo las que", "filtro", "vencidas"),
    "quitar_duplicados": ("duplicados", "repetidos", "unicos"),
    "quitar_filas_vacias": ("filas vacias", "en blanco"),
    "quitar_filas_con_celdas_vacias": (
        "incompletas",
        "celdas vacias",
        "huecos",
        "quitar filas con celdas vacias",
    ),
    "cambiar_tipo": (
        "convertir",
        "pasar a numero",
        "pasar a fecha",
        "tipo",
        "duracion",
        "horas",
        "minutos",
    ),
    "recortar_espacios": (
        "espacios",
        "limpiar espacios",
        "trim",
        "recortar espacios",
        "espacios dobles",
    ),
    "buscar_reemplazar": ("sustituir", "reemplazar", "cambiar texto"),
    "ver_filas_con_errores": (
        "errores",
        "filas con errores",
        "ver errores",
        "write to log",
        "no hace nada",
        "error handling",
        "dirigir errores",
        "exportar errores",
        "motivo del error",
    ),
    "modificar_unico_valor": (
        "cambiar valores",
        "modificar un unico valor",
        "modificar un valor",
        "cambiar un valor",
        "un unico valor",
        "una sola celda",
        "corregir una celda",
        "editar una celda",
        "corregir un dato",
        "cambiar una fila",
        "modificar",
    ),
    "rellenar_vacios": ("rellenar huecos", "vacios", "completar"),
    "mayusculas": (
        "capitalizar",
        "mayusculas",
        "minusculas",
        "titulo",
        "nompropio",
        "proper",
        "pasar a mayusculas",
        "pasar a minusculas",
    ),
    "quitar_acentos": ("tildes", "acentos", "diacriticos"),
    "quitar_filas_con_errores": ("errores", "apartar errores", "no encajan"),
    "comprobar_calidad": (
        "calidad",
        "reglas de negocio",
        "reglas de calidad",
        "data validator",
        "obligatorio",
        "rango",
        "valores permitidos",
        "patron",
        "motivo",
        "severidad",
    ),
    "unir_tablas": (
        "cruzar",
        "join",
        "relacionar",
        "unir",
        "conciliar",
        "conciliacion",
        "banco",
        "rangos",
        "presupuesto",
        "cartera demanda",
        "elegir columnas de la otra tabla",
        "columnas que se añaden",
    ),
    "buscar_en_otra": ("buscarv", "vlookup", "buscarx", "traer", "buscar", "unir"),
    "buscar_parecidos": (
        "parecidos",
        "nombres parecidos",
        "casi igual",
        "fuzzy",
        "matching",
        "duplicados parecidos",
        "mismo cliente",
        "errores de nombre",
        "abreviaturas",
    ),
    "valor_vigente_fecha": (
        "vigente en la fecha",
        "precio vigente",
        "tarifa vigente",
        "precio de entonces",
        "valor en esa fecha",
        "as of",
        "asof",
        "precio historico",
        "que valia",
    ),
    "filas_sin_pareja": (
        "sin pareja",
        "sin coincidencia",
        "lo que falta",
        "esperado que falta",
        "quien no ha pagado",
        "sin pago",
        "anti join",
        "antijoin",
        "no estan en",
        "faltantes",
    ),
    "generar_esperadas": (
        "esperadas",
        "combinaciones",
        "cada cliente cada mes",
        "cliente por mes",
        "lo que deberia llegar",
        "generar filas",
    ),
    "apilar": (
        "juntar meses",
        "juntar",
        "una debajo de otra",
        "unir",
        "apilar tablas",
        "apilar varias tablas",
    ),
    "mapear": (
        "volcar en otra tabla",
        "volcar",
        "volcar filas",
        "añadir filas a otra tabla",
        "anadir filas",
        "importar filas a otra tabla",
        "mapear tabla",
        "mapear",
        "mapeo de columnas",
        "encajar",
        "adaptar esquema",
        "viajera",
        "receptora",
        "formato destino",
        "descartar columnas no especificadas",
    ),
    "calculadora": ("iva", "calcular", "formula", "porcentaje", "sumar columnas", "abs", "signo"),
    "columna_segun_condicion": (
        "si",
        "condicion",
        "clasificar",
        "vencida",
        "segun",
        "estado",
        "si entonces",
    ),
    "columna_valor_fijo": ("constante", "valor fijo", "fijo", "mes", "columna nueva"),
    "unir_columnas": ("juntar columnas", "concatenar", "pegar columnas", "unir dos columnas"),
    "dividir_columna": ("separar", "partir", "dividir", "dividir una columna en dos"),
    "parte_texto": (
        "trozo",
        "parte del texto",
        "izquierda",
        "derecha",
        "antes de",
        "despues de",
        "dominio",
        "serie",
        "extraer texto",
    ),
    "sacar_parte_fecha": ("año", "mes", "dia", "trimestre", "fecha", "quedarse con el año"),
    "calcular_fechas": (
        "vencimiento",
        "dias",
        "sumar dias",
        "diferencia de fechas",
        "fin de mes",
        "plazo",
        "calcular fechas",
    ),
    "modificar_valor": (
        "modificar valor",
        "operar con dos valores",
        "sumar dos celdas",
        "sumar celdas",
        "valor de una fila",
        "celda destino",
        "porcentaje de cambio",
        "dias entre dos celdas",
        "unir dos textos",
        "total en una fila",
        "rellenar una celda calculando",
    ),
    "redondear": ("decimales", "redondeo"),
    "numerar_filas": ("numerar", "numero de fila", "identificador", "clave", "id", "añadir id"),
    "seleccionar_renombrar": (
        "renombrar",
        "elegir columnas",
        "quedarse con columnas",
        "reordenar",
    ),
    "eliminar_columna": (
        "eliminar columnas",
        "eliminar varias columnas",
        "eliminar una columna",
        "eliminar columna",
        "borrar una columna",
        "borrar columna",
        "quitar una columna",
        "quitar columna",
        "suprimir columna",
        "drop column",
    ),
    "ordenar": ("clasificar", "de mayor a menor", "de menor a mayor", "orden"),
    "columnas_a_filas": ("despivotar", "unpivot", "meses a filas", "columnas a filas"),
    "filas_a_columnas": ("pivotar", "tabla dinamica", "pivot", "filas a columnas"),
    "tomar_muestra": ("muestra", "probar con pocos", "primeras filas", "tomar una muestra"),
    "duplicar_tabla": ("copiar tabla", "rama", "duplicar"),
    # Solo la agrupación clásica: la media, la mediana, los
    # percentiles y los porcentajes viven en el banco R, en
    # «Agrupar y resumir con cálculo», y no se ofrecen desde Trabajo.
    "agrupar_resumir": (
        "total por",
        "sumar por",
        "resumen",
        "agrupar",
        "distintos",
    ),
    "historico_cambios": (
        "historico",
        "scd2",
        "versiones",
        "vigente",
        "valido desde",
        "cambios en el tiempo",
        "fotos mensuales",
        "como era antes",
    ),
    "detectar_solapes": (
        "solapes",
        "solapados",
        "se pisan",
        "doble reserva",
        "turnos solapados",
        "reservas a la vez",
        "conflictos de horario",
        "intervalos",
        "overlap",
    ),
    "repartir_total": (
        "prorrateo",
        "prorratear",
        "repartir",
        "reparto proporcional",
        "repartir un coste",
        "coste comun",
        "segun el peso",
        "proporcional",
        "asignar coste",
    ),
    "acumulado_media_movil": (
        "acumulado",
        "media movil",
        "suma movil",
        "ventana movil",
        "ultimos meses",
        "ultimos dias",
        "tendencia",
        "variacion",
        "serie temporal",
        "rolling",
        "running total",
    ),
    "ultima_fila_grupo": (
        "ultima fila",
        "ultimo registro",
        "ultimo por grupo",
        "ultimo de cada",
        "primera fila",
        "primer registro",
        "mas reciente",
        "foto mas reciente",
        "ultimo pedido",
        "una fila por grupo",
        "una por cliente",
        "quedarse con la ultima",
        "latest per group",
    ),
    "comparar_cantidades": (
        "arqueo",
        "caja diaria",
        "tolerancia redondeo",
        "diferencia de redondeo",
        "cuadra",
        "no cuadra",
        "esperado contra real",
        "comparar cantidades",
        "descuadre",
    ),
    "convertir_unidades": (
        "unidades",
        "gramos a kilos",
        "kilos a gramos",
        "litros",
        "metros cubicos",
        "hectareas",
        "kilovatios",
        "kwh",
        "cajas a unidades",
        "docenas",
        "pasar a kilos",
        "conversion de unidades",
    ),
    "vencimientos_caducidades": (
        "caducidad",
        "caducidades",
        "vencimientos",
        "vence",
        "vencido",
        "caducado",
        "renovacion",
        "renovar",
        "alerta vencimiento",
        "documentos caducados",
        "expiry",
    ),
    "consumo_entre_lecturas": (
        "consumo",
        "contador",
        "lecturas",
        "kwh",
        "consumo entre lecturas",
        "lectura acumulada",
        "reinicio contador",
        "vuelta contador",
    ),
    "crear_calendario": (
        "calendario",
        "festivos",
        "dias laborables",
        "laborables",
        "turnos",
        "tarifario",
        "periodo tarifario",
        "p1",
        "p6",
        "escolar",
        "trimestre escolar",
        "ejercicio",
        "crear calendario",
    ),
    "aplicar_calendario": (
        "calendario",
        "festivos",
        "dias laborables",
        "es laborable",
        "aplicar calendario",
        "periodo",
        "desplazar vencimiento",
    ),
    "coste_receta_producto": (
        "escandallo",
        "food cost",
        "coste plato",
        "coste receta",
        "receta",
        "ingredientes",
        "bom",
        "coste producto",
        "merma",
    ),
    "necesidades_fabricar_comprar": (
        "necesidades",
        "mrp",
        "que compro",
        "explosion",
        "lista de materiales",
        "bom",
        "fabricar",
        "a comprar",
        "almacen",
    ),
    "organigrama_categorias": (
        "organigrama",
        "jefe",
        "categorias",
        "depende de",
        "jerarquia",
        "subordinados",
        "equipo",
        "ruta",
    ),
    "mi_codigo_python": (
        "python",
        "pandas",
        "codigo",
        "script",
        "programar",
        "avanzado",
        "dataframe",
    ),
    "eliminar_filas": ("borrar filas", "quitar filas por numero"),
    "quitar_espacios_dobles": ("espacios dobles", "limpiar espacios"),
    "minusculas": ("capitalizar", "minusculas"),
    "extraer_anno": ("año", "fecha", "trimestre"),
    "extraer_mes": ("mes", "fecha", "trimestre"),
    "extraer_dia": ("dia", "fecha"),
    "anadir_id": ("identificador", "clave", "id"),
    "anadir_numero_fila": ("numerar", "numero de fila"),
    "comprobar_datos": (
        "dni",
        "nif",
        "nie",
        "cif",
        "iban",
        "correo",
        "telefono",
        "formato",
        "tipo de dato",
        "validar documento",
    ),
    "absoluto": ("signo", "positivo", "valor absoluto"),
    "invertir": ("si no", "invertir", "contrario"),
    "columna_por_ejemplos": ("ejemplos", "deducir"),
}

for _accion_catalogo in _CATALOGO:
    _accion_catalogo["subgrupo"] = _SUBGRUPOS.get(_accion_catalogo["id"], "")
    _accion_catalogo["sinonimos"] = list(_SINONIMOS.get(_accion_catalogo["id"], ()))

_POR_ID = {accion["id"]: accion for accion in _CATALOGO}


def catalogo_menu() -> list[dict]:
    """Catálogo agrupado para el menú, en orden de grupos.

    Returns:
        Lista de ``{"grupo": nombre, "acciones": [acción, ...]}`` con los
        grupos Limpiar, Unir tablas y Operaciones y solo las acciones no
        retiradas (copias: mutarlas no afecta al catálogo).
    """
    return [
        {
            "grupo": grupo,
            "acciones": [
                copy.deepcopy(accion)
                for accion in _CATALOGO
                if accion["grupo"] == grupo and not accion["retirada"]
            ],
        }
        for grupo in GRUPOS
    ]


def accion_por_id(id_: str) -> dict:
    """Acción del catálogo por su id.

    Args:
        id_: identificador de la acción.

    Returns:
        Copia del diccionario de la acción.

    Raises:
        ValueError: si la acción no existe, en lenguaje llano.
    """
    accion = _POR_ID.get(id_)
    if accion is None:
        raise ValueError(f"La acción «{id_}» no existe en el menú.")
    return copy.deepcopy(accion)


def existe_accion(id_: object) -> bool:
    """Dice si un id es una acción del catálogo.

    Args:
        id_: identificador a comprobar.

    Returns:
        ``True`` si la acción existe.
    """
    return isinstance(id_, str) and id_ in _POR_ID


# Acciones absorbidas por una fusión: id viejo → (id nuevo, parámetros que
# se añaden, aviso llano). El resultado de ejecutar lo migrado es el mismo
# que el de ejecutar lo viejo.
_FUSIONES: dict[str, tuple[str, dict, str]] = {
    "quitar_espacios_dobles": (
        "recortar_espacios",
        {"modo": "dobles"},
        "«Quitar espacios dobles» ahora es «Limpiar espacios» con el modo "
        "de espacios dobles; el resultado es el mismo.",
    ),
    "minusculas": (
        "mayusculas",
        {"modo": "minusculas"},
        "«Pasar a minúsculas» ahora es «Poner mayúsculas o minúsculas» en "
        "modo minúsculas; el resultado es el mismo.",
    ),
    "extraer_anno": (
        "sacar_parte_fecha",
        {"parte": "anno", "sustituir_original": True},
        "«Quedarse con el año» ahora es «Sacar parte de la fecha». Este "
        "paso guardado conserva su comportamiento de dejar solo el año en "
        "la misma columna; un paso nuevo conserva la fecha y pone el año "
        "en una columna nueva.",
    ),
    "extraer_mes": (
        "sacar_parte_fecha",
        {"parte": "mes", "sustituir_original": True},
        "«Quedarse con el mes» ahora es «Sacar parte de la fecha». Este "
        "paso guardado conserva su comportamiento de dejar solo el mes en "
        "la misma columna; un paso nuevo conserva la fecha y pone el mes "
        "en una columna nueva.",
    ),
    "extraer_dia": (
        "sacar_parte_fecha",
        {"parte": "dia", "sustituir_original": True},
        "«Quedarse con el día» ahora es «Sacar parte de la fecha». Este "
        "paso guardado conserva su comportamiento de dejar solo el día en "
        "la misma columna; un paso nuevo conserva la fecha y pone el día "
        "en una columna nueva.",
    ),
    "anadir_id": (
        "numerar_filas",
        {"modo": "id"},
        "«Añadir Id» ahora es «Numerar filas» al principio; el resultado es el mismo.",
    ),
    "anadir_numero_fila": (
        "numerar_filas",
        {"modo": "numero"},
        "«Añadir número de fila» ahora es «Numerar filas» al final; el resultado es el mismo.",
    ),
}

# Retiradas sin fusión: siguen funcionando tal cual y se recomienda el
# equivalente vigente.
_RETIRADAS_SIN_FUSION: dict[str, str] = {
    "eliminar_filas": (
        "«Eliminar filas» por su número es un paso retirado: sigue "
        "funcionando tal cual, pero el número de fila cambia cada mes. "
        "Lo recomendado es «Filtrar filas» con una condición sobre los datos."
    ),
    "invertir": (
        "«Invertir sí/no» es un paso retirado: sigue funcionando tal "
        "cual. Lo recomendado es «Columna según condición»: si es «sí», "
        "«no», y si no, «sí»."
    ),
    "columna_por_ejemplos": (
        "«Columna por ejemplos» es un paso retirado: sigue funcionando "
        "tal cual. Lo recomendado es el paso simple de cada caso "
        "(«Poner mayúsculas o minúsculas», «Unir columnas», «Sacar parte "
        "de la fecha»…), que se ve y se repite igual cada mes."
    ),
    "absoluto": (
        "«Valor absoluto» es un paso retirado: sigue funcionando tal "
        "cual. Lo recomendado es la «Calculadora» con abs(…), por "
        "ejemplo abs([importe])."
    ),
}


def migrar_accion(accion: str, parametros: dict) -> tuple[str, dict, str | None]:
    """Convierte una acción guardada a su equivalente vigente.

    Args:
        accion: id de la acción guardada.
        parametros: parámetros guardados (no se mutan).

    Returns:
        ``(accion, parametros, aviso)``. Las acciones absorbidas por una
        fusión vuelven como la acción nueva con parámetros equivalentes
        (mismo resultado) y un aviso llano de qué se convirtió. Las
        retiradas sin fusión vuelven tal cual, con aviso de que siguen
        funcionando y cuál es el equivalente recomendado. Las vigentes
        vuelven con aviso ``None``.

    Raises:
        TypeError: si la acción no es texto o los parámetros no son un
            diccionario.
        ValueError: si la acción no existe en el catálogo.
    """
    if not isinstance(accion, str):
        raise TypeError(
            "La acción debe ser un texto; se ha recibido " + type(accion).__name__ + "."
        )
    if not isinstance(parametros, dict):
        raise TypeError("Los parámetros deben ser un diccionario.")
    if accion not in _POR_ID:
        raise ValueError(f"La acción «{accion}» no existe en el menú.")
    copia = copy.deepcopy(parametros)
    fusion = _FUSIONES.get(accion)
    if fusion is not None:
        nueva, anadidos, aviso = fusion
        copia.update(anadidos)
        return nueva, copia, aviso
    aviso_retirada = _RETIRADAS_SIN_FUSION.get(accion)
    if aviso_retirada is not None:
        return accion, copia, aviso_retirada
    return accion, copia, None


