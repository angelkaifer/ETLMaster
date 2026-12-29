"""Receta de la pieza de arranque: medida, formato y título.

Agregación y formato efectivos, títulos veraces con muestra
declarada, procedencia de la receta y mini tendencia.
"""

from datetime import UTC, datetime
from typing import Any

from etlmaster.dominio.tipos import es_vacio

from .arranque_base import (
    _VIA_FUENTE,
    _booleano,
    _cache_de,
    _cadencia_llana,
    _clave_periodo,
    _fecha,
    _fecha_llana,
    _instante,
    _miles,
    _momento_madrid,
    _nombre_llano,
    _numero,
    _plural,
    _resumen_llegada,
    _siguiente_periodo,
)
from .arranque_perfil import _filas_periodo


def _suma(filas: list[dict], columna: str | None, tipo: str = "numero") -> float:
    if not columna:
        return float(len(filas))
    return sum(n for n in (_numero(f.get(columna), tipo) for f in filas) if n is not None)


def _procedencia(
    salida: dict, perfil: dict, calculo: str, ahora: datetime | None = None
) -> str:
    estado = perfil.get("estado_datos") or {}
    frescura = estado.get("etiqueta") or "sin ejecutar"
    ejecutado = estado.get("ejecutado_en")
    ahora = ahora or datetime.now(UTC)
    resumen = _resumen_llegada(perfil, salida, ahora=ahora)
    if resumen["tarde"]:
        # Con fuente tarde la procedencia
        # no dice «al día» (la etiqueta de estado no sabe de
        # cadencia); misma verdad que cabecera, chip y aviso en
        # la pieza, con la última hora buena por fuente abajo.
        frescura = ("ejecutado, pero con fuente tarde según su "
                    "cadencia declarada: las cifras son de la "
                    "última llegada")
    elif resumen["solo_recarga_identica"]:
        # Solo recarga idéntica: la etiqueta de vigencia dice
        # cambios por la huella de la carga, pero las cifras son
        # las de esos mismos datos y no se promete cambio.
        frescura = "ejecutado y al día en cifras"
    if ahora.tzinfo is None:
        ahora = ahora.replace(tzinfo=UTC)
    rango = perfil.get("rango_tiempo") or {}
    periodo = ""
    if rango.get("desde"):
        periodo = (
            f" Periodo de los datos: {_fecha_llana(rango['desde'])}"
            f" a {_fecha_llana(rango.get('hasta'))}."
        )
    filas_txt = _plural(int(perfil["num_filas"]), "fila", "filas")
    texto = (
        f"Sale de la salida «{perfil['nombre']}» ({filas_txt}). "
        f"Cálculo: {calculo}.{periodo} Datos: {frescura}"
        + (f", ejecutados el {_momento_madrid(ejecutado)}." if ejecutado
           else ("." if "sin ejecutar todavía" in frescura.casefold()
                 else ", sin ejecutar todavía."))
    )
    # Llegada ≠ ejecución. Cada alimentadora dice quién/de
    # dónde y cuándo llegó, en hora de Madrid declarada
    # El reloj es de esta salida y no promete por piezas de
    # otro origen.
    fuentes = resumen["fuentes"]
    if fuentes:
        partes = []
        for fuente in fuentes:
            nombre = str(fuente.get("nombre") or "Fuente")
            via = _VIA_FUENTE.get(str(fuente.get("origen") or ""), "desde su origen")
            llegada = fuente.get("llegada_en")
            if not llegada:
                parte = f"«{nombre}» ({via}) aún sin cargar"
                if fuente.get("cadencia_dias"):
                    parte += (
                        "; esperas datos nuevos "
                        f"{_cadencia_llana(fuente['cadencia_dias'])}")
                partes.append(parte)
                continue
            parte = f"«{nombre}» ({via}) llegó el {_momento_madrid(llegada)}"
            if fuente.get("origen") == "foto":
                parte += "; es una foto fija de esa fecha, no un dato que se actualiza"
            if fuente.get("recarga_identica"):
                parte += ("; la última recarga era idéntica a la anterior, "
                          "así que los datos no han cambiado")
            instante = _instante(llegada)
            if instante and instante > ahora:
                # La fecha absoluta no
                # basta; una llegada futura se declara como tal
                # también en procedencia, aunque otra vieja mande
                # el resumen de cabecera.
                parte += ("; esa llegada tiene fecha futura: "
                          "revisa el reloj del equipo")
            if fuente.get("tarde"):
                # La procedencia de la cifra dice también
                # que la fuente llega tarde según su cadencia
                # declarada, con la última hora buena (la llegada).
                parte += (
                    "; llega tarde: esperabas datos nuevos "
                    f"{_cadencia_llana(fuente.get('cadencia_dias'))} "
                    "y esa fue la última vez")
            elif fuente.get("cadencia_dias"):
                parte += (
                    "; esperas datos nuevos "
                    f"{_cadencia_llana(fuente['cadencia_dias'])}")
            partes.append(parte)
        texto += (
            f" Fuentes que alimentan la salida «{perfil['nombre']}»: "
            + "; ".join(partes) + "."
            " Este reloj es de esa salida; las piezas de banco, manuales"
            " o de informe conservan su procedencia propia."
        )
    return texto


def _datos_grafico(
    tipo_grafico: str,
    columna_x: str,
    columna_y: str,
    puntos: list[dict],
    filas_exactas: list[dict],
    tipo_x: str = "texto",
) -> dict[str, Any]:
    return {
        "avisos": [],
        "supuestos": [],
        "resumen": None,
        "cuentas": None,
        "cifra": None,
        "tipo_grafico": tipo_grafico,
        "columna_x": columna_x,
        "columna_y": columna_y,
        "columna_grupo": None,
        "extras": {},
        "tabla_exacta": {
            "columnas": [
                {"nombre": columna_x, "tipo": tipo_x},
                {"nombre": columna_y, "tipo": "numero"},
            ],
            "filas": filas_exactas,
        },
        "puntos": puntos,
    }


def _sin_datos_indicador(etiqueta: str, motivo: str) -> dict[str, Any]:
    """Indicador sin valores en el periodo: no es un cero.

    Valor nulo, «Sin datos» en pantalla y comparación declarada sin
    inventar: un periodo entero vacío no es una caída del 100%.
    """
    return {
        "avisos": [motivo],
        "supuestos": [],
        "resumen": motivo,
        "cuentas": None,
        "cifra": None,
        "sin_datos": True,
        "valor": None,
        "valor_formateado": "Sin datos",
        "etiqueta": etiqueta,
        "formato": "numero",
        "moneda": None,
        "decimales": 0,
        "comparacion": {
            "valor_anterior": None,
            "etiqueta": motivo,
            "variacion_absoluta": None,
            "variacion_porcentual": None,
            "variacion_formateada": None,
        },
        "semaforo": None,
    }


# ---------------------------------------------------------------------------
# Interacción: filtrar, pulsar para filtrar, comparar
# ---------------------------------------------------------------------------


def _pasa_filtros(fila: dict, filtros_extra: list[dict] | None, perfil: dict) -> bool:
    """¿La fila pasa los filtros de categoría/rango/cruce puestos?

    El cubo «sin <columna>» del desglose también se puede pulsar:
    casa con las filas vacías de esa columna, no con un texto real.
    """
    for filtro in filtros_extra or []:
        columna = filtro.get("columna")
        if not columna:
            continue
        valor = fila.get(columna)
        if filtro.get("periodo_desde"):
            # Periodo exacto del aviso: fechas reales de la
            # fila en [desde, hasta), sea cual sea su formato.
            tipo = next(
                (c["tipo"] for c in perfil["columnas"]
                 if c["nombre"] == columna), "fecha")
            momento = _fecha(valor, tipo)
            if momento is None:
                return False
            dia = momento.date().isoformat()
            if dia < filtro["periodo_desde"] or \
                    dia >= filtro["periodo_hasta"]:
                return False
            continue
        valores = filtro.get("valores")
        if valores is not None:
            textos = {str(v) for v in valores}
            # Nombre efectivo: el cubo vacío se llama «sin
            # <columna en llano>» en el desglose, como lo pulsa
            # la persona; el nombre crudo también casa.
            nombre = (
                str(valor) if not es_vacio(valor) else None
            )
            if filtro.get("excluir"):
                # «Otros» del top 10: pasa todo menos las
                # nombradas excluidas.
                if nombre is not None and nombre in textos:
                    return False
                if nombre is None and (
                    f"sin {_nombre_llano(columna)}" in textos
                    or f"sin {columna}" in textos
                ):
                    return False
            elif nombre is None:
                if (
                    f"sin {_nombre_llano(columna)}" not in textos
                    and f"sin {columna}" not in textos
                ):
                    return False
            elif nombre not in textos:
                return False
        if filtro.get("desde") is not None or filtro.get("hasta") is not None:
            tipo = next(
                (c["tipo"] for c in perfil["columnas"] if c["nombre"] == columna),
                "numero",
            )
            numero = _numero(valor, tipo)
            if numero is None:
                return False
            if filtro.get("desde") is not None and numero < float(filtro["desde"]):
                return False
            if filtro.get("hasta") is not None and numero > float(filtro["hasta"]):
                return False
    return True


def _perfil_columna(perfil: dict, nombre: str | None) -> dict:
    return next((c for c in perfil["columnas"] if c["nombre"] == nombre), {})


def _agregacion_de(perfil: dict, medida: str | None, receta: dict | None = None) -> str:
    if receta and receta.get("agregacion"):
        return str(receta["agregacion"])
    return str(_perfil_columna(perfil, medida).get("agregacion") or "suma")


#  (edición y procedencia): la receta guarda también cómo se
# agrega, cómo se presenta y contra qué se compara, y si el título
# es automático o puesto por la persona. Sin estos campos, una
# pieza guardada antes sigue calculando igual que hasta ahora.
AGREGACIONES_RECETA = ("suma", "media", "porcentaje", "conteo", "maximo", "minimo")
FORMATOS_RECETA = ("numero", "moneda", "porcentaje")
MODOS_COMPARACION_RECETA = ("periodo_anterior", "objetivo", "ninguna")
_ROLES_CON_AGREGACION = (
    "indicador_medida", "indicador_media", "indicador_maximo",
    "tendencia", "desglose", "segunda_dimension", "geo",
    "booleana_grafico", "barras_apiladas", "mapa_calor",
)
_ETIQUETA_AGREGACION = {
    "suma": "Suma", "media": "Media", "porcentaje": "Media",
    "conteo": "Filas con valor de", "maximo": "Mayor", "minimo": "Menor",
}


def _rol_efectivo(receta: dict) -> str | None:
    rol = receta.get("rol")
    if rol == "grafico_manual":
        return {
            "linea": "tendencia", "barras": "desglose",
            "anillo": "desglose", "mapa": "geo",
            "dispersion": "dispersion",
            "barras_apiladas": "barras_apiladas",
            "mapa_calor": "mapa_calor",
        }.get(str(receta.get("subtipo")), "desglose")
    return rol


def _agregacion_efectiva(perfil: dict, medida: str | None, receta: dict) -> str:
    """Agregación que de verdad se calcula, sin mentir con la columna.

    Una nota o un porcentaje nunca se suma aunque la receta lo pida
    (se promedia y la procedencia lo declara); el rol heredado
    media/máximo manda si la receta aún no trae agregación.
    """
    pedida = receta.get("agregacion")
    if pedida not in AGREGACIONES_RECETA:
        pedida = None
    rol = _rol_efectivo(receta)
    if pedida is None:
        if rol == "indicador_media":
            pedida = "media"
        elif rol == "indicador_maximo":
            pedida = "maximo"
        else:
            pedida = _agregacion_de(perfil, medida, None)
    de_columna = _perfil_columna(perfil, medida).get("agregacion")
    if pedida == "suma" and de_columna in ("media", "porcentaje"):
        return str(de_columna)
    if pedida == "porcentaje" and de_columna != "porcentaje":
        return "media"
    return str(pedida)


def _formato_efectivo(perfil: dict, medida: str | None, receta: dict,
                      agregacion: str) -> str:
    """Formato de presentación coherente con la cifra calculada."""
    perfil_medida = _perfil_columna(perfil, medida)
    if agregacion == "conteo":
        return "numero"
    if agregacion == "porcentaje" or perfil_medida.get("tipo") == "porcentaje":
        return "porcentaje"
    pedido = receta.get("formato")
    if pedido in ("numero", "moneda"):
        return str(pedido)
    # «porcentaje» solo viste una cifra que ya es porcentaje; una
    # suma de dinero con % detrás mentiría, así que cae al de la
    # columna y la procedencia declara el formato usado.
    return "moneda" if perfil_medida.get("es_dinero") else "numero"


def _valor_agregado(acumulado: float, hay: bool, cuantos: int,
                    maximo: float | None, minimo: float | None,
                    agregacion: str, escala: float) -> float | None:
    """Valor de un grupo ya acumulado según la agregación de la receta."""
    if not hay:
        return None
    if agregacion in ("media", "porcentaje"):
        return escala * acumulado / cuantos if cuantos else None
    if agregacion == "conteo":
        return float(cuantos)
    if agregacion == "maximo":
        return escala * maximo if maximo is not None else None
    if agregacion == "minimo":
        return escala * minimo if minimo is not None else None
    return acumulado


def _nombre_agregado(medida: str | None, agregacion: str) -> str:
    if not medida:
        return "Filas"
    return f"{_ETIQUETA_AGREGACION.get(agregacion, 'Suma')} de {_nombre_llano(medida)}" \
        if agregacion != "conteo" else f"Filas con {_nombre_llano(medida)}"


def _titulo_pregunta_medida(medida: str | None, agregacion: str) -> str:
    """Título-pregunta del indicador: la pieza responde
    una pregunta en llano, no etiqueta un cálculo."""
    if not medida:
        return "¿Cuántas filas?"
    llano = _nombre_llano(medida)
    if agregacion == "suma":
        return f"¿Cuánto {llano} en total?"
    if agregacion in ("media", "porcentaje"):
        return f"¿Media de {llano}?"
    if agregacion == "maximo":
        return f"¿Mayor {llano}?"
    if agregacion == "minimo":
        return f"¿Menor {llano}?"
    if agregacion == "conteo":
        return f"¿Cuántas filas con {llano}?"
    return f"¿Cuánto {llano}?"


def _titulo_pregunta_reparto(columna: str, cardinalidad: int = 0,
                             geografica: bool = False) -> str:
    if geografica:
        # Un solo nombre: la pieza nace mirando comunidades y
        # Propuesta, guía y pieza dicen lo mismo.
        return "¿Dónde pasa? Mapa por comunidades"
    if cardinalidad > 20:
        return f"¿Top 10 de {_nombre_llano(columna)} y otros?"
    return f"¿Cómo se reparte por {_nombre_llano(columna)}?"


def _titulo_en_muestra(titulo: str) -> str:
    """Título veraz con muestra guardada: ninguna cifra de
    la muestra se titula como total; el título guardado no se toca,
    solo el visible de esta mirada."""
    if " en total?" in titulo:
        return titulo.replace(" en total?", " en la muestra?")
    if titulo == "¿Cuántas filas?":
        return "¿Cuántas filas en la muestra?"
    if titulo.startswith("¿Parte del todo por "):
        return titulo.replace("¿Parte del todo por ",
                              "¿Parte de la muestra por ", 1)
    if titulo == "¿Qué filas lo forman?":
        return "¿Qué filas de la muestra lo forman?"
    if titulo.endswith("?"):
        return titulo[:-1] + " en la muestra?"
    return titulo + " (en la muestra)"


def _declaracion_muestra_corta(perfil: dict) -> str | None:
    """Declaración visible de la muestra: tamaño de la
    muestra y filas reales, para que ninguna cifra de la muestra se
    lea como total dentro de su pieza."""
    if perfil.get("limite_modo") != "muestra":
        return None
    reales = int(perfil.get("limite_total_real")
                 or perfil.get("num_filas") or 0)
    return (
        f"Cifras de la muestra declarada de "
        f"{_miles(int(perfil.get('filas_guardadas') or 0))} filas "
        f"de {_miles(reales)} reales: no es el total.")


def titulo_automatico_pieza(pieza: dict, perfil: dict) -> str | None:
    titulo = _titulo_automatico_base(pieza, perfil)
    if titulo and perfil.get("limite_modo") == "muestra":
        return _titulo_en_muestra(titulo)
    return titulo


def _titulo_automatico_base(pieza: dict, perfil: dict) -> str | None:
    """Título que dice lo que la pieza calcula hoy.

    Solo para piezas de la salida: una manual o del banco lleva el
    título de su productor y aquí no se inventa ninguno.
    """
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    rol = _rol_efectivo(receta)
    if not rol:
        return None
    medida = receta.get("medida") or perfil.get("medida_principal") \
        or perfil.get("medida_media")
    columna = receta.get("columna")
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    if rol in ("indicador_medida", "indicador_media", "indicador_maximo"):
        return _titulo_pregunta_medida(medida, agregacion)
    if rol == "indicador_registros":
        return "¿Cuántas filas?"
    if rol == "indicador_booleana" and columna:
        return f"¿% {_nombre_llano(columna)}?"
    if rol == "indicador_distintos" and columna:
        return f"¿Valores distintos de {_nombre_llano(columna)}?"
    if rol == "indicador_anio":
        nombre = columna or medida
        return f"¿{_nombre_llano(nombre).capitalize()} más reciente?" if nombre else None
    if rol == "tendencia":
        return ("¿Cómo va " + (_nombre_llano(medida) if medida else "el volumen")
                + " en el tiempo?")
    if rol in ("desglose", "segunda_dimension", "booleana_grafico") and columna:
        if receta.get("subtipo") == "anillo":
            return f"¿Parte del todo por {_nombre_llano(columna)}?"
        cardinalidad = next(
            (c["cardinalidad"] for c in perfil["columnas"]
             if c["nombre"] == columna), 0)
        return _titulo_pregunta_reparto(columna, cardinalidad)
    if rol == "geo" and columna:
        return _titulo_pregunta_reparto(columna, geografica=True)
    if rol == "barras_apiladas" and columna and receta.get("columna2"):
        return (f"¿Cómo se compone {_nombre_llano(columna)} por "
                f"{_nombre_llano(receta['columna2'])}?")
    if rol == "mapa_calor" and columna and receta.get("columna2"):
        return (f"¿Cómo cruzan {_nombre_llano(columna)} y "
                f"{_nombre_llano(receta['columna2'])}?")
    if rol == "mapa_puntos":
        return "¿Dónde pasa? Mapa de puntos"
    if rol == "dispersion" and medida and columna:
        return f"¿{_nombre_llano(medida).capitalize()} frente a {_nombre_llano(columna)}?"
    if rol == "detalle":
        return "¿Qué filas lo forman?"
    if rol == "alertas":
        return "¿Algo que avisar?"
    return None


def _es_cubo_sin(columna: str, valor: Any) -> bool:
    """¿El valor es el cubo vacío «sin <columna>» del desglose?"""
    return str(valor) in (
        f"sin {_nombre_llano(columna)}", f"sin {columna}")


def _lado_actual_comparacion(
    comparacion: dict,
    filtros_extra: list[dict] | None,
) -> tuple[str, list[Any]]:
    """De quién es la cifra con «otra categoría».

    Devuelve (tipo, valores): «elegida» si la comparación trae
    elegida guardada en la ventana (Sevilla frente a Cádiz en
    un gesto, sin depender del filtro principal); si no,
    «elegidas» de filtro/cruce de esa columna sin la de
    comparación (regla de siempre, definiciones guardadas
    incluidas); «misma» si la elegida ya es la de comparación
    (aviso en llano, sin delta cero fingido); «resto» si nadie
    ha elegido lado. Un cruce «Otros» que excluye no elige
    lado: excluye, no nombra la cifra.
    """
    columna_comp = str(comparacion["columna"])
    valor_comp = comparacion["valor"]
    elegida = comparacion.get("elegida")
    if elegida is not None:
        # "" es resto elegido a propósito en la ventana: gana a
        # las elegidas de filtro/cruce, no es un valor vacío.
        if elegida == "":
            return "resto", []
        if str(elegida) == str(valor_comp):
            return "misma", [elegida]
        return "elegida", [elegida]
    elegidas: list[Any] = []
    for filtro_comp in filtros_extra or []:
        if (
            filtro_comp.get("columna") == columna_comp
            and filtro_comp.get("valores")
            and not filtro_comp.get("excluir")
        ):
            elegidas = list(filtro_comp["valores"])
    if elegidas:
        propias = [v for v in elegidas if str(v) != str(valor_comp)]
        if not propias:
            return "misma", elegidas
        return "elegidas", propias
    return "resto", []


def _recorte_otra_categoria(
    indices: list[int],
    salida: dict,
    perfil: dict,
    filtros_extra: list[dict] | None,
    comparacion: dict | None,
    indices_base: list[int] | None = None,
) -> tuple[list[int], str | None]:
    """Universo de la cifra con «otra categoría».

    Misma regla que el indicador: con elegida guardada o
    categorías elegidas, la cifra es de ese lado; sin elegida,
    del resto. Devuelve (índices recortados, de quién es la
    cifra) o (índices, None) si no hay recorte que aplicar.
    Con elegida guardada manda la comparación: ``indices_base``
    es el periodo sin los filtros de la propia columna, para
    que un filtro/cruce de esa columna no recorte un lado sí y
    el otro no (el chip sigue declarado en la barra).
    """
    if (
        not comparacion
        or comparacion.get("modo") != "categoria"
        or not comparacion.get("columna")
        or comparacion.get("valor") is None
    ):
        return indices, None
    columna_comp = str(comparacion["columna"])
    valor_comp = comparacion["valor"]
    tipo, propias = _lado_actual_comparacion(comparacion, filtros_extra)
    todas = salida.get("filas") or []
    if tipo == "misma":
        # La cifra sigue siendo de la elegida (Sevilla), aunque
        # no haya comparación que hacer contra ella misma: el
        # detalle cuadra con el indicador y lo declara.
        if comparacion.get("elegida") is not None and indices_base is not None:
            indices = [
                i for i in indices_base
                if _pasa_filtros(
                    todas[i],
                    [{"columna": columna_comp, "valores": [valor_comp]}],
                    perfil,
                )
            ]
        return indices, f"{_nombre_llano(columna_comp)} = {valor_comp}"
    if tipo in ("elegida", "elegidas"):
        base = indices_base if (
            tipo == "elegida" and indices_base is not None) else indices
        recortados = [
            i
            for i in base
            if _pasa_filtros(
                todas[i],
                [{"columna": columna_comp, "valores": propias}],
                perfil,
            )
        ]
        actual = (
            f"{_nombre_llano(columna_comp)} = {propias[0]}"
            if len(propias) == 1
            else f"{_nombre_llano(columna_comp)} en "
            + ", ".join(str(v) for v in propias)
        )
        return recortados, actual
    # Resto: todo lo que no es el valor de comparación; si ese
    # valor es el cubo «sin <columna>», las vacías son el lado
    # comparado y quedan fuera del resto, no dentro.
    cubo_sin = _es_cubo_sin(columna_comp, valor_comp)
    # Resto elegido a propósito («»): manda la comparación
    # sobre filtro/cruce de su columna, como la elegida.
    base_resto = indices_base if (
        comparacion.get("elegida") == ""
        and indices_base is not None) else indices
    recortados = [
        i
        for i in base_resto
        if (
            not es_vacio(todas[i].get(columna_comp))
            if cubo_sin
            else es_vacio(todas[i].get(columna_comp))
            or str(todas[i].get(columna_comp)) != str(valor_comp)
        )
    ]
    return recortados, (
        f"resto de {_nombre_llano(columna_comp)} "
        f"(todo lo que no es {valor_comp})"
    )


def _nota_alcance_comparacion(comparacion: dict | None) -> str | None:
    """Alcance visible de la pieza que no recorta.

    Con «otra categoría» puesta, indicadores y detalle miran
    el resto o la elegida; el resto de piezas sigue en su
    universo (total con los filtros puestos, todo el rango en
    la tendencia, salud en alertas) y lo dice en su texto
    visible, no solo en la procedencia: ninguna pieza enseña
    el total sin decirlo mientras el indicador dice «resto».
    """
    if (
        not comparacion
        or comparacion.get("modo") != "categoria"
        or not comparacion.get("columna")
        or comparacion.get("valor") is None
    ):
        return None
    return (
        "Sigue en el total: la comparación con otra categoría "
        "recorta los indicadores y el detalle, no esta pieza."
    )


_NOTA_ALCANCE_CORTA = (
    "Sigue en el total, sin recortar por la comparación.")


def _procedencia_receta(pieza: dict, salida: dict, perfil: dict,
                        seleccion_periodo: Any = None,
                        filtros_extra: list[dict] | None = None,
                        comparacion: dict | None = None) -> str:
    """Procedencia regenerada de la receta vigente.

    Antes el texto nacía al componer y quedaba obsoleto al cambiar
    medida o agregación en Modificar: ahora cada recálculo lo dice
    con la receta y los filtros de hoy.
    """
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    rol = _rol_efectivo(receta)
    medida = receta.get("medida") or perfil.get("medida_principal") \
        or perfil.get("medida_media")
    columna = receta.get("columna")
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    formato = _formato_efectivo(perfil, medida, receta, agregacion)
    verbo = {
        "suma": "suma", "media": "media", "porcentaje": "media",
        "conteo": "conteo de filas con valor", "maximo": "mayor valor",
        "minimo": "menor valor",
    }.get(agregacion, "suma")
    if rol == "indicador_registros":
        calculo = "conteo de filas del periodo"
    elif rol == "indicador_booleana" and columna:
        calculo = f"porcentaje de filas con «{columna}» en sí"
    elif rol == "indicador_distintos" and columna:
        calculo = f"conteo de valores distintos de «{columna}»"
    elif rol == "indicador_anio":
        calculo = f"«{columna or medida}» más reciente (un año no se suma)"
    elif rol == "detalle":
        calculo = "filas de la salida tal cual, para cuadrar las cifras"
        if perfil.get("temporal"):
            calculo += (
                f", ordenadas por «{perfil['temporal']}» de menor a mayor"
            )
    elif rol == "alertas":
        calculo = "salud mínima y frescura de la salida"
    elif rol == "mapa_puntos" and columna and receta.get("columna2"):
        calculo = (f"un punto por fila en su sitio: «{columna}» "
                   f"(longitud) y «{receta['columna2']}» (latitud)")
    elif rol == "dispersion" and medida and columna:
        calculo = f"un punto por fila: «{columna}» frente a «{medida}»"
    elif medida:
        calculo = f"{verbo} de «{medida}»"
        if rol == "tendencia":
            calculo += " por periodo"
        elif columna:
            calculo += f" agrupada por «{columna}»"
            if receta.get("columna2"):
                calculo += f" y «{receta['columna2']}»"
        if rol in _ROLES_CON_AGREGACION:
            calculo += f", en formato {formato}"
            pedida = receta.get("agregacion")
            if pedida == "suma" and agregacion in ("media", "porcentaje"):
                calculo += " (no se suma: es nota o porcentaje, se promedia)"
    else:
        calculo = "conteo de filas"
        if columna:
            calculo += f" agrupadas por «{columna}»"
    if rol and rol.startswith("indicador"):
        comp = receta.get("comparacion") or {}
        modo = comp.get("modo") if isinstance(comp, dict) else None
        if modo == "ninguna":
            calculo += "; sin comparación, elegido en «Editar pieza»"
        elif modo == "objetivo":
            objetivo_txt = comp.get("objetivo")
            objetivo_llano = (
                f"{float(objetivo_txt):,.2f}".replace(",", "X")
                .replace(".", ",").replace("X", ".")
                if isinstance(objetivo_txt, int | float) else "sin cifra"
            )
            calculo += (f"; frente al objetivo {objetivo_llano} "
                        "puesto en «Editar pieza»")
        elif modo == "periodo_anterior":
            calculo += "; frente al periodo anterior, elegido en «Editar pieza»"
    texto = _procedencia(salida, perfil, calculo)
    # Estado vigente en llano, nunca la clave interna («ultimo»)
    # ni un «None» por el lado vacío del rango.
    if perfil.get("temporal"):
        if not seleccion_periodo or seleccion_periodo == "todo":
            texto += " Filtro de periodo: todo el periodo."
        elif seleccion_periodo == "ultimo":
            texto += " Filtro de periodo puesto: último periodo."
        else:
            etiqueta_sel = next(
                (pp["etiqueta"] for pp in perfil.get("periodos") or []
                 if pp["valor"] == seleccion_periodo),
                str(seleccion_periodo),
            )
            texto += f" Filtro de periodo puesto: {etiqueta_sel}."
    def _cifra_llana(valor: Any) -> str:
        numero = float(valor)
        if numero.is_integer():
            return _miles(numero)
        return (f"{numero:,.2f}".replace(",", "X")
                .replace(".", ",").replace("X", "."))
    for filtro in filtros_extra or []:
        columna_f = filtro.get("columna")
        if not columna_f:
            continue
        if filtro.get("valores"):
            texto += (f" Filtro puesto: {_nombre_llano(columna_f)} = "
                      + ", ".join(str(v) for v in filtro["valores"]) + ".")
        elif filtro.get("desde") is not None and filtro.get("hasta") is not None:
            texto += (f" Filtro puesto: {_nombre_llano(columna_f)} entre "
                      f"{_cifra_llana(filtro['desde'])} y "
                      f"{_cifra_llana(filtro['hasta'])}.")
        elif filtro.get("desde") is not None:
            texto += (f" Filtro puesto: {_nombre_llano(columna_f)} desde "
                      f"{_cifra_llana(filtro['desde'])}.")
        elif filtro.get("hasta") is not None:
            texto += (f" Filtro puesto: {_nombre_llano(columna_f)} hasta "
                      f"{_cifra_llana(filtro['hasta'])}.")
    # Las filas que forman la cifra, no solo
    # las de la salida (282) cuando el periodo mira 22. Mismo
    # universo que calcula la pieza: periodo + filtros extra.
    if rol == "alertas" and _nota_alcance_comparacion(comparacion):
        texto += (
            " La comparación con otra categoría recorta los "
            "indicadores y el detalle; las alertas miran la salud "
            "de la salida con los filtros puestos."
        )
    if rol not in ("alertas", "contexto"):
        _filas_p, _ant, _sin, indices_p, _indices_ant = _filas_periodo(
            salida, perfil, seleccion_periodo)
        todas_p = salida.get("filas") or []
        indices_periodo_p = list(indices_p)
        if filtros_extra:
            indices_p = [
                i for i in indices_p
                if _pasa_filtros(todas_p[i], filtros_extra, perfil)]
        # Con «otra categoría» la cifra es del
        # resto (20 filas), no del periodo entero (22): la
        # procedencia recorta igual que el indicador y el detalle.
        # Tendencia y desglose enseñan el total y lo dicen también
        # en su texto visible.
        if rol and (rol.startswith("indicador") or rol == "detalle"):
            base_p = indices_periodo_p
            if comparacion and comparacion.get("columna"):
                resto_p = [
                    f for f in (filtros_extra or [])
                    if f.get("columna") != comparacion["columna"]]
                base_p = [
                    i for i in indices_periodo_p
                    if not resto_p
                    or _pasa_filtros(todas_p[i], resto_p, perfil)]
            indices_p, actual_comp = _recorte_otra_categoria(
                indices_p, salida, perfil, filtros_extra, comparacion,
                indices_base=base_p)
            if actual_comp:
                texto += (
                    f" Comparación con otra categoría: la cifra es de "
                    f"{actual_comp}, frente a "
                    f"{_nombre_llano(str(comparacion['columna']))} = "
                    f"{comparacion['valor']} (mismo periodo)."
                )
        elif comparacion and comparacion.get("modo") == "categoria":
            texto += (
                " La comparación con otra categoría recorta los "
                "indicadores y el detalle; esta pieza sigue en el "
                + ("total de todo el rango." if rol == "tendencia"
                   else "total del periodo con los filtros puestos.")
            )
        total_salida = int(perfil.get("num_filas") or len(todas_p))
        if rol == "tendencia":
            # La línea recorre todo el rango pero solo con las
            # filas que pasan los filtros puestos (
            # ): con canal=Web son 120 de 431, no 431.
            filas_linea = (
                sum(1 for fila_l in todas_p
                    if _pasa_filtros(fila_l, filtros_extra, perfil))
                if filtros_extra else len(todas_p)
            )
            texto += (
                f" La línea enseña las {_plural(filas_linea, 'fila', 'filas')} "
                f"de todo el rango"
                + (f" que pasan los filtros puestos, de las "
                   f"{_miles(total_salida)} de la salida"
                   if filtros_extra else "")
                + f"; el resumen mira "
                f"{_plural(len(indices_p), 'fila', 'filas')} del periodo puesto."
            )
        elif len(indices_p) == len(todas_p):
            texto += (
                f" La cifra sale de las {_plural(len(indices_p), 'fila', 'filas')} "
                "de la salida."
            )
        else:
            texto += (
                f" La cifra sale de {_plural(len(indices_p), 'fila', 'filas')} "
                f"de las {_miles(total_salida)} de la salida, con el filtro puesto."
            )
    return texto


def _mini_tendencia_indicador(
    salida: dict,
    perfil: dict,
    medida: str | None,
    agregacion: str,
    escala: float,
    filtros_extra: list[dict] | None,
    cache: dict,
) -> list[dict[str, Any]]:
    """Mini-tendencia del indicador: últimos 12 periodos.

    Misma agregación y mismos filtros que la cifra grande (el
    periodo elegido no recorta la mini-tendencia: es el contexto
    de dónde viene la cifra). Un periodo sin valores es hueco
    (``valor: None``), nunca un cero inventado ni un puente.
    Sin columna temporal o con un solo periodo no hay mini:
    se devuelve vacío y el lienzo no pinta nada.
    """
    temporal = perfil.get("temporal")
    if not temporal:
        return []
    tipo_temporal = next(
        (c["tipo"] for c in perfil["columnas"] if c["nombre"] == temporal),
        "fecha",
    )
    tipo_medida = next(
        (c["tipo"] for c in perfil["columnas"] if c["nombre"] == medida),
        "numero",
    )
    granularidad = (perfil.get("rango_tiempo") or {}).get(
        "granularidad_comparacion"
    ) or "mes"
    fechas = cache.get("fechas", {}).get(temporal)
    numeros = cache.get("numeros", {}).get(medida) if medida else None
    grupos: dict[str, tuple] = {}
    for indice, fila in enumerate(salida.get("filas") or []):
        if filtros_extra and not _pasa_filtros(fila, filtros_extra, perfil):
            continue
        momento = (
            fechas[indice]
            if fechas is not None
            else _fecha(fila.get(temporal), tipo_temporal)
        )
        if momento is None:
            continue
        clave, etiqueta_p, inicio_p = _clave_periodo(momento, granularidad)
        if medida:
            peso = (
                numeros[indice]
                if numeros is not None
                else _numero(fila.get(medida), tipo_medida)
            )
        else:
            peso = 1.0
        _, acumulado, hay, _, cuantos, mayor, menor = grupos.get(
            clave, (etiqueta_p, 0.0, False, inicio_p, 0, None, None)
        )
        grupos[clave] = (
            etiqueta_p,
            acumulado + (peso if peso is not None else 0.0),
            hay or peso is not None,
            inicio_p,
            cuantos + (1 if peso is not None else 0),
            peso if mayor is None else max(mayor, peso)
            if peso is not None else mayor,
            peso if menor is None else min(menor, peso)
            if peso is not None else menor,
        )
    if len(grupos) < 2:
        return []
    ordenados = sorted(grupos.values(), key=lambda grupo: grupo[3])
    # Huecos entre el primero y el último también en la mini:
    # la línea se corta, no puentea (mismo criterio que tendencia).
    completos: list[tuple] = []
    por_inicio = {grupo[3]: grupo for grupo in ordenados}
    cursor, ultimo = ordenados[0][3], ordenados[-1][3]
    for _ in range(400):
        grupo = por_inicio.get(cursor)
        if grupo is None:
            _clave, etiqueta_p, _inicio = _clave_periodo(cursor, granularidad)
            completos.append((etiqueta_p, None))
        else:
            completos.append((
                grupo[0],
                _valor_agregado(
                    grupo[1], grupo[2], grupo[4], grupo[5], grupo[6],
                    agregacion, escala,
                ),
            ))
        if cursor >= ultimo:
            break
        cursor = _siguiente_periodo(cursor, granularidad)
    return [
        {"etiqueta": etiqueta_p, "valor": valor}
        for etiqueta_p, valor in completos[-12:]
    ]


def nombre_llano_columna(nombre: str) -> str:
    """Nombre de columna en lenguaje de negocio."""
    return _nombre_llano(nombre)


def agregacion_efectiva_receta(perfil: dict, medida: str | None,
                               receta: dict) -> str:
    """Agregación que de verdad calcula el panel para esta receta."""
    return _agregacion_efectiva(perfil, medida, receta)


def formato_efectivo_receta(perfil: dict, medida: str | None,
                            receta: dict, agregacion: str) -> str:
    """Formato con el que el panel enseña esta cifra."""
    return _formato_efectivo(perfil, medida, receta, agregacion)


def _valor_receta_en_indices(
    salida: dict, perfil: dict, receta: dict, indices: list[int]
) -> float | None:
    """La cifra de la receta sobre esas filas, como el indicador.

    Misma cuenta que ``_calcular_pieza_arranque`` para indicadores
    (suma/media/conteo/mayor/menor, booleana en%, distintos, filas):
    la regla de aviso no recalcula por otro camino o habría dos
    verdades de cifra.
    """
    filas = salida.get("filas") or []
    cache = _cache_de(perfil)
    rol = receta.get("rol")
    if rol == "indicador_registros":
        return float(len(indices))
    if rol == "indicador_booleana":
        columna = receta.get("columna")
        cache_b = cache.get("booleanos", {}).get(columna)
        if cache_b is not None:
            booleanos = [cache_b[i] for i in indices if cache_b[i] is not None]
        else:
            booleanos = [
                b for b in (_booleano(filas[i].get(columna)) for i in indices)
                if b is not None]
        return 100 * sum(booleanos) / len(booleanos) if booleanos else None
    if rol == "indicador_distintos":
        columna = receta.get("columna")
        valores_col = cache.get("valores", {}).get(columna)
        if valores_col is not None:
            valores = [valores_col[i] for i in indices]
        else:
            valores = [filas[i].get(columna) for i in indices]
        return float(len({
            v if isinstance(v, str | int | float | bool) else repr(v)
            for v in valores if not es_vacio(v)}))
    medida = receta.get("medida") or perfil.get("medida_principal") \
        or perfil.get("medida_media")
    if not medida:
        return float(len(indices))
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    escala = float(_perfil_columna(perfil, medida).get("escala_porcentaje") or 1)
    tipo_medida = _perfil_columna(perfil, medida).get("tipo") or "numero"
    numeros_cache = cache.get("numeros", {}).get(medida)
    if numeros_cache is not None:
        numeros = [numeros_cache[i] for i in indices
                   if numeros_cache[i] is not None]
    else:
        numeros = [
            n for n in (_numero(filas[i].get(medida), tipo_medida)
                        for i in indices) if n is not None]
    return _valor_agregado(
        sum(numeros), bool(numeros), len(numeros),
        max(numeros) if numeros else None,
        min(numeros) if numeros else None,
        agregacion, escala)
