"""Veto de lo negado: la tarea negada nunca se propone.

La negación veta la cabeza de su sintagma («sin redactar texto» niega
redactar, no que haya texto) y ningún destino cuyo título, familia o
descripción nombra lo negado entra en las tarjetas.
"""

from .lexico_intencion import _tokens_intencion

__all__ = [
    "_SINONIMOS_TAREA_NEGADA",
    "_cabezas_negadas",
    "_nombra_lo_negado",
    "_raices_negadas",
]


# Sinonimos de la tarea negada: solo los de verdad.
# Agrupar y segmentar no son sinonimos, ni el objeto
# de la tarea es la tarea.
_SINONIMOS_TAREA_NEGADA = (
    ("redact", "escrib"),
    ("quit", "elimin", "borr", "suprim", "descart",
     "retir"),
    ("rellen", "complet", "escrib"),
    ("preve", "pronostic", "predic", "predec"),
    ("grafic", "dibuj"),
)


def _cabezas_negadas(tokens: list[str]) -> list[tuple[int, str]]:
    """La tarea negada: la cabeza del sintagma tras el
    negador («sin redactar texto» niega redactar, no
    que haya texto; «sin rellenar los vacios» niega
    rellenar, no los vacios que se cuentan). La
    ventana de palabras tras el negador se comia lo
    afirmado («sin redactar texto, grafico…») y
    dejaba la familia vacia y el que-pasara a media
    frase."""
    cabezas = []
    vacias = {
        "solo", "sola", "solamente", "unicamente",
        "los", "las", "el", "la", "un", "una", "uno",
        "unas", "unos", "ningun", "ninguna",
        "ninguno", "nada",
        "de", "que", "me", "lo", "le", "les", "se",
        "a", "en", "por", "con", "para", "mi", "su",
        "quiero", "busco", "prefiero", "necesito",
        "quieres", "hacer", "ver",
    }
    for i, token in enumerate(tokens):
        if token not in ("no", "sin", "ni", "nada",
                         "nunca", "tampoco", "jamas"):
            continue
        if token == "no" and i + 1 < len(tokens) and \
                tokens[i + 1] in ("solo", "sola",
                                  "solamente",
                                  "unicamente"):
            continue
        if token == "nada" and not (
                i + 1 < len(tokens)
                and tokens[i + 1] == "de"):
            continue
        # Solo es tarea negada el verbo de tarea tras
        # el negador, o el nombre tras «no quiero» o
        # «nada de»: «los que no, con curva ROC» no
        # niega la curva, «que no tienen factura» no
        # niega una tarea y «sin acentos» pide quitar
        # los acentos, no niega la pieza.
        if token == "no" and i > 0 and \
                tokens[i - 1] in ("o", "si"):
            continue
        # El nombre tras «no quiero», «no busco» o
        # «nada de» es la tarea negada aunque no
        # sea verbo ni producto: «no quiero la
        # probabilidad si o no» niega la
        # probabilidad y «no quiero un mapa»
        # niega el mapa.
        nombre_tras_quiero = token == "nada"
        for j in range(i + 1, min(len(tokens), i + 6)):
            if tokens[j] in vacias:
                if tokens[j] in (
                        "quiero", "busco", "prefiero",
                        "necesito", "quieres"):
                    nombre_tras_quiero = True
                continue
            # Infinitivo con pronombre pegado («sin
            # quedarte solo con los primeros» niega
            # quedarse con los primeros): la raíz sin
            # el pronombre sigue siendo infinitivo.
            # «sin parte…» no: parte es nombre corto.
            reflexivo = len(tokens[j]) >= 6 and \
                tokens[j].endswith((
                    "arte", "erte", "irte", "arme",
                    "erme", "irme", "arnos", "ernos",
                    "irnos"))
            verbo_tarea = reflexivo or tokens[j].endswith((
                "ar", "er", "ir", "ando", "iendo",
                "arlas", "arlos", "arla", "arlo",
                "erlas", "erlos", "irlas", "irlos",
                "arse", "erse", "irse")) or tokens[j] in (
                "ordena", "filtra", "agrupa",
                "segmenta", "redacta", "escribe",
                "rellena", "quita", "elimina",
                "borra", "preve", "dibuja", "calcula",
                "compara", "recorta", "completa")
            # El producto negado tambien es cabeza:
            # «sin hacer ningun grafico», «sin
            # graficos» o «no quiero informes»
            # niegan el grafico o el informe, y el
            # que-pasara no debe nombrarlo como
            # incluido. Solo productos de pieza:
            # «sin acentos» pide quitarlos y «sin
            # hacer grupos» no niega un producto.
            producto_negado = tokens[j].startswith((
                "grafic", "inform", "mapa", "tabla",
                "resum"))
            if len(tokens[j]) >= 4 and (
                    verbo_tarea or nombre_tras_quiero
                    or producto_negado):
                cabezas.append((j, tokens[j]))
            break
    return cabezas


def _raices_negadas(tokens: list[str]) -> set[str]:
    """Raices de la tarea negada no afirmada en
    ninguna otra parte de la consulta, con sus
    sinonimos de tarea."""
    excluyen = (
        "quit", "elimin", "borr", "suprim", "descart",
        "retir", "rellen", "complet", "redact",
        "escrib", "preve", "pronostic", "predic",
        "predec", "grafic", "dibuj", "agrup", "filtr",
        "segment", "recort", "orden", "inform",
        "mapa", "tabla", "resum", "probabil",
        "logistic", "qued")
    raices = set()
    for posicion, cabeza in _cabezas_negadas(tokens):
        if not any(cabeza.startswith(raiz)
                   for raiz in excluyen):
            continue
        grupo = next(
            (g for g in _SINONIMOS_TAREA_NEGADA
             if any(cabeza.startswith(raiz)
                    for raiz in g)),
            (cabeza[:5] if len(cabeza) >= 5
             else cabeza,))
        # Quitar y sus sinonimos no son la misma
        # pieza: «fuera la columna sin borrar ni una
        # fila» afirma eliminar columnas y niega
        # borrar filas; solo el verbo exacto del
        # titulo excluye. Redactar/escribir y
        # rellenar/completar si comparten pieza.
        if grupo[0] == "quit":
            grupo = (cabeza[:5],)
        # El producto negado no niega el verbo de
        # la pieza afirmada: «no quiero un
        # grafico, un mapa» niega el grafico, no
        # dibujar el mapa. Solo la cabeza verbo
        # dibujar arrastra su sinonimo grafico.
        if cabeza.startswith("grafic"):
            grupo = ("grafic",)
        # El objeto de la tarea negada no la afirma:
        # «sin dibujar graficos» niega dibujar
        # aunque graficos comparta raiz, porque va
        # pegado a la cabeza negada y es nombre, no
        # verbo. Solo afirma la tarea un verbo de
        # esa tarea («en los huecos sin rellenar
        # escribe sin dato» afirma escribir) o una
        # mencion fuera de ese sintagma («sin
        # dibujar a mano, grafico de barras»).
        def es_verbo(token):
            return any(
                token.startswith(raiz)
                and token[len(raiz):] in (
                    "", "a", "e", "as", "es", "an",
                    "en", "ar", "er", "ir", "ando",
                    "iendo", "ado", "ada", "ados",
                    "adas")
                for raiz in grupo)

        afirmada = any(
            i != posicion
            and (es_verbo(token)
                 or not posicion < i <= posicion + 2)
            and any(token.startswith(raiz)
                    for raiz in grupo)
            for i, token in enumerate(tokens))
        # Quitar negado con un sinonimo afirmado es
        # quitar otra cosa: «descarta las incompletas
        # sin quitar las vacias» y «borra los
        # duplicados sin quitar las lineas en blanco»
        # afirman quitar, no lo niegan.
        if grupo[0] == "quit" or (
                len(grupo) == 1
                and grupo[0] in ("quita", "elimi",
                                 "borra", "supri",
                                 "desca", "retir")):
            afirmada = afirmada or any(
                i != posicion
                and not posicion < i <= posicion + 2
                and any(token.startswith(raiz)
                        for raiz in (
                            "quit", "elimin", "borr",
                            "suprim", "descart",
                            "retir"))
                for i, token in enumerate(tokens))
        if not afirmada:
            raices.update(grupo)
    return raices


def _nombra_lo_negado(texto: str, tokens: list[str]) -> bool:
    """El texto nombra la tarea negada (su cabeza o un
    sinonimo de tarea), no su objeto."""
    raices = _raices_negadas(tokens)
    if not raices:
        return False
    palabras_texto = _tokens_intencion(texto)
    for indice, palabra in enumerate(palabras_texto):
        if len(palabra) < 4:
            continue
        # «Filas sin pareja» nombra el resultado, no
        # niega la pieza: la palabra tras «sin» en el
        # propio titulo no cuenta como negada.
        if indice > 0 and palabras_texto[indice - 1] == "sin" \
                and not any(
                    palabra.startswith(raiz)
                    for grupo in _SINONIMOS_TAREA_NEGADA
                    for raiz in grupo):
            continue
        if any(palabra.startswith(raiz)
               for raiz in raices):
            return True
    return False
