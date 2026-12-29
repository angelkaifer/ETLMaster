"""API local con base limpia: salud, proyectos, catálogo y copia."""

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etlmaster import __version__
from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.servidor.api import crear_app


@pytest.fixture
def cliente(tmp_path: Path):
    """Aplicación local con base y datos temporales, fuera del repo."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo, datos_dir=tmp_path / "datos")
    with TestClient(crear_app(servicio=servicio)) as cliente:
        yield cliente
    repo.cerrar()


def test_salud_y_version(cliente: TestClient) -> None:
    """La salud responde con la versión del paquete."""
    respuesta = cliente.get("/api/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok", "version": __version__}


def test_crear_y_listar_proyecto(cliente: TestClient) -> None:
    """Crear un proyecto por API lo deja en la lista."""
    creada = cliente.post("/api/proyectos", json={"nombre": "Ventas"})
    assert creada.status_code == 201
    proyecto = creada.json()
    assert proyecto["nombre"] == "Ventas"
    lista = cliente.get("/api/proyectos")
    assert lista.status_code == 200
    assert [p["id"] for p in lista.json()] == [proyecto["id"]]


def test_catalogo_buscador(cliente: TestClient) -> None:
    """El catálogo del buscador llega entero por su ruta."""
    respuesta = cliente.get("/api/catalogo-buscador")
    assert respuesta.status_code == 200
    catalogo = respuesta.json()
    assert len(catalogo["problemas"]) == 54
    assert len(catalogo["preguntas_guiadas"]) == 50


def test_copia_local_y_prueba(cliente: TestClient) -> None:
    """La copia local se descarga y se prueba sin tocar lo vivo."""
    cliente.post("/api/proyectos", json={"nombre": "Ventas"})
    estado = cliente.get("/api/copia/estado")
    assert estado.status_code == 200
    copia = cliente.get("/api/copia")
    assert copia.status_code == 200
    with zipfile.ZipFile(io.BytesIO(copia.content)) as archivo:
        assert "etlmaster.db" in archivo.namelist()
    prueba = cliente.post(
        "/api/copia/probar",
        files={"archivo": ("copia.zip", copia.content, "application/zip")},
    )
    assert prueba.status_code == 200
    assert prueba.json()["proyectos"] == 1


def test_activos_y_frontend(cliente: TestClient) -> None:
    """Activos y páginas se sirven desde la raíz del proyecto."""
    activo = cliente.get("/activos/etlmaster-icono.svg")
    assert activo.status_code == 200
    assert activo.headers["content-type"].startswith("image/svg+xml")
    pagina = cliente.get("/frontend/index.html")
    assert pagina.status_code == 200
    fuera = cliente.get("/frontend/../pyproject.toml")
    assert fuera.status_code == 404
    principal = cliente.get("/")
    assert principal.status_code == 200


def test_google_estado_y_selector_sin_preparar_en_llano(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin clave ni número de proyecto, el estado dice qué falta y el
    selector no entrega ningún token; listar hojas ya no existe."""
    monkeypatch.setenv("ETLMASTER_GOOGLE_API_KEY", "")
    monkeypatch.setenv("ETLMASTER_GOOGLE_APP_ID", "")
    estado = cliente.get("/auth/google/estado")
    assert estado.status_code == 200
    datos = estado.json()
    assert datos["selector_preparado"] is False
    assert any("ETLMASTER_GOOGLE_API_KEY" in falta
               for falta in datos["falta_selector"])
    assert any("ETLMASTER_GOOGLE_APP_ID" in falta
               for falta in datos["falta_selector"])

    selector = cliente.post("/api/google/selector")
    assert selector.status_code == 400
    assert "todavía no está preparado" in selector.text
    assert selector.headers.get("cache-control") == "no-store"

    assert cliente.get("/api/google/hojas").status_code == 404


def test_google_sin_nada_configurado_nombra_todo_lo_que_falta(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin nada configurado, el estado nombra cada dato que falta con
    su variable, sin aviso genérico."""
    for variable in (
        "ETLMASTER_GOOGLE_CLIENT_ID",
        "ETLMASTER_GOOGLE_CLIENT_SECRET",
        "ETLMASTER_GOOGLE_API_KEY",
        "ETLMASTER_GOOGLE_APP_ID",
        "ETLMASTER_GOOGLE_REDIRECT_URI",
    ):
        monkeypatch.setenv(variable, "")
    datos = cliente.get("/auth/google/estado").json()
    assert datos["configurado"] is False
    assert datos["conectado"] is False
    falta = " ".join(datos["falta_configuracion"])
    for variable in (
        "ETLMASTER_GOOGLE_CLIENT_ID",
        "ETLMASTER_GOOGLE_CLIENT_SECRET",
        "ETLMASTER_GOOGLE_API_KEY",
        "ETLMASTER_GOOGLE_APP_ID",
    ):
        assert variable in falta


def test_google_sin_conectar_ya_avisa_que_falta_el_selector(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con la conexión preparada y sin clave ni número, la falta del
    selector consta antes de conectar, no solo después."""
    monkeypatch.setenv("ETLMASTER_GOOGLE_CLIENT_ID", "cliente-de-prueba")
    monkeypatch.setenv("ETLMASTER_GOOGLE_CLIENT_SECRET", "secreto-de-prueba")
    monkeypatch.setenv("ETLMASTER_GOOGLE_API_KEY", "")
    monkeypatch.setenv("ETLMASTER_GOOGLE_APP_ID", "")
    monkeypatch.setenv("ETLMASTER_GOOGLE_REDIRECT_URI", "")
    datos = cliente.get("/auth/google/estado").json()
    assert datos["configurado"] is True
    assert datos["conectado"] is False
    assert datos["selector_preparado"] is False
    assert datos["falta_selector"] == [
        "clave del navegador: ETLMASTER_GOOGLE_API_KEY",
        "número de proyecto: ETLMASTER_GOOGLE_APP_ID",
    ]


def test_csp_abre_solo_el_selector_oficial_de_google(
    cliente: TestClient,
) -> None:
    csp = cliente.get("/api/salud").headers["content-security-policy"]
    assert "script-src 'self' 'unsafe-inline' https://apis.google.com" in csp
    assert "frame-src https://docs.google.com" in csp
    assert "connect-src 'self' https://apis.google.com" in csp
    assert "object-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
