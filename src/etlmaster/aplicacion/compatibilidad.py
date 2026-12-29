"""Compatibilidad de flujos guardados entre los bancos por oficio.

Cada pieza vive en su banco: Trabajo es llegada, limpieza,
validación, filtro, orden y agrupación clásica; el banco R es todo
el cálculo. Un proyecto guardado con una pieza en el otro banco
tiene que abrir y ejecutar igual, cifra a cifra, así que aquí vive
la migración de definiciones guardadas y nada más: ni catálogo
visible, ni apariencia, ni cálculo nuevo.

La semántica no es idéntica entre bancos (en «Agrupar y resumir»
Trabajo forma un grupo por cada fila sin clave y el banco R un solo
grupo sin clave; en «Filtrar» un valor que no encaja bloquea la
pieza R y en Trabajo va a la salida de error), así que la
definición migrada lleva embebida en sus parámetros la marca
``compatibilidad_origen`` con el banco, el id y los parámetros
originales exactos. Con esa marca el ejecutor de destino honra la
semántica de origen (alias de cálculo) y ``revertir_definicion``
devuelve la definición original tal cual: la migración es reversible
y abrir un proyecto no escribe nada, la fila guardada es la copia
previa hasta que la persona guarda.

``calculadora`` se queda en Trabajo: su definición guardada pasa
intacta, como la de cualquier pieza que no se mueve de banco.
"""

import copy
from typing import Any

from etlmaster.dominio.piezas_trasladadas import (  # noqa: F401
    CLAVE_ORIGEN,
    TRASLADADAS_A_R,
    origen_de,
)

# Banco de cada definición guardada: el lienzo de Trabajo o el banco R.
BANCOS = ("trabajo", "r")

# Recorte cerrado de medidas de «Agrupar y resumir»: la agrupación
# clásica se queda en Trabajo y el cálculo estadístico o derivado vive
# en el banco R. Ningún banco pierde la pieza; cada uno pierde solo las
# medidas del otro y ninguna medida se pierde. ``juntar_textos`` solo
# existe en Trabajo y nunca migra.
MEDIDAS_AGRUPAR_TRABAJO = (
    "contar",
    "sumar",
    "minimo",
    "maximo",
    "distintos",
    "juntar_textos",
    "primero",
    "ultimo",
)
MEDIDAS_AGRUPAR_R = (
    "media",
    "mediana",
    "percentil_25",
    "percentil_75",
    "percentil_90",
    "media_ponderada",
    "porcentaje",
    "porcentaje_total",
)
# Medidas viejas guardadas en piezas R de antes: se leen con su nombre
# vigente al decidir el destino, como ya hace el banco al ejecutar.
MEDIDAS_AGRUPAR_VIEJAS = {"total": "sumar", "cuenta": "contar"}

# Retiradas de Trabajo absorbidas por una fusión: id viejo, id vigente
# y parámetros que se añaden para que el resultado sea el mismo. Es el
# mismo criterio que ya se aplica al abrir un flujo guardado.
RETIRADAS_POR_FUSION: dict[str, tuple[str, dict[str, Any]]] = {
    "quitar_espacios_dobles": ("recortar_espacios", {"modo": "dobles"}),
    "minusculas": ("mayusculas", {"modo": "minusculas"}),
    "extraer_anno": ("sacar_parte_fecha", {"parte": "anno", "sustituir_original": True}),
    "extraer_mes": ("sacar_parte_fecha", {"parte": "mes", "sustituir_original": True}),
    "extraer_dia": ("sacar_parte_fecha", {"parte": "dia", "sustituir_original": True}),
    "anadir_id": ("numerar_filas", {"modo": "id"}),
    "anadir_numero_fila": ("numerar_filas", {"modo": "numero"}),
}
# Retiradas sin fusión: siguen ejecutables tal cual en Trabajo (alias)
# y cada una declara su equivalente recomendado. La recomendada de
# «Valor absoluto» es la calculadora de Trabajo con abs(…).
RETIRADAS_SIN_FUSION: dict[str, str] = {
    "eliminar_filas": "filtrar",
    "invertir": "columna_segun_condicion",
    "columna_por_ejemplos": "paso simple de cada caso",
    "absoluto": "calculadora con abs(…)",
}




def _validar(banco: str, id_: str, parametros: dict) -> None:
    if banco not in BANCOS:
        raise ValueError(f"El banco debe ser uno de estos: {', '.join(BANCOS)}.")
    if not isinstance(id_, str) or not id_.strip():
        raise TypeError("El id de la pieza debe ser un texto no vacío.")
    if not isinstance(parametros, dict):
        raise TypeError("Los parámetros deben ser un diccionario.")


def _con_origen(
    banco_destino: str,
    id_destino: str,
    parametros_destino: dict,
    banco_origen: str,
    id_origen: str,
    parametros_origen: dict,
    aviso: str,
) -> dict:
    parametros = copy.deepcopy(parametros_destino)
    parametros[CLAVE_ORIGEN] = {
        "banco": banco_origen,
        "id": id_origen,
        "parametros": copy.deepcopy(parametros_origen),
    }
    return {
        "banco": banco_destino,
        "id": id_destino,
        "parametros": parametros,
        "migrada": True,
        "aviso": aviso,
    }


def _sin_cambio(banco: str, id_: str, parametros: dict) -> dict:
    return {
        "banco": banco,
        "id": id_,
        "parametros": copy.deepcopy(parametros),
        "migrada": False,
        "aviso": None,
    }


def destino_agrupar(banco: str, parametros: dict) -> list[dict]:
    """Destino de una definición guardada de «Agrupar y resumir».

    La decisión es por banco de origen y medida: las clásicas viven en
    Trabajo y las de cálculo en el banco R. Un nodo de Trabajo con
    medidas de los dos oficios se parte en dos definiciones, una por
    banco, sin perder ninguna medida ni cambiar su nombre de columna.

    Args:
        banco: ``trabajo`` o ``r``, donde está guardada la definición.
        parametros: parámetros guardados, tal cual.

    Returns:
        Lista de definiciones destino (una, o dos si se parte).
    """
    _validar(banco, "agrupar_resumir", parametros)
    if banco == "r":
        medida_cruda = str(parametros.get("medida") or "media").strip()
        medida = MEDIDAS_AGRUPAR_VIEJAS.get(medida_cruda, medida_cruda)
        if medida not in MEDIDAS_AGRUPAR_TRABAJO or medida == "juntar_textos":
            # Cálculo (o medida que no se conoce): se queda donde está;
            # lo desconocido lo juzga el ejecutor, no la migración.
            return [_sin_cambio(banco, "agrupar_resumir", parametros)]
        campos = parametros.get("agrupar_campos")
        if not isinstance(campos, list) or not campos:
            unico = parametros.get("agrupar")
            campos = [unico] if isinstance(unico, str) and unico.strip() else []
        campo_medida = parametros.get("campo_medida") or None
        # El nombre de columna que enseñaba la pieza R se conserva tal
        # cual en la definición de Trabajo.
        nombres_r = {
            "contar": "filas",
            "sumar": "total de {campo}",
            "minimo": "mínimo de {campo}",
            "maximo": "máximo de {campo}",
            "distintos": "valores distintos de {campo}",
            "primero": "primer valor de {campo}",
            "ultimo": "último valor de {campo}",
        }
        destino = {
            "agrupar": list(campos),
            "medidas": [
                {
                    "campo": None if medida == "contar" else campo_medida,
                    "medida": medida,
                    "campo_base": parametros.get("campo_base") or None,
                    "nombre": nombres_r[medida].format(campo=campo_medida),
                }
            ],
        }
        return [
            _con_origen(
                "trabajo",
                "agrupar_resumir",
                destino,
                banco,
                "agrupar_resumir",
                parametros,
                "«Agrupar y resumir» con una medida clásica ahora vive en "
                "Trabajo como «Agrupar»; el resultado es el mismo.",
            )
        ]
    medidas = parametros.get("medidas")
    if not isinstance(medidas, list) or not medidas:
        return [_sin_cambio(banco, "agrupar_resumir", parametros)]
    clasicas = [
        medida
        for medida in medidas
        if isinstance(medida, dict) and medida.get("medida") in MEDIDAS_AGRUPAR_TRABAJO
    ]
    calculo = [
        medida
        for medida in medidas
        if isinstance(medida, dict) and medida.get("medida") in MEDIDAS_AGRUPAR_R
    ]
    if len(clasicas) + len(calculo) != len(medidas) or not calculo:
        # Medida desconocida o todo clásico: no se toca; lo desconocido
        # lo juzga el ejecutor con su error en llano de siempre.
        return [_sin_cambio(banco, "agrupar_resumir", parametros)]
    agrupar = parametros.get("agrupar") or []
    definiciones: list[dict] = []
    if clasicas:
        resto = {clave: valor for clave, valor in parametros.items() if clave != "medidas"}
        resto["medidas"] = copy.deepcopy(clasicas)
        definiciones.append(
            _con_origen(
                "trabajo",
                "agrupar_resumir",
                resto,
                banco,
                "agrupar_resumir",
                parametros,
                "Las medidas clásicas de «Agrupar y resumir» se quedan en "
                "Trabajo como «Agrupar»; las de cálculo pasan al banco R. "
                "El resultado es el mismo.",
            )
        )
    # Espejo singular de la primera medida de cálculo: el editor del
    # banco R lee medida/campo_medida/campo_base, y sin este espejo
    # la pieza migrada abría «sin elegir» con «Aplicar paso» apagado
    # aunque ejecutaba al día. «medidas» se conserva entera (nombres
    # de columna y varias medidas) y manda en el ejecutor.
    primera = calculo[0]
    destino_r = {
        "agrupar_campos": list(agrupar) if isinstance(agrupar, list) else [],
        "medidas": copy.deepcopy(calculo),
        "medida": primera.get("medida"),
        "campo_medida": primera.get("campo") or None,
        "campo_base": primera.get("campo_base") or None,
    }
    definiciones.append(
        _con_origen(
            "r",
            "agrupar_resumir",
            destino_r,
            banco,
            "agrupar_resumir",
            parametros,
            "«Agrupar y resumir» con medidas de cálculo ahora vive en el "
            "banco R; el resultado es el mismo.",
        )
    )
    return definiciones


def migrar_definicion(banco: str, id_: str, parametros: dict) -> list[dict]:
    """Migra una definición guardada a su banco destino según la tabla.

    Args:
        banco: ``trabajo`` o ``r``, donde está guardada la definición.
        id_: id de la acción de Trabajo o del tipo de pieza R.
        parametros: parámetros guardados, tal cual (no se mutan).

    Returns:
        Lista de definiciones destino ``{banco, id, parametros, migrada,
        aviso}``. Sin pieza movida devuelve una sola definición idéntica
        a la guardada, sin marca y sin aviso. Una definición ya migrada
        (con marca de origen) vuelve tal cual: migrar dos veces no
        cambia nada la segunda.

    Raises:
        TypeError: si el id o los parámetros no tienen la forma esperada.
        ValueError: si el banco no existe.
    """
    _validar(banco, id_, parametros)
    if CLAVE_ORIGEN in parametros:
        return [_sin_cambio(banco, id_, parametros)]
    if id_ == "agrupar_resumir":
        return destino_agrupar(banco, parametros)
    if banco == "trabajo" and id_ in TRASLADADAS_A_R:
        return [
            _con_origen(
                "r",
                id_,
                parametros,
                banco,
                id_,
                parametros,
                "Esta pieza de cálculo ahora vive en el banco R; "
                "el resultado es el mismo.",
            )
        ]
    if banco == "r" and id_ == "filtrar":
        destino = {
            "condiciones": [
                {
                    "columna": parametros.get("columna"),
                    "operador": parametros.get("operador") or "igual",
                    "valor": parametros.get("valor"),
                }
            ],
            "conjuncion": "todas",
        }
        return [
            _con_origen(
                "trabajo",
                "filtrar",
                destino,
                banco,
                id_,
                parametros,
                "«Filtrar» ahora vive en Trabajo como «Filtrar filas»; "
                "el resultado es el mismo.",
            )
        ]
    if banco == "trabajo" and id_ in RETIRADAS_POR_FUSION:
        nueva, anadidos = RETIRADAS_POR_FUSION[id_]
        destino = copy.deepcopy(parametros)
        destino.update(copy.deepcopy(anadidos))
        return [
            _con_origen(
                "trabajo",
                nueva,
                destino,
                banco,
                id_,
                parametros,
                "Este paso guardado ahora es su equivalente vigente; "
                "el resultado es el mismo.",
            )
        ]
    # Retiradas sin fusión y todo lo que se queda en su banco: intacto.
    # Las retiradas sin fusión siguen ejecutables tal cual (alias) con
    # su recomendada declarada en RETIRADAS_SIN_FUSION.
    return [_sin_cambio(banco, id_, parametros)]


def revertir_definicion(definicion: dict) -> dict:
    """Devuelve la definición original de una definición migrada.

    Args:
        definicion: definición destino de ``migrar_definicion``.

    Returns:
        ``{banco, id, parametros}`` originales exactos si la definición
        lleva marca de origen; la misma definición sin marca si no la
        lleva (no había nada que revertir).
    """
    if not isinstance(definicion, dict):
        raise TypeError("La definición debe ser un diccionario.")
    parametros = definicion.get("parametros") or {}
    origen = parametros.get(CLAVE_ORIGEN) if isinstance(parametros, dict) else None
    if not isinstance(origen, dict):
        return {
            "banco": definicion.get("banco"),
            "id": definicion.get("id"),
            "parametros": copy.deepcopy(parametros),
        }
    return {
        "banco": origen.get("banco"),
        "id": origen.get("id"),
        "parametros": copy.deepcopy(origen.get("parametros") or {}),
    }

