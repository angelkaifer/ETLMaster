"""Programación desde el servicio: crear, pausar, ruta vigilada, borrar.

La pasada completa con destino y reintentos se prueba en su
sitio; aquí el ciclo de vida que la pantalla Programar usa.
"""

import time
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio


@pytest.fixture
def servicio(tmp_path: Path):
    """Servicio con el proyecto de ejemplo y su ruta vigilada."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo)
    proyecto = servicio.crear_proyecto_ejemplo()
    servicio.proyecto_prueba = proyecto["id"]
    ruta = tmp_path / "ventas_sucias.csv"
    ejemplos = Path(__file__).resolve().parents[2] / "ejemplos"
    ruta.write_bytes((ejemplos / "ventas_sucias.csv").read_bytes())
    fuente = servicio.repo.listar_fuentes(proyecto["id"])[0]
    declarada = servicio.declarar_ruta_vigilada(
        proyecto["id"], fuente.id, str(ruta))
    assert "guardada" in declarada["mensaje"]
    yield servicio
    servicio.detener_programador()
    repo.cerrar()


def test_crear_pausar_activar_y_borrar(servicio: Servicio) -> None:
    """La programación nace activa con su próxima vez calculada."""
    creada = servicio.crear_programacion(
        servicio.proyecto_prueba,
        {"nombre": "Ventas de cada mañana", "frecuencia": "diaria",
         "hora": "07:30"})
    assert creada["activa"] is True
    assert creada["proxima_en"]
    pausada = servicio.activar_programacion(
        servicio.proyecto_prueba, creada["id"], False)
    assert pausada["activa"] is False
    activada = servicio.activar_programacion(
        servicio.proyecto_prueba, creada["id"], True)
    assert activada["activa"] is True
    listado = servicio.listar_programaciones(servicio.proyecto_prueba)
    assert len(listado["programaciones"]) == 1
    borrada = servicio.borrar_programacion(
        servicio.proyecto_prueba, creada["id"])
    assert borrada["ok"] is True
    assert servicio.listar_programaciones(
        servicio.proyecto_prueba)["programaciones"] == []


def test_ejecutar_ahora_deja_historial(servicio: Servicio) -> None:
    """«Ejecutar ahora» corre la pasada y queda en el historial."""
    creada = servicio.crear_programacion(
        servicio.proyecto_prueba,
        {"nombre": "Prueba", "frecuencia": "diaria", "hora": "07:30"})
    servicio.ejecutar_programacion_ahora(
        servicio.proyecto_prueba, creada["id"])
    historial = []
    for _ in range(100):
        listado = servicio.listar_programaciones(servicio.proyecto_prueba)
        historial = listado["programaciones"][0]["historial"]
        if historial and historial[0].get("estado") not in (
                None, "en_curso", "ejecutando"):
            break
        time.sleep(0.1)
    assert historial, "la pasada no dejó historial"
    assert historial[0]["estado"] in ("terminada", "completada", "con_errores", "error")
