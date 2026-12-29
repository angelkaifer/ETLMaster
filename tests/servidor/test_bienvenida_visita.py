"""Bienvenida de la visita guiada: cuadrado centrado, primer paso.

Al abrir la visita, la primera vez y al repetirla desde Ayuda,
sale la bienvenida con su texto exacto en tú. «Ahora no» lleva
al mensaje final insaltable de diez segundos sin haber creado
el proyecto de ejemplo; «Empezar la visita» sigue al paso 1.1
y es entonces cuando el ejemplo se crea si hace falta.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FRONTEND = RAIZ / "frontend"
VISITA = (FRONTEND / "comun" / "visita-guiada.js").read_text(
    encoding="utf-8")
# Cadenas del JS unidas: el texto tal como se lee en pantalla.
UNIDO = re.sub(r"[\"']\s*\+\s*[\"']", "", VISITA)
ESTILOS = (FRONTEND / "comun" / "estilos-visita-guiada.css") \
    .read_text(encoding="utf-8")
ATAJOS = (FRONTEND / "comun" / "atajos.js").read_text(
    encoding="utf-8")


def _bienvenida() -> str:
    """El overlay de bienvenida tal como se construye."""
    return VISITA[VISITA.index('id="vg-bienvenida"'):
                  VISITA.index('id="vg-gracias"')]


def test_bienvenida_texto_exacto_en_tu() -> None:
    """Título y cuerpo aprobados, tal cual."""
    assert "Bienvenido a ETLMaster</h2>" in UNIDO
    assert "<p>Vamos a hacer una visita guiada para enseñarte " \
        "el programa paso a paso: traer tus datos tal como " \
        "estén, prepararlos sin programar, calcular lo que " \
        "necesites y montar tu cuadro de mando. Verás el flujo " \
        "completo en unos minutos y podrás saltarla cuando " \
        "quieras con «Ahora no».</p>" in UNIDO


def test_bienvenida_botones_izquierda_y_derecha() -> None:
    """«Ahora no» a la izquierda, «Empezar la visita» principal
    a la derecha, y ningún botón más en la bienvenida."""
    bienvenida = _bienvenida()
    assert bienvenida.count("<button") == 2
    assert 'id="vg-ahora-no">Ahora no</button>' in bienvenida
    assert 'class="vg-tour-btn vg-primary" ' in bienvenida
    assert 'id="vg-empezar">Empezar la visita</button>' \
        in bienvenida
    # Orden en la fila: Ahora no, hueco flexible, Empezar.
    assert bienvenida.index("vg-ahora-no") \
        < bienvenida.index("vg-spacer") \
        < bienvenida.index("vg-empezar")


def test_la_visita_abre_por_la_bienvenida() -> None:
    """Primera vez y repetida desde Ayuda: mismo arranque."""
    abrir = VISITA[VISITA.index("function abrirVisitaGuiada"):]
    abrir = abrir[:abrir.index("async function cerrarVisita")]
    assert 'estadoVisita = { modo: "bienvenida", i: 0,' in abrir
    assert "construir();\n    pintar();" in abrir
    # Al abrir no se crea el ejemplo: eso espera a Empezar.
    assert "prepararProyecto" not in abrir
    # Repetir desde Ayuda llama a la misma apertura.
    assert "abrirVisitaGuiada(botonRepetir)" in VISITA
    # En bienvenida ni tarjeta de paso ni anillo.
    rama = VISITA[VISITA.index(
        '} else if (estadoVisita.modo === "bienvenida") {'):]
    rama = rama[:rama.index('} else if (estadoVisita.modo === '
                            '"gracias") {')]
    assert 'porId("vg-ring").hidden = true;' in rama
    assert 'porId("vg-card").hidden = true;' in rama
    assert 'porId("vg-empezar").focus();' in rama
    assert 'porId("vg-bienvenida").hidden =\n' \
        '      estadoVisita.modo !== "bienvenida";' in VISITA


def test_ahora_no_lleva_al_mensaje_sin_crear_ejemplo() -> None:
    """«Ahora no» es directo al mensaje final de diez segundos,
    y el ejemplo solo se prepara al empezar la visita."""
    assert 'porId("vg-ahora-no").addEventListener("click", ' \
        "irAlMensaje)" in VISITA
    assert "const SEGUNDOS_MENSAJE = 10;" in VISITA
    # Una sola preparación del ejemplo en todo el archivo, y
    # dentro de empezarVisita, nunca al abrir ni al saltar.
    assert VISITA.count("await prepararProyecto();") == 1
    empezar = VISITA[VISITA.index("async function empezarVisita"):]
    empezar = empezar[:empezar.index("function abrirVisitaGuiada")]
    assert "await prepararProyecto();" in empezar
    # El mensaje marca la visita vista y sale sobre Proyectos.
    mensaje = VISITA[VISITA.index(
        '} else if (estadoVisita.modo === "mensaje") {'):]
    assert 'mostrarEtapa("proyectos");' in mensaje[:900]
    assert "marcarVista();" in mensaje[:900]


def test_empezar_sigue_al_paso_1_1() -> None:
    """«Empezar la visita» entra en el paso 1.1 actual."""
    assert 'porId("vg-empezar").addEventListener("click", ' \
        "empezarVisita)" in VISITA
    empezar = VISITA[VISITA.index("async function empezarVisita"):]
    empezar = empezar[:empezar.index("function abrirVisitaGuiada")]
    assert 'estadoVisita.modo = "paso";' in empezar
    assert "estadoVisita.i = 0;" in empezar
    assert "PASOS[0].title" in empezar
    assert "Aquí viven tus trabajos" in VISITA
    # Si en la espera del ejemplo se salta al mensaje, no se
    # repinta el paso ni se reinicia la cuenta.
    assert 'if (!raiz || estadoVisita.modo !== "paso") return;' \
        in empezar
    # Y si la visita se cerró creando el ejemplo, se borra.
    preparar = VISITA[VISITA.index(
        "async function prepararProyecto"):]
    preparar = preparar[:preparar.index(
        "async function empezarVisita")]
    assert "if (!raiz) {" in preparar
    assert "borrarEjemploDelTodo(ejemploCreadoId)" in preparar


def test_teclado_en_la_bienvenida() -> None:
    """Escape lleva al mensaje; las flechas no mueven nada."""
    teclado = VISITA[VISITA.index("function alTeclado"):]
    teclado = teclado[:teclado.index("function siguiente")]
    assert 'if (estadoVisita.modo === "mensaje") {' in teclado
    assert "irAlMensaje();" in teclado
    assert 'if (estadoVisita.modo !== "paso") return;' in teclado


def test_tab_circula_en_la_visita_sin_doble_manejador() -> None:
    """Tab recorre las paradas de la visita en ciclo.

    El manejador general de Tab captura en el documento y la
    visita es un modal en un div, no un dialog: si los dos
    movieran el foco, la visita leería el foco ya cambiado y
    lo devolvería, clavándolo en «Ahora no». El general cede
    con la visita abierta y la trampa de la visita recorre
    todas sus paradas visibles en los dos sentidos.
    """
    assert 'const enVisita = document.getElementById(' \
        '"visita-guiada");' in ATAJOS
    assert 'if (e.key === "Tab" && !enDialogo && !enVisita) {' \
        in ATAJOS
    teclado = VISITA[VISITA.index("function alTeclado"):]
    teclado = teclado[:teclado.index("function siguiente")]
    # Paradas: botones y el enlace del mensaje, solo visibles.
    assert 'raiz.querySelectorAll(\n        "button, a[href]")' \
        in teclado
    assert "!parada.disabled" in teclado
    assert "parada.offsetParent !== null" in teclado
    # Ciclo completo en los dos sentidos, sin Tab natural que
    # se escape al fondo ni parada clavada.
    assert "evento.preventDefault();" in teclado
    assert "paradas.indexOf(document.activeElement)" in teclado
    assert "(i + (evento.shiftKey ? -1 : 1) +" in teclado
    assert "% paradas.length]" in teclado
    # Desde fuera de las paradas (el título del paso): Tab a
    # la primera y Mayús+Tab a la última.
    assert "i === -1" in teclado
    assert "paradas[paradas.length - 1] : paradas[0]" in teclado


def test_cuadrado_centrado_claro_oscuro_y_movil() -> None:
    """Cuadrado en el medio, con el tema del programa."""
    assert ".vg-overlay{position:fixed;inset:0;z-index:50;" \
        in ESTILOS
    assert "place-items:center" in ESTILOS
    assert ".vg-modal.vg-bienvenida{" in ESTILOS
    assert "aspect-ratio:1/1" in ESTILOS
    assert "width:min(480px,100%,calc(100dvh - 36px))" in ESTILOS
    # Fondo y tinta del tema: claro y oscuro sin color fijo.
    modal = ESTILOS[ESTILOS.index(".vg-raiz .vg-modal{"):]
    assert "background:var(--superficie)" in modal[:200]
    assert "color:var(--tinta)" in modal[:200]
    # En móvil la fila no se pega ni deforma el cuadrado.
    movil = ESTILOS[ESTILOS.rindex("@media (max-width:860px)"):]
    assert ".vg-modal.vg-bienvenida .vg-row{position:static;" \
        in movil


def test_version() -> None:
    """La versión coincide en el paquete y en el proyecto."""
    pyproject = (RAIZ / "pyproject.toml").read_text(
        encoding="utf-8")
    paquete = (RAIZ / "src" / "etlmaster" / "__init__.py") \
        .read_text(encoding="utf-8")
    assert 'version = "0.11.716"' in pyproject
    assert '__version__ = "0.11.716"' in paquete
