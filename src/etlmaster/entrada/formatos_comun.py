"""Formatos: elección de lectura, decodificación y valores en bruto."""


import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from etlmaster.dominio.tipos import clasificar_valor
from etlmaster.dominio.validaciones import (
    TextoNoSanoError,
    texto_sano,
    validar_texto_sano_profundo,
)

Valor = str | int | float | bool | None

MAX_FILAS = 2_000_000

MAX_COLUMNAS = 1000

MAX_BYTES_DESCOMPRIMIDOS = 200 * 1024 * 1024

MAX_ENTRADAS_ZIP = 1000

_RATIO_BOMBA = 100

_BYTES_BOMBA = 10 * 1024 * 1024

EXTENSIONES_DATOS = frozenset(
    {
        ".csv",
        ".tsv",
        ".txt",
        ".dat",
        ".json",
        ".jsonl",
        ".ndjson",
        ".xml",
        ".xlsx",
        ".xlsm",
        ".xls",
        ".ods",
        ".yaml",
        ".yml",
        ".html",
        ".htm",
        ".avro",
        ".sqlite",
        ".db",
        ".sqlite3",
        ".sql",
        ".parquet",
        ".feather",
        ".arrow",
        ".orc",
        ".bc3",
        ".eiac",
        ".sepa",
        ".gz",
    }
)

_EXTENSIONES_TEXTO_GZ = frozenset(
    {
        ".csv",
        ".tsv",
        ".txt",
        ".dat",
        ".json",
        ".jsonl",
        ".ndjson",
        ".xml",
        ".yaml",
        ".yml",
        ".html",
        ".htm",
        ".bc3",
        ".eiac",
        ".sepa",
        ".sql",
    }
)

_FORMATOS_ADMITIDOS = (
    "CSV, TSV, texto delimitado (.txt), ancho fijo (.dat), JSON, "
    "JSONL/NDJSON, XML, Excel (.xlsx, .xlsm y .xls), ODS, YAML, HTML con "
    "tablas, Avro, BC3 de construcción (.bc3), EIAC de seguros (.eiac), "
    "SEPA bancario (.xml o .sepa), "
    "SQLite (.sqlite, .db o .sqlite3), volcado de MySQL (.sql), un ZIP con archivos "
    "de datos, Parquet/Feather/ORC (con el extra «parquet») y los formatos "
    "de texto comprimidos en .gz"
)


class EleccionNecesariaError(ValueError):
    """El archivo trae varias tablas posibles y hay que elegir.

    No es un archivo corrupto: la interfaz enseña las opciones y vuelve a
    subir el mismo archivo con ``opciones`` (``archivo_zip``,
    ``tabla_sqlite``, ``tabla_volcado``, ``hoja_excel``, ``clave_json``,
    ``separador_csv`` o ``columnas_ancho_fijo``); si se marcan varias
    tablas, hojas, archivos o listas, sube el mismo archivo una vez por
    cada elegida y cada una entra como su propia fuente. El
    atributo ``eleccion`` lleva el contrato con la interfaz:
    ``{"tipo": ..., "titulo": str, "opciones": [str, ...]}`` y, para
    ancho fijo, además ``"lineas"`` con las primeras líneas del archivo.
    """

    def __init__(self, mensaje: str, eleccion: dict) -> None:
        super().__init__(mensaje)
        self.eleccion = eleccion


class EleccionGuardadaAusenteError(ValueError):
    """Lo elegido al cargar ya no está en el archivo renovado.

    La hoja, tabla, lista o archivo de dentro del ZIP que la persona
    eligió al cargar ha desaparecido o se ha renombrado. No es un
    archivo corrupto ni un fallo transitorio: en la pasada desatendida
    no se importa otra cosa en su lugar en silencio y no se reintenta como si estuviera a medio
    guardar.
    El texto ya viene en llano del lector de cada formato.
    """


class EleccionInvalidaError(ValueError):
    """La elección de lectura en sí no vale, antes de mirar el archivo.

    Separador que no es ningún candidato, columnas de ancho fijo
    solapadas, duplicadas o fuera de rango, hoja, lista, archivo o
    tabla con un texto que ninguna elección real puede producir
    (detalle importado o corrupto en la base, o una opción inválida
    en carga manual). Hermano de ``EleccionGuardadaAusenteError``:
    no es un archivo corrupto ni a medio guardar, así que la pasada
    desatendida no reintenta ni descarta el valor en silencio para
    adivinar otra cosa; avisa de qué elección guardada no vale y de
    que se arregla volviendo a cargar eligiendo de nuevo. El texto
    es el motivo en llano, sin el prefijo del archivo: quien llama
    añade la fuente y la salida que toca en su contexto.
    """


# Elecciones de lectura que una persona puede hacer al cargar y que
# la fuente guarda para releer el archivo renovado igual (ruta
# vigilada): hoja de Excel/ODS, separador CSV, lista JSON/YAML,
# archivo de dentro del ZIP, tabla SQLite, tabla del volcado y
# columnas de ancho fijo.
# No hay opción de codificación ni de fila de cabecera: se detectan
# igual en cada lectura. HTML no ofrece elección (tabla mayor
# avisada), así que no hay nada que guardar de él.
OPCIONES_LECTURA_TEXTO = (
    "hoja_excel", "separador_csv", "clave_json", "archivo_zip",
    "tabla_sqlite", "tabla_volcado",
)

# Nombre llano de cada separador candidato, para pedir elección sin
# enseñar un tabulador invisible como opción. Es también el dominio
# entero de ``separador_csv``: el separador tal cual o su nombre
# llano, nada más (ver ``validar_opciones_lectura``).
_NOMBRE_SEPARADOR = {
    ",": "coma (,)",
    ";": "punto y coma (;)",
    "\t": "tabulador",
    "|": "barra vertical (|)",
}

# Topes de cordura de una elección de texto guardada: holgados sobre
# cualquier elección real (una hoja de Excel llega a 31 caracteres,
# una de Sheets a 100) y solo cortan el detalle importado o corrupto
# con un texto desbocado que ninguna elección real produce.
_MAX_HOJA = 255
_MAX_TEXTO_ELECCION = 4096
_MAX_NOMBRE_COLUMNA_ANCHO = 255
_MAX_POSICION_ANCHO = 100_000

# Cómo se nombra cada elección en llano en el aviso de que no vale.
_NOMBRE_ELECCION = {
    "hoja_excel": "la hoja elegida",
    "clave_json": "la lista elegida",
    "archivo_zip": "el archivo de dentro del ZIP elegido",
    "tabla_sqlite": "la tabla elegida",
    "tabla_volcado": "la tabla elegida",
}


def _mostrar_eleccion(valor: Any) -> str:
    """Valor de una elección para el aviso, corto y sin controles.

    Un detalle corrupto puede traer miles de caracteres o saltos de
    línea: el aviso nombra el valor sin volcarlo entero ni romper
    el texto del historial.
    """
    texto = valor if isinstance(valor, str) else repr(valor)
    texto = "".join(
        caracter if caracter.isprintable() else "�" for caracter in texto)
    if len(texto) > 80:
        texto = texto[:77] + "…"
    return texto


def _texto_eleccion_sano(valor: str) -> bool:
    """True si el texto puede guardarse y mostrarse sin romperse.

    Texto sano (``validaciones.texto_sano``): sin carácter nulo ni
    demás controles (C1 incluido), sin surrogates sueltos ni Cf de
    suplantación visual (bidi, BOM, guion suave), que ninguna hoja,
    lista, archivo o tabla real lleva.
    """
    return texto_sano(valor)


def _validar_texto_eleccion(clave: str, valor: Any) -> str:
    """Valida una elección de texto contra el dominio del lector.

    La clave JSON vacía sí vale: una lista puede vivir bajo la clave
    «» de verdad y elegirla es una elección real que el lector
    honra. Hoja, archivo del ZIP y tabla vacíos no nombran nada que
    exista. El archivo del ZIP además es una ruta de dentro del ZIP:
    absoluta, con «..» o con barras invertidas no puede salir de
    ninguna elección real (la interfaz ofrece las rutas de dentro,
    con «/») y no se lee fuera del ZIP por ella.
    """
    nombre = _NOMBRE_ELECCION[clave]
    if not isinstance(valor, str):
        raise EleccionInvalidaError(
            f"{nombre} no vale: consta como "
            f"«{_mostrar_eleccion(valor)}» y debe ser el nombre tal "
            "cual, en texto.")
    tope = _MAX_HOJA if clave == "hoja_excel" else _MAX_TEXTO_ELECCION
    if len(valor) > tope:
        raise EleccionInvalidaError(
            f"{nombre} no vale: el nombre guardado es demasiado "
            f"largo (más de {tope} caracteres) para ser una elección "
            "real.")
    if not _texto_eleccion_sano(valor):
        raise EleccionInvalidaError(
            f"{nombre} «{_mostrar_eleccion(valor)}» no vale: lleva "
            "caracteres que ningún nombre real lleva.")
    if clave != "clave_json" and not valor:
        raise EleccionInvalidaError(
            f"{nombre} no vale: consta vacía y no nombra nada.")
    if clave == "archivo_zip" and (
        valor.startswith(("/", "\\"))
        or re.match(r"[A-Za-z]:", valor)
        or ".." in re.split(r"[/\\]", valor)
        or "\\" in valor
    ):
        raise EleccionInvalidaError(
            f"{nombre} «{_mostrar_eleccion(valor)}» no vale: debe "
            "ser la ruta de un archivo de dentro del ZIP, sin salir "
            "de él.")
    return valor


def _validar_columnas_ancho_fijo(valor: Any) -> list:
    """Valida la definición de ancho fijo entera, como el lector.

    Lista de 1 a 1000 columnas (``MAX_COLUMNAS``) con nombre único
    no vacío y posiciones enteras 1 ≤ desde ≤ hasta ≤ 100000, sin
    solapes. El orden de la definición es el orden de salida y
    puede no ser el de las posiciones: eso es una elección real y
    se honra tal cual; el solape se comprueba ordenando por
    posición, igual que al leer.
    """
    if not isinstance(valor, list) or not valor:
        raise EleccionInvalidaError(
            "la definición de columnas de ancho fijo no vale: debe "
            "ser una lista de columnas con nombre, desde y hasta, "
            "con al menos una columna.")
    if len(valor) > MAX_COLUMNAS:
        raise EleccionInvalidaError(
            "la definición de columnas de ancho fijo no vale: trae "
            f"{len(valor)} columnas y el máximo es {MAX_COLUMNAS}.")
    definicion = []
    nombres_vistos: set[str] = set()
    for posicion, columna in enumerate(valor, start=1):
        if not isinstance(columna, dict):
            raise EleccionInvalidaError(
                f"la columna {posicion} de ancho fijo no vale: debe "
                "llevar nombre, desde y hasta.")
        nombre_columna = columna.get("nombre")
        desde, hasta = columna.get("desde"), columna.get("hasta")
        if (
            not isinstance(nombre_columna, str)
            or not nombre_columna.strip()
            or len(nombre_columna) > _MAX_NOMBRE_COLUMNA_ANCHO
            or not _texto_eleccion_sano(nombre_columna)
        ):
            raise EleccionInvalidaError(
                f"la columna {posicion} de ancho fijo no vale: "
                "necesita un nombre de verdad.")
        if nombre_columna in nombres_vistos:
            raise EleccionInvalidaError(
                "la definición de columnas de ancho fijo no vale: "
                f"hay dos columnas llamadas «{nombre_columna}» y "
                "cada una necesita su nombre.")
        if (
            isinstance(desde, bool) or isinstance(hasta, bool)
            or not isinstance(desde, int)
            or not isinstance(hasta, int)
            or desde < 1 or hasta < desde
            or hasta > _MAX_POSICION_ANCHO
        ):
            raise EleccionInvalidaError(
                "la definición de columnas de ancho fijo no vale: "
                f"las posiciones de «{nombre_columna}» no valen, "
                "«desde» y «hasta» deben ser números enteros con "
                f"1 ≤ desde ≤ hasta ≤ {_MAX_POSICION_ANCHO}.")
        nombres_vistos.add(nombre_columna)
        definicion.append(
            {"nombre": nombre_columna, "desde": desde, "hasta": hasta})
    ordenadas = sorted(definicion, key=lambda c: c["desde"])
    for anterior, siguiente in zip(ordenadas, ordenadas[1:], strict=False):
        if siguiente["desde"] <= anterior["hasta"]:
            raise EleccionInvalidaError(
                "la definición de columnas de ancho fijo no vale: "
                f"las columnas «{anterior['nombre']}» y "
                f"«{siguiente['nombre']}» se solapan "
                f"({anterior['desde']}–{anterior['hasta']} y "
                f"{siguiente['desde']}–{siguiente['hasta']}).")
    return definicion


def validar_opciones_lectura(opciones: Any) -> dict:
    """Elecciones de lectura válidas, o error llano de la que no vale.

    Dominio único de todas las opciones, el mismo que el lector
    honra al leer: separador entre los candidatos que el lector
    acepta (tal cual o su nombre llano), ancho fijo con rangos
    válidos sin solape ni duplicados ni pasar el tope, y hoja,
    lista, archivo del ZIP y tabla como texto sano con límites.

    Una clave conocida presente con un valor que no vale NO se
    descarta en silencio: descartarla dejaría a la pasada adivinar
    otra cosa (otro separador, otra hoja) o importar algo distinto
    de lo elegido sin decirlo. En su lugar sale
    ``EleccionInvalidaError`` con qué elección no vale y por qué,
    para que la pasada avise sin reintentar y la carga manual lo
    rechace en el acto, igual de llano. Solo se descartan las
    claves desconocidas (no son ninguna elección y no pueden
    mandar) y las conocidas a ``None`` (sin elección, como siempre
    las ha tratado el lector).

    Args:
        opciones: dict de elecciones tal cual llegó, ``None`` o
            cualquier cosa si el detalle venía corrupto.

    Returns:
        Dict nuevo solo con las elecciones conocidas y válidas;
        vacío si no había ninguna.

    Raises:
        EleccionInvalidaError: si una elección presente no vale.
    """
    if opciones is None:
        return {}
    if not isinstance(opciones, dict):
        raise EleccionInvalidaError(
            "las opciones de lectura guardadas no valen: no tienen "
            "la forma de una elección (hoja, separador, lista, "
            "archivo, tabla o columnas de ancho fijo).")
    limpias: dict = {}
    for clave in OPCIONES_LECTURA_TEXTO:
        if clave not in opciones or opciones[clave] is None:
            continue
        valor = opciones[clave]
        if clave == "separador_csv":
            if not isinstance(valor, str) or valor not in (
                *_NOMBRE_SEPARADOR, *_NOMBRE_SEPARADOR.values()
            ):
                raise EleccionInvalidaError(
                    "el separador elegido no vale: consta como "
                    f"«{_mostrar_eleccion(valor)}» y debe ser coma, "
                    "punto y coma, tabulador o barra vertical.")
            limpias[clave] = valor
        else:
            limpias[clave] = _validar_texto_eleccion(clave, valor)
    if "columnas_ancho_fijo" in opciones \
            and opciones["columnas_ancho_fijo"] is not None:
        limpias["columnas_ancho_fijo"] = _validar_columnas_ancho_fijo(
            opciones["columnas_ancho_fijo"])
    return limpias


LIMITE_FILAS_LLEGADA = 500_000


def _error_limite_filas(nombre: str) -> ValueError:
    """Rechazo llano por pasar el límite de filas de Llegada.

    No dice la cifra exacta: el rechazo temprano no lee el archivo
    entero, así que no la conoce; el aviso es el mismo venga el
    rechazo del conteo previo o de la comprobación tras leer.
    """
    return _error_lectura(
        nombre,
        "trae más de 500.000 filas; el límite es 500.000. "
        "Divídelo y vuelve a subirlo. No se ha cargado nada.",
    )


def _error_lectura(nombre: str, motivo: str) -> ValueError:
    """Construye el error llano de fuente para un archivo ilegible.

    Args:
        nombre: nombre del archivo que se intentó leer.
        motivo: explicación breve en lenguaje llano.

    Returns:
        ValueError listo para mostrar a la persona usuaria.
    """
    return ValueError(f"No se ha podido leer el archivo «{nombre}»: {motivo}")


def _error_eleccion_ausente(
    nombre: str, motivo: str
) -> EleccionGuardadaAusenteError:
    """Como ``_error_lectura``, pero lo elegido ya no está.

    Mismo texto llano de siempre para la carga con persona delante;
    el tipo distinto deja a la pasada desatendida distinguirlo de un
    archivo corrupto o a medio guardar: no reintenta ni importa otra
    hoja, tabla, lista o archivo en su lugar.
    """
    return EleccionGuardadaAusenteError(
        f"No se ha podido leer el archivo «{nombre}»: {motivo}")


def _decodificar_texto(nombre: str, contenido: bytes, que: str = "texto") -> str:
    """Decodifica un archivo de texto: UTF-8 (con o sin BOM) o UTF-16 con marca.

    Args:
        nombre: nombre del archivo, para los mensajes de error.
        contenido: bytes del archivo.
        que: nombre llano del formato («JSON», «YAML»…) para el error.

    Returns:
        El texto decodificado, sin tocar su contenido.

    Raises:
        ValueError: en llano si no es texto UTF-8/UTF-16 válido.
    """
    if contenido[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return contenido.decode("utf-16")
        except UnicodeDecodeError:
            raise _error_lectura(
                nombre,
                f"no es un archivo de {que} válido. Guárdalo en UTF-8 y vuelve a subirlo.",
            ) from None
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise _error_lectura(
            nombre,
            f"no es un archivo de {que} en UTF-8. Guárdalo en UTF-8 y vuelve a subirlo.",
        ) from None


def _decodificar_texto_heredado(
    nombre: str, contenido: bytes, que: str = "texto"
) -> tuple[str, str | None]:
    """Decodifica texto delimitado/HTML admitiendo el ANSI de Windows.

    Excel en español y muchos ERP guardan el CSV en Windows-1252
    («ANSI»): «Lucía;1.234,56 €» no es UTF-8 y se rechazaba entero,
    obligando a re-guardar a mano el archivo más común. Aquí se lee
    como cp1252 y se avisa; JSON/YAML siguen exigiendo UTF-8, que es
    lo que manda su formato. Un binario renombrado no cuela: si trae
    caracteres de control (NUL y demás) se rechaza como antes.

    Returns:
        Par (texto, aviso o None si ya venía en UTF-8/UTF-16).
    """
    # NUL y demás controles son UTF-8 «válido»: sin este corte, un
    # binario renombrado a .csv cargaba como texto con basura dentro.
    # UTF-16 con marca sí lleva NUL legítimos y queda fuera del corte.
    if contenido[:2] not in (b"\xff\xfe", b"\xfe\xff") and any(
        byte < 0x20 and byte not in (0x09, 0x0A, 0x0C, 0x0D) for byte in contenido
    ):
        raise _error_lectura(
            nombre,
            f"no es un archivo de {que} en UTF-8. Guárdalo en UTF-8 y vuelve a subirlo.",
        )
    try:
        return _decodificar_texto(nombre, contenido, que), None
    except ValueError:
        if contenido[:2] in (b"\xff\xfe", b"\xfe\xff"):
            raise
    if any(byte < 0x20 and byte not in (0x09, 0x0A, 0x0C, 0x0D) for byte in contenido):
        raise _error_lectura(
            nombre,
            f"no es un archivo de {que} en UTF-8. Guárdalo en UTF-8 y vuelve a subirlo.",
        )
    try:
        texto = contenido.decode("cp1252")
    except UnicodeDecodeError:
        raise _error_lectura(
            nombre,
            f"no es un archivo de {que} en UTF-8. Guárdalo en UTF-8 y vuelve a subirlo.",
        ) from None
    return texto, (
        "El archivo venía en la codificación antigua de Windows (ANSI, "
        "como guarda Excel en español sin pedir UTF-8) y se ha leído así, "
        "con sus acentos, eñes y euros. Si algún carácter sale raro, "
        "guárdalo en UTF-8 y vuelve a subirlo."
    )


def _texto_guardable(valor: object) -> bool:
    """True si todo el texto del valor es sano y se puede guardar.

    Sin surrogates sueltos (no caben en UTF-8), sin carácter nulo
    (la base de datos lo rechaza), sin demás controles (C1
    incluido) ni Cf de suplantación visual: el mismo texto sano
    que se exige a lo importado y a la API.
    """
    try:
        validar_texto_sano_profundo(valor)
    except TextoNoSanoError:
        return False
    return True


class _NumeroTexto(str):
    """Literal numérico que llega como texto (precisión/infinito/no-número).

    Lleva el motivo para contarlo solo si de verdad entra en lo cargado:
    contar al parsear contaba también las listas JSON/YAML no elegidas.
    """

    def __new__(cls, literal: str, motivo: str):
        objeto = super().__new__(cls, literal)
        objeto.motivo = motivo
        return objeto


def _contar(avisos_contador: dict | None, clave: str) -> None:
    """Suma uno a un contador de avisos, si quien llama lo lleva."""
    if avisos_contador is not None:
        avisos_contador[clave] = avisos_contador.get(clave, 0) + 1


def _binario_texto(crudo: bytes, avisos_contador: dict | None = None) -> str:
    """Binario como texto UTF-8 si lo es y si no en hexadecimal «0x…».

    Las dos salidas se cuentan: un binario que resulta ser texto llega
    como texto y hay que decirlo, porque en el archivo era binario y
    quien lo mire en la tabla no puede saberlo.
    """
    try:
        texto = crudo.decode("utf-8")
    except UnicodeDecodeError:
        _contar(avisos_contador, "binario")
        return "0x" + crudo.hex()
    _contar(avisos_contador, "binario_texto")
    return texto


def _es_vacio_centinela(valor: Any) -> bool:
    """True si es el vacío centinela de pandas (NaT/NA), no un dato.

    Pyarrow convierte el mínimo de un timestamp en NaT de pandas, que es
    subclase de ``datetime`` y llegaba como el texto «NaT» en la celda:
    un vacío disfrazado de fecha. Llega vacío y avisado.
    """
    return type(valor).__name__ in ("NaTType", "NAType")


def _texto_clave(clave: Any, avisos_contador: dict | None = None) -> str:
    """Nombre de columna desde una clave que no es texto, sin repr.

    ``str(b'hola')`` es «b'hola'», la representación de Python, no el
    dato: una clave binaria llega como su texto (o hexadecimal), una
    fecha como ISO y un conjunto/lista como texto JSON, igual que los
    valores anidados.
    """
    if isinstance(clave, _NumeroTexto):
        _contar(avisos_contador, clave.motivo)
        return str(clave)
    if isinstance(clave, str):
        return clave
    if isinstance(clave, (bytes, bytearray, memoryview)):
        return _binario_texto(bytes(clave), avisos_contador)
    if isinstance(clave, (datetime, date, time)) and not _es_vacio_centinela(clave):
        return clave.isoformat()
    if isinstance(clave, float) and not math.isfinite(clave):
        return "Infinity" if clave > 0 else "-Infinity" if clave < 0 else "NaN"
    if isinstance(clave, (list, tuple, set, frozenset, dict)):
        return json.dumps(
            _normalizar_anidado(clave, avisos_contador), ensure_ascii=False, allow_nan=False
        )
    return str(clave)


def _normalizar_anidado(valor: Any, avisos_contador: dict | None = None) -> Any:
    """Deja un valor anidado listo para JSON válido, sin perder nada.

    ``json.dumps(..., default=str)`` metía la representación de Python
    de un binario (``"b'\\\\xff'"``), entrecomillaba fechas y decimales
    y escribía ``Infinity``/``NaN``, que no es JSON válido. Aquí el
    binario llega como texto o hexadecimal «0x…» (contado), fecha,
    decimal y UUID como su texto, un conjunto como lista ordenada
    (contado: un conjunto no tiene orden ni repetidos), el infinito y
    el no-número como texto «Infinity»/«NaN» y las claves que no son
    texto como su texto, renombrando con «(2)» si dos claves se llaman
    igual al pasar a texto para que ninguna tape a la otra.
    """
    if isinstance(valor, _NumeroTexto):
        _contar(avisos_contador, valor.motivo)
        return str(valor)
    if valor is None or isinstance(valor, (str, bool, int)):
        return valor
    if isinstance(valor, float):
        if math.isfinite(valor):
            return valor
        _contar(avisos_contador, "no_finito")
        return "Infinity" if valor > 0 else "-Infinity" if valor < 0 else "NaN"
    if _es_vacio_centinela(valor):
        _contar(avisos_contador, "vacio_centinela")
        return None
    if isinstance(valor, (bytes, bytearray, memoryview)):
        return _binario_texto(bytes(valor), avisos_contador)
    if isinstance(valor, dict):
        claves = [_texto_clave(clave, avisos_contador) for clave in valor]
        avisos_renombre: list[str] = []
        unicas = _nombres_unicos(claves, avisos_renombre)
        if avisos_renombre and avisos_contador is not None:
            avisos_contador.setdefault("renombres", []).extend(avisos_renombre)
        return {
            unica: _normalizar_anidado(subvalor, avisos_contador)
            for unica, subvalor in zip(unicas, valor.values(), strict=True)
        }
    if isinstance(valor, (list, tuple)):
        return [_normalizar_anidado(subvalor, avisos_contador) for subvalor in valor]
    if isinstance(valor, (set, frozenset)):
        _contar(avisos_contador, "conjunto")
        normalizados = [_normalizar_anidado(subvalor, avisos_contador) for subvalor in valor]
        return sorted(normalizados, key=lambda v: (type(v).__name__, str(v)))
    # Fecha, duración, Decimal, UUID y cualquier otro escalar con texto
    # propio: el mismo criterio que una celda suelta.
    return _valor_celda(valor, avisos_contador)


def _valor_celda(valor: Any, avisos_contador: dict | None = None) -> Valor:
    """Deja un valor de cualquier formato como valor de celda en bruto.

    Escalar (texto, entero, decimal, sí/no, vacío) tal cual; infinito y
    no-número tal cual pero contados para avisar, porque en la tabla no
    se distinguen de una cifra. Fecha, hora y
    fecha-hora como texto ISO; una duración (``timedelta``, tipo duration
    de Arrow) como «H:MM» —«30:15» si pasa de un día, «-1:30» si es
    negativa y con segundos si los hay—, que es como la lee el tipo
    duración; un decimal exacto (``Decimal``) como texto sin perder
    precisión; un UUID como su texto, sin comillas; binario como texto si
    es UTF-8 válido y si no en
    hexadecimal con prefijo ``0x`` (las dos salidas se cuentan en
    ``avisos_contador`` para avisar); objeto, lista o conjunto anidados
    como texto JSON válido (también contado), sin representaciones de
    Python dentro.
    """
    if _es_vacio_centinela(valor):
        _contar(avisos_contador, "vacio_centinela")
        return None
    if isinstance(valor, _NumeroTexto):
        _contar(avisos_contador, valor.motivo)
        return str(valor)
    if isinstance(valor, float) and not math.isfinite(valor):
        _contar(avisos_contador, "no_finito")
        return "Infinity" if valor > 0 else "-Infinity" if valor < 0 else "NaN"
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    if isinstance(valor, (datetime, date, time)):
        return valor.isoformat()
    if isinstance(valor, timedelta):
        # Sin esto caía al JSON con default=str y llegaba «"7:30:00"»
        # entrecomillado (o «"1 day, 6:15:00"»), ilegible como duración.
        signo = "-" if valor < timedelta(0) else ""
        total_us = abs((valor.days * 86_400 + valor.seconds) * 1_000_000 + valor.microseconds)
        horas, resto_us = divmod(total_us, 3_600_000_000)
        minutos, resto_us = divmod(resto_us, 60_000_000)
        segundos, microsegundos = divmod(resto_us, 1_000_000)
        texto = f"{signo}{horas}:{minutos:02d}"
        if segundos or microsegundos:
            texto += f":{segundos:02d}"
            if microsegundos:
                texto += "." + f"{microsegundos:06d}".rstrip("0")
        return texto
    if isinstance(valor, (Decimal, UUID)):
        return str(valor)
    if isinstance(valor, (bytes, bytearray, memoryview)):
        return _binario_texto(bytes(valor), avisos_contador)
    _contar(avisos_contador, "anidado")
    return json.dumps(
        _normalizar_anidado(valor, avisos_contador), ensure_ascii=False, allow_nan=False
    )


def _filas_desde_objetos(
    datos: list[dict], avisos_contador: dict | None = None
) -> tuple[list[str], list[dict]]:
    """Columnas (unión de claves en orden) y filas desde una lista de objetos."""
    if len(datos) > MAX_FILAS:
        raise ValueError(
            "El archivo tiene más de 2.000.000 de filas, el máximo. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada."
        )
    claves = []
    vistas: set[str] = set()
    # Una clave binaria se cuenta una vez por clave distinta, no por
    # fila: el aviso habla de columnas, no de celdas.
    textos_clave: dict[tuple[str, Any], str] = {}

    def texto_de(clave: Any) -> str:
        try:
            marca = (type(clave).__name__, clave)
            hash(marca)
        except TypeError:
            return _texto_clave(clave, avisos_contador)
        if marca not in textos_clave:
            textos_clave[marca] = _texto_clave(clave, avisos_contador)
        return textos_clave[marca]

    for fila in datos:
        for clave in fila:
            texto_clave = texto_de(clave)
            if texto_clave not in vistas:
                vistas.add(texto_clave)
                claves.append(texto_clave)
                if len(claves) > MAX_COLUMNAS:
                    raise ValueError(
                        "El archivo tiene más de 1000 columnas distintas, el "
                        "máximo. Quita las que no necesites y vuelve a "
                        "subirlo. No se ha cargado nada."
                    )
    avisos_renombre: list[str] = []
    columnas = _nombres_unicos(list(claves), avisos_renombre)
    if avisos_renombre and avisos_contador is not None:
        avisos_contador.setdefault("renombres", []).extend(avisos_renombre)
    renombre = dict(zip(claves, columnas, strict=True))
    filas = []
    for fila in datos:
        por_clave: dict[str, Any] = {}
        for clave, valor in fila.items():
            texto_clave = texto_de(clave)
            if texto_clave in por_clave:
                # 1 y «1» en YAML son claves distintas pero la misma
                # columna: quedarse con una perdería la otra en silencio.
                raise ValueError(
                    f"Hay una clave repetida al pasar a columna "
                    f"(«{texto_clave}»): dos claves del archivo se llaman "
                    "igual como columna y una taparía a la otra. "
                    "Renombra una en el archivo y vuelve a subirlo. "
                    "No se ha cargado nada."
                )
            por_clave[texto_clave] = valor
        filas.append(
            {
                renombre[clave]: _valor_celda(por_clave.get(clave), avisos_contador)
                for clave in claves
            }
        )
    return columnas, filas


def _avisos_contador(avisos_contador: dict, avisos: list[str]) -> None:
    """Pasa los contadores de binarios/anidados a avisos en llano."""
    if avisos_contador.get("anidado"):
        cantidad = avisos_contador["anidado"]
        avisos.append(
            f"Hay {cantidad} {'valor' if cantidad == 1 else 'valores'} con objetos "
            "o listas dentro: han llegado como texto JSON en su celda."
        )
    for aviso in avisos_contador.get("renombres") or []:
        if aviso not in avisos:
            avisos.append(aviso)
    if avisos_contador.get("binario"):
        cantidad = avisos_contador["binario"]
        avisos.append(
            "Hay 1 valor binario que no es texto: ha llegado en "
            "hexadecimal (empieza por «0x») para no perderlo."
            if cantidad == 1
            else f"Hay {cantidad} valores binarios que no son texto: han "
            "llegado en hexadecimal (empiezan por «0x») para no perderlos."
        )
    if avisos_contador.get("binario_texto"):
        cantidad = avisos_contador["binario_texto"]
        avisos.append(
            "Hay 1 valor binario que era texto: ha llegado como texto, tal cual se leía."
            if cantidad == 1
            else f"Hay {cantidad} valores binarios que eran texto: han "
            "llegado como texto, tal cual se leían."
        )
    if avisos_contador.get("texto_no_utf8"):
        cantidad = avisos_contador["texto_no_utf8"]
        avisos.append(
            "Hay 1 valor de texto que no era UTF-8 válido: ha llegado en "
            "hexadecimal (empieza por «0x») para no perderlo."
            if cantidad == 1
            else f"Hay {cantidad} valores de texto que no eran UTF-8 "
            "válido: han llegado en hexadecimal (empiezan por «0x») "
            "para no perderlos."
        )
    if avisos_contador.get("conjunto"):
        cantidad = avisos_contador["conjunto"]
        avisos.append(
            "Hay 1 valor que era un conjunto (sin orden ni repetidos, "
            "como el «!!set» de YAML): ha llegado como lista JSON "
            "ordenada en su celda."
            if cantidad == 1
            else f"Hay {cantidad} valores que eran conjuntos (sin orden "
            "ni repetidos, como el «!!set» de YAML): han llegado como "
            "lista JSON ordenada en su celda."
        )
    if avisos_contador.get("no_finito"):
        cantidad = avisos_contador["no_finito"]
        avisos.append(
            f"Hay {cantidad} "
            f"{'valor que es' if cantidad == 1 else 'valores que son'} "
            "infinito o no-número: han llegado como texto, porque no "
            "son cifras con las que se pueda calcular; revísalos en el lienzo."
        )
    if avisos_contador.get("fuera_rango"):
        cantidad = avisos_contador["fuera_rango"]
        avisos.append(
            "Hay 1 número demasiado grande o demasiado pequeño para "
            "guardarlo como número (como «1e400» o «1e-400»): ha "
            "llegado como texto, tal cual venía, para no convertirlo "
            "en infinito ni en cero."
            if cantidad == 1
            else f"Hay {cantidad} números demasiado grandes o demasiado "
            "pequeños para guardarlos como número (como «1e400» o "
            "«1e-400»): han llegado como texto, tal cual venían, para "
            "no convertirlos en infinito ni en cero."
        )
    if avisos_contador.get("precision"):
        cantidad = avisos_contador["precision"]
        avisos.append(
            "Hay 1 número con más precisión de la que cabe en un "
            "número (como «1.123456789012345678»): ha llegado como "
            "texto, tal cual venía, para no redondearlo en silencio."
            if cantidad == 1
            else f"Hay {cantidad} números con más precisión de la que "
            "cabe en un número: han llegado como texto, tal cual "
            "venían, para no redondearlos en silencio."
        )
    if avisos_contador.get("vacio_centinela"):
        cantidad = avisos_contador["vacio_centinela"]
        avisos.append(
            "Hay 1 fecha vacía («NaT» en el archivo): ha llegado vacía."
            if cantidad == 1
            else f"Hay {cantidad} fechas vacías («NaT» en el archivo): han llegado vacías."
        )


def _aviso_filas_vacias_finales(cantidad: int) -> str:
    """Aviso en llano de filas vacías del final no cargadas."""
    if cantidad == 1:
        return (
            "La última fila venía vacía y no se ha cargado: en una hoja "
            "es formato, no un dato. Si esa fila importaba, ponle un "
            "valor en alguna columna y vuelve a subirlo."
        )
    return (
        f"Las últimas {cantidad} filas venían vacías y no se han "
        "cargado: en una hoja son formato, no datos. Si alguna "
        "importaba, ponle un valor en alguna columna y vuelve a subirlo."
    )


def _aviso_columnas_vacias_finales(cantidad: int) -> str:
    """Aviso en llano de columnas vacías del final no cargadas."""
    if cantidad == 1:
        return (
            "La última columna venía vacía y no se ha cargado: en una "
            "hoja es formato, no un dato. Si esa columna importaba, "
            "ponle un nombre o un valor y vuelve a subirlo."
        )
    return (
        f"Las últimas {cantidad} columnas venían vacías y no se han "
        "cargado: en una hoja son formato, no datos. Si alguna "
        "importaba, ponle un nombre o un valor y vuelve a subirlo."
    )


def _es_celda_vacia(valor: Any) -> bool:
    return valor is None or (isinstance(valor, str) and not valor.strip())


def _recortar_columnas_vacias_finales(filas_crudas: list[list]) -> int:
    """Quita las columnas finales sin nombre ni datos; devuelve cuántas.

    Una columna con nombre y datos vacíos es una columna de verdad y
    se queda; una sin cabecera pero con datos también (renombrada).
    Solo caen las que no traen nada en ninguna fila, cabecera
    incluida: antes llegaban como «columna N» inventadas o
    desaparecían sin aviso según el formato.
    """
    ancho = max((len(fila) for fila in filas_crudas), default=0)
    recortadas = 0
    while ancho > 1 and all(
        _es_celda_vacia(fila[ancho - 1]) if ancho - 1 < len(fila) else True for fila in filas_crudas
    ):
        ancho -= 1
        recortadas += 1
    if recortadas:
        for fila in filas_crudas:
            del fila[ancho:]
    return recortadas


def _es_nombre_columna(valor: Any) -> bool:
    """True si la celda parece nombre de columna y no un dato."""
    return (
        isinstance(valor, str)
        and bool(valor.strip())
        and clasificar_valor(valor.strip()) == "texto"
    )


def _es_dato(valor: Any) -> bool:
    """True si la celda clasifica como dato y no como nombre.

    El teléfono («612345678») clasifica texto a propósito —no es una
    cantidad—, pero como primera fila es dato, no nombre de columna.
    """
    if _es_celda_vacia(valor):
        return False
    if isinstance(valor, str):
        texto = valor.strip()
        if re.fullmatch(r"\+?\d[\d .()-]{7,}\d", texto):
            return True
        return clasificar_valor(texto) != "texto"
    return clasificar_valor(valor) != "texto"


def _detectar_cabecera(
    filas_crudas: list[list],
) -> tuple[int, str | None, bool]:
    """Índice de cabecera, aviso y si el archivo viene sin cabecera.

    Sin cabecera (programa viejo que exporta fecha/teléfono/importe
    sin nombres): la fila 1 entera clasifica como dato y la fila 2
    también en mayoría. Entonces todas las filas son datos con
    nombres genéricos «columna 1..N», avisando en llano: perder la
    primera fila como cabecera en silencio es el fallo a evitar. Una
    sola columna no se detecta: es ambigua de verdad.

    Título en la primera fila (caso proveedor: «Listado de clientes…»
    combinado sobre cliente/telefono/ciudad/deuda): la fila 1 trae un
    único valor no vacío —repetido si venía combinado— y la fila 2
    trae nombres de columna de texto, distintos, cubriendo al menos
    la mitad del ancho. Entonces la cabecera es la segunda fila y el
    título no entra como dato, avisando en llano. Sin patrón claro,
    la cabecera es la primera fila como siempre.
    """
    if len(filas_crudas) < 2:
        return 0, None, False
    ancho = max(len(fila) for fila in filas_crudas)
    if ancho < 2:
        return 0, None, False
    primera = list(filas_crudas[0]) + [None] * (ancho - len(filas_crudas[0]))
    segunda = list(filas_crudas[1]) + [None] * (ancho - len(filas_crudas[1]))
    datos_primera = [valor for valor in primera if not _es_celda_vacia(valor)]
    datos_segunda = [valor for valor in segunda if not _es_celda_vacia(valor)]
    if (
        len(datos_primera) >= 2
        and all(_es_dato(valor) for valor in datos_primera)
        and datos_segunda
        and sum(1 for valor in datos_segunda if _es_dato(valor)) * 2
        >= len(datos_segunda)
    ):
        genericos = ", ".join(f"«columna {n}»" for n in range(1, ancho + 1))
        return 0, (
            "El archivo no parecía traer cabecera: la primera fila ya "
            "son datos, así que se han cargado todas las filas como "
            f"datos con nombres genéricos ({genericos}). Renombra las "
            "columnas cuando sepas qué es cada una."
        ), True
    if len(filas_crudas) < 3:
        return 0, None, False
    titulos = {
        str(valor).strip() for valor in primera if not _es_celda_vacia(valor)
    }
    no_vacias = sum(1 for valor in primera if not _es_celda_vacia(valor))
    # Título: una sola celda, o el combinado repetido en todas. Una
    # cabecera repetida con huecos («dato,dato,,dato») no es título,
    # y un título es una frase, no un nombre de columna repetido.
    if len(titulos) != 1 or no_vacias not in (1, ancho):
        return 0, None, False
    if " " not in next(iter(titulos)):
        return 0, None, False
    nombres = [valor for valor in segunda if _es_nombre_columna(valor)]
    if len(nombres) < 2 or len(nombres) * 2 < ancho:
        return 0, None, False
    if len({str(nombre).strip() for nombre in nombres}) != len(nombres):
        return 0, None, False
    titulo = next(iter(titulos))
    lista = ", ".join(f"«{str(nombre).strip()}»" for nombre in nombres)
    return 1, (
        f"La primera fila parecía un título («{titulo}») y las "
        f"cabeceras están en la segunda fila: se ha usado la segunda "
        f"fila como cabecera ({lista}) y el título no se ha cargado "
        "como dato."
    ), False


def _tabla_desde_filas_crudas(
    nombre: str, filas_crudas: list[list], que: str
) -> tuple[list[str], list[dict], list[str]]:
    """Tabla desde filas crudas con cabecera en la primera fila.

    Las filas vacías del final son formato, no datos, y se avisa de
    cuántas no se cargan; una vacía entre datos se conserva. Si una
    fila trae más celdas que la cabecera, la cabecera se amplía con
    «columna N» para no perder ninguna celda.
    """
    vacias_finales = 0
    while filas_crudas and all(valor is None or valor == "" for valor in filas_crudas[-1]):
        filas_crudas.pop()
        vacias_finales += 1
    if not filas_crudas:
        raise _error_lectura(nombre, f"{que} está vacío, no tiene ni cabecera.")
    columnas_vacias = _recortar_columnas_vacias_finales(filas_crudas)
    ancho = max(len(fila) for fila in filas_crudas)
    indice_cabecera, aviso_cabecera, sin_cabecera = _detectar_cabecera(
        filas_crudas
    )
    fila_cabecera = filas_crudas[indice_cabecera]
    cabecera = (
        [None] * ancho
        if sin_cabecera
        else list(fila_cabecera) + [None] * (ancho - len(fila_cabecera))
    )
    avisos_renombre: list[str] = []
    columnas = _nombres_unicos(
        cabecera, None if sin_cabecera else avisos_renombre
    )
    desde = 0 if sin_cabecera else indice_cabecera + 1
    filas = [
        {
            columna: campos[indice] if indice < len(campos) else None
            for indice, columna in enumerate(columnas)
        }
        for campos in filas_crudas[desde:]
    ]
    # También si la única fila de datos venía vacía: sin aviso, la
    # tabla llegaba sin filas y nadie sabía que había una fila.
    avisos = [_aviso_filas_vacias_finales(vacias_finales)] if vacias_finales else []
    if columnas_vacias:
        avisos.append(_aviso_columnas_vacias_finales(columnas_vacias))
    if aviso_cabecera:
        avisos.insert(0, aviso_cabecera)
    return columnas, filas, avisos_renombre + avisos


def _comprobar_topes(nombre: str, columnas: list[str], filas: list[dict]) -> None:
    """Topes de filas/columnas con error llano, no cuelgue."""
    if len(columnas) > MAX_COLUMNAS:
        raise _error_lectura(
            nombre,
            f"tiene {len(columnas)} columnas y el máximo es 1000. "
            "Quita las que no necesites y vuelve a subirlo. No se ha cargado nada.",
        )
    if len(filas) > MAX_FILAS:
        raise _error_lectura(
            nombre,
            "tiene más de 2.000.000 de filas, el máximo. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada.",
        )


def _comprobar_paquete_zip(
    nombre: str, paquete: zipfile.ZipFile, max_entradas: int = 10_000
) -> list[zipfile.ZipInfo]:
    """Topes de un contenedor zip (ZIP, ODS, XLSX/XLSM) antes de leerlo.

    Comprueba número de entradas, tamaño descomprimido total y ratio de
    descompresión por entrada (bomba) usando los metadatos, sin
    descomprimir nada todavía.
    """
    entradas = paquete.infolist()
    if len(entradas) > max_entradas:
        raise _error_lectura(
            nombre,
            f"trae {len(entradas)} archivos dentro y el máximo es "
            f"{max_entradas}. No se ha cargado nada.",
        )
    total = 0
    for entrada in entradas:
        total += entrada.file_size
        if (
            entrada.file_size > _BYTES_BOMBA
            and entrada.compress_size > 0
            and entrada.file_size > _RATIO_BOMBA * entrada.compress_size
        ):
            raise _error_lectura(
                nombre,
                "parece una bomba de descompresión (un archivo de dentro "
                "crece más de 100 veces al abrirlo) y se ha rechazado por "
                "seguridad. No se ha cargado nada.",
            )
    if total > MAX_BYTES_DESCOMPRIMIDOS:
        raise _error_lectura(
            nombre,
            "al descomprimirlo pasa de 200 MB, el máximo. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada.",
        )
    return entradas


def _leer_entrada_zip(nombre: str, paquete: zipfile.ZipFile, entrada: zipfile.ZipInfo) -> bytes:
    """Lee una entrada zip en memoria con tope, nunca a disco."""
    try:
        with paquete.open(entrada) as flujo:
            datos = flujo.read(MAX_BYTES_DESCOMPRIMIDOS + 1)
    except RuntimeError:
        raise _error_lectura(
            nombre,
            "lleva archivos protegidos con contraseña y no se pueden leer. "
            "Quita la contraseña y vuelve a subirlo. No se ha cargado nada.",
        ) from None
    except Exception:
        raise _error_lectura(
            nombre, "está dañado por dentro y no se ha podido abrir. No se ha cargado nada."
        ) from None
    if len(datos) > MAX_BYTES_DESCOMPRIMIDOS:
        raise _error_lectura(
            nombre,
            "al descomprimirlo pasa de 200 MB, el máximo. No se ha cargado nada.",
        )
    return datos


def _nombres_unicos(cabeceras: list[Any], avisos: list[str] | None = None) -> list[str]:
    """Normaliza solo los nombres de columna, sin tocar los datos.

    Un nombre vacío pasa a «columna N» (su posición, desde 1) y un nombre
    repetido pasa a «nombre (2)», «nombre (3)»… para no perder ninguna
    columna. El resto de nombres se conserva tal cual. Cada renombre se
    avisa en llano si quien llama pasa ``avisos``: cambiar el nombre de
    una columna sin decirlo es perder información en silencio.

    Args:
        cabeceras: valores de la fila de cabecera, tal cual llegaron.
        avisos: lista donde anotar los renombres, si se quiere aviso.

    Returns:
        Lista de nombres únicos, en el mismo orden.
    """
    nombres: list[str] = []
    usados: set[str] = set()
    renombres: list[str] = []
    for posicion, cabecera in enumerate(cabeceras, start=1):
        # Sin representación de Python: una cabecera binaria llega
        # como su texto, no como «b'…'».
        nombre = "" if cabecera is None or _es_vacio_centinela(cabecera) else _texto_clave(cabecera)
        original = nombre
        if not nombre.strip():
            nombre = f"columna {posicion}"
        if nombre in usados:
            sufijo = 2
            while f"{nombre} ({sufijo})" in usados:
                sufijo += 1
            nombre = f"{nombre} ({sufijo})"
        if nombre != original:
            renombres.append(
                f"la columna {posicion} sin nombre ahora es «{nombre}»"
                if not original.strip()
                else f"«{original}» repetida ahora es «{nombre}»"
            )
        usados.add(nombre)
        nombres.append(nombre)
    if renombres and avisos is not None:
        avisos.append(
            "Hay nombres de columna repetidos o vacíos y se han "
            "renombrado para no perder ninguna columna: " + "; ".join(renombres) + "."
        )
    return nombres


def _numero_limpio(valor: int | float) -> int | float:
    """Quita el ruido binario de un float al presentarlo.

    Sumar importes en binario deja colas como 89719.660000000000406 en
    la descarga. La presentación redondea a 10 decimales —la misma
    regla que informes y estadística—, conservando el tipo float
    (20.0 sigue saliendo 20.0). El valor guardado no se toca; una
    precisión legítima de más de 10 decimales se presenta redondeada
    a 10.
    """
    if isinstance(valor, float) and math.isfinite(valor):
        redondeado = round(valor, 10)
        # Un valor diminuto legítimo no se convierte en cero ni pierde
        # sus cifras significativas por la presentación.
        if redondeado == 0 or abs(redondeado - valor) > abs(valor) * 1e-12:
            return valor
        return redondeado
    return valor


def _nombre_local(etiqueta: str) -> str:
    """Nombre de etiqueta XML sin su espacio de nombres."""
    return etiqueta.rsplit("}", 1)[-1] if isinstance(etiqueta, str) else ""


def _clave_libre(datos: dict, base: str) -> str:
    """Primera clave libre para ``base``: ella, «base (2)», «base (3)»…

    Sin esto, un hijo «texto» y el texto mixto del padre (o dos
    atributos de namespaces distintos con el mismo nombre local) se
    sobrescribían y uno de los valores se perdía en silencio.
    """
    if base not in datos:
        return base
    numero = 2
    while f"{base} ({numero})" in datos:
        numero += 1
    return f"{base} ({numero})"


def _clave_atributo(datos: dict, base: str, reservadas: frozenset = frozenset()) -> str:
    """Clave libre para un atributo XML sin tapar hijos ni otros atributos.

    El nombre tal cual si está libre; si choca con un hijo o con otro
    atributo del mismo nombre local (namespaces distintos), «nombre
    (atributo)», «nombre (atributo 2)»… hasta encontrar hueco.
    """
    if base not in datos and base not in reservadas:
        return base
    candidata = f"{base} (atributo)"
    numero = 2
    while candidata in datos or candidata in reservadas:
        candidata = f"{base} (atributo {numero})"
        numero += 1
    return candidata


def _poner_lista(datos: dict, clave: str, valor: Any) -> None:
    """Guarda ``valor`` en ``clave`` acumulando en lista si ya había algo."""
    if clave not in datos:
        datos[clave] = list(valor) if isinstance(valor, list) else valor
        return
    anterior = datos[clave]
    acumulado = list(anterior) if isinstance(anterior, list) else [anterior]
    acumulado.extend(valor if isinstance(valor, list) else [valor])
    datos[clave] = acumulado


def _raiz_xml(nombre: str, contenido: bytes, mensaje_invalido: str) -> Any:
    """Parsea XML con defusedxml y errores en llano, codificación incluida.

    Una declaración ``encoding="inventado"`` hacía explotar un
    ``LookupError`` sin traducir (un 500); ahora es el mismo error
    llano de lectura que un XML mal formado.
    """
    from defusedxml.common import DefusedXmlException
    from defusedxml.ElementTree import fromstring as _desde_texto

    try:
        return _desde_texto(contenido)
    except DefusedXmlException:
        raise _error_lectura(
            nombre,
            "lleva definiciones de entidades que no se aceptan por "
            "seguridad (podrían leer archivos del equipo o expandirse sin "
            "fin). Quítalas y vuelve a subirlo. No se ha cargado nada.",
        ) from None
    except LookupError:
        raise _error_lectura(
            nombre,
            "declara una codificación de texto que no se reconoce en la "
            "cabecera XML (el atributo encoding). Corrígela —lo habitual "
            "es UTF-8— o pide que regeneren el archivo. No se ha cargado nada.",
        ) from None
    except ET.ParseError:
        raise _error_lectura(nombre, mensaje_invalido) from None


def _texto_xml(elemento: ET.Element) -> str:
    """Texto de un elemento XML hoja, tal cual salvo sangría de formato.

    Si el texto lleva saltos de línea es sangría del archivo bonito y se
    recorta; sin saltos se conserva tal cual, espacios incluidos.
    """
    texto = elemento.text or ""
    return texto.strip() if "\n" in texto or "\r" in texto else texto


def _claves_hijos_xml(elemento: ET.Element) -> dict[str, str]:
    """Clave por etiqueta completa: mismo nombre local en namespaces
    distintos son datos distintos y no se funden en una lista. El
    primero conserva el nombre local; los demás llevan su namespace."""
    claves: dict[str, str] = {}
    usadas: set[str] = set()
    for hijo in elemento:
        etiqueta = hijo.tag if isinstance(hijo.tag, str) else ""
        if etiqueta in claves:
            continue
        local = _nombre_local(etiqueta)
        if local not in usadas:
            claves[etiqueta] = local
            usadas.add(local)
            continue
        namespace = etiqueta[1:].split("}", 1)[0] if etiqueta.startswith("{") else ""
        base = f"{local} ({namespace or 'sin espacio de nombres'})"
        clave = _clave_libre(dict.fromkeys(usadas), base)
        claves[etiqueta] = clave
        usadas.add(clave)
    return claves


def _dict_xml(elemento: ET.Element, contador: dict) -> Any:
    """Elemento XML anidado como dict/texto para conservarlo en una celda."""
    hijos = list(elemento)
    if not hijos and not elemento.attrib:
        return _texto_xml(elemento)
    datos: dict[str, Any] = {}
    # Los nombres de los hijos están reservados: un atributo que se
    # llama igual que un hijo (o que otro atributo de otro namespace)
    # sale con nombre propio en vez de tapar o fundirse con él.
    claves_hijos = _claves_hijos_xml(elemento)
    reservadas = frozenset(claves_hijos.values())
    for clave, valor in elemento.attrib.items():
        datos[_clave_atributo(datos, _nombre_local(clave), reservadas)] = valor
    colas: list[str] = []
    for hijo in hijos:
        clave = claves_hijos[hijo.tag]
        valor = _dict_xml(hijo, contador)
        if clave in datos:
            anterior = datos[clave]
            datos[clave] = anterior + [valor] if isinstance(anterior, list) else [anterior, valor]
        else:
            datos[clave] = valor
        # Contenido mixto: lo que sigue a un hijo («<a>1</a>cola») es
        # dato y se perdía en silencio; va con el texto del elemento.
        if hijo.tail and hijo.tail.strip():
            colas.append(hijo.tail.strip())
    texto = _texto_xml(elemento)
    if colas:
        texto = " ".join([texto.strip(), *colas]).strip()
    if texto.strip():
        # Un hijo <texto> o un atributo texto=… ya ocupan «texto»: el
        # texto mixto va a la siguiente clave libre, no lo sobrescribe.
        datos[_clave_libre(datos, "texto")] = texto
    return datos
