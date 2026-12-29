"""Traductores entre filas de la base interna y entidades del dominio.

Las fechas se guardan como texto ISO en UTC y vuelven como
``datetime`` conscientes de zona.
"""

import json
import math
from datetime import UTC, datetime
from typing import Any

from etlmaster.dominio.dominio import (
    CableBanco,
    Carga,
    Columna,
    ComponenteBanco,
    Conexion,
    CopiaInforme,
    DestinoCarpeta,
    Ejecucion,
    EjecucionProgramada,
    Fuente,
    Informe,
    Nodo,
    PiezaBanco,
    Programacion,
    Proyecto,
    ResultadoPaso,
    ResultadoPiezaBanco,
    Salida,
)
from etlmaster.programacion.programacion import MAX_HORAS_DIA, Horario

from .registro import detalle_registro_de_json


def _fecha_a_texto(fecha: datetime) -> str:
    """Serializa una fecha como texto ISO en UTC.

    Args:
        fecha: fecha consciente de zona (si viniera sin zona, se entiende UTC).

    Returns:
        Texto ISO 8601 en UTC.
    """
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=UTC)
    return fecha.astimezone(UTC).isoformat()


def _fecha_de_texto(texto: str) -> datetime:
    """Recupera una fecha guardada como texto ISO.

    Args:
        texto: texto ISO 8601 guardado por ``_fecha_a_texto``.

    Returns:
        Datetime consciente de zona en UTC.
    """
    fecha = datetime.fromisoformat(texto)
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=UTC)
    return fecha.astimezone(UTC)


def _columnas_a_json(columnas: tuple[Columna, ...]) -> str:
    """Serializa columnas o un esquema a JSON.

    Args:
        columnas: columnas del dominio.

    Returns:
        Texto JSON con lista de {"nombre", "tipo"}.
    """
    return json.dumps(
        [{"nombre": columna.nombre, "tipo": columna.tipo} for columna in columnas],
        ensure_ascii=False,
    )


def _columnas_de_json(texto: str) -> tuple[Columna, ...]:
    """Recupera columnas o un esquema desde JSON.

    Args:
        texto: texto JSON guardado por ``_columnas_a_json``.

    Returns:
        Tupla de Columna en el orden guardado.
    """
    return tuple(Columna(nombre=dato["nombre"], tipo=dato["tipo"]) for dato in json.loads(texto))


def _proyecto_de_fila(fila: Any) -> Proyecto:
    """Traduce una fila SQL a Proyecto.

    Args:
        fila: fila de la tabla proyectos.

    Returns:
        Proyecto del dominio.
    """
    eliminado = getattr(fila, "eliminado_en", None)
    return Proyecto(
        id=fila.id,
        nombre=fila.nombre,
        creado_en=_fecha_de_texto(fila.creado_en),
        descripcion=getattr(fila, "descripcion", "") or "",
        archivado=bool(getattr(fila, "archivado", 0)),
        eliminado_en=_fecha_de_texto(eliminado) if eliminado else None,
    )


def _fuente_de_fila(fila: Any) -> Fuente:
    """Traduce una fila SQL a Fuente.

    Args:
        fila: fila de la tabla fuentes.

    Returns:
        Fuente del dominio, con sus columnas detectadas.
    """
    return Fuente(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        nombre=fila.nombre,
        tipo_archivo=fila.tipo_archivo,
        huella_sha256=fila.huella_sha256,
        columnas=_columnas_de_json(fila.columnas_json),
        creado_en=_fecha_de_texto(fila.creado_en),
        origen=getattr(fila, "origen", None) or "archivo",
        identidad=getattr(fila, "identidad", None) or "",
        detalle=json.loads(getattr(fila, "detalle_json", None) or "{}"),
    )


def _carga_de_fila(fila: Any) -> Carga:
    """Traduce una fila SQL a Carga.

    Args:
        fila: fila de la tabla cargas.

    Returns:
        Carga del dominio.
    """
    return Carga(
        id=fila.id,
        fuente_id=fila.fuente_id,
        fecha=_fecha_de_texto(fila.fecha),
        num_filas=fila.num_filas,
        aviso_total=fila.aviso_total,
    )


def _nodo_de_fila(fila: Any) -> Nodo:
    """Traduce una fila SQL a Nodo.

    Args:
        fila: fila de la tabla nodos.

    Returns:
        Nodo del dominio, con una copia de sus parámetros.
    """
    return Nodo(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        tipo=fila.tipo,
        accion=fila.accion,
        fuente_id=fila.fuente_id,
        nombre=fila.nombre,
        parametros=json.loads(fila.parametros_json),
        x=fila.x,
        y=fila.y,
        padre_id=getattr(fila, "padre_id", None),
        nombre_propio=(
            bool(fila.nombre_propio) if getattr(fila, "nombre_propio", None) is not None else None
        ),
    )


def _conexion_de_fila(fila: Any) -> Conexion:
    """Traduce una fila SQL a Conexion.

    Args:
        fila: fila de la tabla conexiones.

    Returns:
        Conexion del dominio.
    """
    return Conexion(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        origen_id=fila.origen_id,
        destino_id=fila.destino_id,
        salida=fila.salida,
        puerto=fila.puerto,
        modo=getattr(fila, "modo", None) or "copiar",
    )


def _salida_de_fila(fila: Any) -> Salida:
    """Traduce una fila SQL a Salida.

    Args:
        fila: fila de la tabla salidas.

    Returns:
        Salida del dominio, con su esquema guardado.
    """
    return Salida(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        nodo_id=fila.nodo_id,
        nombre=fila.nombre,
        esquema=_columnas_de_json(fila.esquema_json),
        nombre_propio=(
            bool(fila.nombre_propio) if getattr(fila, "nombre_propio", None) is not None else None
        ),
        decimal_csv=getattr(fila, "decimal_csv", None) or "coma",
    )


def _informe_de_fila(fila: Any) -> Informe:
    """Traduce una fila SQL a Informe.

    Args:
        fila: fila de la tabla informes.

    Returns:
        Informe del dominio.
    """
    return Informe(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        salida_id=fila.salida_id,
        nombre=fila.nombre,
        agrupar=tuple(json.loads(fila.agrupar_json)),
        medida=fila.medida,
        campo_medida=fila.campo_medida,
        creado_en=_fecha_de_texto(fila.creado_en),
        tipo=getattr(fila, "tipo", None) or "informe",
        parametros=json.loads(getattr(fila, "parametros_json", None) or "{}"),
        pieza_id=getattr(fila, "pieza_id", None),
    )


def _copia_de_fila(fila: Any) -> CopiaInforme:
    """Traduce una fila SQL a CopiaInforme.

    Args:
        fila: fila de la tabla copias_informe.

    Returns:
        CopiaInforme del dominio (los datos congelados quedan en la tabla).
    """
    return CopiaInforme(
        id=fila.id,
        informe_id=fila.informe_id,
        fecha=_fecha_de_texto(fila.fecha),
        destino=fila.destino,
        formato=fila.formato,
        proyecto_id=getattr(fila, "proyecto_id", None),
        informe_nombre=getattr(fila, "informe_nombre", None),
    )


def _codificar_valor(valor: Any) -> Any:
    """Codifica un valor de celda para guardarlo en JSON sin perderlo.

    Los flotantes no finitos (una fila de error puede traerlos tal cual)
    no caben en JSON estricto: viajan marcados y vuelven como flotante.
    """
    if isinstance(valor, float) and not math.isfinite(valor):
        return {"__numero_no_finito__": str(valor)}
    if isinstance(valor, dict):
        return {clave: _codificar_valor(dato) for clave, dato in valor.items()}
    if isinstance(valor, list | tuple):
        return [_codificar_valor(dato) for dato in valor]
    return valor


def _decodificar_valor(valor: Any) -> Any:
    """Recupera un valor guardado con ``_codificar_valor``."""
    if type(valor) is dict:
        if set(valor) == {"__numero_no_finito__"}:
            return float(valor["__numero_no_finito__"])
        return {clave: _decodificar_valor(dato) for clave, dato in valor.items()}
    if type(valor) is list:
        return [_decodificar_valor(dato) for dato in valor]
    return valor


def _fila_a_json(fila: dict, columnas: list[str] | None = None) -> str:
    """Serializa una fila sin repetir los nombres de columna.

    Si las claves de la fila son exactamente ``columnas`` (el caso de
    casi todas las filas cargadas y de resultado), se guarda solo la
    lista de valores en ese orden: los nombres ya viven una vez en el
    esquema de la fuente o del paso. Con 100.000 filas por paso eso
    recorta el almacén y el tiempo de guardar/cargar de forma notable.
    Cualquier otra forma (claves extra o ausentes) se guarda como dict
    compacto, y al leer se distingue por el tipo JSON (lista o dict),
    así que lo guardado por versiones anteriores se sigue leyendo.
    """
    if columnas is not None and list(fila) == columnas:
        valores = [fila[nombre] for nombre in columnas]
        # Camino rápido: casi ninguna celda necesita marca especial.
        if any(
            type(valor) in (dict, list) or (type(valor) is float and not math.isfinite(valor))
            for valor in valores
        ):
            valores = [_codificar_valor(valor) for valor in valores]
        return json.dumps(valores, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(_codificar_valor(fila), ensure_ascii=False, separators=(",", ":"))


def _fila_de_json(texto: str, columnas: list[str] | None = None) -> dict:
    """Recupera una fila guardada con ``_fila_a_json`` o como dict."""
    datos = json.loads(texto)
    if type(datos) is list and columnas is not None:
        # Camino caliente 100k: la celda simple no pasa por la
        # decodificación de marcas especiales.
        return {
            nombre: valor
            if valor is None or type(valor) in (str, int, float, bool)
            else _decodificar_valor(valor)
            for nombre, valor in zip(columnas, datos, strict=False)
        }
    return _decodificar_valor(datos)


def _ejecucion_de_fila(fila: Any) -> Ejecucion:
    """Traduce una fila SQL a Ejecucion."""
    return Ejecucion(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        estado=fila.estado,
        iniciada_en=_fecha_de_texto(fila.iniciada_en),
        terminada_en=_fecha_de_texto(fila.terminada_en) if fila.terminada_en else None,
        duracion_ms=fila.duracion_ms or 0,
        resumen=json.loads(fila.resumen_json or "{}"),
        registro=tuple(json.loads(fila.registro_json or "[]")),
    )


def _resultado_paso_de_fila(
    fila: Any, filas: tuple, filas_error: tuple, detalle_descartadas: tuple = ()
) -> ResultadoPaso:
    """Traduce una fila SQL y sus filas guardadas a ResultadoPaso."""
    return ResultadoPaso(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        ejecucion_id=fila.ejecucion_id,
        nodo_id=fila.nodo_id,
        salida_id=fila.salida_id,
        huella=fila.huella,
        componentes=json.loads(fila.componentes_json or "{}"),
        estado=fila.estado,
        columnas=_columnas_de_json(fila.columnas_json),
        creado_en=_fecha_de_texto(fila.creado_en),
        filas=filas,
        filas_error=filas_error,
        filas_entrada=fila.filas_entrada or 0,
        filas_salida=fila.filas_salida or 0,
        total_filas_error=fila.total_filas_error or 0,
        errores_previos=fila.errores_previos or 0,
        descartadas=fila.descartadas or 0,
        detalle_descartadas=detalle_descartadas,
        avisos=tuple(json.loads(fila.avisos_json or "[]")),
        completo=bool(fila.completo),
        bytes_guardados=fila.bytes_guardados or 0,
        duracion_ms=fila.duracion_ms or 0,
        reutilizado=bool(fila.reutilizado),
    )


def _pieza_banco_de_fila(fila: Any) -> PiezaBanco:
    """Traduce una fila SQL a PiezaBanco."""
    return PiezaBanco(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        tipo=fila.tipo,
        nombre=fila.nombre,
        parametros=json.loads(fila.parametros_json or "{}"),
        x=fila.x,
        y=fila.y,
    )


def _cable_banco_de_fila(fila: Any) -> CableBanco:
    """Traduce una fila SQL a CableBanco."""
    return CableBanco(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        origen_id=fila.origen_id,
        destino_id=fila.destino_id,
        puerto_origen=fila.puerto_origen,
        puerto_destino=fila.puerto_destino,
        salida=getattr(fila, "salida", None) or "correcta",
        modo=getattr(fila, "modo", None) or "copiar",
    )


def _resultado_pieza_de_fila(fila: Any) -> ResultadoPiezaBanco:
    """Traduce una fila SQL a ResultadoPiezaBanco."""
    return ResultadoPiezaBanco(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        pieza_id=fila.pieza_id,
        huella=fila.huella,
        estado=fila.estado,
        datos=json.loads(fila.datos_json or "{}"),
        creado_en=_fecha_de_texto(fila.creado_en),
    )


def _componente_banco_de_fila(fila: Any) -> ComponenteBanco:
    """Traduce una fila SQL a ComponenteBanco."""
    return ComponenteBanco(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        nombre=fila.nombre,
        definicion=json.loads(fila.definicion_json or "{}"),
        creado_en=_fecha_de_texto(fila.creado_en),
    )


def _horas_de_fila(fila: Any) -> tuple[tuple[int, int], ...]:
    """Horas guardadas de una programación; antigua, solo la suya.

    Sin ``horas_json`` vale la única hora de
    siempre. Si viniera ilegible, manda también esa primera hora
    guardada en hora/minuto: listar no se tumba por una lista rota.
    Ilegible es también una hora fuera de rango (``99:99``, ``07:60``,
    negativa) o más horas distintas que el tope declarado: se valida
    aquí, antes de construir el ``Horario``, para que su rechazo no
    salga fuera y tumbe el listado o la revisión entera.
    """
    crudo = getattr(fila, "horas_json", None)
    if crudo:
        try:
            textos = json.loads(crudo)
            if not isinstance(textos, list) or not textos:
                raise ValueError("horas_json no es una lista de horas")
            pares = []
            for texto in textos:
                if not isinstance(texto, str):
                    raise ValueError("cada hora guardada debe ser texto HH:MM")
                partes = texto.split(":")
                if len(partes) != 2:
                    raise ValueError("cada hora guardada debe ser HH:MM")
                hora, minuto = int(partes[0]), int(partes[1])
                if not (0 <= hora <= 23 and 0 <= minuto <= 59):
                    raise ValueError("hora guardada fuera de rango")
                pares.append((hora, minuto))
            if len(set(pares)) > MAX_HORAS_DIA:
                raise ValueError("más horas guardadas que el tope declarado")
            return tuple(pares)
        except (ValueError, TypeError, IndexError, AttributeError):
            pass
    return ((fila.hora, fila.minuto),)


def _destino_de_fila(fila: Any) -> DestinoCarpeta | None:
    """Destino carpeta guardado, o ``None`` si no se declaró.

    Un destino a medias o con formato inventado (editado a mano)
    no se interpreta a medias: ``DestinoCarpeta`` lo rechaza y la
    fila queda ilegible declarada, sin bloquear a las demás.
    """
    carpeta = getattr(fila, "destino_carpeta", None)
    salida_id = getattr(fila, "destino_salida_id", None)
    formato = getattr(fila, "destino_formato", None)
    personales = getattr(fila, "destino_personales", None)
    if carpeta is None and salida_id is None and formato is None \
            and personales is None:
        return None
    return DestinoCarpeta(
        carpeta=carpeta or "",
        salida_id=salida_id or "",
        formato=formato or "",
        incluir_personales=bool(personales),
        decimal_csv=getattr(fila, "destino_decimal_csv", None) or "coma",
    )


def _programacion_de_fila(fila: Any) -> Programacion:
    """Traduce una fila SQL a Programacion."""
    return Programacion(
        id=fila.id,
        proyecto_id=fila.proyecto_id,
        nombre=fila.nombre,
        horario=Horario(
            frecuencia=fila.frecuencia,
            hora=fila.hora,
            minuto=fila.minuto,
            dia_semana=fila.dia_semana,
            dia_mes=fila.dia_mes,
            horas=_horas_de_fila(fila),
        ),
        activa=bool(fila.activa),
        creada_en=_fecha_de_texto(fila.creada_en),
        proxima_en=_fecha_de_texto(fila.proxima_en) if fila.proxima_en else None,
        ultima_en=_fecha_de_texto(fila.ultima_en) if fila.ultima_en else None,
        destino=_destino_de_fila(fila),
        destino_version=getattr(fila, "destino_version", None) or 0,
    )


def _programaciones_de_filas(
        filas: Any) -> tuple[list[Programacion], list[dict]]:
    """Traduce filas saltando las ilegibles, declaradas aparte.

    Una fila corrupta o editada a mano más allá de la lista de
    horas (frecuencia inventada, hora fuera de rango, fecha que no
    se lee…) no tumba el listado ni deja sin ejecutar a las demás
    del mismo proyecto: se salta y se devuelve declarada con su id
    y su nombre si se lee, para poder enseñarla y borrarla. La
    fila no se toca ni se borra sola.
    """
    legibles: list[Programacion] = []
    ilegibles: list[dict] = []
    for fila in filas:
        try:
            legibles.append(_programacion_de_fila(fila))
        except (ValueError, TypeError, AttributeError):
            nombre = getattr(fila, "nombre", None)
            ilegibles.append({
                "id": str(getattr(fila, "id", "")),
                "nombre": (
                    nombre if isinstance(nombre, str) and nombre.strip()
                    else "Programación sin nombre legible"),
            })
    return legibles, ilegibles


def _ejecucion_programada_de_fila(fila: Any) -> EjecucionProgramada:
    """Traduce una fila SQL a EjecucionProgramada."""
    return EjecucionProgramada(
        id=fila.id,
        programacion_id=fila.programacion_id,
        proyecto_id=fila.proyecto_id,
        origen=fila.origen,
        prevista_para=_fecha_de_texto(fila.prevista_para),
        estado=fila.estado,
        iniciada_en=_fecha_de_texto(fila.iniciada_en) if fila.iniciada_en else None,
        terminada_en=_fecha_de_texto(fila.terminada_en) if fila.terminada_en else None,
        resumen=fila.resumen or "",
        error=fila.error or "",
        destino_archivo=getattr(fila, "destino_archivo", None) or None,
        destino_error=getattr(fila, "destino_error", None) or None,
        destino_version=getattr(fila, "destino_version", None),
    )




def _panel_dashboard_de_fila(fila: Any) -> dict:
    """Fila de dashboard_paneles a dict con definición y fechas."""
    return {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "nombre": fila.nombre,
        "definicion": json.loads(fila.definicion_json),
        "orden": fila.orden,
        "creado_en": _fecha_de_texto(fila.creado_en),
        "actualizado_en": _fecha_de_texto(fila.actualizado_en),
    }


def _regla_aviso_de_fila(fila: Any) -> dict:
    """Fila de dashboard_reglas_aviso a dict; corrupta declarada.

    Un documento que no se entiende no tumba el listado: vuelve marcado ``corrupta`` sin enseñar
    el texto crudo,
    que podría llevar valores personales dentro.
    """
    base = {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "panel_id": fila.panel_id,
        "salida_id": fila.salida_id,
        "estado": fila.estado,
        "urgencia": fila.urgencia,
        "version_esquema": fila.version_esquema,
        "creada_en": _fecha_de_texto(fila.creada_en),
        "actualizada_en": _fecha_de_texto(fila.actualizada_en),
        "orden": fila.orden,
    }
    try:
        regla = json.loads(fila.regla_json)
    except (ValueError, TypeError):
        return {**base, "regla": None, "corrupta": True}
    if not isinstance(regla, dict):
        return {**base, "regla": None, "corrupta": True}
    return {**base, "regla": regla, "corrupta": False}


def _episodio_aviso_de_fila(fila: Any) -> dict:
    """Fila de episodio a dict; detalle corrupto declarado, no crudo."""
    try:
        detalle = json.loads(fila.detalle_json or "{}")
    except (ValueError, TypeError):
        detalle = {}
    if not isinstance(detalle, dict):
        detalle = {}
    return {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "regla_id": fila.regla_id,
        "clave": fila.clave,
        "tipo": fila.tipo,
        "estado": fila.estado,
        "nivel": fila.nivel,
        "urgencia": fila.urgencia,
        "cifra": fila.cifra,
        "umbral": fila.umbral,
        "desde_clave": fila.desde_clave,
        "desde_etiqueta": fila.desde_etiqueta,
        "periodo_clave": fila.periodo_clave,
        "periodo_etiqueta": fila.periodo_etiqueta,
        "abierta_en": _fecha_de_texto(fila.abierta_en),
        "ultima_comprobacion_en": _fecha_de_texto(
            fila.ultima_comprobacion_en),
        "resuelta_en": (
            _fecha_de_texto(fila.resuelta_en) if fila.resuelta_en else None),
        "cifra_resolucion": fila.cifra_resolucion,
        "anterior_id": fila.anterior_id,
        "detalle": detalle,
        "version_esquema": fila.version_esquema,
        "orden": fila.orden,
    }


def _comprobacion_aviso_de_fila(fila: Any) -> dict:
    """Fila de comprobación de regla a dict con su fecha real."""
    try:
        detalle = json.loads(fila.detalle_json or "{}")
    except (ValueError, TypeError):
        detalle = {}
    return {
        "regla_id": fila.regla_id,
        "proyecto_id": fila.proyecto_id,
        "comprobada_en": _fecha_de_texto(fila.comprobada_en),
        "resultado": fila.resultado,
        "motivo": fila.motivo or "",
        "detalle": detalle if isinstance(detalle, dict) else {},
    }

def _preferencia_aviso_de_fila(fila: Any) -> dict:
    """Preferencia de silencio guardada; corrupta declarada, no cruda."""
    silencio = None
    corrupta = False
    if fila.silencio_json:
        try:
            silencio = json.loads(fila.silencio_json)
        except (ValueError, TypeError):
            corrupta = True
        if not corrupta and not isinstance(silencio, dict):
            corrupta = True
            silencio = None
    return {
        "proyecto_id": fila.proyecto_id,
        "silencio": silencio,
        "corrupta": corrupta,
        "actualizada_en": _fecha_de_texto(fila.actualizada_en),
    }


def _resumen_aviso_de_fila(fila: Any) -> dict:
    """Resumen diario guardado; contenido corrupto declarado vacío."""
    try:
        contenido = json.loads(fila.contenido_json or "{}")
    except (ValueError, TypeError):
        contenido = {}
    if not isinstance(contenido, dict):
        contenido = {}
    return {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "dia": fila.dia,
        "tramo_desde": (
            _fecha_de_texto(fila.tramo_desde) if fila.tramo_desde else None),
        "tramo_hasta": _fecha_de_texto(fila.tramo_hasta),
        "compuesto_en": _fecha_de_texto(fila.compuesto_en),
        "visto_en": (
            _fecha_de_texto(fila.visto_en) if fila.visto_en else None),
        "contenido": contenido,
        "version_esquema": fila.version_esquema,
    }


def _registro_aviso_de_fila(fila: Any) -> dict:
    """Evento del registro de avisos; detalle corrupto declarado."""
    try:
        detalle = json.loads(fila.detalle_json or "{}")
    except (ValueError, TypeError):
        detalle = {}
    if not isinstance(detalle, dict):
        detalle = {}
    return {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "regla_id": fila.regla_id,
        "episodio_id": fila.episodio_id,
        "tipo": fila.tipo,
        "fecha": _fecha_de_texto(fila.fecha),
        "quien": fila.quien,
        "texto": fila.texto,
        "detalle": detalle,
    }


def _hecho_registro_de_fila(fila: Any) -> dict:
    """Hecho del registro tal cual; lo corrupto se declara, no tumba.

    Fecha que no se entiende viaja como ``None`` y detalle que no
    es JSON objeto como ``{}`` marcado corrupto: el servicio
    enseña el hecho como aviso en su hueco, sin enseñar
    su texto crudo, y el resto se lee entero.
    """
    detalle, detalle_corrupto = detalle_registro_de_json(
        fila.detalle_json)
    try:
        fecha = _fecha_de_texto(fila.fecha)
    except (ValueError, TypeError, AttributeError):
        fecha = None
    return {
        "id": fila.id,
        "fecha": fecha,
        "actor_tipo": fila.actor_tipo,
        "actor_cuenta_id": fila.actor_cuenta_id,
        "actor_correo": fila.actor_correo,
        "actor_rol": fila.actor_rol,
        "tipo": fila.tipo,
        "texto": fila.texto,
        "proyecto_id": fila.proyecto_id,
        "panel_id": fila.panel_id,
        "objetivo_correo": fila.objetivo_correo,
        "resultado": fila.resultado,
        "detalle": detalle,
        "detalle_corrupto": detalle_corrupto,
    }


def _foto_panel_de_fila(fila: Any) -> dict:
    """Fila de dashboard_fotos_panel a dict con sus tres documentos."""
    return {
        "id": fila.id,
        "panel_id": fila.panel_id,
        "proyecto_id": fila.proyecto_id,
        "disparador": fila.disparador,
        "clave_periodo": fila.clave_periodo,
        "granularidad": fila.granularidad,
        "periodo_etiqueta": fila.periodo_etiqueta,
        "tomada_en": _fecha_de_texto(fila.tomada_en),
        "definicion": json.loads(fila.definicion_json),
        "agregados": json.loads(fila.agregados_json),
        "procedencia": json.loads(fila.procedencia_json),
        "version_esquema": fila.version_esquema,
        "tamano_bytes": fila.tamano_bytes,
        "orden": fila.orden,
    }


def _marca_personal_de_fila(fila: Any) -> dict:
    """Marca guardada tal cual, sin juzgarla aqui.

    Fecha y creada_en viajan en crudo: si una marca corrupta trae
    una fecha que no se entiende, el servicio la declara y tapa;
    traducirla aqui con _fecha_de_texto tumbaria el listado.
    """
    return {
        "id": fila.id,
        "proyecto_id": fila.proyecto_id,
        "nombre": fila.nombre,
        "nombre_normalizado": fila.nombre_normalizado,
        "estado": fila.estado,
        "origen": fila.origen,
        "fecha": fila.fecha,
        "creada_en": fila.creada_en,
        "version_esquema": fila.version_esquema,
    }


