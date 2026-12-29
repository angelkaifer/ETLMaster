"""Catálogo de acciones del lienzo y ejecución de cada acción.

Semántica de partición: la salida correcta lleva las filas buenas y la de
error las filas con valores que no encajan con los tipos de las columnas de
salida (con las columnas malas marcadas), más los fallos propios de la acción.
Los descartes avisados van en ``descartadas`` con su aviso en lenguaje llano.
"""

import hashlib
from collections.abc import Callable

from etlmaster.dominio.tipos import (
    Tabla,
)

from .codigo_python import ejecutar_codigo_python
from .nodos_apilar_parecidos import (  # noqa: F401
    _ABREVIATURAS_PARECIDO,
    _FORMAS_JURIDICAS,
    _MAX_COMPARACIONES_PARECIDOS,
    _PALABRAS_VACIAS_PARECIDO,
    _UMBRAL_BLOQUEO_PARECIDOS,
    _apilar,
    _buscar_en_otra,
    _buscar_parecidos,
    _distancia_edicion,
    _parecido_palabra,
    _parecido_textos,
    _tipo_apilado,
    _tokens_parecido,
    apilar_con_apartadas,
)
from .nodos_ayudas import (  # noqa: F401
    _clave_historico,
    _clave_orden,
    _clave_union,
    _clave_union_tipo,
    _clave_valor,
    _columna_existente,
    _columnas_malas,
    _columnas_objetivo,
    _comparable,
    _con_aviso_cuentas,
    _decimal_llano,
    _decimal_serie,
    _dinero_texto,
    _es_si,
    _fecha_de_valor,
    _hoy,
    _indice_secundaria,
    _lista_columnas,
    _momento_comparable,
    _momento_de_valor,
    _motivo_tipo,
    _nombre_derivado,
    _nombre_libre,
    _nombre_nueva_columna,
    _normalizar_numero,
    _numero_o_none,
    _numero_parametro,
    _numero_sin_ceros,
    _peso_decimal,
    _salida_serie,
    _sin_acentos,
    _texto_resultado,
    _tipo_efectivo_union,
    _transformar_columna,
    _transformar_columnas,
    clave_grupo_repetir,
    particionar,
)
from .nodos_calidad import (  # noqa: F401
    _FORMATOS_BOOL,
    _FORMATOS_CALIDAD,
    _FORMATOS_FECHA,
    _FORMATOS_HORA,
    _FORMATOS_NUMERO,
    _FORMATOS_TEXTO,
    _REGLAS_CALIDAD,
    _REGLAS_FUSIONADAS,
    _REPRESENTANTES,
    _VARIANTES_CASO,
    _adyacentes_ambiguas,
    _alfabetos_primero,
    _categoria_coincide,
    _clave_calidad,
    _comparable_rango,
    _comprobar_calidad,
    _decimales_de_texto,
    _Descriptor,
    _descriptor_atomo,
    _descriptor_coincide,
    _elemento_puede_vacio,
    _es_telefono_amplio,
    _etiqueta_regla_calidad,
    _flags_subpatron,
    _incumple_calidad,
    _info_repeticion,
    _InfoRepeticion,
    _limite_decimales,
    _nombre_op,
    _patron_peligroso,
    _preparar_regla_calidad,
    _puede_vacio,
    _repeticiones_borde,
    _repeticiones_borde_secuencia,
    _solapan_descriptores,
    _valor_rango,
)
from .nodos_catalogo import (  # noqa: F401
    _CATALOGO,
    _FUSIONES,
    _POR_ID,
    _RETIRADAS_SIN_FUSION,
    _SINONIMOS,
    _SUBGRUPOS,
    accion_por_id,
    catalogo_menu,
    existe_accion,
    migrar_accion,
)
from .nodos_catalogo_base import (  # noqa: F401
    _ALIAS_UNIDAD,
    _OPCIONES_OPERADOR,
    _OPCIONES_UNIDAD,
    _UNIDADES,
    _accion,
    _opciones,
    _parametro,
)
from .nodos_catalogo_calculo import _ACCIONES_CALCULO  # noqa: F401
from .nodos_catalogo_limpiar import _ACCIONES_LIMPIAR  # noqa: F401
from .nodos_catalogo_operaciones import _ACCIONES_OPERACIONES  # noqa: F401
from .nodos_catalogo_recetas_codigo import _ACCIONES_RECETAS_CODIGO  # noqa: F401
from .nodos_catalogo_unir import _ACCIONES_UNIR  # noqa: F401
from .nodos_columnas_fechas import (  # noqa: F401
    _LIMITE_COLUMNAS_PIVOTE,
    _PARTES_FECHA,
    _antiguedad_maxima,
    _calcular_fechas,
    _columna_segun_condicion,
    _columna_valor_fijo,
    _columnas_a_filas,
    _filas_a_columnas,
    _historico_cambios,
    _parte_texto,
    _sacar_parte_fecha,
    _texto_historico,
    _valor_parte_fecha,
    _valor_vigente_fecha,
)
from .nodos_comprobar_datos import (  # noqa: F401
    _COMPROBACIONES,
    _FORMATOS_EXACTOS_DATOS,
    _LETRAS_DNI,
    _MIGRACION_FORMATO_ELEGIDO,
    _comprobaciones_datos_crudas,
    _comprobar_datos,
    _es_cif,
    _es_codigo_postal,
    _es_dni,
    _es_ean13,
    _es_iban,
    _es_ip,
    _es_isbn13,
    _es_matricula,
    _es_nie,
    _es_nif,
    _es_telefono,
    _es_tipo,
    _es_url,
    _es_uuid,
    _preparar_comprobacion_datos,
)
from .nodos_filas_columnas import (  # noqa: F401
    _OPERADORES_CONDICION,
    _absoluto,
    _columna_por_ejemplos,
    _cumple_condicion,
    _dividir_columna,
    _eliminar_filas,
    _ErrorCondicion,
    _extraer_parte_fecha,
    _filtrar,
    _invertir,
    _redondear,
    _unir_columnas,
    _validar_condicion,
)
from .nodos_limpieza import (  # noqa: F401
    _PARTICULAS,
    _SOCIEDAD_RE,
    _aviso_ambiguos_miles,
    _cambiar_caso,
    _cambiar_tipo,
    _capitalizar,
    _columnas_con_tipo,
    _convertir_filas_tipo,
    _poner_caso,
    _quitar_duplicados,
    _quitar_filas_con_celdas_vacias,
    _quitar_filas_con_errores,
    _quitar_filas_vacias,
    _recortar_espacios,
    _rellenar_vacios,
    cambiar_tipo_con_rescate,
)
from .nodos_operaciones import (  # noqa: F401
    _COLUMNA_EN_EXPRESION_RE,
    _MEDIDAS,
    _NOMBRE_MEDIDA,
    _OPERADORES,
    _agrupar_resumir,
    _calculadora,
    _calcular_medida,
    _eliminar_columna,
    _evaluar,
    _mapear,
    _ordenar,
    _pares_ponderados_resumir,
    _resultado_acotado,
    _seleccionar_renombrar,
    _tipo_medida,
    _tipo_medido_resumir,
    _validar_expresion,
    _validar_medida_resumir,
)
from .nodos_recetas import (  # noqa: F401
    _alcanzan_ciclo,
    _columna_opcional,
    _convertir_cantidad_unidades,
    _coste_receta_producto,
    _decimal_celda,
    _errores_de_ciclo,
    _necesidades_fabricar_comprar,
    _nombre_celda,
    _numero_decimal,
    _organigrama_categorias,
    _parse_articulos,
    _parse_relaciones,
    _profundidad_parametro,
    _unidad_normalizada,
)
from .nodos_resultado import (  # noqa: F401
    GRUPOS,
    LIMITE_DETALLE_DESCARTADAS,
    ZONA_NEGOCIO,
    FilaApartada,
    FilaError,
    ResultadoAccion,
)
from .nodos_series import (  # noqa: F401
    _MAX_PAREJAS_SOLAPE,
    _acumulado_media_movil,
    _comparar_cantidades,
    _detectar_solapes,
    _momento_solape,
    _repartir_total,
    _texto_momento_solape,
    _ultima_fila_grupo,
)
from .nodos_unidades_calendario import (  # noqa: F401
    _FECHA_EN_TEXTO,
    _aplicar_calendario,
    _clave_unidad,
    _columna_calendario,
    _consumo_entre_lecturas,
    _convertir_unidades,
    _crear_calendario,
    _fecha_parametro,
    _festivos_declarados,
    _laborable_de_calendario,
    _normalizar_nombre,
    _texto_parametro,
    _vencimientos_caducidades,
)
from .nodos_unir import (  # noqa: F401
    _ETIQUETA_OPERADOR_UNION,
    _MAX_COMBINACIONES_ESPERADAS,
    _MAX_COMPARACIONES_UNION,
    _MAX_PAREJAS_UNION,
    _MODOS_UNION,
    _MODOS_UNION_ANTIGUOS,
    _OPERADORES_UNION,
    _combinaciones_distintas,
    _conciliar,
    _conciliar_con_reparto,
    _condiciones_union,
    _cumple_union,
    _familia_tipo,
    _filas_sin_pareja,
    _generar_esperadas,
    _parejas_union,
    _unir_tablas,
    _valor_comparable_union,
)
from .nodos_valores import (  # noqa: F401
    _OPERACIONES_MODIFICAR_VALOR,
    _OPERACIONES_NUMERICAS_MODIFICAR,
    _TIPOS_NUMERICOS_MODIFICAR,
    _anadir_columna_numerada,
    _buscar_reemplazar,
    _cabe_en_destino_modificar_valor,
    _calcular_modificar_valor,
    _cambiar_valores,
    _celda_es_lo_visto,
    _clave_buscada_modificar_valor,
    _coincide_referencia,
    _columna_modificar_valor,
    _duplicar_tabla,
    _fallo_modificar_valor,
    _fila_por_clave_modificar_valor,
    _json_o_valor_modificar,
    _modificar_unico_valor,
    _modificar_valor,
    _numerar_filas,
    _numero_desde_decimal_modificar_valor,
    _quitar_acentos,
    _quitar_espacios_dobles,
    _texto_valor_modificar_valor,
    _tomar_muestra,
    _ver_filas_con_errores,
    tabla_errores_con_motivo,
)

__all__ = [
    "FilaApartada",
    "FilaError",
    "GRUPOS",
    "LIMITE_DETALLE_DESCARTADAS",
    "ResultadoAccion",
    "ZONA_NEGOCIO",
    "accion_por_id",
    "apilar_con_apartadas",
    "cambiar_tipo_con_rescate",
    "catalogo_menu",
    "clave_grupo_repetir",
    "ejecutar_accion",
    "existe_accion",
    "migrar_accion",
    "particionar",
    "tabla_errores_con_motivo",
]


def _repetir_por_cada(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """La caja no es una acción suelta: la ejecuta el motor del flujo."""
    raise ValueError(
        "«Repetir pasos por cada…» se ejecuta como caja en el lienzo, "
        "con sus pasos dentro; no como un paso suelto."
    )


def _mi_codigo_python(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """Paso avanzado: código Python con pandas, en sandbox.

    Contrato estricto (``codigo_python``): entra una tabla en
    ``datos`` y sale una tabla en ``resultado``, sin archivos, red ni
    sistema. Las cuentas se reconcilian con la verdad: entraron,
    salieron (correctas y apartadas) y la diferencia se declara sin
    inventar qué hizo el código por dentro; si salen más filas de las
    que entraron, se dice que el código las ha creado.
    """
    tabla = entradas[0]
    codigo = parametros.get("codigo")
    if not isinstance(codigo, str) or not codigo.strip():
        raise ValueError(
            "Escribe tu código Python en el paso: entra «datos» y debe "
            "salir «resultado» con tu tabla transformada."
        )
    if parametros.get("codigo_importado_sin_aprobar"):
        huella = hashlib.sha256(codigo.encode("utf-8")).hexdigest()
        if huella not in (parametros.get("huellas_codigo_aprobadas") or []):
            raise ValueError(
                "Código Python importado en cuarentena: revísalo y aprueba su "
                f"huella SHA-256 ({huella[:12]}…) para poder ejecutarlo. Si el "
                "código cambia, la huella cambia y vuelve a cuarentena."
            )
    salida = ejecutar_codigo_python(tabla, codigo)
    resultado = particionar(salida["tabla"])
    entraron = len(tabla.filas)
    buenas = len(resultado.tabla.filas)
    apartadas = len(resultado.filas_error)
    salieron = buenas + apartadas

    def filas_texto(numero: int) -> str:
        return f"{numero} fila" if numero == 1 else f"{numero} filas"

    cuentas = (
        f"Paso avanzado · Mi código Python: entraron {filas_texto(entraron)} "
        f"y salieron {filas_texto(salieron)} ({buenas} en la salida "
        f"correcta y {apartadas} apartadas en la de error)."
    )
    if salieron < entraron:
        cuentas += (
            f" {filas_texto(entraron - salieron)} que entraron no "
            "salen: tu código las ha filtrado, agrupado o resumido; "
            "míralo en tu código si necesitas esa cuenta."
        )
    elif salieron > entraron:
        cuentas += (
            f" Salieron {filas_texto(salieron - entraron)} más de las "
            "que entraron: tu código las ha creado."
        )
    if salida["aislamiento"] == "bubblewrap":
        cuentas += (
            " Ejecutado en proceso aislado sin red (bubblewrap), con límites de tiempo y memoria."
        )
    else:
        cuentas += (
            " Ejecutado en proceso separado con límites de tiempo; en "
            "este equipo no hay bubblewrap, así que el aislamiento de "
            "archivos y red lo dan la validación previa y el gancho de "
            "auditoría, no el sistema operativo."
        )
    avisos = [cuentas, *resultado.avisos]
    if salida["no_encajan"]:
        avisos.append(
            f"{salida['no_encajan']} valores no encajaban en el tipo "
            "declarado de su columna y han llegado vacíos a «datos» "
            "(las columnas numéricas y de fecha llegan convertidas "
            "según su tipo)."
        )
    if salida["impreso"]:
        avisos.append("Tu código imprimió: " + salida["impreso"])
    return ResultadoAccion(
        resultado.tabla,
        resultado.filas_error,
        tuple(avisos),
        max(0, entraron - salieron),
    )


_EJECUTORES: dict[str, Callable[[dict, list[Tabla]], ResultadoAccion]] = {
    "repetir_por_cada": _repetir_por_cada,
    "recortar_espacios": _recortar_espacios,
    "mayusculas": _poner_caso,
    "minusculas": lambda p, e: _cambiar_caso(p, e, mayusculas=False),
    "quitar_duplicados": _quitar_duplicados,
    "quitar_filas_vacias": _quitar_filas_vacias,
    "quitar_filas_con_celdas_vacias": _quitar_filas_con_celdas_vacias,
    "quitar_filas_con_errores": _quitar_filas_con_errores,
    "cambiar_tipo": _cambiar_tipo,
    "rellenar_vacios": _rellenar_vacios,
    "unir_tablas": _unir_tablas,
    "filas_sin_pareja": _filas_sin_pareja,
    "generar_esperadas": _generar_esperadas,
    "apilar": _apilar,
    "buscar_en_otra": _buscar_en_otra,
    "buscar_parecidos": _buscar_parecidos,
    "valor_vigente_fecha": _valor_vigente_fecha,
    "mapear": _mapear,
    "seleccionar_renombrar": _seleccionar_renombrar,
    "eliminar_columna": _eliminar_columna,
    "calculadora": _calculadora,
    "agrupar_resumir": _agrupar_resumir,
    "ordenar": _ordenar,
    "duplicar_tabla": _duplicar_tabla,
    "anadir_id": lambda p, e: _anadir_columna_numerada(
        p, e, por_defecto="id", primera=True, papel="identificador"
    ),
    "anadir_numero_fila": lambda p, e: _anadir_columna_numerada(
        p, e, por_defecto="nº de fila", primera=False, papel="número de fila"
    ),
    "tomar_muestra": _tomar_muestra,
    "quitar_espacios_dobles": _quitar_espacios_dobles,
    "quitar_acentos": _quitar_acentos,
    "buscar_reemplazar": _buscar_reemplazar,
    "modificar_unico_valor": _modificar_unico_valor,
    "ver_filas_con_errores": _ver_filas_con_errores,
    "eliminar_filas": _eliminar_filas,
    "filtrar": _filtrar,
    "extraer_anno": lambda p, e: _extraer_parte_fecha(p, e, "anno"),
    "extraer_mes": lambda p, e: _extraer_parte_fecha(p, e, "mes"),
    "extraer_dia": lambda p, e: _extraer_parte_fecha(p, e, "dia"),
    "redondear": _redondear,
    "absoluto": _absoluto,
    "invertir": _invertir,
    "dividir_columna": _dividir_columna,
    "unir_columnas": _unir_columnas,
    "columna_por_ejemplos": _columna_por_ejemplos,
    "comprobar_datos": _comprobar_datos,
    "comprobar_calidad": _comprobar_calidad,
    "columna_segun_condicion": _columna_segun_condicion,
    "columna_valor_fijo": _columna_valor_fijo,
    "parte_texto": _parte_texto,
    "sacar_parte_fecha": _sacar_parte_fecha,
    "calcular_fechas": _calcular_fechas,
    "modificar_valor": _modificar_valor,
    "columnas_a_filas": _columnas_a_filas,
    "filas_a_columnas": _filas_a_columnas,
    "numerar_filas": _numerar_filas,
    "historico_cambios": _historico_cambios,
    "detectar_solapes": _detectar_solapes,
    "repartir_total": _repartir_total,
    "acumulado_media_movil": _acumulado_media_movil,
    "ultima_fila_grupo": _ultima_fila_grupo,
    "comparar_cantidades": _comparar_cantidades,
    "convertir_unidades": _convertir_unidades,
    "vencimientos_caducidades": _vencimientos_caducidades,
    "consumo_entre_lecturas": _consumo_entre_lecturas,
    "crear_calendario": _crear_calendario,
    "aplicar_calendario": _aplicar_calendario,
    "coste_receta_producto": _coste_receta_producto,
    "necesidades_fabricar_comprar": _necesidades_fabricar_comprar,
    "organigrama_categorias": _organigrama_categorias,
    "mi_codigo_python": _mi_codigo_python,
}


def ejecutar_accion(accion_id: str, parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """Ejecuta una acción del catálogo sobre sus tablas de entrada.

    Args:
        accion_id: id de la acción.
        parametros: parámetros según el esquema del catálogo.
        entradas: tablas de entrada (1 o 2 según la acción, 2 o más en
            «Apilar tablas»; en las de dos, la principal primero y la
            secundaria después). Las acciones retiradas se ejecutan igual
            que siempre.

    Returns:
        Resultado con la tabla buena, las filas de error, los avisos y las
        descartadas. Salvo en uniones, apilar, agrupar y «Mi código
        Python» (que puede crear filas), se cumple
        entrada = buenas + error + descartadas.

    Raises:
        ValueError: si la acción no existe, faltan entradas o los parámetros
            no encajan (columna inexistente, nombre repetido…), en lenguaje
            llano.
        TypeError: si los parámetros no son un diccionario o una entrada no
            es una ``Tabla``.
    """
    accion = accion_por_id(accion_id)
    if not isinstance(parametros, dict):
        raise TypeError("Los parámetros deben ser un diccionario.")
    if len(entradas) < accion["num_entradas"]:
        raise ValueError(
            f"La acción «{accion['nombre']}» necesita {accion['num_entradas']} tabla(s) de entrada."
        )
    for entrada in entradas:
        if not isinstance(entrada, Tabla):
            raise TypeError("Cada entrada debe ser una Tabla.")
    return _EJECUTORES[accion_id](parametros, list(entradas))
