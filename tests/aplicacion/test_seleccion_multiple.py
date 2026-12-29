"""Selección múltiple al cargar: varias fuentes de un mismo archivo.

Marcar varias tablas, hojas, archivos o listas en la ventana de
elección hace entrar cada elegida como su propia fuente, con su
nombre, sus datos y su elección guardada; la misma otra vez se
rechaza en llano y otra del mismo archivo entra sin pedir sustituir.
"""

import io
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook

from etlmaster.aplicacion import Servicio
from etlmaster.datos.persistencia import crear_repositorio
from etlmaster.entrada.formatos import EleccionNecesariaError

VOLCADO = (
    b"CREATE TABLE `clientes` (`id` int, `nombre` varchar(45));\n"
    b"INSERT INTO `clientes` VALUES (1,'Carmen'),(2,'Elena');\n"
    b"CREATE TABLE `pedidos` (`id` int, `importe` decimal(8,2));\n"
    b"INSERT INTO `pedidos` VALUES (10,99.50),(11,12.00),(12,7.25);\n"
    b"CREATE TABLE `productos` (`id` int, `nombre` varchar(45));\n"
    b"INSERT INTO `productos` VALUES (5,'Monitor');\n"
)


@pytest.fixture
def servicio(tmp_path: Path):
    """Servicio con repositorio SQLite temporal."""
    repo = crear_repositorio(f"sqlite:///{tmp_path}/etlmaster.db")
    yield Servicio(repo)
    repo.cerrar()


def _filas(servicio: Servicio, proyecto_id: str, fuente_id: str) -> list:
    return servicio.filas_fuente(proyecto_id, fuente_id)["filas"]


def test_volcado_varias_tablas_entran_como_fuentes_propias(
        servicio: Servicio) -> None:
    proyecto = servicio.crear_proyecto("Tienda")
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "tienda.sql", VOLCADO)
    assert error.value.eleccion["titulo"] == (
        "El volcado trae varias tablas: elige cuáles cargar")
    assert error.value.eleccion["opciones"] == [
        "clientes", "pedidos", "productos"]

    clientes = servicio.subir_fuente(
        proyecto["id"], "tienda.sql", VOLCADO, {"tabla_volcado": "clientes"})
    pedidos = servicio.subir_fuente(
        proyecto["id"], "tienda.sql", VOLCADO, {"tabla_volcado": "pedidos"})
    assert clientes["nombre"] == "clientes (tienda.sql)"
    assert pedidos["nombre"] == "pedidos (tienda.sql)"
    assert clientes["detalle"]["opciones_lectura"] == {
        "tabla_volcado": "clientes"}
    assert pedidos["detalle"]["opciones_lectura"] == {
        "tabla_volcado": "pedidos"}
    assert [f["nombre"] for f in _filas(
        servicio, proyecto["id"], clientes["id"])] == ["Carmen", "Elena"]
    assert [f["importe"] for f in _filas(
        servicio, proyecto["id"], pedidos["id"])] == [99.5, 12.0, 7.25]

    # La misma tabla otra vez no entra dos veces, y se dice en llano.
    with pytest.raises(ValueError, match="ya está en este proyecto"):
        servicio.subir_fuente(
            proyecto["id"], "tienda.sql", VOLCADO,
            {"tabla_volcado": "clientes"})
    # Y la que faltaba entra después, del mismo archivo.
    productos = servicio.subir_fuente(
        proyecto["id"], "tienda.sql", VOLCADO, {"tabla_volcado": "productos"})
    assert productos["nombre"] == "productos (tienda.sql)"
    nombres = [f["nombre"] for f in
               servicio.detalle_proyecto(proyecto["id"])["fuentes"]]
    assert nombres == [
        "clientes (tienda.sql)", "pedidos (tienda.sql)",
        "productos (tienda.sql)"]


def test_recargar_una_hermana_no_choca_con_las_demas(
        servicio: Servicio) -> None:
    proyecto = servicio.crear_proyecto("Tienda")
    clientes = servicio.subir_fuente(
        proyecto["id"], "tienda.sql", VOLCADO, {"tabla_volcado": "clientes"})
    servicio.subir_fuente(
        proyecto["id"], "tienda.sql", VOLCADO, {"tabla_volcado": "pedidos"})
    recargada = servicio.recargar_fuente(
        proyecto["id"], clientes["id"], "tienda.sql", VOLCADO,
        {"tabla_volcado": "clientes"})
    assert recargada["nombre"] == "clientes (tienda.sql)"
    assert recargada["num_filas"] == 2
    assert "aviso_recarga" in recargada
    # Elegir la tabla de la otra tarjeta sí choca, en llano.
    with pytest.raises(ValueError, match="se actualiza desde su tarjeta"):
        servicio.recargar_fuente(
            proyecto["id"], clientes["id"], "tienda.sql", VOLCADO,
            {"tabla_volcado": "pedidos"})


def test_sqlite_y_excel_y_zip_y_json_varias(
        servicio: Servicio, tmp_path: Path) -> None:
    proyecto = servicio.crear_proyecto("Varias")

    ruta_sqlite = tmp_path / "datos.sqlite"
    conexion = sqlite3.connect(ruta_sqlite)
    conexion.execute("CREATE TABLE ventas (id INTEGER, importe REAL)")
    conexion.execute("INSERT INTO ventas VALUES (1, 10.5), (2, 20.0)")
    conexion.execute("CREATE TABLE gastos (id INTEGER, concepto TEXT)")
    conexion.execute("INSERT INTO gastos VALUES (1, 'alquiler')")
    conexion.commit()
    conexion.close()
    contenido_sqlite = ruta_sqlite.read_bytes()
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "datos.sqlite", contenido_sqlite)
    assert error.value.eleccion["titulo"] == (
        "La base de datos trae varias tablas: elige cuáles cargar")
    ventas = servicio.subir_fuente(
        proyecto["id"], "datos.sqlite", contenido_sqlite,
        {"tabla_sqlite": "ventas"})
    gastos = servicio.subir_fuente(
        proyecto["id"], "datos.sqlite", contenido_sqlite,
        {"tabla_sqlite": "gastos"})
    assert ventas["nombre"] == "ventas (datos.sqlite)"
    assert gastos["nombre"] == "gastos (datos.sqlite)"
    assert gastos["num_filas"] == 1

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Enero"
    hoja.append(["cliente", "importe"])
    hoja.append(["Carmen", 100])
    febrero = libro.create_sheet("Febrero")
    febrero.append(["cliente", "importe"])
    febrero.append(["Elena", 200])
    febrero.append(["Javier", 300])
    memoria = io.BytesIO()
    libro.save(memoria)
    contenido_xlsx = memoria.getvalue()
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "libro.xlsx", contenido_xlsx)
    assert error.value.eleccion["titulo"] == (
        "El libro trae varias hojas: elige cuáles cargar")
    enero = servicio.subir_fuente(
        proyecto["id"], "libro.xlsx", contenido_xlsx,
        {"hoja_excel": "Enero"})
    febrero_fuente = servicio.subir_fuente(
        proyecto["id"], "libro.xlsx", contenido_xlsx,
        {"hoja_excel": "Febrero"})
    assert enero["nombre"] == "Enero (libro.xlsx)"
    assert febrero_fuente["nombre"] == "Febrero (libro.xlsx)"
    assert febrero_fuente["num_filas"] == 2

    memoria_zip = io.BytesIO()
    with zipfile.ZipFile(memoria_zip, "w") as paquete:
        paquete.writestr("clientes.csv", "nombre\nCarmen\n")
        paquete.writestr("datos/pedidos.csv", "id\n1\n2\n")
    contenido_zip = memoria_zip.getvalue()
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "paquete.zip", contenido_zip)
    assert error.value.eleccion["titulo"] == (
        "El ZIP trae varios archivos: elige cuáles cargar")
    clientes_zip = servicio.subir_fuente(
        proyecto["id"], "paquete.zip", contenido_zip,
        {"archivo_zip": "clientes.csv"})
    pedidos_zip = servicio.subir_fuente(
        proyecto["id"], "paquete.zip", contenido_zip,
        {"archivo_zip": "datos/pedidos.csv"})
    assert clientes_zip["nombre"] == "clientes.csv (paquete.zip)"
    assert pedidos_zip["nombre"] == "datos/pedidos.csv (paquete.zip)"
    assert pedidos_zip["num_filas"] == 2

    contenido_json = json.dumps({
        "clientes": [{"nombre": "Carmen"}],
        "pedidos": [{"id": 1}, {"id": 2}],
    }).encode()
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "datos.json", contenido_json)
    assert error.value.eleccion["titulo"] == (
        "El archivo trae varias listas: elige cuáles cargar")
    clientes_json = servicio.subir_fuente(
        proyecto["id"], "datos.json", contenido_json,
        {"clave_json": "clientes"})
    pedidos_json = servicio.subir_fuente(
        proyecto["id"], "datos.json", contenido_json,
        {"clave_json": "pedidos"})
    assert clientes_json["nombre"] == "clientes (datos.json)"
    assert pedidos_json["nombre"] == "pedidos (datos.json)"
    assert pedidos_json["num_filas"] == 2


def test_sin_eleccion_el_duplicado_sigue_como_siempre(
        servicio: Servicio) -> None:
    proyecto = servicio.crear_proyecto("Cierre")
    csv = b"nombre,importe\nCarmen,100\n"
    fuente = servicio.subir_fuente(proyecto["id"], "clientes.csv", csv)
    assert fuente["nombre"] == "clientes.csv"
    with pytest.raises(ValueError, match="Ya hay una fuente con ese nombre"):
        servicio.subir_fuente(proyecto["id"], "clientes.csv", csv)
    with pytest.raises(ValueError, match="mismo contenido"):
        servicio.subir_fuente(proyecto["id"], "otros.csv", csv)


def test_lista_json_sin_nombre_se_dice_sin_nombre(
        servicio: Servicio) -> None:
    """Nunca «lista «»»: la sin nombre se nombra como tal en el aviso."""
    proyecto = servicio.crear_proyecto("Sin nombre")
    contenido = json.dumps({
        "": [{"nombre": "Carmen"}],
        "clientes": [{"nombre": "Elena"}],
        "total": 2,
    }).encode()
    sin_nombre = servicio.subir_fuente(
        proyecto["id"], "datos.json", contenido, {"clave_json": ""})
    assert sin_nombre["nombre"] == "lista sin nombre (datos.json)"
    avisos = " ".join(sin_nombre["avisos_archivo"])
    assert "Se ha cargado la lista sin nombre" in avisos
    assert "«»" not in avisos
    clientes = servicio.subir_fuente(
        proyecto["id"], "datos.json", contenido, {"clave_json": "clientes"})
    avisos_clientes = " ".join(clientes["avisos_archivo"])
    assert "«sin nombre»" in avisos_clientes
    assert "«»" not in avisos_clientes


def test_detalle_ventana_lista_sin_nombre_se_nombra_como_tal(
        servicio: Servicio) -> None:
    """El detalle de la ventana dice «lista sin nombre», nunca ««»»."""
    proyecto = servicio.crear_proyecto("Detalle sin nombre")
    contenido = json.dumps({
        "": [{"nombre": "Carmen"}],
        "pedidos": [{"id": 1}],
    }).encode()
    with pytest.raises(EleccionNecesariaError) as error:
        servicio.subir_fuente(proyecto["id"], "datos.json", contenido)
    detalle = str(error.value)
    assert "trae varias listas de filas («lista sin nombre», «pedidos»)" \
        in detalle
    assert "«»" not in detalle
    assert error.value.eleccion["opciones"] == ["", "pedidos"]

    # Y si la sin nombre es la única, su aviso también la nombra.
    unica = servicio.subir_fuente(
        proyecto["id"], "unica.json",
        json.dumps({"": [{"nombre": "Elena"}], "total": 1}).encode())
    avisos = " ".join(unica["avisos_archivo"])
    assert "dentro de «lista sin nombre»" in avisos
    assert "«»" not in avisos


def test_avisos_correccion_g21_en_la_interfaz_real(tmp_path: Path) -> None:
    """El JS real, ejecutado con node: lote, JSON, género y cierre único.

    En lote, una elegida que no entra se dice con su porqué y el lote
    no se da por bueno; al entrar varias listas JSON el aviso no dice
    que la otra no se cargó ni repite «se ha cargado la lista» por
    fuente; en ZIP con varias no se suma «se ha cargado «…» de dentro
    del ZIP» por fuente (tampoco heredado en ZIP→JSON) y los avisos
    reales se conservan una vez; en ZIP se marca «un archivo»; y la
    confirmación de cierre
    en elección única habla de pulsar la opción, no de aceptar.
    """
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("sin node no se puede ejecutar la interfaz")
    raiz = Path(__file__).resolve().parents[2]
    fuentes = (raiz / "frontend/comun/fuentes-origen.js").read_text(
        encoding="utf-8")
    llegada = (raiz / "frontend/comun/llegada-subida.js").read_text(
        encoding="utf-8")
    guion = (
        "const estado = { proyectoId: 'p1', proyecto: { fuentes: [] } };\n"
        "const window = { addEventListener: () => {},"
        " matchMedia: () => ({ matches: false }) };\n"
        "const elemento = () => ({ children: [], style: {},"
        " classList: { add: () => {}, toggle: () => {} },"
        " addEventListener: () => {}, setAttribute: () => {},"
        " append(...hijos) { this.children.push(...hijos); },"
        " appendChild(hijo) { this.children.push(hijo); },"
        " querySelector() { return this.children[0] || null; },"
        " focus: () => {}, showModal() { this.open = true; },"
        " close() { this.open = false; } });\n"
        "const porId = {};\n"
        "let $ = (id) => porId[id] || (porId[id] = elemento());\n"
        "const document = { addEventListener: () => {},"
        " createElement: () => elemento(), activeElement: null,"
        " contains: () => false, querySelectorAll: () => [] };\n"
        "let api = async () => { throw new Error('sin preparar'); };\n"
        "let confirmarCapa = async () => false;\n"
        "let clicFueraDeDialogo = () => true;\n"
        "let mensaje = () => {};\n"
        "let mensajeConTitular = () => {};\n"
        "let mensajeConIrA = () => {};\n"
        + fuentes + "\n" + llegada + "\n"
        "(async () => {\n"
        "  const salida = {};\n"
        # Varias listas JSON: aviso rehecho, sin contradicción.
        "  api = async (ruta, opciones) => {\n"
        "    const datos = opciones.body.get('opciones');\n"
        "    const elegida = datos ? JSON.parse(datos).clave_json : null;\n"
        "    if (!elegida) { const error = new Error('elige');"
        "      error.eleccion = { tipo: 'clave_json',"
        "        opciones: ['clientes', 'pedidos'] }; throw error; }\n"
        "    const otra = elegida === 'clientes' ? 'pedidos' : 'clientes';\n"
        "    return { nombre: elegida + ' (datos.json)', num_filas: 1,"
        "      avisos_archivo: ["
        "        'Se ha cargado la lista «' + elegida +"
        "          '» del archivo JSON.',"
        "        'El resto de claves de la raíz («' + otra +"
        "          '», «total») no se ha cargado: solo se carga la lista"
        "          de filas.'] };\n"
        "  };\n"
        "  pedirEleccion = async () => ({ varias: ['clientes', 'pedidos'],"
        "    tipo: 'clave_json', clave: 'clave_json' });\n"
        "  const subida = await enviarArchivoConEleccion('/api/x',"
        "    { name: 'datos.json' }, null, true);\n"
        "  salida.avisosJson = subida.avisos_archivo;\n"
        "  salida.resumenJson = resumenFuentesCargadas(subida, 'datos.json');\n"
        # ZIP con varias: el «se ha cargado… de dentro del ZIP» por
        # fuente no se suma al resumen; el aviso real de ignorados sí,
        # una sola vez.
        "  api = async (ruta, opciones) => {\n"
        "    const datos = opciones.body.get('opciones');\n"
        "    const op = datos ? JSON.parse(datos) : {};\n"
        "    if (!op.archivo_zip) { const error = new Error('elige');"
        "      error.eleccion = { tipo: 'zip', opciones:"
        "        ['datos/clientes.csv', 'datos/pedidos.csv'] };"
        "      throw error; }\n"
        "    return { nombre: op.archivo_zip + ' (paquete.zip)',"
        "      num_filas: 2, avisos_archivo: ["
        "        'Se ha cargado «' + op.archivo_zip +"
        "          '» de dentro del ZIP.',"
        "        'El ZIP traía 1 archivos que no son datos admitidos "
        "y no se han cargado.'] };\n"
        "  };\n"
        "  pedirEleccion = async () => ({"
        "    varias: ['datos/clientes.csv', 'datos/pedidos.csv'],"
        "    tipo: 'zip', clave: 'archivo_zip' });\n"
        "  const subidaZip = await enviarArchivoConEleccion('/api/x',"
        "    { name: 'paquete.zip' }, null, true);\n"
        "  salida.avisosZip = subidaZip.avisos_archivo;\n"
        "  salida.resumenZip ="
        "    resumenFuentesCargadas(subidaZip, 'paquete.zip');\n"
        # ZIP con un JSON de varias listas más otro archivo: ni el
        # aviso del ZIP heredado ni el del otro archivo se suman; el
        # resto no cargado se dice una sola vez.
        "  api = async (ruta, opciones) => {\n"
        "    const datos = opciones.body.get('opciones');\n"
        "    const op = datos ? JSON.parse(datos) : {};\n"
        "    if (!op.archivo_zip) { const error = new Error('elige');"
        "      error.eleccion = { tipo: 'zip',"
        "        opciones: ['listas.json', 'extra.csv'] }; throw error; }\n"
        "    if (op.archivo_zip === 'listas.json' && !op.clave_json) {"
        "      const error = new Error('elige');"
        "      error.eleccion = { tipo: 'clave_json',"
        "        opciones: ['clientes', 'pedidos'] }; throw error; }\n"
        "    if (op.archivo_zip === 'listas.json') {\n"
        "      const otra = op.clave_json === 'clientes'"
        "        ? 'pedidos' : 'clientes';\n"
        "      return { nombre: op.clave_json +"
        "          ' (listas.json (paquete.zip))', num_filas: 1,"
        "        avisos_archivo: ["
        "          'Se ha cargado «listas.json» de dentro del ZIP.',"
        "          'Se ha cargado la lista «' + op.clave_json +"
        "            '» del archivo JSON.',"
        "          'El resto de claves de la raíz («' + otra +"
        "            '», «total») no se ha cargado: solo se carga la "
        "lista de filas.'] };\n"
        "    }\n"
        "    return { nombre: 'extra.csv (paquete.zip)', num_filas: 1,"
        "      avisos_archivo: ["
        "        'Se ha cargado «extra.csv» de dentro del ZIP.'] };\n"
        "  };\n"
        "  pedirEleccion = async (eleccion) => eleccion.tipo === 'zip'\n"
        "    ? { varias: ['listas.json', 'extra.csv'], tipo: 'zip',"
        "        clave: 'archivo_zip' }\n"
        "    : { varias: ['clientes', 'pedidos'], tipo: 'clave_json',"
        "        clave: 'clave_json' };\n"
        "  const subidaZipJson = await enviarArchivoConEleccion('/api/x',"
        "    { name: 'paquete.zip' }, null, true);\n"
        "  salida.avisosZipJson = subidaZipJson.avisos_archivo;\n"
        "  salida.resumenZipJson ="
        "    resumenFuentesCargadas(subidaZipJson, 'paquete.zip');\n"
        # Lote: una elegida no entra y se dice, sin darlo por bueno.
        "  subirArchivo = async (archivo) => archivo.name === 'tienda.sql'"
        "    ? { ok: true, subida: { num_filas: 1, varias: true,"
        "        fuentes_cargadas: [{ nombre: 'productos (tienda.sql)' }],"
        "        no_cargadas: [{ nombre: 'pedidos', mensaje:"
        "          '«pedidos (tienda.sql)» ya está en este proyecto."
        "          Elige otra tabla. No se ha subido nada.' }] } }"
        "    : { ok: true, subida: { num_filas: 1 } };\n"
        "  pintarFuentes = () => {};\n"
        "  mensajeConTitular = (id, titular, cuerpo, tipo) => {"
        "    salida.lote = { titular, cuerpo, tipo }; };\n"
        "  mensajeConIrA = () => { salida.loteIrA = true; };\n"
        "  await subirArchivos([{ name: 'tienda.sql' },"
        "    { name: 'simple.csv' }]);\n"
        # ZIP: «un archivo», no «una archivo».
        "  pedirOpcionEleccion({ tipo: 'zip',"
        "    opciones: ['a.csv', 'b.csv'] }, { name: 'paquete.zip' },"
        "    'Elige', true);\n"
        "  salida.lineaZip = porId['eleccion-marcadas'].textContent;\n"
        # Separador único: pulsar la opción, sin botón Aceptar.
        "  confirmarCapa = async (opciones) => {"
        "    salida.confirmacion = opciones.texto; return false; };\n"
        "  pedirOpcionEleccion({ tipo: 'separador_csv',"
        "    opciones: ['coma', 'punto y coma'] },"
        "    { name: 'datos.csv' }, 'Elige', true);\n"
        "  porId['dialogo-eleccion'].oncancel({ preventDefault: () => {} });\n"
        "  await new Promise((seguir) => setTimeout(seguir, 10));\n"
        "  process.stdout.write(JSON.stringify(salida));\n"
        "})().catch((error) => { console.error(error);"
        " process.exit(1); });\n"
    )
    guion_ruta = tmp_path / "correccion_g21.js"
    guion_ruta.write_text(guion, encoding="utf-8")
    resultado = subprocess.run(
        [node, str(guion_ruta)], capture_output=True, text=True,
        timeout=60, check=False,
    )
    assert resultado.returncode == 0, resultado.stderr
    salida = json.loads(resultado.stdout)
    assert salida["avisosJson"] == [
        "Del archivo no ha entrado el resto («total»): solo entran las "
        "listas de filas que marques."
    ]
    assert "Se ha cargado" not in salida["resumenJson"]
    # ZIP con varias: sin el aviso por fuente que el resumen ya
    # cuenta, y el aviso real de ignorados una sola vez.
    assert salida["avisosZip"] == [
        "El ZIP traía 1 archivos que no son datos admitidos "
        "y no se han cargado."
    ]
    assert "de dentro del ZIP" not in salida["resumenZip"]
    assert "Han entrado 2 fuentes de «paquete.zip»" in salida["resumenZip"]
    # ZIP→JSON anidado: solo el resto no cargado, una vez.
    assert salida["avisosZipJson"] == [
        "Del archivo no ha entrado el resto («total»): solo entran las "
        "listas de filas que marques."
    ]
    assert "de dentro del ZIP" not in salida["resumenZipJson"]
    assert "no todo entró" in salida["lote"]["titular"]
    assert salida["lote"]["tipo"] == "aviso-msg"
    assert "no entró «pedidos»" in salida["lote"]["cuerpo"]
    assert "ya está en este proyecto" in salida["lote"]["cuerpo"]
    assert "loteIrA" not in salida
    assert salida["lineaZip"] == "Marca al menos un archivo para poder cargar."
    assert "pulsar la opción que quieras" in salida["confirmacion"]
    assert "aceptar cuando" not in salida["confirmacion"]
