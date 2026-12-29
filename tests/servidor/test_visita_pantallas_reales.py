"""Visita guiada sobre las pantallas reales de ETLMaster.

El fondo de cada paso es la etapa real del programa: la visita
navega con mostrarEtapa y resalta elementos reales del DOM con
anillo y tarjeta anclada. Sin proyecto activo crea y abre el de
ejemplo; con proyecto activo lo recorre sin tocarlo. El
mensaje final sale sobre Proyectos y al cerrar se queda ahí.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FRONTEND = RAIZ / "frontend"
VISITA = (FRONTEND / "comun" / "visita-guiada.js").read_text(
    encoding="utf-8")
ESTILOS = (FRONTEND / "comun" / "estilos-visita-guiada.css") \
    .read_text(encoding="utf-8")


def _pasos() -> list[tuple[str, str, str]]:
    """(id, etapa, zonas) de cada paso, en orden."""
    return re.findall(
        r'\{id:"([^"]+)", sec:"[^"]+", etapa:"([^"]+)", '
        r'zonas:\[([^\]]+)\]', VISITA)


def test_sin_pantallas_dibujadas_ni_marco_falso() -> None:
    """Ni PANTALLAS ni marco de otro programa en la visita."""
    for rastro in ("PANTALLAS", "vg-marco", "vg-app", "vg-screen",
                   "data-hl", "Ventas de la tienda",
                   "vg-greyed", "ensenarPantalla"):
        assert rastro not in VISITA, rastro
        assert rastro not in ESTILOS, rastro


def test_cada_paso_navega_su_etapa_real() -> None:
    """Etapas reales en el orden cerrado de la visita."""
    pasos = _pasos()
    assert [p[0] for p in pasos] == [
        "1.1", "1.2", "2.1", "2.2", "3.1", "3.2", "3.3", "3.4",
        "3.5", "4.1", "4.2", "5.1", "5.2", "5.3", "5.4", "5.5",
        "6.1", "6.2", "6.3", "7.1", "7.2", "7.3", "7.4", "Ayuda",
    ]
    assert [p[1] for p in pasos] == (
        ["proyectos"] * 2 + ["llegada"] * 2 + ["trabajo"] * 5
        + ["salida"] * 7 + ["informes"] * 3
        + ["programar"] * 4 + ["herramientas"])
    assert "mostrarEtapa(paso.etapa)" in VISITA


def test_zonas_son_elementos_reales_del_programa() -> None:
    """Cada selector apunta a algo que existe en las pantallas."""
    resto = "\n".join(
        ruta.read_text(encoding="utf-8")
        for ruta in sorted(FRONTEND.rglob("*"))
        if ruta.is_file() and ruta.name != "visita-guiada.js")
    for _id, _etapa, zonas in _pasos():
        for selector in re.findall(r'"([^"]+)"', zonas):
            for pieza in selector.split():
                if pieza.startswith("#"):
                    assert f'id="{pieza[1:]}"' in resto, selector
                elif pieza.startswith("."):
                    assert pieza[1:] in resto, selector
                elif pieza.startswith("[data-"):
                    atributo = pieza[1:].split("=")[0]
                    assert atributo in resto, selector


def test_ejemplo_solo_si_no_hay_proyecto_activo() -> None:
    """Sin activo se crea/abre el ejemplo; con activo, intacto."""
    assert "if (typeof estado === \"undefined\" " \
        "|| estado.proyectoId) return;" in VISITA
    assert 'apiJson(\n        "/api/proyectos/ejemplo", "POST", {})' \
        in VISITA
    assert "await abrirProyecto(ejemplo.id);" in VISITA


def test_al_cerrar_se_queda_en_proyectos() -> None:
    """Mensaje sobre Proyectos y vuelta a Proyectos al cerrar,
    también si se saltó la visita o se vio Programar."""
    assert "etapaPartida" not in VISITA
    assert "desplazamientoPartida" not in VISITA
    # Al entrar en el mensaje y al cerrarlo: Proyectos.
    assert VISITA.count('mostrarEtapa("proyectos");') == 2
    assert 'estado.etapa !== "proyectos"' in VISITA
    assert "window.scrollTo({ top: 0" in VISITA
    # La visita no escribe datos del trabajo: crea el ejemplo,
    # lo borra del todo al cerrar (crear, borrar y purgar) y,
    # deja la marca de vista en los datos.
    assert VISITA.count("apiJson(") == 3
    assert VISITA.count('"/api/') == 5


def test_espera_acotada_y_zona_equivalente() -> None:
    """Elementos que cargan tarde o no existen no rompen nada."""
    assert "function esperarZona(paso, turno)" in VISITA
    assert "hayEquivalente ? 700 : 2500" in VISITA
    assert 'document.querySelector("section.etapa.visible")' \
        in VISITA
    assert "function seVe(elemento)" in VISITA


def test_asistente_de_proteccion_no_tapa_la_visita() -> None:
    """El asistente del Dashboard espera a que la visita acabe."""
    copia = (FRONTEND / "comun" / "copia-restaurar.js") \
        .read_text(encoding="utf-8")
    assert "visitaGuiadaAbierta()" in copia
    assert "asistentePendienteTrasVisita = true;" in copia
    assert '"etlmaster-visita-terminada"' in VISITA
    # Y ningún diálogo sobrevive al cambio de etapa de la visita.
    navegacion = (FRONTEND / "comun" / "navegacion-etapas.js") \
        .read_text(encoding="utf-8")
    assert 'document.querySelectorAll("dialog[open]")' in navegacion


def test_fondo_atenuado_salvo_zona_y_sin_tocar_detras() -> None:
    """Anillo con velo, tarjeta anclada y bloqueo transparente."""
    assert "box-shadow:0 0 0 9999px var(--velo)" in ESTILOS
    assert ".vg-raiz .vg-bloqueo{position:fixed;inset:0;" \
        "pointer-events:auto}" in ESTILOS
    assert "position:fixed" in ESTILOS
    assert "vg-bloqueo" in VISITA


def test_41_anillo_abarca_salidas_y_banco() -> None:
    """4.1: un anillo sobre las dos zonas reales diferenciadas."""
    assert 'union:["#lista-salidas",".banco-cabecera-r"]' in VISITA
    assert "zonaUnionActual = elementos;" in VISITA
    assert "function cajaZona()" in VISITA


def test_programar_despliega_detalle_solo_durante_la_visita() -> None:
    """7.2-7.4 enseñan el detalle abierto con contenido, no el
    resumen plegado ni un contenedor vacío; al salir se repliega
    lo que la visita abrió."""
    assert 'despliega:"#detalle-fuentes-pasada"' in VISITA
    assert VISITA.count('despliega:"#detalle-cuando-programar"') == 2
    assert '"#aviso-ultima-pasada","#detalle-cuando-programar",' \
        '".limite-programar"' in VISITA
    assert "detalle.open = true;" in VISITA
    assert "function restaurarDetalles()" in VISITA
    assert "principalVacio" in VISITA


def test_movil_zona_dentro_de_pantalla_y_sin_tapar() -> None:
    """5.5 y nodos: la fila lateral se desplaza hasta la zona.
    Zonas altas en móvil: pieza real principal que cabe sobre
    la tarjeta; Trabajo enseña el lienzo, no la lista."""
    assert "function desplazarHorizontal(elemento)" in VISITA
    assert "contenedor.scrollLeft +=" in VISITA
    assert 'unionMovil:[".caminos-inicio .puerta",' \
        '"#zona-soltar-entrada"]' in VISITA
    assert 'zonasMovil:["#lista-fuentes .fuente-cargada"' in VISITA
    assert 'zonasMovil:["#dashboard-lienzo .pieza-dashboard"' in VISITA
    assert 'zonasMovil:["#dashboard-filtros"' in VISITA
    assert "cambiarVistaTrabajo(false);" in VISITA
    assert "cambiarVistaTrabajo(true);" in VISITA
    assert "body.vg-en-curso main{padding-bottom:340px}" in ESTILOS
