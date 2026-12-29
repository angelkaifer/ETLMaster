"""Catálogo de plantillas por tipo de negocio, como datos extensibles.

Cada plantilla es un dict declarativo: metadatos para el asistente
«¿Qué quieres resolver?» (sector, tipos de negocio, ritmo, palabras
clave, para quién, qué necesita y qué obtiene) y el flujo como grafo
(fuentes-hueco sin datos, pasos con sus entradas por clave, salida e
informe preparados). Añadir una plantilla nueva es añadir un dict a
``_CATALOGO``: la interfaz y la creación de proyecto no cambian.

Ninguna plantilla trae datos precargados: las fuentes quedan como
huecos que dicen qué archivo soltar y con qué columnas.
"""

import copy
import unicodedata

from .plantillas_base import (  # noqa: F401
    _ejemplo,
    _fuente,
    _hueco,
    _paso,
    _plantilla,
    _secundaria,
)
from .plantillas_generales_1 import _PLANTILLAS_GENERALES_1  # noqa: F401
from .plantillas_generales_2 import _PLANTILLAS_GENERALES_2  # noqa: F401
from .plantillas_sectoriales_1 import _PLANTILLAS_SECTORIALES_1  # noqa: F401
from .plantillas_sectoriales_2 import _PLANTILLAS_SECTORIALES_2  # noqa: F401

__all__ = [
    "CATEGORIAS_POR_SECTOR",
    "buscar_plantillas",
    "catalogo_contextualizadas",
    "catalogo_plantillas",
    "categorias_de_sector",
    "categorias_plantilla",
    "plantilla_por_id",
]


_CATALOGO = (
    _PLANTILLAS_SECTORIALES_1
    + _PLANTILLAS_SECTORIALES_2
    + _PLANTILLAS_GENERALES_1
    + _PLANTILLAS_GENERALES_2
)


def _ritmo_de_frecuencia(frecuencia: str) -> str:
    """Frecuencia de la tarea al ritmo que ya usa el asistente."""
    for ritmo in ("semanal", "mensual", "trimestral"):
        if ritmo in frecuencia:
            return ritmo
    return "cuando lo necesites"


def _contextualizada(tarea: dict, base: dict) -> dict:
    """Plantilla sectorial generada desde la base general de su patrón.

    Hereda fuentes-hueco, pasos y salida de la base (todo editable en
    el lienzo) y pone los nombres del sector: la tarea tal como la
    nombra su gente, qué se obtiene, qué suele venir mal, preguntas
    simples y mapeo de columnas esperadas a preguntas.
    """
    from etlmaster.trabajo.registro_tareas import OBJETIVO_PREGUNTA_POR_PATRON, preguntas_tarea

    plantilla = copy.deepcopy(base)
    plantilla.update(
        id=tarea["id"],
        nombre=tarea["nombre"],
        sector=tarea["sector"],
        tipos_negocio=[tarea["profesion"]],
        ritmo=_ritmo_de_frecuencia(tarea["frecuencia"]),
        para_quien=f"Para {tarea['profesion']}: {tarea['nombre'].lower()}.",
        necesitas=(f"Tu archivo de {tarea['profesion']} para «{tarea['nombre']}» (CSV o Excel)."),
        obtienes=f"Obtienes: {tarea['salida']}.",
        descripcion=(
            f"{tarea['nombre']}, con los nombres de tu sector. "
            f"Se hace {tarea['frecuencia']} y obtienes: {tarea['salida']}."
            + (
                f" Ojo con lo que suele venir mal: {tarea['errores_tipicos']}."
                if tarea["errores_tipicos"]
                else ""
            )
        ),
        que_no_hace=(
            "No decide por ti: deja el resultado preparado y editable "
            "para que lo revises antes de usarlo."
        ),
        # Intención, salida y errores típicos también buscan: la
        # persona escribe «quién no ha pagado» o «alumnos que
        # faltan», no el nombre exacto de la tarea.
        palabras_clave=[
            tarea["nombre"],
            tarea["sector"],
            tarea["profesion"],
            tarea["salida"],
            tarea["errores_tipicos"],
            *tarea["frases_intencion"],
            *tarea["sinonimos_sector"],
        ],
        tarea_llano=tarea["nombre"],
        ejemplo_guiado=None,
        preguntas=preguntas_tarea(tarea),
        contextualizada=True,
        tarea_id=tarea["id"],
        patron=tarea["patron"],
    )
    # Huecos con el nombre de la tarea y mapeo honesto: solo las
    # columnas que una pregunta renombra de verdad van mapeadas a
    # esa pregunta (ver OBJETIVO_PREGUNTA_POR_PATRON); pasar a filas
    # mapea sus columnas de meses a la pregunta de lista. El resto
    # de columnas esperadas no las nombra ninguna pregunta.
    objetivos = OBJETIVO_PREGUNTA_POR_PATRON.get(tarea["patron"], {})
    mapeo: dict[str, dict[str, str]] = {}
    for fuente in plantilla["fuentes"]:
        columnas = ", ".join(nombre for nombre, _tipo in fuente["columnas"])
        fuente["hueco"] = (
            f"Suelta aquí tu archivo de {tarea['profesion']} para "
            f"«{tarea['nombre']}» — CSV o Excel con {columnas}. Aún sin cargar"
        )
        mapeo_fuente: dict[str, str] = {}
        for nombre, _tipo in fuente["columnas"]:
            for pregunta_id, objetivo in objetivos.items():
                if nombre == objetivo:
                    mapeo_fuente[nombre] = pregunta_id
            if tarea["patron"] == "desdinamizar" and nombre not in mapeo_fuente:
                # Las columnas que pasan a filas (enero, febrero…)
                # son la respuesta en lista de la pregunta clave;
                # la que identifica la fila no se renombra.
                paso = next(
                    (p for p in plantilla["pasos"] if p["accion"] == "columnas_a_filas"),
                    None,
                )
                if paso and nombre in (paso["parametros"].get("columnas") or []):
                    mapeo_fuente[nombre] = "columna-clave"
        mapeo[fuente["clave"]] = mapeo_fuente
    plantilla["mapeo_columnas"] = mapeo
    return plantilla


# Categorías del catálogo: las sectoriales antiguas con sector
# compuesto («Academia y clínica», «Autónomo y gestoría») no crean
# una categoría duplicada junto a las contextualizadas de Academia,
# Clínica, Autónomo y Gestoría: aparecen en las dos categorías que
# nombran. En «Todos» cada plantilla sale una sola vez.
CATEGORIAS_POR_SECTOR: dict[str, list[str]] = {
    "Academia y clínica": ["Academia", "Clínica"],
    "Autónomo y gestoría": ["Autónomo", "Gestoría"],
}


def categorias_de_sector(sector: str) -> list[str]:
    """Categorías de filtro en las que aparece un sector."""
    return list(CATEGORIAS_POR_SECTOR.get(sector, [sector]))


def categorias_plantilla(plantilla: dict) -> list[str]:
    """Categorías de filtro de una plantilla, por su sector."""
    return categorias_de_sector(plantilla["sector"])


def catalogo_contextualizadas(sector: str = "") -> list[dict]:
    """Plantillas sectoriales contextualizadas del registro de tareas.

    Una por tarea estudiada (304 en 24 sectores), generadas desde la
    base general de su patrón. No entran en ``catalogo_plantillas``
    para no inflar «Todos»: se llega a ellas por su sector o
    buscando con las palabras de la tarea.
    """
    from etlmaster.trabajo.registro_tareas import TAREAS_ESTUDIADAS

    bases = {plantilla["id"]: plantilla for plantilla in _CATALOGO}
    return [
        _contextualizada(tarea, bases[tarea["base_id"]])
        for tarea in TAREAS_ESTUDIADAS
        if not sector or tarea["sector"] == sector
    ]


def catalogo_plantillas() -> list[dict]:
    """Catálogo completo como datos nuevos en cada llamada.

    Son las 64 de siempre (43 General + 21 sectoriales): las
    contextualizadas del registro de tareas van aparte, en
    ``catalogo_contextualizadas``, para no inflar «Todos».

    Returns:
        Lista de plantillas (copia profunda: mutarla no afecta al
        catálogo), en el orden de presentación del asistente.
    """
    return copy.deepcopy(list(_CATALOGO))


def plantilla_por_id(plantilla_id: str) -> dict | None:
    """Una plantilla por su id, o ``None`` si no existe.

    Resuelve también las sectoriales contextualizadas del registro
    de tareas (id ``ctx-…``), para que crear un proyecto desde una
    de ellas funcione igual que desde las 64 del catálogo.
    """
    for plantilla in _CATALOGO:
        if plantilla["id"] == plantilla_id:
            return copy.deepcopy(plantilla)
    from etlmaster.trabajo.registro_tareas import tarea_por_id

    tarea = tarea_por_id(plantilla_id)
    if tarea is None:
        return None
    base = next(p for p in _CATALOGO if p["id"] == tarea["base_id"])
    return _contextualizada(tarea, base)


def _sin_acentos(texto: str) -> str:
    """Texto en minúsculas y sin acentos, para buscar como se habla."""
    descompuesto = unicodedata.normalize("NFD", str(texto or "").lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


# Una sola regla de búsqueda para todo el catálogo, la misma que la
# del buscador de piezas: palabras vacías fuera, raíces verbales,
# sinónimos de intención y suma de campos con rareza.
def _campos_busqueda_plantilla(plantilla: dict) -> list[tuple[str, float, tuple]]:
    return [
        ("nombre", 10.0, (plantilla["nombre"],)),
        ("palabras", 9.0, tuple(plantilla["palabras_clave"])),
        ("sector", 4.0, (plantilla["sector"], *plantilla["tipos_negocio"])),
        ("descripcion", 3.0, (plantilla["descripcion"],)),
        (
            "descripcion",
            2.5,
            (
                plantilla.get("tarea_llano") or "",
                plantilla["para_quien"],
                plantilla["necesitas"],
                plantilla["obtienes"],
            ),
        ),
    ]


def buscar_plantillas(texto: str = "", sector: str = "", ritmo: str = "") -> list[dict]:
    """Plantillas ordenadas como en «¿Qué quieres resolver?».

    Misma regla que ``buscar_catalogo``: palabras vacías fuera,
    raíces verbales y sinónimos de intención («faltan» encuentra
    «faltas», «pagado» encuentra «impagos»), campos que suman con
    rareza y nombre exacto primero. El sector es un impulso, no un
    filtro, y el ritmo suma un poco. Puntúan como mucho las
    primeras 24 palabras distintas: repetir una palabra no suma más
    y un texto desbocado no hace la búsqueda lenta.

    Returns:
        Lista de ``{"plantilla": dict, "puntos": int, "motivo": str}``
        ordenada de más a menos encaje (empates: orden del catálogo).
    """
    from etlmaster.buscador.fichas import puntuar_busqueda

    puntuadas = []
    for orden, plantilla in enumerate(_CATALOGO):
        puntos, motivo = puntuar_busqueda(str(texto or ""), _campos_busqueda_plantilla(plantilla))
        motivos = [motivo] if motivo else []
        if sector and plantilla["sector"] == sector:
            # Impulso de sector, como en buscar_catalogo: sube lo de
            # tu sector sin esconder lo demás.
            puntos = round(puntos * 1.45 + 18) if puntos else 18
            motivos.append(f"es de tu tipo de negocio ({sector})")
        if ritmo and plantilla["ritmo"] == ritmo:
            puntos += 2
            motivos.append(f"está pensada para hacerlo {ritmo}")
        puntuadas.append(
            {
                "plantilla": copy.deepcopy(plantilla),
                "puntos": puntos,
                "motivo": " y ".join(motivos)[:190],
                "_orden": orden,
                # El nombre exacto manda sobre sector y ritmo: quien
                # escribe el nombre entero quiere esa plantilla.
                "_exacto": bool(texto)
                and _sin_acentos(plantilla["nombre"]) == _sin_acentos(str(texto).strip()),
            }
        )
    puntuadas.sort(key=lambda x: (not x["_exacto"], -x["puntos"], x["_orden"]))
    for puntuada in puntuadas:
        del puntuada["_orden"]
        del puntuada["_exacto"]
    return puntuadas
