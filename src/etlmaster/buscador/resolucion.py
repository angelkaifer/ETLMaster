"""Resolución de intención: tarjetas por probabilidad.

La frase se lee por partes, los conceptos puntúan contra el perfil de
cada destino y salen las tarjetas compatibles ordenadas por
probabilidad: la más probable destacada y las demás posibles visibles,
salvo que solo haya una probable, que va sola. Lo negado nunca se
propone y sin destino compatible no se inventa ninguno.
"""

import math

from .conceptos import _conceptos_de_intencion
from .lectura_por_partes import _compatible_medida, _leer_frase_por_partes
from .lexico_intencion import _casa_raiz, _tokens_intencion
from .perfiles import _PERFILES_INTENCION
from .veto_negaciones import _cabezas_negadas, _nombra_lo_negado

__all__ = ["resolver_intencion"]


_UMBRAL_INTENCION = 3.0

# Rasgo propio obligatorio de las piezas ladronas: sin uno de
# estos conceptos su puntuacion se topa bajo el umbral, porque
# la senal generica de paso (cada cliente, se agrupan, juntos,
# se desvia, repitiera) no es la tarea que se cuenta. Agrupar
# exige su medida clasica o de calculo por grupo; resumir
# columnas, descubrir temas, repetir por grupo y la ultima
# ficha de cada grupo son otras piezas con su rasgo propio.
_RASGO_PROPIO: dict[tuple[str, str], frozenset[str]] = {
    ("trabajo", "agrupar_resumir"): frozenset({
        "agrupacion_clasica", "juntar_en_celda",
        "extremo_grupo", "agrupar",
        "primero_ultimo_grupo"}),
    ("r", "agrupar_resumir"): frozenset({
        "calculo_grupo", "parte_cien",
        "valor_central_grupo", "peso_total"}),
    ("r", "palabras_repetidas"): frozenset({
        "palabras", "palabras_texto"}),
    ("r", "texto_huecos"): frozenset({
        "texto", "cifras", "texto_con_cifras"}),
    ("r", "correlacion"): frozenset({
        "relacion", "sube_baja", "mas_mas",
        "cambio_cantidad", "covaria_mismo_sentido"}),
    ("r", "regresion"): frozenset({"explicar"}),
    ("r", "comparar_grupos"): frozenset({
        "comparar", "diferencia", "mejor_que", "duda",
        "dos_grupos_distinto"}),
    ("r", "descriptivos"): frozenset({
        "atipico", "dispersion", "dispersion_llano",
        "resumir_columna", "valor_central",
        "no_encaja_resto", "fuera_normal"}),
}


def _solape_titulo(tokens: list[str], titulo: str) -> float:
    """Puntuación contra el catálogo: raíces del título de la pieza
    que salen en la consulta, con tope para que no robe a los
    conceptos de tarea."""
    palabras_titulo = [
        t for t in _tokens_intencion(titulo) if len(t) >= 4
    ]
    aciertos = sum(
        1 for palabra in palabras_titulo
        if any(_casa_raiz(token, palabra[:6]) or
               _casa_raiz(palabra, token[:6])
               for token in tokens if len(token) >= 4)
    )
    return min(1.2, 0.4 * aciertos)


# Leer la frase por partes
# —qué quiere hacer, sobre qué, con qué condición y qué
# niega— y proponer solo piezas compatibles con todos los
# huecos. La negación veta y la medida decide el banco.
# Se enseñan N tarjetas ordenadas por probabilidad, la más
# probable destacada y las demás visibles, salvo que solo
# haya una probable. Sin decenas: el tope es ocho, y toda
# compatible con probabilidad posible entra antes que el
# tope; lo que queda fuera es lo incompatible o lo vetado,
# no una posible escondida.
_MAX_TARJETAS_INTENCION = 8
# Única probable: la primera concentra la probabilidad y la
# segunda no llega a posible; entonces una sola tarjeta.
_PROB_UNICA_PROBABLE = 0.78
_PROB_SEGUNDA_POSIBLE = 0.12
# Posible: probabilidad mínima para enseñarse cuando hay
# más de una probable.
_PROB_MINIMA_POSIBLE = 0.04

_OFICIO_BANCO = {
    "trabajo": "Preparar los datos",
    "r": "Calcular e informar",
}

_DESCRIPCIONES_PIEZA: dict[tuple[str, str], str] | None = None


def _descripcion_pieza(banco: str, pieza_id: str) -> str:
    """Qué hace la pieza, en llano, de su catálogo de hoy."""
    global _DESCRIPCIONES_PIEZA
    if _DESCRIPCIONES_PIEZA is None:
        from etlmaster.banco_r.catalogo_base import CATALOGO_PIEZAS
        from etlmaster.trabajo.nodos_catalogo import catalogo_menu

        descripciones = {
            ("r", pieza["id"]): pieza["descripcion"]
            for pieza in CATALOGO_PIEZAS
        }
        for grupo in catalogo_menu():
            for accion in grupo["acciones"]:
                descripciones[("trabajo", accion["id"])] = \
                    accion["descripcion"]
        _DESCRIPCIONES_PIEZA = descripciones
    return _DESCRIPCIONES_PIEZA.get((banco, pieza_id), "")


def _que_pasara(destino: dict, tokens: list[str]) -> str:
    """Qué pasará si eliges esta pieza: titular y dos
    líneas como mucho, frase completa y sin nombrar
    la tarea negada. Nunca un fragmento recortado a
    media frase."""
    descripcion = _descripcion_pieza(
        destino["banco"], destino["pieza_id"])
    texto = ""
    for frase in descripcion.split(". "):
        frase = frase.strip()
        if not frase:
            continue
        if not frase.endswith("."):
            frase += "."
        clausulas = [c.strip() for c in frase.split(",")]
        # Adaptacion general: se poda la clausula o
        # el miembro de la enumeracion que nombra
        # lo negado («los informes, graficos y
        # tablas» negando hacer graficos queda
        # «los informes y tablas») y la frase sigue
        # completa sin nombrarlo.
        limpias = []
        podada = False
        for clausula in clausulas:
            if not _nombra_lo_negado(clausula, tokens):
                limpias.append(clausula)
                continue
            podada = True
            partes = [clausula]
            for conjuncion in (" y ", " e ", " o "):
                partes = [
                    trozo.strip()
                    for parte in partes
                    for trozo in parte.split(conjuncion)]
            quedan = [p for p in partes
                      if p and not _nombra_lo_negado(
                          p, tokens)]
            if quedan and (limpias
                           or quedan[0] == partes[0]):
                limpias.append(" y ".join(quedan))
        if podada and len(limpias) >= 2:
            candidata = (", ".join(limpias[:-1])
                         + " y " + limpias[-1])
        else:
            candidata = ", ".join(limpias)
        if candidata and not candidata.endswith("."):
            candidata += "."
        # Si recortar la clausula que nombra lo negado
        # deja un resto que no es frase completa, esa
        # frase no vale: la siguiente, o el generico.
        if (not candidata
                or candidata[0].islower()
                or _nombra_lo_negado(candidata, tokens)):
            continue
        texto = candidata
        break
    if not texto:
        texto = (
            "Deja la tabla preparada con esta pieza."
            if destino["banco"] == "trabajo" else
            "Calcula el resultado con esta pieza.")
    if len(texto) > 170:
        corte = texto.rfind(",", 0, 170)
        texto = texto[:corte if corte > 80 else 170].rstrip()
        texto = texto.rstrip(",;:") + "…"
    return texto


def _destino_mostrado(destino: dict, tokens: list[str],
                      duda: bool, probabilidad: float = 1.0,
                      destacada: bool = True,
                      lectura: dict | None = None) -> dict:
    mostrado = dict(destino)
    mostrado["oficio"] = _OFICIO_BANCO[mostrado["banco"]]
    # La familia mostrada es la real y nunca queda
    # vacia: solo se tapa con el oficio si nombra
    # la tarea negada («Prever» negando prever).
    # El objeto de lo negado no tapa la familia:
    # «sin recortar el texto» ensena «Texto y
    # fechas» y «sin redactar texto» ensena
    # «Graficos y texto», porque lo negado es
    # recortar o redactar, no que haya texto.
    # El catalogo y los chips no cambian.
    cabezas = [cabeza for _, cabeza
               in _cabezas_negadas(tokens)]
    familia_tokens = _tokens_intencion(
        mostrado["familia"])
    if _nombra_lo_negado(mostrado["familia"], tokens) \
            or any(
                palabra.startswith(cabeza[:5])
                or cabeza.startswith(palabra[:5])
                for palabra in familia_tokens
                if len(palabra) >= 4
                for cabeza in cabezas
                if len(cabeza) >= 4):
        mostrado["familia"] = mostrado["oficio"]
    mostrado["que_pasara"] = _que_pasara(mostrado, tokens)
    mostrado["duda"] = duda
    mostrado["probabilidad"] = round(probabilidad, 3)
    mostrado["destacada"] = destacada
    mostrado["lectura"] = dict(lectura or {})
    return mostrado


def resolver_intencion(consulta: str) -> list[dict]:
    """Traduce una tarea contada en llano a su pieza y banco.

    Args:
        consulta: la tarea tal como la cuenta la persona, en llano.

    Returns:
        N tarjetas ordenadas por probabilidad (pieza, banco de
        hoy, banco final, familia, oficio en llano, qué pasará,
        probabilidad, destacada y la lectura por partes), o
        vacía si ninguna pieza compatible supera el umbral: el
        buscador no inventa un destino. La frase se lee por
        partes —qué, sobre qué, condición y negación con veto—,
        solo entran piezas compatibles con todos los huecos y
        la medida decide el banco. La más probable va primera
        y destacada; las demás posibles se enseñan también,
        salvo que solo haya una probable, que va sola. Lo
        negado nunca se propone: una propuesta cuyo título
        nombra lo negado no entra en ninguna tarjeta.
    """
    tokens = _tokens_intencion(consulta)
    if not tokens:
        return []
    conceptos = _conceptos_de_intencion(tokens)
    lectura, slot, descartados = _leer_frase_por_partes(
        tokens, conceptos)
    conceptos = (conceptos | slot) - descartados
    cabezas_negadas = [
        cabeza for _, cabeza
        in _cabezas_negadas(tokens)]
    compatibles: list[tuple[float, dict]] = []
    for destino, pesos, penalizaciones, prioridad in _PERFILES_INTENCION:
        # Lo negado nunca se propone, tampoco como
        # ganadora: un perfil cuyo titulo nombra la
        # tarea negada no entra en ninguna tarjeta.
        calculo_grupo_afirmado = (
            (destino["banco"], destino["pieza_id"])
            == ("r", "agrupar_resumir")
            and bool(conceptos & {
                "calculo_grupo", "parte_cien",
                "valor_central_grupo"}))
        # La tecnica nombrada manda sobre lo negado
        # de paso en su titulo solo si la tecnica
        # es la afirmada: si la cabeza negada es la
        # propia tecnica, o la probabilidad de la
        # logistica, lo negado no se propone.
        # El subtipo de grafico afirmado manda
        # sobre el grafico generico negado: no
        # quiero un grafico para ensenar, quiero
        # uno de diagnostico, es el grafico de
        # diagnostico, y al reves con barras para
        # presentar. Sin subtipo afirmado el
        # concepto no esta y no hay exencion.
        subtipo_grafico_afirmado = (
            (destino["pieza_id"]
             == "grafico_investigacion"
             and "grafico_diagnostico" in conceptos)
            or (destino["pieza_id"] == "grafico"
                and "grafico" in conceptos))
        # El hueco afirmado manda sobre el verbo negado de
        # paso en el título: agrupar por parecido afirmado
        # no es segmentar por tramos negado, y partir por
        # tramos afirmado no es agrupar por parecido negado.
        # Sin el hueco afirmado no hay exención.
        # El hueco afirmado puede venir de la ficha de
        # conceptos (clustering nombrado) y no solo del
        # hueco de la lectura por partes.
        parecido_afirmado = (
            destino["pieza_id"] == "clustering"
            and "parecido_entre" in conceptos)
        tramos_afirmados = (
            destino["pieza_id"] == "segmentar_por_valor"
            and "segmentar_valor" in conceptos)
        tecnica_nombrada = (
            calculo_grupo_afirmado
            or subtipo_grafico_afirmado
            or parecido_afirmado
            or tramos_afirmados or any(
            tecnica in tokens
            and tecnica in _tokens_intencion(
                destino["titulo"])
            and not any(
                cabeza.startswith(tecnica[:5])
                or (tecnica == "logistica"
                    and cabeza.startswith("probabil"))
                for cabeza in cabezas_negadas)
            for tecnica in (
                "ranking", "mcnemar", "arima",
                "logistica", "tost", "roc")))
        if not tecnica_nombrada and _nombra_lo_negado(
                destino["titulo"], tokens):
            continue
        puntos = sum(peso for concepto, peso in pesos.items()
                     if concepto in conceptos)
        puntos -= sum(peso for concepto, peso in penalizaciones.items()
                      if concepto in conceptos)
        puntos += _solape_titulo(tokens, destino["titulo"])
        # Rasgo propio obligatorio: sin el, la pieza ladrona no
        # se queda con una tarea que solo trae su senal generica
        # de paso.
        rasgo = _RASGO_PROPIO.get(
            (destino["banco"], destino["pieza_id"]))
        if rasgo is not None and not (rasgo & conceptos):
            puntos = min(puntos, _UMBRAL_INTENCION - 0.1)
        # Desempate por oficio: la prioridad solo mueve la aguja
        # cuando las puntuaciones quedan a menos de medio punto.
        ajustado = puntos + prioridad * 0.04
        if puntos < _UMBRAL_INTENCION:
            continue
        if not _compatible_medida(destino, conceptos, slot):
            continue
        compatibles.append((ajustado, destino))
    if not compatibles:
        return []
    # Una tarjeta por pieza y banco: si un perfil se repite,
    # manda su mejor lectura.
    mejor: dict[tuple[str, str], tuple[float, dict]] = {}
    for ajustado, destino in compatibles:
        clave = (destino["banco"], destino["pieza_id"])
        if clave not in mejor or ajustado > mejor[clave][0]:
            mejor[clave] = (ajustado, destino)
    ordenados = sorted(mejor.values(), key=lambda par: -par[0])
    # Probabilidad de cada compatible: reparto del encaje
    # con los huecos entre todas las compatibles.
    pesos_prob = [math.exp(ajustado / 3.0)
                  for ajustado, _ in ordenados]
    total_prob = sum(pesos_prob)
    probabilidades = [peso / total_prob for peso in pesos_prob]
    # Única probable: va sola. Si hay más posibles, se
    # enseñan todas las posibles hasta el tope, sin decenas
    # y sin ocultar ninguna posible.
    if len(ordenados) == 1 or (
            probabilidades[0] >= _PROB_UNICA_PROBABLE
            and probabilidades[1] < _PROB_SEGUNDA_POSIBLE):
        elegidos = list(zip(ordenados, probabilidades))[:1]
    else:
        elegidos = [
            par for par in zip(ordenados, probabilidades)
            if par[1] >= _PROB_MINIMA_POSIBLE
        ][:_MAX_TARJETAS_INTENCION]
        if not elegidos:
            elegidos = list(zip(ordenados, probabilidades))[:1]
    duda = len(elegidos) > 1
    return [
        _destino_mostrado(destino, tokens, duda,
                          probabilidad=probabilidad,
                          destacada=indice == 0,
                          lectura=lectura)
        for indice, ((_, destino), probabilidad)
        in enumerate(elegidos)
    ]
