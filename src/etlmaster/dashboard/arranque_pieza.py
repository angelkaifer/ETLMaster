"""Cálculo de la pieza de arranque desde su receta.

Indicadores y tendencia con su comparación, y el reparto por rol
hacia el cálculo de cada familia de pieza.
"""

from datetime import datetime
from typing import Any

from etlmaster.dominio.tipos import es_vacio

from .arranque_base import (
    _booleano,
    _cache_de,
    _clave_periodo,
    _fecha,
    _miles,
    _nombre_llano,
    _numero,
    _origen_datos,
    _plural,
    _siguiente_periodo,
    _texto_extremos_en,
)
from .arranque_perfil import _filas_periodo
from .arranque_pieza_detalle import _pieza_alertas, _pieza_detalle
from .arranque_pieza_graficos import (
    _pieza_apiladas_calor,
    _pieza_desglose_geo,
    _pieza_dispersion,
    _pieza_mapa_puntos,
)
from .arranque_receta import (
    _NOTA_ALCANCE_CORTA,
    MODOS_COMPARACION_RECETA,
    _agregacion_efectiva,
    _datos_grafico,
    _formato_efectivo,
    _lado_actual_comparacion,
    _mini_tendencia_indicador,
    _nombre_agregado,
    _nota_alcance_comparacion,
    _pasa_filtros,
    _perfil_columna,
    _procedencia_receta,
    _recorte_otra_categoria,
    _sin_datos_indicador,
    _titulo_en_muestra,
    _valor_agregado,
    titulo_automatico_pieza,
)
from .arranque_series import (
    _aviso_periodo_parcial,
    _aviso_periodo_parcial_corto,
    _extremo_corto,
    _texto_contexto,
)
from .contrato import formatear_valor_indicador, producir_indicador


def _pieza_indicadores(
    pieza,
    salida,
    perfil,
    seleccion_periodo,
    filtros_extra,
    comparacion,
    receta,
    rol,
    filas,
    anteriores,
    sin_comparacion,
    indices,
    indices_ant,
    indices_periodo,
    medida,
    perfil_medida,
    agregacion,
    escala,
    formato,
    decimales,
    comp_receta,
    modo_comp_receta,
    cache,
    numeros_de,
) -> dict[str, Any]:
        # Con muestra guardada nunca se compara: el anterior
        # saldría de la muestra y el actual del total exacto.
        muestra = not perfil.get("completo", True)
        # Comparar con otra categoría: la cifra
        # grande NUNCA es el total que incluye a la categoría de
        # comparación. Si el filtro de esa columna trae elegidas,
        # la cifra es de las elegidas (sin la de comparación) frente
        # a la otra; si no trae ninguna, la cifra es del RESTO
        # (todo lo que no es esa categoría) frente a ella. Mismo
        # periodo y mismos demás filtros en los dos lados, y la
        # misma regla en TODOS los indicadores: el universo actual
        # se recorta aquí, antes de calcular valor y denominador.
        comp_categoria: dict[str, Any] | None = None
        if (
            comparacion
            and comparacion.get("modo") == "categoria"
            and comparacion.get("columna")
            and comparacion.get("valor") is not None
            and not muestra
        ):
            columna_comp = str(comparacion["columna"])
            valor_comp = comparacion["valor"]
            resto_filtros = [f for f in (filtros_extra or []) if f.get("columna") != columna_comp]
            todas_comp = salida.get("filas") or []
            # Base sin filtros de la propia columna: con elegida
            # guardada en la ventana manda la comparación en los
            # dos lados; sin ella, la regla de siempre.
            base_comp = [
                i for i in indices_periodo
                if not resto_filtros
                or _pasa_filtros(todas_comp[i], resto_filtros, perfil)
            ]
            tipo_lado, _propias = _lado_actual_comparacion(
                comparacion, filtros_extra)
            if tipo_lado == "misma":
                if comparacion.get("elegida") is not None:
                    indices = [
                        i for i in base_comp
                        if _pasa_filtros(
                            todas_comp[i],
                            [{"columna": columna_comp,
                              "valores": [valor_comp]}],
                            perfil,
                        )
                    ]
                    filas = [todas_comp[i] for i in indices]
                comp_categoria = {
                    "columna": columna_comp,
                    "valor": valor_comp,
                    "actual": f"{_nombre_llano(columna_comp)} = {valor_comp}",
                    "sin_comparacion": (
                        f"la categoría elegida ya es «{valor_comp}»: "
                        "elige otra para comparar, sin comparación"
                    ),
                }
            else:
                indices, actual_llano = _recorte_otra_categoria(
                    indices, salida, perfil, filtros_extra,
                    comparacion, indices_base=base_comp)
                filas = [todas_comp[i] for i in indices]
                comp_categoria = {
                    "columna": columna_comp,
                    "valor": valor_comp,
                    "actual": actual_llano,
                    "resto_filtros": resto_filtros,
                }
        denominador: str | None = None
        denominador_corto: str | None = None
        umbrales: tuple[float, float] | None = None
        direccion_semaforo = "mayor_mejor"
        titulo_visible: str | None = None
        sin_datos: str | None = None
        valor: float | None
        anterior: float | None
        if rol == "indicador_registros":
            # Con muestra guardada del almacén el conteo exacto es
            # el de la salida; pero en muestra de límite
            # ninguna cifra de la muestra es el total: cuenta las
            # filas de la muestra que se miran.
            if perfil.get("limite_modo") == "muestra":
                valor = float(len(filas))
            else:
                valor = (
                    float(perfil["num_filas"])
                    if muestra and not filtros_extra
                    else float(len(filas))
                )
            anterior = float(len(anteriores)) if anteriores and not muestra else None
            etiqueta, fmt, dec = (
                f"filas de la muestra de «{perfil['nombre']}»"
                if perfil.get("limite_modo") == "muestra"
                else f"filas de «{perfil['nombre']}»"), "numero", 0
            if muestra:
                sin_comparacion = (
                    "solo se guarda una muestra de las filas: sin comparación contra la muestra"
                )
        elif rol in ("indicador_media", "indicador_maximo", "indicador_medida"):
            # Una sola cuenta para suma/media/conteo/mayor/menor: la
            # agregación de la receta manda y el rol
            # heredado solo pone el defecto. Huecos no son cero.
            if medida:
                presentes = numeros_de(indices, filas)
                antes = numeros_de(indices_ant, anteriores)
                def agregado(numeros: list[float]) -> float | None:
                    return _valor_agregado(
                        sum(numeros), bool(numeros), len(numeros),
                        max(numeros) if numeros else None,
                        min(numeros) if numeros else None,
                        agregacion, escala)
                valor = agregado(presentes)
                anterior = agregado(antes)
                etiqueta = {
                    "suma": f"suma de {_nombre_llano(medida)}",
                    "media": f"media de {_nombre_llano(medida)} por fila",
                    "porcentaje": f"media de {_nombre_llano(medida)} por fila",
                    "conteo": f"filas con valor de {_nombre_llano(medida)}",
                    "maximo": f"mayor {_nombre_llano(medida)} de una fila",
                    "minimo": f"menor {_nombre_llano(medida)} de una fila",
                }.get(agregacion, f"suma de {_nombre_llano(medida)}")
                fmt, dec = formato, decimales
                if agregacion in ("media", "porcentaje") and presentes:
                    denominador = (
                        f"Entre {len(presentes)} de "
                        f"{_plural(len(filas), 'fila', 'filas')} con valor; "
                        "huecos no son cero."
                    )
                    denominador_corto = (
                        f"Entre {len(presentes)} de "
                        f"{_plural(len(filas), 'fila', 'filas')} con valor."
                    )
                if valor is None:
                    sin_datos = (
                        f"sin valores de «{medida}» en el periodo: no es un cero"
                    )
                elif anteriores and anterior is None:
                    sin_comparacion = (
                        f"el periodo anterior no tiene valores de «{medida}»: "
                        "sin comparación"
                    )
            else:
                valor = float(len(filas))
                anterior = float(len(anteriores)) if anteriores else None
                etiqueta, fmt, dec = "filas", "numero", 0
        elif rol == "indicador_booleana":
            columna = receta.get("columna")
            cache_b = cache.get("booleanos", {}).get(columna)

            def booleanos_de(indices_: list[int], filas_: list[dict]) -> list[bool]:
                if cache_b is not None:
                    return [cache_b[i] for i in indices_ if cache_b[i] is not None]
                return [b for b in (_booleano(f.get(columna)) for f in filas_) if b is not None]

            booleanos = booleanos_de(indices, filas)
            antes = booleanos_de(indices_ant, anteriores)
            valor = 100 * sum(booleanos) / len(booleanos) if booleanos else None
            anterior = 100 * sum(antes) / len(antes) if antes else None
            etiqueta, fmt, dec = f"filas con {_nombre_llano(columna)} en sí", "porcentaje", 1
            if booleanos:
                # Proporción con semáforo, con los
                # umbrales declarados en la propia pieza. Si el sí
                # es lo malo (devuelto, error…), menor es mejor:
                # 90% devuelto nunca es verde.
                direccion_semaforo = str(
                    _perfil_columna(perfil, columna).get("direccion") or "mayor_mejor"
                )
                if direccion_semaforo == "menor_mejor":
                    umbrales = (20.0, 50.0)
                    texto_umbrales = "verde hasta el 20 %, ámbar hasta el 50 %"
                else:
                    umbrales = (80.0, 50.0)
                    texto_umbrales = "verde desde el 80 %, ámbar desde el 50 %"
                denominador = (
                    f"{sum(booleanos)} de {_plural(len(booleanos), 'fila', 'filas')} "
                    f"en sí · {texto_umbrales}."
                )
                denominador_corto = (
                    f"{sum(booleanos)}/{len(booleanos)} en sí · "
                    + ("verde hasta 20 %, ámbar hasta 50 %."
                       if direccion_semaforo == "menor_mejor"
                       else "verde ≥80 %, ámbar ≥50 %.")
                )
            if valor is None:
                sin_datos = f"sin valores de «{columna}» en el periodo: no es un cero"
            elif anteriores and anterior is None:
                sin_comparacion = (
                    f"el periodo anterior no tiene valores de «{columna}»: sin comparación"
                )
        elif rol == "indicador_distintos":
            columna = receta.get("columna")
            valores_col = cache.get("valores", {}).get(columna)

            def distintos_de(indices_: list[int], filas_: list[dict]) -> float:
                if valores_col is not None:
                    return float(
                        len(
                            {
                                valores_col[i]
                                if isinstance(valores_col[i], str | int | float | bool)
                                else repr(valores_col[i])
                                for i in indices_
                                if not es_vacio(valores_col[i])
                            }
                        )
                    )
                return float(
                    len({repr(f.get(columna)) for f in filas_ if not es_vacio(f.get(columna))})
                )

            valor = distintos_de(indices, filas) if filas else None
            anterior = distintos_de(indices_ant, anteriores) if anteriores else None
            etiqueta, fmt, dec = f"valores distintos de {_nombre_llano(columna)}", "numero", 0
            if perfil.get("limite_modo") == "agregar":
                # Al agregar, la columna que no forma grupo
                # (cliente) va vacía en cada grupo y contar sus
                # valores daba 0, contra lo declarado («cuentan
                # grupos»). Cuenta los grupos del recorte mirado;
                # si la columna sí forma grupo (provincia), sus
                # valores distintos reales se conservan.
                if filas and all(es_vacio(f.get(columna)) for f in filas):
                    valor = float(len(filas))
                    etiqueta = (
                        "grupos tras agregar, no valores distintos de "
                        f"{_nombre_llano(columna)}")
                if anteriores and all(
                        es_vacio(f.get(columna)) for f in anteriores):
                    anterior = float(len(anteriores))
            if not filas:
                sin_datos = "sin filas en el periodo: no es un cero"
        elif rol == "indicador_anio":
            columna = receta.get("columna") or medida
            cache_anio = cache.get("numeros", {}).get(columna)
            presentes_anio = (
                [cache_anio[i] for i in indices if cache_anio[i] is not None]
                if cache_anio is not None
                else []
            )
            antes_anio = (
                [cache_anio[i] for i in indices_ant if cache_anio[i] is not None]
                if cache_anio is not None
                else []
            )
            valor = max(presentes_anio) if presentes_anio else None
            anterior = max(antes_anio) if antes_anio else None
            etiqueta, fmt, dec = (f"{_nombre_llano(columna)} más reciente", "numero", 0)
            if valor is None:
                sin_datos = f"sin valores de «{columna}» en el periodo: no es un cero"
        if muestra and rol != "indicador_registros" and modo_comp_receta != "objetivo":
            anterior = None
            if modo_comp_receta != "ninguna":
                sin_comparacion = (
                    "solo se guarda una muestra de las filas: sin comparación contra la muestra"
                )
        if sin_datos is not None or valor is None:
            return _sin_datos_indicador(etiqueta, sin_datos or "sin datos en el periodo")
        etiqueta_comparacion = None
        if modo_comp_receta == "ninguna":
            anterior = None
            sin_comparacion = "sin comparación, elegido en «Editar pieza»"
            etiqueta_comparacion = sin_comparacion
        elif modo_comp_receta == "objetivo":
            try:
                anterior = float(comp_receta.get("objetivo"))
            except (TypeError, ValueError):
                anterior = None
            if anterior is not None:
                sin_comparacion = None
                etiqueta_comparacion = "frente al objetivo " + formatear_valor_indicador(
                    anterior, fmt, "EUR" if fmt == "moneda" else None, dec
                )
            else:
                sin_comparacion = "objetivo sin cifra en «Editar pieza»: sin comparación"
        elif comparacion and comparacion.get("modo") == "objetivo" and rol == "indicador_medida":
            # Real contra objetivo en un gesto: el objetivo
            # lo pone la persona; sin objetivo no se inventa ninguno.
            try:
                anterior = float(comparacion.get("objetivo"))
            except (TypeError, ValueError):
                anterior = None
            if anterior is not None:
                sin_comparacion = None
                etiqueta_comparacion = "frente al objetivo " + formatear_valor_indicador(
                    anterior, fmt, "EUR" if fmt == "moneda" else None, dec
                )
        elif comp_categoria is not None:
            columna_comp = comp_categoria["columna"]
            valor_comp = comp_categoria["valor"]
            if comp_categoria.get("sin_comparacion"):
                anterior = None
                sin_comparacion = comp_categoria["sin_comparacion"]
            else:
                otra = calcular_pieza_arranque(
                    pieza,
                    salida,
                    perfil,
                    seleccion_periodo,
                    filtros_extra=[
                        *comp_categoria["resto_filtros"],
                        {"columna": columna_comp, "valores": [valor_comp]},
                    ],
                    comparacion=None,
                )
                anterior = otra.get("valor")
                if anterior is not None:
                    sin_comparacion = None
                    etiqueta_comparacion = (
                        f"{comp_categoria['actual']} frente a "
                        f"{_nombre_llano(columna_comp)} = {valor_comp} "
                        "(mismo periodo)"
                    )
                else:
                    sin_comparacion = (
                        f"{comp_categoria['actual']} sin comparación: "
                        f"«{_nombre_llano(columna_comp)} = {valor_comp}» "
                        "no tiene valores en el periodo"
                    )
            # La cifra grande dice de quién es, no solo contra quién:
            # sin esto «Total de importe» parecía el total entero.
            nota_actual = f"Cifra de {comp_categoria['actual']}."
            denominador = f"{nota_actual} {denominador}" if denominador else nota_actual
            denominador_corto = (
                f"{nota_actual} {denominador_corto}" if denominador_corto else nota_actual
            )
        hay_comparacion = anterior is not None
        producida = producir_indicador(
            pieza["id"],
            pieza["titulo"],
            valor,
            formato=fmt,
            decimales=dec,
            etiqueta=etiqueta,
            valor_anterior=anterior,
            etiqueta_comparacion=(
                etiqueta_comparacion
                or (
                    "frente al tramo equivalente del periodo anterior"
                    if hay_comparacion
                    and _aviso_periodo_parcial(perfil, seleccion_periodo)
                    else "frente al periodo anterior"
                    if hay_comparacion
                    else (sin_comparacion or "sin periodo anterior con el que comparar")
                )
            ),
            umbral_ambar=umbrales[0] if umbrales else None,
            umbral_rojo=umbrales[1] if umbrales else None,
            direccion_semaforo=direccion_semaforo,
            posicion=pieza["posicion"],
            opciones=pieza.get("opciones") or {},
        )
        parcial = _aviso_periodo_parcial(perfil, seleccion_periodo)
        if parcial:
            # Frase completa y visible: semana
            # y año no dependían de que hubiera caída ni de la
            # cobertura para poder leerse; el corto truncado con
            # ellipsis no dejaba verificar la concordancia.
            denominador = f"{denominador} {parcial}" if denominador else parcial
            parcial_corto = _aviso_periodo_parcial_corto(perfil, seleccion_periodo)
            denominador_corto = (
                f"{denominador_corto} {parcial_corto}"
                if denominador_corto and parcial_corto else parcial_corto or denominador_corto
            )
            producida["datos"]["avisos"] = [parcial]
        if anterior is not None and anterior <= 0 and valor != anterior:
            nota_signo = "Sin % de variación: el valor anterior era cero o negativo."
            denominador = f"{denominador} {nota_signo}" if denominador else nota_signo
            denominador_corto = (
                f"{denominador_corto} Sin %: el anterior era cero o negativo."
                if denominador_corto else "Sin %: el anterior era cero o negativo."
            )
        # Extremo acotado: solo indicadores que agregan la medida
        # y solo si el extremo está en el periodo mirado; el
        # % pagado no hereda el aviso de importe.
        texto_ext_ind = (
            _texto_extremos_en(perfil_medida, numeros_de(indices, filas))
            if rol in ("indicador_medida", "indicador_media", "indicador_maximo")
            and medida else None
        )
        if texto_ext_ind:
            denominador = f"{texto_ext_ind} {denominador}" if denominador else texto_ext_ind
            extremo_corto = _extremo_corto(texto_ext_ind)
            denominador_corto = (
                f"{extremo_corto} {denominador_corto}"
                if denominador_corto else extremo_corto
            )
            producida["datos"]["avisos"] = [texto_ext_ind, *(producida["datos"].get("avisos") or [])]
        if denominador:
            producida["datos"]["resumen"] = denominador
            if denominador_corto and denominador_corto != denominador:
                producida["datos"].setdefault("extras", {})["resumen_corto"] = (
                    denominador_corto
                )
        if titulo_visible:
            producida["datos"].setdefault("extras", {})["titulo_visible"] = titulo_visible
        if rol == "indicador_anio":
            # Un año no lleva separador de miles: 2026, no 2.026.
            producida["datos"]["valor_formateado"] = str(int(valor))
            if producida["datos"]["comparacion"]["variacion_formateada"]:
                variacion = producida["datos"]["comparacion"]["variacion_absoluta"]
                producida["datos"]["comparacion"]["variacion_formateada"] = (
                    f"{variacion:+.0f} años" if variacion else "0 años"
                )
        if sin_comparacion and "ya no existe" in sin_comparacion:
            producida["datos"]["avisos"] = [sin_comparacion]
        # Delta +% + mini-tendencia y
        # palabra mejor/peor además de flecha y color. La
        # dirección viaja en extras (el contrato no cambia) y la
        # mini sale de los mismos filtros que la cifra.
        extras_ind = producida["datos"].setdefault("extras", {})
        extras_ind["direccion_comparacion"] = direccion_semaforo
        if rol in ("indicador_medida", "indicador_registros",
                   "indicador_media", "indicador_maximo"):
            mini = _mini_tendencia_indicador(
                salida, perfil,
                medida if rol != "indicador_registros" else None,
                agregacion if rol != "indicador_registros" else "suma",
                escala, filtros_extra, cache,
            )
            if mini:
                extras_ind["mini_tendencia"] = mini
        return producida["datos"]


def _pieza_tendencia(
    salida,
    perfil,
    seleccion_periodo,
    filtros_extra,
    comparacion,
    rol,
    medida,
    tipo_medida,
    perfil_medida,
    agregacion,
    escala,
    formato,
    cache,
    numeros_medida,
) -> dict[str, Any]:
        temporal = perfil["temporal"]
        tipo_temporal = next(p["tipo"] for p in perfil["columnas"] if p["nombre"] == temporal)
        granularidad = (perfil.get("rango_tiempo") or {}).get("granularidad") or "mes"
        clave_cache = (
            "tendencia",
            medida,
            agregacion,
            granularidad,
            repr(sorted(repr(f) for f in filtros_extra or [])),
        )
        if clave_cache in cache:
            ordenados = cache[clave_cache]
        else:
            fechas = cache.get("fechas", {}).get(temporal)
            # (etiqueta, suma, hay_valor, inicio): un periodo con
            # filas pero sin valores es hueco (None), no cero
            # medido. Y un periodo sin filas entre dos con
            # filas también es hueco nulo: la
            # línea no puentea dic→feb fingiendo continuidad.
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
                        numeros_medida[indice]
                        if numeros_medida is not None
                        else _numero(fila.get(medida), tipo_medida)
                    )
                else:
                    peso = 1.0
                _, acumulado, hay, _, cuantos, mayor, menor = grupos.get(
                    clave, (etiqueta_p, 0.0, False, inicio_p, 0, None, None)
                )
                # Con medida, una fila sin valor no suma nada (nunca 1):
                # el total de la tendencia cuadra con el indicador.
                # Nota/% se promedia por periodo, nunca se suma.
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
            ordenados = []
            if grupos:
                inicios = sorted(grupo[3] for grupo in grupos.values())
                agregacion_grupos = agregacion
                cursor, ultimo = inicios[0], inicios[-1]
                # Tope de seguridad: la granularidad ya acota el
                # rango (hora ≤2 días, mes ≤5 años…), pero un dato
                # raro no debe generar miles de cubetas.
                for _ in range(400):
                    clave, etiqueta_p, _ = _clave_periodo(cursor, granularidad)
                    grupo = grupos.get(clave)
                    if grupo and grupo[2]:
                        valor_p = _valor_agregado(
                            grupo[1], grupo[2], grupo[4], grupo[5], grupo[6],
                            agregacion_grupos, escala)
                    else:
                        valor_p = None
                    ordenados.append((etiqueta_p, valor_p))
                    if cursor >= ultimo:
                        break
                    cursor = _siguiente_periodo(cursor, granularidad)
            # Sin recorte silencioso: 60 meses entran y 60
            # puntos salen. Solo el tope de seguridad de cubetas
            # recorta, y entonces el resumen lo declara.
            cache[clave_cache] = ordenados
        nombre_y = _nombre_agregado(medida, agregacion)
        datos = _datos_grafico(
            "linea",
            temporal,
            nombre_y,
            [
                {"x": etiqueta_p, "y": valor, "serie": None, "extras": {}}
                for etiqueta_p, valor in ordenados
            ],
            [{temporal: etiqueta_p, nombre_y: valor} for etiqueta_p, valor in ordenados],
        )
        # La tendencia enseña todo el rango y lo declara en la
        # pieza; el filtro de periodo no la recorta en silencio.
        rango = perfil.get("rango_tiempo") or {}
        # Un solo día por horas se dice en llano: no hay
        # rango de fechas que recorrer ni anterior que comparar.
        unico_dia_horas = (
            len(perfil.get("periodos") or []) == 1
            and rango.get("granularidad_comparacion") == "dia"
            and granularidad == "hora"
        )
        if rango.get("desde"):
            desde = str(rango["desde"])[:10]
            hasta = str(rango.get("hasta"))[:10]
            recorte = "solo filas que pasan los filtros puestos; " if filtros_extra else ""
            if unico_dia_horas:
                datos["resumen"] = (
                    f"El único día de datos "
                    f"({desde[8:]}/{desde[5:7]}/{desde[:4]}), por horas: "
                    f"{recorte}sin día anterior con el que comparar."
                )
            else:
                datos["resumen"] = (
                    f"Todo el rango ({desde[8:]}/{desde[5:7]}/{desde[:4]} a "
                    f"{hasta[8:]}/{hasta[5:7]}/{hasta[:4]}): {recorte}"
                    "el filtro de periodo no recorta la tendencia."
                )
        else:
            datos["resumen"] = (
                "Todo el rango: "
                + ("solo filas que pasan los filtros puestos; " if filtros_extra else "")
                + "el filtro de periodo no recorta la tendencia."
            )
        datos.setdefault("extras", {})["formato_y"] = formato
        datos["extras"]["puntos"] = len(ordenados)
        # La tendencia mira todo el rango con los filtros puestos:
        # el extremo se anuncia solo si pasa esos filtros.
        if medida and numeros_medida is not None:
            valores_tend = (
                numeros_medida[i]
                for i, fila_t in enumerate(salida.get("filas") or [])
                if not filtros_extra or _pasa_filtros(fila_t, filtros_extra, perfil)
            )
        elif medida:
            valores_tend = (
                _numero(fila_t.get(medida), tipo_medida)
                for fila_t in salida.get("filas") or []
                if not filtros_extra or _pasa_filtros(fila_t, filtros_extra, perfil)
            )
        else:
            valores_tend = ()
        texto_ext_tend = _texto_extremos_en(perfil_medida, valores_tend) if medida else None
        if texto_ext_tend:
            datos["resumen"] = f"{texto_ext_tend} {datos['resumen']}"
            datos["avisos"] = [texto_ext_tend, *(datos.get("avisos") or [])]
        parcial_tend = _aviso_periodo_parcial(perfil, seleccion_periodo)
        if parcial_tend and parcial_tend not in datos["resumen"]:
            # La tendencia pinta su resumen entero (sin ellipsis):
            # ahí la frase de semana/año se lee y se verifica.
            datos["resumen"] += f" {parcial_tend}"
            if parcial_tend not in (datos.get("avisos") or []):
                datos["avisos"] = [*(datos.get("avisos") or []), parcial_tend]
        # Primera cubeta parcial: la
        # semana del 15/06 con datos desde el 20/06 no es una
        # subida al arrancar; se declara en el resumen.
        primera_parcial = None
        if rango.get("desde") and not rango.get("foto_periodica"):
            try:
                desde_dt = datetime.fromisoformat(str(rango["desde"]))
                _c, etiqueta_primera, inicio_primera = _clave_periodo(
                    desde_dt, granularidad
                )
                if desde_dt.date() > inicio_primera.date():
                    primera_parcial = (
                        f"Primera cubeta parcial ({etiqueta_primera}): "
                        f"los datos empiezan el {desde_dt.strftime('%d/%m/%Y')}."
                    )
            except ValueError:
                primera_parcial = None
        if primera_parcial:
            datos["resumen"] += f" {primera_parcial}"
        corto_tend = [
            _extremo_corto(texto_ext_tend),
            "Primera cubeta parcial." if primera_parcial else None,
            (
                "El único día de datos, por horas"
                + (" con los filtros puestos" if filtros_extra else "")
                + "; sin día anterior."
            ) if unico_dia_horas else (
                "Todo el rango"
                + (" con los filtros puestos" if filtros_extra else "")
                + "; el periodo no la recorta."
            ),
            _aviso_periodo_parcial_corto(perfil, seleccion_periodo),
        ]
        huecos = [etiqueta_p for etiqueta_p, valor in ordenados if valor is None]
        if huecos:
            # Aviso con nombre: qué periodo falta y que la
            # línea se corta ahí, no puentea el hueco.
            nombrados = ", ".join(huecos[:4]) + (
                f" y {len(huecos) - 4} más" if len(huecos) > 4 else ""
            )
            datos["resumen"] += (
                f" Sin filas o sin valores en {nombrados}: hueco en la "
                "línea, no cero ni puente entre periodos."
            )
            datos["avisos"] = [datos["resumen"]]
            datos.setdefault("extras", {})["huecos"] = huecos
            corto_tend.append(f"Hueco en {nombrados}: no es cero.")
        nota_alcance = _nota_alcance_comparacion(comparacion)
        if nota_alcance:
            # la línea sigue en el total de todo
            # el rango mientras el indicador dice resto/elegida;
            # se declara en el resumen visible, no solo en la
            # procedencia.
            datos["resumen"] += f" {nota_alcance}"
            corto_tend.append(_NOTA_ALCANCE_CORTA)
        datos.setdefault("extras", {})["resumen_corto"] = " ".join(
            parte for parte in corto_tend if parte
        )
        return datos


def _calcular_pieza_arranque(
    pieza: dict,
    salida: dict,
    perfil: dict,
    seleccion_periodo: Any = None,
    filtros_extra: list[dict] | None = None,
    comparacion: dict | None = None,
) -> dict[str, Any]:
    """Datos reales de una pieza del arranque desde su receta.

    Si la salida no tiene filas guardadas completas, no se presenta un
    agregado de la muestra como total ni se compara contra la muestra
un periodo sin valores se declara sin datos, no como cero
    medido.
    """
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    rol = receta.get("rol")
    subtipo_forzado = receta.get("subtipo") if rol == "grafico_manual" else None
    if rol == "grafico_manual":
        # Catálogo manual: cada subtipo nace de una receta
        # recalculable desde columnas compatibles, nunca de datos
        # de ejemplo. El productor es el mismo del arranque.
        rol = {
            "linea": "tendencia",
            "barras": "desglose",
            "anillo": "desglose",
            "mapa": "geo",
            "dispersion": "dispersion",
            "barras_apiladas": "barras_apiladas",
            "mapa_calor": "mapa_calor",
        }.get(str(subtipo_forzado), "desglose")
    filas, anteriores, sin_comparacion, indices, indices_ant = _filas_periodo(
        salida, perfil, seleccion_periodo
    )
    # Periodo sin filtros: base de la comparación con elegida
    # guardada, donde manda la comparación y no un filtro/cruce
    # de la propia columna comparada.
    indices_periodo = list(indices)
    if filtros_extra:
        # Categoría/rango/cruce recortan el periodo Y su anterior
        # con la misma regla, o la comparación mezclaría universos.
        todas = salida.get("filas") or []
        indices = [i for i in indices if _pasa_filtros(todas[i], filtros_extra, perfil)]
        indices_ant = [i for i in indices_ant if _pasa_filtros(todas[i], filtros_extra, perfil)]
        anteriores = [todas[i] for i in indices_ant]
        # «filas» es el universo filtrado, alineado con «indices»:
        # sin esto Filas contaba el periodo entero aunque hubiera
        # filtro de categoría/rango y el desglose
        # leía filas[posicion] de otro universo.
        filas = [todas[i] for i in indices]
    medida = receta.get("medida") or perfil.get("medida_principal") or perfil.get("medida_media")
    tipo_medida = next((p["tipo"] for p in perfil["columnas"] if p["nombre"] == medida), "numero")
    perfil_medida = _perfil_columna(perfil, medida)
    agregacion = _agregacion_efectiva(perfil, medida, receta)
    escala = float(perfil_medida.get("escala_porcentaje") or 1)
    formato = _formato_efectivo(perfil, medida, receta, agregacion)
    decimales = (
        1
        if formato == "porcentaje"
        else 0
        if agregacion == "conteo"
        or (tipo_medida == "entero" and agregacion == "suma")
        else 2
    )
    # Comparación de la pieza: si la receta la fija, manda
    # sobre la comparación global del panel para esta pieza.
    comp_receta = receta.get("comparacion")
    modo_comp_receta = (
        comp_receta.get("modo")
        if isinstance(comp_receta, dict)
        and comp_receta.get("modo") in MODOS_COMPARACION_RECETA
        else None
    )
    if modo_comp_receta:
        comparacion = None
    cache = _cache_de(perfil)
    numeros_medida = cache.get("numeros", {}).get(medida) if medida else None

    def numeros_de(indices_: list[int], filas_: list[dict]) -> list[float]:
        if numeros_medida is not None:
            return [numeros_medida[i] for i in indices_ if numeros_medida[i] is not None]
        return [n for n in (_numero(f.get(medida), tipo_medida) for f in filas_) if n is not None]

    if rol in (
        "indicador_medida",
        "indicador_registros",
        "indicador_media",
        "indicador_maximo",
        "indicador_booleana",
        "indicador_distintos",
        "indicador_anio",
    ):
        return _pieza_indicadores(
            pieza=pieza,
            salida=salida,
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            filtros_extra=filtros_extra,
            comparacion=comparacion,
            receta=receta,
            rol=rol,
            filas=filas,
            anteriores=anteriores,
            sin_comparacion=sin_comparacion,
            indices=indices,
            indices_ant=indices_ant,
            indices_periodo=indices_periodo,
            medida=medida,
            perfil_medida=perfil_medida,
            agregacion=agregacion,
            escala=escala,
            formato=formato,
            decimales=decimales,
            comp_receta=comp_receta,
            modo_comp_receta=modo_comp_receta,
            cache=cache,
            numeros_de=numeros_de)
    if rol == "tendencia":
        return _pieza_tendencia(
            salida=salida,
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            filtros_extra=filtros_extra,
            comparacion=comparacion,
            rol=rol,
            medida=medida,
            tipo_medida=tipo_medida,
            perfil_medida=perfil_medida,
            agregacion=agregacion,
            escala=escala,
            formato=formato,
            cache=cache,
            numeros_medida=numeros_medida)
    if rol in ("barras_apiladas", "mapa_calor"):
        return _pieza_apiladas_calor(
            comparacion=comparacion,
            receta=receta,
            rol=rol,
            filas=filas,
            indices=indices,
            medida=medida,
            tipo_medida=tipo_medida,
            agregacion=agregacion,
            escala=escala,
            formato=formato,
            cache=cache,
            numeros_medida=numeros_medida)
    if rol in ("desglose", "segunda_dimension", "geo", "booleana_grafico"):
        return _pieza_desglose_geo(
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            comparacion=comparacion,
            receta=receta,
            rol=rol,
            subtipo_forzado=subtipo_forzado,
            filas=filas,
            sin_comparacion=sin_comparacion,
            indices=indices,
            medida=medida,
            tipo_medida=tipo_medida,
            perfil_medida=perfil_medida,
            agregacion=agregacion,
            escala=escala,
            formato=formato,
            cache=cache,
            numeros_medida=numeros_medida,
            numeros_de=numeros_de)
    if rol == "mapa_puntos":
        return _pieza_mapa_puntos(
            perfil=perfil,
            comparacion=comparacion,
            receta=receta,
            rol=rol,
            filas=filas,
            indices=indices,
            cache=cache)
    if rol == "dispersion":
        return _pieza_dispersion(
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            comparacion=comparacion,
            receta=receta,
            rol=rol,
            filas=filas,
            indices=indices,
            medida=medida,
            tipo_medida=tipo_medida,
            formato=formato,
            cache=cache,
            numeros_medida=numeros_medida)
    if rol == "detalle":
        return _pieza_detalle(
            salida=salida,
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            filtros_extra=filtros_extra,
            comparacion=comparacion,
            rol=rol,
            sin_comparacion=sin_comparacion,
            indices=indices,
            indices_periodo=indices_periodo,
            cache=cache)
    if rol == "alertas":
        return _pieza_alertas(
            pieza=pieza,
            salida=salida,
            perfil=perfil,
            seleccion_periodo=seleccion_periodo,
            filtros_extra=filtros_extra,
            comparacion=comparacion,
            rol=rol,
            sin_comparacion=sin_comparacion)
    if rol == "contexto":
        return {
            "avisos": [],
            "supuestos": [],
            "resumen": None,
            "cuentas": None,
            "cifra": None,
            "texto": _texto_contexto(salida, perfil),
            "aviso": False,
            "motivo": None,
            "nivel": None,
        }
    return {
        "avisos": [],
        "supuestos": [],
        "resumen": None,
        "cuentas": None,
        "cifra": None,
        "texto": "Esta pieza del arranque ya no sabe de qué salida sale. "
        "Quítala o compone el panel de nuevo desde «Calcular».",
        "aviso": True,
        "motivo": "sin_salida",
        "nivel": "ambar",
    }


def calcular_pieza_arranque(
    pieza: dict,
    salida: dict,
    perfil: dict,
    seleccion_periodo: Any = None,
    filtros_extra: list[dict] | None = None,
    comparacion: dict | None = None,
) -> dict[str, Any]:
    """Datos de la pieza + procedencia y título de la receta vigente.

    Cada recálculo regenera «De dónde sale» y el título
    automático; un título manual se respeta y ningún
    ``titulo_visible`` lo pisa en silencio.
    """
    datos = _calcular_pieza_arranque(
        pieza, salida, perfil, seleccion_periodo,
        filtros_extra=filtros_extra, comparacion=comparacion,
    )
    if not isinstance(datos, dict):
        return datos
    extras = datos.get("extras")
    if not isinstance(extras, dict):
        extras = {}
        datos["extras"] = extras
    extras["origen"] = _origen_datos(salida, perfil)
    extras["procedencia"] = _procedencia_receta(
        pieza, salida, perfil, seleccion_periodo, filtros_extra,
        comparacion)
    dispersion = extras.get("dispersion")
    if dispersion and dispersion.get("muestra"):
        # La procedencia no dice «un
        # punto por fila» a secas enseñando una muestra: declara
        # cuántos puntos se enseñan de cuántas filas y que las
        # cifras miran el recorte entero.
        extras["procedencia"] = extras["procedencia"].replace(
            "un punto por fila: ",
            "un punto por fila de la muestra repartida: ", 1)
        extras["procedencia"] += (
            f" Se enseñan {_miles(dispersion['ensenados'])} puntos "
            "de muestra repartida de las "
            f"{_plural(dispersion['filas'], 'fila', 'filas')} con "
            "las dos cifras; rangos, medias y sumas por valor "
            "miran esas filas enteras del recorte, no la muestra.")
    receta = (pieza.get("opciones") or {}).get("arranque") or {}
    automatico = titulo_automatico_pieza(pieza, perfil)
    if automatico:
        extras["titulo_automatico"] = automatico
    if receta.get("titulo_manual"):
        extras.pop("titulo_visible", None)
    elif automatico and not extras.get("titulo_visible"):
        extras["titulo_visible"] = automatico
    elif (perfil.get("limite_modo") == "muestra"
            and extras.get("titulo_visible")):
        # El título visible que trae la pieza (top N) tampoco se
        # titula como total sobre la muestra.
        extras["titulo_visible"] = _titulo_en_muestra(
            str(extras["titulo_visible"]))
    return datos
