"""Filtros del catálogo y metadatos de cada plantilla.

General va segunda, tras Todos, y primero en Todos. Cada plantilla
enseña sus variantes con la común preseleccionada y el ajuste de
columnas aparte. Las contextualizadas del registro de tareas llevan
sus preguntas simples y su mapeo de columnas sobre su base.
"""

import unicodedata
from copy import deepcopy

from .bases import (
    _BASE_POR_ID,
    MAPA_SECTORIAL_BASE,
    MAPA_SECUNDARIAS_GENERAL_BASE,
)

__all__ = [
    "_preseleccionada",
    "_sin_acentos",
    "filtros_catalogo",
    "metadatos_plantilla",
]


def _sin_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c)
    ).strip()


def filtros_catalogo(sectores=()) -> list[str]:
    """Filtros del catálogo: Todos, General segunda, después los sectores.

    ``sectores`` son los sectores existentes en su orden; se retiran
    duplicados y los antiguos «Todos», «General» y «Problemas frecuentes»
    (las secundarias pasan a General).
    """
    salida = ["Todos", "General"]
    for sector in sectores or ():
        if not isinstance(sector, str):
            raise TypeError(f"sector debe ser texto, no {type(sector).__name__}")
        limpio = sector.strip()
        if (
            limpio
            and _sin_acentos(limpio)
            not in {
                "todos",
                "general",
                "problemas frecuentes",
            }
            and limpio not in salida
        ):
            salida.append(limpio)
    return salida


def _preseleccionada(base: dict) -> dict:
    return next(v for v in base["variantes"] if v["preseleccionada"])


def _tarea_contextualizada(plantilla_id: str) -> dict | None:
    """Tarea del registro canónico si el id es contextualizada."""
    from etlmaster.trabajo.registro_tareas import tarea_por_id

    return tarea_por_id(plantilla_id)


def metadatos_plantilla(plantilla_id: str) -> dict:
    """Metadatos de una base general, sectorial, secundaria o General actual.

    Las sectoriales contextualizadas del registro de tareas (id
    ``ctx-…``) llevan tipo ``sector_contextualizada``, sus preguntas
    simples y su mapeo de columnas, sobre la base de su patrón.
    """
    tarea = _tarea_contextualizada(plantilla_id)
    if tarea is not None:
        from etlmaster.trabajo.plantillas import plantilla_por_id
        from etlmaster.trabajo.registro_tareas import preguntas_tarea

        base = _BASE_POR_ID[tarea["base_id"]]
        variante = next(v for v in base["variantes"] if v["id"] == tarea["variante_id"])
        real = plantilla_por_id(plantilla_id) or {}
        return {
            "plantilla_id": plantilla_id,
            "nombre": tarea["nombre"],
            "tipo": "sector_contextualizada",
            "sector": tarea["sector"],
            "base_id": base["id"],
            "base_nombre": base["nombre"],
            "descripcion": real.get("descripcion", base["descripcion"]),
            "necesitas": real.get("necesitas", base["necesitas"]),
            "obtienes": real.get("obtienes", base["obtienes"]),
            "palabras": [
                tarea["nombre"],
                tarea["sector"],
                tarea["salida"],
                tarea["errores_tipicos"],
                *tarea["frases_intencion"],
            ],
            "selector_variantes": "visible",
            "variantes": deepcopy(base["variantes"]),
            "ajustes": [deepcopy(base["ajuste_columnas"])] if base["ajuste_columnas"] else [],
            "ajuste_columnas": deepcopy(base["ajuste_columnas"]),
            "variante_preseleccionada": tarea["variante_id"],
            "variante_preseleccionada_nombre": variante["nombre"],
            "preguntas": preguntas_tarea(tarea),
            "mapeo_columnas": real.get("mapeo_columnas", {}),
            "tarea_id": tarea["id"],
            "frecuencia": tarea["frecuencia"],
            "errores_tipicos": tarea["errores_tipicos"],
        }
    if plantilla_id in _BASE_POR_ID:
        base = _BASE_POR_ID[plantilla_id]
        tipo, sector, variante_id = "general", "General", _preseleccionada(base)["id"]
        nombre, palabras = base["nombre"], base["palabras"]
    elif plantilla_id in MAPA_SECTORIAL_BASE:
        mapa = MAPA_SECTORIAL_BASE[plantilla_id]
        base, tipo = _BASE_POR_ID[mapa["base_id"]], "sector"
        sector, variante_id = mapa["sector"], mapa["variante_preseleccionada"]
        nombre, palabras = mapa["nombre"], mapa["palabras"]
    elif plantilla_id in MAPA_SECUNDARIAS_GENERAL_BASE:
        mapa = MAPA_SECUNDARIAS_GENERAL_BASE[plantilla_id]
        base, tipo = _BASE_POR_ID[mapa["base_id"]], "general"
        sector, variante_id = "General", mapa["variante_preseleccionada"]
        nombre, palabras = mapa["nombre"], mapa["palabras"]
    else:
        raise KeyError(f"plantilla desconocida: {plantilla_id!r}")
    variante = next(v for v in base["variantes"] if v["id"] == variante_id)
    return {
        "plantilla_id": plantilla_id,
        "nombre": nombre,
        "tipo": tipo,
        "sector": sector,
        "base_id": base["id"],
        "base_nombre": base["nombre"],
        "descripcion": base["descripcion"],
        "necesitas": base["necesitas"],
        "obtienes": base["obtienes"],
        "palabras": list(palabras),
        "selector_variantes": "visible",
        "variantes": deepcopy(base["variantes"]),
        "ajustes": [deepcopy(base["ajuste_columnas"])] if base["ajuste_columnas"] else [],
        "ajuste_columnas": deepcopy(base["ajuste_columnas"]),
        "variante_preseleccionada": variante_id,
        "variante_preseleccionada_nombre": variante["nombre"],
        "preguntas": [],
        "mapeo_columnas": {},
        "tarea_id": None,
    }
