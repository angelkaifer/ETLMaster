"""Conceptos de intención presentes en la frase, por tramos.

La frase normalizada se lee por conceptos, no por frases memorizadas:
el léxico enciende los conceptos de raíz y cada tramo de reglas de
estructura enciende o apaga los suyos en orden, compartiendo el
conjunto de conceptos y un contexto con lo que un tramo deja al
siguiente. El resultado es el conjunto final de conceptos de tarea.
"""

from .conceptos_banco_correcto import aplicar_banco_correcto
from .conceptos_conceptos_generales_1 import aplicar_conceptos_generales_1
from .conceptos_conceptos_generales_2 import aplicar_conceptos_generales_2
from .conceptos_estructura_1 import aplicar_estructura_1
from .conceptos_estructura_2 import aplicar_estructura_2
from .conceptos_estructura_3 import aplicar_estructura_3
from .conceptos_estructura_4 import aplicar_estructura_4
from .conceptos_estructura_5 import aplicar_estructura_5
from .conceptos_estructura_6 import aplicar_estructura_6
from .conceptos_estructura_7 import aplicar_estructura_7
from .conceptos_negacion_1 import aplicar_negacion_1
from .conceptos_negacion_2 import aplicar_negacion_2
from .conceptos_negacion_3 import aplicar_negacion_3
from .conceptos_negacion_4 import aplicar_negacion_4
from .conceptos_negacion_5 import aplicar_negacion_5
from .conceptos_oficio_llano_1 import aplicar_oficio_llano_1
from .conceptos_oficio_manda_1 import aplicar_oficio_manda_1
from .conceptos_oficio_manda_2 import aplicar_oficio_manda_2
from .conceptos_oficio_manda_3 import aplicar_oficio_manda_3
from .conceptos_oficio_manda_4 import aplicar_oficio_manda_4
from .conceptos_oficio_manda_5 import aplicar_oficio_manda_5
from .conceptos_oficio_manda_6 import aplicar_oficio_manda_6
from .conceptos_relaciones_1 import aplicar_relaciones_1
from .conceptos_relaciones_2 import aplicar_relaciones_2
from .conceptos_relaciones_3 import aplicar_relaciones_3
from .conceptos_sinonimos_1 import aplicar_sinonimos_1
from .conceptos_sinonimos_2 import aplicar_sinonimos_2
from .conceptos_sinonimos_3 import aplicar_sinonimos_3
from .conceptos_sinonimos_4 import aplicar_sinonimos_4
from .lexico_intencion import _LEXICO_INTENCION, _hay_raiz

__all__ = ["_conceptos_de_intencion"]


def _conceptos_de_intencion(tokens: list[str]) -> set[str]:
    """Conceptos de tarea presentes en la consulta normalizada."""
    conceptos = {
        nombre for nombre, raices in _LEXICO_INTENCION.items()
        if _hay_raiz(tokens, raices)
    }
    contexto = {"texto": " " + " ".join(tokens) + " "}
    aplicar_relaciones_1(tokens, conceptos, contexto)
    aplicar_relaciones_2(tokens, conceptos, contexto)
    aplicar_relaciones_3(tokens, conceptos, contexto)
    aplicar_oficio_llano_1(tokens, conceptos, contexto)
    aplicar_negacion_1(tokens, conceptos, contexto)
    aplicar_negacion_2(tokens, conceptos, contexto)
    aplicar_negacion_3(tokens, conceptos, contexto)
    aplicar_negacion_4(tokens, conceptos, contexto)
    aplicar_negacion_5(tokens, conceptos, contexto)
    aplicar_oficio_manda_1(tokens, conceptos, contexto)
    aplicar_oficio_manda_2(tokens, conceptos, contexto)
    aplicar_oficio_manda_3(tokens, conceptos, contexto)
    aplicar_oficio_manda_4(tokens, conceptos, contexto)
    aplicar_oficio_manda_5(tokens, conceptos, contexto)
    aplicar_estructura_1(tokens, conceptos, contexto)
    aplicar_estructura_2(tokens, conceptos, contexto)
    aplicar_estructura_3(tokens, conceptos, contexto)
    aplicar_estructura_4(tokens, conceptos, contexto)
    aplicar_estructura_5(tokens, conceptos, contexto)
    aplicar_estructura_6(tokens, conceptos, contexto)
    aplicar_estructura_7(tokens, conceptos, contexto)
    aplicar_oficio_manda_6(tokens, conceptos, contexto)
    aplicar_banco_correcto(tokens, conceptos, contexto)
    aplicar_conceptos_generales_1(tokens, conceptos, contexto)
    aplicar_conceptos_generales_2(tokens, conceptos, contexto)
    aplicar_sinonimos_1(tokens, conceptos, contexto)
    aplicar_sinonimos_2(tokens, conceptos, contexto)
    aplicar_sinonimos_3(tokens, conceptos, contexto)
    aplicar_sinonimos_4(tokens, conceptos, contexto)
    return conceptos
