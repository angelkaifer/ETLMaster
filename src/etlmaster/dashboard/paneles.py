"""Paneles del Dashboard: composición guardada del lienzo.

Un panel es la composición que la persona hace en la pestaña
Dashboard: qué piezas se ven, dónde y con qué tamaño, en una rejilla
de 12 columnas sin solapes. Los modos de vista (panel, historia,
mando y taller) cambian cómo se lee, nunca los datos.

La definición guardada es un valor compuesto y vive como JSON
validado en el borde: claves de más, tipos raros, solapes o piezas
fuera de la rejilla se corrigen de forma determinista o se rechazan
en lenguaje llano, nunca se guardan rotos. Las piezas pueden venir
de un resultado ya enviado al Dashboard (la cifra la sigue
calculando el productor; aquí solo se guarda la composición) o ser
piezas propias del lienzo. Copiar un panel a otro proyecto no copia
cifras de resultados ajenos: esas piezas quedan como texto que lo
dice.
"""

from .paneles_definicion import (  # noqa: F401
    _CLAVES_DEFINICION,
    _CLAVES_PIEZA,
    _CLAVES_RECETA,
    _CLAVES_RECETA_VISTA,
    _ID_SEGURO,
    _NO_SUMABLE,
    _ROLES_RECETA,
    _TIPO_DE_VISTA,
    COLUMNAS_REJILLA,
    FORMAS_GRAFICO,
    MAX_BANDAS_FLUJO,
    MAX_NODOS_FLUJO,
    MAX_PANELES_PROYECTO,
    MAX_PIEZAS_PANEL,
    MAX_VERSIONES_PANEL,
    MODOS_VISTA,
    PLANTILLAS_PANEL,
    VERSION_PANEL,
    VISTAS_ENVIADO,
    ZOOMS,
    _arranque,
    _completar_datos,
    _conservar_seleccion_caducada,
    _entero,
    _error,
    _grafico_ejemplo,
    _indicador_ejemplo,
    _interaccion,
    _pieza,
    _posicion,
    _solapan,
    _tabla_ejemplo,
    _texto_interaccion,
    definicion_desde_plantilla,
    definicion_por_defecto,
    resolver_solapes,
    validar_definicion,
    validar_receta,
    validar_receta_vista,
)
from .paneles_enviados import (  # noqa: F401
    _DINERO_ENVIADO,
    _FECHA_ENVIADO,
    _TITULOS_GENERICOS,
    _columnas_enviado,
    _decimales_vista,
    _es_numero,
    _etiqueta_enviado,
    _etiqueta_vista,
    _formato_enviado,
    _hueco_libre,
    _medida_vista,
    _motivo_no_sumable,
    cifra_kpi_enviada,
    compactar_definicion,
    compatibilidad_vista,
    definicion_arranque_enviados,
    filtros_arriba_enviados,
    definicion_para_otro_proyecto,
    duplicar_pieza,
    es_pieza_salud_arranque,
    hueco_rejilla_vista,
    naturaleza_enviado,
    vista_elegida,
    vista_enviado,
)

__all__ = [
    "COLUMNAS_REJILLA",
    "FORMAS_GRAFICO",
    "MAX_BANDAS_FLUJO",
    "MAX_NODOS_FLUJO",
    "MAX_PANELES_PROYECTO",
    "MAX_PIEZAS_PANEL",
    "MAX_VERSIONES_PANEL",
    "MODOS_VISTA",
    "PLANTILLAS_PANEL",
    "VERSION_PANEL",
    "VISTAS_ENVIADO",
    "ZOOMS",
    "cifra_kpi_enviada",
    "compactar_definicion",
    "compatibilidad_vista",
    "definicion_arranque_enviados",
    "filtros_arriba_enviados",
    "definicion_desde_plantilla",
    "definicion_para_otro_proyecto",
    "definicion_por_defecto",
    "duplicar_pieza",
    "es_pieza_salud_arranque",
    "hueco_rejilla_vista",
    "naturaleza_enviado",
    "resolver_solapes",
    "validar_definicion",
    "validar_receta",
    "validar_receta_vista",
    "vista_elegida",
    "vista_enviado",
]
