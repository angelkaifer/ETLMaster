"""Formatos: tablas en HTML y ancho fijo."""


import re
from html.parser import HTMLParser

from .formatos_comun import (
    MAX_COLUMNAS,
    MAX_FILAS,
    EleccionNecesariaError,
    Valor,
    _decodificar_texto_heredado,
    _error_lectura,
    _tabla_desde_filas_crudas,
)
from .formatos_moneda import (
    _CODIGOS_MONEDA_LLEGADA,
    _SIMBOLOS_MONEDA_LLEGADA,
    _aviso_ocultas,
    _avisos_enlace_comentario_moneda,
    _clave_moneda,
    _lineas_solo_salto,
)


class _AnalizadorTablasHtml(HTMLParser):
    """Recoge las tablas de un HTML sin ejecutar nada (scripts fuera).

    Cada tabla lleva su contexto en una pila (fila, celda, pie, título),
    así una tabla dentro de una celda no rompe la fila que la contiene:
    su contenido llega como texto en esa celda (filas separadas por
    saltos de línea y celdas por « | ») y se cuenta para avisar. Los
    bloques (párrafos, divisiones, elementos de lista…) se separan con
    un salto de línea en vez de pegarse («uno» y «dos» no son
    «unodos»); un ``select`` llega con su opción elegida, un ``input``
    con su valor y una imagen con su texto alternativo, contados para
    avisar de que eran controles, no texto de la celda.
    """

    _BLOQUES = frozenset(
        {
            "p",
            "div",
            "li",
            "ul",
            "ol",
            "dl",
            "dt",
            "dd",
            "blockquote",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "section",
            "article",
            "header",
            "footer",
            "main",
            "aside",
            "nav",
            "figure",
            "figcaption",
            "fieldset",
            "form",
            "address",
            "pre",
            "details",
            "summary",
        }
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        # Tablas de primer nivel: {filas, pie, titulo}. Las anidadas en
        # una celda no entran aquí: su texto va a la celda que las lleva.
        self.tablas: list[dict] = []
        self._pila: list[dict] = []
        self._ignorando = 0
        self._select: dict | None = None
        self._enlaces: list[dict] = []

    def _contexto(self) -> dict | None:
        return self._pila[-1] if self._pila else None

    def _celda(self) -> list | None:
        contexto = self._contexto()
        return contexto["celda"] if contexto else None

    def _escribir(self, celda: list, texto: str) -> None:
        """Añade texto a una celda, con el salto de bloque pendiente."""
        if celda[4] and texto.strip():
            celda[0].append("\n")
            celda[4] = False
        elif celda[4] and not texto.strip():
            return  # sangría entre bloques: es formato, no dato
        celda[0].append(texto)

    def _separar_bloque(self) -> None:
        celda = self._celda()
        if celda is not None and any(parte.strip() for parte in celda[0]):
            celda[4] = True

    def _contar(self, contexto: dict, clave: str) -> None:
        """Cuenta solo lo que llega a la salida: el pie (tfoot) no se carga."""
        if not contexto.get("en_pie"):
            contexto["contadores"][clave] = contexto["contadores"].get(clave, 0) + 1

    def _cerrar_opcion(self) -> None:
        if self._select is not None and self._select["opcion"] is not None:
            self._select["opciones"].append(self._select["opcion"])
            self._select["opcion"] = None

    def _cerrar_celda_titulo(self, contexto: dict) -> None:
        """Añade el título (tooltip) de la celda como comentario visible."""
        celda = contexto.get("celda")
        if celda is not None and len(celda) > 5 and celda[5]:
            visible = "".join(celda[0]).strip()
            if celda[5] != visible:
                self._contar(contexto, "comentarios")
                self._escribir(celda, f" [Comentario: {celda[5]}]")
            celda[5] = ""

    def handle_comment(self, data: str) -> None:
        """Un comentario HTML en una celda llega escrito, no se pierde."""
        if self._ignorando:
            return
        contexto = self._contexto()
        celda = self._celda()
        texto = data.strip()
        if contexto is not None and celda is not None and texto:
            self._contar(contexto, "comentarios")
            self._escribir(celda, f" [Comentario: {texto}]")

    def cerrar(self) -> None:
        """Cierra tablas sin cerrar al final del archivo, sin perderlas."""
        while self._pila:
            self.handle_endtag("table")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style"):
            self._ignorando += 1
            return
        if self._ignorando:
            return
        atributos = dict(attrs)
        contexto = self._contexto()
        estilo_oculto = (atributos.get("style") or "").replace(" ", "").lower()
        oculto = (
            "hidden" in atributos
            or "display:none" in estilo_oculto
            or "visibility:hidden" in estilo_oculto
        )
        if tag == "table":
            celda_padre = self._celda()
            # Los contadores van a la tabla de primer nivel que la
            # contiene: avisar de controles de una tabla no cargada
            # sería decir que llegaron cuando no llegaron.
            contadores = (
                self._pila[-1]["contadores"]
                if celda_padre is not None
                else {
                    "anidadas": 0,
                    "controles": 0,
                    "imagenes_alt": 0,
                    "imagenes_sin_alt": 0,
                    "enlaces": 0,
                    "comentarios": 0,
                    "filas_ocultas": 0,
                    "celdas_ocultas": 0,
                    "columnas_ocultas": 0,
                    "filas_pie_ocultas": 0,
                    "tabla_oculta": 0,
                }
            )
            nuevo = {
                "filas": [],
                "grupos_fila": [],
                "grupo_actual": 0,
                "filas_pie": [],
                "titulo": "",
                "fila": None,
                "celda": None,
                "en_pie": 1
                if celda_padre is not None and len(celda_padre) > 6 and celda_padre[6]
                else 0,
                "en_titulo": False,
                "titulo_partes": [],
                "celda_padre": celda_padre,
                "contadores": contadores,
                "grupos_ocultos": [],
                "colgroup_oculto": 0,
            }
            if celda_padre is not None:
                if not self._pila[-1].get("en_pie"):
                    contadores["anidadas"] += 1
            else:
                if oculto:
                    contadores["tabla_oculta"] = 1
                self.tablas.append(nuevo)
            self._pila.append(nuevo)
        elif contexto is None:
            return
        elif tag == "caption":
            contexto["en_titulo"] = True
            contexto["titulo_partes"] = []
        elif tag == "colgroup":
            if oculto:
                contexto["colgroup_oculto"] += 1
        elif tag == "col":
            if oculto or contexto.get("colgroup_oculto"):
                try:
                    span = max(1, min(1000, int(atributos.get("span") or 1)))
                except ValueError:
                    span = 1
                contexto["contadores"]["columnas_ocultas"] = (
                    contexto["contadores"].get("columnas_ocultas", 0) + span
                )
        elif tag == "tfoot":
            contexto["en_pie"] += 1
            contexto["grupo_actual"] += 1
            contexto["grupos_ocultos"].append(oculto)
        elif tag in ("thead", "tbody"):
            # Cada grupo de filas es suyo: un rowspan="0" abarca
            # hasta el final de SU grupo, no de la tabla entera.
            contexto["grupo_actual"] += 1
            contexto["grupos_ocultos"].append(oculto)
        elif tag == "tr":
            # Fila oculta ella o por su grupo (thead/tbody/tfoot
            # hidden): llega igual, pero contada.
            if oculto or any(contexto.get("grupos_ocultos") or []):
                if contexto["en_pie"]:
                    contexto["contadores"]["filas_pie_ocultas"] = (
                        contexto["contadores"].get("filas_pie_ocultas", 0) + 1
                    )
                else:
                    self._contar(contexto, "filas_ocultas")
            if contexto["en_pie"]:
                # El pie (tfoot) es total/resumen, no una fila de datos:
                # cargarlo duplicaba el total al sumar sin señal. Se
                # guarda aparte para avisarlo y, si la tabla va dentro
                # de una celda, para que su texto llegue a esa celda.
                contexto["fila"] = []
                contexto["filas_pie"].append(contexto["fila"])
                contexto["celda"] = None
            else:
                contexto["fila"] = []
                contexto["filas"].append(contexto["fila"])
                contexto["grupos_fila"].append(contexto["grupo_actual"])
                contexto["celda"] = None
        elif tag in ("td", "th"):
            if oculto:
                self._contar(contexto, "celdas_ocultas")

            def _entero(clave: str) -> int:
                try:
                    return max(1, min(1000, int(atributos.get(clave) or 1)))
                except ValueError:
                    return 1

            def _rowspan() -> int:
                # rowspan="0" en HTML no es «ninguna fila»: abarca
                # hasta el final de su grupo (thead/tbody/tfoot).
                try:
                    valor = int(atributos.get("rowspan") or 1)
                except ValueError:
                    return 1
                return 0 if valor == 0 else max(1, min(1000, valor))

            if contexto["fila"] is None:
                # Celda sin fila explícita: el navegador la pondría en
                # una fila implícita; perderla sería perder el dato.
                contexto["fila"] = []
                destino = contexto["filas_pie"] if contexto["en_pie"] else contexto["filas"]
                destino.append(contexto["fila"])
                if not contexto["en_pie"]:
                    contexto["grupos_fila"].append(contexto["grupo_actual"])
            estilo = (atributos.get("style") or "").replace(" ", "").lower()
            conserva = "white-space:pre" in estilo
            contexto["celda"] = [
                [],
                _entero("colspan"),
                _rowspan(),
                conserva,
                False,
                (atributos.get("title") or "").strip(),
                bool(contexto["en_pie"]),
            ]
            contexto["fila"].append(contexto["celda"])
        elif tag == "a":
            celda = self._celda()
            if celda is not None:
                self._enlaces.append(
                    {
                        "celda": celda,
                        "desde": len(celda[0]),
                        "href": (atributos.get("href") or "").strip(),
                        "titulo": (atributos.get("title") or "").strip(),
                    }
                )
        elif tag == "br":
            celda = self._celda()
            if celda is not None:
                celda[4] = False
                celda[0].append("\n")
        elif tag == "hr":
            self._separar_bloque()
        elif tag == "select":
            if self._celda() is not None and self._select is None:
                self._contar(contexto, "controles")
                self._select = {
                    "opciones": [],
                    "opcion": None,
                    "multiple": "multiple" in atributos,
                }
        elif tag == "option":
            if self._select is not None:
                self._cerrar_opcion()
                self._select["opcion"] = {
                    "partes": [],
                    "elegida": "selected" in atributos,
                    "valor": atributos.get("value"),
                }
        elif tag == "input":
            celda = self._celda()
            if celda is not None:
                self._contar(contexto, "controles")
                tipo = (atributos.get("type") or "text").lower()
                if tipo in ("checkbox", "radio"):
                    if "checked" in atributos:
                        self._escribir(celda, atributos.get("value") or "sí")
                elif atributos.get("value"):
                    self._escribir(celda, atributos["value"])
        elif tag == "img":
            celda = self._celda()
            alternativo = (atributos.get("alt") or "").strip()
            if celda is not None and alternativo:
                self._contar(contexto, "imagenes_alt")
                self._escribir(celda, alternativo)
            elif celda is not None:
                self._contar(contexto, "imagenes_sin_alt")
        elif tag == "textarea":
            if self._celda() is not None:
                self._contar(contexto, "controles")
            self._separar_bloque()
        elif tag in self._BLOQUES:
            if tag == "pre":
                celda = self._celda()
                if celda is not None:
                    celda[3] = True
            self._separar_bloque()

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._ignorando = max(0, self._ignorando - 1)
            return
        if self._ignorando:
            return
        contexto = self._contexto()
        if tag == "table":
            if not self._pila:
                return
            cerrado = self._pila.pop()
            padre = cerrado["celda_padre"]
            if padre is not None:
                lineas = []
                if cerrado["titulo"]:
                    lineas.append(cerrado["titulo"])
                for fila in cerrado["filas"] + cerrado["filas_pie"]:
                    lineas.append(" | ".join("".join(celda[0]).strip() for celda in fila))
                texto = "\n".join(linea for linea in lineas if linea.strip())
                if texto:
                    if any(parte.strip() for parte in padre[0]):
                        padre[4] = True
                    self._escribir(padre, texto)
                    padre[4] = True
            return
        if contexto is None:
            return
        if tag == "caption":
            contexto["titulo"] = "".join(contexto["titulo_partes"]).strip()
            contexto["en_titulo"] = False
        elif tag == "colgroup":
            contexto["colgroup_oculto"] = max(0, contexto.get("colgroup_oculto", 0) - 1)
        elif tag == "tfoot":
            contexto["en_pie"] = max(0, contexto["en_pie"] - 1)
            if contexto.get("grupos_ocultos"):
                contexto["grupos_ocultos"].pop()
        elif tag in ("thead", "tbody"):
            if contexto.get("grupos_ocultos"):
                contexto["grupos_ocultos"].pop()
        elif tag == "tr":
            self._cerrar_celda_titulo(contexto)
            contexto["fila"] = None
            contexto["celda"] = None
        elif tag in ("td", "th"):
            self._cerrar_celda_titulo(contexto)
            contexto["celda"] = None
        elif tag == "a":
            if self._enlaces:
                enlace = self._enlaces.pop()
                celda = enlace["celda"]
                visible = "".join(celda[0][enlace["desde"] :]).strip()
                href = enlace["href"]
                if href:
                    self._contar(contexto, "enlaces")
                    if href != visible and href not in visible:
                        self._escribir(celda, f" ({href})" if visible else href)
                if enlace["titulo"] and enlace["titulo"] != visible:
                    self._contar(contexto, "comentarios")
                    self._escribir(celda, f" [Comentario: {enlace['titulo']}]")
        elif tag == "option":
            self._cerrar_opcion()
        elif tag == "select":
            if self._select is not None:
                self._cerrar_opcion()
                opciones = self._select["opciones"]
                elegidas = [opcion for opcion in opciones if opcion["elegida"]]
                if not elegidas and opciones and not self._select["multiple"]:
                    # Sin opción marcada, el navegador enseña la primera.
                    elegidas = opciones[:1]
                textos = [
                    "".join(opcion["partes"]).strip() or (opcion["valor"] or "")
                    for opcion in elegidas
                ]
                celda = self._celda()
                if celda is not None and any(textos):
                    self._escribir(celda, ", ".join(texto for texto in textos if texto))
                self._select = None
        elif tag == "textarea" or tag in self._BLOQUES:
            self._separar_bloque()

    def handle_data(self, data: str) -> None:
        if self._ignorando:
            return
        if self._select is not None:
            if self._select["opcion"] is not None:
                self._select["opcion"]["partes"].append(data)
            return
        contexto = self._contexto()
        if contexto is not None and contexto["en_titulo"]:
            contexto["titulo_partes"].append(data)
            return
        celda = self._celda()
        if celda is not None:
            self._escribir(celda, data)


def _leer_html(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee la tabla mayor de un HTML en bruto, sin ejecutar scripts.

    Si hay varias tablas se carga la mayor (más filas) y se avisa de las
    demás. Una tabla dentro de una celda llega como texto en esa celda,
    avisado, sin romper la fila. Una celda que abarca varias columnas o
    filas (colspan/rowspan) repite su valor en las celdas que cubre,
    avisado. El texto de cada celda se recorta por los extremos salvo
    que la celda pida conservar espacios (``white-space: pre-wrap``,
    como escribe ETLMaster al descargar), y el recorte se avisa también
    en celdas de varias líneas; el interior llega tal cual, con los
    bloques separados por saltos de línea.
    """
    texto, aviso_codificacion = _decodificar_texto_heredado(nombre, contenido, "HTML")
    analizador = _AnalizadorTablasHtml()
    try:
        analizador.feed(texto)
        analizador.close()
        analizador.cerrar()
    except Exception:
        raise _error_lectura(
            nombre, "no se ha podido leer como HTML. Revisa el archivo y vuelve a subirlo."
        ) from None
    tablas = [tabla for tabla in analizador.tablas if tabla["filas"]]
    if not tablas:
        raise _error_lectura(
            nombre,
            "no lleva ninguna tabla que cargar. Si es una página web, "
            "exporta los datos a CSV o Excel y sube ese archivo.",
        )
    avisos: list[str] = [aviso_codificacion] if aviso_codificacion else []
    elegida = max(
        tablas,
        key=lambda tabla: (len(tabla["filas"]), sum(len(f) for f in tabla["filas"])),
    )
    filas_elegida = elegida["filas"]
    if elegida["titulo"]:
        avisos.append(
            f"La tabla trae el título «{elegida['titulo']}» (caption), "
            "que no es una fila y no se ha cargado como dato."
        )
    if elegida["filas_pie"]:
        pie = len(elegida["filas_pie"])
        pie_ocultas = elegida["contadores"].get("filas_pie_ocultas", 0)
        detalle_oculta = ""
        if pie_ocultas:
            detalle_oculta = (
                f" ({pie_ocultas} de " + ("ella oculta" if pie == 1 else "ellas ocultas") + ")"
                if pie_ocultas == pie
                else f" ({pie_ocultas} oculta{'s' if pie_ocultas != 1 else ''})"
            )
        avisos.append(
            f"La tabla trae {pie} {'fila' if pie == 1 else 'filas'} de "
            f"pie (tfoot, normalmente el total){detalle_oculta} que "
            + ("no se ha cargado" if pie == 1 else "no se han cargado")
            + " como datos, para no duplicar el total al sumar."
        )
    if len(tablas) > 1:
        datos_mayor = max(0, len(filas_elegida) - 1)
        avisos.append(
            f"El HTML trae {len(tablas)} tablas y se ha cargado la mayor "
            f"({datos_mayor} {'fila' if datos_mayor == 1 else 'filas'} de datos). "
            "Las demás no se han cargado."
        )
    aviso_ocultas = _aviso_ocultas(
        elegida["contadores"].get("filas_ocultas", 0),
        columnas=elegida["contadores"].get("columnas_ocultas", 0),
        celdas=elegida["contadores"].get("celdas_ocultas", 0),
        hoja=bool(elegida["contadores"].get("tabla_oculta")),
    )
    if aviso_ocultas:
        avisos.append(aviso_ocultas)
    if elegida["contadores"]["anidadas"]:
        cantidad = elegida["contadores"]["anidadas"]
        avisos.append(
            f"Hay {cantidad} "
            f"{'tabla dentro de una celda' if cantidad == 1 else 'tablas dentro de celdas'}: "
            "su contenido ha llegado como texto en la celda que la "
            "contiene (filas separadas por saltos de línea y celdas "
            "por « | »), sin romper la fila."
            if cantidad == 1
            else f"Hay {cantidad} tablas dentro de celdas: su contenido "
            "ha llegado como texto en la celda que las contiene (filas "
            "separadas por saltos de línea y celdas por « | »), sin "
            "romper las filas."
        )
    if elegida["contadores"]["controles"]:
        cantidad = elegida["contadores"]["controles"]
        avisos.append(
            f"Hay {cantidad} "
            f"{'control de formulario' if cantidad == 1 else 'controles de formulario'} "
            "(lista desplegable, campo de texto o área de texto) en las "
            "celdas: ha llegado el valor elegido o escrito como texto "
            "de la celda."
            if cantidad == 1
            else f"Hay {cantidad} controles de formulario (listas "
            "desplegables, campos de texto o áreas de texto) en las "
            "celdas: han llegado los valores elegidos o escritos como "
            "texto de la celda."
        )
    if elegida["contadores"]["imagenes_alt"]:
        cantidad = elegida["contadores"]["imagenes_alt"]
        avisos.append(
            "Hay 1 imagen con texto alternativo en las celdas: ha llegado ese texto en la celda."
            if cantidad == 1
            else f"Hay {cantidad} imágenes con texto alternativo en "
            "las celdas: ha llegado ese texto en la celda."
        )
    if elegida["contadores"].get("imagenes_sin_alt"):
        cantidad = elegida["contadores"]["imagenes_sin_alt"]
        avisos.append(
            "Hay 1 imagen sin texto alternativo en las celdas: no ha "
            "llegado nada de ella. Si esa imagen era un dato, ponle texto "
            "alternativo en el HTML o sube los datos en CSV o Excel."
            if cantidad == 1
            else f"Hay {cantidad} imágenes sin texto alternativo en las "
            "celdas: no ha llegado nada de ellas. Si eran un dato, ponles "
            "texto alternativo en el HTML o sube los datos en CSV o Excel."
        )
    _avisos_enlace_comentario_moneda(
        avisos,
        elegida["contadores"].get("enlaces", 0),
        elegida["contadores"].get("comentarios", 0),
        {},
    )
    # Rejilla con colspan/rowspan: el valor se repite en lo que cubre.
    rejilla: list[list[Valor]] = []
    grupos_fila = elegida.get("grupos_fila") or [0] * len(filas_elegida)
    pendientes: dict[tuple[int, int], Valor] = {}
    abarca = False
    recortadas = 0
    for indice_fila, fila in enumerate(filas_elegida):
        if indice_fila > MAX_FILAS:
            raise _error_lectura(
                nombre, "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada."
            )
        salida: list[Valor] = []
        columna = 0
        for partes, colspan, rowspan, *resto in fila:
            conserva = bool(resto and resto[0])
            while (indice_fila, columna) in pendientes:
                salida.append(pendientes.pop((indice_fila, columna)))
                columna += 1
            if rowspan == 0:
                # Hasta el final de su grupo de filas.
                grupo = grupos_fila[indice_fila] if indice_fila < len(grupos_fila) else 0
                rowspan = 1
                while (
                    indice_fila + rowspan < len(filas_elegida)
                    and indice_fila + rowspan < len(grupos_fila)
                    and grupos_fila[indice_fila + rowspan] == grupo
                ):
                    rowspan += 1
            crudo = "".join(partes)
            valor = crudo if conserva else crudo.strip()
            if not conserva and crudo != valor:
                recortadas += 1
            if colspan > 1 or rowspan > 1:
                abarca = True
            for desplazamiento in range(colspan):
                salida.append(valor)
                for abajo in range(1, rowspan):
                    pendientes[(indice_fila + abajo, columna + desplazamiento)] = valor
            columna += colspan
            if columna > MAX_COLUMNAS:
                raise _error_lectura(
                    nombre,
                    "la tabla pasa de 1000 columnas, el máximo. No se ha cargado nada.",
                )
        while (indice_fila, columna) in pendientes:
            salida.append(pendientes.pop((indice_fila, columna)))
            columna += 1
        rejilla.append(salida)
    if abarca:
        avisos.append(
            "Hay celdas que abarcan varias columnas o filas: su valor se "
            "ha repetido en las celdas que cubren."
        )
    monedas_html: dict[str, int] = {}
    for fila_rejilla in rejilla:
        for valor_rejilla in fila_rejilla:
            if not isinstance(valor_rejilla, str):
                continue
            texto_moneda = valor_rejilla.strip().strip("()").strip()
            etiqueta = None
            if texto_moneda[:1] in _SIMBOLOS_MONEDA_LLEGADA:
                etiqueta = texto_moneda[:1]
            elif texto_moneda[-1:] in _SIMBOLOS_MONEDA_LLEGADA:
                etiqueta = texto_moneda[-1:]
            else:
                codigos = "|".join(sorted(_CODIGOS_MONEDA_LLEGADA))
                coincidencia = re.match(
                    rf"(?:{codigos})(?=[ \t])", texto_moneda, re.IGNORECASE
                ) or re.search(rf"[ \t]({codigos})$", texto_moneda, re.IGNORECASE)
                if coincidencia:
                    etiqueta = coincidencia.group(0).strip().upper()
            if etiqueta and any(c.isdigit() for c in texto_moneda):
                clave = _clave_moneda(etiqueta)
                monedas_html[clave] = monedas_html.get(clave, 0) + 1
    if monedas_html:
        _avisos_enlace_comentario_moneda(avisos, 0, 0, monedas_html)
    if recortadas:
        avisos.append(
            f"Hay {recortadas} {'celda' if recortadas == 1 else 'celdas'} "
            "con espacios o saltos de línea al principio o al final que "
            "se han recortado al leer el HTML. Si esos espacios eran "
            "parte del dato, sube el archivo en CSV o Excel, donde "
            "llegan tal cual."
        )
    columnas, filas, avisos_tabla = _tabla_desde_filas_crudas(nombre, rejilla, "la tabla HTML")
    return columnas, filas, avisos + avisos_tabla


def _eleccion_ancho_fijo(nombre: str, texto: str) -> EleccionNecesariaError:
    """Pide definir las columnas de ancho fijo enseñando las primeras líneas."""
    return EleccionNecesariaError(
        f"No se ha podido leer el archivo «{nombre}»: no se ve un separador "
        "claro entre columnas, así que parece de ancho fijo. Define qué "
        "columnas hay (nombre y posiciones desde/hasta) y vuelve a "
        "intentarlo. No se ha cargado nada.",
        {
            "tipo": "ancho_fijo",
            "titulo": "Define las columnas del archivo de ancho fijo",
            "opciones": [],
            "lineas": _lineas_solo_salto(texto)[:10],
        },
    )


def _leer_ancho_fijo(
    nombre: str, contenido: bytes, opciones: dict | None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un archivo de ancho fijo cortando por posiciones definidas.

    Sin ``opciones["columnas_ancho_fijo"]`` pide definirlas
    (``EleccionNecesariaError`` con las primeras líneas). Cada columna es
    ``{"nombre", "desde", "hasta"}`` con posiciones desde 1 e inclusivas;
    se validan nombres únicos, rangos y que no se solapen. El valor es
    el trozo tal cual, SIN recortar espacios: en ancho fijo los espacios
    son relleno del formato pero también pueden ser dato, y recortarlos
    es trabajo del lienzo. Todas las líneas con contenido son datos (no
    hay cabecera: los nombres los pone quien define las columnas); una
    línea más corta deja el trozo corto o vacío.
    """
    texto, aviso_codificacion = _decodificar_texto_heredado(nombre, contenido, "texto")
    definicion = (opciones or {}).get("columnas_ancho_fijo")
    if not definicion:
        raise _eleccion_ancho_fijo(nombre, texto)
    if not isinstance(definicion, list) or len(definicion) > MAX_COLUMNAS:
        raise _error_lectura(
            nombre,
            "la definición de columnas de ancho fijo no vale: debe ser una "
            "lista de columnas con nombre, desde y hasta. No se ha cargado nada.",
        )
    columnas_def: list[tuple[str, int, int]] = []
    nombres_vistos: set[str] = set()
    for posicion, columna in enumerate(definicion, start=1):
        if not isinstance(columna, dict):
            raise _error_lectura(
                nombre,
                f"la columna {posicion} de ancho fijo no vale: debe llevar "
                "nombre, desde y hasta. No se ha cargado nada.",
            )
        nombre_columna = columna.get("nombre")
        desde, hasta = columna.get("desde"), columna.get("hasta")
        if not isinstance(nombre_columna, str) or not nombre_columna.strip():
            raise _error_lectura(
                nombre,
                f"la columna {posicion} de ancho fijo necesita un nombre. No se ha cargado nada.",
            )
        if nombre_columna in nombres_vistos:
            raise _error_lectura(
                nombre,
                f"hay dos columnas de ancho fijo llamadas «{nombre_columna}»: "
                "cada una necesita su nombre. No se ha cargado nada.",
            )
        if (
            isinstance(desde, bool)
            or isinstance(hasta, bool)
            or not isinstance(desde, int)
            or not isinstance(hasta, int)
            or desde < 1
            or hasta < desde
            or hasta > 100_000
        ):
            raise _error_lectura(
                nombre,
                f"las posiciones de «{nombre_columna}» no valen: «desde» y "
                "«hasta» deben ser números enteros con 1 ≤ desde ≤ hasta. "
                "No se ha cargado nada.",
            )
        nombres_vistos.add(nombre_columna)
        columnas_def.append((nombre_columna, desde, hasta))
    ordenadas = sorted(columnas_def, key=lambda c: c[1])
    for anterior, siguiente in zip(ordenadas, ordenadas[1:], strict=False):
        if siguiente[1] <= anterior[2]:
            raise _error_lectura(
                nombre,
                f"las columnas «{anterior[0]}» y «{siguiente[0]}» se solapan "
                f"({anterior[1]}–{anterior[2]} y {siguiente[1]}–{siguiente[2]}): "
                "ajusta las posiciones. No se ha cargado nada.",
            )
    filas: list[dict] = []
    # Texto fuera de la definición (antes de la primera columna, en un
    # hueco entre columnas o tras la última) no se carga: si lleva algo
    # más que espacios se cuenta y se avisa con un ejemplo, porque
    # podía ser una columna que la definición no cubre.
    huecos: list[tuple[int, int]] = []
    cursor = 1
    for _nombre_c, desde, hasta in ordenadas:
        if desde > cursor:
            huecos.append((cursor, desde - 1))
        cursor = max(cursor, hasta + 1)
    lineas_fuera = 0
    ejemplo_fuera = ""
    for numero_linea, linea in enumerate(_lineas_solo_salto(texto), start=1):
        if not linea.strip():
            continue
        fuera = [linea[desde - 1 : hasta] for desde, hasta in huecos]
        fuera.append(linea[cursor - 1 :])
        texto_fuera = " ".join(trozo.strip() for trozo in fuera if trozo.strip())
        if texto_fuera:
            lineas_fuera += 1
            if not ejemplo_fuera:
                ejemplo_fuera = f"«{texto_fuera[:40]}» en la línea {numero_linea}"
        filas.append(
            {nombre_c: linea[desde - 1 : hasta] for nombre_c, desde, hasta in columnas_def}
        )
        if len(filas) > MAX_FILAS:
            raise _error_lectura(
                nombre, "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada."
            )
    if not filas:
        raise _error_lectura(nombre, "está vacío: no trae ninguna línea con datos.")
    avisos: list[str] = [aviso_codificacion] if aviso_codificacion else []
    if lineas_fuera:
        avisos.append(
            f"Hay texto fuera de las columnas definidas en {lineas_fuera} "
            f"{'línea' if lineas_fuera == 1 else 'líneas'} "
            f"(por ejemplo {ejemplo_fuera}) que no se ha cargado. Si era "
            "un dato, amplía la definición de columnas para cubrirlo."
        )
    return [c[0] for c in columnas_def], filas, avisos


