"""Escritores: PDF y HTML de entrega."""


import html as html_modulo
import math
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from etlmaster.dominio.tipos import Tabla


from etlmaster.entrada.formatos_comun import Valor

from .escritores_texto import _exigir_sin_controles, _valor_texto


def _numero_visible(valor: Valor, tipo: str = "") -> str:
    """Número en formato de negocio español para enseñar en papel.

    Miles con punto y decimal con coma; una columna «número» se lee
    como importe con dos decimales (320,50), igual que en el panel de
    datos y en los informes. Los enteros no llevan decimales.

    Args:
        valor: valor de la celda.
        tipo: tipo de la columna (entero, numero…).

    Returns:
        Texto listo para enseñar; vacío si no hay valor.
    """
    if valor is None or valor == "":
        return ""
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, int | float) and (isinstance(valor, int) or math.isfinite(valor)):
        if tipo == "duracion":
            # Minutos guardados, h:mm en papel, igual que en el CSV
            # y en pantalla (2265 se lee 37:45, no 2.265).
            from etlmaster.dominio.tipos import formatear_duracion

            return formatear_duracion(valor)
        # Cifras exactas en Decimal: pasar por float con formato de
        # 2/10 decimales cambiaba importes grandes (perdía céntimos),
        # redondeaba porcentajes (28,567 % salía 28,57 %) y un
        # diminuto (1e-12) salía 0,00.
        decimal = Decimal(valor) if isinstance(valor, int) else Decimal(str(valor))
        texto = format(decimal, "f")
        signo = ""
        if texto.startswith("-"):
            signo, texto = "-", texto[1:]
        entero, _, fraccion = texto.partition(".")
        fraccion = fraccion.rstrip("0")
        if tipo == "numero":
            fraccion = fraccion.ljust(2, "0")
        grupos = []
        while len(entero) > 3:
            grupos.append(entero[-3:])
            entero = entero[:-3]
        grupos.append(entero)
        visible = signo + ".".join(reversed(grupos))
        if fraccion:
            visible += "," + fraccion
        return visible + " %" if tipo == "porcentaje" else visible
    return str(valor)


def _texto_pdf(valor: Valor, tipo: str = "") -> str:
    """Texto de una celda para el PDF, con decimales en coma.

    Args:
        valor: valor de la celda.
        tipo: tipo de la columna.

    Returns:
        Texto visible; vacío para None.
    """
    if isinstance(valor, int | float) and not isinstance(valor, bool):
        return _numero_visible(valor, tipo)
    return _valor_texto(valor)


def _escapar_pdf(texto: str) -> bytes:
    """Escapa un texto para una cadena literal PDF en WinAnsi.

    Args:
        texto: texto visible.

    Returns:
        Bytes cp1252 con paréntesis y barra escapados.
    """
    limpio = "".join(
        caracter if caracter in "\t" or ord(caracter) >= 0x20 else "�" for caracter in texto
    )
    return (
        limpio.replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
        .encode("cp1252", errors="replace")
    )


def _partir_linea(texto: str, maximo: int) -> list[str]:
    """Parte un texto largo en líneas de como mucho ``maximo`` caracteres.

    Args:
        texto: texto a partir, por palabras si se puede.
        maximo: caracteres por línea.

    Returns:
        Líneas en orden; al menos una, aunque venga vacía.
    """
    palabras = texto.split()
    if not palabras:
        return [""]
    lineas: list[str] = []
    actual = ""
    for palabra in palabras:
        while len(palabra) > maximo:
            if actual:
                lineas.append(actual)
                actual = ""
            lineas.append(palabra[:maximo])
            palabra = palabra[maximo:]
        candidata = f"{actual} {palabra}".strip()
        if len(candidata) > maximo and actual:
            lineas.append(actual)
            actual = palabra
        else:
            actual = candidata
    if actual:
        lineas.append(actual)
    return lineas


def escribir_pdf(
    tabla: "Tabla",
    titulo: str = "Informe",
    origen: tuple[str, ...] = (),
    total: int | float | None = None,
) -> bytes:
    """Escribe una copia congelada de informe como PDF para entregar.

    Título, origen de las cifras (salida, fecha de los datos y fecha
    de la copia, sin rutas ni credenciales: eso lo compone quien
    llama) y la tabla paginada con la cabecera repetida en cada
    página y el total al final si lo hay. Decimales con coma, como
    en pantalla. Sin dependencias: PDF 1.4 con fuentes base.

    Args:
        tabla: tabla del informe ya calculada.
        titulo: nombre del informe.
        origen: líneas de origen de las cifras, en lenguaje llano.
        total: total general si la medida lo tiene; None si no.

    Returns:
        Bytes del PDF (empieza por ``%PDF-``).

    Raises:
        TypeError: si el título no es texto.
        ValueError: si el título viene vacío.
    """
    if not isinstance(titulo, str):
        raise TypeError(
            f"El título del PDF debe ser texto; se ha recibido {type(titulo).__name__}."
        )
    if not titulo.strip():
        raise ValueError("Pon un título a la copia en PDF.")
    _exigir_sin_controles(tabla, "PDF", "pdf", (titulo, *origen))

    # La fuente base del PDF es WinAnsi (cp1252): un carácter fuera
    # (chino, emoji…) salía «?» en silencio. Mejor rechazar en llano
    # nombrando dónde está y ofrecer un formato UTF-8.
    def _no_cabe(texto: str) -> str | None:
        for caracter in texto:
            try:
                caracter.encode("cp1252")
            except UnicodeEncodeError:
                return caracter
        return None

    for texto, donde in [(titulo, "el título")] + [
        (str(linea), "el origen de las cifras") for linea in origen
    ]:
        caracter = _no_cabe(texto)
        if caracter is not None:
            raise ValueError(
                f"En {donde} hay un carácter («{caracter}») que la "
                "fuente del PDF no puede escribir y saldría como «?»: "
                "no se genera una copia cambiada. Descarga la copia "
                "en CSV o JSON, que guardan todo el texto, o cambia "
                "ese carácter y vuelve a intentarlo."
            )
    for columna in tabla.columnas:
        caracter = _no_cabe(columna.nombre)
        if caracter is None:
            for fila in tabla.filas:
                caracter = _no_cabe(_texto_pdf(fila.get(columna.nombre), columna.tipo))
                if caracter is not None:
                    break
        if caracter is not None:
            raise ValueError(
                f"La columna «{columna.nombre}» trae un carácter "
                f"(«{caracter}») que la fuente del PDF no puede "
                "escribir y saldría como «?»: no se genera una copia "
                "cambiada. Descarga la copia en CSV o JSON, que "
                "guardan todo el texto, o cambia ese carácter y "
                "vuelve a intentarlo."
            )
    columnas = list(tabla.columnas)
    nombres = [columna.nombre for columna in columnas]
    tipos = {columna.nombre: columna.tipo for columna in columnas}
    filas_texto = [
        [_texto_pdf(fila.get(nombre), tipos[nombre]) for nombre in nombres] for fila in tabla.filas
    ]

    # Geometría A4: vertical con pocas columnas y apaisada con
    # muchas, para que las cabeceras y los valores se lean enteros
    # con salto de línea en vez de recortarse con «…» en silencio.
    apaisado = len(nombres) >= 7
    ancho_pagina, alto_pagina = (841.89, 595.28) if apaisado else (595.28, 841.89)
    margen = 42.0
    ancho_util = ancho_pagina - 2 * margen
    tamano_tabla = 9.0 if len(nombres) <= 6 else 8.0 if len(nombres) <= 10 else 7.5
    alto_linea = tamano_tabla + 3.5
    if nombres:
        pesos = []
        for indice, nombre in enumerate(nombres):
            mayor = max([len(nombre)] + [len(fila[indice]) for fila in filas_texto])
            pesos.append(min(max(mayor, 6), 42))
        suma_pesos = sum(pesos)
        anchos = [ancho_util * peso / suma_pesos for peso in pesos]
    else:
        anchos = []

    def envolver(texto: str, ancho: float) -> list[str]:
        """Parte un texto en las líneas que caben en su columna."""
        maximo = max(3, int((ancho - 6) / (tamano_tabla * 0.52)))
        return _partir_linea(texto, maximo)

    # Páginas como listas de operaciones de dibujo (texto y líneas).
    paginas: list[bytes] = []
    operaciones: list[bytes] = []
    y = alto_pagina - margen

    def texto_en(x: float, yy: float, texto: str, fuente: str, tamano: float) -> None:
        operaciones.append(
            b"BT /"
            + fuente.encode()
            + b" "
            + f"{tamano:.1f}".encode()
            + b" Tf "
            + f"{x:.1f} {yy:.1f}".encode()
            + b" Td ("
            + _escapar_pdf(texto)
            + b") Tj ET"
        )

    def linea(x1: float, x2: float, yy: float, grosor: float = 0.6) -> None:
        operaciones.append(f"{grosor:.1f} w {x1:.1f} {yy:.1f} m {x2:.1f} {yy:.1f} l S".encode())

    def nueva_pagina() -> None:
        nonlocal operaciones, y
        paginas.append(b"\n".join(operaciones))
        operaciones = []
        y = alto_pagina - margen

    def cabecera_tabla() -> None:
        nonlocal y
        celdas = [envolver(nombre, anchos[indice]) for indice, nombre in enumerate(nombres)]
        for numero_linea in range(max((len(celda) for celda in celdas), default=1)):
            if y < margen + 10:
                # Cabecera más alta que la página (nombres larguísimos):
                # se parte entre páginas en vez de salirse por abajo.
                nueva_pagina()
            x = margen
            for indice, celda in enumerate(celdas):
                if numero_linea < len(celda):
                    texto_en(x + 3, y, celda[numero_linea], "F2", tamano_tabla)
                x += anchos[indice]
            y -= alto_linea
        y -= 2
        linea(margen, margen + ancho_util, y, 1.0)
        y -= alto_linea

    for linea_titulo in _partir_linea(titulo.strip(), 82 if apaisado else 58):
        if y < margen + 10:
            nueva_pagina()
        texto_en(margen, y, linea_titulo, "F2", 16)
        y -= 21
    y -= 2
    for texto_origen in origen:
        for parte in _partir_linea(str(texto_origen), 148 if apaisado else 104):
            if y < margen + 10:
                nueva_pagina()
            texto_en(margen, y, parte, "F1", 9)
            y -= 12.5
    y -= 8
    if nombres:
        cabecera_tabla()
        for fila in filas_texto:
            celdas = [envolver(valor, anchos[indice]) for indice, valor in enumerate(fila)]
            lineas_fila = max((len(celda) for celda in celdas), default=1)
            # Una fila que cabe en una página no se parte: pasa entera a
            # la siguiente. Una más alta que la página (una celda de
            # miles de caracteres) se parte línea a línea entre páginas
            # con la cabecera repetida; antes se dibujaba por debajo
            # del margen y ese texto no se veía en ninguna página.
            cabe_en_pagina = lineas_fila * alto_linea <= alto_pagina - 2 * margen - 60
            if cabe_en_pagina and y - lineas_fila * alto_linea < margen + 10:
                nueva_pagina()
                cabecera_tabla()
            for numero_linea in range(lineas_fila):
                if y < margen + 10:
                    nueva_pagina()
                    cabecera_tabla()
                x = margen
                for indice, celda in enumerate(celdas):
                    if numero_linea < len(celda):
                        texto_en(x + 3, y, celda[numero_linea], "F1", tamano_tabla)
                    x += anchos[indice]
                y -= alto_linea
            y -= 2
            linea(margen, margen + ancho_util, y, 0.3)
            y -= alto_linea - 3.5
        if total is not None:
            tipo_total = tipos[nombres[-1]] if nombres else "numero"
            texto_total = _numero_visible(total, tipo_total)
            lineas_total = envolver(texto_total, anchos[-1]) if anchos else [texto_total]
            if y - len(lineas_total) * alto_linea < margen + 10:
                nueva_pagina()
                cabecera_tabla()
            texto_en(margen + 3, y, "Total", "F2", tamano_tabla)
            x_total = margen + sum(anchos[:-1]) + 3 if len(anchos) > 1 else margen + 60
            for parte in lineas_total:
                texto_en(x_total, y, parte, "F2", tamano_tabla)
                y -= alto_linea
            y -= 2
            linea(margen, margen + ancho_util, y, 1.0)
            y -= alto_linea
    else:
        texto_en(margen, y, "Este informe no tiene filas que enseñar.", "F1", 10)
        y -= 16
    paginas.append(b"\n".join(operaciones))

    # Objetos: catálogo, páginas, dos fuentes y, por página, página+contenido.
    objetos: list[bytes] = []
    total_paginas = len(paginas)
    ids_pagina = [5 + 2 * indice for indice in range(total_paginas)]
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    hijos = " ".join(f"{id_pagina} 0 R" for id_pagina in ids_pagina)
    objetos.append(f"<< /Type /Pages /Kids [{hijos}] /Count {total_paginas} >>".encode())
    objetos.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    )
    objetos.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
    )
    for indice, contenido in enumerate(paginas):
        pie = (
            b"BT /F1 8 Tf "
            + f"{margen:.1f} {margen - 18:.1f}".encode()
            + b" Td ("
            + _escapar_pdf(f"Página {indice + 1} de {total_paginas}")
            + b") Tj ET"
        )
        flujo = contenido + b"\n" + pie
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho_pagina:.2f} {alto_pagina:.2f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {ids_pagina[indice] + 1} 0 R >>".encode()
        )
        objetos.append(
            b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n" + flujo + b"\nendstream"
        )

    salida = bytearray(b"%PDF-1.4\n")
    desplazamientos: list[int] = []
    for numero, objeto in enumerate(objetos, start=1):
        desplazamientos.append(len(salida))
        salida += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n".encode()
    salida += b"0000000000 65535 f \n"
    for desplazamiento in desplazamientos:
        salida += f"{desplazamiento:010d} 00000 n \n".encode()
    salida += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n"
    ).encode()
    return bytes(salida)


# ---------------------------------------------------------------------------
# procedencia primero y solo los resultados
# elegidos, cada uno con su tabla exacta entera, en PDF legible sin
# el programa y en HTML en un solo archivo sin red ni JavaScript.
# Las cifras salen con el mismo formato en las dos formas
# (``_texto_pdf``: miles con punto, coma decimal, «número» con dos
# decimales) y sin total ni fila añadida sobre la tabla del cliente.
# ---------------------------------------------------------------------------


# Símbolos de pantalla que la fuente base del PDF (WinAnsi) no puede
# escribir y que la propia app pone en la procedencia y en los avisos
# de la entrega (la etiqueta de estado «⚠ Cambios sin ejecutar»,
# «○ Sin ejecutar todavía», «✕ Error…», «◐ Muestra…», avisos con
# «⚠ …»): se dicen en llano en el PDF, como en la exportación del
# Dashboard, y nunca bloquean la entrega ni piden cambiar un
# carácter que la persona no tecleó (: con
# cambios sin ejecutar el PDF y «Entregar informe» en Archivo no
# entregaban nada). Solo procedencia y avisos: el título, el texto y
# la tabla son datos de la persona y un carácter que no cabe ahí
# sigue rechazando en llano, sin generar un informe cambiado.
_SIMBOLOS_LLANOS_ENTREGA = {
    "−": "-",
    "✓": "Correcto:",
    "☑": "Correcto:",
    "⚠": "Aviso:",
    "✕": "Error:",
    "⛔": "Rojo:",
    "▲": "sube",
    "▼": "baja",
    "↑": "sube",
    "↓": "baja",
    "●": "-",
    "○": "",
    "■": "",
    "◐": "",
    "▶": "",
    "✦": "",
    "ⓘ": "",
    "→": "->",
    "←": "<-",
    "↔": "<->",
    "⇄": "<->",
    "≤": "<=",
    "≥": ">=",
    "≠": "distinto de",
    "≈": "aprox.",
    "∅": "sin valor",
    "Σ": "suma",
}


def _llano_entrega(texto: str) -> str:
    """Procedencia o aviso de entrega listo para la fuente del PDF.

    Traduce los símbolos conocidos de la app a texto llano y aprieta
    los espacios que dejan los iconos sin palabra («(○ Sin ejecutar»
    queda «(Sin ejecutar»); lo demás no se toca.
    """
    salida = str(texto)
    for simbolo, palabra in _SIMBOLOS_LLANOS_ENTREGA.items():
        salida = salida.replace(simbolo, palabra)
    salida = " ".join(salida.split())
    # La etiqueta ya trae la palabra («✕ Error en la última
    # ejecución»): no se duplica al decir el símbolo en llano.
    for palabra in ("Aviso", "Error", "Correcto", "Rojo"):
        salida = salida.replace(f"{palabra}: {palabra} ", f"{palabra} ")
        salida = salida.replace(f"{palabra}: {palabra}:", f"{palabra}:")
    return salida.replace("( ", "(").replace(" )", ")")


def _secciones_entrega(secciones: list[dict]) -> list[dict]:
    """Normaliza las secciones del informe de entrega para escribirlas."""
    normalizadas = []
    for seccion in secciones or []:
        tabla = seccion.get("tabla")
        normalizadas.append(
            {
                "titulo": str(seccion.get("titulo") or "Resultado"),
                "tabla": tabla if hasattr(tabla, "columnas") and hasattr(tabla, "filas") else None,
                "texto": str(seccion.get("texto") or ""),
                "cifras": [
                    (str(etiqueta), str(valor))
                    for etiqueta, valor in (seccion.get("cifras") or [])
                ],
                "avisos": [str(aviso) for aviso in (seccion.get("avisos") or []) if str(aviso)],
            }
        )
    return normalizadas


def escribir_html_entrega(
    titulo: str,
    procedencia: tuple[str, ...] | list[str],
    secciones: list[dict],
) -> bytes:
    """Escribe el informe de entrega como HTML autónomo, sin red.

    Procedencia primero, después solo los resultados elegidos con su
    tabla exacta entera (sin total ni fila añadida), su texto o sus
    cifras, y los avisos que viajan con cada resultado. Todo el
    texto del dato va escapado: abrirlo no ejecuta nada.

    Args:
        titulo: título del informe.
        procedencia: líneas de procedencia, en orden.
        secciones: resultados elegidos {titulo, tabla, texto,
            cifras, avisos}.

    Returns:
        Bytes UTF-8 de la página completa.
    """
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("Pon un título al informe de entrega.")
    limpias = _secciones_entrega(secciones)
    for seccion in limpias:
        if seccion["tabla"] is not None:
            _exigir_sin_controles(seccion["tabla"], "HTML", "html")

    def _texto(valor: object) -> str:
        limpio = "".join(
            caracter
            for caracter in str(valor or "")
            if caracter in "\n\t" or (ord(caracter) >= 0x20 and ord(caracter) != 0x7F)
        )
        return html_modulo.escape(limpio.strip(), quote=True)

    partes = [
        "<!DOCTYPE html>",
        '<html lang="es">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{_texto(titulo)}</title>",
        "<style>body{font-family:sans-serif;color:#1c2b33;max-width:60rem;"
        "margin:2rem auto;padding:0 1rem;line-height:1.45}"
        "table{border-collapse:collapse;margin:.6rem 0}"
        "th,td{border:1px solid #999;padding:4px 8px;text-align:left;"
        "white-space:pre-wrap}td.numero,th.numero{text-align:right}"
        ".aviso{background:#fdf3e0;border:1px solid #d9a441;"
        "border-radius:6px;padding:.5rem .8rem}</style>",
        "</head>",
        "<body>",
        f"<h1>{_texto(titulo)}</h1>",
        '<section aria-label="Procedencia">'
        "<h2>Procedencia — de dónde sale esto</h2><ul>"
        + "".join(f"<li>{_texto(linea)}</li>" for linea in procedencia if str(linea).strip())
        + "</ul></section>",
    ]
    for seccion in limpias:
        partes.append(f"<section><h2>{_texto(seccion['titulo'])}</h2>")
        if seccion["texto"]:
            partes.append(f"<p>{_texto(seccion['texto'])}</p>")
        if seccion["cifras"]:
            partes.append(
                "<dl>"
                + "".join(
                    f"<dt>{_texto(etiqueta)}</dt><dd>{_texto(valor)}</dd>"
                    for etiqueta, valor in seccion["cifras"]
                )
                + "</dl>"
            )
        tabla = seccion["tabla"]
        if tabla is not None and tabla.columnas:
            tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
            numericas = {"entero", "numero", "porcentaje", "duracion"}
            partes.append("<table><thead><tr>")
            for columna in tabla.columnas:
                clase = ' class="numero"' if tipos[columna.nombre] in numericas else ""
                partes.append(
                    f'<th scope="col"{clase}>{html_modulo.escape(columna.nombre)}</th>'
                )
            partes.append("</tr></thead><tbody>")
            for fila in tabla.filas:
                partes.append(
                    "<tr>"
                    + "".join(
                        (
                            '<td class="numero">'
                            if tipos[columna.nombre] in numericas
                            else "<td>"
                        )
                        + html_modulo.escape(
                            _texto_pdf(fila.get(columna.nombre), tipos[columna.nombre])
                        )
                        + "</td>"
                        for columna in tabla.columnas
                    )
                    + "</tr>"
                )
            partes.append("</tbody></table>")
            partes.append(
                "<p>Tabla exacta tal cual sale. Sin fila añadida por "
                "nosotros: tu tabla no se modifica al informar.</p>"
            )
        for aviso in seccion["avisos"]:
            partes.append(f'<p class="aviso">⚠ {_texto(aviso)}</p>')
        partes.append("</section>")
    partes.extend(["</body>", "</html>"])
    return ("\n".join(partes) + "\n").encode("utf-8")


def escribir_pdf_entrega(
    titulo: str,
    procedencia: tuple[str, ...] | list[str],
    secciones: list[dict],
) -> bytes:
    """Escribe el informe de entrega como PDF legible sin el programa.

    Procedencia primero y después solo los resultados elegidos con
    su tabla exacta entera paginada (cabecera repetida), sin total
    ni fila añadida; los avisos viajan con cada resultado. Mismo
    formato de cifras que el HTML de entrega. Los símbolos que la
    app pone en la procedencia y en los avisos («⚠ Cambios sin
    ejecutar» y demás etiquetas de estado) se dicen en llano
    («Aviso: Cambios sin ejecutar»): nunca bloquean el PDF.

    Args:
        titulo: título del informe.
        procedencia: líneas de procedencia, en orden.
        secciones: resultados elegidos {titulo, tabla, texto,
            cifras, avisos}.

    Returns:
        Bytes del PDF (empieza por ``%PDF-``).

    Raises:
        ValueError: si el título viene vacío o algún texto no cabe
            en la fuente base (WinAnsi) y saldría cambiado.
    """
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("Pon un título al informe de entrega.")
    limpias = _secciones_entrega(secciones)
    procedencia_llana = [_llano_entrega(str(linea)) for linea in procedencia]
    for seccion in limpias:
        seccion["avisos"] = [_llano_entrega(aviso) for aviso in seccion["avisos"]]
    textos = [titulo, *procedencia_llana]
    for seccion in limpias:
        if seccion["tabla"] is not None:
            _exigir_sin_controles(seccion["tabla"], "PDF", "pdf")
        textos.append(seccion["titulo"])
        textos.append(seccion["texto"])
        textos.extend(f"{etiqueta}: {valor}" for etiqueta, valor in seccion["cifras"])
        textos.extend(seccion["avisos"])
        if seccion["tabla"] is not None:
            tipos = {c.nombre: c.tipo for c in seccion["tabla"].columnas}
            textos.extend(c.nombre for c in seccion["tabla"].columnas)
            for fila in seccion["tabla"].filas:
                textos.extend(
                    _texto_pdf(fila.get(c.nombre), tipos[c.nombre])
                    for c in seccion["tabla"].columnas
                )
    for texto in textos:
        for caracter in texto:
            try:
                caracter.encode("cp1252")
            except UnicodeEncodeError:
                raise ValueError(
                    f"En el informe hay un carácter («{caracter}») que la "
                    "fuente del PDF no puede escribir y saldría como «?»: "
                    "no se genera un informe cambiado. Entrega el HTML, "
                    "que guarda todo el texto, o cambia ese carácter y "
                    "vuelve a intentarlo."
                ) from None

    max_columnas = max(
        (len(s["tabla"].columnas) for s in limpias if s["tabla"] is not None),
        default=0,
    )
    apaisado = max_columnas >= 7
    ancho_pagina, alto_pagina = (841.89, 595.28) if apaisado else (595.28, 841.89)
    margen = 42.0
    ancho_util = ancho_pagina - 2 * margen
    tamano_tabla = 9.0 if max_columnas <= 6 else 8.0 if max_columnas <= 10 else 7.5
    alto_linea = tamano_tabla + 3.5
    paginas: list[bytes] = []
    operaciones: list[bytes] = []
    y = alto_pagina - margen

    def texto_en(x: float, yy: float, texto: str, fuente: str, tamano: float) -> None:
        operaciones.append(
            b"BT /" + fuente.encode() + b" " + f"{tamano:.1f}".encode()
            + b" Tf " + f"{x:.1f} {yy:.1f}".encode() + b" Td ("
            + _escapar_pdf(texto) + b") Tj ET"
        )

    def linea(x1: float, x2: float, yy: float, grosor: float = 0.6) -> None:
        operaciones.append(
            f"{grosor:.1f} w {x1:.1f} {yy:.1f} m {x2:.1f} {yy:.1f} l S".encode()
        )

    def nueva_pagina() -> None:
        nonlocal operaciones, y
        paginas.append(b"\n".join(operaciones))
        operaciones = []
        y = alto_pagina - margen

    def parrafo(texto: str, fuente: str = "F1", tamano: float = 9.5,
                salto: float = 13.0) -> None:
        nonlocal y
        maximo = int(ancho_util / (tamano * 0.52))
        for parte in _partir_linea(str(texto), maximo):
            if y < margen + 10:
                nueva_pagina()
            texto_en(margen, y, parte, fuente, tamano)
            y -= salto

    for parte in _partir_linea(titulo.strip(), 82 if apaisado else 58):
        if y < margen + 10:
            nueva_pagina()
        texto_en(margen, y, parte, "F2", 16)
        y -= 21
    y -= 4
    parrafo("Procedencia — de dónde sale esto", "F2", 12, 16)
    for linea_procedencia in procedencia_llana:
        if linea_procedencia.strip():
            parrafo(f"- {linea_procedencia}")
    y -= 6

    for seccion in limpias:
        if y < margen + 60:
            nueva_pagina()
        parrafo(seccion["titulo"], "F2", 12.5, 17)
        if seccion["texto"]:
            parrafo(seccion["texto"])
        for etiqueta, valor in seccion["cifras"]:
            parrafo(f"{etiqueta}: {valor}")
        tabla = seccion["tabla"]
        if tabla is not None and tabla.columnas:
            nombres = [columna.nombre for columna in tabla.columnas]
            tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
            filas_texto = [
                [_texto_pdf(fila.get(nombre), tipos[nombre]) for nombre in nombres]
                for fila in tabla.filas
            ]
            pesos = []
            for indice, nombre in enumerate(nombres):
                mayor = max([len(nombre)] + [len(fila[indice]) for fila in filas_texto])
                pesos.append(min(max(mayor, 6), 42))
            suma_pesos = sum(pesos)
            anchos = [ancho_util * peso / suma_pesos for peso in pesos]

            def envolver(texto: str, ancho: float) -> list[str]:
                maximo = max(3, int((ancho - 6) / (tamano_tabla * 0.52)))
                return _partir_linea(texto, maximo)

            def cabecera_tabla(nombres=nombres, anchos=anchos) -> None:
                nonlocal y
                celdas = [envolver(nombre, anchos[i]) for i, nombre in enumerate(nombres)]
                for numero_linea in range(max((len(c) for c in celdas), default=1)):
                    if y < margen + 10:
                        nueva_pagina()
                    x = margen
                    for indice, celda in enumerate(celdas):
                        if numero_linea < len(celda):
                            texto_en(x + 3, y, celda[numero_linea], "F2", tamano_tabla)
                        x += anchos[indice]
                    y -= alto_linea
                y -= 2
                linea(margen, margen + ancho_util, y, 1.0)
                y -= alto_linea

            cabecera_tabla()
            for fila in filas_texto:
                celdas = [envolver(valor, anchos[i]) for i, valor in enumerate(fila)]
                lineas_fila = max((len(c) for c in celdas), default=1)
                cabe = lineas_fila * alto_linea <= alto_pagina - 2 * margen - 60
                if cabe and y - lineas_fila * alto_linea < margen + 10:
                    nueva_pagina()
                    cabecera_tabla()
                for numero_linea in range(lineas_fila):
                    if y < margen + 10:
                        nueva_pagina()
                        cabecera_tabla()
                    x = margen
                    for indice, celda in enumerate(celdas):
                        if numero_linea < len(celda):
                            texto_en(x + 3, y, celda[numero_linea], "F1", tamano_tabla)
                        x += anchos[indice]
                    y -= alto_linea
                y -= 2
                linea(margen, margen + ancho_util, y, 0.3)
                y -= alto_linea - 3.5
            parrafo(
                "Tabla exacta tal cual sale. Sin fila añadida por "
                "nosotros: tu tabla no se modifica al informar."
            )
        for aviso in seccion["avisos"]:
            # Un aviso que ya trae su palabra («Aviso: …» de un
            # «⚠ …», «Error: …» de un «✕ …») no la duplica.
            if aviso.startswith(("Aviso:", "Error:", "Correcto:", "Rojo:")):
                parrafo(aviso)
            else:
                parrafo(f"Aviso: {aviso}")
        y -= 8
    paginas.append(b"\n".join(operaciones))

    objetos: list[bytes] = []
    total_paginas = len(paginas)
    ids_pagina = [5 + 2 * indice for indice in range(total_paginas)]
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    hijos = " ".join(f"{id_pagina} 0 R" for id_pagina in ids_pagina)
    objetos.append(f"<< /Type /Pages /Kids [{hijos}] /Count {total_paginas} >>".encode())
    objetos.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )
    objetos.append(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
        b"/Encoding /WinAnsiEncoding >>"
    )
    for indice, contenido in enumerate(paginas):
        pie = (
            b"BT /F1 8 Tf " + f"{margen:.1f} {margen - 18:.1f}".encode()
            + b" Td (" + _escapar_pdf(f"Página {indice + 1} de {total_paginas}")
            + b") Tj ET"
        )
        flujo = contenido + b"\n" + pie
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho_pagina:.2f} "
            f"{alto_pagina:.2f}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {ids_pagina[indice] + 1} 0 R >>".encode()
        )
        objetos.append(
            b"<< /Length " + str(len(flujo)).encode() + b" >>\nstream\n"
            + flujo + b"\nendstream"
        )
    salida = bytearray(b"%PDF-1.4\n")
    desplazamientos: list[int] = []
    for numero, objeto in enumerate(objetos, start=1):
        desplazamientos.append(len(salida))
        salida += f"{numero} 0 obj\n".encode() + objeto + b"\nendobj\n"
    inicio_xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n".encode()
    salida += b"0000000000 65535 f \n"
    for desplazamiento in desplazamientos:
        salida += f"{desplazamiento:010d} 00000 n \n".encode()
    salida += (
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF\n"
    ).encode()
    return bytes(salida)
