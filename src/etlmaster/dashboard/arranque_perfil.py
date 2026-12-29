"""Perfilado de la salida para el arranque del Dashboard.

Rol de cada columna, dimensiones que explican la medida y filas del
periodo elegido con su anterior comparable.
"""

import math
import re
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any

from etlmaster.dominio.tipos import encaja, es_vacio

from .arranque_base import (
    _DIMENSION_NOMBRES,
    _DINERO,
    _DINERO_FUERTE,
    _GEO,
    _TEMPORAL_NOMBRES,
    _TEXTO_LIBRE_NOMBRES,
    _VOLUMEN,
    _VOLUMEN_FUERTE,
    _agregacion_columna,
    _booleano,
    _cache_de,
    _categorias_comparables,
    _clave_periodo,
    _contiene,
    _direccion_booleana,
    _es_nombre_id,
    _es_parte_fecha,
    _extremos_columna,
    _fecha,
    _granularidad,
    _granularidad_comparacion,
    _guardar_cache,
    _imposible_rapido,
    _nombre_llano,
    _normalizar,
    _numero,
    _periodo_anterior,
    _siguiente_periodo,
)


def perfilar_salida(salida: dict[str, Any]) -> dict[str, Any]:
    """Perfila una salida final: forma de columnas, no valores sueltos.

    Args:
        salida: dict con id, nombre, columnas [{nombre, tipo}], filas
            guardadas, num_filas exacto, completo, estado_datos.

    Returns:
        Perfil con rol y cardinalidad por columna, rango y
        granularidad del tiempo, medida principal, dimensión que más
        explica, segunda dimensión, salud mínima y volumen. Una
        columna temporal rota se declara en ``temporal_rota``: no se
        propone sobre ella, pero tampoco se cuenta como inexistente.
    """
    columnas = salida.get("columnas") or []
    filas = salida.get("filas") or []
    total = int(salida.get("num_filas") or len(filas))
    perfiles: list[dict[str, Any]] = []
    # Parseado una sola vez por columna: calcular las piezas
    # reutiliza fechas, números y booleanos desde la caché del perfil.
    cache: dict[str, Any] = {"valores": {}, "fechas": {}, "numeros": {}, "booleanos": {}}
    for columna in columnas:
        nombre = str(columna["nombre"])
        tipo = str(columna["tipo"])
        norm = _normalizar(nombre)
        valores = [fila.get(nombre) for fila in filas]
        cache["valores"][nombre] = valores
        presentes = [v for v in valores if not es_vacio(v)]
        vacios = len(valores) - len(presentes)
        distintos = len(
            {v if isinstance(v, str | int | float | bool) else repr(v) for v in presentes}
        )
        imposibles = 0
        if tipo in ("fecha", "fecha_hora", "hora"):
            # Fechas parseadas una sola vez y reutilizadas abajo:
            # antes se parseaban para imposibles y otra vez para
            # el rango, 200k parseos con 100k filas.
            memo_fecha: dict[Any, Any] = {}
            fechas_col: list[Any] = []
            for v in valores:
                clave_memo = v if isinstance(v, str | int | float | bool | date) else repr(v)
                if clave_memo not in memo_fecha:
                    memo_fecha[clave_memo] = _fecha(v, tipo)
                fechas_col.append(memo_fecha[clave_memo])
            cache["fechas"][nombre] = fechas_col
            imposibles = sum(
                1 for v, f in zip(valores, fechas_col, strict=True)
                if not es_vacio(v) and f is None
            )
        elif tipo != "texto":
            # Por valores distintos ponderados, no por fila.
            conteo: Counter = Counter()
            for v in presentes:
                conteo[v if isinstance(v, str | int | float | bool) else repr(v)] += 1
            ejemplo_por_clave = {}
            for v in presentes:
                ejemplo_por_clave.setdefault(
                    v if isinstance(v, str | int | float | bool) else repr(v), v)
            for clave_conteo, cuantos in conteo.items():
                v = ejemplo_por_clave[clave_conteo]
                rapido = _imposible_rapido(v, tipo)
                if rapido is None:
                    rapido = not encaja(v, tipo)
                imposibles += cuantos if rapido else 0
        rol = _rol_columna(norm, tipo, distintos, len(presentes), presentes,
                           total=len(valores))
        if tipo == "texto" and presentes:
            # El nombre promete y el tipo no: «fecha» con
            # «no-es-fecha0» e «importe» con «tampoco0» no son texto
            # sano ni un identificador que contar; son la columna
            # temporal y la medida rotas, y la alerta lo dice en
            # rojo en vez de dar verde.
            partes_nombre = set(norm.split("_"))
            if partes_nombre & set(_TEMPORAL_NOMBRES):
                buenas = sum(1 for v in presentes if _fecha(v, "fecha_hora"))
                rol = "temporal"
                imposibles = len(presentes) - buenas
            elif _contiene(norm, _DINERO_FUERTE) or _contiene(norm, _VOLUMEN_FUERTE):
                # Nombre fuerte de medida («importe», «cantidad»):
                # si los valores no son números, está rota. Nombre
                # débil («venta» = tienda/web, «clientes» = nombres)
                # puede ser dimensión y no se fuerza a medida.
                buenas = sum(1 for v in presentes if _numero(v, "numero") is not None)
                rol = "numerica"
                imposibles = len(presentes) - buenas
        # Utilizable != sana: utilizable es
        # «se puede calcular sobre las filas que llegaron» y decide
        # medida/temporal/propuestas; sana es salud completa y cae
        # si la columna trae filas descartadas atribuidas, aunque
        # las que llegaron estén limpias (fecha/importe con 26/80
        # descartadas figuraban sanas).
        utilizable = bool(presentes) and (
            rol == "texto"
            or (
                vacios * 2 < len(valores)
                if rol in ("categorica", "geografica")
                else vacios * 2 <= len(valores)
            )
        ) and imposibles == 0
        descartadas_columna = int(
            (salida.get("columnas_con_descartes") or {}).get(nombre) or 0)
        perfil: dict[str, Any] = {
            "nombre": nombre,
            "tipo": tipo,
            "rol": rol,
            "cardinalidad": distintos,
            "vacios": vacios,
            "pct_vacios": round(100 * vacios / len(valores), 1) if valores else 0.0,
            "imposibles": imposibles,
            # Salud mínima: no se propone sobre columnas rotas.
            # Una dimensión exactamente mitad vacía ya no es sana
            # No manda como desglose.
            # La medida al 50 % sí se propone con su alerta de
            # huecos: sin ella no habría «Sin datos» que declarar
            # cuando el último periodo viene vacío.
            # Texto libre opcional vacío no es columna rota: va a
            # detalle y no manda ninguna pieza.
            "utilizable": utilizable,
            "sana": utilizable and not descartadas_columna,
            "descartadas": descartadas_columna,
            "extremos": {"cuantos": 0, "ejemplos": [], "imposibles": 0,
                         "valores": [], "valores_imposibles": []},
            # Dinero/volumen solo si es medida numérica: id_venta
            # es un identificador que se cuenta, no dinero que se
            # suma, aunque el nombre contenga «venta».
            "es_dinero": rol == "numerica" and _contiene(norm, _DINERO),
            "es_volumen": rol == "numerica" and _contiene(norm, _VOLUMEN),
            # Medida que se puede sumar: un porcentaje se
            # promedia, no se suma; id y año ya no son numéricas.
            # Medida de verdad solo si además es sana: la rota
            # (80 % huecos) no se marca medida ni se suma
            
            "es_medida": utilizable and rol == "numerica"
            and _agregacion_columna(norm, tipo, rol) == "suma",
            "agregacion": _agregacion_columna(norm, tipo, rol),
            "es_parte_fecha": _es_parte_fecha(norm),
            "coordenada": None,
            "direccion": _direccion_booleana(norm) if rol == "booleana" else None,
            "nombre_llano": _nombre_llano(nombre),
            "escala_porcentaje": 1,
        }
        if rol == "temporal":
            fechas = cache["fechas"].get(nombre) or [_fecha(v, tipo) for v in valores]
            cache["fechas"][nombre] = fechas
            buenas = [f for f in fechas if f]
            if buenas:
                desde, hasta = min(buenas), max(buenas)
                perfil["desde"] = desde.isoformat()
                perfil["hasta"] = hasta.isoformat()
                # Cubeta no más fina que el ritmo de los datos:
                # fechas mensuales en 5 meses van por meses, no
                # por semanas con huecos inventados entre medias.
                granularidad = _granularidad(desde, hasta, tipo)
                distintas = sorted(set(buenas))
                ritmo = None
                # También con solo 2 fechas: dos
                # fotos mensuales a 31 días no son grano diario con
                # 30 huecos y 2 puntos; el intervalo manda.
                if len(distintas) >= 2 and tipo != "hora":
                    intervalos = sorted(
                        (b - a).total_seconds() / 86400
                        for a, b in zip(distintas, distintas[1:], strict=False)
                    )
                    mediana = intervalos[len(intervalos) // 2]
                    ritmo = (
                        "mes"
                        if mediana >= 25
                        else "semana"
                        if mediana >= 6
                        else "dia"
                        if mediana >= 1
                        else "hora"
                    )
                    orden = ["hora", "dia", "semana", "mes", "ano"]
                    if orden.index(ritmo) > orden.index(granularidad):
                        granularidad = ritmo
                    # Datos por horas:
                    # 10 días a 3 filas por hora no son 10 puntos
                    # diarios; la canónica dice día por horas y el
                    # ritmo horario manda si las cubetas caben
                    # (≤31 días). Más rango: por día, y el patrón
                    # horario vive en el mapa de calor propuesto.
                    if ritmo == "hora" and (hasta - desde).days <= 31:
                        granularidad = "hora"
                perfil["granularidad"] = granularidad
                granularidad_comparacion = _granularidad_comparacion(desde, hasta, tipo)
                if ritmo is not None:
                    orden = ["hora", "dia", "semana", "mes", "ano"]
                    # La comparación tampoco es más fina que el ritmo:
                    # fotos mensuales se comparan mes a mes, no semana
                    # a semana contra una semana vacía inventada.
                    if orden.index(ritmo) > orden.index(granularidad_comparacion):
                        granularidad_comparacion = ritmo
                # Foto periódica cerrada:
                # una sola fecha distinta por periodo al ritmo de
                # los datos (el 15 de cada mes) es la foto del mes:
                # se compara a ese ritmo —también con 60 meses, no
                # por año— y no es un periodo incompleto que tape
                # una caída real.
                foto_periodica = False
                if ritmo in ("mes", "ano"):
                    fechas_ritmo: dict[str, set] = {}
                    for momento in buenas:
                        clave_r = _clave_periodo(momento, ritmo)[0]
                        fechas_ritmo.setdefault(clave_r, set()).add(momento.date())
                    # Mismo día del mes (o del año): un último periodo
                    # que empieza el día 1 tras fotos del 28 es un
                    # periodo parcial de verdad, no la foto.
                    dias = {
                        (f.month, f.day) if ritmo == "ano" else f.day
                        for fechas in fechas_ritmo.values()
                        for f in fechas
                    }
                    foto_periodica = bool(
                        len(fechas_ritmo) >= 2
                        and len(dias) == 1
                        and all(len(fechas) <= 1 for fechas in fechas_ritmo.values())
                    )
                    if foto_periodica:
                        granularidad_comparacion = ritmo
                # Con ritmo horario y rango corto se compara día
                # contra día (equivalente si el día va incompleto),
                # no semana contra una semana recortada por el
                # inicio de los datos.
                if ritmo == "hora" and (hasta - desde).days <= 31:
                    granularidad_comparacion = "dia"
                perfil["granularidad_comparacion"] = granularidad_comparacion
                perfil["foto_periodica"] = foto_periodica
                # Cubetas de la tendencia (semana por días, día por
                # horas): la tendencia existe si hay dos puntos,
                # aunque la comparación sea de un solo periodo.
                perfil["puntos_tendencia"] = len(
                    {_clave_periodo(f, perfil["granularidad"])[0] for f in buenas}
                )
        if rol == "numerica" or perfil["agregacion"] == "anio":
            numeros = [_numero(v, tipo) for v in valores]
            cache["numeros"][nombre] = numeros
            buenos = [n for n in numeros if n is not None]
            perfil["negativos"] = sum(1 for n in buenos if n < 0)
            if buenos:
                perfil["minimo"] = min(buenos)
                perfil["maximo"] = max(buenos)
                if (
                    perfil["agregacion"] == "porcentaje"
                    and tipo != "porcentaje"
                    and min(buenos) >= 0
                    and max(buenos) <= 1
                ):
                    # pct_descuento 0,15 es el 15 %: fracción, no
                    # 0,15 %. En tipo porcentaje ya van los puntos.
                    perfil["escala_porcentaje"] = 100
                # Coordenada candidata: nombre
                # latitud/longitud y valores dentro del rango real;
                # solo manda si el par completo existe (abajo), para
                # no robar una «longitud» de pieza sin su latitud.
                partes_coord = set(norm.split("_"))
                if partes_coord & {"latitud", "lat"} and -90 <= min(buenos) and max(buenos) <= 90:
                    perfil["coordenada"] = "latitud"
                elif partes_coord & {"longitud", "lon", "lng", "long"} and -180 <= min(buenos) and max(buenos) <= 180:
                    perfil["coordenada"] = "longitud"
                if perfil["es_medida"]:
                    perfil["suma"] = sum(buenos)
                perfil["extremos"] = _extremos_columna(norm, tipo, buenos)
        if rol == "booleana":
            booleanos = [_booleano(v) for v in valores]
            cache["booleanos"][nombre] = booleanos
            buenos_b = [b for b in booleanos if b is not None]
            if buenos_b:
                perfil["pct_si"] = round(100 * sum(buenos_b) / len(buenos_b), 1)
        perfiles.append(perfil)
    # Par latitud/longitud sano: es geografía, no medida que se
    # suma ni dispersión contra importe.
    _coords = {p["coordenada"] for p in perfiles if p.get("coordenada") and p.get("utilizable", p["sana"])}
    if {"latitud", "longitud"} <= _coords:
        for _p in perfiles:
            if _p.get("coordenada"):
                _p["es_medida"] = False
                _p["es_dinero"] = False
                _p["es_volumen"] = False
                _p["agregacion"] = "media"  # una coordenada no se suma
                _p["coordenada_par"] = True
                _p.pop("suma", None)
    # Filas duplicadas exactas: cuentan en todas las
    # cifras; se cuentan aquí una vez, O(n), para avisar sin
    # excluir ninguna.
    nombres_columnas = [str(c["nombre"]) for c in columnas]
    columnas_valores = [cache["valores"].get(n) or [None] * len(filas)
                        for n in nombres_columnas]
    try:
        claves_fila = Counter(zip(*columnas_valores, strict=True)) if filas else Counter()
    except TypeError:
        claves_fila = Counter(
            tuple(repr(v) if isinstance(v, list | dict) else v for v in fila_t)
            for fila_t in zip(*columnas_valores, strict=True)
        )
    duplicadas = sum(cuantas - 1 for cuantas in claves_fila.values() if cuantas > 1)
    medida = _medida_principal(perfiles)
    dimensiones = _dimensiones_que_explican(perfiles, filas, medida, cache)
    temporal = next((p for p in perfiles if p["rol"] == "temporal" and p.get("utilizable", p["sana"])), None)
    # Temporal presente pero enferma: se declara rota con su
    # motivo; sin filtro ni tendencia, pero nunca «sin columna».
    temporal_rota = None
    if temporal is None:
        rota = next((p for p in perfiles if p["rol"] == "temporal"), None)
        if rota is not None:
            temporal_rota = {
                "nombre": rota["nombre"],
                "pct_vacios": rota["pct_vacios"],
                "imposibles": rota["imposibles"],
            }
    periodos: list[dict[str, str]] = []
    if temporal:
        vistos: dict[str, str] = {}
        for momento in set(cache["fechas"].get(temporal["nombre"]) or []):
            if momento is None:
                continue
            clave, etiqueta_p, _ = _clave_periodo(
                momento, temporal.get("granularidad_comparacion") or "mes"
            )
            vistos.setdefault(clave, etiqueta_p)
        periodos = [{"valor": clave, "etiqueta": vistos[clave]} for clave in sorted(vistos)]
    # Sin medida sumable manda la media de dinero (precio medio)
    # antes que un porcentaje: el indicador principal sigue
    # siendo la cifra de negocio y el% entra de tercero.
    candidatas_media = [
        p for p in perfiles
        if p["rol"] == "numerica" and p["agregacion"] in ("media", "porcentaje")
        and p.get("utilizable", p["sana"]) and not p.get("coordenada_par")
    ]
    medida_media = next(
        (p["nombre"] for p in candidatas_media if p.get("es_dinero")),
        candidatas_media[0]["nombre"] if candidatas_media else None,
    )
    perfil_salida = {
        "salida_id": salida.get("id"),
        "nombre": salida.get("nombre") or "Salida",
        "columnas": perfiles,
        "num_filas": total,
        "filas_entrada": int(salida.get("filas_entrada") or total),
        "descartadas": int(salida.get("descartadas") or 0),
        "filas_guardadas": len(filas),
        "completo": bool(salida.get("completo", True)),
        # Muestra cargada por límite (salida entera guardada,
        # solo viaja la muestra): panel completo con cifras de
        # muestra declaradas, no el armazón reducido de la muestra
        # guardada del almacén.
        "muestra_limite": bool(salida.get("_muestra_cargada")),
        "estado_datos": salida.get("estado_datos") or {},
        "fuentes_alimentadoras": [
            {clave: valor for clave, valor in f.items() if clave != "id"}
            for f in salida.get("fuentes_alimentadoras") or []
            if isinstance(f, dict)
        ],
        # Retención de cargas vigente, para declararla en el
        # panel de fuentes (0 = se conservan todas).
        "retencion_cargas": int(salida.get("retencion_cargas") or 0),
        "temporal": temporal["nombre"] if temporal else None,
        "temporal_rota": temporal_rota,
        "periodos": periodos,
        "rango_tiempo": (
            {
                "desde": temporal.get("desde"),
                "hasta": temporal.get("hasta"),
                "granularidad": temporal.get("granularidad"),
                "granularidad_comparacion": temporal.get("granularidad_comparacion"),
                "puntos_tendencia": temporal.get("puntos_tendencia") or 0,
                "foto_periodica": bool(temporal.get("foto_periodica")),
                "tipo_temporal": temporal.get("tipo"),
            }
            if temporal
            else None
        ),
        "medida_principal": medida,
        "medida_media": medida_media,
        "dimension_explica": dimensiones[0] if dimensiones else None,
        "segunda_dimension": dimensiones[1] if len(dimensiones) > 1 else None,
        "dimensiones": dimensiones,
        "categorias_comparables": _categorias_comparables(
            perfiles, dimensiones, cache),
        "volumen": "pocas" if total <= 50 else "muchas",
        "duplicadas": duplicadas,
    }
    _guardar_cache(perfil_salida, cache)
    return perfil_salida


def _texto_temporal_rota(perfil: dict) -> str | None:
    """«columna temporal «fecha» rota (60 % vacía)» o None si no hay."""
    rota = perfil.get("temporal_rota")
    if not rota:
        return None
    motivos = []
    if rota.get("pct_vacios"):
        motivos.append(f"{rota['pct_vacios']:.0f} % vacía")
    if rota.get("imposibles"):
        motivos.append(f"{rota['imposibles']} valores imposibles")
    detalle = f" ({', '.join(motivos)})" if motivos else ""
    return f"columna temporal «{rota['nombre']}» rota{detalle}"


def _rol_columna(norm: str, tipo: str, distintos: int, presentes: int,
                 valores: list[Any], total: int = 0) -> str:
    if tipo in ("fecha", "fecha_hora", "hora"):
        return "temporal"
    if tipo == "si_no":
        return "booleana"
    if tipo in ("email", "url"):
        return "identificador"
    es_id = _es_nombre_id(norm)
    if tipo in ("entero", "numero", "porcentaje", "duracion"):
        # Un identificador no es una medida aunque se repita:
        # cliente_id 1-5 repetido se cuenta distinto, no se suma
        # («Total de cliente_id» 90 no dice nada).
        if es_id:
            return "identificador"
        # Año, mes o trimestre son dimensión temporal, no medida:
        # sumar años no dice nada.
        if _es_parte_fecha(norm):
            return "categorica"
        return "numerica"
    # texto: con nombre de código es identificador aunque se repita.
    if es_id:
        return "identificador"
    # Conteos ponderados por valor distinto: regex y largos no se
    # calculan por fila con 100k filas.
    conteo_textos: Counter = Counter(
        str(v) for v in valores if isinstance(v, str))
    n_textos = sum(conteo_textos.values())
    textos_id = conteo_textos
    if (
        textos_id
        and presentes
        and norm
        in (
            "cliente",
            "socio",
            "empleado",
            "proveedor",
            "paciente",
            "alumno",
        )
    ):
        # «cliente» con códigos C00–C29 es un identificador que se
        # cuenta distinto, no una dimensión de reparto; «cliente»
        # con nombres que se repiten sí es dimensión.
        codigos_persona = sum(
            c for v, c in textos_id.items()
            if re.fullmatch(r"[A-Za-z]{1,3}[-_]?\d+", v.strip())
        )
        if codigos_persona >= n_textos * 0.8:
            return "identificador"
    es_dimension_nombrada = bool(set(norm.split("_")) & set(_DIMENSION_NOMBRES))
    if textos_id and presentes and not es_dimension_nombrada:
        codigos = sum(c for v, c in textos_id.items()
                      if re.fullmatch(r"[A-Za-z]{2,}[-_]?\d+", v.strip()))
        con_separador = sum(c for v, c in textos_id.items()
                            if re.fullmatch(r"[A-Za-z]{2,}[-_]\d+", v.strip()))
        # «TEC-100», «PED-42»: códigos, se cuentan distintos. Pero un
        # texto corto que se repite (30 valores en 60 filas, «cat0»…)
        # es una dimensión de alta cardinalidad —top 10 con «otros»
        # manda la definición para más de 20—, no un identificador:
        # solo es código si casi no se repite o lleva separador.
        # Y si el nombre promete dimensión («categoria» Cat01…Cat25
        # sin repetir), manda el nombre: es el desglose top 10.
        if codigos >= n_textos * 0.8 and (
            distintos > presentes * 0.6 or con_separador >= n_textos * 0.8
        ):
            return "identificador"
    if n_textos and presentes and set(norm.split("_")) & set(_TEXTO_LIBRE_NOMBRES):
        # «notas» casi vacía es
        # texto de detalle aunque el único valor sea corto: no
        # reparte nada y no es una categórica no sana.
        if total and presentes * 2 < total:
            return "texto"
        largo = sum(len(v) * c for v, c in conteo_textos.items()) / n_textos
        palabras = sum(len(v.split()) * c for v, c in conteo_textos.items()) / n_textos
        # Nota corta que se repite mucho («ok», «pendiente») sí
        # puede repartir; nota única o frase va a detalle.
        if not (distintos <= presentes * 0.34 and largo <= 25 and palabras <= 3):
            return "texto"
    if _contiene(norm, _GEO) and 2 <= distintos <= 200:
        return "geografica"
    largo_medio = (sum(len(v) * c for v, c in conteo_textos.items()) / n_textos
                   if n_textos else 0)
    if (
        2 <= distintos <= 20
        and presentes
        # Categoría larga que se repite: el
        # nombre entero no la convierte en nota libre; si cada
        # valor vuelve en varias filas es dimensión de reparto
        # aunque pase de 40 caracteres. La nota libre no se repite.
        and (largo_medio <= 40 or distintos <= presentes * 0.5 or es_dimension_nombrada)
        and (distintos <= presentes * 0.5 or distintos <= 6 or es_dimension_nombrada)
        and not (distintos == presentes and largo_medio > 25)
    ):
        return "categorica"
    palabras_medias = (sum(len(v.split()) * c for v, c in conteo_textos.items())
                       / n_textos if n_textos else 0)
    if (
        distintos > 20
        and presentes
        # Ídem en alta cardinalidad: 25 productos con nombre de
        # 70 caracteres repetidos son top 10, no texto sin
        # desglose ni propuesta.
        and (largo_medio <= 40 or distintos <= presentes * 0.6 or es_dimension_nombrada)
        and (
            distintos <= presentes * 0.6
            or es_dimension_nombrada
            # Valor corto tipo palabra, aunque no se repita: etiqueta
            # de reparto, no nota libre (la nota es frase larga).
            or (largo_medio <= 25 and palabras_medias <= 3)
        )
    ):
        # Más de 20 valores (producto con 25 en 50 filas, o
        # categoria con 25 en 25): dimensión de alta cardinalidad,
        # top 10 con «otros» o tabla; no un identificador que
        # contar ni texto libre sin desglose.
        return "categorica"
    if distintos == 1:
        # Un solo valor no convierte una nota libre en categoría
        # útil: la frase larga repetida
        # es texto de detalle; el valor corto («activo», «España»)
        # sí es categoría, aunque no reparta nada.
        if largo_medio > 40 or palabras_medias > 4:
            return "texto"
        return "categorica"
    return "texto"


def _medida_principal(perfiles: list[dict[str, Any]]) -> str | None:
    # Solo medidas sumables: porcentaje, id y año nunca mandan
    # como «Total de …»; el porcentaje entra como media.
    candidatas = [p for p in perfiles if p.get("es_medida") and p.get("utilizable", p["sana"])]
    if not candidatas:
        return None

    def clave(p: dict[str, Any]) -> tuple:
        return (
            0 if p["es_dinero"] else 1 if p["es_volumen"] else 2,
            p["pct_vacios"],
        )

    return min(candidatas, key=clave)["nombre"]


def _dimensiones_que_explican(
    perfiles: list[dict[str, Any]],
    filas: list[dict],
    medida: str | None,
    cache: dict | None = None,
) -> list[str]:
    """Dimensiones ordenadas por cuánto explican la medida.

    La que más explica es la que más varianza de la medida separa
    entre sus categorías (eta² ajustado por nº de categorías, para
    que una ciudad con 30 valores no gane por trocear). Antes
    mandaba la desigualdad del reparto y un canal de 3 valores
    parecidos ganaba a categoria/ciudad: repartir parecido no explica nada. Sin medida o sin
    varianza se vuelve al reparto desigual de filas/medida.
    """
    tipo_medida = next((p["tipo"] for p in perfiles if p["nombre"] == medida), "numero")
    pesos = (cache or {}).get("numeros", {}).get(medida) if medida else None
    hay_dimension = any(p["rol"] in ("categorica", "geografica") and p.get("utilizable", p["sana"]) for p in perfiles)
    puntuadas: list[tuple[float, int, str]] = []
    for perfil in perfiles:
        if perfil["rol"] not in ("categorica", "geografica", "booleana"):
            continue
        if perfil.get("es_parte_fecha"):
            continue
        if perfil["rol"] == "booleana" and hay_dimension:
            continue
        if not perfil.get("utilizable", perfil["sana"]) or not 2 <= perfil["cardinalidad"] <= 200:
            continue
        reparto: Counter = Counter()
        grupos: dict[str, list[float]] = {}
        valores_dim = (cache or {}).get("valores", {}).get(perfil["nombre"])
        for indice, fila in enumerate(filas):
            valor = valores_dim[indice] if valores_dim is not None else fila.get(perfil["nombre"])
            if es_vacio(valor):
                continue
            if pesos is not None:
                peso = pesos[indice]
            else:
                peso = _numero(fila.get(medida), tipo_medida) if medida else None
            # Con medida, el hueco no suma: ni 1 ni cero disfrazado
            # de fila; sin medida, cada fila cuenta 1.
            reparto[str(valor)] += abs(peso) if peso is not None else (0.0 if medida else 1.0)
            if medida and peso is not None:
                grupo = grupos.setdefault(str(valor), [0, 0.0, 0.0])
                grupo[0] += 1
                grupo[1] += peso
                grupo[2] += peso * peso
        if len(reparto) < 2 or sum(reparto.values()) <= 0:
            continue
        cuotas = [v / sum(reparto.values()) for v in reparto.values()]
        # Desigualdad: 1 - entropía normalizada (respaldo sin
        # varianza que explicar).
        entropia = -sum(c * math.log(c) for c in cuotas if c > 0)
        desigualdad = 1 - entropia / math.log(len(cuotas)) if len(cuotas) > 1 else 0.0
        # Eta² ajustado: parte de la varianza de la medida que
        # separa esta dimensión. Ajuste tipo R² ajustado: trocear
        # en muchas categorías no regala explicación.
        explicada = None
        if medida and len(grupos) >= 2:
            n = sum(g[0] for g in grupos.values())
            if n > len(grupos) + 1:
                media_total = sum(g[1] for g in grupos.values()) / n
                entre = sum(g[0] * (g[1] / g[0] - media_total) ** 2 for g in grupos.values())
                total_ss = sum(g[2] for g in grupos.values()) - n * media_total ** 2
                if total_ss > 0:
                    eta2 = entre / total_ss
                    explicada = 1 - (1 - eta2) * (n - 1) / (n - len(grupos))
        # Más de 20 categorías se lee peor como desglose principal:
        # queda para la propuesta top 10 con «otros».
        penalizacion = 0.1 if len(cuotas) > 20 else 0.0
        puntos = (explicada if explicada is not None else desigualdad)
        puntuadas.append((-(puntos - penalizacion), len(cuotas), perfil["nombre"]))
    return [nombre for _, _, nombre in sorted(puntuadas)]


# ---------------------------------------------------------------------------
# Cálculo de piezas desde la receta (la cifra nace al cargar)
# ---------------------------------------------------------------------------


def _filas_periodo(
    salida: dict, perfil: dict, seleccion: Any
) -> tuple[list[dict], list[dict], str | None, list[int], list[int]]:
    """Filas del periodo elegido y del anterior, según el filtro.

    El tercer valor declara por qué no hay comparación cuando no la
    hay (sin temporal, temporal rota, todo el periodo o un solo
    periodo): la comparación honesta no inventa un anterior. Los
    índices alinean con la caché de valores parseados del perfil
ninguna pieza reparsea las 20.000 fechas.
    """
    filas = salida.get("filas") or []
    todos = list(range(len(filas)))
    temporal = perfil.get("temporal")
    if not temporal:
        rota = _texto_temporal_rota(perfil)
        if rota:
            return (
                filas,
                [],
                f"{rota}: sin filtro de periodo ni comparación fiable",
                todos,
                [],
            )
        return (
            filas,
            [],
            "sin columna temporal: no hay periodo anterior con el que comparar",
            todos,
            [],
        )
    if not seleccion or seleccion == "todo":
        return filas, [], "todo el periodo elegido: sin comparación con un anterior", todos, []
    cache = _cache_de(perfil)
    clave_cache = ("periodo", seleccion)
    if clave_cache in cache:
        return cache[clave_cache]
    tipo = next(p["tipo"] for p in perfil["columnas"] if p["nombre"] == temporal)
    granularidad = (perfil.get("rango_tiempo") or {}).get("granularidad_comparacion") or "mes"
    fechas = cache.get("fechas", {}).get(temporal)
    periodos: dict[str, list[int]] = {}
    inicios: dict[str, datetime] = {}
    for indice, fila in enumerate(filas):
        momento = fechas[indice] if fechas is not None else _fecha(fila.get(temporal), tipo)
        if momento is None:
            continue
        clave, _, inicio_p = _clave_periodo(momento, granularidad)
        periodos.setdefault(clave, []).append(indice)
        inicios.setdefault(clave, inicio_p)
    claves = sorted(periodos)

    # Extremos reales de los datos: un periodo recortado por el
    # inicio o por el final no se compara contra uno completo.
    momentos = [
        fechas[i] if fechas is not None else _fecha(filas[i].get(temporal), tipo)
        for i in range(len(filas))
    ]
    buenos_momentos = [m for m in momentos if m is not None]
    desde_datos = min(buenos_momentos) if buenos_momentos else None
    hasta_datos = max(buenos_momentos) if buenos_momentos else None
    foto = bool((perfil.get("rango_tiempo") or {}).get("foto_periodica"))

    def anterior_de_calendario(clave: str) -> tuple[list[int], str | None]:
        """El anterior es el de calendario, no el último con filas.

        Julio contra mayo llamándolo «periodo anterior» y saltándose
        junio vacío engaña: si junio no tiene
        filas se dice con su nombre y no se inventa comparación.

        Periodo incompleto equivalente: si el periodo que se mira aún no ha terminado
        en los datos, el anterior se recorta al mismo tramo
        transcurrido (1-16 dic contra 1-16 nov; lunes contra lunes),
        nunca contra el periodo completo: ese recorte no es una
        caída del 73%. Si el anterior está recortado por el inicio
        de los datos, no hay tramo equivalente y se declara sin
        comparación fiable en vez de inventarla.
        """
        inicio = inicios[clave]
        inicio_anterior = _periodo_anterior(inicio, granularidad)
        clave_anterior, etiqueta_anterior, _ = _clave_periodo(inicio_anterior, granularidad)
        if clave_anterior not in periodos:
            if claves and clave_anterior < claves[0]:
                return [], "es el primer periodo de los datos: sin anterior con el que comparar"
            return [], (
                f"el periodo anterior ({etiqueta_anterior}) no tiene filas: "
                "sin comparación, no se salta al anterior con datos"
            )
        if foto or hasta_datos is None or desde_datos is None:
            return periodos[clave_anterior], None
        es_ultimo = clave == claves[-1]
        fin = _siguiente_periodo(inicio, granularidad)
        incompleto = es_ultimo and hasta_datos < fin and not (
            granularidad != "dia"
            and hasta_datos.date() >= (fin - timedelta(days=1)).date()
        ) and not (granularidad == "dia" and tipo == "fecha") and not (
            # Día con horas y su última hora presente (00-23):
            # el día está cubierto aunque el último dato sea de
            # las 23:15 y no de las 23:59.
            granularidad == "dia" and hasta_datos.hour == 23
            and hasta_datos.date() == inicio.date()
        )
        if incompleto:
            if desde_datos > inicio_anterior:
                return [], (
                    "el periodo anterior está recortado por el inicio "
                    "de los datos: sin comparación equivalente fiable"
                )
            if hasta_datos.time() != datetime.min.time():
                corte = inicio_anterior + (hasta_datos - inicio)
                equivalentes = [
                    i for i in periodos[clave_anterior]
                    if momentos[i] is not None and momentos[i] <= corte
                ]
            else:
                dias = (hasta_datos.date() - inicio.date()).days + 1
                corte = inicio_anterior + timedelta(days=dias)
                equivalentes = [
                    i for i in periodos[clave_anterior]
                    if momentos[i] is not None and momentos[i] < corte
                ]
            if not equivalentes:
                return [], (
                    f"el tramo equivalente del periodo anterior "
                    f"({etiqueta_anterior}) no tiene filas: sin "
                    "comparación, no se compara contra el periodo "
                    "completo"
                )
            return equivalentes, None
        if clave_anterior == claves[0] and desde_datos > inicio_anterior:
            # El anterior es el primer periodo y empieza a medias:
            # compararlo entero contra el actual completo inventa
            # una subida (espejo de la falsa caída).
            if granularidad == "dia" and desde_datos.date() == inicio_anterior.date():
                return periodos[clave_anterior], None
            return [], (
                "el periodo anterior está recortado por el inicio "
                "de los datos: sin comparación equivalente fiable"
            )
        return periodos[clave_anterior], None

    def resultado(indices: list[int], anteriores: list[int], motivo: str | None):
        valor = (
            [filas[i] for i in indices],
            [filas[i] for i in anteriores],
            motivo,
            indices,
            anteriores,
        )
        cache[clave_cache] = valor
        return valor

    if seleccion == "ultimo" and claves:
        if len(claves) > 1:
            anteriores, motivo = anterior_de_calendario(claves[-1])
            return resultado(periodos[claves[-1]], anteriores, motivo)
        # En llano según el grano: un día
        # por horas no es «un periodo», es un día sin día anterior.
        nombres_grano = {
            "dia": ("un día", "día anterior"),
            "semana": ("una semana", "semana anterior"),
            "mes": ("un mes", "mes anterior"),
            "ano": ("un año", "año anterior"),
            "hora": ("una hora", "hora anterior"),
        }
        grano = (perfil.get("rango_tiempo") or {}).get(
            "granularidad_comparacion") or "mes"
        unico, anterior_llano = nombres_grano.get(
            grano, ("un periodo", "periodo anterior"))
        return resultado(
            periodos[claves[-1]],
            [],
            f"solo hay {unico} de datos: aún no hay {anterior_llano} "
            "con el que comparar",
        )
    if seleccion in periodos:
        anteriores, motivo = anterior_de_calendario(seleccion)
        return resultado(periodos[seleccion], anteriores, motivo)
    # Selección guardada que ya no existe en los datos (caducada):
    # se enseña todo, pero declarado; caer en silencio a «todo»
    # fingiría que ese era el periodo elegido.
    return (
        filas,
        [],
        f"el periodo elegido («{seleccion}») ya no existe en los datos: "
        "se enseña todo el periodo, sin comparación",
        todos,
        [],
    )


_MESES_CORTOS = (
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)


def etiqueta_periodo_caducado(valor: Any) -> str:
    """Etiqueta llana de un periodo guardado que ya no existe."""
    texto = str(valor)
    partes = texto.split("-")
    if len(partes) == 2 and partes[0].isdigit() and partes[1].isdigit():
        mes = int(partes[1])
        if 1 <= mes <= 12:
            return f"{_MESES_CORTOS[mes - 1]} {partes[0]} (caducado)"
    return f"{texto} (caducado)"


def refrescar_filtro_periodo(filtro: dict, perfil: dict) -> dict:
    """Opciones del filtro de periodo contra los datos de hoy.

    La selección guardada se conserva siempre (es la elección de la
    persona y su receta no se pierde): si el periodo ya no existe en
    los datos, su opción se marca «(caducado)» en el propio select y
    el aviso declara que se enseña todo, sin comparación. Las
    opciones vivas se regeneran desde el perfil, así un periodo
    nuevo aparece y uno desaparecido no finge seguir ahí.
    """
    datos = filtro.get("datos")
    if not isinstance(datos, dict) or datos.get("tipo_filtro") != "periodo":
        return filtro
    if not perfil.get("temporal"):
        return filtro
    seleccion = datos.get("seleccion")
    periodos = perfil.get("periodos") or []
    opciones = [
        {"valor": "ultimo", "etiqueta": "Último (frente al anterior)"},
        {"valor": "todo", "etiqueta": "Todo (sin comparación)"},
        *[{"valor": p["valor"], "etiqueta": p["etiqueta"]} for p in periodos],
    ]
    caducado = (
        isinstance(seleccion, str)
        and seleccion not in ("ultimo", "todo", "")
        and seleccion not in {p["valor"] for p in periodos}
    )
    avisos = [aviso for aviso in (datos.get("avisos") or []) if "ya no existe" not in str(aviso)]
    if caducado:
        opciones.append({"valor": seleccion, "etiqueta": etiqueta_periodo_caducado(seleccion)})
        avisos.append(
            f"El periodo elegido («{seleccion}») ya no existe en los "
            "datos: se enseña todo el periodo, sin comparación. "
            "Elige otro periodo para volver a filtrar."
        )
    datos["opciones"] = opciones
    datos["avisos"] = avisos
    # Paneles guardados antes de: la selección inicial se
    # reconstruye (pocas nace en «Todo») para no anunciar como
    # heredado lo que era el arranque.
    if not datos.get("seleccion_inicial"):
        datos["seleccion_inicial"] = (
            "todo" if perfil.get("volumen") == "pocas" else "ultimo"
        )
    return filtro
