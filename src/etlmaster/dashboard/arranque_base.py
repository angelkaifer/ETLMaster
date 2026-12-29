"""Base del arranque: nombres, valores, periodos y llegada.

Patrones de columna, lectura de valores, claves de periodo, caché
del perfil y resumen de llegada de la salida.
"""

import math
import re
import unicodedata
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from typing import Any
from zoneinfo import ZoneInfo

from etlmaster.dominio.tipos import convertir, es_vacio

ROLES_COLUMNA = (
    "temporal",
    "categorica",
    "numerica",
    "booleana",
    "geografica",
    "identificador",
    "texto",
)

_GEO = (
    "provincia",
    "ciudad",
    "municipio",
    "localidad",
    "pais",
    "comunidad",
    "region",
    "territorio",
    "poblacion",
    "barrio",
    "distrito",
    "comarca",
)
_ID = (
    "id",
    "codigo",
    "cod",
    "dni",
    "nif",
    "nie",
    "referencia",
    "ref",
    "numero_pedido",
    "num_pedido",
    "pedido",
    "factura",
    "expediente",
)
_DINERO = (
    "eur",
    "euro",
    "euros",
    "importe",
    "total",
    "precio",
    "venta",
    "ingreso",
    "gasto",
    "coste",
    "costo",
    "facturacion",
    "salario",
    "sueldo",
    "pago",
    "cobro",
    "margen",
    "beneficio",
)
# Nombres que prometen medida sin ambigüedad: con valores de
# texto no numéricos la columna está rota, no es una dimensión.
_DINERO_FUERTE = (
    "importe",
    "total",
    "precio",
    "ingreso",
    "gasto",
    "coste",
    "costo",
    "facturacion",
    "salario",
    "sueldo",
    "margen",
    "beneficio",
)
_VOLUMEN_FUERTE = ("cantidad", "unidades", "volumen", "kilos", "litros", "horas", "minutos")
_VOLUMEN = (
    "cantidad",
    "unidades",
    "volumen",
    "kilos",
    "litros",
    "horas",
    "minutos",
    "dias",
    "personas",
    "clientes",
)
# Nombre que promete dimensión de reparto: «categoria» con Cat01…
# Cat25 (una fila por categoría) es la dimensión de alta
# cardinalidad —top 10 con «otros»—, no un
# identificador que contar aunque cada valor aparezca una vez y
# tenga forma de código.
_DIMENSION_NOMBRES = (
    "categoria",
    "producto",
    "articulo",
    "canal",
    "tipo",
    "grupo",
    "familia",
    "marca",
    "almacen",
    "tienda",
    "sucursal",
    "departamento",
    "seccion",
    "estado",
    "prioridad",
    "segmento",
    "linea",
    "clase",
)


# Nombre que promete fecha: «fecha», «fecha_compra», «momento». Si
# sus valores no son fechas, la columna está rota y se declara como
# temporal rota, no como texto sano (verde con la fecha
# y el importe rotos).
_TEMPORAL_NOMBRES = ("fecha", "momento", "timestamp", "dia", "hora", "instante")
# Nombre que promete texto libre: notas/comentarios no son una
# categoría aunque cada nota sea corta y única; solo si el
# valor corto se repite mucho puede ser etiqueta de reparto.
_TEXTO_LIBRE_NOMBRES = (
    "nota",
    "notas",
    "comentario",
    "comentarios",
    "observacion",
    "observaciones",
    "descripcion",
    "detalle_texto",
    "texto_libre",
    "incidencia_texto",
    "motivo_texto",
)
# Centinelas clásicos de «sin dato» en sistemas de origen: -999 en
# una medida de importes normales no es una devolución, es un hueco
# disfrazado. Se avisa y se incluye tal cual; nunca se excluye en
# silencio ni se marca todo negativo como imposible.
_CENTINELAS = {-99999.0, -9999.0, -999.0, 999.0, 9999.0, 99999.0}


def _miles(n: int | float) -> str:
    """Entero con separador de miles español: 100.000, no 100000."""
    return f"{int(n):,}".replace(",", ".")


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{_miles(n)} {singular if n == 1 else plural}"


def _fecha_llana(valor: Any) -> str:
    """Fecha en llano dd/mm/aaaa desde ISO; si no se entiende, tal cual."""
    texto = str(valor or "")[:10]
    partes = texto.split("-")
    if len(partes) == 3 and all(parte.isdigit() for parte in partes):
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return texto


def _momento_madrid(valor: Any) -> str:
    """Instante ISO en hora de Europe/Madrid, en llano.

    Lo guardado viaja en UTC; enseñar la hora UTC como si fuera la
    de casa engaña una o dos horas. Sin zona en el
    texto se entiende UTC, que es como se guarda.
    """
    try:
        momento = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return _fecha_llana(valor)
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    local = momento.astimezone(ZoneInfo("Europe/Madrid"))
    return local.strftime("%d/%m/%Y a las %H:%M") + " (hora de Madrid)"


def _instante(valor: Any) -> datetime | None:
    try:
        momento = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    return momento


# Quién trae = vía de llegada en llano, sin
# inventar persona; la cuenta en servidor se decide aparte.
_VIA_FUENTE = {
    "archivo": "la trajiste tú, a mano, desde un archivo",
    "base_datos": "desde una tabla de tu base de datos",
    "api": "desde una API",
    "url": "desde una dirección web",
    "sheets": "desde una hoja de Sheets",
    "foto": "foto fija de una salida, no se actualiza",
}


def _cadencia_llana(dias: Any) -> str:
    """Cadencia declarada en llano: día/semana/mes (30 días)/N días."""
    if dias == 1:
        return "cada día"
    if dias == 7:
        return "cada semana"
    if dias == 30:
        return "cada mes (30 días)"
    return f"cada {dias} días"


def _fuentes_de(salida: dict | None, perfil: dict) -> list[dict]:
    fuentes = perfil.get("fuentes_alimentadoras")
    if not isinstance(fuentes, list):
        fuentes = (salida or {}).get("fuentes_alimentadoras")
    # Lista blanca: el id técnico de la fuente no
    # viaja en el payload aunque un productor lo añada.
    return [
        {clave: valor for clave, valor in f.items() if clave != "id"}
        for f in fuentes or [] if isinstance(f, dict)
    ]


def _origen_datos(salida: dict | None, perfil: dict) -> list[dict]:
    """Archivo y cuándo se trajo, para la línea «Origen» de la pieza.

    Solo lo que consta de cada fuente alimentadora: su nombre y su
    última llegada. Sin llegada consta sin fecha, no se inventa.
    """
    return [
        {"nombre": str(f.get("nombre") or "Fuente"),
         "llegada_en": f.get("llegada_en")}
        for f in _fuentes_de(salida, perfil)
    ]


def _resumen_llegada(
    perfil: dict, salida: dict | None = None, ahora: datetime | None = None
) -> dict:
    """Verdad de llegada: manda la alimentadora más antigua.

    Sin cargar manda sobre cualquier fecha: el panel es tan fresco
    como su dato más viejo, y el que no ha llegado no tiene fecha.
    El resumen no esconde a las demás:
    cada alimentadora se juzga también por separado —llegó tras la
    ejecución y es dato nuevo, llegó idéntica, o su fecha es
    futura— porque mirar solo la más antigua escondía la recarga
    de la reciente, prometía cambio con la idéntica y tapaba la
    fecha futura tras una vieja.
    """
    fuentes = _fuentes_de(salida, perfil)
    sin_cargar = [f for f in fuentes if not f.get("llegada_en")]
    con_fecha = [f for f in fuentes if _instante(f.get("llegada_en"))]
    antigua = min(con_fecha, key=lambda f: _instante(f["llegada_en"])) if con_fecha else None
    estado = perfil.get("estado_datos") or {}
    ahora = ahora or datetime.now(UTC)
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=UTC)
    ejecutado = _instante(estado.get("ejecutado_en"))

    def _nombres(lista: list[dict]) -> list[str]:
        return [str(f.get("nombre") or "Fuente") for f in lista]

    # Tarde = cadencia declarada y pasó sin carga
    # nueva (ahora > llegada + cadencia; en el límite exacto aún
    # no). Sin cadencia, foto, sin cargar o llegada futura nunca
    # son «tarde»: cada uno ya dice su verdad. Espejo en
    # el programa del panel (fuentesTarde) para que el aviso nazca con el
    # tiempo sin recargar.
    for fuente in fuentes:
        cadencia = fuente.get("cadencia_dias")
        llegada = _instante(fuente.get("llegada_en"))
        esperada = (
            llegada + timedelta(days=cadencia)
            if llegada and isinstance(cadencia, int)
            and not isinstance(cadencia, bool)
            and 1 <= cadencia <= 365
            and fuente.get("origen") != "foto"
            else None
        )
        fuente["esperada_en"] = esperada.isoformat() if esperada else None
        fuente["tarde"] = bool(
            esperada and llegada <= ahora and ahora > esperada)
    tarde = [f for f in fuentes if f.get("tarde")]
    futuras = [f for f in con_fecha if _instante(f["llegada_en"]) > ahora]
    tras_ejecutar = [
        f for f in con_fecha
        if ejecutado and _instante(f["llegada_en"]) > ejecutado
        and _instante(f["llegada_en"]) <= ahora
    ]
    nuevas = [f for f in tras_ejecutar if not f.get("recarga_identica")]
    identicas = [f for f in tras_ejecutar if f.get("recarga_identica")]
    # Solo idéntica: lo único posterior a la ejecución es una
    # recarga con los mismos datos. La app real lo certifica en el
    # estado comparando componentes (un paso editado a la vez no
    # se esconde); sin esa marca se deriva de las alimentadoras.
    if "solo_recarga_identica" in estado:
        solo_identica = bool(estado.get("solo_recarga_identica")) and bool(identicas)
    else:
        solo_identica = bool(identicas) and not nuevas and not futuras
    return {
        "fuentes": fuentes,
        "sin_cargar": _nombres(sin_cargar),
        "llegada_en": antigua.get("llegada_en") if antigua and not sin_cargar else None,
        "fuente_mas_antigua": antigua.get("nombre") if antigua else None,
        "es_foto": bool(antigua and antigua.get("origen") == "foto"),
        "futuras": _nombres(futuras),
        # Alimentadoras que llegan tarde según su cadencia
        # declarada, y la salida de este reloj (para editar la
        # cadencia desde el panel C sin id técnico de fuente).
        "tarde": _nombres(tarde),
        "salida_id": perfil.get("salida_id") or (salida or {}).get("id"),
        "nuevas_sin_ejecutar": _nombres(nuevas),
        "identicas_sin_ejecutar": _nombres(identicas),
        "solo_recarga_identica": solo_identica,
        "ejecutado_en": estado.get("ejecutado_en"),
        # El panel C declara la retención vigente y, por
        # fuente, si su última carga llegó tras esta ejecución.
        "retencion_cargas": int(
            perfil.get("retencion_cargas")
            or (salida or {}).get("retencion_cargas") or 0),
        "estado_codigo": estado.get("codigo"),
        "estado_etiqueta": estado.get("etiqueta"),
        "salida": perfil.get("nombre"),
    }


def _hace(segundos: float) -> str:
    if segundos < 90:
        return "ahora mismo"
    if segundos < 3600:
        return f"hace {_plural(round(segundos / 60), 'minuto', 'minutos')}"
    if segundos < 86400:
        return f"hace {_plural(round(segundos / 3600), 'hora', 'horas')}"
    return f"hace {_plural(round(segundos / 86400), 'día', 'días')}"


# Caché de cálculo por perfil: perfilar una salida de 20.000
# filas y calcular sus 12 piezas no debe reparsear fechas ni números
# por pieza. La caché vive fuera del perfil (el perfil viaja en JSON
# a la pantalla) y guarda una referencia al perfil para no reutilizar
# nunca el id de un perfil ya liberado; solo se conservan los dos
# últimos perfiles, los de la pantalla que se está pintando.
_CACHE_PERFIL: dict[int, tuple[dict, dict]] = {}

# Partes de fecha que no son una medida aunque vengan como entero:
# sumar años (60.750) o meses no dice nada; son dimensión temporal.
_PARTES_FECHA = ("ano", "anio", "year", "ejercicio", "mes", "month", "trimestre", "semana")


def _cache_de(perfil: dict) -> dict:
    entrada = _CACHE_PERFIL.get(id(perfil))
    if entrada is not None and entrada[0] is perfil:
        return entrada[1]
    return {}


def _guardar_cache(perfil: dict, cache: dict) -> None:
    _CACHE_PERFIL[id(perfil)] = (perfil, cache)
    while len(_CACHE_PERFIL) > 2:
        _CACHE_PERFIL.pop(next(iter(_CACHE_PERFIL)))


def cache_de_perfil(perfil: dict) -> dict:
    """Caché de parseo del perfil (valores/fechas/números), para que
    el servicio la conserve junto al perfil cacheado por huella."""
    return _cache_de(perfil)


def reutilizar_perfil(perfil: dict, salida: dict,
                      cache: dict | None = None) -> dict:
    """Copia del perfil cacheado con lo volátil de hoy refrescado.

    La forma de las
    columnas solo depende de las filas guardadas, pero el nombre
    visible, el estado/frescura, las fuentes alimentadoras y la
    retención pueden cambiar sin que cambie la huella; se refrescan
    desde la salida de esta petición para no congelar el reloj. La
    copia evita mutar el perfil que otra petición está pintando, y
    la caché de parseo se re-registra para la copia.
    """
    nuevo = deepcopy(perfil)
    nuevo["salida_id"] = salida.get("id")
    nuevo["nombre"] = salida.get("nombre") or "Salida"
    total = int(salida.get("num_filas") or len(salida.get("filas") or []))
    nuevo["num_filas"] = total
    nuevo["filas_entrada"] = int(salida.get("filas_entrada") or total)
    nuevo["descartadas"] = int(salida.get("descartadas") or 0)
    nuevo["filas_guardadas"] = len(salida.get("filas") or [])
    nuevo["completo"] = bool(salida.get("completo", True))
    nuevo["muestra_limite"] = bool(salida.get("_muestra_cargada"))
    nuevo["estado_datos"] = salida.get("estado_datos") or {}
    nuevo["fuentes_alimentadoras"] = [
        {clave: valor for clave, valor in f.items() if clave != "id"}
        for f in salida.get("fuentes_alimentadoras") or []
        if isinstance(f, dict)
    ]
    nuevo["retencion_cargas"] = int(salida.get("retencion_cargas") or 0)
    _guardar_cache(nuevo, cache if cache is not None else _cache_de(perfil))
    return nuevo


def _es_nombre_id(norm: str) -> bool:
    """Nombre de identificador: cliente_id, id_pedido, codigo_cliente.

    No basta que el nombre contenga «factura» o «pedido»:
    «importe_factura» es dinero; «numero_factura» es un código.
    """
    partes = norm.split("_")
    if norm in ("dni", "nif", "nie", "id", "codigo", "cod", "ref", "referencia"):
        return True
    if partes[-1] in ("id", "codigo", "cod", "ref", "referencia"):
        return True
    if partes[0] in ("id", "cod", "codigo", "ref"):
        return True
    return (
        len(partes) >= 2
        and partes[0] in ("numero", "num", "n")
        and partes[1]
        in (
            "pedido",
            "factura",
            "expediente",
            "cliente",
            "albaran",
            "socio",
            "empleado",
        )
    )


def _normalizar(nombre: str) -> str:
    texto = unicodedata.normalize("NFKD", str(nombre).casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")


def _contiene(nombre_norm: str, claves: tuple[str, ...]) -> bool:
    partes = set(nombre_norm.split("_"))
    return any(clave in partes or nombre_norm == clave for clave in claves)


# Columnas que no se suman aunque vengan como número: una nota o
# una puntuación se promedia, un porcentaje se promedia en % y un
# año es una parte de fecha. Sumarlas
# («Total de nota 100», «Total de anio_fabricacion 40.426») es una
# cifra falsa aunque la suma cuadre.
_NOTA_NOMBRES = ("nota", "puntuacion", "valoracion", "rating", "score", "calificacion")
_PORCENTAJE_NOMBRES = ("pct", "porcentaje", "tasa", "ratio", "proporcion")
# Una media ya calculada por fila tampoco se suma (
# ): «precio_medio_eur» sumaba 2.004 € en vez de
# promediar 41,75 €. Igual coste/ticket/edad media, precio
# unitario y promedio: se promedian por fila y se declara.
_MEDIA_NOMBRES = ("medio", "media", "promedio", "unitario", "unitaria",
                  "avg", "average")
# Booleanas donde el sí es lo malo: «% devuelto» al 90 % no es verde.
_BOOLEANA_MALA = (
    "devuelto",
    "devolucion",
    "error",
    "fallo",
    "incidencia",
    "rechazado",
    "cancelado",
    "impagado",
    "moroso",
    "reclamacion",
    "queja",
    "roto",
    "averia",
    "siniestro",
    "fraude",
    "vencido",
    "caducado",
    "bloqueado",
)


def _es_parte_fecha(norm: str) -> bool:
    return bool(set(norm.split("_")) & set(_PARTES_FECHA))


def _es_nota(norm: str) -> bool:
    return bool(set(norm.split("_")) & set(_NOTA_NOMBRES))


def _es_porcentaje_nombre(norm: str) -> bool:
    return bool(set(norm.split("_")) & set(_PORCENTAJE_NOMBRES))


def _es_media_nombre(norm: str) -> bool:
    return bool(set(norm.split("_")) & set(_MEDIA_NOMBRES))


def _agregacion_columna(norm: str, tipo: str, rol: str) -> str:
    """Cómo se agrega una columna sin mentir: suma, media o año."""
    if rol != "numerica":
        return "anio" if _es_parte_fecha(norm) and tipo in ("entero", "numero") else "ninguna"
    if tipo == "porcentaje" or _es_porcentaje_nombre(norm):
        return "porcentaje"
    if _es_nota(norm) or _es_media_nombre(norm):
        return "media"
    return "suma"


def _direccion_booleana(norm: str) -> str:
    return "menor_mejor" if set(norm.split("_")) & set(_BOOLEANA_MALA) else "mayor_mejor"


def _nombre_llano(nombre: str) -> str:
    """Nombre de columna en lenguaje de negocio, sin guiones bajos.

    «pct_descuento» se lee «% de descuento», «anio_fabricacion»
    «año de fabricación» e «id_venta» «venta»: el título de una
    pieza no enseña el nombre crudo de la columna.
    """
    norm = _normalizar(nombre)
    partes = [parte for parte in norm.split("_") if parte]
    if len(partes) > 1 and partes[0] in ("id", "cod", "codigo"):
        partes = partes[1:]
    if len(partes) > 1 and partes[-1] in ("id", "cod", "codigo"):
        partes = partes[:-1]
    # «importe_eur» se lee «importe»: la moneda ya va en la cifra.
    if len(partes) > 1 and partes[-1] in ("eur", "euro", "euros"):
        partes = partes[:-1]
    acentos = {
        "anio": "año",
        "ano": "año",
        "fabricacion": "fabricación",
        "puntuacion": "puntuación",
        "valoracion": "valoración",
        "calificacion": "calificación",
        "proporcion": "proporción",
        "devolucion": "devolución",
        "reclamacion": "reclamación",
        "telefono": "teléfono",
        "direccion": "dirección",
        "poblacion": "población",
        "region": "región",
        "categoria": "categoría",
        "cliente": "cliente",
        "numero": "número",
        "codigo": "código",
    }
    if partes and partes[0] == "pct":
        resto = " ".join(acentos.get(parte, parte) for parte in partes[1:])
        return f"% de {resto}" if resto else "%"
    if partes and partes[-1] == "pct":
        resto = " ".join(acentos.get(parte, parte) for parte in partes[:-1])
        return f"{resto} (%)" if resto else "%"
    if partes and partes[0] in ("anio", "ano"):
        resto = " ".join(acentos.get(parte, parte) for parte in partes[1:])
        return f"año de {resto}" if resto else "año"
    return " ".join(acentos.get(parte, parte) for parte in partes) or str(nombre)


def _numero(valor: Any, tipo: str) -> float | None:
    if es_vacio(valor):
        return None
    # Vía rápida: el número ya guardado como número no pasa por
    # la conversión de texto; con 20.000 filas es el camino caliente.
    if isinstance(valor, int | float) and not isinstance(valor, bool):
        numero = float(valor)
        return numero if math.isfinite(numero) else None
    if isinstance(valor, str) and tipo != "porcentaje":
        # Vía rápida texto simple (100k): «1234.56», «1234,56» y
        # enteros sin pasar por la conversión completa; miles con
        # punto, moneda y demás formatos siguen por convertir.
        texto = valor.strip()
        cuerpo = texto[1:] if texto[:1] in "+-" else texto
        if cuerpo.isdigit():
            return float(texto)
        if cuerpo.count(".") + cuerpo.count(",") == 1:
            entero, _, decimales = cuerpo.replace(",", ".").partition(".")
            if entero.isdigit() and decimales.isdigit():
                return float(texto.replace(",", "."))
    try:
        convertido = convertir(valor, "numero" if tipo != "porcentaje" else "porcentaje")
    except (ValueError, TypeError):
        return None
    if isinstance(convertido, bool) or not isinstance(convertido, int | float):
        return None
    numero = float(convertido)
    return numero if math.isfinite(numero) else None


def _fecha(valor: Any, tipo: str) -> datetime | None:
    if es_vacio(valor):
        return None
    # Vía rápida: la fecha guardada en ISO se lee sin strptime,
    # que era el coste dominante con 20.000 filas (tres intentos de
    # formato por valor y por pieza).
    if isinstance(valor, datetime):
        return valor.replace(tzinfo=None)
    if isinstance(valor, date):
        return datetime(valor.year, valor.month, valor.day)
    if isinstance(valor, str):
        texto = valor.strip()
        if (
            len(texto) == 10
            and texto[4] == "-"
            and texto[7] == "-"
            and texto[:4].isdigit()
            and texto[5:7].isdigit()
            and texto[8:].isdigit()
        ):
            try:
                return datetime(int(texto[:4]), int(texto[5:7]), int(texto[8:]))
            except ValueError:
                return None
        if len(texto) >= 19 and texto[4] == "-" and texto[7] == "-" and texto[10] in "T ":
            try:
                return datetime.fromisoformat(texto.replace("Z", "+00:00")).replace(tzinfo=None)
            except ValueError:
                pass
    try:
        convertido = convertir(valor, tipo)
    except (ValueError, TypeError):
        return None
    if isinstance(convertido, datetime):
        return convertido.replace(tzinfo=None)
    if isinstance(convertido, date):
        return datetime(convertido.year, convertido.month, convertido.day)
    if isinstance(convertido, str):
        for formato in (
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y",
            "%H:%M:%S",
            "%H:%M",
        ):
            try:
                base = datetime.strptime(convertido.strip(), formato)
            except ValueError:
                continue
            if formato.startswith("%H"):
                return datetime(2000, 1, 1, base.hour, base.minute, base.second)
            return base
    return None


def _booleano(valor: Any) -> bool | None:
    if es_vacio(valor):
        return None
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, str):
        texto = valor.strip().lower()
        if texto in ("si", "sí", "true", "1", "yes"):
            return True
        if texto in ("no", "false", "0"):
            return False
    try:
        convertido = convertir(valor, "si_no")
    except (ValueError, TypeError):
        return None
    return convertido if isinstance(convertido, bool) else None


def _granularidad(inicio: datetime, fin: datetime, tipo: str) -> str:
    """Cubeta de la tendencia: años por meses, semana por días, día por horas."""
    dias = (fin - inicio).total_seconds() / 86400
    if tipo == "hora" or dias <= 2:
        return "hora"
    if dias <= 31:
        return "dia"
    if dias <= 180:
        return "semana"
    if dias <= 1825:
        return "mes"
    return "ano"


def _granularidad_comparacion(inicio: datetime, fin: datetime, tipo: str) -> str:
    """Periodo que se compara: el último completo contra el anterior."""
    dias = (fin - inicio).total_seconds() / 86400
    if tipo == "hora" or dias <= 2:
        return "dia"
    # Una semana o un mes de datos se compara por semanas: por meses
    # sería un solo periodo y no habría anterior con el que comparar
    # (definición: semana por días; la comparación, semana a semana).
    if dias <= 45:
        return "semana"
    if dias <= 730:
        return "mes"
    return "ano"


@lru_cache(maxsize=8192)
def _clave_periodo(momento: datetime, granularidad: str) -> tuple[str, str, datetime]:
    """(clave ordenable, etiqueta llana, inicio del periodo)."""
    # Sin strftime: se llama por fila al perfilar 100k y era el
    # cuello de botella del arranque.
    if granularidad == "hora":
        inicio = momento.replace(minute=0, second=0, microsecond=0)
        return (
            f"{inicio.year:04d}-{inicio.month:02d}-{inicio.day:02d}T{inicio.hour:02d}",
            f"{inicio.day:02d}/{inicio.month:02d} {inicio.hour:02d}:00",
            inicio,
        )
    if granularidad == "dia":
        inicio = momento.replace(hour=0, minute=0, second=0, microsecond=0)
        return (
            f"{inicio.year:04d}-{inicio.month:02d}-{inicio.day:02d}",
            f"{inicio.day:02d}/{inicio.month:02d}/{inicio.year:04d}",
            inicio,
        )
    if granularidad == "semana":
        inicio = (momento - timedelta(days=momento.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return (
            f"{inicio.year:04d}-{inicio.month:02d}-{inicio.day:02d}",
            f"semana del {inicio.day:02d}/{inicio.month:02d}",
            inicio,
        )
    if granularidad == "mes":
        inicio = momento.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        meses = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
        return (
            f"{inicio.year:04d}-{inicio.month:02d}",
            f"{meses[inicio.month - 1]} {inicio.year}",
            inicio,
        )
    inicio = momento.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    return str(inicio.year), str(inicio.year), inicio


def _siguiente_periodo(inicio: datetime, granularidad: str) -> datetime:
    """Inicio de la cubeta siguiente."""
    if granularidad == "hora":
        return inicio + timedelta(hours=1)
    if granularidad == "dia":
        return inicio + timedelta(days=1)
    if granularidad == "semana":
        return inicio + timedelta(days=7)
    if granularidad == "mes":
        return inicio.replace(
            year=inicio.year + (inicio.month == 12),
            month=1 if inicio.month == 12 else inicio.month + 1,
        )
    return inicio.replace(year=inicio.year + 1)


def _periodo_anterior(inicio: datetime, granularidad: str) -> datetime:
    """Inicio de la cubeta anterior de calendario (aunque esté vacía)."""
    if granularidad == "hora":
        return inicio - timedelta(hours=1)
    if granularidad == "dia":
        return inicio - timedelta(days=1)
    if granularidad == "semana":
        return inicio - timedelta(days=7)
    if granularidad == "mes":
        return inicio.replace(
            year=inicio.year - (inicio.month == 1),
            month=12 if inicio.month == 1 else inicio.month - 1,
        )
    return inicio.replace(year=inicio.year - 1)


_MESES_LLANOS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def etiqueta_periodo_llana(clave: str, granularidad: str) -> str:
    """Periodo nombrado en llano: «marzo de 2026», «semana del 09/03/2026».

    Una clave que no encaja con su granularidad (otra granularidad
    o inventada) se rechaza en llano, nunca con error interno en
    inglés.
    """
    partes = str(clave).split("-")
    try:
        if granularidad == "mes":
            ano, mes = partes[:2]
            if len(partes) < 2 or not 1 <= int(mes) <= 12 \
                    or not ano.isdigit():
                raise ValueError(clave)
            return f"{_MESES_LLANOS[int(mes) - 1]} de {ano}"
        if granularidad == "semana":
            ano, mes, dia = partes[:3]
            if len(partes) < 3:
                raise ValueError(clave)
            datetime(int(ano), int(mes), int(dia))
            return f"semana del {dia}/{mes}/{ano}"
        if granularidad == "dia":
            ano, mes, dia = partes[:3]
            if len(partes) < 3:
                raise ValueError(clave)
            datetime(int(ano), int(mes), int(dia))
            return f"{dia}/{mes}/{ano}"
    except (ValueError, IndexError):
        raise ValueError(
            "Ese periodo no está entre los periodos que ofrecen "
            "los datos de este panel: elige uno de los periodos "
            "ofrecidos o todo el periodo.") from None
    return clave


def _inicio_de_clave_periodo(clave: str, granularidad: str) -> datetime | None:
    """Inicio de calendario de una clave de periodo, o None si no encaja."""
    try:
        if granularidad == "mes":
            ano, mes = clave.split("-")[:2]
            return datetime(int(ano), int(mes), 1)
        if granularidad in ("semana", "dia"):
            ano, mes, dia = clave.split("-")[:3]
            return datetime(int(ano), int(mes), int(dia))
        if granularidad == "ano":
            return datetime(int(clave), 1, 1)
    except (ValueError, IndexError):
        return None
    return None


def periodo_cerrado_para_foto(perfil: dict, ahora: datetime) -> dict:
    """Periodo de comparación ya cerrado que toca fotografiar.

    Se apoya en la granularidad de comparación existente del perfil
    (semana lunes–domingo, mes de calendario, año), sin calendario
    paralelo. Candidato: el periodo más reciente presente en los
    datos cuyo cierre ya pasó según ``ahora`` (fecha de negocio,
    Europe/Madrid, sin zona). Sin periodo fiable no se inventa:
    sin columna de tiempo, con un solo periodo, sin ejecutar o con
    granularidad diaria/horaria se devuelve el motivo en llano.

    Returns:
        Dict {clave, granularidad, etiqueta, inicio, fin} del periodo
        cerrado, o {motivo} en llano si no hay foto automática.
    """
    rango = perfil.get("rango_tiempo") or {}
    granularidad = rango.get("granularidad_comparacion")
    if not perfil.get("temporal") or not granularidad:
        if perfil.get("temporal_rota"):
            return {"motivo": (
                "La columna de tiempo de esta salida está rota, así que "
                "no hay periodo de comparación fiable y no se guarda "
                "foto automática al cerrar el periodo. La foto manual "
                "de hoy sigue disponible.")}
        return {"motivo": (
            "Esta salida no tiene columna de tiempo, así que no hay "
            "periodo de comparación que cerrar y no se guarda foto "
            "automática. La foto manual de hoy sigue disponible.")}
    estado = perfil.get("estado_datos") or {}
    if estado.get("codigo") == "sin_ejecutar" or not estado.get("ejecutado_en"):
        return {"motivo": (
            "La salida aún no se ha ejecutado: sin cifras ejecutadas "
            "no se guarda foto automática al cerrar el periodo. "
            "Ejecuta la transformación y la comprobación se hará "
            "entonces; la foto manual de hoy sigue disponible.")}
    periodos = perfil.get("periodos") or []
    if len(periodos) < 2:
        return {"motivo": (
            "Solo hay un periodo en los datos: sin periodo anterior "
            "con el que comparar no se guarda foto automática al "
            "cerrar el periodo. La foto manual de hoy sigue "
            "disponible.")}
    if granularidad not in ("semana", "mes", "ano"):
        return {"motivo": (
            "El periodo de comparación de estos datos es diario, así "
            "que no se guarda foto automática al cerrar el periodo "
            "(la automática es de semana, mes o año). La foto manual "
            "de hoy sigue disponible.")}
    ahora_sin_zona = ahora.replace(tzinfo=None) if ahora.tzinfo else ahora
    for periodo in reversed(periodos):
        clave = str(periodo.get("valor") or "")
        inicio = _inicio_de_clave_periodo(clave, granularidad)
        if inicio is None:
            continue
        fin = _siguiente_periodo(inicio, granularidad)
        if fin <= ahora_sin_zona:
            return {
                "clave": clave,
                "granularidad": granularidad,
                "etiqueta": etiqueta_periodo_llana(clave, granularidad),
                "inicio": inicio.isoformat(),
                "fin": fin.isoformat(),
            }
    return {"motivo": (
        "El periodo de comparación más reciente aún no ha cerrado: "
        "la foto automática se guardará cuando cierre y se abra el "
        "Dashboard, se ejecute o se actualice. La foto manual de "
        "hoy sigue disponible.")}


def _imposible_rapido(valor: Any, tipo: str) -> bool | None:
    """Imposible seguro sin clasificar; None = hay que preguntar a encaja."""
    if tipo in ("numero", "porcentaje"):
        if isinstance(valor, int | float) and not isinstance(valor, bool):
            return not math.isfinite(float(valor))
    elif tipo == "entero":
        if isinstance(valor, int) and not isinstance(valor, bool):
            return False
        if isinstance(valor, float):
            return not valor.is_integer()
    elif tipo == "si_no":
        if isinstance(valor, bool):
            return False
    elif tipo in ("fecha", "fecha_hora", "hora"):
        if isinstance(valor, date | datetime):
            return False
        if isinstance(valor, str) and _fecha(valor, tipo) is not None:
            return False
    return None


def _extremos_columna(norm: str, tipo: str, valores: list[float]) -> dict[str, Any]:
    """Valores extremos/imposibles de negocio, sin excluir ninguno.

    Imposible seguro por significado (porcentaje fuera de 0-100,
    nota fuera de 0-10, edad fuera de 0-130) y extremo estadístico
    aislado (centinela o muy lejos del resto). Un negativo normal
    —devolución, ajuste, temperatura— dentro de la distribución no
    se marca: la regla es por significado y aislamiento, no signo.
    """
    if not valores:
        return {"cuantos": 0, "ejemplos": [], "imposibles": 0,
                "valores": [], "valores_imposibles": []}
    imposibles: list[float] = []
    partes = set(norm.split("_"))
    for valor in valores:
        if tipo == "porcentaje" or partes & set(_PORCENTAJE_NOMBRES):
            # Fracción 0-1 también es porcentaje válido; 150 no.
            if valor < 0 or valor > 100:
                imposibles.append(valor)
        elif partes & set(_NOTA_NOMBRES):
            if valor < 0 or valor > 10:
                imposibles.append(valor)
        elif "edad" in partes and (valor < 0 or valor > 130):
            imposibles.append(valor)
    extremos = list(imposibles)
    if len(valores) >= 8:
        ordenados = sorted(valores)

        def cuantil(q: float) -> float:
            pos = q * (len(ordenados) - 1)
            bajo = int(pos)
            alto = min(bajo + 1, len(ordenados) - 1)
            return ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * (pos - bajo)

        q1, mediana, q3 = cuantil(0.25), cuantil(0.5), cuantil(0.75)
        iqr = q3 - q1
        tipico = max(abs(mediana), iqr, 1.0)
        for valor in valores:
            if valor in extremos:
                continue
            lejos = valor < q1 - 3 * iqr or valor > q3 + 3 * iqr
            # Con IQR 0 (todo 100 y un -999) lejos ya es verdad;
            # se exige además distancia grande frente a lo típico
            # para no marcar la cola normal de una distribución.
            if (lejos or valor in _CENTINELAS) and abs(valor - mediana) >= 5 * tipico:
                extremos.append(valor)
    ejemplos = sorted(set(extremos), key=abs, reverse=True)[:3]
    return {
        "cuantos": len(extremos),
        "ejemplos": ejemplos,
        "imposibles": len(imposibles),
        # Valores extremos concretos: el aviso de cada pieza se
        # acota a si están en el subconjunto que esa pieza mira
        # No a toda la columna siempre.
        "valores": sorted(set(extremos)),
        "valores_imposibles": sorted(set(imposibles)),
    }


def _texto_extremos(perfil_columna: dict) -> str | None:
    extremos = perfil_columna.get("extremos") or {}
    cuantos = int(extremos.get("cuantos") or 0)
    if not cuantos:
        return None
    ejemplos = ", ".join(
        f"{valor:,.0f}".replace(",", ".").replace("-", "−")
        if float(valor).is_integer()
        else f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        for valor in extremos.get("ejemplos") or []
    )
    clase = "imposible" if extremos.get("imposibles") else "extremo"
    return (
        f"{_plural(cuantos, 'valor', 'valores')} {clase}"
        f"{'s' if cuantos != 1 else ''} en «{_nombre_llano(perfil_columna['nombre'])}»"
        + (f" ({ejemplos})" if ejemplos else "")
        + ": incluido tal cual."
    )


def _texto_extremos_en(perfil_columna: dict, valores_presentes) -> str | None:
    """Aviso de extremo solo si está en el subconjunto mirado.

    Antes cada pieza repetía el aviso de toda la columna: el
    −999 de mayo salía en el indicador de diciembre, en el
% pagado y con filtros que lo excluían.
    """
    extremos = perfil_columna.get("extremos") or {}
    buscados = set(extremos.get("valores") or extremos.get("ejemplos") or [])
    if not buscados:
        return None
    presentes = [v for v in valores_presentes if v is not None and v in buscados]
    if not presentes:
        return None
    imposibles = set(extremos.get("valores_imposibles") or [])
    clase = "imposible" if any(v in imposibles for v in presentes) else "extremo"
    ejemplos = ", ".join(
        f"{valor:,.0f}".replace(",", ".").replace("-", "−")
        if float(valor).is_integer()
        else f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        for valor in sorted(set(presentes), key=abs, reverse=True)[:3]
    )
    cuantos = len(presentes)
    return (
        f"{_plural(cuantos, 'valor', 'valores')} {clase}"
        f"{'s' if cuantos != 1 else ''} en «{_nombre_llano(perfil_columna['nombre'])}»"
        f" ({ejemplos}): incluido tal cual."
    )


def _categorias_comparables(
    perfiles: list[dict[str, Any]],
    dimensiones: list[str],
    cache: dict[str, Any],
) -> list[dict[str, Any]]:
    """Columnas que la ventana Comparar puede ofrecer.

    Comparar «otra categoría» no puede limitarse a la dimensión
    principal compuesta (con `cliente` principal, Sevilla frente a Cádiz no
    era alcanzable). Toda columna categórica, geográfica o
    booleana utilizable con 2–20 valores —el mismo límite que
    el filtro de categoría— viaja en el perfil con sus valores
    para que la ventana ofrezca columna y valor; la principal
    primero, para que el defecto de hoy no se mueva. El cubo
    vacío se nombra «sin <columna>», como en el desglose. Es
    dato de la salida de hoy, no configuración: no se guarda
    en la definición.
    """
    orden = {nombre: indice for indice, nombre in enumerate(dimensiones)}
    comparables: list[dict[str, Any]] = []
    for perfil in perfiles:
        if perfil["rol"] not in ("categorica", "geografica", "booleana"):
            continue
        if perfil.get("es_parte_fecha"):
            continue
        if not perfil.get("utilizable", perfil["sana"]):
            continue
        nombre = perfil["nombre"]
        valores_col = cache.get("valores", {}).get(nombre) or []
        valores = sorted({
            str(v) for v in valores_col if not es_vacio(v)
        })
        if any(es_vacio(v) for v in valores_col):
            valores.append(f"sin {_nombre_llano(nombre)}")
        if not 2 <= len(valores) <= 20:
            continue
        comparables.append({
            "columna": nombre,
            "titulo": _nombre_llano(nombre).capitalize(),
            "valores": valores,
        })
    comparables.sort(
        key=lambda c: (orden.get(c["columna"], len(orden)),))
    return comparables
