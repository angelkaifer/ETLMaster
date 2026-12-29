"""Registro canónico único de tareas estudiadas por sector.

Una sola fuente de verdad: las 304 tareas de los 24 perfiles
estudiados, cada una con su sector, su patrón de resolución, su frecuencia, qué se obtiene
y qué suele venir mal en los datos. De este registro se generan las
plantillas sectoriales contextualizadas: cada tarea es una plantilla
con el nombre que usa la gente de ese sector, construida sobre la
plantilla general de su patrón, con preguntas simples (máximo 5) y
mapeo de columnas. Sin nombres de personas: solo sector y profesión.

Orden del registro: primero los sectores con más hueco de
descubrimiento (Academia, Municipal, Recursos humanos, Clínica,
Fábrica, Constructora) y después el resto.
"""

from __future__ import annotations

from .registro_tareas_intencion import (  # noqa: F401
    _INTENCION_POR_PATRON,
    GRUPOS_SINONIMOS_INTENCION,
    SINONIMOS_SECTOR,
    _sin_acentos_intencion,
    frases_intencion_tarea,
)
from .registro_tareas_preguntas import (  # noqa: F401
    _PREGUNTA_CLAVE,
    _PREGUNTA_MEDIDA,
    OBJETIVO_PREGUNTA_POR_PATRON,
    preguntas_tarea,
)
from .tareas_academia_gestoria import _TAREAS_ACADEMIA_GESTORIA  # noqa: F401
from .tareas_empresa_seguros import _TAREAS_EMPRESA_SEGUROS  # noqa: F401
from .tareas_energia_multisede import _TAREAS_ENERGIA_MULTISEDE  # noqa: F401

__all__ = [
    "GRUPOS_SINONIMOS_INTENCION",
    "OBJETIVO_PREGUNTA_POR_PATRON",
    "PATRON_BASE",
    "SECTORES_TAREAS",
    "SINONIMOS_SECTOR",
    "TAREAS_ESTUDIADAS",
    "destino_tarea",
    "frases_intencion_tarea",
    "preguntas_tarea",
    "resumen_cobertura",
    "tarea_por_id",
    "tareas_de_sector",
]


# clave de perfil -> sector visible y profesión en llano.
SECTORES_TAREAS: dict[str, dict] = {
    "academia": {"sector": "Academia", "profesion": "academia"},
    "municipal": {"sector": "Administración y municipal", "profesion": "administración municipal"},
    "rrhh": {"sector": "Recursos humanos", "profesion": "recursos humanos"},
    "clinica": {"sector": "Clínica", "profesion": "clínica"},
    "fabrica": {"sector": "Fábrica e industria", "profesion": "fábrica"},
    "constructora": {"sector": "Construcción", "profesion": "constructora"},
    "autonomo": {"sector": "Autónomo", "profesion": "autónomo"},
    "gestoria": {"sector": "Gestoría", "profesion": "gestoría y asesoría"},
    "empresa-analisis": {
        "sector": "Empresa y análisis",
        "profesion": "analista de datos de empresa",
    },
    "tienda": {"sector": "Comercio", "profesion": "tienda"},
    "comercio-online": {"sector": "Comercio online", "profesion": "tienda online"},
    "restaurante": {"sector": "Hostelería", "profesion": "restaurante"},
    "distribuidora": {"sector": "Distribución y almacén", "profesion": "distribuidora"},
    "inmobiliaria": {"sector": "Inmobiliaria", "profesion": "inmobiliaria"},
    "agencia": {"sector": "Agencia y marketing", "profesion": "agencia de marketing"},
    "correduria": {"sector": "Seguros", "profesion": "correduría de seguros"},
    "energia": {"sector": "Energía", "profesion": "asesoría energética"},
    "cooperativa": {"sector": "Cooperativa y campo", "profesion": "cooperativa"},
    "transporte": {"sector": "Transporte y flota", "profesion": "transporte y flota"},
    "alojamiento": {"sector": "Alojamiento y turismo", "profesion": "alojamiento"},
    "servicios-tecnicos": {"sector": "Servicios técnicos", "profesion": "servicios técnicos"},
    "fincas": {"sector": "Administración de fincas", "profesion": "administración de fincas"},
    "integrador": {"sector": "Integración de datos", "profesion": "integración de datos"},
    "multisede": {"sector": "Cadena multisede", "profesion": "cadena multisede"},
}

# Patrón de resolución -> (plantilla general base, variante que encaja).
# La sectorial es la base general contextualizada con los nombres del
# sector; el flujo se hereda de la base y sigue siendo editable.
PATRON_BASE: dict[str, tuple[str, str]] = {
    "unir": ("gen-juntar-dos-archivos", "todo-primer-archivo"),
    "agrupar": ("sec-agrupar-total", "total-por-grupo"),
    "vencimientos": ("sec-vencimientos-proximos", "solo-vencidos"),
    "excepciones": ("sec-excepciones-reglas", "apartar-excepciones"),
    "anti_join": ("sec-sin-pareja", "principal-sin-pareja"),
    "ratio": ("sec-ratio-rendimiento", "coste-por-unidad"),
    "desdinamizar": ("gen-girar-tabla", "columnas-a-filas"),
    "apilar": ("sec-apilar-archivos", "apilar-con-origen"),
    "reglas": ("sec-excepciones-reglas", "marcar-excepciones"),
    "deduplicar": ("sec-duplicados-calidad", "solo-repetidos"),
    "conciliar": ("gen-juntar-dos-archivos", "solo-coincidencias"),
    "ranking": ("gen-ranking-n-primeros", "mayores-primero"),
}

# (id, clave de sector, tarea con las palabras del sector, patrón,
#  frecuencia, qué se obtiene, qué suele venir mal)
_TAREAS: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    _TAREAS_ACADEMIA_GESTORIA + _TAREAS_EMPRESA_SEGUROS + _TAREAS_ENERGIA_MULTISEDE
)


def _tarea(fila: tuple[str, str, str, str, str, str, str]) -> dict:
    id_, clave, nombre, patron, frecuencia, salida, errores = fila
    base_id, variante_id = PATRON_BASE[patron]
    tarea = {
        "id": id_,
        "clave_sector": clave,
        "sector": SECTORES_TAREAS[clave]["sector"],
        "profesion": SECTORES_TAREAS[clave]["profesion"],
        "nombre": nombre,
        "patron": patron,
        "frecuencia": frecuencia,
        "salida": salida,
        "errores_tipicos": errores,
        "base_id": base_id,
        "variante_id": variante_id,
        "sinonimos_sector": list(SINONIMOS_SECTOR.get(clave, ())),
    }
    tarea["frases_intencion"] = frases_intencion_tarea(tarea)
    return tarea


TAREAS_ESTUDIADAS: tuple[dict, ...] = tuple(_tarea(fila) for fila in _TAREAS)
_POR_ID = {tarea["id"]: tarea for tarea in TAREAS_ESTUDIADAS}


def tarea_por_id(tarea_id: str) -> dict | None:
    """Una tarea del registro por su id, o ``None`` si no existe."""
    tarea = _POR_ID.get(tarea_id)
    return dict(tarea) if tarea else None


def destino_tarea(tarea: dict) -> list[dict]:
    """Pieza y banco donde aterriza una tarea estudiada.

    Se deriva de su plantilla base: las de ratio y las de ranking
    aterrizan en Trabajo, en la ``calculadora`` y en el orden clásico.

    Args:
        tarea: una tarea del registro, con su ``base_id``.

    Returns:
        Lista de destinos declarados de su base.
    """
    from etlmaster.buscador.fichas import destino_de_base

    return destino_de_base(str(tarea.get("base_id") or ""))


def tareas_de_sector(sector: str) -> list[dict]:
    """Tareas de un sector visible, en orden del registro."""
    return [dict(t) for t in TAREAS_ESTUDIADAS if t["sector"] == sector]


def resumen_cobertura() -> dict:
    """Cuentas del registro: total, por sector y por patrón."""
    por_sector: dict[str, int] = {}
    por_patron: dict[str, int] = {}
    for tarea in TAREAS_ESTUDIADAS:
        por_sector[tarea["sector"]] = por_sector.get(tarea["sector"], 0) + 1
        por_patron[tarea["patron"]] = por_patron.get(tarea["patron"], 0) + 1
    return {
        "total_tareas": len(TAREAS_ESTUDIADAS),
        "sectores": len(por_sector),
        "por_sector": por_sector,
        "por_patron": por_patron,
    }
