"""R en tiempo de ejecución por Rscript como proceso externo."""


from .motor_analisis import (  # noqa: F401
    _AnalisisR,
)
from .motor_codigo import (  # noqa: F401
    _CodigoR,
    _es_finito,
    _formatear_atipico,
    _numero,
)
from .motor_deteccion import (  # noqa: F401
    _DeteccionR,
)
from .r_enlaces import (  # noqa: F401
    _PATRON_PAQUETE_R,
    _PATRON_VERSION_R,
    _PLANTILLA_ANALISIS,
    _PLANTILLA_COMPARAR_GRUPOS,
    _PLANTILLA_ESTADO,
    _PLANTILLA_RESUMEN_COLUMNA,
    CONCEPTOS_RESUMEN,
    ENLACE_OFICIAL_R,
    MAX_FILAS_ANALISIS_R,
    MAX_SALIDA_PROCESO_R_BYTES,
    MEMORIA_LIMITE_CODIGO_R_MB,
    PAQUETES_R,
    PAQUETES_R_SHA256,
    TIEMPO_LIMITE_ESTADO_SEGUNDOS,
    TIEMPO_LIMITE_INSTALACION_SEGUNDOS,
    TIEMPO_LIMITE_SEGUNDOS,
    _tipo_numerico_r,
    enlace_oficial_r,
    verificacion_descarga_r,
)
from .r_plantillas import (  # noqa: F401
    _PLANTILLA_CODIGO_BANCO,
    _PLANTILLA_CONTINGENCIA,
    _PLANTILLA_CORRELACION,
    _PLANTILLA_REGRESION,
    _PLANTILLA_SERIE_TEMPORAL,
    _SIGNIFICADO_CODIGO_INSTALADOR,
    MENSAJE_R_EN_DOCKER,
    _limites_codigo_banco,
    en_contenedor,
    url_paquete_cran,
)
from .r_validacion import (  # noqa: F401
    _FUNCIONES_R_PROHIBIDAS,
    _PREFIJOS_R_PROHIBIDOS,
    MAX_CODIGO_R_EDITADO,
    MAX_COLUMNAS_RESULTADO_R,
    MAX_FILAS_RESULTADO_R,
    PAQUETES_R_GENERADO_PERMITIDOS,
    _codigo_r_sin_textos,
    _error_r_en_llano,
    validar_codigo_r_editado,
)


class MotorRscript(_DeteccionR, _AnalisisR, _CodigoR):
    """Motor R real: detecta, comprueba, instala y analiza con Rscript."""


__all__ = [
    "MotorRscript",
    "en_contenedor",
    "enlace_oficial_r",
    "ENLACE_OFICIAL_R",
    "verificacion_descarga_r",
    "PAQUETES_R",
    "PAQUETES_R_SHA256",
    "TIEMPO_LIMITE_SEGUNDOS",
    "TIEMPO_LIMITE_ESTADO_SEGUNDOS",
    "TIEMPO_LIMITE_INSTALACION_SEGUNDOS",
    "MEMORIA_LIMITE_CODIGO_R_MB",
    "MAX_FILAS_ANALISIS_R",
    "MAX_SALIDA_PROCESO_R_BYTES",
    "CONCEPTOS_RESUMEN",
    "MAX_CODIGO_R_EDITADO",
    "MAX_FILAS_RESULTADO_R",
    "MAX_COLUMNAS_RESULTADO_R",
    "PAQUETES_R_GENERADO_PERMITIDOS",
    "validar_codigo_r_editado",
    "MENSAJE_R_EN_DOCKER",
    "url_paquete_cran",
]
