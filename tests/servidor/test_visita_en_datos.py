"""La visita guiada se recuerda en los datos, no en el navegador.

Matriz del grupo (fijada antes de implementar):

1. Datos nuevos sin marca: la bienvenida salta al abrir, aunque
   el navegador conserve la clave antigua de «ya vista».
2. Marca en los datos: no salta, aunque el navegador no tenga
   ninguna clave (borrar datos del navegador no la repite).
3. «Ahora no», saltar y terminar llegan al mensaje final y ahí
   se marca vista en el servidor; el mensaje insaltable de diez
   segundos queda intacto.
4. Repetir desde Ayuda sigue abriendo la visita siempre.
5. El ejemplo creado por la visita se borra al cerrarla.
6. La marca vive en la carpeta de datos de la instalación
   (la de la cuenta en servidor); sin carpeta declarada, junto
   a la base. Solo viaja el sí o el no, sin datos de la persona.
7. Si la consulta al arrancar falla (sin sesión en servidor)
   no se enseña a ciegas; al entrar la página recarga y se
   vuelve a preguntar.

Decisión de compatibilidad: la fuente de verdad es la
instalación y sus datos. La clave antigua del navegador no
decide nada (se retira al marcar), porque honrarla impediría
justo el caso de reinstalar con datos nuevos en el mismo
navegador. Quien ya la vio con datos viejos y aún no tiene
marca en los datos la verá una vez más; no hay forma fiable de
distinguirlo de una instalación nueva, y una vez marcada no
se repite.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.servidor.api import crear_app

RAIZ = Path(__file__).resolve().parents[2]
VISITA = (RAIZ / "frontend" / "comun" / "visita-guiada.js") \
    .read_text(encoding="utf-8")


@pytest.fixture
def entorno(tmp_path: Path):
    """Aplicación local con base y datos temporales."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo, datos_dir=tmp_path / "datos")
    with TestClient(crear_app(servicio=servicio)) as cliente:
        yield cliente, tmp_path
    repo.cerrar()


def test_datos_nuevos_sin_marca_no_vista(entorno) -> None:
    """Punto 1: instalación nueva, visita no vista."""
    cliente, _ = entorno
    respuesta = cliente.get("/api/visita-guiada")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"vista": False}


def test_marcar_deja_la_marca_en_los_datos(entorno) -> None:
    """Puntos 2, 3 y 6: marcar persiste en la carpeta de datos
    y una instancia nueva sobre los mismos datos ya la ve."""
    cliente, tmp_path = entorno
    respuesta = cliente.post("/api/visita-guiada/vista", json={})
    assert respuesta.status_code == 200
    assert respuesta.json() == {"vista": True}
    marca = tmp_path / "datos" / "visita-guiada-vista"
    assert marca.is_file()
    assert cliente.get("/api/visita-guiada").json() == {"vista": True}
    # Marcar dos veces no rompe nada.
    assert cliente.post(
        "/api/visita-guiada/vista", json={}).json() == {"vista": True}
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    try:
        otro = Servicio(repo, datos_dir=tmp_path / "datos")
        assert otro.estado_visita_guiada() == {"vista": True}
    finally:
        repo.cerrar()


def test_sin_carpeta_de_datos_marca_junto_a_la_base(
        tmp_path: Path) -> None:
    """Punto 6: sin carpeta declarada, la marca va junto a la base."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    try:
        servicio = Servicio(repo)
        assert servicio.estado_visita_guiada() == {"vista": False}
        assert servicio.marcar_visita_guiada_vista() == {"vista": True}
        assert (tmp_path / "visita-guiada-vista").is_file()
        assert servicio.estado_visita_guiada() == {"vista": True}
    finally:
        repo.cerrar()


def test_el_navegador_ya_no_decide() -> None:
    """Puntos 1 y 2: ninguna lectura de la clave antigua decide
    si la visita salta; al arrancar se pregunta al servidor."""
    assert "localStorage.getItem" not in VISITA
    assert 'api("/api/visita-guiada")' in VISITA
    arranque = VISITA[VISITA.index("visitaVistaEnDatos().then"):]
    assert "if (vista) return;" in arranque
    assert "abrirVisitaGuiada(null);" in arranque
    # Punto 7: si la consulta falla no se enseña a ciegas.
    assert ".catch(() => {" in arranque


def test_marcar_al_llegar_al_mensaje_final() -> None:
    """Punto 3: «Ahora no», saltar y terminar desembocan en el
    mensaje final, y ahí se marca vista en el servidor; los
    diez segundos insaltables quedan intactos."""
    assert 'apiJson("/api/visita-guiada/vista", "POST", {})' in VISITA
    assert "localStorage.removeItem(CLAVE_VISTA_ANTIGUA)" in VISITA
    assert 'porId("vg-ahora-no").addEventListener("click", ' \
        "irAlMensaje)" in VISITA
    assert 'porId("vg-saltar").addEventListener("click", ' \
        "irAlMensaje)" in VISITA
    mensaje = VISITA[VISITA.index(
        '} else if (estadoVisita.modo === "mensaje") {'):]
    assert "marcarVista();" in mensaje[:900]
    assert "const SEGUNDOS_MENSAJE = 10;" in VISITA


def test_repetir_desde_ayuda_y_ejemplo_borrado() -> None:
    """Puntos 4 y 5: Ayuda repite siempre, sin mirar la marca,
    y el ejemplo de la visita se borra al cerrarla."""
    assert "abrirVisitaGuiada(botonRepetir)" in VISITA
    repetir = VISITA[VISITA.index("botonRepetir.addEventListener"):]
    assert "visitaVistaEnDatos" not in repetir[:300]
    assert "borrarEjemploDelTodo(ejemploCreadoId)" in VISITA


def test_version() -> None:
    """La versión coincide en el paquete y en el proyecto."""
    pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    paquete = (RAIZ / "src" / "etlmaster" / "__init__.py") \
        .read_text(encoding="utf-8")
    assert 'version = "0.11.716"' in pyproject
    assert '__version__ = "0.11.716"' in paquete
