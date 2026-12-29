"""Piezas comunes del transporte HTTP: contexto, respuestas y subidas.

Aquí vive lo que comparten las rutas: el servicio de la cuenta de
cada petición, la conversión a JSON, las respuestas de archivo y
de error, la lectura de subidas con tope y las opciones de lectura
y la casilla de guardar llave en el transporte.
"""

import asyncio
import contextlib
import contextvars
import html
import re
import threading
import unicodedata
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import Request, UploadFile
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from etlmaster.dominio.validaciones import TextoNoSanoError
from etlmaster.entrada.formatos import ClaveJsonDuplicadaError, cargar_json_sin_duplicadas


def _carpeta_recurso(nombre: str) -> Path:
    """Carpeta de recursos (``activos`` o ``frontend``) de la instalación.

    En el repositorio viven en la raíz del proyecto, junto a
    ``src/``; en el paquete instalado viajan dentro de
    ``etlmaster/``. Se usa la primera que exista y, si no existe
    ninguna, la de la raíz del proyecto, para que el error al
    servirla nombre la ruta esperada.
    """
    aqui = Path(__file__).resolve()
    candidatas = (aqui.parents[1] / nombre, aqui.parents[3] / nombre)
    for candidata in candidatas:
        if candidata.is_dir():
            return candidata
    return candidatas[1]


# Activos e interfaz viven fuera del código: en la raíz del
# proyecto (``activos/`` y ``frontend/``) y, al empaquetar,
# dentro de ``etlmaster/`` en la rueda. La página principal es
# ``frontend/index.html`` y el resto de páginas se sirve bajo
# ``/frontend/``.
_RUTA_ACTIVOS = _carpeta_recurso("activos")
_RUTA_FRONTEND = _carpeta_recurso("frontend")
_RUTA_INTERFAZ = _RUTA_FRONTEND / "index.html"
_RUTA_INTER = _RUTA_ACTIVOS / "inter-variable.woff2"

# Activos del lienzo Dashboard (ECharts y GridStack),
# versionados con manifiesto de huellas y servidos desde la
# propia aplicación. Sin CDN: el panel funciona sin internet.
_ACTIVOS_VENDOR = {
    # Marca ETLMaster elegante: lockup de cabecera/acceso,
    # simbolo de cabecera movil y favicon hija claro/oscuro + PNG,
    # versionados con huellas en activos/MANIFIESTO-MARCA.json.
    "etlmaster-icono.svg": "image/svg+xml",
    "etlmaster-lockup-claro.svg": "image/svg+xml",
    "etlmaster-lockup-oscuro.svg": "image/svg+xml",
    "etlmaster-simbolo-claro.svg": "image/svg+xml",
    "etlmaster-simbolo-oscuro.svg": "image/svg+xml",
    "etlmaster-favicon-claro.svg": "image/svg+xml",
    "etlmaster-favicon-oscuro.svg": "image/svg+xml",
    "etlmaster-favicon-claro-256.png": "image/png",
    "etlmaster-favicon-claro-48.png": "image/png",
    "etlmaster-favicon-claro-32.png": "image/png",
    "etlmaster-favicon-claro-16.png": "image/png",
    "etlmaster-favicon-oscuro-48.png": "image/png",
    "etlmaster-favicon-oscuro-32.png": "image/png",
    "etlmaster-favicon-oscuro-16.png": "image/png",
    "echarts.min.js": "text/javascript",
    "gridstack-all.js": "text/javascript",
    "gridstack.min.css": "text/css",
}


# Iconos reales de formatos (vscode-icons, CC BY-SA 4.0): lista
# cerrada de archivos servidos; manifiesto con huellas y huecos
# declarados en activos/MANIFIESTO-ICONOS-FORMATOS.json.
_ICONOS_FORMATOS = frozenset({"excel.svg", "csv.svg", "json.svg", "ods.svg", "texto.svg", "xml.svg", "yaml.svg", "html.svg", "zip.svg", "avro.svg", "sqlite.svg", "parquet.svg", "pdf.svg", "generico.svg"})


# Servicio de la cuenta de la petición en curso (modo servidor). La
# guardia lo fija antes de llamar al endpoint y lo retira al terminar;
# los endpoints no cambian: hablan con el proxy como con el servicio
# local de siempre.
_servicio_contexto: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "etlmaster_servicio_cuenta", default=None
)
_cuenta_contexto: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "etlmaster_cuenta_actual", default=None
)


class _ServicioPorPeticion:
    """Proxy al servicio de la cuenta autenticada de cada petición."""

    def __getattr__(self, nombre: str) -> Any:
        servicio = _servicio_contexto.get()
        if servicio is None:
            raise ValueError("Inicia sesión para usar ETLMaster.")
        return getattr(servicio, nombre)


def _a_jsonable(valor: Any) -> Any:
    """Convierte dicts, objetos del dominio y fechas a datos JSON.

    Args:
        valor: dato devuelto por el servicio (dict, dataclass, objeto con
            atributos, lista/tupla, fecha o escalar).

    Returns:
        Equivalente compuesto solo por dicts, listas y escalares JSON.
    """
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {str(clave): _a_jsonable(dato) for clave, dato in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_a_jsonable(dato) for dato in valor]
    if is_dataclass(valor) and not isinstance(valor, type):
        return _a_jsonable(asdict(valor))
    if hasattr(valor, "__dict__"):
        return {
            clave: _a_jsonable(dato)
            for clave, dato in vars(valor).items()
            if not clave.startswith("_")
        }
    return str(valor)


def _vista_previa_a_dict(resultado: Any) -> dict[str, Any]:
    """Normaliza el resultado de vista previa a la forma JSON del contrato.

    Args:
        resultado: dict del servicio u objeto con tabla/filas_error/avisos.

    Returns:
        Dict con columnas, filas, total, mostrando, filas_error,
        total_filas_error, avisos y descartadas.
    """
    if isinstance(resultado, dict):
        return _a_jsonable(resultado)
    tabla = getattr(resultado, "tabla", None)
    columnas = getattr(tabla, "columnas", ()) if tabla is not None else ()
    filas = getattr(tabla, "filas", ()) if tabla is not None else ()
    filas_error = getattr(resultado, "filas_error", ())
    return {
        "columnas": _a_jsonable(list(columnas)),
        "filas": _a_jsonable(list(filas)),
        "total": getattr(resultado, "total", len(filas)),
        "mostrando": len(filas),
        "filas_error": _a_jsonable(list(filas_error)),
        "total_filas_error": getattr(
            resultado, "num_errores_reales", len(filas_error)
        ),
        "avisos": _a_jsonable(list(getattr(resultado, "avisos", ()))),
        "descartadas": getattr(resultado, "descartadas", 0),
    }


def _error_llano(error: ValueError, por_defecto: str) -> JSONResponse:
    """Traduce un error de negocio en llano a 404 o 422, según el texto.

    Args:
        error: error del servicio, con texto en lenguaje llano.
        por_defecto: texto si el error viniera vacío.

    Returns:
        Respuesta JSON {"detail": texto}: 404 si el texto dice que algo
        no existe, 422 en el resto.
    """
    texto = str(error) or por_defecto
    no_esta = "no existe" in texto.lower() or "está en la papelera" in texto.lower()
    codigo = 404 if no_esta else 422
    return JSONResponse(status_code=codigo, content={"detail": texto})


def _flujo_a_dict(resultado: Any) -> dict[str, Any]:
    """Normaliza el flujo (dict o tupla nodos/conexiones) a la forma JSON.

    Args:
        resultado: dict con nodos/conexiones o tupla (nodos, conexiones).

    Returns:
        Dict {"nodos": [...], "conexiones": [...]}.
    """
    if isinstance(resultado, dict):
        return {
            "nodos": _a_jsonable(resultado.get("nodos", [])),
            "conexiones": _a_jsonable(resultado.get("conexiones", [])),
            "ejecucion": _a_jsonable(resultado.get("ejecucion")),
            "avisos_migracion": _a_jsonable(resultado.get("avisos_migracion", [])),
            "sugerencia_repetir": _a_jsonable(resultado.get("sugerencia_repetir")),
        }
    nodos, conexiones = resultado
    return {"nodos": _a_jsonable(list(nodos)), "conexiones": _a_jsonable(list(conexiones))}


def _respuesta_archivo(datos: bytes, nombre: str, mime: str) -> Response:
    """Construye la respuesta de descarga con nombre seguro y UTF-8.

    Args:
        datos: contenido del archivo.
        nombre: nombre de archivo deseado (puede llevar acentos).
        mime: tipo MIME del archivo.

    Returns:
        Response con Content-Disposition (filename ASCII + filename* UTF-8).

Si el nombre ya es
    ASCII seguro, ``filename`` lo lleva tal
    cual, espacios incluidos, para que previsto y real
    coincidan también en la cabecera; con acentos u otros
    símbolos se conserva el repliegue ASCII anterior y el
    nombre entero viaja en ``filename*``.
    """
    if nombre.isascii() and nombre.strip("._- ") \
            and not any(c in nombre for c in '"\\') \
            and all(ord(c) >= 0x20 for c in nombre):
        ascii_seguro = nombre
    else:
        ascii_seguro = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
        ascii_seguro = "".join(c if c.isalnum() or c in "._-" else "_" for c in ascii_seguro)
        if not ascii_seguro.strip("._-"):
            ascii_seguro = "descarga"
    cabecera = f"attachment; filename=\"{ascii_seguro}\"; filename*=UTF-8''{quote(nombre, safe='')}"
    return Response(content=datos, media_type=mime, headers={"Content-Disposition": cabecera})


async def _exportar_con_puerta_cancelacion(
    peticion: Request, generar: Any,
) -> tuple[bytes, str, str]:
    """Genera el archivo vigilando la desconexión.

    El servicio corre en threadpool con un evento de
    cancelación; un vigilante escucha el canal de recepción y
    lo marca si llega ``http.disconnect`` (quien exportaba
    cancela durante la generación). No vale
    ``is_disconnected``: tras el middleware HTTP de la guardia
    nunca se entera del corte, mientras
    que el mensaje de desconexión sí llega por ``receive`` con
    el cuerpo ya leído. La puerta del servicio, justo antes de
    registrar la línea, impide entonces el registro y la
    entrega: cancelar generando no apunta una vista
    compartida que nadie recibió.
    """
    from etlmaster.aplicacion import ExportacionCanceladaError

    cancelado = threading.Event()

    async def vigilar() -> None:
        try:
            while True:
                mensaje = await peticion.receive()
                if mensaje.get("type") == "http.disconnect":
                    cancelado.set()
                    return
        except Exception:
            # Canal cerrado sin mensaje: no inventar una
            # cancelación que no consta.
            return

    vigilante = asyncio.ensure_future(vigilar())
    try:
        return await run_in_threadpool(
            generar, cancelado.is_set)
    except ExportacionCanceladaError:
        raise
    finally:
        cancelado.set()
        vigilante.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await vigilante


def _error_cancelada(error: ValueError) -> JSONResponse:
    """499 en llano: quien canceló no lo lee; si lo lee, es verdad."""
    return JSONResponse(
        status_code=499, content={"detail": str(error)})


def _pagina_google(texto: str, bien: bool) -> str:
    """Página llana de vuelta tras conectar (o no) la cuenta de Google.

    Args:
        texto: mensaje para la persona usuaria.
        bien: si la conexión salió bien.

    Returns:
        HTML mínimo con enlace de vuelta a la aplicación.
    """
    color = "#15803d" if bien else "#b91c1c"
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        "<title>ETLMaster · Google</title></head>"
        '<body style="font-family:system-ui,sans-serif;margin:3rem auto;'
        'max-width:34rem;padding:0 1rem;color:#0f2233">'
        f'<h1 style="color:{color};font-size:1.3rem">Google Sheets</h1>'
        f"<p>{html.escape(texto)}</p>"
        '<p><a href="/">Volver a ETLMaster</a></p></body></html>'
    )


def _servicio_por_defecto() -> Any:
    """Crea el servicio real desde la configuración del entorno.

    Returns:
        Instancia de Servicio con repositorio según ETLMASTER_DATABASE_URL.
    """
    from etlmaster.aplicacion import Servicio
    from etlmaster.datos.persistencia import crear_repositorio
    from etlmaster.servidor.config import obtener_config

    config = obtener_config()
    from pathlib import Path

    datos_dir = (
        Path(config.datos_dir).expanduser() if config.datos_dir
        else Path.home() / ".etlmaster")
    return Servicio(
        crear_repositorio(config.database_url), datos_dir=datos_dir)


def _tope_subida_mb() -> int:
    """Tope de subida configurado (``ETLMASTER_MAX_SUBIDA_MB``)."""
    from etlmaster.servidor.config import obtener_config

    return max(1, obtener_config().max_subida_mb)


async def _leer_subida(archivo: UploadFile) -> bytes:
    """Lee un archivo subido con tope de tamaño, en trozos.

    Args:
        archivo: archivo recibido en el formulario.

    Returns:
        Contenido completo si cabe en el tope.

    Raises:
        ValueError: en lenguaje llano si supera el tope
            (``ETLMASTER_MAX_SUBIDA_MB``, 100 MB por defecto).
    """
    tope_mb = _tope_subida_mb()
    tope = tope_mb * 1024 * 1024
    trozos: list[bytes] = []
    total = 0
    while True:
        trozo = await archivo.read(1024 * 1024)
        if not trozo:
            break
        total += len(trozo)
        if total > tope:
            raise ValueError(
                f"El archivo supera el máximo de {tope_mb} MB que acepta "
                "la aplicación. Divídelo en partes o sube el límite con "
                "ETLMASTER_MAX_SUBIDA_MB en el .env."
            )
        trozos.append(trozo)
    return b"".join(trozos)


def _opciones_lectura(opciones: str | None) -> dict | None:
    """Interpreta el campo de formulario ``opciones`` (JSON) de una subida.

    Lleva la elección ya hecha cuando el archivo trae varias tablas
    posibles: ``archivo_zip``, ``tabla_sqlite``, ``clave_json``,
    ``separador_csv`` o ``columnas_ancho_fijo``. Sin campo, None.
    """
    if opciones is None or not opciones.strip():
        return None
    try:
        # Sin claves repetidas: dos «clave_json» se quedaban con la
        # última elección en silencio y se cargaba otra lista.
        datos = cargar_json_sin_duplicadas(opciones)
    except ClaveJsonDuplicadaError as fallo:
        raise ValueError(
            f"Las opciones de lectura traen «{fallo.clave}» repetida y "
            "una elección taparía a la otra. Vuelve a intentarlo. "
            "No se ha subido nada."
        ) from None
    except TextoNoSanoError as fallo:
        raise ValueError(
            f"Las opciones de lectura traen en «{fallo.ruta}» un "
            "texto con caracteres que no se pueden guardar (un "
            "carácter suelto o de control), así que esa elección no "
            "vale. Elige de nuevo y vuelve a subir el archivo. "
            "No se ha subido nada."
        ) from None
    except (ValueError, RecursionError):
        raise ValueError(
            "Las opciones de lectura no tienen la forma esperada. "
            "Vuelve a intentarlo. No se ha subido nada."
        ) from None
    if not isinstance(datos, dict):
        raise ValueError(
            "Las opciones de lectura no tienen la forma esperada. "
            "Vuelve a intentarlo. No se ha subido nada."
        )
    return datos


_CASILLA_MARCADA = ("true", "1", "yes", "on", "t", "y")
_CASILLA_SIN_MARCAR = ("false", "0", "no", "off", "f", "n")


def _guardar_llave_marcada_transporte(valor: Any) -> bool:
    """Interpreta la casilla fuera del cuerpo JSON, igual que en él.

    Misma vara que el servicio: marcada con verdadero, 1
    o «true»/«yes»/«on»/«t»/«y»; sin marcar con falso, 0, nulo
    o «false»/«no»/«off»/«f»/«n»; otro tipo o texto («si») es
    error de forma en llano, nunca silencio ni adivinanza.
    """
    if valor is None or isinstance(valor, bool):
        return bool(valor)
    if isinstance(valor, (int, float)) and valor in (0, 1):
        return bool(valor)
    if isinstance(valor, str):
        texto = valor.strip().lower()
        if texto in _CASILLA_MARCADA:
            return True
        if texto in _CASILLA_SIN_MARCAR:
            return False
    raise ValueError(
        "La casilla de guardar la llave no tiene la forma "
        "esperada: tiene que venir marcada o sin marcar. "
        "No se ha guardado nada; déjala marcada solo al cargar "
        "una fuente BD o API, o guarda la llave en Ajustes, "
        "«Llaves de fuentes».")


def _casilla_suelta_marcada(valores: list[str]) -> bool:
    """Casilla como campo suelto de formulario, repetida o no.

    Se declara como lista de textos y se interpreta aquí: con
    un solo sí/no, FastAPI se quedaba con el último valor y un
    «true» seguido de «false» se ignoraba en silencio, y un
    campo vacío contaba como sin marcar sin decirlo. Ahora
    cualquier marcada manda y un texto raro o vacío es error
    de forma en llano.
    """
    return any(
        _guardar_llave_marcada_transporte(valor)
        for valor in valores)


def _rechazar_guardar_llave_transporte(
        accion: str, marcada: Any,
        cierre: str = "No se ha guardado nada.") -> None:
    """Casilla marcada donde no se guarda: rechazo llano.

    Para los caminos que el servicio no recibe (multipart de
    copias/importar, exportar y previa en el transporte): la
    casilla nunca se ignora en silencio y se dice dónde sí.
    """
    if _guardar_llave_marcada_transporte(marcada):
        raise ValueError(
            f"{accion} no guarda ninguna llave. La llave de una "
            "fuente BD o API solo se guarda marcando su casilla "
            "al cargarla o en Ajustes, «Llaves de fuentes». "
            + cierre)


def _guardar_llave_marcada_json(valor: Any) -> bool:
    """Interpreta la casilla en el cuerpo JSON, como su campo declarado.

    Misma vara que el ``bool`` de los modelos de entrada:
    marcada con verdadero, 1 o «true»/«yes»/«on»/«t»/«y»/«1»;
    sin marcar con falso, 0 o «false»/«no»/«off»/«f»/«n»/«0»
    (sin distinción de mayúsculas); nulo, texto con espacios
    (« true »), «si», 2, una lista o un diccionario es error
    de forma en llano, nunca silencio ni adivinanza.
    """
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)) and valor in (0, 1):
        return bool(valor)
    if isinstance(valor, str):
        texto = valor.lower()
        if texto in _CASILLA_MARCADA:
            return True
        if texto in _CASILLA_SIN_MARCAR:
            return False
    raise ValueError(
        "La casilla de guardar la llave no tiene la forma "
        "esperada: tiene que venir marcada o sin marcar. "
        "No se ha guardado nada; déjala marcada solo al cargar "
        "una fuente BD o API, o guarda la llave en Ajustes, "
        "«Llaves de fuentes».")


# Caminos POST cuyo modelo de entrada declara ``guardar_llave``
# arriba: lo honran guardando al cargar (BD/API), lo declaran
# en la nota (vista previa API) o lo rechazan en llano (probar,
# URL, Sheets, previa, foto, exportar, actualizar, escritura).
# La guardia central les deja pasar la casilla declarada a su
# lógica; cualquier otra aparición en el cuerpo (extra de un
# camino sin campo o anidada en diccionarios libres como
# ``definicion``/``parametros``/``regla``/``datos``) se
# rechaza en la guardia, sin aplicar nada.
_RUTAS_CASILLA_DECLARADA = tuple(re.compile(patron) for patron in (
    r"^/api/proyectos/[^/]+/fuentes/"
    r"(base-datos(/probar)?|api(/vista-previa)?|url|sheets)$",
    r"^/api/proyectos/[^/]+/nodos/previa-impacto$",
    r"^/api/proyectos/[^/]+/salidas/[^/]+/"
    r"(foto|exportar-bd(/probar|/previa)?)$",
    r"^/api/proyectos/[^/]+/dashboard/actualizar-ahora$",
    r"^/api/proyectos/[^/]+/dashboard/paneles/[^/]+/"
    r"(foto-exportacion|preparar-exportacion|"
    r"nombre-previsto-exportacion|exportar-(pdf|png|html|datos))$",
    r"^/api/proyectos/[^/]+/informes/[^/]+/"
    r"(exportar-copia|exportar-copia-bd(/probar)?)$",
))
_RUTA_PREVIA_IMPACTO = re.compile(
    r"^/api/proyectos/[^/]+/nodos/previa-impacto$")
_RUTA_ACTUALIZAR_AHORA = re.compile(
    r"^/api/proyectos/[^/]+/dashboard/actualizar-ahora$")
_RUTA_DEDUCIR_EJEMPLOS = re.compile(
    r"^/api/proyectos/[^/]+/deducir-ejemplos$")


def _casilla_declarada_en(
        metodo: str, ruta: str, camino: tuple) -> bool:
    """True si esa aparición es el campo que el camino ya juzga.

    Arriba en los caminos con campo declarado, dentro de
    ``parametros`` en la previa de impacto y en cada entrada
    de ``contrasenas`` al actualizar: ahí la lógica existente
    honra, declara o rechaza, y la guardia solo exige la
    forma JSON de la casilla. Solo en POST, el método de esos
    caminos: en otro método no hay campo que honre nada.
    """
    if metodo != "POST":
        return False
    if camino == ("guardar_llave",):
        return any(patron.match(ruta)
                   for patron in _RUTAS_CASILLA_DECLARADA)
    if camino == ("parametros", "guardar_llave"):
        return bool(_RUTA_PREVIA_IMPACTO.match(ruta))
    return (
        len(camino) == 3
        and camino[0] == "contrasenas"
        and isinstance(camino[1], int)
        and camino[2] == "guardar_llave"
        and bool(_RUTA_ACTUALIZAR_AHORA.match(ruta)))


def _revisar_guardar_llave_cuerpo_json(
        metodo: str, ruta: str,
        datos: Any) -> tuple[int, str] | None:
    """Ningún ``guardar_llave`` del cuerpo JSON se ignora.

    Escaneo a cualquier nivel del cuerpo ya leído: marcada
    fuera de su campo declarado se rechaza en llano diciendo
    dónde sí se guarda, sin aplicar nada; rara es error de
    forma; sin marcar pasa como siempre; la declarada pasa a
    la lógica de su camino. Única excepción, estrecha y solo
    para datos de filas: la clave directa de cada fila de
    ``ejemplos`` al deducir una columna es el nombre de una
    columna de los datos de ejemplo (su valor es la celda,
    sea «si», 2 o nulo), no la casilla; no cubre
    ``definicion``, ``opciones``, ``parametros`` ni ningún
    extra de acción, ni niveles más hondos de la fila. La
    columna llamada así dentro de un archivo que se carga
    tampoco es casilla: viaja en el archivo, no en el cuerpo.
    """
    pila: list[tuple[Any, tuple]] = [(datos, ())]
    while pila:
        valor, camino = pila.pop()
        if isinstance(valor, dict):
            for clave, item in reversed(list(valor.items())):
                camino_item = camino + (clave,)
                if clave == "guardar_llave" and not (
                        len(camino_item) == 3
                        and camino_item[0] == "ejemplos"
                        and isinstance(camino_item[1], int)
                        and metodo == "POST"
                        and _RUTA_DEDUCIR_EJEMPLOS.match(ruta)):
                    try:
                        marcada = _guardar_llave_marcada_json(item)
                    except ValueError as error:
                        return 422, str(error)
                    if marcada and not _casilla_declarada_en(
                            metodo, ruta, camino_item):
                        return 400, (
                            "Esta acción no guarda ninguna "
                            "llave y la casilla de guardar la "
                            "llave marcada aquí se ignoraría. "
                            "La llave de una fuente BD o API "
                            "solo se guarda marcando su casilla "
                            "al cargarla o en Ajustes, «Llaves "
                            "de fuentes». No se ha guardado "
                            "nada ni se ha aplicado la acción: "
                            "quita la casilla de esta petición "
                            "y reinténtalo.")
                pila.append((item, camino_item))
        elif isinstance(valor, list):
            for indice, item in reversed(list(enumerate(valor))):
                pila.append((item, camino + (indice,)))
    return None
