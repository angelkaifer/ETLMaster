"""Piezas comunes del servicio: formatos, nombres y errores.

Formatos de salida que el código sabe escribir, nombres de
archivo seguros para descargar, firma del flujo y errores de
negocio con texto llano que el transporte traduce.
"""

import hashlib
import json
import math
import re
import unicodedata
import uuid
from datetime import UTC, date, datetime, timedelta
from functools import wraps
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dominio.tipos import nombre_visible_tipo
from etlmaster.salida.escritores_binarios import (
    escribir_avro,
    escribir_feather,
    escribir_orc,
    escribir_parquet,
    escribir_sqlite,
)
from etlmaster.salida.escritores_hojas import (
    escribir_html,
    escribir_jsonl,
    escribir_ods,
    escribir_tsv,
    escribir_xlsx,
    escribir_xml,
    escribir_yaml,
)
from etlmaster.salida.escritores_texto import escribir_csv, escribir_json

_MIMES = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "ods": "application/vnd.oasis.opendocument.spreadsheet",
    "json": "application/json",
    "xml": "application/xml; charset=utf-8",
    "tsv": "text/tab-separated-values; charset=utf-8",
    "jsonl": "application/x-ndjson; charset=utf-8",
    "yaml": "application/yaml; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "sqlite": "application/vnd.sqlite3",
    "avro": "application/vnd.apache.avro",
    "parquet": "application/vnd.apache.parquet",
    "feather": "application/vnd.apache.arrow.file",
    "orc": "application/vnd.apache.orc",
    "pdf": "application/pdf",
}

_ESCRITORES = {
    "csv": escribir_csv,
    "xlsx": escribir_xlsx,
    "ods": escribir_ods,
    "json": escribir_json,
    "xml": escribir_xml,
    "tsv": escribir_tsv,
    "jsonl": escribir_jsonl,
    "yaml": escribir_yaml,
    "html": escribir_html,
    "sqlite": escribir_sqlite,
    "avro": escribir_avro,
    "parquet": escribir_parquet,
    "feather": escribir_feather,
    "orc": escribir_orc,
}

# Lista llana de formatos de descarga para los mensajes de error.
_FORMATOS_SALIDA = (
    "CSV, XLSX, ODS, JSON, XML, TSV, JSONL, YAML, HTML, SQLite, Avro, Parquet, Feather u ORC"
)

# Formatos de salida de datos que el código sabe escribir de verdad
# (la matriz de docs/formatos-y-bases-de-datos.md se contrasta con
# esto en tests; el PDF es solo copia congelada de informe).
FORMATOS_SALIDA = tuple(_ESCRITORES)

NOMBRES_TIPO_INFORME = {
    "informe": "Informe",
    "estadistica": "Resumen estadístico",
    "r": "Mediana por grupo y atípicos (con R)",
    "pieza": "Resultado del banco",
}

NOMBRES_MEDIDA_EXTRA = {
    "resumen": "Resumen estadístico",
    "analisis_r": "Mediana por grupo y valores atípicos",
    "pieza": "Pieza de análisis",
}


def _firma_flujo(nodos: list, conexiones: list) -> str:
    """Firma de lo que afecta al resultado: tipos, acciones, parámetros y conexiones.

    Las posiciones y los nombres no entran: mover o renombrar un nodo no
    cambia ninguna fila, así que no hace falta re-ejecutar el flujo.

    Args:
        nodos: nodos del lienzo.
        conexiones: conexiones del lienzo.

    Returns:
        Huella hexadecimal de la parte ejecutable del flujo.
    """
    parte_nodos = sorted(
        (
            nodo.id,
            nodo.tipo,
            nodo.accion or "",
            nodo.fuente_id or "",
            nodo.padre_id or "",
            json.dumps(dict(nodo.parametros), sort_keys=True, ensure_ascii=False, default=str),
        )
        for nodo in nodos
    )
    parte_conexiones = sorted(
        (conexion.origen_id, conexion.destino_id, conexion.salida, conexion.puerto)
        for conexion in conexiones
    )
    texto = json.dumps([parte_nodos, parte_conexiones], ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _coordenada(valor: Any) -> float:
    """Valida una coordenada del lienzo: número finito o cero si falta.

    Args:
        valor: coordenada tal cual llegó del transporte.

    Returns:
        La coordenada como float; 0.0 si no venía.

    Raises:
        ValueError: si no es un número o no es finito (NaN/infinito).
    """
    if valor is None:
        return 0.0
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError("La posición de un nodo en el lienzo debe ser un número.")
    numero = float(valor)
    if not math.isfinite(numero):
        raise ValueError("La posición de un nodo en el lienzo debe ser un número finito.")
    return numero


def _nuevo_id() -> str:
    """Genera un id nuevo en hexadecimal.

    Returns:
        Id único de 32 caracteres hexadecimales.
    """
    return uuid.uuid4().hex


def _columnas_a_dicts(columnas: Any) -> list[dict]:
    """Convierte columnas del dominio a dicts para el transporte.

    Args:
        columnas: iterable de Columna.

    Returns:
        Lista de {"nombre", "tipo"} en orden.
    """
    return [{"nombre": columna.nombre, "tipo": columna.tipo} for columna in columnas]


def _nombre_descarga(nombre: str, formato: str) -> str:
    """Construye un nombre de archivo de descarga seguro.

    Args:
        nombre: nombre visible de la salida o del informe.
        formato: extensión sin punto (csv, jsonl, parquet…).

    Returns:
        Nombre con la extensión puesta y sin caracteres de ruta.
    """
    limpio = re.sub(r'[\\/:*?"<>|]+', "-", nombre).strip(" .-")
    if not any(caracter.isalnum() for caracter in limpio):
        limpio = "descarga"
    if limpio.lower().endswith(f".{formato}"):
        return limpio
    return f"{limpio}.{formato}"


def _nombre_archivo_destino(
        nombre_visible: str, sello: str, formato: str) -> str:
    """Nombre fechado de la carpeta destino, seguro si es largo.

    Una salida con nombre muy largo
    hacía un nombre de archivo de más de 255 bytes y la entrega
    fallaba siempre culpando a la carpeta, que estaba bien. El
    nombre visible se recorta por bytes UTF-8 sin partir ningún
    carácter, conservando enteros el sello de fecha y hora y la
    extensión, y dejando sitio al sufijo « (2)» de no pisar: el
    total queda muy por debajo del tope de nombre de archivo.
    """
    base = _nombre_descarga(f"{nombre_visible} {sello}", formato)
    if len(base.encode("utf-8")) <= 200:
        return base
    cola = f" {sello}.{formato}"
    presupuesto = 200 - len(cola.encode("utf-8"))
    limpio = re.sub(
        r'[\\/:*?"<>|]+', "-", nombre_visible).strip(" .-")
    recortado = limpio.encode("utf-8")[:presupuesto].decode(
        "utf-8", errors="ignore").strip(" .-")
    if not any(caracter.isalnum() for caracter in recortado):
        recortado = "resultado"
    return f"{recortado}{cola}"


def _nombre_ascii_seguro(nombre: str) -> str:
    """Nombre de archivo ASCII seguro, legible en descargas.

Con acentos, «·» o el
    marcador «•••» la descarga de la ventana caía en Chromium a
    «download» sin extensión. Se transliteran los acentos
    (á→a, ñ→n), «·» pasa a guion, el marcador de personal
    oculto queda «(dato personal oculto)» y todo símbolo fuera
    de letras, cifras, espacios y ``._-()`` sale como espacio.
    Solo lo usa el nombre compartido, por el mismo camino
    para previsto, real y registro: lo que la ventana anuncia
    es exactamente el archivo que baja, con su extensión.
    """
    texto = nombre.replace("·", " - ").replace("•", "")
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caracter for caracter in texto
        if not unicodedata.combining(caracter))
    texto = re.sub(r"[^A-Za-z0-9 ._\-()]+", " ", texto)
    texto = re.sub(r"(?:\s+-\s+)+", " - ", texto)
    texto = re.sub(r"\s+", " ", texto).strip(" .-")
    if not any(caracter.isalnum() for caracter in texto):
        return "Panel"
    return texto


def _nombre_copia_congelada(nombre: str, formato: str, ahora: datetime) -> str:
    """Nombre de descarga de una copia congelada, con su fecha.

    Sin fecha, la copia de cada mes se llamaba igual y al descargarla
    sobrescribía la del mes anterior en la carpeta de descargas,
    justo la copia que había que conservar. Fecha de negocio
    Europe/Madrid, como el resto de fechas de cierre.
    """
    fecha = ahora.astimezone(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d")
    return _nombre_descarga(f"{nombre} {fecha}", formato)


def _tipo_archivo(nombre: str) -> str:
    """Extensión de un archivo subido; compuesta si es texto en .gz.

    «ventas.csv.gz» guarda «csv.gz» para que la fuente diga qué formato
    lleva dentro; el resto, su extensión sin punto en minúsculas.
    """
    bajo = nombre.lower()
    if bajo.endswith(".gz"):
        interior = Path(bajo[:-3]).suffix.lstrip(".")
        return f"{interior}.gz" if interior else "gz"
    return Path(bajo).suffix.lstrip(".")


# Elecciones que nombran una fuente de verdad dentro del archivo
# (tabla, hoja, archivo del ZIP, lista): de un mismo archivo pueden
# entrar varias, cada una como su propia fuente. El separador y el
# ancho fijo no están: son una sola interpretación del mismo archivo.
_CLAVES_ELECCION_MULTIPLE = (
    "tabla_volcado", "tabla_sqlite", "hoja_excel", "clave_json",
    "archivo_zip",
)


def _eleccion_multiple(opciones: Any) -> dict:
    """Parte de ``opciones`` que nombra qué fuente de dentro entra."""
    if not isinstance(opciones, dict):
        return {}
    return {
        clave: opciones[clave]
        for clave in _CLAVES_ELECCION_MULTIPLE
        if isinstance(opciones.get(clave), str)
    }


def _eleccion_multiple_guardada(fuente: Any) -> dict:
    """Elección de dentro guardada en una fuente, o ``{}`` si no hubo."""
    detalle = getattr(fuente, "detalle", None) or {}
    return _eleccion_multiple(detalle.get("opciones_lectura"))


def _nombre_fuente_elegida(nombre_archivo: str, eleccion: dict) -> str:
    """Nombre de una fuente elegida de dentro de un archivo.

    «clientes (volcado.sql)», «Ventas (libro.xlsx)» o, si la hoja
    venía dentro de un ZIP, «Ventas · datos/libro.xlsx
    (paquete.zip)»: se sabe qué es y de qué archivo salió, y dos
    tablas del mismo archivo no se llaman igual en la mesa.
    """
    etiquetas = [
        eleccion[clave] or "lista sin nombre"
        for clave in ("tabla_volcado", "tabla_sqlite", "hoja_excel",
                      "clave_json")
        if clave in eleccion
    ]
    if "archivo_zip" in eleccion:
        etiquetas.append(eleccion["archivo_zip"])
    return " · ".join(etiquetas) + f" ({nombre_archivo})"


_ETIQUETAS_EJECUCION = {
    "completada": "✓ Ejecutado",
    "completada_con_errores": "⚠ Ejecutado con errores",
    "detenida": "■ Ejecución detenida",
    "error": "✕ La ejecución falló",
    "ejecutando": "◐ Ejecutando…",
}


def _etiqueta_ejecucion(estado: str) -> str:
    """Etiqueta visible de un estado de ejecución, con icono y texto.

    Args:
        estado: estado guardado de la ejecución.

    Returns:
        Etiqueta en lenguaje llano; un estado desconocido se enseña tal
        cual, sin inventar un significado.
    """
    return _ETIQUETAS_EJECUCION.get(estado, estado)


class ExportacionCanceladaError(ValueError):
    """Exportación cancelada por quien la pidió.

    Se levanta en la puerta previa al registro cuando el
    cliente ya se desconectó: no se registra la línea ni se
    devuelve archivo, porque nadie lo recibiría.
    """


class InformeRotoError(ValueError):
    """El informe ya no encaja con su salida: falta una columna o cambió.

    Es un estado propio del elemento, distinto de «cambios sin
    ejecutar»: el resto del dashboard sigue y el arreglo es editar el
    informe o corregir el flujo en Trabajo.
    """


def _diferencia_esquema(actual: tuple, guardado: tuple) -> str | None:
    """Diferencia llana entre el esquema actual y el del resultado guardado.

    Args:
        actual: columnas deducidas del flujo tal como está ahora.
        guardado: columnas del resultado guardado al ejecutar.

    Returns:
        Frase con lo que falta, sobra o cambió de tipo, o ``None`` si
        los dos esquemas coinciden (o falta alguno que comparar).
    """
    if not actual or not guardado:
        return None
    tipos_actual = {columna.nombre: columna.tipo for columna in actual}
    tipos_guardado = {columna.nombre: columna.tipo for columna in guardado}
    if tipos_actual == tipos_guardado and [c.nombre for c in actual] == [
        c.nombre for c in guardado
    ]:
        return None
    partes: list[str] = []
    nuevas = [nombre for nombre in tipos_actual if nombre not in tipos_guardado]
    desaparecidas = [nombre for nombre in tipos_guardado if nombre not in tipos_actual]
    cambiadas = [
        f"«{nombre}» pasa de {nombre_visible_tipo(tipos_guardado[nombre])} "
        f"a {nombre_visible_tipo(tipos_actual[nombre])}"
        for nombre in tipos_actual
        if nombre in tipos_guardado and tipos_actual[nombre] != tipos_guardado[nombre]
    ]
    if nuevas:
        partes.append(
            "el flujo ahora produce "
            + ", ".join(f"«{nombre}»" for nombre in nuevas)
            + ", que no está en el resultado guardado"
        )
    if desaparecidas:
        partes.append(
            "el resultado guardado trae "
            + ", ".join(f"«{nombre}»" for nombre in desaparecidas)
            + ", que el flujo ya no produce"
        )
    if cambiadas:
        partes.append("; ".join(cambiadas))
    if not partes:
        partes.append("el orden de las columnas ha cambiado")
    return "Las columnas han cambiado desde la última ejecución: " + "; ".join(partes) + "."


def _miles(cantidad: int) -> str:
    """Entero con separador de miles español: 100.000, no 100000."""
    return f"{int(cantidad):,}".replace(",", ".")


def _plural(cantidad: int, singular: str, plural: str) -> str:
    """Elige singular o plural según la cantidad, para textos llanos.

    Args:
        cantidad: número al que acompaña la palabra.
        singular: forma para 1.
        plural: forma para el resto.

    Returns:
        La forma que toca.
    """
    return singular if cantidad == 1 else plural


def _nombre_desde_direccion(direccion: str, por_defecto: str) -> str:
    """Nombre visible para una fuente web a partir de su dirección.

    Args:
        direccion: dirección http(s) de la fuente.
        por_defecto: nombre si la dirección no da uno claro.

    Returns:
        Último tramo de la ruta, o el servidor, o el nombre por defecto.
    """
    from urllib.parse import unquote, urlparse

    partes = urlparse(direccion)
    tramo = unquote(partes.path.rstrip("/").rsplit("/", 1)[-1])
    return tramo or partes.hostname or por_defecto


def _con_cerrojo(metodo):
    """Serializa una mutación del servicio con su cerrojo reentrante.

    Dos peticiones a la vez (dos pestañas, doble clic) leían el flujo,
    añadían su nodo y guardaban: la segunda pisaba el nodo de la
    primera y la fuente quedaba sin nodo en el lienzo. Con el cerrojo
    cada mutación termina antes de que empiece la siguiente.
    """

    @wraps(metodo)
    def envoltura(self, *args, **kwargs):
        with self._cerrojo:
            return metodo(self, *args, **kwargs)

    return envoltura


def _paso_accion(plantilla: dict, accion: str) -> dict | None:
    return next((p for p in plantilla["pasos"] if p["accion"] == accion), None)

# Foto histórica del panel. Retención de 13 meses de
# calendario desde la toma (automáticas y manuales por igual) y
# límites acotados y declarados, también en servidor: cuántas fotos
# por panel y cuánto puede pesar cada una. La foto guarda agregados,
# nunca las filas de detalle: su tamaño no crece con la salida.
RETENCION_MESES_FOTO_PANEL = 13

MAX_FOTOS_PANEL = 200

MAX_BYTES_FOTO_PANEL = 2_000_000

_MAX_ELEMENTOS_AGREGADO_FOTO = 500


def _sumar_meses(fecha: datetime, meses: int) -> datetime:
    """Fecha desplazada meses de calendario, día acotado al mes destino."""
    total = (fecha.year * 12 + fecha.month - 1) + meses
    ano, mes = divmod(total, 12)
    mes += 1
    ultimo_dia = 31 if mes == 12 else (
        datetime(ano, mes + 1, 1) - timedelta(days=1)).day
    return fecha.replace(year=ano, month=mes, day=min(fecha.day, ultimo_dia))


def _limite_retencion_foto(ahora: datetime) -> datetime:
    """Instante antes del cual una foto pasa de 13 meses.

    La retención se mide por fecha de negocio (Europe/Madrid), no
    por la hora: la foto se conserva todo el día en que cumple
    exactamente 13 meses de calendario y se retira desde el día
    siguiente (más de 13 meses). Restar meses al instante con hora
    purgaba a media mañana la foto tomada a las 00:00 de ese día.
    """
    hoy_madrid = ahora.astimezone(ZoneInfo("Europe/Madrid")).replace(
        hour=0, minute=0, second=0, microsecond=0)
    return _sumar_meses(
        hoy_madrid, -RETENCION_MESES_FOTO_PANEL).astimezone(UTC)


def _jsonable_foto(valor: Any) -> Any:
    """Valor listo para guardar en la foto: JSON sin tipos exóticos."""
    if isinstance(valor, dict):
        return {str(clave): _jsonable_foto(item) for clave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [_jsonable_foto(item) for item in valor]
    if isinstance(valor, datetime | date):
        return valor.isoformat()
    if isinstance(valor, float) and not math.isfinite(valor):
        return None
    if valor is None or isinstance(valor, str | int | float | bool):
        return valor
    return str(valor)


def _acotar_agregado_foto(valor: Any) -> tuple[Any, bool]:
    """Agregado de una pieza acotado para la foto, con declaración.

    Fuera las filas de detalle (``filas``/``registros`` a cualquier
    nivel): la foto guarda el agregado/resumen que la pieza enseña,
    no el millón de filas. Las listas largas (series/desgloses) se
    acotan a un máximo declarado. Devuelve (valor, se_acotó_algo).
    """
    if isinstance(valor, dict):
        acotado = False
        salida = {}
        for clave, item in valor.items():
            if clave in ("filas", "registros"):
                acotado = True
                continue
            nuevo, recortado = _acotar_agregado_foto(item)
            salida[clave] = nuevo
            acotado = acotado or recortado
        return salida, acotado
    if isinstance(valor, list):
        acotado = len(valor) > _MAX_ELEMENTOS_AGREGADO_FOTO
        salida = []
        for item in valor[:_MAX_ELEMENTOS_AGREGADO_FOTO]:
            nuevo, recortado = _acotar_agregado_foto(item)
            salida.append(nuevo)
            acotado = acotado or recortado
        return salida, acotado
    return valor, False


def _numero_llano_foto(valor: float, decimales: int = 0) -> str:
    """Número en formato español, como se lee en pantalla."""
    texto = f"{float(valor):,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")

# Arranques de las líneas que el registro de avisos deja en la
# actividad del proyecto: la purga de retención solo
# retira líneas con estos arranques; la actividad ajena a los
# avisos no se toca por vieja que sea. «Resumen » cubre el resumen
# compuesto y el visto, con sus títulos («Resumen de ayer…»,
# «Resumen del 15/03/2028…», «Resumen acumulado hasta ayer…»).
_ARRANQUES_ACTIVIDAD_AVISO = (
    "Aviso creado:", "Aviso ajustado:", "Aviso pausado:",
    "Aviso reactivado:", "Aviso borrado:", "Aviso abierto:",
    "Aviso resuelto:", "Aviso visto:", "Aviso pospuesto hasta el ",
    "Borrado de aviso deshecho:", "Visto o posponer deshecho:",
    "Silencio de avisos guardado:", "Resumen ",
)


class _ErrorRegistroAviso(ValueError):
    """Guardar el registro de un aviso falló.

    Sube en llano y no se traga como «no evaluable» en la pasada
    de evaluación: la acción no se presenta como hecha en
    silencio y al reintentar el estado queda coherente.
    """

# Reintento acotado y tope de duración de la pasada,
# declarados en «6 · Programar» y configurables/testeables sin
# esperas reales (espera y reloj monotónico inyectables).
ESPERA_REINTENTO_PASADA_SEGUNDOS = 30.0

DURACION_MAXIMA_PASADA_SEGUNDOS = 3600.0


class _FalloTraidaReintentable(ValueError):
    """Fallo transitorio al traer: conexión o archivo bloqueado.

    Solo este tipo (y el fallo de conexión en llano de los
    lectores) se reintenta una vez en la pasada; nunca se
    reintenta una escritura ni una ejecución ya empezada.
    """


class _PasadaOmitidaPersona(Exception):
    """La persona mandó durante la traída: pasada omitida."""


class _PasadaNoImportada(Exception):
    """Alguna fuente necesaria no llegó: pasada completa o nada.

    Lleva las líneas llanas por fuente no importada para el
    historial y el aviso en el proyecto; ninguna carga de la
    pasada se ha registrado cuando esto sube.
    """

    def __init__(
        self, fallos: list[str], reintentos: list[str] | None = None
    ) -> None:
        super().__init__("; ".join(fallos))
        self.fallos = fallos
        self.reintentos = reintentos or []


class _PasadaCuentaDesactivada(Exception):
    """La cuenta se desactivó esperando turno en el servidor.

    No es un fallo de la pasada ni una omitida por horario: la
    revisión no avanza la próxima vez ni inventa historial, y al
    reactivar la cuenta la revisión siguiente decide con la verdad
    de ese momento (ejecutar si toca o declarar la omitida).
    """
