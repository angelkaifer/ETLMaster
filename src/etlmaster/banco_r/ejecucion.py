"""Ejecución de una pieza del banco R y su código R."""

from etlmaster.dominio.piezas_trasladadas import TRASLADADAS_A_R
from etlmaster.dominio.piezas_banco import PiezaBanco

from .catalogo_base import _POR_ID, TIPOS_ESTADISTICOS
from .codigo_r_generado import codigo_r_generado
from .ejecucion_codigo_grafico import _ejecutar_codigo_editado
from .ejecucion_detectar import (
    _ejecutar_cambios_bruscos,
    _ejecutar_duplicados_estadisticos,
    _ejecutar_extraer_patrones,
    _ejecutar_huecos_ausencia,
    _ejecutar_ranking,
    _ejecutar_segmentar_por_comportamiento,
    _ejecutar_segmentar_por_valor,
)
from .ejecucion_entrada import (
    _ejecutar_elegir,
    _ejecutar_filtrar,
    _ejecutar_trasladada,
    _entrada_tabla,
)
from .ejecucion_grafico_investigacion import _ejecutar_grafico_investigacion
from .ejecucion_graficos_texto import (
    _ejecutar_grafico,
    _ejecutar_palabras,
    _ejecutar_roc,
    _ejecutar_salida_dashboard,
    _ejecutar_texto,
)
from .ejecucion_relacionar_prever import (
    _ejecutar_correlacion,
    _ejecutar_regresion,
    _ejecutar_serie_temporal,
)
from .ejecucion_resumir_comparar import (
    _ejecutar_agrupar,
    _ejecutar_comparar,
    _ejecutar_contingencia,
    _ejecutar_descriptivos,
    _ejecutar_frecuencias,
)
from .grafo import (
    ErrorPiezaBanco,
    asegurar_salida_incorrecta,
    codigo_r_editado_de,
    es_codigo_tocado,
    semilla_de,
    tipos_de_entradas,
)
from .piezas_ejecucion import ejecutar_estadistica


def ejecutar_pieza(pieza: PiezaBanco, entradas: list[dict], contexto: dict | None = None) -> dict:
    """Calcula una pieza aislando también los desbordes numéricos."""
    try:
        resultado = _ejecutar_pieza_interna(pieza, entradas, contexto)
        # Salida incorrecta siempre presente en una pieza de tabla:
        # las filas que dejó fuera si las dejó (Filtrar, trasladadas)
        # y, si no dejó ninguna, vacía con las columnas de la tabla
        # que le entra y la del motivo. Conectar la incorrecta nunca
        # inventa filas.
        return asegurar_salida_incorrecta(resultado, entradas)
    except ErrorPiezaBanco as error:
        # En espera de R la tabla ya calculada sigue viajando a la
        # pieza siguiente: su incorrecta vacía lleva también las
        # columnas de entrada, no las del resultado.
        if isinstance(error.datos, dict):
            asegurar_salida_incorrecta(error.datos, entradas)
        raise
    except OverflowError:
        raise ErrorPiezaBanco(
            "El resultado es demasiado grande para calcularlo con "
            "precisión en esta pieza. Revisa los valores extremos o "
            "divide el cálculo; el resto del banco no se ha tocado."
        ) from None


def _ejecutar_pieza_interna(
    pieza: PiezaBanco, entradas: list[dict], contexto: dict | None = None
) -> dict:
    """Calcula una pieza en el servidor desde sus entradas ya calculadas.

    Args:
        pieza: pieza a calcular (configurada).
        entradas: lista de ``{cable, origen_id, resultado}`` por cable
            de entrada, con el resultado vigente de la pieza origen.
        contexto: para «Elegir tabla», ``tabla_salida`` y
            ``nombre_salida``; para «Comparar grupos», ``motor_r``.

    Returns:
        Resultado serializable con tabla/cifra/gráfico/texto, avisos y
        conteos reconciliados (entraron, usadas, ausentes, salieron).

    Raises:
        ErrorPiezaBanco: si la pieza no se puede calcular, en llano y
            aislado a esta pieza.
    """
    contexto = contexto or {}
    if es_codigo_tocado(pieza, tipos=tipos_de_entradas(entradas)):
        return _ejecutar_codigo_editado(pieza, entradas, contexto)
    if pieza.tipo == "elegir_tabla":
        return _ejecutar_elegir(pieza, contexto)
    if pieza.tipo == "ranking_top_n":
        return _ejecutar_ranking(pieza, entradas)
    if pieza.tipo == "duplicados_estadisticos":
        return _ejecutar_duplicados_estadisticos(pieza, entradas)
    if pieza.tipo == "huecos_ausencia":
        return _ejecutar_huecos_ausencia(pieza, entradas)
    if pieza.tipo == "cambios_bruscos":
        return _ejecutar_cambios_bruscos(pieza, entradas)
    if pieza.tipo == "segmentar_por_valor":
        return _ejecutar_segmentar_por_valor(pieza, entradas)
    if pieza.tipo == "segmentar_por_comportamiento":
        return _ejecutar_segmentar_por_comportamiento(pieza, entradas)
    if pieza.tipo == "extraer_patrones":
        return _ejecutar_extraer_patrones(pieza, entradas)
    if pieza.tipo in TRASLADADAS_A_R:
        return _ejecutar_trasladada(pieza, entradas)
    if pieza.tipo == "filtrar":
        return _ejecutar_filtrar(pieza, entradas)
    if pieza.tipo == "agrupar_resumir":
        return _ejecutar_agrupar(pieza, entradas)
    if pieza.tipo == "descriptivos":
        return _ejecutar_descriptivos(pieza, entradas)
    if pieza.tipo == "frecuencias":
        return _ejecutar_frecuencias(pieza, entradas)
    if pieza.tipo == "palabras_repetidas":
        return _ejecutar_palabras(pieza, entradas)
    if pieza.tipo == "curva_roc":
        return _ejecutar_roc(pieza, entradas, contexto)
    if pieza.tipo == "comparar_grupos":
        return _ejecutar_comparar(pieza, entradas, contexto)
    if pieza.tipo == "contingencia":
        return _ejecutar_contingencia(pieza, entradas, contexto)
    if pieza.tipo == "correlacion":
        return _ejecutar_correlacion(pieza, entradas, contexto)
    if pieza.tipo == "regresion":
        return _ejecutar_regresion(pieza, entradas, contexto)
    if pieza.tipo == "serie_temporal":
        return _ejecutar_serie_temporal(pieza, entradas, contexto)
    if pieza.tipo in TIPOS_ESTADISTICOS:
        tabla = _entrada_tabla(entradas, pieza)
        motor = contexto.get("motor_r")
        entrada = _POR_ID[pieza.tipo]
        # Ruta segura código generado: paquetes declarados recomendados.
        if motor is not None and hasattr(motor, "ejecutar_codigo_generado_banco"):
            paquetes = [
                trozo.strip().split()[0]
                for trozo in str(entrada.get("paquete") or "").replace("+", ",").split(",")
                if trozo.strip()
            ]

            motor_real = motor

            class _MotorGenerado:
                def ejecutar_codigo_banco(self, tabla_, codigo, semilla):
                    return motor_real.ejecutar_codigo_generado_banco(
                        tabla_, codigo, semilla, paquetes
                    )

            motor = _MotorGenerado()
        try:
            resultado = ejecutar_estadistica(
                tabla, pieza.tipo, pieza.parametros, motor, semilla_de(pieza)
            )
        except ValueError as error:
            raise ErrorPiezaBanco(str(error)) from None
        if resultado["estado"] != "al_dia":
            mensaje = resultado["avisos"][0] if resultado.get("avisos") else resultado["resumen"]
            raise ErrorPiezaBanco(mensaje, datos=resultado)
        return resultado
    if pieza.tipo == "grafico_investigacion":
        return _ejecutar_grafico_investigacion(pieza, entradas)
    if pieza.tipo == "grafico":
        return _ejecutar_grafico(pieza, entradas)
    if pieza.tipo == "salida_dashboard":
        return _ejecutar_salida_dashboard(pieza, entradas)
    return _ejecutar_texto(pieza, entradas)


def codigo_r_pieza(pieza: PiezaBanco, nombre_salida: str = "", tipos: dict | None = None) -> str:
    """Código R vigente de una pieza: el tocado si lo hay, si no el generado.

    Args:
        pieza: pieza cuyo código se enseña.
        nombre_salida: nombre visible de la salida elegida, si aplica.
        tipos: tipos de columna de la tabla que llega, si se conocen.

    Returns:
        El código que manda en la pieza ahora mismo.
    """
    editado = codigo_r_editado_de(pieza)
    if editado.strip() and es_codigo_tocado(pieza, nombre_salida, tipos=tipos):
        return editado
    return codigo_r_generado(pieza, nombre_salida, tipos=tipos)
