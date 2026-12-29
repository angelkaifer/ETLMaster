"""Cálculo de gráficos de la pieza de arranque.

Barras apiladas, mapa de calor, desglose, mapa geográfico, mapa de
puntos y dispersión, con la muestra declarada cuando la hay.
"""

from typing import Any

from etlmaster.dominio.tipos import es_vacio

from .arranque_base import _miles, _nombre_llano, _numero, _plural, _texto_extremos_en
from .arranque_receta import (
    _NOTA_ALCANCE_CORTA,
    _datos_grafico,
    _declaracion_muestra_corta,
    _nombre_agregado,
    _nota_alcance_comparacion,
    _perfil_columna,
    _valor_agregado,
)
from .arranque_series import _extremo_corto
from .geo import emparejar_geo
from .limites import PUNTOS_MUESTRA_GRAFICO, indices_muestra_repartida


def _pieza_apiladas_calor(
    comparacion,
    receta,
    rol,
    filas,
    indices,
    medida,
    tipo_medida,
    agregacion,
    escala,
    formato,
    cache,
    numeros_medida,
) -> dict[str, Any]:
        columna = receta.get("columna")
        columna2 = receta.get("columna2")
        valores_col = cache.get("valores", {}).get(columna)
        valores_col2 = cache.get("valores", {}).get(columna2)
        celdas: dict[tuple[str, str], tuple] = {}
        for posicion, indice in enumerate(indices):
            v1 = valores_col[indice] if valores_col is not None else filas[posicion].get(columna)
            v2 = valores_col2[indice] if valores_col2 is not None else filas[posicion].get(columna2)
            clave1 = f"sin {_nombre_llano(columna)}" if es_vacio(v1) else str(v1)
            clave2 = f"sin {_nombre_llano(columna2)}" if es_vacio(v2) else str(v2)
            peso = (
                (
                    numeros_medida[indice]
                    if numeros_medida is not None
                    else _numero(filas[posicion].get(medida), tipo_medida)
                )
                if medida
                else 1.0
            )
            acumulado, hay, cuantos, mayor, menor = celdas.get(
                (clave1, clave2), (0.0, False, 0, None, None))
            celdas[(clave1, clave2)] = (
                acumulado + (peso if peso is not None else 0.0),
                hay or peso is not None,
                cuantos + (1 if peso is not None else 0),
                peso if mayor is None else max(mayor, peso)
                if peso is not None else mayor,
                peso if menor is None else min(menor, peso)
                if peso is not None else menor,
            )

        def valor_celda(clave: tuple[str, str]) -> float | None:
            acumulado, hay, cuantos, mayor, menor = celdas[clave]
            return _valor_agregado(acumulado, hay, cuantos, mayor, menor,
                                   agregacion, escala)

        totales_x: dict[str, float] = {}
        totales_serie: dict[str, float] = {}
        for (c1, c2), _v in celdas.items():
            valor = valor_celda((c1, c2)) or 0.0
            totales_x[c1] = totales_x.get(c1, 0.0) + abs(valor)
            totales_serie[c2] = totales_serie.get(c2, 0.0) + abs(valor)
        xs = [c for c, _ in sorted(totales_x.items(), key=lambda kv: -kv[1])[:20]]
        series = [c for c, _ in sorted(totales_serie.items(), key=lambda kv: -kv[1])[:12]]
        recorte = len(totales_x) > len(xs) or len(totales_serie) > len(series)
        nombre_y = _nombre_agregado(medida, agregacion)
        # El gráfico enseña 20×12, pero el
        # resumen (mayor/menor y empates) y la tabla exacta miran
        # TODAS las combinaciones reales. Antes concluían sobre lo
        # enseñado: con 20 combinaciones provincia×municipio se
        # enseñaban 12 y el «menor» escondía la provincia entera
        # que quedaba fuera. La tabla completa se acota a 5.000
        # filas con corte declarado y cómo ver el resto.
        orden_x = {c: i for i, (c, _t) in enumerate(
            sorted(totales_x.items(), key=lambda kv: -kv[1]))}
        orden_serie = {c: i for i, (c, _t) in enumerate(
            sorted(totales_serie.items(), key=lambda kv: -kv[1]))}
        todas_celdas = sorted(
            ((c1, c2, valor_celda((c1, c2))) for (c1, c2) in celdas),
            key=lambda celda: (orden_x[celda[0]], orden_serie[celda[1]]))
        con_valor = [celda for celda in todas_celdas
                     if celda[2] is not None]
        total_combinaciones = len(todas_celdas)
        ensenadas = sum(1 for c1 in xs for c2 in series
                        if (c1, c2) in celdas)
        corte_tabla = total_combinaciones > 5000
        filas_tabla = todas_celdas[:5000]

        def _extremo_combinaciones(es_mayor: bool) -> dict | None:
            if not con_valor:
                return None
            valor = (max if es_mayor else min)(
                celda[2] for celda in con_valor)
            return {"valor": valor,
                    "nombres": [[c1, c2] for c1, c2, v in con_valor
                                if v == valor]}

        combinaciones = {
            "total": total_combinaciones,
            "ensenadas": ensenadas,
            "mayor": _extremo_combinaciones(True),
            "menor": _extremo_combinaciones(False),
            "tabla_filas": len(filas_tabla),
            "tabla_corte": corte_tabla,
        }

        def _nota_combinaciones() -> str:
            if not recorte and not corte_tabla:
                return ""
            # El parentético dice las
            # cuentas reales de esta configuración (provincia
            # tiene 4 categorías: «las 20 categorías» era falso).
            nota = (
                f" Se enseñan {_miles(ensenadas)} de "
                f"{_miles(total_combinaciones)} combinaciones de "
                f"{_nombre_llano(columna)} × "
                f"{_nombre_llano(columna2)} en el gráfico (las "
                f"{_miles(len(xs))} categorías de "
                f"«{_nombre_llano(columna)}» y {_miles(len(series))} "
                f"series de «{_nombre_llano(columna2)}» que más "
                f"pesan, de {_miles(len(totales_x))} y "
                f"{_miles(len(totales_serie))} en total); el mayor y "
                "el menor del resumen miran las "
                f"{_miles(total_combinaciones)} combinaciones "
                "reales, y ")
            if corte_tabla:
                nota += (
                    "la tabla exacta enseña las primeras 5.000 de "
                    f"{_miles(total_combinaciones)}; el resto se ve "
                    "exportando los datos del detalle filtrado "
                    "desde «Exportar».")
            else:
                nota += (
                    "la tabla exacta trae las "
                    f"{_miles(total_combinaciones)}.")
            return nota
        if rol == "mapa_calor":
            puntos_calor = []
            for c1 in xs:
                for c2 in series:
                    if (c1, c2) in celdas:
                        valor = valor_celda((c1, c2))
                        puntos_calor.append(
                            {
                                "x": c1,
                                "y": c2,
                                "serie": None,
                                "extras": {"valor": valor},
                            }
                        )
            datos_calor = _datos_grafico(
                "mapa_calor",
                str(columna),
                str(columna2),
                puntos_calor,
                [
                    {str(columna): c1, str(columna2): c2, nombre_y: valor}
                    for c1, c2, valor in filas_tabla
                ],
            )
            datos_calor["resumen"] = (
                f"{nombre_y} por {_nombre_llano(columna)} y "
                f"{_nombre_llano(columna2)}: el color es la cifra."
                + _nota_combinaciones()
            )
            datos_calor["tabla_exacta"]["columnas"] = [
                {"nombre": str(columna), "tipo": "texto"},
                {"nombre": str(columna2), "tipo": "texto"},
                {"nombre": nombre_y, "tipo": "numero"},
            ]
            datos_calor.setdefault("extras", {})["formato_y"] = formato
            datos_calor["extras"]["combinaciones"] = combinaciones
            nota_alcance = _nota_alcance_comparacion(comparacion)
            if nota_alcance:
                datos_calor["resumen"] += f" {nota_alcance}"
                datos_calor["extras"]["resumen_corto"] = (
                    _NOTA_ALCANCE_CORTA)
            return datos_calor
        puntos_apiladas = []
        for c1 in xs:
            for c2 in series:
                if (c1, c2) in celdas:
                    puntos_apiladas.append(
                        {
                            "x": c1,
                            "y": valor_celda((c1, c2)),
                            "serie": c2,
                            "extras": {},
                        }
                    )
        datos_apiladas = _datos_grafico(
            "barras_apiladas",
            str(columna),
            nombre_y,
            puntos_apiladas,
            [
                {str(columna): c1, str(columna2): c2,
                 nombre_y: valor}
                for c1, c2, valor in filas_tabla
            ],
        )
        datos_apiladas["resumen"] = (
            f"Composición de {_nombre_llano(columna)} por "
            f"{_nombre_llano(columna2)}."
            + _nota_combinaciones()
        )
        # La segunda columna se titula
        # con su columna real (municipio), no «Serie», igual que
        # calor y que el resumen/HTML (provincia · municipio).
        datos_apiladas["tabla_exacta"]["columnas"] = [
            {"nombre": str(columna), "tipo": "texto"},
            {"nombre": str(columna2), "tipo": "texto"},
            {"nombre": nombre_y, "tipo": "numero"},
        ]
        datos_apiladas.setdefault("extras", {})["formato_y"] = formato
        datos_apiladas["extras"]["combinaciones"] = combinaciones
        nota_alcance = _nota_alcance_comparacion(comparacion)
        if nota_alcance:
            datos_apiladas["resumen"] += f" {nota_alcance}"
            datos_apiladas["extras"]["resumen_corto"] = (
                _NOTA_ALCANCE_CORTA)
        return datos_apiladas


def _pieza_desglose_geo(
    perfil,
    seleccion_periodo,
    comparacion,
    receta,
    rol,
    subtipo_forzado,
    filas,
    sin_comparacion,
    indices,
    medida,
    tipo_medida,
    perfil_medida,
    agregacion,
    escala,
    formato,
    cache,
    numeros_medida,
    numeros_de,
) -> dict[str, Any]:
        columna = receta.get("columna")
        valores_col = cache.get("valores", {}).get(columna)
        # (suma, hay_valor) por categoría: categoría con filas pero
        # sin valores de la medida = hueco, no 0.
        reparto: dict[str, tuple] = {}
        # Cubo «sin <columna>»: las filas
        # sin valor en la dimensión no se omiten en silencio; su
        # suma entra en el reparto y el total cuadra con el
        # indicador (antes 120/590 quedaban ocultos y el % salía
        # sobre el subtotal).
        etiqueta_sin = f"sin {_nombre_llano(columna)}"
        filas_sin = 0
        for posicion, indice in enumerate(indices):
            valor = valores_col[indice] if valores_col is not None else filas[posicion].get(columna)
            if es_vacio(valor):
                valor = etiqueta_sin
                filas_sin += 1
            if medida:
                peso = (
                    numeros_medida[indice]
                    if numeros_medida is not None
                    else _numero(filas[posicion].get(medida), tipo_medida)
                )
            else:
                peso = 1.0
            acumulado, hay, cuantos, mayor, menor = reparto.get(
                str(valor), (0.0, False, 0, None, None))
            reparto[str(valor)] = (
                acumulado + (peso if peso is not None else 0.0),
                hay or peso is not None,
                cuantos + (1 if peso is not None else 0),
                peso if mayor is None else max(mayor, peso)
                if peso is not None else mayor,
                peso if menor is None else min(menor, peso)
                if peso is not None else menor,
            )

        def valor_categoria(nombre_cat: str) -> float | None:
            acumulado, hay, cuantos, mayor, menor = reparto[nombre_cat]
            return _valor_agregado(acumulado, hay, cuantos, mayor, menor,
                                   agregacion, escala)

        ordenado = sorted(
            ((nombre, valor_categoria(nombre)) for nombre in reparto),
            key=lambda par: (par[1] is None, -(par[1] or 0.0)),
        )
        cardinalidad = len(ordenado)
        # La cardinalidad que manda es la de la columna entera, no
        # la del periodo filtrado: 35 productos son top 10 con
        # «otros» en barras aunque el último mes solo traiga 17, y
        # nunca un anillo de más de 6.
        cardinalidad_total = next(
            (p["cardinalidad"] for p in perfil["columnas"] if p["nombre"] == columna),
            cardinalidad,
        )
        top10_otros = cardinalidad_total > 20 or cardinalidad > 20
        # Categorías de la salida ausentes de
        # lo mirado (Tienda/Teléfono en el último periodo de
        # 100k) se declaran sin datos, no desaparecen. En top 10
        # el resumen ya cuenta los valores en total y en este
        # periodo; aquí se nombran cuando la lista es legible.
        ausentes: list[str] = []
        if not top10_otros and rol != "geo" and valores_col is not None:
            presentes = set(reparto)
            vistos_ausentes: set[str] = set()
            for valor_total in valores_col:
                if es_vacio(valor_total):
                    continue
                nombre_total = str(valor_total)
                if nombre_total not in presentes and nombre_total not in vistos_ausentes:
                    vistos_ausentes.add(nombre_total)
                    ausentes.append(nombre_total)
            ausentes.sort()
        texto_ausentes = None
        if ausentes:
            if len(ausentes) <= 6:
                lista_ausentes = (
                    ", ".join(ausentes[:-1]) + " y " + ausentes[-1]
                    if len(ausentes) > 1
                    else ausentes[0]
                )
                texto_ausentes = (
                    f"{lista_ausentes}: sin datos con el filtro puesto."
                )
            else:
                texto_ausentes = (
                    f"{len(ausentes)} categorías más sin datos "
                    "con el filtro puesto."
                )
        # «Sin valor» no ocupa plaza del top 10:
        # se nombran los 10 valores con nombre que más pesan, el
        # cubo sin valor va aparte y «Otros» recoge el resto con
        # nombre. Antes nombraba 9 + sin-valor diciendo «Top 10».
        nombrados = [par for par in ordenado if not (filas_sin and par[0] == etiqueta_sin)]
        cubo_sin = [par for par in ordenado if filas_sin and par[0] == etiqueta_sin]
        hay_otros = top10_otros and len(nombrados) > 10
        if top10_otros:
            principales = sorted(
                nombrados[:10] + cubo_sin,
                key=lambda par: (par[1] is None, -(par[1] or 0.0)),
            )
            resto_nombres = [nombre for nombre, _v in nombrados[10:]]
            resto_grupos = [reparto[n] for n in resto_nombres]
            mayores = [g[3] for g in resto_grupos if g[3] is not None]
            menores = [g[4] for g in resto_grupos if g[4] is not None]
            valor_otros = _valor_agregado(
                sum(g[0] for g in resto_grupos),
                any(g[1] for g in resto_grupos),
                sum(g[2] for g in resto_grupos),
                max(mayores) if mayores else None,
                min(menores) if menores else None,
                agregacion, escala)
            # «Otros» siempre al final: es el
            # resto agrupado, no una categoría; primero por ser el
            # mayor rompía la lectura de barras ordenadas.
            ordenado = principales + ([("Otros", valor_otros)] if hay_otros else [])
        con_valor = [v for _, v in ordenado if v is not None]
        if subtipo_forzado == "barras":
            tipo_grafico = "barras"
        elif subtipo_forzado == "anillo" and not (
            2 <= len(ordenado) <= 6
            and all(v is not None and v >= 0 for v in con_valor)
            and len(con_valor) == len(ordenado)
            and sum(con_valor) > 0
        ):
            # Anillo solo 2-6 parte del todo: si el
            # filtro lo rompe, barras y se dice, no tarta engañosa.
            tipo_grafico = "barras"
        elif subtipo_forzado == "anillo":
            tipo_grafico = "anillo"
        elif rol == "geo" or _perfil_columna(perfil, columna).get("rol") == "geografica":
            # Lo geográfico pide mapa: la pieza es de
            # mapa y el lienzo la pinta en barras ordenadas con
            # cifras mientras no haya productor geográfico, sin
            # fingir un mapa que no existe.
            tipo_grafico = "mapa"
        elif (
            agregacion in ("suma", "conteo")
            # Nombres largos en anillo: la leyenda envuelve cada
            # uno en varias líneas y se pisa con el resumen (
            # ); en barras-lista el nombre va
            # entero junto a su barra y su cifra.
            and all(len(nombre) <= 24 for nombre, _v in ordenado)
            and 2 <= cardinalidad_total <= 6
            and 2 <= cardinalidad <= 6
            and len(con_valor) == cardinalidad
            and all(v >= 0 for v in con_valor)
            and sum(con_valor) > 0
        ):
            tipo_grafico = "anillo"
        else:
            tipo_grafico = "barras"
        nombre_y = _nombre_agregado(medida, agregacion)
        datos = _datos_grafico(
            tipo_grafico,
            str(columna),
            nombre_y,
            [{"x": nombre, "y": valor, "serie": None, "extras": {}} for nombre, valor in ordenado],
            [{str(columna): nombre, nombre_y: valor} for nombre, valor in ordenado],
        )
        datos.setdefault("extras", {})["formato_y"] = formato
        if tipo_grafico == "mapa":
            # Mapa real por niveles: territorios
            # emparejados por código INE/nombre y no reconocidos
            # visibles; el lienzo agrega España→comunidad→
            # provincia→municipio según el nivel de los datos.
            reparto_geo = [
                (nombre, valor, reparto[nombre][2]) for nombre, valor in nombrados
            ]
            datos["extras"]["geo"] = emparejar_geo(
                str(columna), reparto_geo, agregacion)
            no_rec = datos["extras"]["geo"]["no_reconocidos"]
            if no_rec:
                datos.setdefault("avisos", []).append(
                    "Sin sitio en el mapa: "
                    + ", ".join(str(n["nombre"]) for n in no_rec[:5])
                    + " (quedan en la tabla, no se pierden)."
                )
        # El periodo de la cifra se declara en la pieza: nadie debe
        # leer un reparto del último periodo como si fuera de todo.
        if not perfil.get("temporal"):
            periodo_txt = "De toda la salida."
        elif sin_comparacion and "ya no existe" in sin_comparacion:
            # Caducado: se enseña todo; decir además «Del periodo
            # 2099-01-01» se contradice en la misma pieza.
            periodo_txt = "De todo el periodo."
        elif not seleccion_periodo or seleccion_periodo == "todo":
            periodo_txt = "De todo el periodo."
        elif seleccion_periodo == "ultimo":
            periodos_perfil = perfil.get("periodos") or []
            if len(periodos_perfil) == 1:
                # Un solo día/mes de datos se dice en llano,
                # no «último periodo» como si hubiera anteriores.
                grano = (perfil.get("rango_tiempo") or {}).get(
                    "granularidad_comparacion") or "mes"
                unico = {
                    "dia": "único día", "semana": "única semana",
                    "mes": "único mes", "ano": "único año",
                }.get(grano, "único periodo")
                periodo_txt = (
                    f"Del {unico} de datos "
                    f"({periodos_perfil[0]['etiqueta']})."
                )
            else:
                periodo_txt = "Del último periodo (filtro de periodo)."
        else:
            etiqueta_sel = next(
                (
                    p["etiqueta"]
                    for p in perfil.get("periodos") or []
                    if p["valor"] == seleccion_periodo
                ),
                str(seleccion_periodo),
            )
            periodo_txt = f"Del periodo {etiqueta_sel} (filtro de periodo)."
        if medida and not con_valor and ordenado:
            datos["resumen"] = (
                f"Sin valores de «{medida}» en el periodo elegido: los huecos no son ceros. "
                + periodo_txt
            )
            datos["avisos"] = [datos["resumen"]]
        elif top10_otros:
            # Título y resumen veraces: si en el periodo solo
            # hay 5 valores con nombre, no se dice «Top 10» con 5
            # barras; el lienzo pinta extras.titulo_visible en la pieza.
            cuantos = min(10, len(nombrados))
            datos.setdefault("extras", {}).update({
                "top10_otros": hay_otros,
                "categorias": cardinalidad_total,
                "nombrados": cuantos,
            })
            if hay_otros:
                datos["extras"]["titulo_visible"] = (
                    f"¿Top 10 de {_nombre_llano(columna)}"
                    + (f", «{etiqueta_sin}»" if cubo_sin else "")
                    + " y otros?"
                )
                cabecera = f"Top 10 de {_nombre_llano(columna)} y «Otros»"
            else:
                datos["extras"]["titulo_visible"] = (
                    f"¿Los {cuantos} valores de {_nombre_llano(columna)} en este periodo?"
                    if cuantos != 1
                    else f"¿El único valor de {_nombre_llano(columna)} en este periodo?"
                )
                cabecera = datos["extras"]["titulo_visible"]
            datos["resumen"] = (
                f"{cabecera} "
                f"({cardinalidad_total} valores en total"
                + (
                    f"; en este periodo, {len(nombrados)} con nombre"
                    if len(nombrados) != cardinalidad_total
                    else ""
                )
                + f"). {periodo_txt}"
            )
        else:
            datos["resumen"] = periodo_txt
        if filas_sin:
            valor_sin = valor_categoria(etiqueta_sin) if etiqueta_sin in reparto else None
            datos.setdefault("extras", {})["sin_valor"] = {
                "etiqueta": etiqueta_sin,
                "filas": filas_sin,
                "valor": valor_sin,
            }
            if valor_sin is not None:
                texto_sin = (
                    f"{int(valor_sin):,}".replace(",", ".")
                    if float(valor_sin).is_integer()
                    else f"{valor_sin:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                )
                datos["resumen"] = (
                    f"{datos.get('resumen') or ''} "
                    f"Incluye «{etiqueta_sin}»: {texto_sin}"
                    + ("" if etiqueta_sin in {n for n, _ in ordenado} else " (en «Otros»)")
                    + "."
                ).strip()
        if cardinalidad == 1 and ordenado:
            unica = ordenado[0][0]
            if cardinalidad_total > 1:
                motivo_unica = (
                    f"Solo queda «{unica}» con el filtro puesto "
                    f"({cardinalidad_total} valores en total): no es "
                    "que solo exista esa categoría."
                )
            elif filas_sin and unica == etiqueta_sin:
                motivo_unica = (
                    f"Todo viene sin {_nombre_llano(columna)}: el "
                    "reparto lo enseña como hueco, no como categoría."
                )
            else:
                motivo_unica = (
                    f"Solo hay un valor de {_nombre_llano(columna)} "
                    f"(«{unica}») en los datos: no hay reparto que comparar."
                )
            datos["resumen"] = f"{datos.get('resumen') or ''} {motivo_unica}".strip()
        if texto_ausentes:
            datos["resumen"] = (
                f"{datos.get('resumen') or ''} {texto_ausentes}"
            ).strip()
            datos.setdefault("extras", {})["categorias_sin_datos"] = ausentes
        texto_ext_des = (
            _texto_extremos_en(perfil_medida, numeros_de(indices, filas))
            if medida and rol != "booleana_grafico" else None
        )
        if texto_ext_des:
            datos["resumen"] = f"{texto_ext_des} {datos.get('resumen') or ''}".strip()
            datos["avisos"] = [texto_ext_des, *(datos.get("avisos") or [])]
        if sin_comparacion and "ya no existe" in sin_comparacion:
            datos["avisos"] = [sin_comparacion]
            # En la pieza, corto y entero; el aviso lleva el texto
            # completo con el periodo caducado nombrado.
            datos["resumen"] = "Periodo elegido caducado: se enseña todo." + (
                f" {datos['resumen']}" if datos.get("resumen") else ""
            )
        # Resumen visible corto: la frase
        # entera sigue en datos.resumen (aria, procedencia, ampliada).
        periodo_corto = (
            "Periodo caducado: se enseña todo."
            if sin_comparacion and "ya no existe" in sin_comparacion
            else periodo_txt.replace(" (filtro de periodo)", "")
        )
        partes_cortas = [_extremo_corto(texto_ext_des)]
        if top10_otros:
            partes_cortas.append(f"{cardinalidad_total} valores en total.")
        if cardinalidad == 1 and ordenado and cardinalidad_total > 1:
            # Nombre largo entero en el resumen visible lo
            # desborda: corto aquí, entero en resumen/aria.
            unica_corta = ordenado[0][0]
            if len(unica_corta) > 38:
                unica_corta = unica_corta[:35].rstrip() + "…"
            partes_cortas.append(f"Solo queda «{unica_corta}» con el filtro.")
        if filas_sin:
            partes_cortas.append(f"Incluye «{etiqueta_sin}».")
        if texto_ausentes:
            # Ausentes con nombres largos: en el resumen visible
            # se cuentan, no se repiten enteros; los nombres
            # van en datos.resumen y extras.categorias_sin_datos.
            if any(len(nombre_a) > 30 for nombre_a in ausentes):
                partes_cortas.append(
                    f"{len(ausentes)} categorías más sin datos "
                    "con el filtro puesto."
                    if len(ausentes) != 1 else
                    "1 categoría más sin datos con el filtro puesto.")
            else:
                partes_cortas.append(texto_ausentes)
        # En el mapa el periodo ya lo dicen contexto y filtro; repetirlo
        # empujaba la última fila de territorios fuera.
        if rol != "geo":
            partes_cortas.append(periodo_corto)
        # La cifra del mapa sobre la muestra se
        # declara dentro de la pieza, con tamaño y reales; el título
        # «en la muestra» solo no bastaba al leer «Andalucía 5.426 €».
        declaracion_muestra = _declaracion_muestra_corta(perfil)
        if rol == "geo" and declaracion_muestra:
            partes_cortas.append(declaracion_muestra)
        nota_alcance = _nota_alcance_comparacion(comparacion)
        if nota_alcance:
            # el reparto sigue en el total del
            # periodo con los filtros puestos (incluye la
            # categoría comparada) y lo declara en visible.
            datos["resumen"] = (
                f"{datos.get('resumen') or ''} {nota_alcance}").strip()
            partes_cortas.append(_NOTA_ALCANCE_CORTA)
        datos.setdefault("extras", {})["resumen_corto"] = " ".join(
            parte for parte in partes_cortas if parte
        )
        return datos


def _pieza_mapa_puntos(
    perfil,
    comparacion,
    receta,
    rol,
    filas,
    indices,
    cache,
) -> dict[str, Any]:
        col_lon = receta.get("columna")
        col_lat = receta.get("columna2")
        nums_lon = cache.get("numeros", {}).get(col_lon)
        nums_lat = cache.get("numeros", {}).get(col_lat)
        tipo_lon = next((p["tipo"] for p in perfil["columnas"] if p["nombre"] == col_lon), "numero")
        tipo_lat = next((p["tipo"] for p in perfil["columnas"] if p["nombre"] == col_lat), "numero")
        if len(indices) > PUNTOS_MUESTRA_GRAFICO:
            indices_mp = [indices[i] for i in indices_muestra_repartida(
                len(indices), PUNTOS_MUESTRA_GRAFICO)]
        else:
            indices_mp = indices
        puntos_mp = []
        for posicion, indice in enumerate(indices_mp):
            lon = nums_lon[indice] if nums_lon is not None else _numero(filas[posicion].get(col_lon), tipo_lon)
            lat = nums_lat[indice] if nums_lat is not None else _numero(filas[posicion].get(col_lat), tipo_lat)
            if lon is not None and lat is not None and -180 <= lon <= 180 and -90 <= lat <= 90:
                puntos_mp.append({"x": lon, "y": lat, "serie": None, "extras": {}})
        datos_mp = _datos_grafico(
            "mapa_puntos", str(col_lon), str(col_lat), puntos_mp,
            [{str(col_lon): pt["x"], str(col_lat): pt["y"]} for pt in puntos_mp],
            tipo_x="numero",
        )
        datos_mp.setdefault("extras", {})["formato_y"] = "numero"
        if puntos_mp:
            lats = [pt["y"] for pt in puntos_mp]
            lons = [pt["x"] for pt in puntos_mp]
            def _coord(valor: float) -> str:
                return f"{valor:.4f}".replace(".", ",")
            # Sin repetir la conclusión que pinta el lienzo con los
            # mismos rangos: aquí, qué es cada punto y la muestra.
            datos_mp["resumen"] = (
                "Cada punto es una fila en su sitio, por su latitud y "
                "longitud; las coordenadas exactas están en la tabla."
                + (f" Muestra repartida de {len(puntos_mp)} de {_plural(len(indices), 'fila', 'filas')}."
                   if len(indices) > PUNTOS_MUESTRA_GRAFICO else "")
            )
        else:
            datos_mp["resumen"] = "Sin puntos con latitud y longitud válidas en el periodo que miras."
        nota_alcance = _nota_alcance_comparacion(comparacion)
        if nota_alcance:
            datos_mp["resumen"] += f" {nota_alcance}"
            datos_mp["extras"]["resumen_corto"] = _NOTA_ALCANCE_CORTA
        return datos_mp


def _pieza_dispersion(
    perfil,
    seleccion_periodo,
    comparacion,
    receta,
    rol,
    filas,
    indices,
    medida,
    tipo_medida,
    formato,
    cache,
    numeros_medida,
) -> dict[str, Any]:
        otra = receta.get("columna")
        tipo_otra = next((p["tipo"] for p in perfil["columnas"] if p["nombre"] == otra), "numero")
        numeros_otra = cache.get("numeros", {}).get(otra)
        # Muestra representativa repartida por todo el universo,
        # no las primeras filas: hasta 1.000 puntos; con
        # 241 filas entran todas y no hay muestra que declarar.
        # Lo que se dice de la
        # dispersión (nombre de opción, resumen, tabla,
        # procedencia y HTML) mira las filas reales del recorte,
        # no la muestra enseñada: antes la opción decía 681 €
        # sumando la muestra cuando cruzar daba 1.400 € y las
        # medias de app y HTML salían distintas entre sí y de la
        # real. extras.dispersion lleva esa verdad una sola vez.
        pares_reales: list[tuple[float, float]] = []
        for posicion, indice in enumerate(indices):
            x = (
                numeros_otra[indice]
                if numeros_otra is not None
                else _numero(filas[posicion].get(otra), tipo_otra)
            )
            y = (
                numeros_medida[indice]
                if numeros_medida is not None
                else _numero(filas[posicion].get(medida), tipo_medida)
            )
            if x is not None and y is not None:
                pares_reales.append((float(x), float(y)))
        if len(indices) > PUNTOS_MUESTRA_GRAFICO:
            posiciones_muestra = indices_muestra_repartida(
                len(indices), PUNTOS_MUESTRA_GRAFICO)
            puntos = []
            for posicion in posiciones_muestra:
                indice = indices[posicion]
                x = (
                    numeros_otra[indice]
                    if numeros_otra is not None
                    else _numero(filas[posicion].get(otra), tipo_otra)
                )
                y = (
                    numeros_medida[indice]
                    if numeros_medida is not None
                    else _numero(filas[posicion].get(medida), tipo_medida)
                )
                if x is not None and y is not None:
                    puntos.append({"x": x, "y": y, "serie": None,
                                   "extras": {}})
        else:
            puntos = [{"x": x, "y": y, "serie": None, "extras": {}}
                      for x, y in pares_reales]
        datos_dispersion = _datos_grafico(
            "dispersion",
            str(otra),
            str(medida),
            puntos,
            [{str(otra): p["x"], str(medida): p["y"]} for p in puntos],
            tipo_x="numero",
        )
        datos_dispersion.setdefault("extras", {})["formato_y"] = formato
        if pares_reales:
            # Orden por x estable (como la app): ordenar tuplas
            # (x, y) en el HTML cambiaba las mitades y las medias.
            ordenados = sorted(pares_reales, key=lambda par: par[0])
            mitad = len(ordenados) // 2
            media_baja = media_alta = None
            relacion = None
            if mitad and len(ordenados) >= 4:
                baja = ordenados[:mitad]
                alta = ordenados[mitad:]
                media_baja = sum(par[1] for par in baja) / len(baja)
                media_alta = sum(par[1] for par in alta) / len(alta)
                rango_y = (max(par[1] for par in pares_reales)
                           - min(par[1] for par in pares_reales))
                if (max(par[0] for par in pares_reales)
                        > min(par[0] for par in pares_reales)
                        and rango_y
                        and abs(media_alta - media_baja) > 0.1 * rango_y):
                    relacion = ("mayor" if media_alta > media_baja
                                else "menor")
            # Suma real por cada x enseñado: es la cifra que da
            # cruzar por ese valor, no la de la muestra.
            x_ensenados = {float(p["x"]) for p in puntos}
            por_x: dict[float, list] = {}
            for x, y in pares_reales:
                if x not in x_ensenados:
                    continue
                acumulado = por_x.setdefault(x, [0.0, 0])
                acumulado[0] += y
                acumulado[1] += 1
            datos_dispersion["extras"]["dispersion"] = {
                "filas": len(pares_reales),
                "ensenados": len(puntos),
                "muestra": len(puntos) < len(pares_reales),
                "x_min": min(par[0] for par in pares_reales),
                "x_max": max(par[0] for par in pares_reales),
                "y_min": min(par[1] for par in pares_reales),
                "y_max": max(par[1] for par in pares_reales),
                "media_baja": media_baja,
                "media_alta": media_alta,
                "relacion": relacion,
                "por_x": [
                    {"x": x, "suma": suma, "filas": cuantas}
                    for x, (suma, cuantas) in sorted(por_x.items())],
            }
        hay_muestra = len(puntos) < len(pares_reales)
        datos_dispersion["resumen"] = (
            f"{_plural(len(puntos), 'punto', 'puntos')}, uno por fila con "
            "las dos cifras"
            + (
                f" (muestra repartida de {_miles(len(puntos))} de "
                f"{_plural(len(pares_reales), 'fila', 'filas')} con las "
                "dos cifras; rangos, medias y sumas por valor miran "
                f"las {_plural(len(pares_reales), 'fila', 'filas')} "
                "enteras del recorte, no la muestra)"
                if hay_muestra
                else ""
            )
            + ". "
            + (
                "De toda la salida: sin columna temporal no hay periodo."
                if not perfil.get("temporal")
                else "De todo el periodo."
                if not seleccion_periodo or seleccion_periodo == "todo"
                else "Del periodo elegido en el filtro."
            )
        )
        nota_alcance = _nota_alcance_comparacion(comparacion)
        if nota_alcance:
            datos_dispersion["resumen"] += f" {nota_alcance}"
            datos_dispersion["extras"]["resumen_corto"] = (
                _NOTA_ALCANCE_CORTA)
        return datos_dispersion
