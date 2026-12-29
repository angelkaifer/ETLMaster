"""Validación y ejecución del flujo del lienzo (nodos y conexiones).

Ejecutar es explícito: este módulo solo calcula cuando la aplicación se
lo pide (muestra para preparar o ejecución completa), informa del
progreso paso a paso y se detiene entre pasos si se le pide. Un paso que
falla no contamina las demás ramas: su resultado lleva estado ``error``
y los pasos que dependen de él quedan ``omitido``, nunca con datos
inventados.
"""


from .flujo_ejecucion import (  # noqa: F401
    _PREFIJO_RECONCILIADO,
    _aviso_reconciliado_comprobacion,
    _ejecutar_caja,
    _reconciliar_errores_previos,
    ejecutar_flujo,
)
from .flujo_validacion import (  # noqa: F401
    ResultadoNodo,
    _clonar_nodo,
    _comprobar_sin_ciclos,
    _entradas_admitidas,
    _entradas_minimas,
    _es_puerto_caja,
    _orden_topologico,
    _tabla_de_salida,
    ancestros,
    descendientes,
    validar_flujo,
)

__all__ = [
    "ResultadoNodo",
    "ancestros",
    "descendientes",
    "ejecutar_flujo",
    "validar_flujo",
]
