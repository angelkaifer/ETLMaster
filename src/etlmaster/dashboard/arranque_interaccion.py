"""Interacción y detalle del arranque.

Filtros que afectan a cada pieza, procedencia de la salida y tabla
de detalle de registros con su orden y su cuenta.
"""

import unicodedata
from datetime import datetime
from typing import Any

from etlmaster.dominio.tipos import encaja, es_vacio

from .arranque_base import _booleano, _cache_de, _fecha, _nombre_llano, _numero
from .arranque_perfil import _filas_periodo
from .arranque_receta import (
    _agregacion_efectiva,
    _formato_efectivo,
    _pasa_filtros,
    _perfil_columna,
    _recorte_otra_categoria,
    _valor_agregado,
)


def interaccion_de_definicion(definicion: dict) -> dict[str, Any]:
    """Estado de interacción leído de la definición del panel.

    Periodo, categoría y rango viven en la barra de filtros; el cruce
    (pulsar una barra/tramo/punto) y el modo de comparación viven en
    ``arranque.interaccion``. Solo estado de la persona, ninguna cifra.
    """
    seleccion_periodo = None
    filtros_extra: list[dict] = []
    for filtro in definicion.get("filtros") or []:
        receta = (filtro.get("opciones") or {}).get("arranque") or {}
        rol = receta.get("rol")
        seleccion = (filtro.get("datos") or {}).get("seleccion")
        if rol == "filtro_periodo":
            seleccion_periodo = seleccion
        elif rol == "filtro_categoria" and seleccion:
            filtros_extra.append(
                {
                    "columna": receta.get("columna"),
                    "valores": list(seleccion),
                    "origen": "categoria",
                    # «El resto» reaplicado desde un aviso:
                    # excluir las nombradas, como el cruce Otros.
                    **({"excluir": True}
                       if (filtro.get("datos") or {}).get("excluir")
                       else {}),
                }
            )
        elif rol == "filtro_rango" and isinstance(seleccion, dict):
            filtros_extra.append(
                {
                    "columna": receta.get("columna"),
                    "desde": seleccion.get("desde"),
                    "hasta": seleccion.get("hasta"),
                    "origen": "rango",
                }
            )
    estado = (definicion.get("arranque") or {}).get("interaccion") or {}
    cruce = estado.get("cruce") if isinstance(estado, dict) else None
    if (
        isinstance(cruce, dict)
        and cruce.get("columna")
        and (cruce.get("valor") is not None or cruce.get("valores"))
    ):
        filtros_extra.append(
            {
                "columna": cruce["columna"],
                "valores": list(cruce.get("valores") or [cruce["valor"]]),
                "origen": "cruce",
                "pieza_origen": cruce.get("pieza_id"),
                **({"excluir": True} if cruce.get("excluir") else {}),
            }
        )
    else:
        cruce = None
    periodo_exacto = (
        estado.get("periodo_exacto") if isinstance(estado, dict) else None)
    if isinstance(periodo_exacto, dict) and periodo_exacto.get(
            "columna") and periodo_exacto.get("desde") \
            and periodo_exacto.get("hasta"):
        filtros_extra.append({
            "columna": periodo_exacto["columna"],
            "periodo_desde": periodo_exacto["desde"],
            "periodo_hasta": periodo_exacto["hasta"],
            "origen": "periodo_exacto",
        })
    else:
        periodo_exacto = None
    comparacion = estado.get("comparacion") if isinstance(estado, dict) else None
    if not isinstance(comparacion, dict) or comparacion.get("modo") not in (
        "objetivo",
        "categoria",
    ):
        comparacion = None
    aviso_recorte = (
        estado.get("aviso_recorte") if isinstance(estado, dict) else None)
    salida_limite = (
        estado.get("salida_limite") if isinstance(estado, dict) else None)
    if salida_limite not in ("agregar", "muestra", "seguir"):
        salida_limite = None
    salida_limite_origen = (
        estado.get("salida_limite_origen")
        if isinstance(estado, dict) else None)
    if salida_limite_origen not in ("limite", "espera"):
        salida_limite_origen = None
    return {
        "salida_limite": salida_limite,
        "salida_limite_origen": salida_limite_origen,
        "seleccion_periodo": seleccion_periodo,
        "filtros_extra": filtros_extra,
        "cruce": cruce,
        "comparacion": comparacion,
        "periodo_exacto": periodo_exacto,
        # Solo la referencia: el recorte personal lo resuelve el
        # servidor contra la regla guardada, el valor
        # personal no vive en la definición.
        "aviso_recorte_episodio_id": (
            aviso_recorte.get("episodio_id")
            if isinstance(aviso_recorte, dict) else None),
    }


def filtros_para_pieza(interaccion: dict, pieza: dict) -> list[dict]:
    """Filtros que de verdad recortan esta pieza.

    Pulsar una barra filtra el RESTO: la pieza pulsada sigue enseñando
    todo su reparto (con lo pulsado marcado en la barra de cruce).
    El filtro de categoría de la barra sí recorta también el
    desglose de esa columna: todas las piezas miran el mismo
    subconjunto y el reparto cuadra con el Total (antes ignoraba el filtro sin decirlo y
    descuadraba).
    """
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    salida = []
    for filtro in interaccion.get("filtros_extra") or []:
        if (
            filtro.get("origen") == "cruce"
            and filtro.get("pieza_origen") == pieza.get("id")
            # Solo se excluye si la pieza sigue desglosando por
            # la columna del cruce:
            # si la origen cambió de columna (provincia ->
            # canal con cruce provincia = Sevilla), el cruce
            # le aplica como a las demás y sus cifras cuadran
            # con el resto (520/260), no con el total. Sin
            # columna de desglose (tendencia) se excluye como
            # siempre: no hay descasado que declarar.
            and (not receta.get("columna")
                 or receta.get("columna") == filtro.get("columna"))
            and receta.get("rol") != "geo"
            and receta.get("subtipo") != "mapa"
        ):
            continue
        salida.append(filtro)
    return salida


def _texto_busqueda(valor: Any) -> str:
    """Texto comparable para el buscador del detalle: sin acentos ni
    mayúsculas, y la cifra también en formato español («1.234,56»)
    para encontrarla como se lee en pantalla."""
    if es_vacio(valor):
        return ""
    textos = [str(valor)]
    if isinstance(valor, int | float) and not isinstance(valor, bool):
        textos.append(f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
        textos.append(str(valor).replace(".", ","))
    unido = " ".join(textos).casefold()
    return "".join(c for c in unicodedata.normalize("NFKD", unido) if not unicodedata.combining(c))


def _clave_orden_detalle(valor: Any, tipo: str) -> tuple[int, Any]:
    """Clave de ordenación por tipo: cifra como cifra, fecha como
    fecha, sí/no como sí/no y texto sin acentos. El hueco va
    siempre al final, suba o baje el orden."""
    if es_vacio(valor):
        return (1, "")
    if tipo in ("entero", "numero", "porcentaje", "duracion", "horas_decimales", "minutos"):
        numero = _numero(valor, tipo)
        return (0, numero) if numero is not None else (1, "")
    if tipo in ("fecha", "fecha_hora", "hora"):
        momento = _fecha(valor, tipo)
        return (0, momento) if momento is not None else (1, "")
    if tipo == "si_no":
        booleano = _booleano(valor)
        return (0, 1 if booleano else 0) if booleano is not None else (1, "")
    return (0, _texto_busqueda(valor))


def _orden_defecto_detalle(
    indices: list[int], salida: dict, perfil: dict
) -> tuple[list[int], dict | None]:
    """Orden de nacimiento del detalle: por su fecha, no por llegada.

    La rota abría 26, 27, 27, 26 porque la última semana llegaba
    así en la salida. Con columna temporal
    utilizable se ordena ascendente y estable (misma fecha, orden
    de llegada; huecos al final); sin temporal se respeta la
    llegada, que es el único orden que los datos traen.
    """
    temporal = perfil.get("temporal")
    if not temporal or not indices:
        return indices, None
    fechas = _cache_de(perfil).get("fechas", {}).get(temporal)
    tipo = next(
        (p["tipo"] for p in perfil["columnas"] if p["nombre"] == temporal),
        "fecha",
    )
    todas = salida.get("filas") or []

    def clave(indice: int) -> tuple[bool, datetime]:
        momento = (
            fechas[indice] if fechas is not None
            else _fecha(todas[indice].get(temporal), tipo)
        )
        return (momento is None, momento or datetime.min)

    return sorted(indices, key=clave), {
        "columna": temporal, "direccion": "asc", "defecto": True,
    }


def _columnas_vacias_detalle(
    indices: list[int], salida: dict, perfil: dict
) -> list[dict]:
    """Columnas sin ningún valor en las filas que se miran.

    «vacio» 40/40 se enseñaba. Se declara con su
    cuenta sobre el universo mirado (periodo y filtros), nunca
    afirmando de la salida entera si el filtro la dejó vacía.
    """
    if not indices:
        return []
    todas = salida.get("filas") or []
    valores_cache = _cache_de(perfil).get("valores", {})
    vacias = []
    for columna in perfil["columnas"]:
        nombre = columna["nombre"]
        valores = valores_cache.get(nombre)
        if valores is not None:
            vacia = all(es_vacio(valores[i]) for i in indices)
        else:
            vacia = all(es_vacio(todas[i].get(nombre)) for i in indices)
        if vacia:
            vacias.append({"nombre": nombre, "filas": len(indices)})
    return vacias


def _columnas_semantica_detalle(perfil: dict, vacias: list[dict]) -> dict:
    nombres_vacias = {vacia["nombre"] for vacia in vacias}
    return {
        c["nombre"]: {
            "agregacion": c.get("agregacion"),
            "rol": c.get("rol"),
            "es_dinero": bool(c.get("es_dinero")),
            "es_medida": bool(c.get("es_medida")),
            "escala_porcentaje": c.get("escala_porcentaje") or 1,
            "nombre_llano": c.get("nombre_llano") or _nombre_llano(c["nombre"]),
            "vacia_en_detalle": c["nombre"] in nombres_vacias,
        }
        for c in perfil["columnas"]
    }


def detalle_registros(
    pieza: dict,
    salida: dict,
    perfil: dict,
    seleccion_periodo: Any = None,
    filtros_extra: list[dict] | None = None,
    limite: int = 200,
    buscar: str | None = None,
    orden_columna: str | None = None,
    orden_direccion: str | None = None,
    comparacion: dict | None = None,
) -> dict[str, Any]:
    """Registros detrás de una cifra.

    Mismo periodo y mismos filtros que la cifra pulsada, para que la
    suma del detalle cuadre con el indicador: se devuelve el total de
    filas y la suma de la medida de la pieza sobre TODAS las filas
    filtradas, enseñando como mucho ``limite`` registros.

    El buscador y el orden de la tabla de detalle también viven aquí, en el productor: buscan y
    ordenan
    sobre todas las filas que pasan periodo y filtros, no sobre
    la muestra que cabe en pantalla, y el total devuelto es el de
    las coincidencias enteras.
    """
    filas, _ant, _motivo, indices, _ia = _filas_periodo(salida, perfil, seleccion_periodo)
    todas = salida.get("filas") or []
    indices_periodo_det = list(indices)
    if filtros_extra:
        indices = [i for i in indices if _pasa_filtros(todas[i], filtros_extra, perfil)]
        filas = [todas[i] for i in indices]
    if comparacion:
        # Bajar al detalle de una cifra comparada con otra
        # categoría: las filas son las del resto o la elegida,
        # como el indicador y la pieza detalle, o la suma del
        # diálogo contradice la cifra pulsada.
        base_det = indices_periodo_det
        if comparacion.get("columna"):
            resto_det = [
                f for f in (filtros_extra or [])
                if f.get("columna") != comparacion["columna"]]
            base_det = [
                i for i in indices_periodo_det
                if not resto_det
                or _pasa_filtros(todas[i], resto_det, perfil)]
        indices, _actual_det = _recorte_otra_categoria(
            indices, salida, perfil, filtros_extra, comparacion,
            indices_base=base_det)
        filas = [todas[i] for i in indices]
    total_sin_buscar = len(filas)
    buscado = (buscar or "").strip()
    if buscado:
        aguja = _texto_busqueda(buscado)
        nombres = [c["nombre"] for c in perfil["columnas"]]
        # El texto comparable se memoiza por valor
        # distinto dentro de la llamada (provincia/cliente/fecha se
        # repiten miles de veces); normalizar por celda y fila era
        # parte del cuello del detalle con 100.000 filas. Misma
        # coincidencia, mismo total: solo no se repite el cálculo.
        memo_texto: dict[tuple[str, Any], str] = {}

        def texto_celda(valor: Any) -> str:
            if isinstance(valor, str | int | float | bool) or valor is None:
                clave_memo = (type(valor).__name__, valor)
                texto = memo_texto.get(clave_memo)
                if texto is None:
                    texto = _texto_busqueda(valor)
                    memo_texto[clave_memo] = texto
                return texto
            return _texto_busqueda(valor)

        valores_cache = _cache_de(perfil).get("valores", {})
        columnas_busqueda = [
            (nombre, valores_cache.get(nombre)) for nombre in nombres
        ]
        indices = [
            i
            for i in indices
            if any(
                aguja in texto_celda(
                    valores[i] if valores is not None
                    else todas[i].get(nombre))
                for nombre, valores in columnas_busqueda
            )
        ]
        filas = [todas[i] for i in indices]
    orden = None
    if orden_columna:
        columna_orden = next((c for c in perfil["columnas"] if c["nombre"] == orden_columna), None)
        if columna_orden is None:
            raise ValueError(f"No hay una columna «{orden_columna}» que ordenar.")
        descendente = orden_direccion == "desc"
        # Huecos siempre al final: se ordena primero por «hay valor»
        # y el sentido solo manda dentro de los valores.
        # corrección: la clave se calcula una sola vez por fila
        # (desde la caché parseada del perfil cuando existe) y el
        # conjunto de con-valor se crea una vez: recrearlo por fila
        # era cuadrático y el detalle tardaba ~12 s con 100.000.
        cache_orden = _cache_de(perfil)
        tipo_orden = columna_orden["tipo"]
        if tipo_orden in ("entero", "numero", "porcentaje", "duracion",
                          "horas_decimales", "minutos"):
            parseados = cache_orden.get("numeros", {}).get(orden_columna)
        elif tipo_orden in ("fecha", "fecha_hora", "hora"):
            parseados = cache_orden.get("fechas", {}).get(orden_columna)
        elif tipo_orden == "si_no":
            parseados = cache_orden.get("booleanos", {}).get(orden_columna)
        else:
            parseados = None
        claves: dict[int, Any] = {}
        con_valor = []
        for i in indices:
            if parseados is not None:
                valor_parseado = parseados[i]
                if valor_parseado is None:
                    continue
                claves[i] = (
                    (1 if valor_parseado else 0)
                    if tipo_orden == "si_no" else valor_parseado
                )
            else:
                hay, clave = _clave_orden_detalle(
                    todas[i].get(orden_columna), tipo_orden)
                if hay:
                    continue
                claves[i] = clave
            con_valor.append(i)
        conjunto_con_valor = set(con_valor)
        sin_valor = [i for i in indices if i not in conjunto_con_valor]
        con_valor.sort(key=claves.__getitem__, reverse=descendente)
        indices = con_valor + sin_valor
        filas = [todas[i] for i in indices]
        orden = {
            "columna": orden_columna,
            "direccion": "desc" if descendente else "asc",
        }
    else:
        # Sin orden pedido manda la fecha: la rota no abre
        # desordenada por orden de llegada.
        indices, orden = _orden_defecto_detalle(indices, salida, perfil)
        filas = [todas[i] for i in indices]
    columnas_vacias = _columnas_vacias_detalle(indices, salida, perfil)
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    medida = receta.get("medida") or perfil.get("medida_principal") or perfil.get("medida_media")
    tipo_medida = next((c["tipo"] for c in perfil["columnas"] if c["nombre"] == medida), "numero")
    numeros_cache = (
        _cache_de(perfil).get("numeros", {}).get(medida) if medida else None
    )
    if numeros_cache is not None:
        numeros = [numeros_cache[i] for i in indices
                   if numeros_cache[i] is not None]
    else:
        numeros = (
            [n for n in (_numero(f.get(medida), tipo_medida) for f in filas)
             if n is not None]
            if medida
            else []
        )
    columnas = [{"nombre": c["nombre"], "tipo": c["tipo"]} for c in perfil["columnas"]]
    registros = []
    for fila in filas[:limite]:
        limpia = {}
        for columna in columnas:
            valor = fila.get(columna["nombre"])
            if valor is not None and columna["tipo"] == "texto" and not isinstance(valor, str):
                valor = str(valor)
            elif (
                valor is not None
                and columna["tipo"] != "texto"
                and not encaja(valor, columna["tipo"])
            ):
                valor = None
            elif valor is not None and columna["tipo"] in (
                "entero",
                "numero",
                "porcentaje",
                "duracion",
                "horas_decimales",
                "minutos",
            ):
                numero_celda = _numero(valor, columna["tipo"])
                if numero_celda is not None:
                    valor = int(numero_celda) if columna["tipo"] == "entero" else numero_celda
            limpia[columna["nombre"]] = valor
        registros.append(limpia)
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    escala = float(_perfil_columna(perfil, medida).get("escala_porcentaje") or 1)
    valor_medida = _valor_agregado(
        sum(numeros), bool(numeros), len(numeros),
        max(numeros) if numeros else None,
        min(numeros) if numeros else None, agregacion, escala)
    cache_detalle = _cache_de(perfil)
    sumas_busqueda: dict[str, float] = {}
    for columna_perfil in perfil["columnas"]:
        # Solo medidas sanas: la rota no se suma.
        if not columna_perfil.get("es_medida"):
            continue
        numeros_col = cache_detalle.get("numeros", {}).get(columna_perfil["nombre"])
        if numeros_col is not None:
            valores_col = [numeros_col[i] for i in indices if numeros_col[i] is not None]
        else:
            valores_col = [
                n
                for n in (
                    _numero(f.get(columna_perfil["nombre"]), columna_perfil["tipo"]) for f in filas
                )
                if n is not None
            ]
        if valores_col:
            sumas_busqueda[columna_perfil["nombre"]] = sum(valores_col)
    return {
        "pieza_id": pieza.get("id"),
        "titulo": pieza.get("titulo"),
        "columnas": columnas,
        "filas": registros,
        "total_filas": len(filas),
        "total_sin_buscar": total_sin_buscar,
        "buscado": buscado or None,
        "orden": orden,
        "sumas": sumas_busqueda,
        "mostradas": len(registros),
        "medida": medida,
        "medida_llana": _nombre_llano(medida) if medida else None,
        "agregacion": agregacion,
        "formato": _formato_efectivo(perfil, medida, receta, agregacion),
        "valor_medida": valor_medida,
        "suma_medida": valor_medida,
        "filas_con_valor": len(numeros),
        "completo": bool(perfil.get("completo", True)),
        "columnas_vacias": columnas_vacias,
        "columnas_semantica": _columnas_semantica_detalle(
            perfil, columnas_vacias),
    }
