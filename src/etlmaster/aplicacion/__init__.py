"""Casos de uso de ETLMaster: orquesta dominio, formatos y repositorio.

Reglas que este servicio hace cumplir:

- Llegada en bruto: subir una fuente guarda el archivo tal cual, todas las
  filas como vienen; la detección de tipos solo avisa, no limpia nada.
- Nada duplicado: una fuente con el mismo nombre o el mismo contenido
  (huella SHA-256) en el proyecto se rechaza con un texto llano.
- Historial conservado: recargar una fuente añade una carga nueva; por
  defecto se conservan todas y solo se purgan las antiguas si la retención
  configurable (``ETLMASTER_RETENCION_CARGAS``) pide un máximo por fuente.
- Muestra para preparar, resultado completo solo al ejecutar: construir
  el flujo trabaja con una muestra etiquetada de tamaño configurable
  (100 a 10.000 filas de cada fuente); el resultado completo existe
  solo tras ejecutar y queda guardado por paso. Panel, descarga,
  exportación a base de datos e informes leen ese resultado guardado,
  nunca re-ejecutan en silencio.
- Ejecución completa o parcial («hasta» un paso y sus ancestros, o
  «desde» un paso y sus descendientes reutilizando lo guardado al día
  de fuera del alcance): el alcance queda registrado y las ramas fuera
  de él conservan su estado, nunca quedan al día por arrastre.
- Vigencia por huella encadenada: cualquier cambio que afecte a un paso
  lo marca «cambios sin ejecutar»; mover o renombrar no invalida, y
  deshacer hasta el estado ejecutado devuelve el verde.
- El informe se calcula sobre el resultado guardado de su salida y
  exportar congela una copia con fecha y destino.
- La salida lleva solo filas buenas: las que traen algún valor que no
  encaja en el tipo de su columna no pasan, sin opción de incluirlas;
  se descargan aparte con su motivo o se corrigen en Trabajo. Ningún
  cálculo obvia valores presentando un total que no es el total.

Los errores de negocio son ``ValueError`` con texto llano; el transporte
los traduce a códigos HTTP (404 si el texto dice «no existe»).
"""

from .actualizacion import _Actualizacion
from .archivos import _Archivos
from .arranque import _Arranque
from .arranque_interaccion import _ArranqueInteraccion
from .avisos_centro import _AvisosCentro
from .avisos_evaluacion import _AvisosEvaluacion
from .avisos_propuestas import _AvisosPropuestas
from .avisos_registro import _AvisosRegistro
from .avisos_reglas import _AvisosReglas
from .banco import _Banco
from .banco_piezas import _BancoPiezas
from .base import _Base
from .comun import (  # noqa: F401
    _ESCRITORES,
    _MIMES,
    DURACION_MAXIMA_PASADA_SEGUNDOS,
    ESPERA_REINTENTO_PASADA_SEGUNDOS,
    FORMATOS_SALIDA,
    MAX_BYTES_FOTO_PANEL,
    MAX_FOTOS_PANEL,
    NOMBRES_MEDIDA_EXTRA,
    NOMBRES_TIPO_INFORME,
    RETENCION_MESES_FOTO_PANEL,
    ExportacionCanceladaError,
    InformeRotoError,
    _limite_retencion_foto,
    _miles,
    _nombre_archivo_destino,
    _sumar_meses,
)
from .copias_locales import _CopiasLocales
from .entrega import _Entrega
from .exportacion_documentos import _ExportacionDocumentos
from .exportacion_foto import _ExportacionFoto
from .exportacion_panel import _ExportacionPanel
from .flujo import _Flujo
from .flujo_ejecucion import _FlujoEjecucion
from .flujo_salidas import _FlujoSalidas
from .fuentes_conectadas import _FuentesConectadas
from .informes import _Informes
from .informes_copias import _InformesCopias
from .paneles import _Paneles
from .plantillas import _Plantillas
from .plantillas_contexto import _crear_banco_plantilla  # noqa: F401
from .plantillas_variantes import (  # noqa: F401
    VARIANTES_IDENTICAS_DECLARADAS,
    _aplicar_variante_plantilla,
)
from .programacion import _Programacion
from .programacion_pasada import _ProgramacionPasada
from .programacion_revision import _ProgramacionRevision
from .proteccion import _Proteccion
from .proyectos import _Proyectos
from .proyectos_exportar import _ProyectosExportar
from .proyectos_importar import _ProyectosImportar
from .registro import _Registro
from .resumenes import (  # noqa: F401
    CADENCIA_DIAS_MAX,
    CADENCIA_DIAS_MIN,
    _cadencia_dias_valida,
    _cadencia_propuesta,
    _resumen_textual_pares,
)
from .rutas import _Rutas
from .rutas_destino import _RutasDestino
from .salidas_fotos import _SalidasFotos
from .secretos import (  # noqa: F401
    _de_donde_fuente,
    _es_clave_sensible,
    _limpiar_direccion,
    _sin_secretos,
)
from .visita_guiada import _VisitaGuiada


class Servicio(
    _Base,
    _Registro,
    _CopiasLocales,
    _FlujoEjecucion,
    _RutasDestino,
    _Rutas,
    _Programacion,
    _ProgramacionPasada,
    _ProgramacionRevision,
    _Proyectos,
    _ProyectosExportar,
    _ProyectosImportar,
    _Plantillas,
    _Archivos,
    _FuentesConectadas,
    _Flujo,
    _FlujoSalidas,
    _SalidasFotos,
    _Informes,
    _InformesCopias,
    _Banco,
    _BancoPiezas,
    _Entrega,
    _Paneles,
    _Proteccion,
    _AvisosReglas,
    _AvisosPropuestas,
    _AvisosRegistro,
    _AvisosCentro,
    _AvisosEvaluacion,
    _ExportacionFoto,
    _ExportacionPanel,
    _ExportacionDocumentos,
    _Arranque,
    _ArranqueInteraccion,
    _Actualizacion,
    _VisitaGuiada,
):
    """Servicio de aplicación con repositorio y reloj inyectados."""


__all__ = [
    "CADENCIA_DIAS_MAX",
    "CADENCIA_DIAS_MIN",
    "DURACION_MAXIMA_PASADA_SEGUNDOS",
    "ESPERA_REINTENTO_PASADA_SEGUNDOS",
    "FORMATOS_SALIDA",
    "MAX_BYTES_FOTO_PANEL",
    "MAX_FOTOS_PANEL",
    "NOMBRES_MEDIDA_EXTRA",
    "NOMBRES_TIPO_INFORME",
    "RETENCION_MESES_FOTO_PANEL",
    "VARIANTES_IDENTICAS_DECLARADAS",
    "ExportacionCanceladaError",
    "InformeRotoError",
    "Servicio",
]
