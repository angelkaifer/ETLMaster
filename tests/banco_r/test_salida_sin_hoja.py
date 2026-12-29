"""Salida a Dashboard sin hoja: conectar y ejecutar es todo el gesto.

Al ejecutar el banco, el Dashboard lleva exactamente lo conectado a
la pieza Salida, una tarjeta por pieza; lo que falla lo dice en su
tarjeta, lo desconectado se retira con aviso y el título se cambia
en la propia tarjeta.
"""

from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio

VENTAS = b"canal,importe\nTienda,100\nWeb,50\nTienda,25\n"


@pytest.fixture
def servicio(tmp_path: Path):
    """Servicio con repositorio SQLite temporal."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


def _escenario(servicio: Servicio) -> str:
    """Proyecto con ventas.csv, salida ejecutada y banco conectado."""
    proyecto = servicio.crear_proyecto("Ventas")
    proyecto_id = proyecto["id"]
    servicio.subir_fuente(proyecto_id, "ventas.csv", VENTAS)
    flujo = servicio.obtener_flujo(proyecto_id)
    fuente = next(n for n in flujo["nodos"] if n["tipo"] == "fuente")
    salida = {
        "id": "nodo-salida", "tipo": "salida", "accion": None,
        "fuente_id": None, "nombre": "Ventas limpias",
        "parametros": {}, "x": 40.0, "y": 460.0,
    }
    servicio.guardar_flujo(
        proyecto_id, flujo["nodos"] + [salida],
        [{"id": "c1", "origen_id": fuente["id"], "destino_id": "nodo-salida"}],
    )
    servicio.ejecutar_transformacion(proyecto_id)
    salida_id = servicio.listar_salidas(proyecto_id)[0]["id"]
    resumen = {
        "agrupar_campos": ["canal"], "medida": "sumar",
        "campo_medida": "importe",
    }
    piezas = [
        {"id": "elegir", "tipo": "elegir_tabla", "nombre": "Ventas limpias",
         "parametros": {"salida_id": salida_id}, "x": 0.0, "y": 0.0},
        {"id": "resumen", "tipo": "agrupar_resumir",
         "nombre": "Ventas por canal", "parametros": dict(resumen),
         "x": 300.0, "y": 0.0},
        {"id": "suelto", "tipo": "agrupar_resumir", "nombre": "Suelto",
         "parametros": dict(resumen), "x": 300.0, "y": 200.0},
        {"id": "salida", "tipo": "salida_dashboard",
         "nombre": "Salida a Dashboard", "parametros": {},
         "x": 600.0, "y": 0.0},
    ]
    cables = [
        {"id": "k1", "origen_id": "elegir", "destino_id": "resumen",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k2", "origen_id": "elegir", "destino_id": "suelto",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k3", "origen_id": "resumen", "destino_id": "salida",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(proyecto_id, piezas, cables)
    return proyecto_id


def _banco(servicio: Servicio, proyecto_id: str) -> tuple[list, list]:
    banco = servicio.obtener_banco(proyecto_id)
    piezas = [
        {clave: pieza[clave] for clave in
         ("id", "tipo", "nombre", "parametros", "x", "y")}
        for pieza in banco["piezas"]
    ]
    return piezas, banco["cables"]


def test_ejecutar_deja_en_dashboard_solo_lo_conectado(servicio):
    """Conectar y ejecutar: una tarjeta, la conectada; la suelta no va."""
    proyecto_id = _escenario(servicio)
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == "✓ 1 resultado en el Dashboard"
    assert ejecucion["dashboard"]["avisos"] == []
    informes = servicio.dashboard(proyecto_id)["informes"]
    assert [i["nombre"] for i in informes] == ["Ventas por canal"]
    assert informes[0]["tabla"]["filas"] == [
        {"canal": "Tienda", "total de importe": 125},
        {"canal": "Web", "total de importe": 50},
    ]
    # La procedencia vive en la tarjeta: archivo y cuándo se trajo,
    # con el detalle entero para abrir desde esa línea.
    assert informes[0]["origen"][0]["nombre"] == "ventas.csv"
    assert informes[0]["origen"][0]["llegada_en"]
    detalle = " ".join(informes[0]["procedencia_detalle"])
    assert "ventas.csv" in detalle and "Ventas limpias" in detalle


def test_reejecutar_actualiza_la_misma_tarjeta(servicio):
    """Reejecutar no crea otra tarjeta: actualiza la suya."""
    proyecto_id = _escenario(servicio)
    servicio.ejecutar_banco(proyecto_id)
    primera = servicio.dashboard(proyecto_id)["informes"][0]["id"]
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    informes = servicio.dashboard(proyecto_id)["informes"]
    assert [i["id"] for i in informes] == [primera]
    assert ejecucion["dashboard"]["resultados"][0]["creada"] is False


def test_pieza_que_falla_lo_dice_en_su_tarjeta_y_las_demas_van(servicio):
    """La pieza sin configurar nace como tarjeta que dice el fallo."""
    proyecto_id = _escenario(servicio)
    piezas, cables = _banco(servicio, proyecto_id)
    piezas.append(
        {"id": "roto", "tipo": "agrupar_resumir", "nombre": "Sin terminar",
         "parametros": {}, "x": 300.0, "y": 400.0}
    )
    cables += [
        {"id": "k4", "origen_id": "elegir", "destino_id": "roto",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k5", "origen_id": "roto", "destino_id": "salida",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(proyecto_id, piezas, cables)
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == (
        "1 resultado en el Dashboard y 1 pieza ha fallado")
    assert any("Sin terminar" in aviso
               for aviso in ejecucion["dashboard"]["avisos"])
    informes = {i["nombre"]: i
                for i in servicio.dashboard(proyecto_id)["informes"]}
    assert informes["Ventas por canal"]["tabla"]["filas"]
    assert informes["Sin terminar"]["avisos"]
    assert not informes["Sin terminar"]["tabla"]["filas"]


def test_si_todas_fallan_el_aviso_no_dice_resultados(servicio):
    """Sin R o sin configurar: cero resultados y los fallos contados."""
    proyecto_id = _escenario(servicio)
    piezas, cables = _banco(servicio, proyecto_id)
    for pieza in piezas:
        if pieza["id"] == "resumen":
            pieza["parametros"] = {}
    piezas.append(
        {"id": "roto", "tipo": "agrupar_resumir", "nombre": "Sin terminar",
         "parametros": {}, "x": 300.0, "y": 400.0}
    )
    cables += [
        {"id": "k4", "origen_id": "elegir", "destino_id": "roto",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k5", "origen_id": "roto", "destino_id": "salida",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(proyecto_id, piezas, cables)
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == (
        "0 resultados en el Dashboard; 2 piezas han fallado")
    assert "✓" not in ejecucion["mensaje"]
    assert all(r["fallo"] for r in ejecucion["dashboard"]["resultados"])


def test_desconectar_retira_la_tarjeta_con_aviso(servicio):
    """Sin cable a la Salida, la siguiente ejecución retira y avisa."""
    proyecto_id = _escenario(servicio)
    servicio.ejecutar_banco(proyecto_id)
    piezas, cables = _banco(servicio, proyecto_id)
    cables = [c for c in cables if c["id"] != "k3"]
    servicio.guardar_banco(proyecto_id, piezas, cables)
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == "✓ 0 resultados en el Dashboard"
    assert [r["nombre"] for r in ejecucion["dashboard"]["retiradas"]] == [
        "Ventas por canal"]
    assert any("se ha retirado" in aviso
               for aviso in ejecucion["dashboard"]["avisos"])
    assert servicio.dashboard(proyecto_id)["informes"] == []


def test_ejecutar_hasta_otra_pieza_no_toca_el_dashboard(servicio):
    """Parcial no sincroniza; hasta la pieza Salida sí."""
    proyecto_id = _escenario(servicio)
    ejecucion = servicio.ejecutar_banco(proyecto_id, "resumen")["ejecucion"]
    assert ejecucion["dashboard"] is None
    assert servicio.dashboard(proyecto_id)["informes"] == []
    ejecucion = servicio.ejecutar_banco(proyecto_id, "salida")["ejecucion"]
    assert ejecucion["mensaje"] == "✓ 1 resultado en el Dashboard"
    assert len(servicio.dashboard(proyecto_id)["informes"]) == 1


def test_dos_salidas_una_sola_tarjeta(servicio):
    """Conectada a dos piezas Salida sigue siendo una tarjeta."""
    proyecto_id = _escenario(servicio)
    piezas, cables = _banco(servicio, proyecto_id)
    piezas.append(
        {"id": "salida2", "tipo": "salida_dashboard", "nombre": "Otra salida",
         "parametros": {}, "x": 600.0, "y": 200.0}
    )
    cables.append(
        {"id": "k6", "origen_id": "resumen", "destino_id": "salida2",
         "puerto_origen": "tabla", "puerto_destino": "tabla"}
    )
    servicio.guardar_banco(proyecto_id, piezas, cables)
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == "✓ 1 resultado en el Dashboard"
    assert len(servicio.dashboard(proyecto_id)["informes"]) == 1


def test_titulo_en_la_tarjeta_manda_al_reejecutar(servicio):
    """Renombrar en la tarjeta se conserva; sin renombrar sigue la pieza."""
    proyecto_id = _escenario(servicio)
    servicio.ejecutar_banco(proyecto_id)
    panel = servicio.crear_panel_dashboard(proyecto_id, nombre="Resumen")
    # El panel guardado recibe la tarjeta al ejecutar de nuevo.
    servicio.ejecutar_banco(proyecto_id)
    definicion = servicio.listar_paneles_dashboard(proyecto_id)[0]["definicion"]
    principal = next(
        p for p in definicion["piezas"] if p["titulo"] == "Ventas por canal")
    principal["titulo"] = "Lo que vende cada canal"
    servicio.guardar_panel_dashboard(
        proyecto_id, panel["id"], definicion=definicion, motivo="Renombrar")
    servicio.ejecutar_banco(proyecto_id)
    informes = servicio.dashboard(proyecto_id)["informes"]
    assert [i["nombre"] for i in informes] == ["Lo que vende cada canal"]


def test_panel_guardado_recibe_y_pierde_la_tarjeta(servicio):
    """Con panel guardado la tarjeta entra y al desconectar sale."""
    proyecto_id = _escenario(servicio)
    panel = servicio.crear_panel_dashboard(proyecto_id, nombre="Resumen")
    servicio.ejecutar_banco(proyecto_id)
    definicion = servicio.listar_paneles_dashboard(proyecto_id)[0]["definicion"]
    assert any(p.get("informe_id") for p in definicion["piezas"])
    piezas, cables = _banco(servicio, proyecto_id)
    servicio.guardar_banco(
        proyecto_id, piezas, [c for c in cables if c["id"] != "k3"])
    servicio.ejecutar_banco(proyecto_id)
    definicion = servicio.listar_paneles_dashboard(proyecto_id)[0]["definicion"]
    assert not any(p.get("informe_id") for p in definicion["piezas"])
    assert panel["id"]


def _con_grafico(servicio: Servicio, proyecto_id: str) -> None:
    """Agrupar → Dibujar un gráfico → Salida, sin cable directo."""
    piezas, cables = _banco(servicio, proyecto_id)
    piezas.append(
        {"id": "graf", "tipo": "grafico", "nombre": "Gráfico por canal",
         "parametros": {"columna_x": "canal",
                        "columna_y": "total de importe",
                        "tipo_grafico": "barras"},
         "x": 450.0, "y": 0.0}
    )
    cables = [c for c in cables if c["id"] != "k3"] + [
        {"id": "k7", "origen_id": "resumen", "destino_id": "graf",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k8", "origen_id": "graf", "destino_id": "salida",
         "puerto_origen": "grafico", "puerto_destino": "grafico"},
    ]
    servicio.guardar_banco(proyecto_id, piezas, cables)


def test_grafico_conectado_manda_solo_el_grafico(servicio):
    """Modelo A: ni cifras ni tabla del agrupado acompañan."""
    proyecto_id = _escenario(servicio)
    _con_grafico(servicio, proyecto_id)
    panel = servicio.crear_panel_dashboard(proyecto_id, nombre="Resumen")
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert ejecucion["mensaje"] == "✓ 1 resultado en el Dashboard"
    definicion = servicio.listar_paneles_dashboard(
        proyecto_id)[0]["definicion"]
    enviadas = [p for p in definicion["piezas"] if p.get("informe_id")]
    assert [(p["tipo"], p["titulo"]) for p in enviadas] == [
        ("grafico", "Gráfico por canal")]
    assert enviadas[0]["opciones"]["enviado"]["rol"] == "reparto"
    assert panel["id"]


def test_tabla_conectada_manda_solo_su_tabla(servicio):
    """Agrupar directo a Salida: una pieza, su tabla, sin banda."""
    proyecto_id = _escenario(servicio)
    servicio.crear_panel_dashboard(proyecto_id, nombre="Resumen")
    servicio.ejecutar_banco(proyecto_id)
    definicion = servicio.listar_paneles_dashboard(
        proyecto_id)[0]["definicion"]
    enviadas = [p for p in definicion["piezas"] if p.get("informe_id")]
    assert [(p["tipo"], p["titulo"]) for p in enviadas] == [
        ("tabla", "Ventas por canal")]


def test_panel_anterior_pierde_las_acompanantes_con_aviso(servicio):
    """Cifra y tabla del modelo anterior se retiran al ejecutar."""
    proyecto_id = _escenario(servicio)
    _con_grafico(servicio, proyecto_id)
    panel = servicio.crear_panel_dashboard(proyecto_id, nombre="Resumen")
    servicio.ejecutar_banco(proyecto_id)
    definicion = servicio.listar_paneles_dashboard(
        proyecto_id)[0]["definicion"]
    grafica = next(
        p for p in definicion["piezas"] if p.get("informe_id"))
    for rol, tipo, titulo in (
            ("cifra", "indicador", "Gráfico por canal"),
            ("tabla", "tabla", "Tabla exacta")):
        copia = dict(grafica)
        copia["id"] = f"enviado-{grafica['informe_id']}-{rol}"
        copia["tipo"] = tipo
        copia["titulo"] = titulo
        copia["opciones"] = {"enviado": {
            **grafica["opciones"]["enviado"], "rol": rol}}
        copia["posicion"] = {
            **grafica["posicion"],
            "y": grafica["posicion"]["y"] + grafica["posicion"]["alto"]
            + (0 if rol == "cifra" else 4),
        }
        definicion["piezas"].append(copia)
    servicio.guardar_panel_dashboard(
        proyecto_id, panel["id"], definicion=definicion,
        motivo="Panel anterior")
    ejecucion = servicio.ejecutar_banco(proyecto_id)["ejecucion"]
    assert any("solo con la pieza conectada" in aviso
               for aviso in ejecucion["dashboard"]["avisos"])
    definicion = servicio.listar_paneles_dashboard(
        proyecto_id)[0]["definicion"]
    enviadas = [p for p in definicion["piezas"] if p.get("informe_id")]
    assert [p["tipo"] for p in enviadas] == ["grafico"]


def test_la_hoja_ya_no_existe(servicio):
    """Sin hoja en el servicio: ni obtenerla ni enviar desde ella."""
    assert not hasattr(servicio, "obtener_entrega")
    assert not hasattr(servicio, "entregar_dashboard")
