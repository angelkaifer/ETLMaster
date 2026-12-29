"""Buscador integrado con el servicio: catálogo, plantillas y banco.

La persona cuenta su tarea, el catálogo propone tarjetas y la
pregunta guiada crea la pieza real en el banco R.
"""

from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.banco_r.banco import CATALOGO_PIEZAS
from etlmaster.buscador.cuarentena import huella_codigo
from etlmaster.datos.persistencia import crear_repositorio


@pytest.fixture
def servicio(tmp_path: Path):
    """Servicio con repositorio SQLite temporal."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


def test_catalogo_y_plantillas(servicio: Servicio) -> None:
    """Catálogo completo: problemas, preguntas guiadas y plantillas."""
    plantillas = servicio.listar_plantillas()
    assert len(plantillas) == 368
    assert sum(p["tipo_catalogo"] != "sector_contextualizada"
               for p in plantillas) == 64
    catalogo = servicio.catalogo_buscador()
    assert len(catalogo["problemas"]) == 54
    assert len(catalogo["preguntas_guiadas"]) == 50
    assert catalogo["filtros"][:2] == ["Todos", "General"]
    primera = servicio.buscar_plantillas("sin pareja")[0]
    assert primera["plantilla_id"] == "gen-juntar-dos-archivos"
    assert primera["variante_id"] == "lo-que-no-tiene-pareja"


def test_resolver_intencion_en_llano(servicio: Servicio) -> None:
    """Contar la tarea devuelve la pieza de su banco, destacada."""
    tarjetas = servicio.resolver_intencion("quiero juntar dos archivos")
    assert tarjetas
    assert tarjetas[0]["pieza_id"] == "unir_tablas"
    assert tarjetas[0]["destacada"] is True


def test_variante_de_plantilla_aplicada(servicio: Servicio) -> None:
    """La variante deja el lienzo montado con su ajuste de columnas."""
    proyecto = servicio.crear_proyecto_desde_plantilla(
        "gen-juntar-dos-archivos", "lo-que-no-tiene-pareja", ["entidad"])
    flujo = servicio.obtener_flujo(proyecto["id"])
    acciones = [n for n in flujo["nodos"] if n.get("accion")]
    unir = next(n for n in acciones if n["accion"] == "unir_tablas")
    assert unir["parametros"]["modo"] == "solo_sin_coincidencia_principal"
    assert acciones[-1]["accion"] == "seleccionar_renombrar"


def test_pregunta_crea_pieza_real_en_el_banco(servicio: Servicio) -> None:
    """La pregunta guiada crea su pieza; el comodín abre «Mi código R»."""
    assert len(CATALOGO_PIEZAS) == 69
    proyecto = servicio.crear_proyecto("análisis")
    banco = servicio.crear_pieza_desde_pregunta(proyecto["id"], "pregunta-09")
    assert [p["tipo"] for p in banco["piezas"]] == ["variante_anova"]
    banco = servicio.crear_pieza_desde_pregunta(proyecto["id"], "pregunta-39")
    assert banco["piezas"][-1]["tipo"] == "mi_codigo_r"
    codigo = banco["piezas"][-1]["parametros"]["codigo_r_editado"]
    assert "comodín" in codigo.lower()


def test_cuarentena_por_huella(servicio: Servicio) -> None:
    """Código importado sin aprobar no ejecuta hasta aprobar su huella."""
    proyecto = servicio.crear_proyecto("importado")
    banco = servicio.crear_pieza_desde_pregunta(proyecto["id"], "pregunta-39")
    pieza = banco["piezas"][-1]
    codigo = pieza["parametros"]["codigo_r_editado"]
    pieza["parametros"]["codigo_importado_sin_aprobar"] = True
    pieza["parametros"]["huella_codigo_importado"] = huella_codigo(codigo)
    pieza["parametros"]["huellas_codigo_aprobadas"] = []
    guardado = servicio.guardar_banco(
        proyecto["id"], banco["piezas"], banco["cables"])
    assert guardado["piezas"][-1]["cuarentena"]["puede_ejecutar"] is False
    pieza = guardado["piezas"][-1]
    pieza["parametros"]["aprobar_codigo_huella"] = huella_codigo(codigo)
    guardado = servicio.guardar_banco(
        proyecto["id"], guardado["piezas"], guardado["cables"])
    assert guardado["piezas"][-1]["cuarentena"] is None
