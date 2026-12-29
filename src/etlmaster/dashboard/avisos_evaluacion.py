"""Propuesta, vista previa y evaluación de avisos.

Umbral propuesto desde el histórico con cuentas comprobables, qué
pasaría con los datos de hoy y evaluación sin ruido de la serie.
"""

import math
from typing import Any

from .avisos_reglas import (
    _ULTIMO_PERIODO,
    _ULTIMOS_PERIODOS,
    _VENTANA_CERRADOS,
    _VENTANA_PLURAL,
    _VENTANA_SEGUIDOS,
    MIN_VENTANAS_PROPUESTA,
    VALOR_PERSONAL_OCULTO,
    _error,
    _texto_ventanas_cerradas,
    _texto_ventanas_seguidas,
    formatear_cifra,
    formato_cifra,
)


def cumple_umbral(valor: float, comparador: str, umbral: float) -> bool:
    """El borde exacto: «baja de 30» no salta con 30."""
    if comparador == "menor":
        return valor < umbral
    if comparador == "menor_igual":
        return valor <= umbral
    if comparador == "mayor":
        return valor > umbral
    return valor >= umbral


def _percentil_ordenado(ordenados: list[float], porcentaje: int) -> float:
    """Percentil por rango más cercano: el de las cuentas de S10.

    Con 20 valores, el 25 es el 5.º, el 75 el 15.º y el 10 el 2.º:
    índice ``ceil(p/100 · n)``, comprobable a mano.
    """
    indice = max(1, math.ceil(porcentaje / 100 * len(ordenados)))
    return ordenados[indice - 1]


def propuesta_desde_serie(
    valores_cerrados: list[float],
    direccion: str,
    formato: str,
    persistencia: int = 1,
    granularidad: str = "dia",
) -> dict[str, Any]:
    """Propuesta de umbral desde el histórico, con cuentas.

    Rango normal = percentiles 25–75 en llano; umbral propuesto en
    el percentil 10 si se avisa de bajada o el 90 si de subida,
    redondeado al formato de la cifra; cuenta retrospectiva honesta
    de cuántas veces habría saltado en las ventanas miradas, con la
    persistencia pedida. Sin serie suficiente no se propone nada y
    se dice por qué. Nunca se guarda sola.
    """
    valores = [float(v) for v in valores_cerrados if v is not None]
    if direccion not in ("baja", "sube"):
        raise _error("La propuesta tiene que decir si avisa de bajada o de subida.")
    if len(valores) < MIN_VENTANAS_PROPUESTA:
        return {
            "hay_propuesta": False,
            "ventanas_cerradas": len(valores),
            "minimo_ventanas": MIN_VENTANAS_PROPUESTA,
            "motivo": (
                "No hay histórico suficiente para proponer una "
                f"cifra: hacen falta al menos "
                f"{MIN_VENTANAS_PROPUESTA} "
                f"{_VENTANA_PLURAL.get(granularidad, 'periodos')} ya "
                f"{_VENTANA_CERRADOS.get(granularidad, 'cerrados')} "
                f"con cifra y hay {len(valores)}. Pon tú la cifra a "
                "partir de la que quieres que avise."),
        }
    ordenados = sorted(valores)
    normal_desde = _percentil_ordenado(ordenados, 25)
    normal_hasta = _percentil_ordenado(ordenados, 75)
    percentil = 10 if direccion == "baja" else 90
    crudo = _percentil_ordenado(ordenados, percentil)
    decimales = 1 if formato == "porcentaje" else 2
    umbral = round(crudo, decimales)
    if umbral <= 0:
        return {
            "hay_propuesta": False,
            "ventanas_cerradas": len(valores),
            "minimo_ventanas": MIN_VENTANAS_PROPUESTA,
            "motivo": (
                "El histórico no da una cifra usable mayor que cero "
                "para proponer: pon tú la cifra a partir de la que "
                "quieres que avise."),
        }
    comparador = "menor" if direccion == "baja" else "mayor"
    saltos = 0
    racha = 0
    for valor in valores:
        if cumple_umbral(valor, comparador, umbral):
            racha += 1
            if racha == max(1, persistencia):
                saltos += 1
        else:
            racha = 0
    verbo = "baja de" if direccion == "baja" else "sube de"
    return {
        "hay_propuesta": True,
        "direccion": direccion,
        "umbral_propuesto": umbral,
        "comparador": comparador,
        "rango_normal": {"desde": normal_desde, "hasta": normal_hasta},
        "ventanas_cerradas": len(valores),
        "veces_habria_saltado": saltos,
        "persistencia": max(1, persistencia),
        "explicacion": (
            f"Lo normal es {formatear_cifra(normal_desde, formato)}–"
            f"{formatear_cifra(normal_hasta, formato)}; avisar si "
            f"{verbo} {formatear_cifra(umbral, formato)} habría "
            f"saltado {saltos} "
            f"{'vez' if saltos == 1 else 'veces'} en "
            f"{_ULTIMOS_PERIODOS.get(granularidad, 'los últimos')} "
            f"{len(valores)} "
            f"{_VENTANA_PLURAL.get(granularidad, 'periodos')} ya "
            f"{_VENTANA_CERRADOS.get(granularidad, 'cerrados')}."),
    }


def vista_previa_desde_serie(
    regla: dict[str, Any],
    ventanas: list[dict[str, Any]],
    cifra_total: float | None,
) -> dict[str, Any]:
    """«Con los datos de hoy: saltaría / no saltaría».

    Solo lee la serie ya calculada con el productor del panel: no
    crea episodio, no marca nada como visto y no evalúa en fondo.
    ``saltaria`` es ``None`` cuando con los datos de hoy no se puede
    decir, y el motivo lo declara en llano.
    """
    condicion = regla["condicion"]
    granularidad = regla["ventana"]["granularidad"]
    formato = formato_cifra(regla)
    if condicion["tipo"] == "umbral" and granularidad == "total":
        if cifra_total is None:
            return {
                "saltaria": None, "cifra_actual": None,
                "periodo": "cifra total",
                "declaracion": (
                    "Con los datos de hoy no se puede decir: la cifra "
                    "total no tiene valores con ese recorte; no es un cero."),
            }
        saltaria = cumple_umbral(
            cifra_total, condicion["comparador"], condicion["umbral"])
        return {
            "saltaria": saltaria, "cifra_actual": cifra_total,
            "periodo": "cifra total",
            "declaracion": (
                f"Con los datos de hoy: "
                f"{'saltaría' if saltaria else 'no saltaría'} "
                f"(la cifra total vale "
                f"{formatear_cifra(cifra_total, formato)})."),
        }
    con_valor = [v for v in ventanas if v.get("valor") is not None]
    if condicion["tipo"] == "umbral":
        persistencia = int(condicion.get("persistencia") or 1)
        ultimas = ventanas[-persistencia:] if ventanas else []
        if len(ultimas) < persistencia or any(
                v.get("valor") is None for v in ultimas):
            return {
                "saltaria": False,
                "cifra_actual": con_valor[-1]["valor"] if con_valor else None,
                "periodo": con_valor[-1]["etiqueta"] if con_valor else None,
                "declaracion": (
                    "Con los datos de hoy: no saltaría todavía; aún no "
                    f"hay {_texto_ventanas_seguidas(persistencia, granularidad)} "
                    "con cifra para contar la racha."),
            }
        saltaria = all(
            cumple_umbral(v["valor"], condicion["comparador"],
                          condicion["umbral"])
            for v in ultimas)
        ultima = ultimas[-1]
        en_curso = "" if ultima.get("cerrada") else (
            f" {_ULTIMO_PERIODO[granularidad].capitalize()} "
            f"({ultima['etiqueta']}) aún va en curso.")
        racha = ""
        if persistencia > 1:
            racha = (
                f" Racha mirada: {ultimas[0]['etiqueta']} a "
                f"{ultima['etiqueta']}.")
        return {
            "saltaria": saltaria, "cifra_actual": ultima["valor"],
            "periodo": ultima["etiqueta"],
            "ventana_en_curso": not bool(ultima.get("cerrada")),
            "declaracion": (
                f"Con los datos de hoy: "
                f"{'saltaría' if saltaria else 'no saltaría'} "
                f"({_ULTIMO_PERIODO[granularidad]}, "
                f"{ultima['etiqueta']}, vale "
                f"{formatear_cifra(ultima['valor'], formato)})."
                f"{racha}{en_curso}"),
        }
    if condicion["tipo"] == "variacion":
        # La persistencia cuenta variaciones seguidas, no solo la
        # última: «durante 2 meses seguidos» exige que las 2 últimas
        # variaciones cerradas cumplan, cada una frente a su periodo
        # anterior. La ventana en curso no completa
        # la racha; con persistencia 1 y sin 2 cerradas se mira la
        # pareja con la en curso, declarándolo, como hasta ahora.
        persistencia = int(condicion.get("persistencia") or 1)
        # Las ventanas cerradas se miran contiguas y con sus
        # huecos: una ventana sin cifra rompe la racha, no se
        # salta en silencio contando como seguidos los periodos
        # separados por el hueco ni comparando con un periodo más
        # viejo llamándolo «el anterior».
        cerradas = [v for v in ventanas if v.get("cerrada")]
        if persistencia > 1:
            tramo = cerradas[-(persistencia + 1):]
            huecos = [v for v in tramo if v.get("valor") is None]
            if len(tramo) < persistencia + 1 or huecos:
                if huecos:
                    etiquetas = ", ".join(
                        str(v["etiqueta"]) for v in huecos)
                    motivo = (
                        f"{etiquetas} no tiene cifra con ese recorte "
                        "y rompe la racha: los periodos separados por "
                        "ese hueco no son seguidos.")
                else:
                    motivo = (
                        f"aún no hay "
                        f"{_texto_ventanas_cerradas(persistencia, granularidad)} "
                        f"{_VENTANA_SEGUIDOS[granularidad]} "
                        "con variación que contar para la racha pedida.")
                return {
                    "saltaria": False,
                    "cifra_actual": (
                        con_valor[-1]["valor"] if con_valor else None),
                    "periodo": (
                        con_valor[-1]["etiqueta"] if con_valor else None),
                    "declaracion": (
                        "Con los datos de hoy: no saltaría todavía; "
                        + motivo),
                }
        elif len(cerradas) >= 2:
            tramo = cerradas[-2:]
        else:
            # Sin 2 cerradas, la pareja contigua con la ventana en
            # curso, declarándolo, como hasta ahora.
            tramo = ventanas[-2:]
        if len(tramo) < 2:
            return {
                "saltaria": None,
                "cifra_actual": con_valor[-1]["valor"] if con_valor else None,
                "periodo": con_valor[-1]["etiqueta"] if con_valor else None,
                "declaracion": (
                    "Con los datos de hoy no se puede decir: aún no hay "
                    "dos periodos con cifra para comparar con el "
                    "periodo anterior."),
            }
        huecos = [v for v in tramo if v.get("valor") is None]
        if huecos:
            etiquetas = ", ".join(str(v["etiqueta"]) for v in huecos)
            return {
                "saltaria": None,
                "cifra_actual": tramo[-1].get("valor"),
                "cifra_anterior": tramo[0].get("valor"),
                "periodo": tramo[-1]["etiqueta"],
                "periodo_anterior": tramo[0]["etiqueta"],
                "ventana_en_curso": not bool(tramo[-1].get("cerrada")),
                "declaracion": (
                    "Con los datos de hoy no se puede decir: "
                    f"{etiquetas} no tiene cifra con ese recorte, así "
                    "que no hay variación que calcular frente al "
                    "periodo anterior; no se salta el hueco comparando "
                    "con un periodo más viejo."),
            }
        direccion_pedida = (
            "baja" if condicion["comparador"].startswith("menor") else "sube")

        def _variacion_cumple(anterior, actual):
            """(cumple|None si no calculable, texto de la variación)."""
            if condicion["unidad"] == "porcentaje":
                if anterior["valor"] == 0:
                    return None, ""
                variacion = (100 * (actual["valor"] - anterior["valor"])
                             / anterior["valor"])
                magnitud = abs(variacion)
                direccion_real = (
                    "baja" if variacion < 0
                    else "sube" if variacion > 0 else "igual")
                texto = (
                    f"{formatear_cifra(abs(variacion), 'porcentaje')} "
                    f"{'menos' if variacion < 0 else 'más'} que "
                    f"{anterior['etiqueta']}")
            else:
                diferencia = actual["valor"] - anterior["valor"]
                magnitud = abs(diferencia)
                direccion_real = (
                    "baja" if diferencia < 0
                    else "sube" if diferencia > 0 else "igual")
                texto = (
                    f"{formatear_cifra(abs(diferencia), formato)} "
                    f"{'menos' if diferencia < 0 else 'más'} que "
                    f"{anterior['etiqueta']}")
            if direccion_real != direccion_pedida:
                return False, texto
            if condicion["comparador"] in ("menor", "mayor"):
                return magnitud > condicion["umbral"], texto
            return magnitud >= condicion["umbral"], texto

        resultados = [
            _variacion_cumple(tramo[i], tramo[i + 1])
            for i in range(len(tramo) - 1)]
        anterior, actual = tramo[-2], tramo[-1]
        texto_variacion = resultados[-1][1]
        if any(resultado is False for resultado, _ in resultados):
            saltaria: bool | None = False
        elif any(resultado is None for resultado, _ in resultados):
            # Alguna variación de la racha no se puede calcular
            # (periodo anterior a cero en porcentaje): no es un
            # «no pasa» ni un «saltaría» fingido.
            cero = next(
                tramo[i] for i, (resultado, _) in enumerate(resultados)
                if resultado is None)
            return {
                "saltaria": None, "cifra_actual": actual["valor"],
                "cifra_anterior": anterior["valor"],
                "periodo": actual["etiqueta"],
                "periodo_anterior": anterior["etiqueta"],
                "ventana_en_curso": not bool(actual.get("cerrada")),
                "declaracion": (
                    "Con los datos de hoy no se puede decir en "
                    f"porcentaje: el periodo anterior "
                    f"({cero['etiqueta']}) valía cero y no hay "
                    "variación que calcular."),
            }
        else:
            saltaria = True
        en_curso = "" if actual.get("cerrada") else (
            f" {_ULTIMO_PERIODO[granularidad].capitalize()} "
            f"({actual['etiqueta']}) aún va en curso: la comparación "
            "es con el periodo anterior entero y se declara así.")
        racha = ""
        if persistencia > 1:
            racha = (
                f" Racha mirada: {tramo[1]['etiqueta']} a "
                f"{actual['etiqueta']}, "
                f"{_texto_ventanas_seguidas(persistencia, granularidad)}.")
        return {
            "saltaria": saltaria, "cifra_actual": actual["valor"],
            "cifra_anterior": anterior["valor"],
            "periodo": actual["etiqueta"],
            "periodo_anterior": anterior["etiqueta"],
            "ventana_en_curso": not bool(actual.get("cerrada")),
            "declaracion": (
                f"Con los datos de hoy: "
                f"{'saltaría' if saltaria else 'no saltaría'} "
                f"({actual['etiqueta']} vale "
                f"{formatear_cifra(actual['valor'], formato)}, "
                f"{texto_variacion}).{racha}{en_curso}"),
        }
    raise _error("La vista previa de fuente la compone el servicio con la llegada real.")


def entidades_ausentes(
    serie_entidades: dict[str, list[float | None]],
    periodos_ausencia: int,
    umbral_importancia: float | None,
    activas_en_curso: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Entidades ausentes hoy según la serie por ventana cerrada.

    ``serie_entidades`` alinea cada entidad con las ventanas
    cerradas miradas (``None`` = sin actividad en esa ventana). Una
    entidad salta si lleva los últimos ``periodos_ausencia`` sin
    actividad y su última ventana con actividad antes de la racha
    alcanzó la importancia (o no hay umbral, entidad concreta).
    Entidad que nunca constó no salta, y la que volvió en la
    ventana en curso sigue activa hoy: no salta aunque lleve los
    periodos cerrados sin actividad.
    """
    activas = activas_en_curso or set()
    ausentes: list[dict[str, Any]] = []
    for entidad, valores in serie_entidades.items():
        if entidad in activas:
            continue
        if len(valores) <= periodos_ausencia:
            continue
        racha = valores[-periodos_ausencia:]
        if any(valor is not None for valor in racha):
            continue
        previas = [v for v in valores[:-periodos_ausencia] if v is not None]
        if not previas:
            continue
        ultima = previas[-1]
        if umbral_importancia is not None and ultima < umbral_importancia:
            continue
        ausentes.append({
            "entidad": entidad,
            "ultima_actividad_valor": ultima,
            "periodos_sin_actividad": periodos_ausencia,
        })
    return ausentes


def vista_previa_ausencia(
    regla: dict[str, Any],
    serie_entidades: dict[str, list[float | None]],
    etiquetas_cerradas: list[str],
    personal: bool,
    activas_en_curso: set[str] | None = None,
) -> dict[str, Any]:
    """Previa de ausencia con conteo y sin nombres personales."""
    condicion = regla["condicion"]
    periodos = int(condicion["periodos_ausencia"])
    granularidad = regla["ventana"]["granularidad"]
    activas = activas_en_curso or set()
    if condicion.get("entidad_valor") is not None:
        clave = str(condicion["entidad_valor"])
        if clave in activas:
            # Volvió en la ventana en curso: sigue activa hoy,
            # conste o no en las cerradas miradas.
            return {
                "saltaria": False, "entidades_ausentes": 0,
                "nombres": [], "activa_en_curso": True,
                "periodo": etiquetas_cerradas[-1] if etiquetas_cerradas else None,
                "declaracion": (
                    "Con los datos de hoy: no saltaría (la entidad "
                    "vigilada tiene actividad en el periodo en curso: "
                    "sigue activa)."),
            }
        if clave not in serie_entidades or all(
                v is None for v in serie_entidades[clave]):
            return {
                "saltaria": None, "entidades_ausentes": 0,
                "nombres": [],
                "periodo": etiquetas_cerradas[-1] if etiquetas_cerradas else None,
                "declaracion": (
                    "Con los datos de hoy no se puede decir: esa entidad "
                    "no consta con actividad en los periodos mirados; "
                    "no es un «no pasa»."),
            }
        serie = {clave: serie_entidades[clave]}
    else:
        serie = serie_entidades
    ausentes = entidades_ausentes(
        serie, periodos, condicion.get("umbral_importancia"), activas)
    saltaria = bool(ausentes)
    nombres = (
        [] if personal else [str(a["entidad"]) for a in ausentes])
    detalle = ""
    if ausentes and not personal:
        detalle = " (" + ", ".join(nombres) + ")"
    elif ausentes:
        detalle = f" {VALOR_PERSONAL_OCULTO}"
    # Frase acabada y honesta: «importante» solo si la persona
    # declaró umbral de importancia; la entidad concreta sin ese
    # umbral no se llama importante.
    tramo = _texto_ventanas_cerradas(periodos, granularidad)
    if condicion.get("entidad_valor") is not None:
        cuenta = (
            f"la entidad vigilada lleva {tramo} sin actividad"
            if ausentes else
            f"la entidad vigilada no lleva {tramo} sin actividad")
    elif condicion.get("umbral_importancia") is not None:
        cuenta = (
            f"1 entidad importante lleva {tramo} sin actividad"
            if len(ausentes) == 1 else
            f"{len(ausentes)} entidades importantes llevan {tramo} "
            "sin actividad")
    else:
        cuenta = (
            f"1 entidad lleva {tramo} sin actividad"
            if len(ausentes) == 1 else
            f"{len(ausentes)} entidades llevan {tramo} sin actividad")
    return {
        "saltaria": saltaria,
        "entidades_ausentes": len(ausentes),
        "nombres": nombres,
        "periodo": etiquetas_cerradas[-1] if etiquetas_cerradas else None,
        "declaracion": (
            f"Con los datos de hoy: "
            f"{'saltaría' if saltaria else 'no saltaría'} "
            f"({cuenta}{detalle})."),
    }


def propuesta_importancia_desde_serie(
    serie_entidades: dict[str, list[float | None]],
    periodos_ausencia: int,
    formato: str,
) -> dict[str, Any]:
    """Propuesta de importancia: el cuarto con más actividad.

    Umbral propuesto = percentil 75 de las cifras entidad-ventana
    cerradas; retrospectiva = cuántas entidades habrían saltado en
    algún punto del tramo mirado con esa importancia y esa ausencia.
    Sin 8 cifras entidad-ventana no se propone nada.
    """
    valores = [v for serie in serie_entidades.values() for v in serie
               if v is not None]
    if len(valores) < MIN_VENTANAS_PROPUESTA:
        return {
            "hay_propuesta": False,
            "cifras_entidad_ventana": len(valores),
            "minimo": MIN_VENTANAS_PROPUESTA,
            "motivo": (
                "No hay histórico suficiente para proponer qué cuenta "
                f"como importante: hacen falta al menos "
                f"{MIN_VENTANAS_PROPUESTA} cifras de entidad por "
                f"periodo ya cerrado y hay {len(valores)}. Pon tú la "
                "cifra de importancia."),
        }
    ordenados = sorted(valores)
    normal_desde = _percentil_ordenado(ordenados, 25)
    normal_hasta = _percentil_ordenado(ordenados, 75)
    umbral = round(normal_hasta, 1 if formato == "porcentaje" else 2)
    if umbral <= 0:
        return {
            "hay_propuesta": False,
            "cifras_entidad_ventana": len(valores),
            "minimo": MIN_VENTANAS_PROPUESTA,
            "motivo": (
                "El histórico no da una importancia usable mayor que "
                "cero: pon tú la cifra de importancia."),
        }
    # Retrospectiva: en cada ventana cerrada, entidades que en ese
    # punto completaban la ausencia tras importancia; cada entidad
    # cuenta una vez aunque siga ausente después.
    habrian: set[str] = set()
    total_ventanas = max((len(s) for s in serie_entidades.values()), default=0)
    for corte in range(periodos_ausencia + 1, total_ventanas + 1):
        parcial = {e: s[:corte] for e, s in serie_entidades.items()}
        for ausente in entidades_ausentes(parcial, periodos_ausencia, umbral):
            habrian.add(str(ausente["entidad"]))
    return {
        "hay_propuesta": True,
        "umbral_importancia_propuesto": umbral,
        "rango_normal": {"desde": normal_desde, "hasta": normal_hasta},
        "cifras_entidad_ventana": len(valores),
        "entidades_habrian_saltado": len(habrian),
        "explicacion": (
            f"Lo normal por entidad y periodo es "
            f"{formatear_cifra(normal_desde, formato)}–"
            f"{formatear_cifra(normal_hasta, formato)}; contar como "
            f"importante desde {formatear_cifra(umbral, formato)} (el "
            f"cuarto con más actividad) habría avisado de "
            f"{len(habrian)} "
            f"{'entidad' if len(habrian) == 1 else 'entidades'} "
            "en el tramo mirado."),
    }


# -- Evaluación sin ruido -----------------------------
# Un episodio por problema: se abre al cumplirse la condición con su
# persistencia, se actualiza mientras sigue y se resuelve solo al
# salir de la zona por el margen de histéresis declarado (2 % del
# umbral), para que oscilar por céntimos no abra y cierre en cadena.
HISTERESIS = 0.02
# Empeoramiento declarado para reavisar tras visto/posponer:
# la cifra se aleja del umbral un 10 % o más de este.
EMPEORAMIENTO = 0.10
# Cobertura mínima del periodo en curso para declarar variación
# frente al tramo equivalente: con menos
# de medio periodo no se declara caída ni subida.
COBERTURA_MINIMA_VARIACION = 0.5


def limite_resolucion(comparador: str, umbral: float) -> float:
    """Cifra a la que hay que volver para resolver.

    «Baja de 30 €» se resuelve al volver a 30,60 € o más; «sube de
    100» al bajar a 98 o menos. El margen se declara en el episodio.
    """
    if comparador.startswith("menor"):
        return umbral * (1 + HISTERESIS)
    return umbral * (1 - HISTERESIS)


def resuelve_umbral(valor: float, comparador: str, umbral: float) -> bool:
    """True si la cifra salió de la zona por el margen declarado."""
    limite = limite_resolucion(comparador, umbral)
    if comparador.startswith("menor"):
        return valor >= limite
    return valor <= limite


def empeorado_umbral(valor: float, comparador: str, umbral: float) -> bool:
    """True si la cifra se alejó del umbral un 10% o más."""
    if umbral == 0:
        return False
    if comparador.startswith("menor"):
        return valor <= umbral * (1 - EMPEORAMIENTO)
    return valor >= umbral * (1 + EMPEORAMIENTO)


def _racha_final(cumplen: list[bool]) -> int:
    racha = 0
    for cumple in reversed(cumplen):
        if not cumple:
            break
        racha += 1
    return racha


def evaluar_umbral_serie(
    regla: dict[str, Any],
    ventanas: list[dict[str, Any]],
    cifra_total: float | None,
) -> dict[str, Any]:
    """Veredicto de umbral sobre la serie del panel.

    Devuelve ``pasa`` (condición cumplida con su persistencia),
    ``no_pasa`` o ``no_evaluable`` con motivo, la cifra y el periodo
    mirados, el «desde cuándo» de la racha según los datos y si la
    cifra ya salió por la histéresis (``resuelve``). No crea ni
    resuelve episodios: eso lo hace el servicio con este veredicto.
    """
    condicion = regla["condicion"]
    granularidad = regla["ventana"]["granularidad"]
    formato = formato_cifra(regla)
    comparador = condicion["comparador"]
    umbral = float(condicion["umbral"])
    persistencia = int(condicion.get("persistencia") or 1)
    limite = limite_resolucion(comparador, umbral)
    base = {
        "umbral": umbral,
        "limite_resolucion": limite,
        "histeresis_texto": (
            f"Se resuelve al volver a "
            f"{formatear_cifra(limite, formato)}"
            f"{' o más' if comparador.startswith('menor') else ' o menos'} "
            "(margen del 2 % sobre la cifra pedida, para no abrir "
            "y cerrar por céntimos)."),
    }
    if granularidad == "total":
        if cifra_total is None:
            return {**base, "resultado": "no_evaluable", "cifra": None,
                    "periodo": "cifra total", "periodo_clave": "total",
                    "desde": None, "desde_clave": None, "racha": 0,
                    "resuelve": False, "empeorado": False,
                    "motivo": ("la cifra total no tiene valores con ese "
                               "recorte; no es un cero")}
        pasa = cumple_umbral(cifra_total, comparador, umbral)
        return {**base,
                "resultado": "pasa" if pasa else "no_pasa",
                "cifra": cifra_total, "periodo": "cifra total",
                "periodo_clave": "total",
                "desde": "la cifra total" if pasa else None,
                "desde_clave": "total" if pasa else None,
                "racha": 1 if pasa else 0,
                "resuelve": resuelve_umbral(cifra_total, comparador, umbral),
                "empeorado": empeorado_umbral(cifra_total, comparador, umbral),
                "motivo": ""}
    if not ventanas:
        return {**base, "resultado": "no_evaluable", "cifra": None,
                "periodo": None, "periodo_clave": None, "desde": None,
                "desde_clave": None, "racha": 0, "resuelve": False,
                "empeorado": False,
                "motivo": "sin filas con ese recorte en ningún periodo"}
    ultima = ventanas[-1]
    if ultima.get("valor") is None:
        return {**base, "resultado": "no_evaluable", "cifra": None,
                "periodo": ultima["etiqueta"],
                "periodo_clave": ultima["clave"], "desde": None,
                "desde_clave": None, "racha": 0, "resuelve": False,
                "empeorado": False,
                "motivo": (f"{ultima['etiqueta']} no tiene cifra con ese "
                           "recorte; un hueco no es un cero ni resuelve "
                           "un aviso abierto")}
    cumplen = [
        v.get("valor") is not None
        and cumple_umbral(v["valor"], comparador, umbral)
        for v in ventanas
    ]
    racha = _racha_final(cumplen)
    pasa = racha >= persistencia
    desde = ventanas[-racha] if racha else None
    valor = float(ultima["valor"])
    return {**base,
            "resultado": "pasa" if pasa else "no_pasa",
            "cifra": valor, "periodo": ultima["etiqueta"],
            "periodo_clave": ultima["clave"],
            "ventana_en_curso": not bool(ultima.get("cerrada")),
            "desde": desde["etiqueta"] if desde else None,
            "desde_clave": desde["clave"] if desde else None,
            "racha": racha, "persistencia": persistencia,
            "resuelve": resuelve_umbral(valor, comparador, umbral),
            "empeorado": empeorado_umbral(valor, comparador, umbral),
            "motivo": ""}


def _variacion_par(
    condicion: dict[str, Any], par: dict[str, Any],
) -> dict[str, Any]:
    """Magnitud y dirección de un par actual/anterior equivalente."""
    actual, anterior = par.get("valor"), par.get("valor_anterior")
    if actual is None or anterior is None:
        return {"cumple": None, "magnitud": None, "variacion": None,
                "motivo": par.get("motivo") or "sin cifra comparable"}
    if condicion["unidad"] == "porcentaje":
        if anterior == 0:
            return {"cumple": None, "magnitud": None, "variacion": None,
                    "motivo": (f"el periodo anterior "
                               f"({par['etiqueta_anterior']}) valía cero y "
                               "no hay variación en porcentaje que calcular")}
        variacion = 100 * (actual - anterior) / anterior
    else:
        variacion = actual - anterior
    direccion = "baja" if variacion < 0 else "sube" if variacion > 0 else "igual"
    pedida = "baja" if condicion["comparador"].startswith("menor") else "sube"
    magnitud = abs(variacion)
    if direccion != pedida:
        cumple = False
    elif condicion["comparador"] in ("menor", "mayor"):
        cumple = magnitud > condicion["umbral"]
    else:
        cumple = magnitud >= condicion["umbral"]
    return {"cumple": cumple, "magnitud": magnitud,
            "variacion": variacion, "direccion": direccion, "motivo": ""}


def evaluar_variacion_serie(
    regla: dict[str, Any], pares: list[dict[str, Any]],
) -> dict[str, Any]:
    """Veredicto de variación frente al anterior equivalente.

    ``pares`` viene del productor del panel con el tramo equivalente
    ya recortado y su cobertura. Con persistencia mayor que 1 solo
    cuentan variaciones de ventanas cerradas seguidas; con 1, la
    ventana en curso cuenta solo con cobertura de medio periodo o
    más, declarada. Resuelve al salir por la histéresis del 2%.
    """
    condicion = regla["condicion"]
    formato = formato_cifra(regla)
    umbral = float(condicion["umbral"])
    persistencia = int(condicion.get("persistencia") or 1)
    unidad_texto = "%" if condicion["unidad"] == "porcentaje" else formato
    limite_magnitud = umbral * (1 - HISTERESIS)
    base = {
        "umbral": umbral, "unidad": condicion["unidad"],
        "limite_resolucion": limite_magnitud,
        "histeresis_texto": (
            "Se resuelve cuando la variación deja de pasar de "
            f"{formatear_cifra(limite_magnitud, unidad_texto)} "
            "(margen del 2 % sobre lo pedido, para no abrir y cerrar "
            "por céntimos)."),
    }
    if not pares:
        return {**base, "resultado": "no_evaluable", "cifra": None,
                "cifra_anterior": None, "periodo": None,
                "periodo_clave": None, "desde": None, "desde_clave": None,
                "racha": 0, "resuelve": False, "empeorado": False,
                "cobertura": None,
                "motivo": ("aún no hay dos periodos con cifra para "
                           "comparar con el periodo anterior")}
    if persistencia > 1:
        mirados = [p for p in pares if p.get("cerrada")]
        if len(mirados) < persistencia:
            ultimo = pares[-1]
            return {**base, "resultado": "no_pasa",
                    "cifra": ultimo.get("valor"),
                    "cifra_anterior": ultimo.get("valor_anterior"),
                    "periodo": ultimo["etiqueta"],
                    "periodo_clave": ultimo["clave"], "desde": None,
                    "desde_clave": None, "racha": 0, "resuelve": False,
                    "empeorado": False,
                    "cobertura": ultimo.get("cobertura"),
                    "motivo": (
                        "aún no hay "
                        + _texto_ventanas_cerradas(
                            persistencia,
                            regla["ventana"]["granularidad"])
                        + " con variación que contar para la racha "
                        "pedida; el periodo en curso no la completa")}
        mirados = mirados[-persistencia:]
    else:
        mirados = pares[-1:]
    ultimo = mirados[-1]
    cobertura = ultimo.get("cobertura")
    if not ultimo.get("cerrada") and cobertura is not None \
            and cobertura < COBERTURA_MINIMA_VARIACION:
        return {**base, "resultado": "no_evaluable",
                "cifra": ultimo.get("valor"),
                "cifra_anterior": ultimo.get("valor_anterior"),
                "periodo": ultimo["etiqueta"],
                "periodo_clave": ultimo["clave"],
                "periodo_anterior": ultimo.get("etiqueta_anterior"),
                "desde": None, "desde_clave": None, "racha": 0,
                "resuelve": False, "empeorado": False,
                "cobertura": cobertura,
                "motivo": (f"el periodo en curso ({ultimo['etiqueta']}) "
                           f"lleva una cobertura de "
                           f"{formatear_cifra(cobertura * 100, 'porcentaje')} "
                           "del periodo: con menos de medio periodo no "
                           "se declara variación frente al tramo "
                           "equivalente")}
    resultados = [_variacion_par(condicion, par) for par in mirados]
    if any(r["cumple"] is None for r in resultados):
        motivo = next(r["motivo"] for r in resultados if r["cumple"] is None)
        return {**base, "resultado": "no_evaluable",
                "cifra": ultimo.get("valor"),
                "cifra_anterior": ultimo.get("valor_anterior"),
                "periodo": ultimo["etiqueta"],
                "periodo_clave": ultimo["clave"],
                "periodo_anterior": ultimo.get("etiqueta_anterior"),
                "desde": None, "desde_clave": None, "racha": 0,
                "resuelve": False, "empeorado": False,
                "cobertura": cobertura, "motivo": motivo}
    # Racha real hacia atrás sobre pares cerrados contiguos cuando
    # la persistencia es 1 y el último es cerrado, para el «desde».
    pasa = all(r["cumple"] for r in resultados)
    racha = 0
    desde = None
    if pasa:
        if persistencia > 1 or ultimo.get("cerrada"):
            for par in reversed([p for p in pares if p.get("cerrada")]):
                if _variacion_par(condicion, par)["cumple"]:
                    racha += 1
                    desde = par
                else:
                    break
        else:
            racha, desde = 1, ultimo
    ultimo_r = resultados[-1]
    pedida = "baja" if condicion["comparador"].startswith("menor") else "sube"
    en_direccion = ultimo_r["direccion"] == pedida
    magnitud = ultimo_r["magnitud"] or 0.0
    resuelve = not en_direccion or magnitud <= limite_magnitud
    empeorado = en_direccion and magnitud >= umbral * (1 + EMPEORAMIENTO)
    return {**base,
            "resultado": "pasa" if pasa else "no_pasa",
            "cifra": ultimo.get("valor"),
            "cifra_anterior": ultimo.get("valor_anterior"),
            "periodo": ultimo["etiqueta"],
            "periodo_clave": ultimo["clave"],
            "periodo_anterior": ultimo.get("etiqueta_anterior"),
            "ventana_en_curso": not bool(ultimo.get("cerrada")),
            "cobertura": cobertura,
            "equivalente": bool(ultimo.get("equivalente")),
            "variacion": ultimo_r["variacion"],
            "magnitud": magnitud,
            "desde": desde["etiqueta"] if desde else None,
            "desde_clave": desde["clave"] if desde else None,
            "racha": racha, "persistencia": persistencia,
            "resuelve": resuelve, "empeorado": empeorado, "motivo": ""}
