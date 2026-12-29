"""Pruebas del registro de tareas y del catálogo de plantillas."""

from etlmaster.trabajo.plantillas import (
    catalogo_contextualizadas,
    catalogo_plantillas,
    categorias_plantilla,
    plantilla_por_id,
)
from etlmaster.trabajo.registro_tareas import (
    TAREAS_ESTUDIADAS,
    frases_intencion_tarea,
    preguntas_tarea,
    resumen_cobertura,
    tarea_por_id,
    tareas_de_sector,
)


def test_registro_completo_por_sectores():
    cobertura = resumen_cobertura()
    assert cobertura["total_tareas"] == 304
    assert cobertura["sectores"] == 24
    assert len(TAREAS_ESTUDIADAS) == 304
    assert sum(cobertura["por_sector"].values()) == 304
    assert len(tareas_de_sector("Academia")) == 15


def test_tarea_por_id_y_desconocida():
    tarea = tarea_por_id("ctx-academia-riesgo-abandono")
    assert tarea["sector"] == "Academia"
    assert tarea["patron"] == "reglas"
    assert tarea["base_id"] == "sec-excepciones-reglas"
    assert tarea_por_id("no-existe") is None


def test_preguntas_y_frases_de_una_tarea():
    tarea = tarea_por_id("ctx-academia-riesgo-abandono")
    preguntas = preguntas_tarea(tarea)
    assert 1 <= len(preguntas) <= 5
    assert preguntas[0]["id"] == "archivo"
    frases = frases_intencion_tarea(tarea)
    assert len(frases) >= 3
    assert sum("Riesgo abandono" in frase for frase in frases) >= 3


def test_catalogo_plantillas_y_contextualizadas():
    catalogo = catalogo_plantillas()
    assert len(catalogo) == 64
    assert len({plantilla["id"] for plantilla in catalogo}) == 64
    contextualizadas = catalogo_contextualizadas()
    assert len(contextualizadas) == 304
    assert len(catalogo_contextualizadas("Academia")) == 15


def test_plantilla_por_id_y_categorias():
    plantilla = plantilla_por_id("conciliar-banco-facturas")
    assert plantilla["nombre"] == "Conciliar banco con facturas"
    assert categorias_plantilla(plantilla) == ["Autónomo", "Gestoría"]
    assert plantilla_por_id("no-existe") is None
