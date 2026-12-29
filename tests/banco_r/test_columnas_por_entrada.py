"""Columnas separadas por entrada en piezas con dos entradas.

Origen: manejando ETLMaster con R real, una pieza con dos entradas
mezclaba la lista de columnas de ambas tablas pero la previa usaba
la primera y decía que la columna elegida ya no estaba. Cada
entrada enseña sus columnas separadas y nombradas como suyas, la
previa usa la tabla que toca en cada elección y ninguna columna
desaparece sin decirlo en llano.
"""

import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio

RAIZ = Path(__file__).resolve().parents[2]


def _servicio_con_salidas(tmp_path, tablas):
    """Proyecto con una salida ejecutada por tabla {nombre: (cabecera, filas)}."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo)
    pid = servicio.crear_proyecto("Dos tablas")["id"]
    for nombre, (cabecera, filas) in tablas.items():
        buf = io.StringIO()
        escritor = csv.writer(buf)
        escritor.writerow(cabecera)
        escritor.writerows(filas)
        servicio.subir_fuente(pid, nombre + ".csv", buf.getvalue().encode())
    flujo = servicio.obtener_flujo(pid)
    fuentes = [n for n in flujo["nodos"] if n["tipo"] == "fuente"]
    nodos = list(flujo["nodos"])
    conexiones = []
    for indice, fuente in enumerate(fuentes):
        salida_id = f"nodo-salida-{indice}"
        nodos.append(
            {
                "id": salida_id, "tipo": "salida", "accion": None,
                "fuente_id": None, "nombre": fuente["nombre"],
                "parametros": {}, "x": 40.0, "y": 460.0 + indice * 100,
            }
        )
        conexiones.append(
            {"id": f"c{indice}", "origen_id": fuente["id"],
             "destino_id": salida_id}
        )
    servicio.guardar_flujo(pid, nodos, conexiones)
    servicio.ejecutar_transformacion(pid)
    salidas = {
        salida["nombre"].removesuffix(".csv"): salida["id"]
        for salida in servicio.listar_salidas(pid)
    }
    return servicio, pid, salidas


def _banco_dos_tablas(servicio, pid, salidas, primera, segunda, pieza):
    piezas = [
        {"id": "e1", "tipo": "elegir_tabla", "nombre": primera.capitalize(),
         "parametros": {"salida_id": salidas[primera]}, "x": 0.0, "y": 0.0},
        {"id": "e2", "tipo": "elegir_tabla", "nombre": segunda.capitalize(),
         "parametros": {"salida_id": salidas[segunda]}, "x": 0.0, "y": 200.0},
        pieza,
    ]
    cables = [
        {"id": "k1", "origen_id": "e1", "destino_id": pieza["id"],
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
        {"id": "k2", "origen_id": "e2", "destino_id": pieza["id"],
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(pid, piezas, cables)
    return cables


def _previa(servicio, pid, pieza, parametros):
    return servicio.previa_pieza_banco(
        pid,
        {"id": pieza["id"], "tipo": pieza["tipo"],
         "nombre": pieza["nombre"], "parametros": parametros},
    )


TABLAS_PARECIDOS = {
    "banco": (["nombre_banco", "importe"],
              [["Ana Garcia", 100], ["Luis Perez", 50]]),
    "clientes": (["nombre_cliente", "telefono"],
                 [["Ana García", "600111222"], ["Luis Pérez", "600333444"]]),
}
PARAMS_PARECIDOS = {
    "columna_principal": "nombre_banco",
    "columna_secundaria": "nombre_cliente",
    "columnas_a_traer": ["telefono"],
    "umbral": 85,
}
PIEZA_PARECIDOS = {
    "id": "par", "tipo": "buscar_parecidos", "nombre": "Parecidos",
    "parametros": dict(PARAMS_PARECIDOS), "x": 320.0, "y": 0.0,
}


def test_origen_cada_entrada_con_sus_columnas_y_previa_con_la_segunda(tmp_path):
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, TABLAS_PARECIDOS)
    _banco_dos_tablas(
        servicio, pid, salidas, "banco", "clientes", dict(PIEZA_PARECIDOS)
    )
    pieza = next(
        p for p in servicio.obtener_banco(pid)["piezas"] if p["id"] == "par"
    )
    assert pieza["entradas_tabla"] == [
        {"nombre": "Banco", "columnas": [
            {"nombre": "nombre_banco", "tipo": "texto"},
            {"nombre": "importe", "tipo": "entero"}]},
        {"nombre": "Clientes", "columnas": [
            {"nombre": "nombre_cliente", "tipo": "texto"},
            {"nombre": "telefono", "tipo": "texto"}]},
    ]
    previa = _previa(servicio, pid, PIEZA_PARECIDOS, dict(PARAMS_PARECIDOS))
    assert previa["estado"] == "ok", previa["motivo"]
    assert previa["entradas_tabla"] == pieza["entradas_tabla"]
    nombres = [c["nombre"] for c in previa["tabla"]["columnas"]]
    assert "telefono" in nombres
    assert previa["tabla"]["filas"][0]["telefono"] == "600111222"


def test_eleccion_de_la_otra_tabla_se_dice_en_llano_sin_borrarla(tmp_path):
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, TABLAS_PARECIDOS)
    _banco_dos_tablas(
        servicio, pid, salidas, "banco", "clientes", dict(PIEZA_PARECIDOS)
    )
    # Columna de la segunda elegida para el campo de la primera,
    # como dejaba hacer la lista mezclada.
    previa = _previa(
        servicio, pid, PIEZA_PARECIDOS,
        dict(PARAMS_PARECIDOS, columna_principal="nombre_cliente"),
    )
    assert previa["estado"] == "critico"
    assert previa["motivo"] == (
        "La columna «nombre_cliente» está en la segunda tabla que "
        "entra («Clientes»), no en la primera («Banco»), y este campo "
        "elige de la primera. Elige una columna de la primera tabla "
        "en este campo; no se ha aplicado nada."
    )
    # Y al revés: columna de la primera en el campo de la segunda.
    previa = _previa(
        servicio, pid, PIEZA_PARECIDOS,
        dict(PARAMS_PARECIDOS, columna_secundaria="importe"),
    )
    assert previa["estado"] == "critico"
    assert previa["motivo"] == (
        "La columna «importe» está en la primera tabla que entra "
        "(«Banco»), no en la segunda («Clientes»), y este campo elige "
        "de la segunda. Elige una columna de la segunda tabla en "
        "este campo; no se ha aplicado nada."
    )
    # Columna que ya no está en ninguna: se nombra su tabla.
    previa = _previa(
        servicio, pid, PIEZA_PARECIDOS,
        dict(PARAMS_PARECIDOS, columnas_a_traer=["direccion"]),
    )
    assert previa["estado"] == "critico"
    assert previa["motivo"] == (
        "La columna «direccion» ya no está en la segunda tabla que "
        "entra («Clientes»). Eso rompe la lógica de esta pieza. No "
        "se ha aplicado nada."
    )


def test_desconectar_la_segunda_dice_que_falta_sin_inventar(tmp_path):
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, TABLAS_PARECIDOS)
    cables = _banco_dos_tablas(
        servicio, pid, salidas, "banco", "clientes", dict(PIEZA_PARECIDOS)
    )
    piezas = [
        {"id": "e1", "tipo": "elegir_tabla", "nombre": "Banco",
         "parametros": {"salida_id": salidas["banco"]}, "x": 0.0, "y": 0.0},
        dict(PIEZA_PARECIDOS),
    ]
    servicio.guardar_banco(pid, piezas, cables[:1])
    previa = _previa(servicio, pid, PIEZA_PARECIDOS, dict(PARAMS_PARECIDOS))
    assert previa["estado"] == "falta"
    assert "Conecta las dos tablas" in previa["motivo"]
    assert [e["nombre"] for e in previa["entradas_tabla"]] == ["Banco"]


def test_nombre_repetido_en_las_dos_cada_una_con_su_tipo(tmp_path):
    tablas = {
        "banco": (["codigo", "importe"], [["A-1", 100]]),
        "clientes": (["codigo", "telefono"], [[7, "600111222"]]),
    }
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, tablas)
    pieza = dict(PIEZA_PARECIDOS)
    _banco_dos_tablas(servicio, pid, salidas, "banco", "clientes", pieza)
    guardada = next(
        p for p in servicio.obtener_banco(pid)["piezas"] if p["id"] == "par"
    )
    tipos = [
        next(c["tipo"] for c in entrada["columnas"] if c["nombre"] == "codigo")
        for entrada in guardada["entradas_tabla"]
    ]
    assert tipos == ["texto", "entero"]


def test_comparar_real_de_la_segunda_y_clave_en_las_dos(tmp_path):
    tablas = {
        "esperado": (["concepto", "esperada", "solo_esperado"],
                     [["caja", 100, "x"], ["banco", 50, "y"]]),
        "real": (["concepto", "real"], [["caja", 100], ["banco", 45]]),
    }
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, tablas)
    pieza = {
        "id": "cmp", "tipo": "comparar_cantidades", "nombre": "Arqueo",
        "parametros": {}, "x": 320.0, "y": 0.0,
    }
    _banco_dos_tablas(servicio, pid, salidas, "esperado", "real", pieza)
    parametros = {
        "columna_esperada": "esperada", "columna_real": "real",
        "columnas_clave": ["concepto"],
        "tolerancia_centimos": 1, "tolerancia_porcentaje": 0,
    }
    previa = _previa(servicio, pid, pieza, parametros)
    assert previa["estado"] == "ok", previa["motivo"]
    # La clave que solo está en la primera no empareja: se dice.
    previa = _previa(
        servicio, pid, pieza,
        dict(parametros, columnas_clave=["solo_esperado"]),
    )
    assert previa["estado"] == "critico"
    assert "tienen que estar en las dos" in previa["motivo"]
    assert "«Esperado»" in previa["motivo"]
    assert "«Real»" in previa["motivo"]


def test_comparar_con_una_tabla_todo_elige_de_esa(tmp_path):
    tablas = {
        "caja": (["concepto", "esperada", "real"],
                 [["caja", 100, 100], ["banco", 50, 45]]),
    }
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, tablas)
    pieza = {
        "id": "cmp", "tipo": "comparar_cantidades", "nombre": "Arqueo",
        "parametros": {}, "x": 320.0, "y": 0.0,
    }
    piezas = [
        {"id": "e1", "tipo": "elegir_tabla", "nombre": "Caja",
         "parametros": {"salida_id": salidas["caja"]}, "x": 0.0, "y": 0.0},
        pieza,
    ]
    cables = [
        {"id": "k1", "origen_id": "e1", "destino_id": "cmp",
         "puerto_origen": "tabla", "puerto_destino": "tabla"},
    ]
    servicio.guardar_banco(pid, piezas, cables)
    previa = _previa(
        servicio, pid, pieza,
        {"columna_esperada": "esperada", "columna_real": "real",
         "columnas_clave": [], "tolerancia_centimos": 1,
         "tolerancia_porcentaje": 0},
    )
    assert previa["estado"] == "ok", previa["motivo"]


def test_coste_y_necesidades_separan_receta_y_segunda_tabla(tmp_path):
    tablas = {
        "receta": (["plato", "ingrediente", "cantidad"],
                   [["tortilla", "huevo", 2]]),
        "precios": (["articulo", "precio", "existencias"],
                    [["huevo", 0.5, 10]]),
    }
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, tablas)
    coste = {
        "id": "coste", "tipo": "coste_receta_producto", "nombre": "Coste",
        "parametros": {}, "x": 320.0, "y": 0.0,
    }
    _banco_dos_tablas(servicio, pid, salidas, "receta", "precios", coste)
    parametros = {
        "columna_padre": "plato", "columna_hijo": "ingrediente",
        "columna_cantidad": "cantidad",
        "columna_articulo_secundaria": "articulo",
        "columna_precio_secundaria": "precio",
        "que_manda": "calculado", "alcance": "productos",
        "profundidad_maxima": 20,
    }
    previa = _previa(servicio, pid, coste, parametros)
    assert previa["estado"] == "ok", previa["motivo"]
    assert [e["nombre"] for e in previa["entradas_tabla"]] == [
        "Receta", "Precios",
    ]
    previa = _previa(
        servicio, pid, coste,
        dict(parametros, columna_precio_secundaria="cantidad"),
    )
    assert previa["estado"] == "critico"
    assert "elige de la segunda" in previa["motivo"]

    necesidades = {
        "id": "nec", "tipo": "necesidades_fabricar_comprar",
        "nombre": "Necesidades", "parametros": {}, "x": 320.0, "y": 0.0,
    }
    _banco_dos_tablas(
        servicio, pid, salidas, "receta", "precios", necesidades
    )
    previa = _previa(
        servicio, pid, necesidades,
        {"producto": "tortilla", "cantidad_pedida": 1,
         "columna_padre": "plato", "columna_hijo": "ingrediente",
         "columna_cantidad": "cantidad",
         "columna_articulo_secundaria": "articulo",
         "columna_almacen_secundaria": "existencias",
         "descontar_almacen": "si", "alcance": "compradas",
         "profundidad_maxima": 20},
    )
    assert previa["estado"] == "ok", previa["motivo"]


def test_previa_trabajo_sin_principal_no_corre_la_segunda(tmp_path):
    tablas = {
        "pedidos": (["cliente", "importe"], [["Ana", 100]]),
        "clientes": (["cliente", "telefono"], [["Ana", "600111222"]]),
    }
    servicio, pid, _salidas = _servicio_con_salidas(tmp_path, tablas)
    flujo = servicio.obtener_flujo(pid)
    fuentes = {
        n["nombre"].removesuffix(".csv"): n["id"]
        for n in flujo["nodos"] if n["tipo"] == "fuente"
    }
    parametros = {
        "clave_principal": "cliente", "clave_secundaria": "cliente",
        "columnas_a_traer": ["telefono"], "si_no_encuentra": "vacio",
    }
    nodo = {
        "id": "n-buscar", "tipo": "accion", "accion": "buscar_en_otra",
        "fuente_id": None, "nombre": "Buscar teléfono",
        "parametros": parametros, "x": 320.0, "y": 0.0,
    }
    # Solo la segunda entrada conectada: la previa no la trata como
    # principal, dice que conecte el paso como la ejecución.
    servicio.guardar_flujo(
        pid,
        flujo["nodos"] + [nodo],
        [{"id": "c-segunda", "origen_id": fuentes["clientes"],
          "destino_id": "n-buscar", "puerto": 1}],
    )
    with pytest.raises(ValueError, match="Conecta este paso"):
        servicio.previa_impacto(
            pid, "buscar_en_otra", parametros,
            [fuentes["clientes"]], nodo_id="n-buscar",
        )
    # Con las dos, aunque la lista venga al revés, manda el puerto:
    # la principal es pedidos y el teléfono viene de clientes.
    servicio.guardar_flujo(
        pid,
        flujo["nodos"] + [nodo],
        [{"id": "c-principal", "origen_id": fuentes["pedidos"],
          "destino_id": "n-buscar", "puerto": 0},
         {"id": "c-segunda", "origen_id": fuentes["clientes"],
          "destino_id": "n-buscar", "puerto": 1}],
    )
    previa = servicio.previa_impacto(
        pid, "buscar_en_otra", parametros,
        [fuentes["clientes"], fuentes["pedidos"]], nodo_id="n-buscar",
    )
    columnas = [c["nombre"] for c in previa["tabla_resultante"]["columnas"]]
    assert "telefono" in columnas
    assert previa["tabla_resultante"]["filas"][0]["telefono"] == "600111222"


def test_editor_banco_lista_solo_su_entrada_con_su_tabla():
    """El editor real, ejecutado con node: listas separadas."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("sin node no se puede ejecutar el editor")
    editor = (RAIZ / "frontend/comun/banco-inspeccion.js").read_text(
        encoding="utf-8"
    )
    guion = (
        "const estado = {};\n"
        "const window = { addEventListener: () => {} };\n"
        "const $ = () => ({ addEventListener: () => {} });\n"
        "const escapar = (t) => String(t);\n"
        "const nombreTipo = (t) => t;\n"
        "const bancoCatalogo = () => ({ entradas: "
        "[{ puerto: 'tabla', multiple: true, max_tablas: 2 }],"
        " campos: [] });\n"
        "const filaColumnaEditorHtml = (nombre, tipo) =>"
        " '<fila>' + nombre + '|' + tipo + '</fila>';\n"
        "const buscadorColumnasHtml = () => '<buscador>';\n"
        + editor
        + "\nconst pieza = { tipo: 'buscar_parecidos', parametros: {},"
        " columnas_entrada: [{ nombre: 'nombre_banco', tipo: 'texto' },"
        " { nombre: 'nombre_cliente', tipo: 'texto' }],"
        " entradas_tabla: ["
        " { nombre: 'Banco', columnas: ["
        "   { nombre: 'nombre_banco', tipo: 'texto' },"
        "   { nombre: 'importe', tipo: 'entero' }] },"
        " { nombre: 'Clientes', columnas: ["
        "   { nombre: 'nombre_cliente', tipo: 'texto' },"
        "   { nombre: 'telefono', tipo: 'texto' }] }] };\n"
        "const salida = {\n"
        " principal: selectorColumnasBancoHtml(pieza,"
        "   'columna_principal', 'nombre_banco', null),\n"
        " secundaria: selectorColumnasBancoHtml(pieza,"
        "   'columna_secundaria', 'nombre_cliente', null),\n"
        " traer: columnasDeCampoBanco(pieza, 'columnas_a_traer'),\n"
        " aviso: motivoColumnaFueraDeSuEntradaBanco(pieza,"
        "   'columna_principal', 'telefono'),\n"
        "};\n"
        "process.stdout.write(JSON.stringify(salida));\n"
    )
    resultado = subprocess.run(
        [node, "-e", guion], capture_output=True, text=True,
        timeout=60, check=False,
    )
    assert resultado.returncode == 0, resultado.stderr
    salida = json.loads(resultado.stdout)
    assert "Columnas de la primera tabla: «Banco»." in salida["principal"]
    assert "nombre_banco" in salida["principal"]
    assert "nombre_cliente" not in salida["principal"]
    assert "telefono" not in salida["principal"]
    assert "Columnas de la segunda tabla: «Clientes»." in salida["secundaria"]
    assert "nombre_cliente" in salida["secundaria"]
    assert "importe" not in salida["secundaria"]
    assert [c["nombre"] for c in salida["traer"]["columnas"]] == [
        "nombre_cliente", "telefono",
    ]
    assert "está en la segunda tabla que entra («Clientes»)" in salida["aviso"]


TABLAS_COMPARAR = {
    "esperado": (
        ["producto", "esperado", "solo_primera"],
        [["caja", 100, "x"], ["banco", 50, "y"]],
    ),
    "real": (
        ["producto", "real", "solo_segunda"],
        [["caja", 100, "a"], ["banco", 45, "b"]],
    ),
}
PARAMS_COMPARAR = {
    "columna_esperada": "esperado", "columna_real": "real",
    "columnas_clave": ["producto"],
    "tolerancia_centimos": 1, "tolerancia_porcentaje": 0,
}


def _pieza_en_mesa(servicio, pid, pieza_id):
    return next(
        p for p in servicio.obtener_banco(pid)["piezas"]
        if p["id"] == pieza_id
    )


def test_mesa_e_inspeccion_dicen_lo_mismo_que_la_previa(tmp_path):
    """La guardada en la otra tabla no «ya no está» en la mesa."""
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, TABLAS_COMPARAR)
    pieza = {
        "id": "cmp", "tipo": "comparar_cantidades", "nombre": "Arqueo",
        "parametros": dict(
            PARAMS_COMPARAR, columna_esperada="solo_segunda"
        ),
        "x": 320.0, "y": 0.0,
    }
    _banco_dos_tablas(servicio, pid, salidas, "esperado", "real", pieza)
    previa = _previa(servicio, pid, pieza, pieza["parametros"])
    assert previa["estado"] == "critico"
    mesa = _pieza_en_mesa(servicio, pid, "cmp")
    assert mesa["estado"]["motivo"] == previa["motivo"]
    assert mesa["resumen"] == previa["motivo"]
    assert "está en la segunda tabla que entra («Real»)" in previa["motivo"]
    inspeccion = servicio.inspeccionar_banco(pid, pieza_id="cmp")
    assert inspeccion["estado"]["motivo"] == previa["motivo"]
    assert inspeccion["resumen"] == previa["motivo"]
    assert previa["motivo"] in inspeccion["avisos"]
    # Al revés: la real guardada está solo en la primera.
    pieza["parametros"] = dict(
        PARAMS_COMPARAR, columna_real="solo_primera"
    )
    _banco_dos_tablas(servicio, pid, salidas, "esperado", "real", pieza)
    previa = _previa(servicio, pid, pieza, pieza["parametros"])
    mesa = _pieza_en_mesa(servicio, pid, "cmp")
    assert mesa["estado"]["motivo"] == previa["motivo"]
    assert "está en la primera tabla que entra («Esperado»)" in (
        previa["motivo"]
    )
    assert "no existe en la tabla" not in mesa["estado"]["motivo"]


def test_mesa_parecidos_coste_y_necesidades_en_la_otra_tabla(tmp_path):
    tablas = {
        "banco": (["nombre_banco", "importe_banco"],
                  [["Ana Garcia", 100]]),
        "clientes": (["nombre_cliente", "telefono"],
                     [["Ana García", "600111222"]]),
        "receta": (["plato", "ingrediente", "cantidad"],
                   [["tortilla", "huevo", 2]]),
        "precios": (["articulo", "precio", "existencias"],
                    [["huevo", 0.5, 10]]),
    }
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, tablas)
    casos = [
        # (primera, segunda, pieza, trozo del aviso de la previa)
        ("banco", "clientes",
         {"id": "par", "tipo": "buscar_parecidos", "nombre": "Parecidos",
          "parametros": dict(PARAMS_PARECIDOS,
                             columna_principal="nombre_cliente",
                             columnas_a_traer=["telefono"]),
          "x": 320.0, "y": 0.0},
         "está en la segunda tabla"),
        ("banco", "clientes",
         {"id": "par", "tipo": "buscar_parecidos", "nombre": "Parecidos",
          "parametros": dict(PARAMS_PARECIDOS,
                             columna_secundaria="nombre_banco",
                             columnas_a_traer=["telefono"]),
          "x": 320.0, "y": 0.0},
         "está en la primera tabla"),
        ("banco", "clientes",
         {"id": "par", "tipo": "buscar_parecidos", "nombre": "Parecidos",
          "parametros": dict(PARAMS_PARECIDOS,
                             columna_principal="nombre_banco",
                             columnas_a_traer=["importe_banco"]),
          "x": 320.0, "y": 0.0},
         "está en la primera tabla"),
        ("receta", "precios",
         {"id": "coste", "tipo": "coste_receta_producto",
          "nombre": "Coste",
          "parametros": {
              "columna_padre": "plato", "columna_hijo": "ingrediente",
              "columna_cantidad": "cantidad",
              "columna_articulo_secundaria": "articulo",
              "columna_precio_secundaria": "cantidad",
              "que_manda": "calculado", "alcance": "productos",
              "profundidad_maxima": 20},
          "x": 320.0, "y": 0.0},
         "está en la primera tabla"),
        ("receta", "precios",
         {"id": "nec", "tipo": "necesidades_fabricar_comprar",
          "nombre": "Necesidades",
          "parametros": {
              "producto": "tortilla", "cantidad_pedida": 1,
              "columna_padre": "plato", "columna_hijo": "ingrediente",
              "columna_cantidad": "cantidad",
              "columna_articulo_secundaria": "articulo",
              "columna_almacen_secundaria": "cantidad",
              "descontar_almacen": "si", "alcance": "compradas",
              "profundidad_maxima": 20},
          "x": 320.0, "y": 0.0},
         "está en la primera tabla"),
    ]
    for primera, segunda, pieza, trozo in casos:
        _banco_dos_tablas(servicio, pid, salidas, primera, segunda, pieza)
        previa = _previa(servicio, pid, pieza, pieza["parametros"])
        assert previa["estado"] == "critico", previa
        assert trozo in previa["motivo"]
        mesa = _pieza_en_mesa(servicio, pid, pieza["id"])
        assert mesa["estado"]["motivo"] == previa["motivo"], pieza["id"]
        inspeccion = servicio.inspeccionar_banco(
            pid, pieza_id=pieza["id"]
        )
        assert inspeccion["estado"]["motivo"] == previa["motivo"]
        assert "no existe en la tabla" not in mesa["estado"]["motivo"]


def test_comparar_sin_segunda_dice_que_falta_conectarla(tmp_path):
    servicio, pid, salidas = _servicio_con_salidas(tmp_path, TABLAS_COMPARAR)
    pieza = {
        "id": "cmp", "tipo": "comparar_cantidades", "nombre": "Arqueo",
        "parametros": dict(PARAMS_COMPARAR), "x": 320.0, "y": 0.0,
    }
    cables = _banco_dos_tablas(
        servicio, pid, salidas, "esperado", "real", pieza
    )
    # Se desconecta la segunda: quedan la clave que empareja y la
    # cantidad real, que vivían en ella.
    piezas = [
        {"id": "e1", "tipo": "elegir_tabla", "nombre": "Esperado",
         "parametros": {"salida_id": salidas["esperado"]},
         "x": 0.0, "y": 0.0},
        pieza,
    ]
    servicio.guardar_banco(pid, piezas, cables[:1])
    previa = _previa(servicio, pid, pieza, pieza["parametros"])
    assert previa["estado"] == "critico"
    assert "Falta conectar la segunda tabla" in previa["motivo"]
    assert "«real»" in previa["motivo"]
    mesa = _pieza_en_mesa(servicio, pid, "cmp")
    assert mesa["estado"]["motivo"] == previa["motivo"]
    inspeccion = servicio.inspeccionar_banco(pid, pieza_id="cmp")
    assert inspeccion["estado"]["motivo"] == previa["motivo"]
    assert "no existe en la tabla" not in mesa["estado"]["motivo"]
    # Con la real también en la primera, la clave guardada sigue
    # pidiendo las dos tablas: se dice igual, sin calcular a medias.
    pieza["parametros"] = dict(
        PARAMS_COMPARAR, columna_real="esperado"
    )
    servicio.guardar_banco(pid, piezas, cables[:1])
    previa = _previa(servicio, pid, pieza, pieza["parametros"])
    assert previa["estado"] == "critico"
    assert "Falta conectar la segunda tabla" in previa["motivo"]
    assert "«producto»" in previa["motivo"]
    mesa = _pieza_en_mesa(servicio, pid, "cmp")
    assert mesa["estado"]["motivo"] == previa["motivo"]
    # Sin clave y con la real ausente no se inventa: se dice que ya
    # no está y que, si estaba en la segunda, falta conectarla.
    pieza["parametros"] = dict(
        PARAMS_COMPARAR, columnas_clave=[]
    )
    servicio.guardar_banco(pid, piezas, cables[:1])
    previa = _previa(servicio, pid, pieza, pieza["parametros"])
    assert previa["estado"] == "critico"
    assert "falta conectar la segunda tabla" in previa["motivo"]
    mesa = _pieza_en_mesa(servicio, pid, "cmp")
    assert mesa["estado"]["motivo"] == previa["motivo"]


def test_editor_contador_cuenta_la_guardada_de_la_otra_tabla():
    """El contador enseña tantas columnas como tarjetas hay."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("sin node no se puede ejecutar el editor")
    editor = (RAIZ / "frontend/comun/banco-inspeccion.js").read_text(
        encoding="utf-8"
    )
    guion = (
        "const estado = {};\n"
        "const window = { addEventListener: () => {} };\n"
        "const $ = () => ({ addEventListener: () => {} });\n"
        "const escapar = (t) => String(t);\n"
        "const nombreTipo = (t) => t;\n"
        "const bancoCatalogo = () => ({ entradas: "
        "[{ puerto: 'tabla', multiple: true, max_tablas: 2 }],"
        " campos: [] });\n"
        "const filaColumnaEditorHtml = (nombre, tipo) =>"
        " '<fila>' + nombre + '|' + tipo + '</fila>';\n"
        "const buscadorColumnasHtml = (id, total) =>"
        " '<buscador total=' + total + '>';\n"
        + editor
        + "\nconst pieza = { tipo: 'comparar_cantidades',"
        " parametros: { columnas_clave: ['producto'] },"
        " columnas_entrada: [],"
        " entradas_tabla: ["
        " { nombre: 'Esperado', columnas: ["
        "   { nombre: 'producto', tipo: 'texto' },"
        "   { nombre: 'esperado', tipo: 'entero' },"
        "   { nombre: 'codigo', tipo: 'entero' },"
        "   { nombre: 'solo_primera', tipo: 'texto' }] },"
        " { nombre: 'Real', columnas: ["
        "   { nombre: 'producto', tipo: 'texto' },"
        "   { nombre: 'real', tipo: 'entero' },"
        "   { nombre: 'solo_segunda', tipo: 'texto' }] }] };\n"
        "const desconectada = { tipo: 'comparar_cantidades',"
        " parametros: { columnas_clave: ['producto'] },"
        " columnas_entrada: [],"
        " entradas_tabla: [pieza.entradas_tabla[0]] };\n"
        "const salida = {\n"
        " lista: selectorColumnasBancoHtml(pieza,"
        "   'columna_esperada', 'solo_segunda', null),\n"
        " aviso: motivoColumnaFueraDeSuEntradaBanco(desconectada,"
        "   'columna_real', 'real'),\n"
        "};\n"
        "process.stdout.write(JSON.stringify(salida));\n"
    )
    resultado = subprocess.run(
        [node, "-e", guion], capture_output=True, text=True,
        timeout=60, check=False,
    )
    assert resultado.returncode == 0, resultado.stderr
    salida = json.loads(resultado.stdout)
    # Cuatro columnas de la primera y la guardada de la otra: cinco
    # tarjetas y el contador dice cinco.
    assert salida["lista"].count("<fila>") == 5
    assert "<buscador total=5>" in salida["lista"]
    assert "Falta conectar la segunda tabla" in salida["aviso"]
