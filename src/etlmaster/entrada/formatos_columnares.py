"""Formatos: Avro, Parquet, Feather y ORC."""


import io
import json
from typing import Any

from .formatos_comun import (
    MAX_COLUMNAS,
    MAX_FILAS,
    _avisos_contador,
    _error_lectura,
    _filas_desde_objetos,
    _nombres_unicos,
    _texto_clave,
    _valor_celda,
)


def _leer_avro(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee un Avro en bruto con fastavro: esquema incrustado, filas tal cual.

    Registros anidados y listas llegan como texto JSON en su celda
    (avisado), binario como texto UTF-8 o hexadecimal «0x…» (avisado
    en los dos casos), fechas y decimales como texto ISO/sin perder
    precisión. Si el archivo lo escribió ETLMaster, los nombres de
    columna originales se restauran desde la documentación del campo
    (Avro no admite espacios ni acentos en nombres de campo). Las
    columnas se construyen por posición del campo, no por nombre en un
    diccionario: si el nombre original de un campo coincide con el de
    otro («a» restaurado a «b» junto a un campo «b»), renombrar con
    «(2)» y avisar, como en el resto de formatos, en vez de que una
    columna tape a la otra y se pierda.
    """
    import fastavro

    avisos: list[str] = []
    contador: dict = {}
    try:
        lector = fastavro.reader(io.BytesIO(contenido))
        esquema = lector.writer_schema or {}
        campos = esquema.get("fields", []) if isinstance(esquema, dict) else []
        nombres_campos: list[str] = []
        nombres_columnas: list[str] = []
        documentos_invalidos = 0
        for campo in campos:
            if not isinstance(campo, dict) or not isinstance(campo.get("name"), str):
                continue
            nombre_campo = campo["name"]
            nombres_campos.append(nombre_campo)
            original = nombre_campo
            doc = campo.get("doc", "")
            if isinstance(doc, str) and doc.startswith("etlmaster:nombre-original:"):
                try:
                    restaurado = json.loads(doc.split(":", 2)[2])
                except ValueError:
                    restaurado = None
                if isinstance(restaurado, str):
                    original = restaurado
                else:
                    # Doc ajeno o dañado (no es un texto): se usa el
                    # nombre del campo y se avisa, no se inventa.
                    documentos_invalidos += 1
            nombres_columnas.append(original)
        if documentos_invalidos:
            avisos.append(
                "La documentación de nombre original de "
                f"{documentos_invalidos} "
                f"{'campo' if documentos_invalidos == 1 else 'campos'} "
                "no era un texto válido: se ha usado el nombre del "
                "campo tal cual viene en el Avro."
            )
        columnas = _nombres_unicos(nombres_columnas, avisos)
        filas: list[dict] = []
        for registro in lector:
            if not isinstance(registro, dict):
                raise _error_lectura(nombre, "el Avro no trae registros que cargar como filas.")
            if nombres_campos:
                filas.append(
                    {
                        columna: _valor_celda(registro.get(campo), contador)
                        for columna, campo in zip(columnas, nombres_campos, strict=True)
                    }
                )
            else:
                filas.append(
                    {
                        _texto_clave(clave, contador): _valor_celda(valor, contador)
                        for clave, valor in registro.items()
                    }
                )
            if len(filas) > MAX_FILAS:
                raise _error_lectura(
                    nombre,
                    "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada.",
                )
    except ValueError as fallo:
        if str(fallo).startswith("No se ha podido leer"):
            raise
        raise _error_lectura(
            nombre, "no es un Avro válido o está dañado. No se ha cargado nada."
        ) from None
    except Exception:
        raise _error_lectura(
            nombre, "no es un Avro válido o está dañado. No se ha cargado nada."
        ) from None
    if not nombres_campos:
        # Esquema sin campos (no es un registro): columnas desde las
        # filas, si las hay, con el mismo criterio que el resto.
        if not filas:
            raise _error_lectura(nombre, "el Avro viene sin filas ni columnas.")
        columnas, filas = _filas_desde_objetos(filas, contador)
    elif not columnas:
        raise _error_lectura(nombre, "el Avro viene sin filas ni columnas.")
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


def _error_sin_pyarrow(
    nombre: str, *, exportando: bool = False, formato: str = ""
) -> ValueError:
    """Error llano exacto cuando falta el extra opcional «parquet».

    Al leer habla de lectura y de que no se ha cargado nada; al
    exportar habla de exportación y de que no se ha descargado nada
    (exportando no se lee ni se carga).
    """
    if exportando:
        return ValueError(
            f"No se ha podido exportar en {formato}: Parquet, Feather "
            "y ORC necesitan el extra opcional «parquet», que no está "
            "instalado. Instálalo desde Ajustes y ayuda con «Instalar "
            "el extra Parquet» (gratis, sin permisos de administrador) "
            "y vuelve a descargar la salida. No se ha descargado nada."
        )
    return _error_lectura(
        nombre,
        "Parquet, Feather y ORC necesitan el extra opcional «parquet», que "
        "no está instalado. Instálalo desde Ajustes y ayuda con "
        "«Instalar el extra Parquet» (gratis, sin permisos de "
        "administrador) y vuelve a intentarlo. No se ha cargado nada.",
    )


def _pyarrow(
    nombre: str, *, exportando: bool = False, formato: str = ""
) -> Any:
    """Importa pyarrow (extra opcional) o error llano de activación.

    Un pyarrow parcial o roto (sin versión o sin sus submódulos)
    cuenta como no instalado: error en llano, nunca una traza.
    """
    try:
        import pyarrow
        import pyarrow.feather  # noqa: F401
        import pyarrow.orc  # noqa: F401
        import pyarrow.parquet  # noqa: F401
    except ImportError:
        raise _error_sin_pyarrow(
            nombre, exportando=exportando, formato=formato
        ) from None
    if not getattr(pyarrow, "__version__", None):
        raise _error_sin_pyarrow(
            nombre, exportando=exportando, formato=formato
        )
    return pyarrow


_NOMBRE_FORMATO_PYARROW = {"parquet": "Parquet", "feather": "Feather", "orc": "ORC"}


def _feather_v1(feather: Any, contenido: bytes) -> Any:
    """Lee un Feather V1 antiguo sin el aviso de deprecación de pyarrow."""
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return feather.read_table(io.BytesIO(contenido))


def _leer_pyarrow(
    nombre: str, contenido: bytes, formato: str
) -> tuple[list[str], list[dict], list[str]]:
    """Lee Parquet/Feather/ORC con pyarrow (extra «parquet»), en bruto.

    Mapeo de tipos: entero y decimal con precisión tal cual (el decimal
    exacto llega como texto sin perder dígitos), fecha/hora/timestamp
    como texto ISO, sí/no como booleano, binario como texto UTF-8 o
    hexadecimal «0x…» (avisado en los dos casos), y listas/objetos
    anidados como texto JSON válido en su celda, avisado. Nulos como
    vacío (None). Las columnas se construyen por posición, no por
    nombre en un diccionario: dos columnas con el mismo nombre llegan
    las dos, renombrada la repetida con «(2)» y avisado, como en el
    resto de formatos. Todo fallo de pyarrow —al leer o al convertir
    valores fuera de rango— sale en lenguaje llano, nunca como traza.
    """
    _pyarrow(nombre)
    nombre_formato = _NOMBRE_FORMATO_PYARROW[formato]

    def _error_formato() -> ValueError:
        return _error_lectura(
            nombre,
            f"no es un {nombre_formato} válido o está dañado. No se ha cargado nada.",
        )

    def _error_topes() -> ValueError:
        return _error_lectura(
            nombre,
            "supera el máximo de 2.000.000 de filas o 1000 columnas. "
            "Divídelo en partes y vuelve a subirlo. No se ha cargado nada.",
        )

    try:
        if formato == "parquet":
            import pyarrow.parquet as pq

            # Metadatos antes de materializar: un Parquet hostil no debe
            # desplegarse entero para descubrir que supera los topes.
            archivo_pq = pq.ParquetFile(io.BytesIO(contenido))
            if (
                archivo_pq.metadata.num_rows > MAX_FILAS
                or len(archivo_pq.schema_arrow.names) > MAX_COLUMNAS
            ):
                raise _error_topes()
            tabla = archivo_pq.read()
        elif formato == "feather":
            import pyarrow.feather as feather
            import pyarrow.ipc as ipc

            try:
                lector_ipc = ipc.open_file(io.BytesIO(contenido))
            except Exception:
                lector_ipc = None
            if lector_ipc is not None:
                if (
                    len(lector_ipc.schema.names) > MAX_COLUMNAS
                    or sum(
                        lector_ipc.get_batch(i).num_rows
                        for i in range(lector_ipc.num_record_batches)
                    )
                    > MAX_FILAS
                ):
                    raise _error_topes()
                tabla = lector_ipc.read_all()
            else:
                # Feather en flujo (IPC stream) o Feather V1 antiguo:
                # son Feather válidos y rechazarlos como dañados era
                # mentir. El flujo se cuenta por lotes antes de juntar.
                try:
                    lector_flujo = ipc.open_stream(io.BytesIO(contenido))
                    if len(lector_flujo.schema.names) > MAX_COLUMNAS:
                        raise _error_topes()
                    lotes = []
                    total_filas = 0
                    for lote in lector_flujo:
                        total_filas += lote.num_rows
                        if total_filas > MAX_FILAS:
                            raise _error_topes()
                        lotes.append(lote)
                    import pyarrow as pa

                    tabla = pa.Table.from_batches(lotes, schema=lector_flujo.schema)
                except ValueError as fallo:
                    if str(fallo).startswith("No se ha podido leer"):
                        raise
                    tabla = _feather_v1(feather, contenido)
                except Exception:
                    tabla = _feather_v1(feather, contenido)
        else:
            import pyarrow.orc as orc

            archivo_orc = orc.ORCFile(io.BytesIO(contenido))
            if archivo_orc.nrows > MAX_FILAS or len(archivo_orc.schema.names) > MAX_COLUMNAS:
                raise _error_topes()
            tabla = archivo_orc.read()
    except ValueError as fallo:
        if str(fallo).startswith("No se ha podido leer"):
            raise
        raise _error_formato() from None
    except Exception:
        raise _error_formato() from None
    if tabla.num_rows > MAX_FILAS or tabla.num_columns > MAX_COLUMNAS:
        raise _error_topes()
    avisos: list[str] = []
    columnas = _nombres_unicos(list(tabla.column_names), avisos)
    contador: dict = {}
    try:
        # Por posición: tabla.to_pylist() es una lista de diccionarios
        # y dos columnas homónimas se tapaban la una a la otra.
        valores_por_columna = [columna.to_pylist() for columna in tabla.columns]
    except Exception:
        raise _error_lectura(
            nombre,
            "trae valores que no se pueden convertir a datos legibles "
            "(por ejemplo, fechas fuera del rango que se puede "
            "representar o campos repetidos dentro de un objeto). "
            "Revisa el archivo y vuelve a subirlo. No se ha cargado nada.",
        ) from None
    filas = [
        {
            columna: _valor_celda(valores[indice], contador)
            for columna, valores in zip(columnas, valores_por_columna, strict=True)
        }
        for indice in range(tabla.num_rows)
    ]
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


