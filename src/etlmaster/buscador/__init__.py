"""Buscador de intención y catálogo: datos y funciones puras.

La persona cuenta su tarea en llano y el buscador la traduce a su
pieza y su banco, con tarjetas por probabilidad y veto de lo negado.
El catálogo de plantillas se busca por palabras, raíces y sinónimos,
con el motivo del encaje. Sin interfaz ni ejecución: solo datos y
funciones puras.
"""

from .bases import (
    MAPA_SECTORIAL_BASE,
    MAPA_SECUNDARIAS_GENERAL_BASE,
    PLANTILLAS_GENERALES,
)
from .busqueda import buscar_catalogo, pregunta_busqueda
from .cuarentena import estado_cuarentena, huella_codigo, plan_medicion_sesion_r
from .fichas import DESTINO_BASE_PLANTILLA, destino_de_base, puntuar_busqueda
from .metadatos import filtros_catalogo, metadatos_plantilla
from .preguntas_guiadas import PAQUETES_R_CERRADO, PREGUNTAS_GUIADAS, PROBLEMAS
from .resolucion import resolver_intencion

__all__ = [
    "DESTINO_BASE_PLANTILLA",
    "MAPA_SECTORIAL_BASE",
    "MAPA_SECUNDARIAS_GENERAL_BASE",
    "PAQUETES_R_CERRADO",
    "PLANTILLAS_GENERALES",
    "PREGUNTAS_GUIADAS",
    "PROBLEMAS",
    "buscar_catalogo",
    "destino_de_base",
    "estado_cuarentena",
    "filtros_catalogo",
    "huella_codigo",
    "metadatos_plantilla",
    "plan_medicion_sesion_r",
    "pregunta_busqueda",
    "puntuar_busqueda",
    "resolver_intencion",
]
