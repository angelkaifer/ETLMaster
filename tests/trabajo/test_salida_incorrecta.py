"""Salida incorrecta enrutable en Filtrar y Quitar repetidos.

Las que no cumplen y las repetidas que sobran salen por el cable de
la salida incorrecta a otro paso, a un archivo de rechazadas o a su
propia Salida. Correctas más incorrectas suman la entrada sin perder
ni duplicar, y lo descartado a propósito se cuenta descartada, nunca
«en error». Incluye los ejercicios que lo destaparon con las cuentas
del informe: TeleNova 3A (1.000 proveedores, 495 pasan y 505
descartadas) y la Parte 4 CRM (8.110 filas, 101 duplicadas por
idCliente que llegan al fichero de errores).
"""

import time
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.dominio.dominio import Conexion
from etlmaster.trabajo.flujo import ejecutar_flujo
from etlmaster.trabajo.nodos import ejecutar_accion
from fabricas import conexion, hacer_tabla, nodo_accion, nodo_fuente, nodo_salida


def _tabla_grupos():
    return hacer_tabla(
        [("id", "entero"), ("grupo", "texto")],
        [
            {"id": 1, "grupo": "A"},
            {"id": 2, "grupo": "C"},
            {"id": 1, "grupo": "A"},
            {"id": 3, "grupo": "B"},
        ],
    )


def _flujo_dos_salidas(accion, parametros, tabla, modo_error="copiar"):
    nodos = [
        nodo_fuente("f", "fuente-1", "datos.csv"),
        nodo_accion("n", accion, parametros),
        nodo_salida("s-buenas", "Buenas"),
        nodo_salida("s-rechazadas", "Rechazadas"),
    ]
    conexiones = [
        conexion("c1", "f", "n"),
        conexion("c2", "n", "s-buenas"),
        Conexion("c3", "proyecto-1", "n", "s-rechazadas", "error", 0, modo_error),
    ]
    return ejecutar_flujo(nodos, conexiones, {"fuente-1": tabla})


def test_quitar_repetidos_manda_las_que_sobran_por_la_incorrecta():
    resultado = ejecutar_accion("quitar_duplicados", {"columnas": []}, [_tabla_grupos()])
    assert [fila["id"] for fila in resultado.tabla.filas] == [1, 2, 3]
    assert resultado.descartadas == 1
    assert len(resultado.filas_error) == 1
    sobrante = resultado.filas_error[0]
    assert sobrante.fila == {"id": 1, "grupo": "A"}
    assert sobrante.descartada is True
    assert "Duplicada exacta de la fila 1" in sobrante.motivo
    # Se cuenta descartada, nunca «en error».
    assert resultado.num_errores_reales == 0


def test_quitar_repetidos_por_columnas_motivo_y_clave():
    resultado = ejecutar_accion(
        "quitar_duplicados", {"columnas": ["grupo"]}, [_tabla_grupos()]
    )
    assert resultado.descartadas == 1
    assert resultado.filas_error[0].columnas_malas == ("grupo",)
    assert "Repetida de la fila 1 en «grupo»" in resultado.filas_error[0].motivo


def test_correctas_mas_incorrectas_suman_la_entrada():
    for accion, parametros in (
        ("filtrar", {"columna": "grupo", "operador": "igual", "valor": "A"}),
        ("quitar_duplicados", {"columnas": []}),
    ):
        resultados = _flujo_dos_salidas(accion, parametros, _tabla_grupos())
        buenas = resultados["s-buenas"].tabla.filas
        rechazadas = resultados["s-rechazadas"].tabla.filas
        assert len(buenas) + len(rechazadas) == 4
        assert resultados["n"].descartadas == len(rechazadas)


def test_sobrante_que_no_encaja_sale_una_sola_vez():
    tabla = hacer_tabla(
        [("id", "entero"), ("importe", "numero")],
        [
            {"id": 1, "importe": "10"},
            {"id": 1, "importe": "10"},
            {"id": 2, "importe": "NO ES UN NÚMERO"},
        ],
    )
    resultado = ejecutar_accion("quitar_duplicados", {"columnas": ["id"]}, [tabla])
    assert len(resultado.tabla.filas) == 1
    # La repetida y la que no encaja salen por la incorrecta, una
    # vez cada una: correctas más incorrectas suman la entrada.
    assert len(resultado.filas_error) == 2
    assert resultado.descartadas == 1
    assert resultado.num_errores_reales == 1


def test_repartir_la_incorrecta_por_turnos_y_duplicar_copia():
    tabla = hacer_tabla(
        [("id", "entero"), ("grupo", "texto")],
        [{"id": numero, "grupo": "C"} for numero in (1, 2, 3, 4)],
    )
    parametros = {"columna": "grupo", "operador": "igual", "valor": "A"}
    nodos = [
        nodo_fuente("f", "fuente-1", "datos.csv"),
        nodo_accion("n", "filtrar", parametros),
        nodo_salida("s1", "Rechazadas 1"),
        nodo_salida("s2", "Rechazadas 2"),
    ]
    repartidas = ejecutar_flujo(
        nodos,
        [
            conexion("c1", "f", "n"),
            Conexion("c2", "proyecto-1", "n", "s1", "error", 0, "repartir"),
            Conexion("c3", "proyecto-1", "n", "s2", "error", 0, "repartir"),
        ],
        {"fuente-1": tabla},
    )
    # Fila 1 al primer destino, fila 2 al segundo, fila 3 al primero…
    assert [f["id"] for f in repartidas["s1"].tabla.filas] == [1, 3]
    assert [f["id"] for f in repartidas["s2"].tabla.filas] == [2, 4]
    duplicadas = ejecutar_flujo(
        nodos,
        [
            conexion("c1", "f", "n"),
            Conexion("c2", "proyecto-1", "n", "s1", "error", 0, "copiar"),
            Conexion("c3", "proyecto-1", "n", "s2", "error", 0, "copiar"),
        ],
        {"fuente-1": tabla},
    )
    assert [f["id"] for f in duplicadas["s1"].tabla.filas] == [1, 2, 3, 4]
    assert [f["id"] for f in duplicadas["s2"].tabla.filas] == [1, 2, 3, 4]


def test_ejercicio_telenova_3a_descartadas_a_su_salida():
    # 467 exactos A/B y 28 variantes que el filtro deja pasar sin
    # «Comparar tal cual»: 495 a la correcta y 505 descartadas.
    filas = (
        [{"id": numero, "grupo": "A" if numero % 2 else "B"} for numero in range(467)]
        + [{"id": 1000 + numero, "grupo": grupo}
           for numero, grupo in enumerate(["a", "b", "A ", "B "] * 7)]
        + [{"id": 2000 + numero, "grupo": "C"} for numero in range(505)]
    )
    assert len(filas) == 1000
    tabla = hacer_tabla([("id", "entero"), ("grupo", "texto")], filas)
    parametros = {
        "condiciones": [
            {"columna": "grupo", "operador": "igual", "valor": "A"},
            {"columna": "grupo", "operador": "igual", "valor": "B"},
        ],
        "conjuncion": "alguna",
    }
    resultados = _flujo_dos_salidas("filtrar", parametros, tabla)
    assert len(resultados["s-buenas"].tabla.filas) == 495
    assert len(resultados["s-rechazadas"].tabla.filas) == 505


def test_ejercicio_crm_duplicadas_al_fichero_de_errores():
    # 8.110 leídas: 8.009 idCliente únicos y 101 duplicadas que
    # sobran; la primera aparición se queda.
    filas = [{"idCliente": numero} for numero in range(8009)]
    filas += [{"idCliente": numero} for numero in range(101)]
    tabla = hacer_tabla([("idCliente", "entero")], filas)
    resultados = _flujo_dos_salidas(
        "quitar_duplicados", {"columnas": ["idCliente"]}, tabla
    )
    assert len(resultados["s-buenas"].tabla.filas) == 8009
    assert len(resultados["s-rechazadas"].tabla.filas) == 101
    assert [f["idCliente"] for f in resultados["s-rechazadas"].tabla.filas] == list(
        range(101)
    )


def test_la_pregunta_solo_sale_con_dos_salidas():
    raiz = Path(__file__).resolve().parents[2]
    lienzo = (raiz / "frontend/comun/trabajo-lienzo-clic.js").read_text(
        encoding="utf-8"
    )
    assert 'const ACCIONES_DOS_SALIDAS = ["filtrar", "quitar_duplicados",' in lienzo
    assert '"comprobar_datos", "comprobar_calidad"]' in lienzo
    assert "esNodoTrabajo(origen) && !tieneDosSalidas(origen)" in lienzo
    assert 'alElegir("correcta")' in lienzo


@pytest.fixture
def servicio(tmp_path: Path):
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


def _proyecto_con_rechazadas(servicio: Servicio) -> str:
    proyecto = servicio.crear_proyecto("Rechazadas")
    servicio.subir_fuente(
        proyecto["id"],
        "clientes.csv",
        b"id,nombre\n1,Ana\n2,Luis\n1,Ana\n3,Marta\n2,Luis\n",
    )
    flujo = servicio.obtener_flujo(proyecto["id"])
    fuente = next(n for n in flujo["nodos"] if n["tipo"] == "fuente")
    nodos = flujo["nodos"] + [
        {"id": "n-quitar", "tipo": "accion", "accion": "quitar_duplicados",
         "fuente_id": None, "nombre": "Quitar repetidos",
         "parametros": {"columnas": []}, "x": 300.0, "y": 40.0},
        {"id": "n-buenas", "tipo": "salida", "accion": None,
         "fuente_id": None, "nombre": "Clientes limpios",
         "parametros": {}, "x": 600.0, "y": 40.0},
        {"id": "n-rechazadas", "tipo": "salida", "accion": None,
         "fuente_id": None, "nombre": "Clientes rechazados",
         "parametros": {}, "x": 600.0, "y": 240.0},
    ]
    conexiones = [
        # Cable viejo sin salida ni modo: se lee correcta y copiar.
        {"id": "c1", "origen_id": fuente["id"], "destino_id": "n-quitar"},
        {"id": "c2", "origen_id": "n-quitar", "destino_id": "n-buenas",
         "salida": "correcta", "modo": "copiar"},
        {"id": "c3", "origen_id": "n-quitar", "destino_id": "n-rechazadas",
         "salida": "error", "modo": "copiar"},
    ]
    guardado = servicio.guardar_flujo(proyecto["id"], nodos, conexiones)
    assert guardado["ok"] is True
    return proyecto["id"]


def test_rechazadas_a_su_salida_exportadas_y_en_el_registro(servicio: Servicio):
    proyecto_id = _proyecto_con_rechazadas(servicio)
    # Reabierto: el cable viejo sigue correcta/copiar y el incorrecto
    # sigue incorrecto.
    flujo = servicio.obtener_flujo(proyecto_id)
    cables = {c["id"]: c for c in flujo["conexiones"]}
    assert cables["c1"]["salida"] == "correcta"
    assert cables["c1"]["modo"] == "copiar"
    assert cables["c3"]["salida"] == "error"

    ejecucion = servicio.ejecutar_transformacion(proyecto_id)
    assert ejecucion["ejecucion"]["estado"] == "completada"
    registro = "\n".join(entrada["texto"] for entrada in ejecucion["registro"])
    assert "2 descartadas" in registro
    assert "en error" not in registro

    salidas = {s["nombre"]: s for s in servicio.listar_salidas(proyecto_id)}
    assert salidas["Clientes limpios"]["num_filas"] == 3
    assert salidas["Clientes rechazados"]["num_filas"] == 2
    contenido, _nombre, _mime = servicio.descargar_salida(
        proyecto_id, salidas["Clientes rechazados"]["id"], "csv"
    )
    texto = contenido.decode("utf-8-sig")
    assert "1;Ana" in texto and "2;Luis" in texto
    assert "Marta" not in texto


def test_pasada_programada_deja_las_rechazadas_igual(
    servicio: Servicio, tmp_path: Path
):
    proyecto_id = _proyecto_con_rechazadas(servicio)
    servicio.ejecutar_transformacion(proyecto_id)
    ruta = tmp_path / "clientes.csv"
    ruta.write_bytes(b"id,nombre\n1,Ana\n2,Luis\n1,Ana\n3,Marta\n2,Luis\n")
    fuente = servicio.repo.listar_fuentes(proyecto_id)[0]
    declarada = servicio.declarar_ruta_vigilada(proyecto_id, fuente.id, str(ruta))
    assert "guardada" in declarada["mensaje"]
    creada = servicio.crear_programacion(
        proyecto_id,
        {"nombre": "Cada mañana", "frecuencia": "diaria", "hora": "07:30"},
    )
    servicio.ejecutar_programacion_ahora(proyecto_id, creada["id"])
    historial = []
    for _ in range(100):
        listado = servicio.listar_programaciones(proyecto_id)
        historial = listado["programaciones"][0]["historial"]
        if historial and historial[0].get("estado") not in (
            None, "en_curso", "ejecutando",
        ):
            break
        time.sleep(0.1)
    assert historial and historial[0]["estado"] in (
        "terminada", "completada", "con_errores",
    )
    salidas = {s["nombre"]: s for s in servicio.listar_salidas(proyecto_id)}
    assert salidas["Clientes rechazados"]["num_filas"] == 2
    contenido, _nombre, _mime = servicio.descargar_salida(
        proyecto_id, salidas["Clientes rechazados"]["id"], "csv"
    )
    assert "Marta" not in contenido.decode("utf-8-sig")
