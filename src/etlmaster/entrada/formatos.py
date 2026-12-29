"""Formatos: leer un archivo de datos, sea del formato que sea."""


import csv
import gzip
import io
from pathlib import Path
from typing import Any

from .formatos_columnares import _leer_avro, _leer_pyarrow
from .formatos_comun import (
    _FORMATOS_ADMITIDOS,
    EXTENSIONES_DATOS,
    LIMITE_FILAS_LLEGADA,
    MAX_BYTES_DESCOMPRIMIDOS,
    EleccionInvalidaError,
    EleccionNecesariaError,
    _comprobar_topes,
    _decodificar_texto_heredado,
    _error_lectura,
    _error_limite_filas,
    validar_opciones_lectura,
)
from .formatos_delimitado import (
    ClaveJsonDuplicadaError,
    _delimitador_claro,
    _leer_delimitado,
    _leer_json,
    _leer_jsonl,
    cargar_json_sin_duplicadas,
)
from .formatos_hojas import _leer_xlsx, _leer_xml
from .formatos_html import _eleccion_ancho_fijo, _leer_ancho_fijo, _leer_html
from .formatos_ods_yaml import _leer_ods, _leer_xls, _leer_yaml
from .formatos_paquetes import (
    _descomprimir_gz,
    _leer_bc3,
    _leer_gz,
    _leer_sqlite,
    _leer_zip,
    bytes_para_cuota,
)
from .formatos_sectores import _leer_eiac, _leer_sepa
from .formatos_volcado_sql import _leer_volcado_sql

__all__ = [
    "EXTENSIONES_DATOS",
    "LIMITE_FILAS_LLEGADA",
    "ClaveJsonDuplicadaError",
    "EleccionInvalidaError",
    "EleccionNecesariaError",
    "bytes_para_cuota",
    "cargar_json_sin_duplicadas",
    "leer_archivo",
    "leer_archivo_con_avisos",
    "validar_opciones_lectura",
]


def leer_archivo(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict]]:
    """Lee un archivo de datos en bruto, sin limpiar nada.

    Args:
        nombre: nombre del archivo; su extensión decide el formato.
        contenido: bytes del archivo tal cual se subió.
        opciones: elección previa si el archivo trae varias tablas
            posibles (``archivo_zip``, ``tabla_sqlite``,
            ``tabla_volcado``, ``clave_json``, ``separador_csv`` o
            ``columnas_ancho_fijo``).

    Returns:
        Par (columnas, filas): nombres de columna únicos y filas como
        dicts con todas las columnas y los valores tal cual llegaron.

    Raises:
        ValueError: con texto llano si la extensión no se admite o el
            archivo está corrupto (error de fuente).
        EleccionNecesariaError: si hay que elegir tabla/archivo/columnas.
    """
    columnas, filas, _avisos = leer_archivo_con_avisos(nombre, contenido, opciones)
    return columnas, filas


def _leer_archivo_con_avisos_sin_red(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Como ``leer_archivo`` y además avisos de lo que no se ha cargado.

    Formatos de entrada: CSV, TSV, texto delimitado (.txt; sin separador
    claro pide definir ancho fijo), ancho fijo (.dat), JSON, JSONL/
    NDJSON, XML, Excel (.xlsx/.xlsm/.xls), ODS, YAML, HTML con tablas,
    Avro, BC3, EIAC, SEPA (pain.001/pain.008/camt.053), SQLite,
    volcado de MySQL (.sql), ZIP con datos, Parquet/Feather/ORC con
    el extra «parquet» y texto comprimido en .gz. Llegada en bruto.

    Args:
        nombre: nombre del archivo; su extensión decide el formato.
        contenido: bytes del archivo tal cual se subió.
        opciones: dict opcional con la elección ya hecha:
            ``{"archivo_zip": "ruta/dentro.zip"}``,
            ``{"tabla_sqlite": "ventas"}``, ``{"tabla_volcado": "ventas"}``,
            ``{"clave_json": "datos"}``,
            ``{"separador_csv": "punto y coma (;)"}`` o
            ``{"columnas_ancho_fijo": [{"nombre", "desde", "hasta"}]}``
            con posiciones desde 1 e inclusivas.

    Returns:
        Tupla (columnas, filas, avisos en lenguaje llano): por ejemplo,
        hojas extra que no se han leído o macros no ejecutadas.

    Raises:
        ValueError: con texto llano si la extensión no se admite o el
            archivo está corrupto (error de fuente).
        EleccionNecesariaError: si hay que elegir tabla/archivo/columnas;
            lleva el contrato ``eleccion`` para la interfaz.
    """
    if opciones is not None and not isinstance(opciones, dict):
        raise _error_lectura(
            nombre,
            "las opciones de lectura no tienen la forma esperada. "
            "Vuelve a intentarlo. No se ha cargado nada.",
        )
    # Todas las elecciones presentes se validan contra el dominio
    # del lector antes de leer, también las que no tocan a este
    # formato: una opción inválida en carga manual es error llano
    # en el acto, y en la pasada una elección guardada que no vale
    # no se descarta en silencio para adivinar otra cosa.
    try:
        opciones = validar_opciones_lectura(opciones) or None
    except EleccionInvalidaError as error:
        raise EleccionInvalidaError(
            f"No se ha podido leer el archivo «{nombre}»: {error} "
            "Elige de nuevo y vuelve a subirlo. No se ha cargado nada."
        ) from None
    extension = Path(nombre).suffix.lower()
    if extension == ".csv":
        columnas, filas, avisos = _leer_delimitado(nombre, contenido, opciones=opciones)
    elif extension == ".tsv":
        columnas, filas, avisos = _leer_delimitado(nombre, contenido, "\t", "TSV")
    elif extension == ".txt":
        if (opciones or {}).get("columnas_ancho_fijo"):
            columnas, filas, avisos = _leer_ancho_fijo(nombre, contenido, opciones)
        else:
            texto, _aviso = _decodificar_texto_heredado(nombre, contenido, "texto")
            if _delimitador_claro(texto) is None and not (opciones or {}).get("separador_csv"):
                raise _eleccion_ancho_fijo(nombre, texto)
            # Sin separador fijo: si dos candidatos empatan se pide
            # elegir, igual que en CSV.
            columnas, filas, avisos = _leer_delimitado(
                nombre, contenido, que="texto", opciones=opciones
            )
    elif extension == ".dat":
        columnas, filas, avisos = _leer_ancho_fijo(nombre, contenido, opciones)
    elif extension == ".json":
        columnas, filas, avisos = _leer_json(nombre, contenido, opciones)
    elif extension in (".jsonl", ".ndjson"):
        columnas, filas, avisos = _leer_jsonl(nombre, contenido)
    elif extension == ".xml":
        columnas, filas, avisos = _leer_xml(nombre, contenido)
    elif extension == ".xlsx":
        columnas, filas, avisos = _leer_xlsx(nombre, contenido, opciones=opciones)
    elif extension == ".xlsm":
        columnas, filas, avisos = _leer_xlsx(nombre, contenido, con_macros=True, opciones=opciones)
    elif extension == ".xls":
        columnas, filas, avisos = _leer_xls(nombre, contenido, opciones)
    elif extension == ".ods":
        columnas, filas, avisos = _leer_ods(nombre, contenido, opciones)
    elif extension in (".yaml", ".yml"):
        columnas, filas, avisos = _leer_yaml(nombre, contenido, opciones)
    elif extension in (".html", ".htm"):
        columnas, filas, avisos = _leer_html(nombre, contenido)
    elif extension == ".gz":
        columnas, filas, avisos = _leer_gz(nombre, contenido, opciones)
    elif extension == ".zip":
        columnas, filas, avisos = _leer_zip(nombre, contenido, opciones)
    elif extension in (".sqlite", ".db", ".sqlite3"):
        columnas, filas, avisos = _leer_sqlite(nombre, contenido, opciones)
    elif extension == ".sql":
        columnas, filas, avisos = _leer_volcado_sql(nombre, contenido, opciones)
    elif extension == ".avro":
        columnas, filas, avisos = _leer_avro(nombre, contenido)
    elif extension == ".bc3":
        columnas, filas, avisos = _leer_bc3(nombre, contenido)
    elif extension == ".eiac":
        columnas, filas, avisos = _leer_eiac(nombre, contenido)
    elif extension == ".sepa":
        columnas, filas, avisos = _leer_sepa(nombre, contenido)
    elif extension == ".parquet":
        columnas, filas, avisos = _leer_pyarrow(nombre, contenido, "parquet")
    elif extension in (".feather", ".arrow"):
        columnas, filas, avisos = _leer_pyarrow(nombre, contenido, "feather")
    elif extension == ".orc":
        columnas, filas, avisos = _leer_pyarrow(nombre, contenido, "orc")
    else:
        raise _error_lectura(
            nombre,
            f"solo se admiten archivos {_FORMATOS_ADMITIDOS}. "
            "Sube uno de esos formatos. No se ha cargado nada.",
        )
    if not columnas:
        raise _error_lectura(nombre, "no trae ninguna columna que cargar. No se ha cargado nada.")
    _comprobar_topes(nombre, columnas, filas)
    return columnas, filas, avisos


# Formatos que se cuentan por líneas antes de leerlos, con el margen
# de líneas que no son datos: en delimitado, directiva «sep=» de
# Excel, título y cabecera (3 como mucho); en JSONL cada línea con
# un objeto es una fila, sin margen.
_MARGEN_LINEAS_CONTEO = {
    ".csv": 3,
    ".tsv": 3,
    ".txt": 3,
    ".jsonl": 0,
    ".ndjson": 0,
}


def _contar_lineas_datos(
    trozos: Any, umbral: int, *, jsonl: bool, tope_bytes: int | None
) -> tuple[bool, bool]:
    """Cuenta líneas de datos en streaming y para al pasar el umbral.

    Sin parsear nada: en delimitado cuenta líneas no en blanco (una
    línea de espacios sí es fila, como en el lector); en JSONL, líneas
    cuyo primer carácter no blanco es «{» (toda fila válida empieza
    así y un JSON no lleva saltos literales dentro de una cadena).
    Devuelve (pasa_el_umbral, hay_comillas): con comillas puede haber
    saltos dentro de un campo y el conteo de líneas no basta para
    rechazar. Un byte nulo (UTF-16 con marca) o pasar el tope de
    bytes descomprimidos aborta el conteo sin rechazar: decide la
    lectura normal, con su error llano si toca.
    """
    cuenta = 0
    comillas = False
    total = 0
    con_contenido = False
    primero: int | None = None
    for trozo in trozos:
        total += len(trozo)
        if tope_bytes is not None and total > tope_bytes:
            return False, comillas
        if b"\x00" in trozo:
            return False, comillas
        if b'"' in trozo:
            comillas = True
        for indice, parte in enumerate(trozo.split(b"\n")):
            if indice:
                if jsonl:
                    cuenta += primero == 0x7B  # «{»
                elif con_contenido:
                    cuenta += 1
                if cuenta > umbral:
                    return True, comillas
                con_contenido = False
                primero = None
            if not parte:
                continue
            if jsonl:
                if primero is None:
                    limpio = parte.lstrip(b" \t\r")
                    if limpio:
                        primero = limpio[0]
            elif parte.strip(b"\r"):
                con_contenido = True
    if jsonl:
        cuenta += primero == 0x7B
    elif con_contenido:
        cuenta += 1
    return cuenta > umbral, comillas


def _registros_pasan_umbral(nombre: str, datos: bytes, umbral: int) -> bool:
    """Verifica registros de verdad cuando hay comillas en el texto.

    Un campo entrecomillado puede llevar saltos de línea dentro: las
    líneas contadas serían más que las filas. El lector csv cuenta
    registros respetando comillas y para al pasar el umbral; si algo
    no le encaja (campo enorme, texto ilegible) no rechaza y decide
    la lectura normal. Nunca se rechaza un archivo dentro del límite.
    """
    try:
        texto, _aviso = _decodificar_texto_heredado(nombre, datos, "CSV")
    except ValueError:
        return False
    cuenta = 0
    try:
        for fila in csv.reader(io.StringIO(texto)):
            if not fila:
                continue
            cuenta += 1
            if cuenta > umbral:
                return True
    except csv.Error:
        return False
    return False


def _rechazar_si_pasa_limite_lineas(nombre: str, contenido: bytes) -> None:
    """Rechaza en cuanto se supera el límite, sin leer el archivo entero.

    Solo formatos por líneas (delimitado y JSONL), también dentro de
    un .gz: ahí el conteo corre sobre el flujo descomprimido y para
    en cuanto se pasa, sin descomprimir el resto. El resto de
    formatos se comprueba tras leer, como hasta ahora.
    """
    extension = Path(nombre).suffix.lower()
    nombre_aviso = nombre
    datos = contenido
    if extension == ".gz":
        interior = Path(nombre[:-3]).name
        extension = Path(interior).suffix.lower()
        if extension not in _MARGEN_LINEAS_CONTEO:
            return
        nombre_aviso = interior
        try:
            flujo = gzip.GzipFile(fileobj=io.BytesIO(contenido))
            with flujo:
                pasa, comillas = _contar_lineas_datos(
                    iter(lambda: flujo.read(1024 * 1024), b""),
                    LIMITE_FILAS_LLEGADA + _MARGEN_LINEAS_CONTEO[extension],
                    jsonl=extension in (".jsonl", ".ndjson"),
                    tope_bytes=MAX_BYTES_DESCOMPRIMIDOS,
                )
        except Exception:
            # .gz dañado o truncado: el error llano lo da la lectura.
            return
        if not pasa:
            return
        if comillas and extension not in (".jsonl", ".ndjson"):
            datos = _descomprimir_gz(nombre, contenido)
            if not _registros_pasan_umbral(
                nombre_aviso, datos,
                LIMITE_FILAS_LLEGADA + _MARGEN_LINEAS_CONTEO[extension],
            ):
                return
        raise _error_limite_filas(nombre_aviso)
    if extension not in _MARGEN_LINEAS_CONTEO:
        return
    umbral = LIMITE_FILAS_LLEGADA + _MARGEN_LINEAS_CONTEO[extension]
    pasa, comillas = _contar_lineas_datos(
        (contenido[i:i + 1024 * 1024]
         for i in range(0, len(contenido), 1024 * 1024)),
        umbral,
        jsonl=extension in (".jsonl", ".ndjson"),
        tope_bytes=None,
    )
    if not pasa:
        return
    if (
        comillas
        and extension not in (".jsonl", ".ndjson")
        and not _registros_pasan_umbral(nombre, contenido, umbral)
    ):
        return
    raise _error_limite_filas(nombre)


def leer_archivo_con_avisos(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un archivo con red ante entradas hostiles que agotan la pila.

    Un JSON/XML/YAML anidado miles de niveles (o una expansión que
    agota la memoria) debe salir como error llano, nunca como 500.
    """
    try:
        _rechazar_si_pasa_limite_lineas(nombre, contenido)
        columnas, filas, avisos = _leer_archivo_con_avisos_sin_red(
            nombre, contenido, opciones)
        if len(filas) > LIMITE_FILAS_LLEGADA:
            raise _error_limite_filas(nombre)
        return columnas, filas, avisos
    except RecursionError:
        raise _error_lectura(
            nombre,
            "trae datos anidados demasiados niveles y no se puede leer "
            "con seguridad. Aplánalo o divídelo y vuelve a subirlo. "
            "No se ha cargado nada.",
        ) from None
    except MemoryError:
        raise _error_lectura(
            nombre,
            "es demasiado grande al desplegarlo y no cabe en memoria. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada.",
        ) from None


