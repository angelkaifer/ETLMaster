"""Composición de la primera pantalla del Dashboard.

Armazón siempre presente más piezas según los datos, con su
procedencia y sin fingir cifras cuando no hay datos.
"""

from typing import Any

from etlmaster.dominio.tipos import es_vacio

from .arranque_base import (
    _cache_de,
    _fuentes_de,
    _nombre_llano,
    _normalizar,
    _origen_datos,
    _resumen_llegada,
)
from .arranque_perfil import _texto_temporal_rota, perfilar_salida
from .arranque_receta import (
    _agregacion_de,
    _perfil_columna,
    _procedencia,
    _titulo_pregunta_medida,
    _titulo_pregunta_reparto,
)
from .arranque_series import _avisos_salud, _frescura_llana, _periodo_contexto

# ---------------------------------------------------------------------------
# Propuesta: armazón + piezas según los datos
# ---------------------------------------------------------------------------


def _pieza(
    id_: str, tipo: str, titulo: str, posicion: dict, receta: dict, procedencia: str
) -> dict[str, Any]:
    return {
        "id": id_,
        "tipo": tipo,
        "titulo": titulo,
        "posicion": posicion,
        "bloqueada": False,
        "informe_id": None,
        "datos": {},
        "opciones": {"arranque": receta, "procedencia": procedencia},
    }


def _contexto_reloj(
    salida: dict, perfil: dict, alerta: dict | None, calculo: str
) -> dict:
    """Contexto de cabecera con reloj, con o sin filas que componer."""
    resumen = _resumen_llegada(perfil, salida)
    return {
        "que_se_mira": perfil["nombre"],
        # Sin filas no hay periodo ni columna rota que declarar:
        # solo el conteo, que es la verdad de la salida vacía.
        "periodo": ("0 filas" if not int(perfil.get("num_filas") or 0)
                    else _periodo_contexto(perfil)),
        "frescura": _frescura_llana(perfil),
        "ejecutado_en": (perfil.get("estado_datos") or {}).get("ejecutado_en"),
        # Reloj estructurado para que la cabecera avance el
        # «hace X» sin recargar; llegada y ejecución separadas.
        "reloj": resumen,
        "llegada_en": resumen["llegada_en"],
        "fuentes": resumen["fuentes"],
        "alerta": alerta,
        "procedencia": _procedencia(salida, perfil, calculo),
    }


def componer_arranque(salida: dict,
                      perfil: dict | None = None) -> dict[str, Any]:
    """Primera pantalla compuesta desde una salida final, o el vacío.

    Con ``perfil`` ya calculado para estas mismas filas no se reperfila la salida entera.

    Returns:
        Dict {hay_datos, motivo, perfil, contexto, definicion,
        propuestas}: la definición es el armazón en una pantalla
        (indicadores, tendencia o desglose principal, desglose,
        detalle y alertas) y las propuestas son piezas extra
        aceptables, quitables o cambiables.
    """
    if perfil is None:
        perfil = perfilar_salida(salida)
    filas = salida.get("filas") or []
    if not filas or not perfil["columnas"]:
        # Vacío ya ejecutado: la salida
        # existe, tiene columnas y se ejecutó, pero salió con
        # 0 filas. Decir «termina un flujo y ejecuta» miente
        # sobre lo que falta: no falta ejecutar, faltan filas.
        estado_salida = (salida.get("estado_datos") or {}).get("codigo")
        ejecutada = bool(perfil["columnas"]) and estado_salida in (
            "actual", "cambios_sin_ejecutar", "parcial")
        if ejecutada:
            motivo_vacio = (
                f"«{perfil['nombre']}» ya está ejecutada y ha salido "
                "con 0 filas: no falta ejecutar, es que ninguna fila "
                "ha llegado a la salida. Revisa en «3 · Trabajo» la "
                "fuente y los filtros o pasos que apartan filas; en "
                "cuanto salgan filas y vuelvas a ejecutar, esta "
                "pantalla nace compuesta con tus datos."
            )
        else:
            motivo_vacio = (
                "Todavía no hay una salida final con filas que mirar. "
                "Primer paso: termina un flujo en una Salida y pulsa "
                "«▶ Ejecutar transformación» aquí mismo, en este "
                "Dashboard; la pantalla nace compuesta con tus datos."
            )
        # Sin filas que
        # componer el reloj no desaparece. Con alimentadoras, la
        # cabecera dice la llegada y «sin ejecutar todavía» por
        # separado (o la ejecución con 0 filas) y la procedencia
        # nombra cada fuente; sin alimentadoras no hay reloj que
        # enseñar y el contexto sigue nulo. Sin alerta inventada:
        # no hay cifras cuya salud prometer.
        contexto = None
        if _fuentes_de(salida, perfil):
            calculo = (
                "salida ejecutada con 0 filas, sin cifras que enseñar"
                if ejecutada else
                "todavía sin ejecutar, sin cifras que enseñar")
            contexto = _contexto_reloj(salida, perfil, None, calculo)
        return {
            "hay_datos": False,
            "motivo": motivo_vacio,
            "perfil": perfil,
            "contexto": contexto,
            "definicion": None,
            "propuestas": [],
        }
    if not perfil["completo"] and not perfil.get("muestra_limite"):
        # Muestra guardada del almacén: conteo exacto y aviso,
        # nunca agregados de la muestra como si fueran el total.
        # sus
        # cifras se declaran de muestra y agregar da el total.
        piezas = [
            _pieza(
                "arranque-registros",
                "indicador",
                "¿Cuántas filas en la salida?",
                {"x": 0, "y": 0, "ancho": 4, "alto": 2},
                {"rol": "indicador_registros", "salida_id": perfil["salida_id"]},
                _procedencia(salida, perfil, "conteo exacto de filas de la salida"),
            ),
            _pieza(
                "arranque-alertas",
                "alerta",
                "¿Algo que avisar?",
                {"x": 4, "y": 0, "ancho": 8, "alto": 2},
                {"rol": "alertas", "salida_id": perfil["salida_id"]},
                _procedencia(salida, perfil, "salud mínima de la salida"),
            ),
            _pieza(
                "arranque-detalle",
                "tabla",
                "¿Qué filas hay? (muestra guardada)",
                {"x": 0, "y": 2, "ancho": 12, "alto": 4},
                {"rol": "detalle", "salida_id": perfil["salida_id"]},
                _procedencia(salida, perfil, "muestra guardada, no el total de filas"),
            ),
        ]
        return _resultado(salida, perfil, piezas, [])
    medida = perfil["medida_principal"]
    # Sin medida sumable, la nota/% manda como media (nunca suma):
    # indicador, tendencia y desglose promedian esa columna.
    medida_efectiva = medida or perfil.get("medida_media")
    agregacion_efectiva = _agregacion_de(perfil, medida_efectiva)
    dimension = perfil["dimension_explica"]
    if not dimension:
        # Dimensión única (canal «Único» en la
        # constante) no era dimensión y la mitad derecha quedaba
        # vacía sin desglose. Entra como desglose declarado de un
        # solo valor; sin ninguna, la tendencia ocupa todo el ancho.
        unica = next(
            (
                p["nombre"]
                for p in perfil["columnas"]
                if p["rol"] in ("categorica", "geografica", "booleana")
                and p.get("utilizable", p["sana"])
                and p["cardinalidad"] == 1
            ),
            None,
        )
        dimension = unica
    temporal = perfil["temporal"]
    roles_columna = {p["nombre"]: p["rol"] for p in perfil["columnas"]}

    def rol_dimension(columna: str, rol_base: str) -> str:
        # Lo geográfico es mapa desde el armazón (
        # ): ciudad como desglose genérico caía en anillo.
        return "geo" if roles_columna.get(columna) == "geografica" else rol_base

    def titulo_dimension(columna: str) -> str:
        cardinalidad = next(
            (c["cardinalidad"] for c in perfil["columnas"]
             if c["nombre"] == columna), 0)
        return _titulo_pregunta_reparto(
            columna, cardinalidad,
            geografica=roles_columna.get(columna) == "geografica")

    piezas: list[dict[str, Any]] = []
    # Fila de indicadores con comparación.
    if medida_efectiva:
        es_media = agregacion_efectiva in ("media", "porcentaje")
        piezas.append(
            _pieza(
                "arranque-medida",
                "indicador",
                _titulo_pregunta_medida(medida_efectiva, agregacion_efectiva),
                {"x": 0, "y": 0, "ancho": 4, "alto": 2},
                {
                    "rol": "indicador_media" if es_media else "indicador_medida",
                    "salida_id": perfil["salida_id"],
                    "medida": medida_efectiva,
                    "agregacion": agregacion_efectiva,
                },
                _procedencia(
                    salida,
                    perfil,
                    f"media de «{medida_efectiva}» por fila del periodo (no se suma)"
                    if es_media
                    else f"suma de «{medida_efectiva}» de las filas del periodo",
                ),
            )
        )
    piezas.append(
        _pieza(
            "arranque-registros",
            "indicador",
            "¿Cuántas filas?",
            {"x": 4 if medida_efectiva else 0, "y": 0, "ancho": 4, "alto": 2},
            {"rol": "indicador_registros", "salida_id": perfil["salida_id"]},
            _procedencia(salida, perfil, "conteo de filas del periodo"),
        )
    )
    tercera = _tercer_indicador(salida, perfil, medida_efectiva)
    if tercera:
        tercera["posicion"] = {"x": 8 if medida_efectiva else 4, "y": 0, "ancho": 4, "alto": 2}
        piezas.append(tercera)
    # Tendencia principal; sin columna temporal (o con un solo
    # punto, donde la tendencia sería inútil), el desglose la
    # sustituye. Una semana por días y un día por horas tienen
    # tendencia aunque la comparación sea de un solo periodo.
    # Desglose principal top 10 (>20): 12 barras con etiqueta
    # entera no caben en 4×3 sin diminuto (
    # -20). Tendencia y desglose comparten 6×4 y el
    # detalle cede una fila: el armazón sigue en 9 filas.
    cardinalidad_dimension = next(
        (p["cardinalidad"] for p in perfil["columnas"] if p["nombre"] == dimension), 0
    )
    # 7-20 categorías o nombres largos tampoco caben legibles en
    # 4×3: mismo sitio que el top 10, 6×4, y el detalle cede.
    desglose_top10 = bool(dimension) and cardinalidad_dimension >= 5
    # Sin tendencia, la segunda top 10 también va en el panel:
    # mismo alto útil, detalle cede la fila.
    # Gráficos alto 4 y detalle alto 4: 10 filas que el lienzo
    # compacta a una pantalla; el desglose legible y el detalle
    # con filas no se quitan el alto el uno al otro.
    alto_graficos = 4
    if temporal and (perfil.get("rango_tiempo") or {}).get("puntos_tendencia", 0) >= 2:
        piezas.append(
            _pieza(
                "arranque-tendencia",
                "grafico",
                "¿Cómo va "
                + (_nombre_llano(medida_efectiva) if medida_efectiva else "el volumen")
                + " en el tiempo?",
                {
                    "x": 0,
                    "y": 2,
                    # Sin desglose que la acompañe, todo el ancho:
                    # media pantalla vacía no es armazón.
                    "ancho": 12 if not dimension else 6 if desglose_top10 else 8,
                    "alto": alto_graficos,
                },
                {
                    "rol": "tendencia",
                    "salida_id": perfil["salida_id"],
                    "medida": medida_efectiva,
                    "agregacion": agregacion_efectiva,
                },
                _procedencia(
                    salida,
                    perfil,
                    f"{'media' if agregacion_efectiva in ('media', 'porcentaje') else 'suma'}"
                    f" de «{medida_efectiva}» por periodo"
                    if medida_efectiva
                    else "filas por periodo",
                ),
            )
        )
        if dimension:
            piezas.append(
                _pieza(
                    "arranque-desglose",
                    "grafico",
                    titulo_dimension(dimension),
                    {
                        "x": 6 if desglose_top10 else 8,
                        "y": 2,
                        "ancho": 6 if desglose_top10 else 4,
                        "alto": alto_graficos,
                    },
                    {
                        "rol": rol_dimension(dimension, "desglose"),
                        "salida_id": perfil["salida_id"],
                        "medida": medida_efectiva,
                        "agregacion": agregacion_efectiva,
                        "columna": dimension,
                    },
                    _procedencia(
                        salida,
                        perfil,
                        f"{'media' if agregacion_efectiva in ('media', 'porcentaje') else 'suma'}"
                        f" de «{medida_efectiva}» agrupada por «{dimension}»"
                        if medida_efectiva
                        else f"filas agrupadas por «{dimension}»",
                    ),
                )
            )
    elif dimension:
        # Si la segunda es el top 10 (>20) y el desglose principal
        # es corto, el ancho manda para las 11 barras: principal
        # en 4 y top 10 en 8, legible sin truncar etiquetas.
        cardinalidades = {p["nombre"]: p["cardinalidad"] for p in perfil["columnas"]}
        segunda_top10 = (
            perfil["segunda_dimension"]
            and cardinalidades.get(perfil["segunda_dimension"], 0) > 20
            and cardinalidades.get(dimension, 0) <= 20
        )
        ancho_desglose = (
            4 if segunda_top10
            else 8 if perfil["segunda_dimension"]
            else 12
        )
        piezas.append(
            _pieza(
                "arranque-desglose",
                "grafico",
                titulo_dimension(dimension),
                {"x": 0, "y": 2, "ancho": ancho_desglose, "alto": alto_graficos},
                {
                    "rol": rol_dimension(dimension, "desglose"),
                    "salida_id": perfil["salida_id"],
                    "medida": medida_efectiva,
                    "agregacion": agregacion_efectiva,
                    "columna": dimension,
                },
                _procedencia(
                    salida,
                    perfil,
                    (
                        f"{_texto_temporal_rota(perfil)}: el desglose principal "
                        "sustituye a la tendencia"
                        if _texto_temporal_rota(perfil)
                        else "sin columna temporal, el desglose principal sustituye a la tendencia"
                    ),
                ),
            )
        )
        segunda = perfil["segunda_dimension"]
        if segunda:
            piezas.append(
                _pieza(
                    "arranque-segunda",
                    "grafico",
                    titulo_dimension(segunda),
                    {
                        "x": ancho_desglose,
                        "y": 2,
                        "ancho": 12 - ancho_desglose,
                        "alto": alto_graficos,
                    },
                    {
                        "rol": rol_dimension(segunda, "segunda_dimension"),
                        "salida_id": perfil["salida_id"],
                        "medida": medida_efectiva,
                        "agregacion": agregacion_efectiva,
                        "columna": segunda,
                    },
                    _procedencia(
                        salida,
                        perfil,
                        f"{'media' if agregacion_efectiva in ('media', 'porcentaje') else 'suma'}"
                        f" de «{medida_efectiva}» agrupada por «{segunda}»"
                        if medida_efectiva
                        else f"filas agrupadas por «{segunda}»",
                    ),
                )
            )
    # Detalle y alertas cierran la pantalla, sin hueco si no hubo
    # fila de gráficos que los empuje.
    y_detalle = 2 + alto_graficos if any(pieza["tipo"] == "grafico" for pieza in piezas) else 2
    alto_detalle = 4
    piezas.append(
        _pieza(
            "arranque-detalle",
            "tabla",
            "¿Qué filas lo forman?",
            # Alto 4: buscador de 44 + cabecera + filas
            # legibles enteras; con desglose top 10 cede a 3
            # para que las 12 barras no queden diminutas.
            {"x": 0, "y": y_detalle, "ancho": 8, "alto": alto_detalle},
            {"rol": "detalle", "salida_id": perfil["salida_id"]},
            _procedencia(salida, perfil, "filas de la salida tal cual, para cuadrar las cifras"),
        )
    )
    piezas.append(
        _pieza(
            "arranque-alertas",
            "alerta",
            "¿Algo que avisar?",
            {"x": 8, "y": y_detalle, "ancho": 4, "alto": alto_detalle},
            {"rol": "alertas", "salida_id": perfil["salida_id"]},
            _procedencia(salida, perfil, "salud mínima y frescura de la salida"),
        )
    )
    propuestas = _propuestas(salida, perfil, piezas)
    return _resultado(salida, perfil, piezas, propuestas)


def _tercer_indicador(salida: dict, perfil: dict, medida: str | None) -> dict | None:
    booleana = next((p for p in perfil["columnas"] if p["rol"] == "booleana" and p.get("utilizable", p["sana"])), None)
    if booleana:
        return _pieza(
            "arranque-proporcion",
            "indicador",
            f"¿% {_nombre_llano(booleana['nombre'])}?",
            {"x": 8, "y": 0, "ancho": 4, "alto": 2},
            {
                "rol": "indicador_booleana",
                "salida_id": perfil["salida_id"],
                "columna": booleana["nombre"],
            },
            _procedencia(salida, perfil, f"porcentaje de filas con «{booleana['nombre']}» en sí"),
        )
    identificador = next(
        (p for p in perfil["columnas"] if p["rol"] == "identificador" and p.get("utilizable", p["sana"])), None
    )
    if identificador:
        return _pieza(
            "arranque-distintos",
            "indicador",
            f"¿Valores distintos de {_nombre_llano(identificador['nombre'])}?",
            {"x": 8, "y": 0, "ancho": 4, "alto": 2},
            {
                "rol": "indicador_distintos",
                "salida_id": perfil["salida_id"],
                "columna": identificador["nombre"],
            },
            _procedencia(
                salida, perfil, f"conteo de valores distintos de «{identificador['nombre']}»"
            ),
        )
    porcentaje = next(
        (
            p
            for p in perfil["columnas"]
            if p["rol"] == "numerica"
            and p.get("agregacion") in ("media", "porcentaje")
            and p.get("utilizable", p["sana"])
            and p["nombre"] != medida
            # Una coordenada del par latitud/longitud lleva
            # agregación «media» solo para no sumarse: nunca es
            # el tercer indicador.
            and not p.get("coordenada_par")
        ),
        None,
    )
    if porcentaje:
        # Un porcentaje se promedia, nunca se suma: «Media de
        # descuento» 10 %, no «Total» 100 %.
        return _pieza(
            "arranque-media",
            "indicador",
            f"¿Media de {_nombre_llano(porcentaje['nombre'])}?",
            {"x": 8, "y": 0, "ancho": 4, "alto": 2},
            {
                "rol": "indicador_media",
                "salida_id": perfil["salida_id"],
                "medida": porcentaje["nombre"],
                "agregacion": porcentaje.get("agregacion"),
            },
            _procedencia(
                salida, perfil, f"media de «{porcentaje['nombre']}» por fila (no se suma)"
            ),
        )
    anio = next(
        (p for p in perfil["columnas"] if p.get("agregacion") == "anio" and p.get("utilizable", p["sana"])),
        None,
    )
    if anio:
        return _pieza(
            "arranque-anio",
            "indicador",
            f"¿{_nombre_llano(anio['nombre']).capitalize()} más reciente?",
            {"x": 8, "y": 0, "ancho": 4, "alto": 2},
            {
                "rol": "indicador_anio",
                "salida_id": perfil["salida_id"],
                "columna": anio["nombre"],
                "medida": anio["nombre"],
            },
            _procedencia(
                salida,
                perfil,
                f"{_nombre_llano(anio['nombre'])} mayor de las filas del "
                "periodo: un año no se suma",
            ),
        )
    if medida and _agregacion_de(perfil, medida) == "suma":
        return _pieza(
            "arranque-media",
            "indicador",
            f"¿Media de {_nombre_llano(medida)}?",
            {"x": 8, "y": 0, "ancho": 4, "alto": 2},
            {"rol": "indicador_media", "salida_id": perfil["salida_id"], "medida": medida},
            _procedencia(salida, perfil, f"media de «{medida}» por fila"),
        )
    return None


def _propuestas(salida: dict, perfil: dict, piezas_panel: list[dict]) -> list[dict[str, Any]]:
    """Piezas extra según los datos: aceptar, quitar o cambiar.

    Ninguna propuesta repite una columna que ya se ve en el panel
    ni otra propuesta: aceptar la segunda dimensión y cambiar el
    desglose nunca deja la misma dimensión dos veces.
    """
    medida = perfil["medida_principal"] or perfil.get("medida_media")
    agregacion = _agregacion_de(perfil, medida)
    en_panel = {pieza["id"] for pieza in piezas_panel}
    columna_de_pieza = {
        pieza["id"]: (pieza.get("opciones") or {}).get("arranque", {}).get("columna")
        for pieza in piezas_panel
    }
    columnas_en_panel = {c for c in columna_de_pieza.values() if c}
    perfiles = {p["nombre"]: p for p in perfil["columnas"]}
    propuestas: list[dict[str, Any]] = []
    columnas_propuestas: set[str] = set()

    def reparto(columna: str) -> str:
        return (
            f"{'media' if agregacion in ('media', 'porcentaje') else 'suma'} "
            f"de «{medida}» agrupada por «{columna}»"
            if medida
            else f"filas agrupadas por «{columna}»"
        )

    def titulo_reparto(columna: str) -> str:
        return _titulo_pregunta_reparto(
            columna, perfiles[columna]["cardinalidad"],
            geografica=perfiles[columna]["rol"] == "geografica")

    def posicion_reparto(columna: str) -> dict:
        # Top 10 con etiquetas enteras: ancho y alto de
        # verdad para 10-12 barras horizontales legibles, no 6×3.
        if perfiles[columna]["cardinalidad"] > 20:
            return {"x": 0, "y": 8, "ancho": 8, "alto": 7}
        if perfiles[columna]["rol"] == "geografica":
            return {"x": 0, "y": 8, "ancho": 6, "alto": 4}
        return {"x": 0, "y": 8, "ancho": 6, "alto": 3}

    # Si el panel ya trae un mapa por
    # comunidades (desglose geo), ninguna propuesta añade otro,
    # aunque sea de otra columna geográfica (municipio frente a
    # provincia): el mapa agregado es el mismo y duplicarlo era
    # el único punto que no cumplía.
    geo_ya_en_panel = any(
        (pieza.get("opciones") or {}).get("arranque", {}).get("rol") == "geo"
        for pieza in piezas_panel
    )
    segunda = perfil["segunda_dimension"]
    if (
        segunda
        and segunda not in columnas_en_panel
        and "arranque-segunda" not in en_panel
        and not (geo_ya_en_panel and perfiles[segunda]["rol"] == "geografica")
    ):
        es_geo = perfiles[segunda]["rol"] == "geografica"
        propuestas.append(
            {
                "clave": f"segunda-{_normalizar(segunda)}",
                "titulo": titulo_reparto(segunda),
                "motivo": (
                    "Mapa por comunidades: dónde pasa."
                    if es_geo
                    else "Segunda dimensión que más reparte."
                    + (
                        " Más de 20 valores: top 10 con «otros»."
                        if perfiles[segunda]["cardinalidad"] > 20
                        else ""
                    )
                ),
                "pieza": _pieza(
                    "arranque-segunda",
                    "grafico",
                    titulo_reparto(segunda),
                    posicion_reparto(segunda),
                    {
                        "rol": "geo" if es_geo else "segunda_dimension",
                        "salida_id": perfil["salida_id"],
                        "medida": medida,
                        "agregacion": agregacion,
                        "columna": segunda,
                    },
                    _procedencia(salida, perfil, reparto(segunda)),
                ),
            }
        )
        columnas_propuestas.add(segunda)
    geo = next(
        (p for p in perfil["columnas"] if p["rol"] == "geografica" and p.get("utilizable", p["sana"])),
        None,
    )
    if geo and not geo_ya_en_panel and geo["nombre"] not in columnas_propuestas:
        # Lo geográfico pide mapa solo si no se ve ya: proponer el
        # mapa de la provincia que ya es el desglose duplica la
        # misma cifra con otro nombre.
        pieza_actual = next(
            (pid for pid, columna in columna_de_pieza.items() if columna == geo["nombre"]),
            None,
        )
        propuesta_geo: dict[str, Any] = {
            "clave": f"geo-{_normalizar(geo['nombre'])}",
            "titulo": _titulo_pregunta_reparto(geo["nombre"], geografica=True),
            "motivo": "Mapa por comunidades: dónde pasa.",
            "pieza": _pieza(
                pieza_actual or "arranque-geo",
                "grafico",
                _titulo_pregunta_reparto(geo["nombre"], geografica=True),
                {"x": 0, "y": 8, "ancho": 6, "alto": 4},
                {
                    "rol": "geo",
                    "salida_id": perfil["salida_id"],
                    "medida": medida,
                    "agregacion": agregacion,
                    "columna": geo["nombre"],
                },
                _procedencia(salida, perfil, reparto(geo["nombre"])),
            ),
        }
        if pieza_actual:
            propuesta_geo["cambia"] = pieza_actual
        propuestas.append(propuesta_geo)
        columnas_propuestas.add(geo["nombre"])
    # Latitud/longitud: mapa de puntos propuesto (parcial
    # Antes no aparecía ni propuesta ni pieza).
    lat_col = next((p for p in perfil["columnas"] if p.get("coordenada") == "latitud" and p.get("utilizable", p["sana"])), None)
    lon_col = next((p for p in perfil["columnas"] if p.get("coordenada") == "longitud" and p.get("utilizable", p["sana"])), None)
    if lat_col and lon_col and "arranque-mapa-puntos" not in en_panel:
        propuestas.append({
            "clave": "mapa-puntos",
            "titulo": "¿Dónde pasa? Mapa de puntos",
            "motivo": "Cada fila en su sitio, por su latitud y longitud.",
            "pieza": _pieza(
                "arranque-mapa-puntos", "grafico",
                "¿Dónde pasa? Mapa de puntos",
                {"x": 0, "y": 8, "ancho": 6, "alto": 5},
                {"rol": "mapa_puntos", "salida_id": perfil["salida_id"],
                 "medida": None, "columna": lon_col["nombre"],
                 "columna2": lat_col["nombre"]},
                _procedencia(salida, perfil,
                             f"un punto por fila: «{lon_col['nombre']}» y «{lat_col['nombre']}»"),
            ),
        })
        columnas_propuestas.add(lat_col["nombre"])
        columnas_propuestas.add(lon_col["nombre"])
    # Mapa de calor propuesto con dos dimensiones legibles
    # (existía al editar, nunca se proponía).
    dims_calor = [d for d in perfil["dimensiones"]
                  if perfiles[d]["rol"] in ("categorica", "geografica")
                  and perfiles[d].get("utilizable", perfiles[d]["sana"]) and 2 <= perfiles[d]["cardinalidad"] <= 12]
    # Cruzar dos dimensiones ya visibles es la gracia del calor:
    # exigir una fuera del panel hacía que añadir el mapa
    # consumiera también la propuesta de calor.
    if medida and len(dims_calor) >= 2 and "arranque-mapa-calor" not in en_panel:
        fuera_panel = [d for d in dims_calor if d not in columnas_en_panel]
        c1 = fuera_panel[0] if fuera_panel else dims_calor[0]
        c2 = next(d for d in dims_calor if d != c1)
        propuestas.append({
            "clave": f"mapa-calor-{_normalizar(c1)}-{_normalizar(c2)}",
            "titulo": f"¿Cómo cruzan {_nombre_llano(c1)} y {_nombre_llano(c2)}?",
            "motivo": "Dónde se concentra: el color es la cifra.",
            "pieza": _pieza(
                "arranque-mapa-calor", "grafico",
                f"¿Cómo cruzan {_nombre_llano(c1)} y {_nombre_llano(c2)}?",
                {"x": 0, "y": 8, "ancho": 6, "alto": 5},
                {"rol": "mapa_calor", "salida_id": perfil["salida_id"],
                 "medida": medida, "agregacion": agregacion,
                 "columna": c1, "columna2": c2},
                _procedencia(salida, perfil,
                             f"{'media' if agregacion in ('media', 'porcentaje') else 'suma'} de «{medida}» agrupada por «{c1}» y «{c2}»"),
            ),
        })
    # Alta cardinalidad (>20) que no se ve: top 10 con «otros».
    for dimension in perfil["dimensiones"]:
        if (
            perfiles[dimension]["cardinalidad"] > 20
            and dimension not in columnas_en_panel
            and dimension not in columnas_propuestas
        ):
            propuestas.append(
                {
                    "clave": f"top10-{_normalizar(dimension)}",
                    "titulo": f"¿Top 10 de {_nombre_llano(dimension)} y otros?",
                    "motivo": f"{perfiles[dimension]['cardinalidad']} valores en total: "
                    "10 que más pesan y «otros» con todo el periodo; "
                    "si el filtro deja menos, el título dirá cuántos quedan.",
                    "pieza": _pieza(
                        f"arranque-top10-{_normalizar(dimension)}",
                        "grafico",
                        f"¿Top 10 de {_nombre_llano(dimension)} y otros?",
                        posicion_reparto(dimension),
                        {
                            "rol": "desglose",
                            "salida_id": perfil["salida_id"],
                            "medida": medida,
                            "agregacion": agregacion,
                            "columna": dimension,
                        },
                        _procedencia(salida, perfil, reparto(dimension)),
                    ),
                }
            )
            columnas_propuestas.add(dimension)
            break
    booleana = next((p for p in perfil["columnas"] if p["rol"] == "booleana" and p.get("utilizable", p["sana"])), None)
    if booleana and "arranque-proporcion" not in en_panel:
        propuestas.append(
            {
                "clave": f"booleana-{_normalizar(booleana['nombre'])}",
                "titulo": f"¿% {_nombre_llano(booleana['nombre'])}?",
                "motivo": "Proporción sí/no comparada.",
                "pieza": _pieza(
                    "arranque-proporcion",
                    "indicador",
                    f"¿% {_nombre_llano(booleana['nombre'])}?",
                    {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                    {
                        "rol": "indicador_booleana",
                        "salida_id": perfil["salida_id"],
                        "columna": booleana["nombre"],
                    },
                    _procedencia(
                        salida, perfil, f"porcentaje de filas con «{booleana['nombre']}» en sí"
                    ),
                ),
            }
        )
    identificador = next(
        (p for p in perfil["columnas"] if p["rol"] == "identificador" and p.get("utilizable", p["sana"])), None
    )
    if identificador and "arranque-distintos" not in en_panel:
        propuestas.append(
            {
                "clave": f"distintos-{_normalizar(identificador['nombre'])}",
                "titulo": f"¿Valores distintos de {_nombre_llano(identificador['nombre'])}?",
                "motivo": "Contar distintos y bajar al detalle.",
                "pieza": _pieza(
                    "arranque-distintos",
                    "indicador",
                    f"¿Valores distintos de {_nombre_llano(identificador['nombre'])}?",
                    {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                    {
                        "rol": "indicador_distintos",
                        "salida_id": perfil["salida_id"],
                        "columna": identificador["nombre"],
                    },
                    _procedencia(
                        salida,
                        perfil,
                        f"conteo de valores distintos de «{identificador['nombre']}»",
                    ),
                ),
            }
        )
    numericas = [
        p["nombre"]
        for p in perfil["columnas"]
        if p.get("es_medida") and p.get("utilizable", p["sana"]) and p["nombre"] != medida
        and p["cardinalidad"] >= 5 and not p.get("coordenada")
    ]
    if medida and _agregacion_de(perfil, medida) == "suma" and numericas:
        otra = numericas[0]
        propuestas.append(
            {
                "clave": f"dispersion-{_normalizar(otra)}",
                "titulo": f"¿{_nombre_llano(medida).capitalize()} frente a {_nombre_llano(otra)}?",
                "motivo": "Relación entre dos cifras.",
                "pieza": _pieza(
                    "arranque-dispersion",
                    "grafico",
                    f"¿{_nombre_llano(medida).capitalize()} frente a {_nombre_llano(otra)}?",
                    {"x": 0, "y": 8, "ancho": 6, "alto": 3},
                    {
                        "rol": "dispersion",
                        "salida_id": perfil["salida_id"],
                        "medida": medida,
                        "columna": otra,
                    },
                    _procedencia(salida, perfil, f"cada punto es una fila: «{otra}» y «{medida}»"),
                ),
            }
        )
    # Cambiar el desglose por otra dimensión también es una
    # propuesta, nunca por una que ya se ve o ya se propone.
    for dimension in perfil["dimensiones"]:
        if (
            dimension != perfil["dimension_explica"]
            and dimension not in columnas_en_panel
            and dimension not in columnas_propuestas
            # Cambiar el desglose a otro mapa por comunidades
            # cuando ya hay uno es la misma duplicación.
            and not (
                geo_ya_en_panel
                and perfiles[dimension]["rol"] == "geografica"
            )
        ):
            propuestas.append(
                {
                    "clave": f"cambiar-desglose-{_normalizar(dimension)}",
                    "titulo": f"¿Y si se reparte por {_nombre_llano(dimension)}?",
                    "motivo": "Mismo hueco, otra dimensión.",
                    "cambia": "arranque-desglose",
                    "pieza": _pieza(
                        "arranque-desglose",
                        "grafico",
                        titulo_reparto(dimension),
                        {"x": 8, "y": 2, "ancho": 4, "alto": 3},
                        {
                            "rol": "geo"
                            if perfiles[dimension]["rol"] == "geografica"
                            else "desglose",
                            "salida_id": perfil["salida_id"],
                            "medida": medida,
                            "agregacion": agregacion,
                            "columna": dimension,
                        },
                        _procedencia(salida, perfil, reparto(dimension)),
                    ),
                }
            )
            break
    # Nota, porcentaje y año también se proponen aunque ya haya
    # importe: antes solo entraba uno en el
    # tercer indicador y el resto no existía como propuesta.
    columnas_vistas = {
        receta.get("medida") or receta.get("columna")
        for receta in (
            (pieza.get("opciones") or {}).get("arranque") or {} for pieza in piezas_panel
        )
    }
    for columna_perfil in perfil["columnas"]:
        nombre_col = columna_perfil["nombre"]
        if not columna_perfil.get("utilizable", columna_perfil.get("sana")) or nombre_col in columnas_vistas:
            continue
        if nombre_col in columnas_propuestas or nombre_col == medida:
            continue
        if columna_perfil.get("agregacion") in ("media", "porcentaje") and (
            columna_perfil["rol"] == "numerica"
        ) and not columna_perfil.get("coordenada_par"):
            propuestas.append(
                {
                    "clave": f"media-{_normalizar(nombre_col)}",
                    "titulo": f"¿Media de {_nombre_llano(nombre_col)}?",
                    "motivo": "Nota o porcentaje: se promedia por fila, nunca se suma.",
                    "pieza": _pieza(
                        f"arranque-media-{_normalizar(nombre_col)}",
                        "indicador",
                        f"¿Media de {_nombre_llano(nombre_col)}?",
                        {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                        {
                            "rol": "indicador_media",
                            "salida_id": perfil["salida_id"],
                            "medida": nombre_col,
                            "agregacion": columna_perfil.get("agregacion"),
                        },
                        _procedencia(
                            salida,
                            perfil,
                            f"media de «{nombre_col}» por fila (no se suma)",
                        ),
                    ),
                }
            )
            columnas_propuestas.add(nombre_col)
        elif columna_perfil.get("agregacion") == "anio":
            propuestas.append(
                {
                    "clave": f"anio-{_normalizar(nombre_col)}",
                    "titulo": f"¿{_nombre_llano(nombre_col).capitalize()} más reciente?",
                    "motivo": "Un año no se suma: se enseña el más reciente.",
                    "pieza": _pieza(
                        f"arranque-anio-{_normalizar(nombre_col)}",
                        "indicador",
                        f"¿{_nombre_llano(nombre_col).capitalize()} más reciente?",
                        {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                        {
                            "rol": "indicador_anio",
                            "salida_id": perfil["salida_id"],
                            "columna": nombre_col,
                            "medida": nombre_col,
                        },
                        _procedencia(
                            salida,
                            perfil,
                            f"{_nombre_llano(nombre_col)} mayor de las filas del "
                            "periodo: un año no se suma",
                        ),
                    ),
                }
            )
            columnas_propuestas.add(nombre_col)
    if not propuestas and medida:
        # El mayor de una fila no se propone sobre una medida con
        # huecos o negativos: no representa a la columna.
        perfil_medida_prop = _perfil_columna(perfil, medida)
        puede_maximo = (
            perfil_medida_prop.get("pct_vacios", 0) < 20
            and not perfil_medida_prop.get("negativos")
        )
        # Nota/% como medida principal: el mayor valor comparado.
        if (
            agregacion in ("media", "porcentaje")
            and puede_maximo
            and "arranque-maximo" not in en_panel
        ):
            propuestas.append(
                {
                    "clave": f"maximo-{_normalizar(medida)}",
                    "titulo": f"¿Mayor {_nombre_llano(medida)}?",
                    "motivo": "El valor más alto de una fila, comparado.",
                    "pieza": _pieza(
                        "arranque-maximo",
                        "indicador",
                        f"¿Mayor {_nombre_llano(medida)}?",
                        {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                        {
                            "rol": "indicador_maximo",
                            "salida_id": perfil["salida_id"],
                            "medida": medida,
                            # Mayor es mayor: la
                            # agregación heredada de la medida
                            # (suma/media) hacía que «¿Mayor
                            # importe?» enseñara la suma.
                            "agregacion": "maximo",
                        },
                        _procedencia(
                            salida,
                            perfil,
                            f"mayor valor de «{medida}» en una fila del periodo",
                        ),
                    ),
                }
            )
        elif agregacion in ("media", "porcentaje") and not puede_maximo:
            pass
        elif "arranque-media" not in en_panel:
            propuestas.append(
                {
                    "clave": f"media-{_normalizar(medida)}",
                    "titulo": f"¿Media de {_nombre_llano(medida)}?",
                    "motivo": "Por fila, con su comparación.",
                    "pieza": _pieza(
                        "arranque-media",
                        "indicador",
                        f"¿Media de {_nombre_llano(medida)}?",
                        {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                        {
                            "rol": "indicador_media",
                            "salida_id": perfil["salida_id"],
                            "medida": medida,
                            "agregacion": agregacion,
                        },
                        _procedencia(salida, perfil, f"media de «{medida}» por fila"),
                    ),
                }
            )
        elif puede_maximo:
            propuestas.append(
                {
                    "clave": f"maximo-{_normalizar(medida)}",
                    "titulo": f"¿Mayor {_nombre_llano(medida)}?",
                    "motivo": "La fila más grande del periodo, comparada.",
                    "pieza": _pieza(
                        "arranque-maximo",
                        "indicador",
                        f"¿Mayor {_nombre_llano(medida)}?",
                        {"x": 0, "y": 8, "ancho": 4, "alto": 2},
                        {
                            "rol": "indicador_maximo",
                            "salida_id": perfil["salida_id"],
                            "medida": medida,
                            # Mayor es mayor: la
                            # agregación heredada de la medida
                            # (suma/media) hacía que «¿Mayor
                            # importe?» enseñara la suma.
                            "agregacion": "maximo",
                        },
                        _procedencia(
                            salida, perfil, f"mayor valor de «{medida}» en una fila del periodo"
                        ),
                    ),
                }
            )
        if False:
            pass
    if perfil.get("temporal"):
        # La propuesta se calcula con todo el periodo y se declara:
        # leerla como del último periodo engañaba.
        # Al añadirla, seguirá el filtro de periodo del panel.
        for propuesta in propuestas:
            propuesta["motivo"] = (
                propuesta["motivo"].rstrip(".") + ". Calculada con todo el periodo; al añadirla "
                "seguirá el filtro de periodo."
            )
    return propuestas


def _resultado(
    salida: dict, perfil: dict, piezas: list[dict], propuestas: list[dict]
) -> dict[str, Any]:
    origen = _origen_datos(salida, perfil)
    for pieza in piezas:
        pieza.setdefault("opciones", {})["origen"] = origen
    filtros = []
    # Volumen: con pocas filas la
    # tabla es completa, así que el panel nace en «Todo» y no en
    # el último periodo recortando 5 filas a 1 en silencio. La
    # comparación sigue a un gesto: elegir «Último» en Periodo.
    seleccion_inicial = "todo" if perfil.get("volumen") == "pocas" else "ultimo"
    if perfil["temporal"]:
        filtros.append(
            {
                "id": "arranque-periodo",
                "tipo": "filtro",
                "titulo": "Periodo",
                "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
                "bloqueada": False,
                "informe_id": None,
                "datos": {
                    "tipo_filtro": "periodo",
                    "seleccion": seleccion_inicial,
                    # Para anunciar solo lo cambiado por la persona:
                    # «Todo» de nacimiento en pocas no es heredado.
                    "seleccion_inicial": seleccion_inicial,
                    "opciones": [
                        {"valor": "ultimo", "etiqueta": "Último (frente al anterior)"},
                        {"valor": "todo", "etiqueta": "Todo (sin comparación)"},
                        *[
                            {"valor": periodo["valor"], "etiqueta": periodo["etiqueta"]}
                            for periodo in (perfil.get("periodos") or [])
                        ],
                    ],
                    "afectadas": [p["id"] for p in piezas],
                },
                "opciones": {
                    "arranque": {"rol": "filtro_periodo", "salida_id": perfil["salida_id"]}
                },
            }
        )
    # Filtro de categoría (la dimensión que más explica) y de
    # rango (la medida), declarando sus piezas afectadas. Todas
    # miran el mismo subconjunto, también el desglose de esa
    # columna: el reparto cuadra con el Total.
    dimension = perfil.get("dimension_explica")
    if dimension:
        valores_cache = _cache_de(perfil).get("valores", {}).get(dimension)
        if valores_cache is not None:
            valores_dim = list({
                f"sin {dimension}" if es_vacio(v) else str(v)
                for v in valores_cache
            })
        else:
            valores_dim = list({
                f"sin {dimension}" if es_vacio(fila.get(dimension))
                else str(fila.get(dimension))
                for fila in salida.get("filas") or []
            })
        if 2 <= len(valores_dim) <= 20:
            filtros.append(
                {
                    "id": "arranque-categoria",
                    "tipo": "filtro",
                    "titulo": _nombre_llano(dimension).capitalize(),
                    "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
                    "bloqueada": False,
                    "informe_id": None,
                    "datos": {
                        "avisos": [],
                        "tipo_filtro": "categoria",
                        "seleccion": None,
                        "limites": None,
                        "opciones": [{"valor": v, "etiqueta": v} for v in sorted(valores_dim)],
                        "afectadas": [p["id"] for p in piezas],
                    },
                    "opciones": {
                        "arranque": {
                            "rol": "filtro_categoria",
                            "salida_id": perfil["salida_id"],
                            "columna": dimension,
                        }
                    },
                }
            )
    medida = perfil.get("medida_principal")
    perfil_medida = next((c for c in perfil["columnas"] if c["nombre"] == medida), None)
    if (
        perfil_medida is not None
        and perfil_medida.get("minimo") is not None
        and perfil_medida.get("maximo") is not None
    ):
        # Constante también presente y explicado (
        # ): el filtro no desaparece sin decir por qué.
        constante = perfil_medida["minimo"] == perfil_medida["maximo"]
        filtros.append(
            {
                "id": "arranque-rango",
                "tipo": "filtro",
                "titulo": _nombre_llano(medida).capitalize(),
                "posicion": {"x": 0, "y": 0, "ancho": 3, "alto": 2},
                "bloqueada": False,
                "informe_id": None,
                "datos": {
                    "avisos": [],
                    "tipo_filtro": "rango",
                    "constante": constante,
                    "seleccion": None,
                    "opciones": [],
                    "limites": {
                        "minimo": perfil_medida["minimo"],
                        "maximo": perfil_medida["maximo"],
                        "paso": None,
                    },
                    "afectadas": [p["id"] for p in piezas],
                },
                "opciones": {
                    "arranque": {
                        "rol": "filtro_rango",
                        "salida_id": perfil["salida_id"],
                        "columna": medida,
                    }
                },
            }
        )
    avisos = _avisos_salud(salida, perfil, seleccion_inicial)
    contexto = _contexto_reloj(
        salida, perfil,
        ({"nivel": avisos[0][0], "mensaje": avisos[0][1]}
         if avisos else {"nivel": "verde", "mensaje": "Sin alertas"}),
        "panel compuesto al abrir el Dashboard")
    return {
        "hay_datos": True,
        "motivo": None,
        "perfil": perfil,
        "contexto": contexto,
        "definicion": {
            "version": 1,
            "modo_vista": "panel",
            "zoom": 1.0,
            "filtros": filtros,
            "piezas": piezas,
            "arranque": {
                "salida_id": perfil["salida_id"],
                "primera_visita_hecha": False,
                "descartadas": [],
            },
        },
        "propuestas": propuestas,
    }
