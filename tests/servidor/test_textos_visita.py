"""Textos de la visita guiada en tú y ventana final conjunta.

Los pasos 1.1-6.3, la ventanita de gracias, Programar y Ayuda
llevan los textos aprobados tal cual, en tú profesional. Los
subpasos 7.2-7.4 van en tú sin cambiar su sentido. La ventana
insaltable lleva el texto conjunto exacto, su tabla de límites
y el botón «Entendido, empezar» bloqueado diez segundos. Al
cerrarla se queda en Proyectos.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
VISITA = (RAIZ / "frontend" / "comun" / "visita-guiada.js") \
    .read_text(encoding="utf-8")
# Cadenas del JS unidas: el texto tal como se lee en pantalla.
UNIDO = re.sub(r"[\"']\s*\+\s*[\"']", "", VISITA)

TEXTOS = {
    "1.1": ("Aquí viven tus trabajos",
            "Cada proyecto guarda tus datos, tus pasos y tu "
            "cuadro de mando. Desde aquí puedes abrir el que "
            "necesites y seguir donde lo dejaste."),
    "1.2": ("Empieza a tu manera",
            "Crea un proyecto desde cero o parte de una de las "
            "más de 350 plantillas. La plantilla te da el camino "
            "hecho; los datos y las decisiones siguen siendo "
            "tuyos."),
    "2.1": ("Trae tus datos tal como están",
            "Puedes cargar Excel, CSV, bases de datos o Google "
            "Sheets. ETLMaster trabaja sobre una copia: tu "
            "archivo original queda intacto."),
    "2.2": ("Comprueba lo que ha llegado",
            "Pulsa una tabla para ver sus datos tal como han "
            "entrado. Así confirmas que es el archivo correcto "
            "antes de trabajar con él."),
    "3.1": ("Aquí preparas tus datos",
            "Al importarlos, aparecen directamente en el "
            "lienzo. Limpia, filtra, ordena y agrupa con nodos "
            "claros, sin escribir código."),
    "3.2": ("Cada familia hace una tarea",
            "Limpieza corrige, Validación comprueba, Filtro "
            "elige filas y Agrupación resume. Busca por lo que "
            "quieres conseguir y añade solo la pieza que "
            "necesitas."),
    "3.3": ("Conecta y comprueba el resultado",
            "Une la salida de un nodo con el siguiente para "
            "que los datos sigan su camino. Lo correcto "
            "continúa; lo que no encaja queda apartado y "
            "visible, sin perderse."),
    "3.4": ("Mira qué pasa en cada paso",
            "Pulsa un nodo para ver cómo quedan los datos "
            "justo ahí. Si algo no cuadra, sabes en qué paso "
            "ha ocurrido y puedes corregirlo."),
    "3.5": ("Marca el resultado que quieres guardar",
            "El nodo Salida envía tu tabla preparada a la "
            "pestaña Salida. Desde allí decides si exportarla, "
            "calcularla o convertirla en informe."),
    "4.1": ("Dos caminos desde tus resultados",
            "Arriba tienes las tablas listas para exportar. "
            "Abajo, el banco de cálculo sirve para estadística, "
            "gráficos y análisis."),
    "4.2": ("Guarda el resultado donde lo necesitas",
            "Exporta tus datos como archivo, a una base de "
            "datos, a Google Sheets o mediante API. Elige el "
            "destino según quién vaya a usarlos después."),
    "5.1": ("El banco de cálculo necesita R",
            "R es el motor que hace los cálculos y gráficos de "
            "esta mesa; sin él, la verás en gris. En Ajustes "
            "tienes la instalación guiada paso a paso, sin "
            "hacerlo a escondidas."),
    "5.2": ("Trae una salida a la mesa",
            "La pieza de importar datos toma una de tus "
            "salidas y la deja lista para calcular. Tu tabla "
            "original no cambia: trabajas sobre los datos que "
            "ya preparaste."),
    "5.3": ("Calcula sin programar",
            "Puedes resumir, detectar patrones, relacionar "
            "datos, prever, comparar y segmentar. También "
            "puedes crear gráficos y textos con los "
            "resultados."),
    "5.4": ("Conecta piezas y revisa cada resultado",
            "Une las piezas como en Trabajo y pulsa cualquiera "
            "para ver qué ha calculado. Cada paso queda "
            "visible, así puedes comprobar el análisis antes "
            "de presentarlo."),
    "5.5": ("Envía solo lo que quieres mostrar",
            "Elige los resultados que deben aparecer en tu "
            "cuadro de mando. Lo demás sigue en el banco de "
            "cálculo, sin llenar el informe de ruido."),
    "6.1": ("Tu cuadro de mando",
            "Aquí ves las cifras importantes y sus gráficos de "
            "un vistazo. Es el resultado final de todo el "
            "trabajo anterior, listo para enseñar."),
    "6.2": ("Filtra por tus propias categorías",
            "Usa los filtros creados desde tus datos para "
            "mirar una parte concreta. El cuadro se ajusta al "
            "momento, sin rehacer los cálculos."),
    "6.3": ("Comparte el informe terminado",
            "Puedes exportarlo como HTML, PDF o imagen. Quien "
            "lo reciba verá el resultado cerrado, sin entrar "
            "en tu proyecto."),
    "7.1": ("Deja el trabajo programado",
            "Elige cuándo debe ejecutarse un proyecto o "
            "cargarse un archivo nuevo. Si una pasada falla, "
            "recibirás un aviso y el trabajo no quedará a "
            "medias."),
    "7.2": ("De dónde recoge los datos",
            "Di dónde estará el archivo nuevo y ETLMaster lo "
            "recogerá en cada pasada; o programa solo la "
            "ejecución, sin cargar nada nuevo."),
    "7.3": ("El ritmo que elijas",
            "Elige el ritmo: cada mañana, cada lunes o al "
            "llegar el archivo. El proyecto se ejecuta entero, "
            "sin abrir ETLMaster."),
    "7.4": ("Si una pasada falla",
            "Si una pasada no sale, no deja el trabajo a "
            "medias: te avisa de qué ha fallado y conserva lo "
            "último que salió bien."),
    "Ayuda": ("Si te pierdes, vuelve aquí",
              "En Ayuda tienes la guía y esta visita para "
              "repetirla cuando quieras. En Ajustes puedes "
              "cambiar el tema claro u oscuro e instalar R "
              "con ayuda guiada."),
}


def _pasos() -> dict[str, tuple[str, str]]:
    """(título, cuerpo) de cada paso, por su id."""
    return {
        paso_id: (titulo, texto)
        for paso_id, titulo, texto in re.findall(
            r'\{id:"([^"]+)".*?title:"([^"]+)",\s*'
            r'text:"([^"]+)"', VISITA, re.DOTALL)
    }


def test_textos_de_cada_paso_exactos_en_tu() -> None:
    """1.1-6.3, Programar y Ayuda, tal cual y en tú."""
    assert _pasos() == TEXTOS


def test_ningun_usted_en_la_visita() -> None:
    """Ni la palabra ni las formas de usted de antes."""
    visible = re.sub(r'zonas:\[[^\]]+\]', "", VISITA)
    visible = re.sub(r'zonasMovil:\[[^\]]+\]', "", visible)
    visible = re.sub(r'union\w*:\[[^\]]+\]', "", visible)
    usted = re.search(
        r"\b(usted|advertirle|úselo|compruebe|contacte|podrá|"
        r"elija|programe|diga|quiera|filtre|exporte|importe|"
        r"pulse|conecte|limpie|ordene|agrupe|disfrute|"
        r"pruébelo|le avisa|su atención|sus trabajos|"
        r"su cuadro|su empresa|su proyecto)\b",
        visible, re.IGNORECASE)
    assert usted is None, usted


def test_gracias_exacta_y_sus_dos_botones() -> None:
    """Gracias en tú, con Siguiente y Ver Programar.

    Tras el Dashboard aún sigue Ayuda y Ajustes, así que el
    botón no puede decir «Terminar visita»: dice «Siguiente».
    """
    assert "Gracias por recorrer ETLMaster</h2>" in UNIDO
    assert "Ya conoces el flujo completo y estás preparado " \
        "para empezar. Además, ETLMaster puede automatizar y " \
        "programar tu trabajo para que se haga solo. " \
        "¿Quieres que te lo enseñemos ahora?" in UNIDO
    gracias = VISITA[VISITA.index('id="vg-gracias"'):
                     VISITA.index('id="vg-mensaje"')]
    assert gracias.count("<button") == 2
    assert 'id="vg-terminar">Siguiente</button>' in gracias
    assert 'id="vg-ver-programar">Ver Programar</button>' \
        in gracias


def test_ventana_insaltable_exacta() -> None:
    """Título, dos párrafos y tabla conjunta, tal cual."""
    assert "Hecho por mí, todavía en pruebas</h2>" in UNIDO
    assert "<p>Hola, soy Angel Kaifer. ETLMaster lo he creado " \
        "yo desde mi casa, como proyecto personal, sin una " \
        "gran empresa detrás, y todavía no se ha probado en " \
        "entornos reales de trabajo.</p>" in UNIDO
    assert "<p>Pruébalo con una copia de tus datos y " \
        "comprueba los resultados antes de darlos por " \
        "buenos. Si le ves potencial para tu empresa, " \
        "escríbeme a " in UNIDO
    assert '<a href="mailto:kaifersolutions@gmail.com">' \
        "kaifersolutions@gmail.com</a>: estudiaré tu caso y " \
        "veré cómo adaptar y personalizar ETLMaster a tu " \
        "forma de trabajar.</p>" in UNIDO
    assert "<caption>Lo que hoy debes saber</caption>" in VISITA
    assert "<th>Límite actual</th>" in VISITA
    assert "<th>Qué significa para ti</th>" in VISITA
    filas = (
        ("Sin probar en trabajo real",
         "Úsalo primero con copias y revisa los resultados."),
        ("Servidor para varias personas",
         "Todavía no está listo para producción; cada equipo "
         "usa su instalación y compartir es enviar el informe "
         "terminado."),
        ("Bases de datos",
         "Funcionamiento asegurado con PostgreSQL, MySQL, "
         "MariaDB, SQLite, SQL Server, Oracle y Firebird."),
        ("Google Sheets",
         "El acceso está en pruebas; escríbeme para incluir "
         "tu correo entre los autorizados."),
        ("Banco de cálculo",
         "Necesita R, que no viene incluido; en Ajustes "
         "tienes la instalación guiada paso a paso."),
        ("Archivos muy grandes",
         "Límite actual de 500.000 filas por carga; si tu "
         "caso lo supera, cuéntamelo y lo estudiamos."),
    )
    for limite, significado in filas:
        assert f"<tr><td>{limite}</td><td>{significado}" \
            "</td></tr>" in UNIDO, limite
    # Ni una fila más en la tabla.
    tabla = UNIDO[UNIDO.index('class="vg-limites"'):]
    tabla = tabla[:tabla.index("</table>")]
    assert tabla.count("<tr><td>") == 6


def test_boton_bloqueado_diez_segundos_con_cuenta() -> None:
    """«Entendido, empezar» solo tras la cuenta visible."""
    assert "const SEGUNDOS_MENSAJE = 10;" in VISITA
    assert 'id="vg-cerrar" disabled>Entendido, empezar</button>' \
        in VISITA
    assert 'id="vg-cuenta-seg"' in VISITA
    assert "Podrás empezar en" in VISITA
    assert "Ya puedes empezar." in VISITA
    cuenta = VISITA[VISITA.index("function empezarCuenta()"):]
    cuenta = cuenta[:cuenta.index("function detenerCuenta()")]
    assert "boton.disabled = true;" in cuenta
    assert "boton.disabled = false;" in cuenta
    assert "}, 1000);" in cuenta
    # Escape tampoco lo salta antes de tiempo.
    assert 'if (!porId("vg-cerrar").disabled) cerrarVisita();' \
        in VISITA


def test_mensaje_siempre_y_vuelta_a_proyectos() -> None:
    """Saltar o terminar desemboca en el mensaje, sobre
    Proyectos, y al cerrarlo se queda en Proyectos."""
    assert 'porId("vg-saltar").addEventListener("click", ' \
        "irAlMensaje)" in VISITA
    assert "estadoVisita.i === PASO_AYUDA" in VISITA
    mensaje = VISITA[VISITA.index(
        '} else if (estadoVisita.modo === "mensaje") {'):]
    assert 'mostrarEtapa("proyectos");' in mensaje[:900]
    cerrar = VISITA[VISITA.index("function cerrarVisita()"):]
    assert 'mostrarEtapa("proyectos");' in cerrar
    assert "etapaPartida" not in VISITA
