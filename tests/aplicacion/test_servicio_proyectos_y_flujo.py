"""Servicio de aplicación: proyectos, llegada en bruto, flujo y salida.

Sin transporte: el servicio real sobre SQLite temporal, como lo
usará la API. Cubre crear, subir en bruto, guardar el lienzo,
ejecutar, descargar y que todo sigue ahí al reabrir la base.
"""

from pathlib import Path

import pytest

from etlmaster.aplicacion import FORMATOS_SALIDA, Servicio
from etlmaster.datos.persistencia import crear_repositorio

CLIENTES = (
    "nombre,email,importe\n"
    "Lucía Fernández,lucia@example.com,120.50\n"
    "Marcos Ruiz,marcos@example.com,85\n"
).encode()


@pytest.fixture
def servicio(tmp_path: Path):
    """Servicio con repositorio SQLite temporal."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


def _proyecto_con_salida(servicio: Servicio) -> tuple[str, str]:
    """Proyecto con clientes.csv y salida guardada; devuelve sus ids."""
    proyecto = servicio.crear_proyecto("Cierre mensual")
    servicio.subir_fuente(proyecto["id"], "clientes.csv", CLIENTES)
    flujo = servicio.obtener_flujo(proyecto["id"])
    fuente = next(n for n in flujo["nodos"] if n["tipo"] == "fuente")
    salida = {
        "id": "nodo-salida", "tipo": "salida", "accion": None,
        "fuente_id": None, "nombre": "Clientes limpios",
        "parametros": {}, "x": 40.0, "y": 460.0,
    }
    conexiones = [{"id": "c1", "origen_id": fuente["id"],
                   "destino_id": "nodo-salida"}]
    guardado = servicio.guardar_flujo(
        proyecto["id"], flujo["nodos"] + [salida], conexiones)
    assert guardado["ok"] is True
    return proyecto["id"], "nodo-salida"


def test_llegada_en_bruto_y_duplicado_rechazado(servicio: Servicio) -> None:
    """La fuente entra tal cual y la misma no entra dos veces."""
    proyecto = servicio.crear_proyecto("Cierre mensual")
    fuente = servicio.subir_fuente(proyecto["id"], "clientes.csv", CLIENTES)
    assert fuente["num_filas"] == 2
    assert [c["nombre"] for c in fuente["columnas"]] == [
        "nombre", "email", "importe"]
    with pytest.raises(ValueError):
        servicio.subir_fuente(proyecto["id"], "clientes.csv", CLIENTES)


def test_ejecutar_y_descargar_la_salida(servicio: Servicio) -> None:
    """Ejecutar guarda el resultado y la descarga lo lee de ahí."""
    proyecto_id, _nodo = _proyecto_con_salida(servicio)
    ejecucion = servicio.ejecutar_transformacion(proyecto_id)
    assert ejecucion["ejecucion"]["estado"] == "completada"
    assert ejecucion["ejecucion"]["filas_salida"] == 2
    salidas = servicio.listar_salidas(proyecto_id)
    assert [s["nombre"] for s in salidas] == ["Clientes limpios"]
    resultado = servicio.resultado_salida(proyecto_id, salidas[0]["id"])
    assert [f["nombre"] for f in resultado["filas"]] == [
        "Lucía Fernández", "Marcos Ruiz"]
    contenido, nombre, mime = servicio.descargar_salida(
        proyecto_id, salidas[0]["id"], "csv")
    assert nombre.startswith("Clientes limpios")
    assert mime.startswith("text/csv")
    assert "Lucía Fernández" in contenido.decode("utf-8-sig")
    assert "csv" in FORMATOS_SALIDA


def test_todo_sigue_al_reabrir_la_base(tmp_path: Path) -> None:
    """Persistencia del servicio: reabrir la base conserva el proyecto."""
    ruta = f"sqlite:///{tmp_path}/etlmaster.db"
    repo = crear_repositorio(ruta)
    servicio = Servicio(repo)
    proyecto_id, _nodo = _proyecto_con_salida(servicio)
    servicio.ejecutar_transformacion(proyecto_id)
    repo.cerrar()
    repo2 = crear_repositorio(ruta)
    try:
        servicio2 = Servicio(repo2)
        proyectos = servicio2.listar_proyectos()
        assert [p["nombre"] for p in proyectos] == ["Cierre mensual"]
        salidas = servicio2.listar_salidas(proyecto_id)
        assert salidas[0]["num_filas"] == 2
    finally:
        repo2.cerrar()


def test_exportar_e_importar_proyecto(servicio: Servicio) -> None:
    """El archivo de proyecto vuelve como proyecto nuevo, sin pisar."""
    proyecto_id, _nodo = _proyecto_con_salida(servicio)
    contenido, nombre, _mime = servicio.exportar_proyecto(proyecto_id)
    assert nombre.endswith(".etlmaster")
    revision = servicio.revisar_importacion(contenido)
    assert revision["nombre"] == "Cierre mensual"
    importado = servicio.importar_proyecto(contenido)
    assert importado["id"] != proyecto_id
    assert "importado" in importado["nombre"]


def test_proyecto_de_ejemplo(servicio: Servicio) -> None:
    """El ejemplo nace ejecutado: salida con filas y cuadro real.

    La visita guiada recorre sus pantallas: Salida enseña el
    resultado y el Dashboard su tabla por canal con filtro, la
    cifra del importe y el gráfico, sin esperar a R.
    """
    ejemplo = servicio.crear_proyecto_ejemplo()
    assert ejemplo["nombre"] == "Ejemplo: ventas del mes"
    assert ejemplo["descripcion"].startswith("Datos ficticios")
    assert ejemplo["num_fuentes"] == 1
    assert ejemplo["num_salidas"] == 1
    assert ejemplo["num_informes"] == 3
    assert ejemplo["ultima_ejecucion"] is not None
    salidas = servicio.listar_salidas(ejemplo["id"])
    assert salidas[0]["num_filas"] > 0
    panel = servicio.dashboard(ejemplo["id"])
    informes = {i["nombre"]: i for i in panel["informes"]}
    assert set(informes) == {
        "Ventas por canal", "Importe total por canal",
        "Ventas por canal en gráfico"}
    assert informes["Ventas por canal"]["tabla"]["filas"]
    assert informes["Importe total por canal"]["cifra_kpi"]["valor"] > 0
    grafico = informes["Ventas por canal en gráfico"]["grafico_banco"]
    assert grafico["tipo"] == "barras" and grafico["puntos"]
    filtros = panel["paneles"][0]["definicion"]["filtros"]
    assert [f["titulo"] for f in filtros] == ["Canal"]
    assert len(filtros[0]["datos"]["opciones"]) >= 2
