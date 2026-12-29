"""Piezas que cambiaron de banco y la marca de su definición guardada.

Cada pieza vive en su banco: Trabajo es llegada, limpieza,
validación, filtro, orden y agrupación clásica; el banco R es todo
el cálculo. Una definición guardada cuando su pieza vivía en el otro
banco lleva embebida en sus parámetros la marca
``compatibilidad_origen`` con el banco, el id y los parámetros
originales exactos, para ejecutar con la semántica de origen y poder
volver a la definición tal cual.

Este módulo no importa nada del resto del programa: lo leen el
catálogo del banco R, los ejecutores de los dos bancos y la
migración de definiciones guardadas, y ninguno tiene que cargar a
los demás para saber qué piezas se trasladaron.
"""

# Piezas que se trasladan de Trabajo al banco R, con su familia R.
# El id se conserva: lo guardado apunta al mismo id en su banco nuevo.
TRASLADADAS_A_R: dict[str, dict[str, str]] = {
    "buscar_parecidos": {
        "titulo": "Buscar parecidos en otra tabla",
        "familia": "detectar",
    },
    "historico_cambios": {
        "titulo": "Reconstruir el histórico de cambios",
        "familia": "detectar",
    },
    "detectar_solapes": {
        "titulo": "Detectar solapes",
        "familia": "detectar",
    },
    "repartir_total": {
        "titulo": "Repartir un total",
        "familia": "resumir",
    },
    "acumulado_media_movil": {
        "titulo": "Acumulado y media móvil",
        "familia": "prever",
    },
    "consumo_entre_lecturas": {
        "titulo": "Calcular consumo entre lecturas",
        "familia": "resumir",
    },
    "coste_receta_producto": {
        "titulo": "Calcular el coste de una receta o producto",
        "familia": "resumir",
    },
    "necesidades_fabricar_comprar": {
        "titulo": "Calcular necesidades de fabricación y compra",
        "familia": "resumir",
    },
    "organigrama_categorias": {
        "titulo": "Calcular niveles y totales de una jerarquía",
        "familia": "resumir",
    },
    "calcular_fechas": {
        "titulo": "Calcular con fechas",
        "familia": "texto y fechas",
    },
    "comparar_cantidades": {
        "titulo": "Comparar esperado y real",
        "familia": "comparar",
    },
    "vencimientos_caducidades": {
        "titulo": "Calcular días hasta el vencimiento",
        "familia": "texto y fechas",
    },
}

CLAVE_ORIGEN = "compatibilidad_origen"


def origen_de(parametros: dict) -> dict | None:
    """Marca de origen de unos parámetros migrados, o ``None``.

    Args:
        parametros: parámetros de una definición destino.

    Returns:
        Dict ``{banco, id, parametros}`` de la definición guardada
        original, o ``None`` si no es una definición migrada.
    """
    if not isinstance(parametros, dict):
        return None
    origen = parametros.get(CLAVE_ORIGEN)
    return origen if isinstance(origen, dict) else None
