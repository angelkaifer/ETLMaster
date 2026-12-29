"""Interfaz por pantalla: archivos, referencias y nombres vigentes."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.servidor.api import crear_app

RAIZ = Path(__file__).resolve().parents[2]
FRONTEND = RAIZ / "frontend"
PANTALLAS = (
    "index.html", "proyectos.html", "llegada.html", "trabajo.html",
    "salida.html", "dashboard.html", "programar.html",
    "ajustes.html", "ayuda.html",
)
ETAPAS = (
    "etapa-proyectos", "etapa-llegada", "etapa-trabajo",
    "etapa-salida", "etapa-informes", "etapa-programar",
    "etapa-herramientas",
)


@pytest.fixture
def cliente(tmp_path: Path):
    """Aplicación local con base temporal, fuera del repo."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo, datos_dir=tmp_path / "datos")
    with TestClient(crear_app(servicio=servicio)) as cliente:
        yield cliente
    repo.cerrar()


def _texto_frontend() -> str:
    partes = []
    for ruta in sorted(FRONTEND.rglob("*")):
        if ruta.is_file():
            partes.append(ruta.read_text(encoding="utf-8"))
    return "\n".join(partes)


def test_pantallas_existen_con_su_etapa() -> None:
    """Cada pantalla lleva su sección y carga el armado común.

    Ayuda no duplica la sección de Ajustes: es un armazón que abre
    esa etapa con su acordeón desplegado.
    """
    for nombre in PANTALLAS:
        texto = (FRONTEND / nombre).read_text(encoding="utf-8")
        assert "/frontend/comun/carga.js" in texto, nombre
        if nombre == "ayuda.html":
            assert 'data-ayuda="abierta"' in texto
            assert 'class="etapa"' not in texto
        else:
            assert 'class="etapa"' in texto, nombre


def test_ningun_archivo_propio_pasa_de_mil_quinientas_lineas() -> None:
    """La interfaz va partida: ningún archivo de miles de líneas."""
    for ruta in sorted(FRONTEND.rglob("*")):
        if ruta.is_file():
            lineas = ruta.read_text(encoding="utf-8").count("\n")
            assert lineas <= 1500, (ruta.name, lineas)


def test_referencias_de_carga_y_estilos_existen() -> None:
    """Todo programa y estilo nombrado existe en su sitio."""
    carga = (FRONTEND / "comun" / "carga.js").read_text(encoding="utf-8")
    for ruta in re.findall(r'"/frontend/([^"]+)"', carga):
        assert (FRONTEND / ruta).is_file(), ruta
    indice = (FRONTEND / "index.html").read_text(encoding="utf-8")
    for ruta in re.findall(r'href="/frontend/([^"]+)"', indice):
        assert (FRONTEND / ruta).is_file(), ruta


def test_nombres_vigentes_y_sin_rastros() -> None:
    """Claves y clases renombradas; sin códigos ni proceso."""
    texto = _texto_frontend()
    assert "/api/catalogo-buscador" in texto
    assert "opciones.enviado" in texto
    assert "opciones.vista" in texto
    assert "tabla_exacta" in texto
    # Nombres ajenos y códigos viejos, partidos para no escribirlos.
    rastros = ("g" + "61", "g" + "62", "g" + "64",
               "catalogo-" + "fase2", "dashboard" + ".js",
               "Penta" + "ho", "Spo" + "on", "Ket" + "tle")
    for rastro in rastros:
        assert rastro not in texto, rastro
    # Sin códigos internos de proceso en comentarios.
    assert not re.search(r"\b(?:[CT]|DT)[0-9]+\b", texto)


def test_cada_etapa_una_vez_en_su_pantalla() -> None:
    """Las siete etapas viven, cada una, en su pantalla."""
    texto = _texto_frontend()
    for etapa in ETAPAS:
        assert f'id="{etapa}"' in texto, etapa


def test_pantallas_y_comun_se_sirven(cliente: TestClient) -> None:
    """El servidor sirve pantallas y recursos comunes."""
    for nombre in PANTALLAS:
        assert cliente.get(f"/frontend/{nombre}").status_code == 200
    assert cliente.get("/frontend/comun/carga.js").status_code == 200
    assert cliente.get("/frontend/comun/cabecera.html").status_code == 200
    assert cliente.get("/").status_code == 200


def test_dashboard_ya_no_vive_en_activos() -> None:
    """El programa del panel vive partido en frontend/comun."""
    assert not (RAIZ / "activos" / "dashboard.js").exists()
    manifiesto = (RAIZ / "activos" / "manifiesto-huellas.md").read_text(
        encoding="utf-8")
    assert "`dashboard.js`" not in manifiesto
    assert list((FRONTEND / "comun").glob("dashboard-*.js"))


def test_tarjeta_sheets_avisa_antes_y_pide_un_solo_permiso() -> None:
    """La tarjeta avisa qué falta antes de conectar, con avisos de
    titular y líneas cortas, y elegir hoja pide un solo permiso de
    salida para todo el camino."""
    llegada = (FRONTEND / "llegada.html").read_text(encoding="utf-8")
    assert 'id="sheets-aviso-sin-conectar"' in llegada
    assert 'id="sheets-falta-configuracion"' in llegada
    assert 'id="sheets-falta-sin-conectar"' in llegada
    assert "Falta preparar Google Sheets en .env:" in llegada
    assert "Falta preparar el selector en .env:" in llegada
    assert "todavía no está preparado en\n            este equipo" not in llegada

    subida = (FRONTEND / "comun" / "llegada-subida.js").read_text(
        encoding="utf-8")
    selector = subida.split("async function abrirSelectorSheets()")[1].split(
        "function pintarFaltaSheets")[0]
    # Un solo permiso: elegir, traer pestañas y cargar van en la
    # misma petición de permiso, sin segundo modal tras elegir.
    assert selector.count("pedirPermisoSalida(") == 1
    assert "traer sus pestañas" in selector
    assert "cargar la que elijas" in selector
    # Avisos cortos: fuera la prosa larga de antes.
    assert "puede prepararlo con la guía" not in subida
    assert "sin volver a pedirlo" not in subida
    assert "Tu conexión con Google es de antes." in subida
    assert "Conecta de nuevo una vez para elegir hojas." in subida
    assert "pintarFaltaSheets(\"sheets-falta-sin-conectar\"" in subida

    estilos = (FRONTEND / "comun" / "estilos-base.css").read_text(
        encoding="utf-8")
    # Fila de cuenta en una línea, debajo de «Ayuda», sin romperse.
    assert "#tarjeta-sheets #sheets-conectado{clear:both}" in estilos
    assert ".cuenta-sheets{display:flex;flex-wrap:nowrap" in estilos
