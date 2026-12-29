"""CSV de salida con decimales con coma o con punto.

Con coma, columnas con punto y coma como Excel en español; con
punto, columnas con coma como esperan los programas que leen
decimales con punto. La elección se recuerda por salida y por
destino programado; sin elegir, coma como siempre.
"""

import csv
import io
import time
from decimal import Decimal
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.entrada.formatos import leer_archivo
from etlmaster.salida.escritores_texto import escribir_csv
from fabricas import hacer_tabla


def _tabla():
    """Importes con miles, decimales, negativos y texto con coma."""
    return hacer_tabla(
        [("cliente", "texto"), ("importe", "numero"),
         ("importe texto", "numero"), ("parte", "porcentaje")],
        [
            {"cliente": "García, Ana", "importe": 1234567.89,
             "importe texto": "1.234,56", "parte": 28.5},
            {"cliente": "Luis", "importe": -1234.56,
             "importe texto": "20.00", "parte": "12,5 %"},
            {"cliente": "Eva", "importe": Decimal("45.99"),
             "importe texto": "45,99", "parte": 10},
        ],
    )


def test_csv_con_coma_como_siempre():
    texto = escribir_csv(_tabla()).decode("utf-8-sig")
    assert "cliente;importe;importe texto;parte" in texto
    assert "García, Ana;1234567,89;1.234,56;28,5 %" in texto
    assert "Luis;-1234,56;20,00;12,5 %" in texto
    assert "Eva;45,99;45,99;10 %" in texto


def test_csv_con_punto_columnas_con_coma_sin_miles():
    texto = escribir_csv(_tabla(), "punto").decode("utf-8-sig")
    assert "cliente,importe,importe texto,parte" in texto
    assert '"García, Ana",1234567.89,1234.56,28.5 %' in texto
    assert "Luis,-1234.56,20.00,12.5 %" in texto
    assert "Eva,45.99,45.99,10 %" in texto
    assert "'-" not in texto


def test_decimal_inventado_se_rechaza_en_llano():
    with pytest.raises(ValueError, match="con coma o con punto"):
        escribir_csv(_tabla(), "guion")


@pytest.mark.parametrize("decimal", ["coma", "punto"])
def test_reabrir_en_el_propio_programa(decimal):
    columnas, filas = leer_archivo(
        "salida.csv", escribir_csv(_tabla(), decimal))
    assert list(columnas) == [
        "cliente", "importe", "importe texto", "parte"]
    assert filas[0]["cliente"] == "García, Ana"
    assert float(str(filas[0]["importe"]).replace(",", ".")) == 1234567.89
    assert float(str(filas[1]["importe"]).replace(",", ".")) == -1234.56


def test_reabrir_fuera_con_los_valores_por_defecto():
    # Fuera: el lector csv de Python sin tocar nada (coma y punto)
    # lee el de punto como números; el de coma, con su separador.
    texto = escribir_csv(_tabla(), "punto").decode("utf-8-sig")
    filas = list(csv.DictReader(io.StringIO(texto)))
    assert float(filas[0]["importe"]) == 1234567.89
    assert float(filas[0]["importe texto"]) == 1234.56
    assert float(filas[1]["importe"]) == -1234.56
    texto_coma = escribir_csv(_tabla(), "coma").decode("utf-8-sig")
    filas_coma = list(csv.DictReader(
        io.StringIO(texto_coma), delimiter=";"))
    assert filas_coma[0]["importe"] == "1234567,89"


@pytest.fixture
def servicio(tmp_path: Path):
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


CLIENTES = (
    "nombre,importe\n"
    "Lucía Fernández,120.50\n"
    "Marcos Ruiz,-1234.56\n"
).encode()


def _proyecto_con_salida(servicio: Servicio) -> str:
    proyecto = servicio.crear_proyecto("Cierre mensual")
    servicio.subir_fuente(proyecto["id"], "clientes.csv", CLIENTES)
    flujo = servicio.obtener_flujo(proyecto["id"])
    fuente = next(n for n in flujo["nodos"] if n["tipo"] == "fuente")
    salida = {
        "id": "nodo-salida", "tipo": "salida", "accion": None,
        "fuente_id": None, "nombre": "Clientes limpios",
        "parametros": {}, "x": 40.0, "y": 460.0,
    }
    guardado = servicio.guardar_flujo(
        proyecto["id"], flujo["nodos"] + [salida],
        [{"id": "c1", "origen_id": fuente["id"],
          "destino_id": "nodo-salida"}])
    assert guardado["ok"] is True
    servicio.ejecutar_transformacion(proyecto["id"])
    return proyecto["id"]


def test_la_eleccion_se_recuerda_por_salida(servicio: Servicio):
    proyecto_id = _proyecto_con_salida(servicio)
    salida = servicio.listar_salidas(proyecto_id)[0]
    assert salida["decimal_csv"] == "coma"
    contenido, _n, _m = servicio.descargar_salida(
        proyecto_id, salida["id"], "csv", decimal_csv="punto")
    texto = contenido.decode("utf-8-sig")
    assert "Lucía Fernández,120.5" in texto
    assert "Marcos Ruiz,-1234.56" in texto
    # Recordada: reabrir la lista y descargar sin elegir sale igual,
    # también tras reejecutar el flujo.
    servicio.ejecutar_transformacion(proyecto_id)
    salida = servicio.listar_salidas(proyecto_id)[0]
    assert salida["decimal_csv"] == "punto"
    contenido, _n, _m = servicio.descargar_salida(
        proyecto_id, salida["id"], "csv")
    assert "Marcos Ruiz,-1234.56" in contenido.decode("utf-8-sig")
    # Y se puede volver a coma, que también queda recordada.
    contenido, _n, _m = servicio.descargar_salida(
        proyecto_id, salida["id"], "csv", decimal_csv="coma")
    assert "Marcos Ruiz;-1234,56" in contenido.decode("utf-8-sig")
    assert servicio.listar_salidas(proyecto_id)[0]["decimal_csv"] == "coma"
    with pytest.raises(ValueError, match="con coma o con punto"):
        servicio.descargar_salida(
            proyecto_id, salida["id"], "csv", decimal_csv="guion")


def test_programar_deja_el_csv_con_el_decimal_guardado(
        servicio: Servicio, tmp_path: Path):
    proyecto_id = _proyecto_con_salida(servicio)
    salida = servicio.listar_salidas(proyecto_id)[0]
    ruta = tmp_path / "clientes.csv"
    ruta.write_bytes(CLIENTES)
    fuente = servicio.repo.listar_fuentes(proyecto_id)[0]
    declarada = servicio.declarar_ruta_vigilada(
        proyecto_id, fuente.id, str(ruta))
    assert "guardada" in declarada["mensaje"]
    carpeta = tmp_path / "entrega"
    carpeta.mkdir()
    creada = servicio.crear_programacion(proyecto_id, {
        "nombre": "Cada mañana", "frecuencia": "diaria",
        "hora": "07:30",
        "destino": {"carpeta": str(carpeta), "salida_id": salida["id"],
                    "formato": "csv", "decimal_csv": "punto",
                    "incluir_personales": True},
    })
    assert creada["destino"]["decimal_csv"] == "punto"
    assert "decimales con punto" in creada["destino_texto"]
    servicio.ejecutar_programacion_ahora(proyecto_id, creada["id"])
    historial = []
    for _ in range(100):
        listado = servicio.listar_programaciones(proyecto_id)
        historial = listado["programaciones"][0]["historial"]
        if historial and historial[0].get("estado") not in (
                None, "en_curso", "ejecutando"):
            break
        time.sleep(0.1)
    assert historial and historial[0]["destino_archivo"]
    texto = Path(historial[0]["destino_archivo"]).read_text(
        encoding="utf-8-sig")
    assert "Marcos Ruiz,-1234.56" in texto
    # Reabierta en el formulario: la elección sigue guardada.
    listado = servicio.listar_programaciones(proyecto_id)
    destino = listado["programaciones"][0]["destino"]
    assert destino["decimal_csv"] == "punto"
    with pytest.raises(ValueError, match="con coma o con punto"):
        servicio.crear_programacion(proyecto_id, {
            "nombre": "Mala", "frecuencia": "diaria", "hora": "08:00",
            "destino": {"carpeta": str(carpeta),
                        "salida_id": salida["id"], "formato": "csv",
                        "decimal_csv": "guion",
                        "incluir_personales": False},
        })
