"""Entradas buscables del catálogo y búsqueda con motivo del encaje.

Una entrada por operación, con selector de variantes visible y
explicación de una línea. La búsqueda puntúa por palabras de la
variante y dice con qué ha coincidido; en Todos, General va primero
aunque una sectorial puntúe más.
"""

from .bases import (
    _BASE_POR_ID,
    MAPA_SECTORIAL_BASE,
    MAPA_SECUNDARIAS_GENERAL_BASE,
    PLANTILLAS_GENERALES,
)
from .metadatos import _preseleccionada, _sin_acentos
from .puntuacion import (
    _MAX_RESULTADOS_BUSQUEDA,
    _PALABRAS_EXTRA_BUSQUEDA,
    _coincide_frase_propia,
    _frase_en_texto,
    _indexar_campos,
    _normalizar_busqueda,
    _puntuar_campos,
    _recortar_busqueda,
    _tokens_busqueda,
)

__all__ = [
    "_entradas_busqueda",
    "buscar_catalogo",
    "pregunta_busqueda",
]


_REALES_POR_ID: dict | None = None


def _plantilla_real(plantilla_id: str) -> dict:
    """Plantilla real del catálogo (palabras clave, para quién…)."""
    global _REALES_POR_ID
    if _REALES_POR_ID is None:
        from etlmaster.trabajo.plantillas import catalogo_contextualizadas, catalogo_plantillas

        _REALES_POR_ID = {p["id"]: p for p in catalogo_plantillas()}
        _REALES_POR_ID.update({p["id"]: p for p in catalogo_contextualizadas()})
    return _REALES_POR_ID.get(plantilla_id, {})


_ENTRADAS_BUSQUEDA: tuple[dict, ...] | None = None


def _entradas_busqueda() -> tuple[dict, ...]:
    """Las 368 entradas buscables con sus campos indexados, una vez.

    Generales y sectoriales de siempre (64) y contextualizadas del
    registro (304) con la misma estructura de campos, para que el
    ranking no premie a las generales solo por tener más texto: en
    las contextualizadas se indexan intención, salida, errores
    típicos y descripción, no solo el nombre.
    """
    global _ENTRADAS_BUSQUEDA
    if _ENTRADAS_BUSQUEDA is not None:
        return _ENTRADAS_BUSQUEDA
    from etlmaster.trabajo.plantillas import categorias_de_sector
    from etlmaster.trabajo.registro_tareas import TAREAS_ESTUDIADAS, preguntas_tarea

    entradas: list[dict] = []

    def campos_comunes(entrada: dict, real: dict) -> list[tuple[str, float, tuple]]:
        base = entrada["base"]
        return [
            ("nombre", 10.0, (entrada["nombre"],)),
            ("palabras", 9.0, tuple(entrada["palabras_propias"])),
            ("palabras", 9.0, tuple(real.get("palabras_clave") or ())),
            ("palabras", 10.0, _PALABRAS_EXTRA_BUSQUEDA.get(entrada["plantilla_id"], ())),
            ("palabras", 8.5, _PALABRAS_EXTRA_BUSQUEDA.get(base["id"], ())),
            ("sector", 4.0, (entrada["sector"],)),
            ("base", 4.0, (base["nombre"],) if base["nombre"] != entrada["nombre"] else ()),
            ("descripcion", 3.0, (real.get("descripcion") or base["descripcion"],)),
            ("descripcion", 2.5, (real.get("para_quien") or "", real.get("tarea_llano") or "")),
            ("descripcion", 2.5, (base["necesitas"], base["obtienes"])),
            ("sector", 4.0, tuple(real.get("tipos_negocio") or ())),
            (
                "variantes",
                5.0,
                tuple(texto for v in base["variantes"] for texto in (v["nombre"], *v["palabras"])),
            ),
            ("descripcion", 2.0, tuple(v["explicacion"] for v in base["variantes"])),
        ]

    for orden, base in enumerate(PLANTILLAS_GENERALES):
        entrada = {
            "orden": orden,
            "tipo": "general",
            "plantilla_id": base["id"],
            "nombre": base["nombre"],
            "sector": "General",
            "base": base,
            "variante_preseleccionada": _preseleccionada(base)["id"],
            "palabras_propias": base["palabras"],
            "tarea": None,
        }
        entrada["campos"] = _indexar_campos(campos_comunes(entrada, _plantilla_real(base["id"])))
        entradas.append(entrada)
    for orden, mapa in enumerate(MAPA_SECUNDARIAS_GENERAL_BASE.values()):
        if mapa["plantilla_id"] in _BASE_POR_ID:
            continue
        entrada = {
            "orden": 500 + orden,
            "tipo": "general",
            "plantilla_id": mapa["plantilla_id"],
            "nombre": mapa["nombre"],
            "sector": "General",
            "base": _BASE_POR_ID[mapa["base_id"]],
            "variante_preseleccionada": mapa["variante_preseleccionada"],
            "palabras_propias": mapa["palabras"],
            "tarea": None,
        }
        entrada["campos"] = _indexar_campos(
            campos_comunes(entrada, _plantilla_real(mapa["plantilla_id"]))
        )
        entradas.append(entrada)
    for orden, mapa in enumerate(MAPA_SECTORIAL_BASE.values()):
        entrada = {
            "orden": 1000 + orden,
            "tipo": "sector",
            "plantilla_id": mapa["plantilla_id"],
            "nombre": mapa["nombre"],
            "sector": mapa["sector"],
            "base": _BASE_POR_ID[mapa["base_id"]],
            "variante_preseleccionada": mapa["variante_preseleccionada"],
            "palabras_propias": mapa["palabras"],
            "tarea": None,
        }
        entrada["campos"] = _indexar_campos(
            campos_comunes(entrada, _plantilla_real(mapa["plantilla_id"]))
        )
        entradas.append(entrada)
    for orden, tarea in enumerate(TAREAS_ESTUDIADAS):
        base = _BASE_POR_ID[tarea["base_id"]]
        real = _plantilla_real(tarea["id"])
        variante = next(v for v in base["variantes"] if v["id"] == tarea["variante_id"])
        entrada = {
            "orden": 2000 + orden,
            "tipo": "sector_contextualizada",
            "plantilla_id": tarea["id"],
            "nombre": tarea["nombre"],
            "sector": tarea["sector"],
            "base": base,
            "variante_preseleccionada": tarea["variante_id"],
            "palabras_propias": [tarea["nombre"], tarea["sector"], tarea["salida"]],
            "tarea": tarea,
        }
        entrada["campos"] = _indexar_campos(
            [
                ("nombre", 10.0, (tarea["nombre"],)),
                ("intencion", 7.5, tuple(tarea["frases_intencion"])),
                ("salida", 6.5, (tarea["salida"],)),
                ("errores", 5.5, (tarea["errores_tipicos"],)),
                ("descripcion", 3.0, (real.get("descripcion") or "",)),
                ("sector", 4.0, (tarea["sector"], tarea["profesion"])),
                ("sector", 3.5, tuple(tarea["sinonimos_sector"])),
                ("frecuencia", 3.0, (tarea["frecuencia"],)),
                ("base", 3.5, (base["nombre"],)),
                ("descripcion", 2.0, (base["descripcion"], base["necesitas"], base["obtienes"])),
                ("variantes", 4.0, (variante["nombre"], *variante["palabras"])),
            ]
        )
        entradas.append(entrada)
    for entrada in entradas:
        entrada["categorias"] = categorias_de_sector(entrada["sector"])
        entrada["nombre_norm"] = _normalizar_busqueda(entrada["nombre"])
        if entrada["tarea"] is not None:
            entrada["preguntas"] = preguntas_tarea(entrada["tarea"])
    _ENTRADAS_BUSQUEDA = tuple(entradas)
    return _ENTRADAS_BUSQUEDA


def _bonus_frase(frase: str, entrada: dict) -> float:
    """La frase entera en un campo manda sobre palabras sueltas."""
    if not frase:
        return 0.0
    bonus = 0.0
    nombre_norm = entrada["nombre_norm"]
    if frase == nombre_norm:
        return 1000.0
    if len(nombre_norm.split()) >= 2 and _frase_en_texto(nombre_norm, frase):
        bonus += 220.0
    una_palabra = len(frase.split()) == 1
    for campo in entrada["campos"]:
        if any(_frase_en_texto(frase, texto) for texto in campo["normalizados"]):
            if campo["etiqueta"] == "nombre":
                bonus = max(bonus, 55.0 if una_palabra else 90.0)
            elif campo["etiqueta"] in ("palabras", "intencion"):
                bonus = max(bonus, 55.0 if una_palabra else 70.0)
            elif campo["etiqueta"] in ("salida", "errores", "variantes"):
                bonus = max(bonus, 30.0 if una_palabra else 35.0)
            elif campo["etiqueta"] == "descripcion":
                bonus = max(bonus, 15.0)
    return bonus


def buscar_catalogo(texto: str = "", sector: str = "") -> list[dict]:
    """Busca con tus palabras en generales, sectoriales y contextualizadas.

    Sin texto, ``sector`` es la categoría que se está mirando
    (``Todos``/vacío: las 64 de siempre, General primero; ``General``:
    43; un sector: sus sectoriales y contextualizadas). Con texto,
    el sector elegido es un impulso, no un filtro: lo de tu sector
    sube, pero una plantilla de otro sector que encaja mejor sigue
    saliendo. ``General`` y ``Todos`` no impulsan a nadie.

    La búsqueda entiende verbos y sinónimos («quién no ha pagado»,
    «alumnos que faltan»), indexa intención/salida/errores/
    descripción de las 304 contextualizadas, suma campos con rareza
    y, si salen pocos resultados, reintenta con errata de una
    edición («inbentario»). La cola se corta: como mucho 50, y la
    interfaz pinta 10 con «ver más».
    """
    if not isinstance(texto, str) or not isinstance(sector, str):
        raise TypeError("texto y sector deben ser texto")
    frase = _normalizar_busqueda(_recortar_busqueda(texto))
    tokens = _tokens_busqueda(frase)
    if frase and not tokens:
        # Solo vacías («a», «quiero», «no»…): no buscan nada.
        return []
    sector_norm = _sin_acentos(sector)
    entradas = _entradas_busqueda()

    if not frase:
        if sector_norm in ("", "todos"):
            visibles = [e for e in entradas if e["tipo"] != "sector_contextualizada"]
        elif sector_norm == "general":
            visibles = [e for e in entradas if e["tipo"] == "general"]
        else:
            visibles = [
                e
                for e in entradas
                if _sin_acentos(e["sector"]) == sector_norm
                or sector_norm in {_sin_acentos(c) for c in e["categorias"]}
            ]
        visibles.sort(
            key=lambda e: (
                0 if e["tipo"] == "general" else 1,
                e["orden"],
            )
        )
        return [
            {
                "plantilla_id": e["plantilla_id"],
                "nombre": e["nombre"],
                "tipo": e["tipo"],
                "sector": e["sector"],
                "categorias": e["categorias"],
                "base_id": e["base"]["id"],
                "base_nombre": e["base"]["nombre"],
                "variante_id": e["variante_preseleccionada"],
                "variante_nombre": next(
                    v["nombre"]
                    for v in e["base"]["variantes"]
                    if v["id"] == e["variante_preseleccionada"]
                ),
                "ajuste_id": None,
                "motivo": (
                    "General: la operación en llano"
                    if e["tipo"] == "general"
                    else f"Con el nombre de tu sector: es {e['base']['nombre'].lower()}"
                ),
                "puntos": 0,
                "preguntas": e.get("preguntas", []),
            }
            for e in visibles
        ]

    impulso_sector = sector_norm not in ("", "todos", "general")

    def puntuar(con_errata: bool) -> list[dict]:
        resultados: list[dict] = []
        for entrada in entradas:
            base = entrada["base"]
            puntos, acertados, erratas = _puntuar_campos(
                tokens, entrada["campos"], con_errata=con_errata
            )
            bonus = (
                _bonus_frase(frase, entrada)
                if acertados or frase == entrada["nombre_norm"]
                else 0.0
            )
            puntos += bonus
            if len(tokens) == 1 and entrada["tipo"] != "sector_contextualizada":
                # Una palabra suelta es ambigua entre sectores: la
                # general/sectorial de siempre va antes que una
                # contextualizada de un sector que no has elegido.
                # Con tu sector elegido, el impulso de abajo la
                # pone delante igual.
                puntos += 20.0
            if puntos <= 0 or (not acertados and bonus < 70):
                continue
            variante_id = entrada["variante_preseleccionada"]
            ajuste_id = None
            motivo = "Coincide con «" + ", ".join(sorted(acertados)) + "»" if acertados else ""
            if frase == entrada["nombre_norm"] or bonus >= 90:
                motivo = f"Coincide con su nombre «{entrada['nombre']}»"
            # La variante solo cambia si la búsqueda dice su frase
            # entera, y nunca buscando el nombre exacto. En las
            # contextualizadas la variante es la de su patrón.
            if entrada["tipo"] != "sector_contextualizada" and frase != entrada["nombre_norm"]:
                for variante in base["variantes"]:
                    if variante["id"] == variante_id:
                        continue
                    a_v = _coincide_frase_propia(frase, variante["nombre"], variante["palabras"])
                    if a_v:
                        variante_id = variante["id"]
                        cobertura = len(_normalizar_busqueda(a_v).split()) / max(
                            1, len(frase.split())
                        )
                        puntos += 120.0 * min(1.0, cobertura)
                        motivo = (
                            f"Coincide con la variante «{variante['nombre']}» "
                            f"de {base['nombre']} («{a_v}»)"
                        )
                        break
                ajuste = base["ajuste_columnas"]
                if ajuste:
                    a_a = _coincide_frase_propia(frase, ajuste["nombre"], ajuste["palabras"])
                    if a_a:
                        cobertura = len(_normalizar_busqueda(a_a).split()) / max(
                            1, len(frase.split())
                        )
                        puntos += 110.0 * min(1.0, cobertura)
                        ajuste_id = ajuste["id"]
                        motivo = (
                            f"Coincide con el ajuste aparte «{ajuste['nombre']}» "
                            f"de {base['nombre']} («{a_a}»); la variante no cambia"
                        )
            # Sector impulso, no filtro: tu sector sube; el resto
            # sigue saliendo si encaja. Nombrar el sector en la
            # búsqueda («… Clínica») impulsa igual.
            es_de_sector = impulso_sector and (
                _sin_acentos(entrada["sector"]) == sector_norm
                or sector_norm in {_sin_acentos(c) for c in entrada["categorias"]}
            )
            sector_nombrado = (
                _frase_en_texto(_normalizar_busqueda(entrada["sector"]), frase)
                and entrada["sector"] != "General"
            )
            if es_de_sector or sector_nombrado:
                puntos = puntos * 1.45 + 18.0
                if es_de_sector and entrada["sector"] != "General":
                    motivo = (motivo + f" y es de tu sector ({entrada['sector']})").strip()
            if erratas:
                motivo = (
                    motivo + " (errata parecida a «" + ", ".join(sorted(erratas)) + "»)"
                ).strip()
            resultados.append(
                {
                    "plantilla_id": entrada["plantilla_id"],
                    "nombre": entrada["nombre"],
                    "tipo": entrada["tipo"],
                    "sector": entrada["sector"],
                    "categorias": entrada["categorias"],
                    "base_id": base["id"],
                    "base_nombre": base["nombre"],
                    "variante_id": variante_id,
                    "variante_nombre": next(
                        v["nombre"] for v in base["variantes"] if v["id"] == variante_id
                    ),
                    "ajuste_id": ajuste_id,
                    "motivo": motivo,
                    "puntos": round(puntos),
                    "preguntas": entrada.get("preguntas", []),
                    "_orden": entrada["orden"],
                    "_exacto": 0 if frase == entrada["nombre_norm"] else 1,
                    "_acertados": acertados,
                }
            )
        return resultados

    resultados = puntuar(con_errata=False)
    acertados_totales: set[str] = set()
    for resultado in resultados:
        acertados_totales.update(resultado["_acertados"])
    if len(resultados) < 5 or (len(resultados) < 10 and len(acertados_totales) < len(tokens)):
        # Pocos resultados: quizá es una errata de una edición.
        con_errata = puntuar(con_errata=True)
        por_id = {r["plantilla_id"]: r for r in resultados}
        for resultado in con_errata:
            anterior = por_id.get(resultado["plantilla_id"])
            if anterior is None or resultado["puntos"] > anterior["puntos"]:
                por_id[resultado["plantilla_id"]] = resultado
        resultados = list(por_id.values())

    tipo_orden = {"general": 0, "sector": 1, "sector_contextualizada": 2}
    resultados.sort(key=lambda r: (r["_exacto"], -r["puntos"], tipo_orden[r["tipo"]], r["_orden"]))
    if resultados:
        # Corte de cola: fuera el ruido muy por debajo del primero.
        umbral = max(6.0, 0.36 * resultados[0]["puntos"])
        resultados = [r for r in resultados if r["puntos"] >= umbral][:_MAX_RESULTADOS_BUSQUEDA]
    for resultado in resultados:
        del resultado["_orden"]
        del resultado["_exacto"]
        del resultado["_acertados"]
    return resultados


def pregunta_busqueda(texto: str, resultados: list[dict]) -> dict | None:
    """Pregunta guiada cuando la búsqueda duda o no encuentra nada.

    Cero resultados no es un callejón: se pregunta qué se quiere
    conseguir, con chips de intenciones frecuentes. Si los dos
    primeros empatan casi, se pregunta cuál se parece más, con los
    nombres candidatos como chips. La interfaz pinta lo mismo con
    esta regla sobre los puntos que devuelve ``buscar_catalogo``.
    """
    if not resultados:
        return {
            "tipo": "cero",
            "pregunta": "¿Qué quieres conseguir con tus datos?",
            "chips": [
                "quién no ha pagado",
                "qué vence pronto",
                "quitar repetidos",
                "juntar dos archivos",
                "resumen por grupo",
                "qué falta",
            ],
        }
    if len(resultados) >= 2:
        primero, segundo = resultados[0], resultados[1]
        exacto = _normalizar_busqueda(texto) == _normalizar_busqueda(primero["nombre"])
        if not exacto and primero["puntos"] > 0 and segundo["puntos"] >= 0.88 * primero["puntos"]:
            return {
                "tipo": "duda",
                "pregunta": "¿Cuál se parece más a lo tuyo?",
                "chips": [r["nombre"] for r in resultados[:3]],
            }
    return None
