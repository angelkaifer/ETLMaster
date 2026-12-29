"""Visita guiada general de primera vez y fin de la del Dashboard.

La visita recorre las pantallas reales del programa con anillo y
tarjeta anclada; saltar, terminar o ver Programar desembocan en
el mensaje final, no cerrable hasta pasados diez segundos. Solo
sale la primera vez y se repite desde Ayuda.
"""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.servidor.api import crear_app

RAIZ = Path(__file__).resolve().parents[2]
FRONTEND = RAIZ / "frontend"
VISITA = (FRONTEND / "comun" / "visita-guiada.js").read_text(
    encoding="utf-8")


@pytest.fixture
def cliente(tmp_path: Path):
    """Aplicación local con base temporal, fuera del repo."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    servicio = Servicio(repo, datos_dir=tmp_path / "datos")
    with TestClient(crear_app(servicio=servicio)) as cliente:
        yield cliente
    repo.cerrar()


def _frontend() -> str:
    partes = []
    for ruta in sorted(FRONTEND.rglob("*")):
        if ruta.is_file() and ruta.name != "visita-guiada.js":
            partes.append(ruta.read_text(encoding="utf-8"))
    return "\n".join(partes)


def test_primera_vez_sale_y_segunda_no() -> None:
    """Sin marca en los datos sale sola; con marca, no vuelve.

    La marca vive en la carpeta de datos de la
    instalación, no en el navegador; la clave antigua ya no
    decide nada."""
    assert 'api("/api/visita-guiada")' in VISITA
    assert "visitaVistaEnDatos().then" in VISITA
    assert "localStorage.getItem" not in VISITA
    # Espera a que el programa arranque antes de salir sola.
    assert "document.body.dataset.etapa" in VISITA
    # Se marca vista al mostrarse el mensaje final: abandonar a
    # mitad la deja pendiente para la siguiente apertura.
    mensaje = VISITA[VISITA.index(
        '} else if (estadoVisita.modo === "mensaje") {'):]
    assert "marcarVista();" in mensaje[:900]
    assert 'apiJson("/api/visita-guiada/vista", "POST", {})' in VISITA


def test_saltar_lleva_directo_al_mensaje_final() -> None:
    """«Saltar visita» siempre visible y directo al mensaje."""
    assert VISITA.count("Saltar visita</button>") == 1
    assert 'porId("vg-saltar").addEventListener("click", irAlMensaje)' \
        in VISITA
    # La ventanita de gracias solo lleva sus dos botones.
    assert "vg-gracias-saltar" not in VISITA
    assert "irAlMensaje" in VISITA


def test_orden_de_pasos_y_textos_de_la_maqueta() -> None:
    """Subpasos en orden, con sus textos en tú."""
    ids = re.findall(r'id:"([^"]+)"', VISITA)
    assert ids == [
        "1.1", "1.2", "2.1", "2.2", "3.1", "3.2", "3.3", "3.4",
        "3.5", "4.1", "4.2", "5.1", "5.2", "5.3", "5.4", "5.5",
        "6.1", "6.2", "6.3", "7.1", "7.2", "7.3", "7.4", "Ayuda",
    ]
    for texto in (
        "más de 350 plantillas",
        "tu archivo original queda intacto",
        "Lo correcto continúa; lo que no encaja queda "
        "apartado y visible, sin perderse.",
        "a una base de datos, a Google Sheets o mediante API",
        "sin él, la verás en gris. En Ajustes tienes la "
        "instalación guiada paso a paso",
        "Usa los filtros creados desde tus datos",
        "Puedes exportarlo como HTML, PDF o imagen.",
        "o programa solo la ejecución, sin cargar nada nuevo",
        "no deja el trabajo a medias: te avisa de qué ha "
        "fallado y conserva lo último que salió bien.",
        "En Ayuda tienes la guía y esta visita para repetirla "
        "cuando quieras. En Ajustes puedes cambiar el tema "
        "claro u oscuro e instalar R con ayuda guiada.",
    ):
        assert texto in VISITA, texto
    # El paso 5.1 resalta el aviso real de R o la sección real
    # del banco si R está instalado.
    assert '"#descubrimiento-r",".banco-cabecera-r"' in VISITA


def test_movil_desplaza_a_la_zona_enfocada() -> None:
    """En móvil, cada paso desplaza la pantalla real hasta su zona.

    La tarjeta va fija abajo en pantallas estrechas: sin desplazar,
    la zona resaltada de la etapa real quedaría tapada por ella.
    El anillo y la tarjeta siguen a la zona al desplazar o
    redimensionar.
    """
    assert 'window.matchMedia("(max-width: 860px)")' in VISITA
    assert "desplazarAZona();" in VISITA
    # Al redimensionar se reprepara el paso (zona y desplazamiento
    # horizontal incluidos), no solo se recoloca el anillo.
    assert 'window.addEventListener("resize", alRedimensionar);' in VISITA
    assert 'window.addEventListener("scroll", colocar,' in VISITA
    estilos = (FRONTEND / "comun" / "estilos-visita-guiada.css") \
        .read_text(encoding="utf-8")
    movil = estilos[estilos.rindex("@media (max-width:860px)"):]
    # Tarjeta fija abajo en móvil.
    assert "bottom:calc" in movil
    # «Entendido, empezar», visible sin desplazar el modal.
    assert ".vg-modal .vg-row{position:sticky" in movil


def test_gracias_y_programar_opcional_ambos_caminos() -> None:
    """Tras Dashboard, gracias; Programar solo si se pide."""
    assert "Gracias por recorrer " in VISITA
    assert "Ya conoces el flujo completo y estás preparado para " \
        in VISITA
    assert "¿Quieres que te lo " in VISITA
    assert "enseñemos ahora?" in VISITA
    # «Siguiente» (no «Terminar»: aún sigue Ayuda y Ajustes)
    # va a Ayuda y Ajustes sin pasar por Programar.
    assert "estadoVisita.viaProgramar = false;\n      irAlPaso(PASO_AYUDA);" \
        in VISITA
    # Ver Programar entra en 7.1 y su último paso sigue en Ayuda.
    assert "estadoVisita.viaProgramar = true;\n      irAlPaso(PRIMERO_PROGRAMAR);" \
        in VISITA
    assert "const PASO_AYUDA = 23;" in VISITA
    # Ayuda y Ajustes es el último paso antes del mensaje.
    assert "estadoVisita.i === PASO_AYUDA" in VISITA


def test_mensaje_final_exacto_y_diez_segundos() -> None:
    """Ventana conjunta exacta en tú y botón a los 10 segundos."""
    unido = re.sub(r"[\"']\s*\+\s*[\"']", "", VISITA)
    assert "Hecho por mí, todavía en pruebas</h2>" in unido
    assert "Hola, soy Angel Kaifer. ETLMaster lo he creado yo " \
        "desde mi casa, como proyecto personal, sin una gran " \
        "empresa detrás, y todavía no se ha probado en entornos " \
        "reales de trabajo." in unido
    assert "Pruébalo con una copia de tus datos y comprueba los " \
        "resultados antes de darlos por buenos. Si le ves " \
        "potencial para tu empresa, escríbeme a " in unido
    assert "kaifersolutions@gmail.com" in VISITA
    assert ": estudiaré tu caso y veré cómo adaptar y " \
        "personalizar ETLMaster a tu forma de trabajar." in unido
    assert "<caption>Lo que hoy debes saber</caption>" in VISITA
    for fila in (
        "<th>Límite actual</th>",
        "<th>Qué significa para ti</th>",
        "Sin probar en trabajo real",
        "Úsalo primero con copias y revisa los resultados.",
        "Servidor para varias personas",
        "Todavía no está listo para producción; cada equipo "
        "usa su instalación y compartir es enviar el informe "
        "terminado.",
        "Bases de datos",
        "Funcionamiento asegurado con PostgreSQL, MySQL, "
        "MariaDB, SQLite, SQL Server, Oracle y Firebird.",
        "Google Sheets",
        "El acceso está en pruebas; escríbeme para incluir "
        "tu correo entre los autorizados.",
        "Banco de cálculo",
        "Necesita R, que no viene incluido; en Ajustes "
        "tienes la instalación guiada paso a paso.",
        "Archivos muy grandes",
        "Límite actual de 500.000 filas por carga; si tu "
        "caso lo supera, cuéntamelo y lo estudiamos.",
    ):
        assert fila in unido, fila
    assert "const SEGUNDOS_MENSAJE = 10;" in VISITA
    assert 'id="vg-cerrar" disabled>Entendido, empezar</button>' \
        in VISITA
    assert "Podrás " in VISITA and "empezar en" in VISITA
    assert "Ya puedes empezar." in VISITA
    # Escape no cierra el mensaje antes de tiempo.
    assert 'if (!porId("vg-cerrar").disabled) cerrarVisita();' \
        in VISITA


def test_tu_en_todo_el_recorrido() -> None:
    """Tú profesional en toda la visita; ni un «usted»."""
    # Sin los selectores de zonas reales: «bloque-tus-proyectos»
    # es un id del programa, no un texto de la visita.
    visible = re.sub(r'zonas:\[[^\]]+\]', "", VISITA)
    usted = re.search(
        r"\b(usted|advertirle|úselo|compruebe|contacte|podrá|"
        r"elija|programe|diga|quiera|filtre|exporte|importe|"
        r"pulse|conecte|limpie|disfrute|pruébelo|le avisa|"
        r"su atención|sus trabajos|su cuadro|su empresa)\b",
        visible, re.IGNORECASE)
    assert usted is None, usted
    for jerga in ("sin recortes", "huecos declarados", "PSC",
                  "parcial sin cerrar"):
        assert jerga not in VISITA


def test_repetir_desde_ayuda() -> None:
    """Botón en Ayuda que abre la visita entera otra vez."""
    ajustes = (FRONTEND / "ajustes.html").read_text(encoding="utf-8")
    assert 'id="repetir-visita-guiada"' in ajustes
    assert 'getElementById("repetir-visita-guiada")' in VISITA
    assert "abrirVisitaGuiada(botonRepetir)" in VISITA
    carga = (FRONTEND / "comun" / "carga.js").read_text(
        encoding="utf-8")
    assert "/frontend/comun/visita-guiada.js" in carga
    indice = (FRONTEND / "index.html").read_text(encoding="utf-8")
    assert "/frontend/comun/estilos-visita-guiada.css" in indice


def test_visita_del_dashboard_eliminada() -> None:
    """Ni zonas, ni funciones, ni botón, ni estilos de aquella."""
    resto = _frontend()
    for rastro in (
        "dashboard-guia", "pasosGuia", "quizaPrimeraVisita",
        "abrirGuia", "minimizarGuia", "guiaPaso", "guiaMinimizada",
        "dashboard-repetir-visita", "/dashboard/guia",
    ):
        assert rastro not in resto, rastro
    dashboard = (FRONTEND / "dashboard.html").read_text(
        encoding="utf-8")
    assert "Repetir la visita guiada" not in dashboard


def test_ruta_de_la_visita_del_dashboard_ya_no_existe(
        cliente: TestClient) -> None:
    """La API de aquella visita responde que no existe."""
    respuesta = cliente.post(
        "/api/proyectos/uno/dashboard/guia",
        json={"resultado": "terminada"})
    assert respuesta.status_code == 404
