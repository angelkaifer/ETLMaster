"""Cabecera del banco R en dos filas finas, como la de Trabajo.

Arriba disco, título, buscador, Ayuda y «▶ Ejecutar banco»;
debajo las familias reales con desplazamiento lateral, Lienzo/Lista
y el chip de confirmación. Sin bloque de cargar tabla: la tabla
entra como pieza de la familia «Entrada de la mesa».
"""

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _leer(rel: str) -> str:
    return (RAIZ / rel).read_text(encoding="utf-8")


SALIDA = _leer("frontend/salida.html")
SUGERIDA = _leer("frontend/comun/banco-sugerida.js")
ERRORES = _leer("frontend/comun/salida-errores.js")
COLUMNAS = _leer("frontend/comun/banco-columnas.js")
PREVIA = _leer("frontend/comun/banco-previa.js")
BASE = _leer("frontend/comun/estilos-base.css")


def test_fila_uno_disco_titulo_buscador_ayuda_ejecutar() -> None:
    fila = SALIDA.split('class="fila-cabecera-r fila-buscar-r"')[1]
    fila = fila.split('class="fila-cabecera-r fila-familias-r"')[0]
    orden = [fila.index(texto) for texto in (
        'class="disco-r"', "Banco de trabajo de R",
        'id="banco-buscador-piezas"', "ⓘ Ayuda",
        'id="banco-ejecutar-todo"')]
    assert orden == sorted(orden)
    assert "¿Qué quieres saber?" in fila
    assert "▶ Ejecutar" in fila and "texto-banco-largo" in fila


def test_fila_dos_familias_lienzo_lista_y_chip() -> None:
    fila = SALIDA.split('class="fila-cabecera-r fila-familias-r"')[1]
    fila = fila.split('id="banco-sugerida"')[0]
    orden = [fila.index(texto) for texto in (
        'id="banco-grupos-piezas"', 'id="banco-ver-lienzo"',
        'id="banco-ver-lista"', 'id="banco-dashboard-resultado"')]
    assert orden == sorted(orden)
    assert "▦ Lienzo" in fila and "☰ Lista" in fila
    # Familias reales con desplazamiento lateral, sin envolver.
    assert "overflow-x:auto" in BASE
    assert 'grupo.familia === "Entrada de la mesa"' in SUGERIDA
    assert "chip-entrada" in SUGERIDA and "chip-salida" in SUGERIDA
    # «Todas las piezas» al final, tras las familias reales.
    assert SUGERIDA.index("familias.map") < SUGERIDA.index(
        '"Todas las piezas"')


def test_sin_bloque_cargar_tabla_ni_codigo_muerto() -> None:
    for texto in (SALIDA, SUGERIDA, ERRORES, COLUMNAS, PREVIA, BASE):
        assert "Cargar tabla" not in texto
        assert "banco-cargar-tabla" not in texto
        assert "banco-selector-tabla" not in texto
    assert "pintarCargarTablaBanco" not in SUGERIDA + ERRORES
    assert "bancoCargarTablaAbierto" not in ERRORES
    assert "banco-ver-familias" not in SALIDA + SUGERIDA + BASE


def test_tabla_entra_por_la_pieza_eligiendo_salida() -> None:
    assert "¿Qué salida entra?" in SUGERIDA
    assert "data-banco-anadir-tabla" in SUGERIDA
    assert "Ya está en el lienzo" in SUGERIDA
    assert "async function anadirTablaBanco" in ERRORES
    assert "ya entra en el banco como pieza" in ERRORES
    # Pedir la pieza desde el buscador no pone la primera en silencio.
    assert "abrirElegirTablaBanco" in SUGERIDA
    lista = _leer("frontend/comun/salida-lista-estrecho.js")
    assert 'if (tipo === "elegir_tabla")' in lista
    assert "salidas[0]" not in lista


def test_editor_elegir_tabla_deja_cambiar_la_salida() -> None:
    assert 'data-banco-param="salida_id"' in PREVIA
    assert "¿Qué salida entra?" in PREVIA
    motivo = _leer("src/etlmaster/aplicacion/banco_piezas.py")
    assert "Cargar tabla" not in motivo
    assert "elige otra salida de Trabajo" in motivo


def test_movil_ayuda_oculta_y_segmentado_mini() -> None:
    # Muestra A en el teléfono: sin Ayuda en la primera fila el
    # buscador se lee, y con Lienzo/Lista mini la primera familia
    # («Entrada de la mesa») se lee entera en la segunda.
    movil = BASE.split(".titulo-banco-r{display:none}")[1]
    movil = movil.split("@media (max-width:680px)")[0]
    assert ".fila-buscar-r .ayuda-info{display:none}" in movil
    assert "#seccion-banco .segmentado-banco{flex:0 0 6.85rem" in movil
    assert "#seccion-banco .segmentado-banco button{flex:1 1 0" in movil
    # En PC Ayuda y el segmentado siguen como estaban.
    assert ".fila-buscar-r .ayuda-info{flex:0 0 auto" in BASE
    assert ".segmentado-banco{flex:0 0 auto}" in BASE


def test_chip_confirmacion_con_ir_a_dashboard() -> None:
    assert "en el Dashboard" in COLUMNAS
    assert "Ir a Dashboard →" in COLUMNAS
    assert "banco-dashboard-avisos" in COLUMNAS
    # En móvil, tercera fila fina abreviada.
    assert ".banco-dashboard-resultado .en-dashboard{display:none}" in BASE
