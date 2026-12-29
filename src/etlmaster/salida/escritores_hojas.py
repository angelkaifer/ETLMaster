"""Escritores: XLSX, ODS, XML, TSV, JSONL, YAML y HTML."""


import html as html_modulo
import io
import json
import math
import xml.etree.ElementTree as ET
import zipfile
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from etlmaster.dominio.tipos import Tabla


from .escritores_texto import (
    _escape_texto_xml,
    _escritor_delimitado,
    _exigir_entero_cabe_en_doble,
    _exigir_filas_para_descargar,
    _exigir_sin_controles,
    _fecha_excel,
    _nombres_tabla,
    _numero_limpio,
    _numero_tipado,
    _texto_seguro_hoja,
    _texto_xml_valido,
    _valor_csv_espanol,
    _valor_salida_maquina,
    _valor_texto,
    _valor_visible_tipo,
    _xlsx_con_cr_preservado,
)


def escribir_xlsx(
    tabla: "Tabla", lineas_procedencia: list[str] | None = None
) -> bytes:
    """Escribe una tabla como XLSX con la cabecera en negrita.

    Args:
        tabla: tabla a exportar.
        lineas_procedencia: declaración opcional que va en
            una segunda hoja «Procedencia», una línea por fila;
            sin ella el libro sale como siempre, solo «Datos».

    Returns:
        Bytes del libro XLSX con una hoja «Datos».

    Raises:
        ValueError: en llano si la tabla pasa un límite de Excel
            (1.048.576 filas con la cabecera, 16.384 columnas o
            32.767 caracteres por celda): openpyxl recortaba la celda
            larga a 32.767 sin decir nada y el resto producía un
            libro que Excel no abre entero. No se descarga nada a
            medias; el mensaje ofrece CSV, que no tiene ese límite.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    _exigir_sin_controles(tabla, "XLSX", "xml")

    columnas = _nombres_tabla(tabla)
    # Miles con punto, como se leen en español («1.048.576»).
    filas_texto = f"{len(tabla.filas):,}".replace(",", ".")
    columnas_texto = f"{len(columnas):,}".replace(",", ".")
    if len(tabla.filas) + 1 > 1_048_576:
        raise ValueError(
            f"Esta salida tiene {filas_texto} filas y Excel admite "
            "como máximo 1.048.576 filas en una hoja, cabecera incluida. "
            "Descárgala en CSV, que no tiene ese límite; no se ha "
            "descargado nada a medias."
        )
    if len(columnas) > 16_384:
        raise ValueError(
            f"Esta salida tiene {columnas_texto} columnas y Excel admite "
            "como máximo 16.384 columnas en una hoja. Descárgala en CSV, "
            "que no tiene ese límite; no se ha descargado nada a medias."
        )
    largas = [
        columna
        for columna in columnas
        if len(columna) > 32_767
        or any(
            isinstance(fila.get(columna), str) and len(fila.get(columna)) > 32_767  # type: ignore[arg-type]
            for fila in tabla.filas
        )
    ]
    if largas:
        raise ValueError(
            f"La columna «{largas[0]}» trae un texto de más de 32.767 "
            "caracteres y una celda de Excel no admite más: al "
            "descargarlo en XLSX se recortaría y se perdería el resto. "
            "Descarga la salida en CSV, donde el texto sale entero; no "
            "se ha descargado nada a medias."
        )
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    grandes = [
        columna
        for columna in columnas
        if any(
            (
                isinstance(fila.get(columna), int)
                and not isinstance(fila.get(columna), bool)
                and abs(fila.get(columna)) > 2**53 - 1  # type: ignore[arg-type]
            )
            or (
                isinstance(fila.get(columna), str)
                and isinstance(
                    numero := _numero_tipado(fila.get(columna), tipos.get(columna, "")), int
                )
                and abs(numero) > 2**53 - 1
            )
            for fila in tabla.filas
        )
    ]
    if grandes:
        # Excel guarda los números en doble precisión: un entero de
        # más de 15-16 dígitos (9007199254740993) se abre cambiado
        # (…992) sin decir nada. Mejor decirlo y ofrecer CSV/ODS,
        # donde sale entero, que descargar una cifra distinta.
        raise ValueError(
            f"La columna «{grandes[0]}» trae un número entero de más de "
            "15 dígitos y Excel lo guardaría cambiado en la última cifra "
            "sin avisar. Descarga la salida en CSV u ODS, donde sale "
            "entero; no se ha descargado nada a medias."
        )
    for columna in columnas:
        if tipos.get(columna) in ("fecha", "fecha_hora"):
            for fila in tabla.filas:
                fecha_excel = _fecha_excel(fila.get(columna), tipos[columna])
                if fecha_excel is not None and fecha_excel[0].year < 1900:
                    raise ValueError(
                        f"La columna «{columna}» trae una fecha anterior a "
                        "1900 y Excel no puede guardarla como fecha (su "
                        "calendario empieza en 1900): saldría cambiada o "
                        "el libro no abriría. Descarga la salida en CSV "
                        "u ODS, donde la fecha sale entera; no se ha "
                        "descargado nada a medias."
                    )
    # Duración fuera del calendario de Excel: el serial de una
    # duración es minutos/1440 y el último día que Excel guarda es
    # el 31/12/9999 (serial 2958465). Más allá (o el simétrico en
    # negativo) la celda salía con una cifra que Excel no enseña
    # como esa duración, o desbordaba al convertirla.
    # Solo si algún texto trae \r hace falta reempaquetar el libro
    # escapándolo (ver ``_xlsx_con_cr_preservado``); si no, el XLSX
    # de openpyxl sale tal cual, sin escanearlo entero.
    hay_cr = any("\r" in columna for columna in columnas) or any(
        isinstance(valor, str) and "\r" in valor for fila in tabla.filas for valor in fila.values()
    )
    limite_minutos_excel = 2958466 * 1440
    for columna in columnas:
        if tipos.get(columna) != "duracion":
            continue
        for fila in tabla.filas:
            valor = fila.get(columna)
            numero = (
                valor
                if isinstance(valor, int | float) and not isinstance(valor, bool)
                else _numero_tipado(valor, "duracion")
            )
            if (
                numero is not None
                and (isinstance(numero, int) or math.isfinite(numero))
                and abs(numero) >= limite_minutos_excel
            ):
                raise ValueError(
                    f"La columna «{columna}» trae una duración fuera "
                    "del rango de Excel (pasa del 31 de diciembre de "
                    "9999, el último día de su calendario): en XLSX "
                    "saldría cambiada o no se vería. Descarga la "
                    "salida en CSV u ODS, donde la duración sale "
                    "entera; no se ha descargado nada a medias."
                )
    if len(tabla.filas) > 5000:
        # Modo solo-escritura: la mitad de tiempo y memoria con tablas
        # grandes, a cambio de perder negrita y anchos de columna.
        from openpyxl.cell import WriteOnlyCell

        libro_grande = Workbook(write_only=True)
        hoja_grande = libro_grande.create_sheet("Datos")
        cabecera: list[Any] = []
        for columna in columnas:
            nombre_columna = _texto_xml_valido(columna)
            if nombre_columna.startswith("="):
                # Igual que en el camino pequeño: una cabecera que
                # empieza por «=» es texto, no fórmula ejecutable.
                celda_cabecera = WriteOnlyCell(hoja_grande, value=nombre_columna)
                celda_cabecera.data_type = "s"
                cabecera.append(celda_cabecera)
            else:
                cabecera.append(nombre_columna)
        hoja_grande.append(cabecera)
        for fila in tabla.filas:
            celdas = []
            for columna in columnas:
                valor = fila.get(columna)
                if isinstance(valor, float) and not math.isfinite(valor):
                    valor = str(valor)  # inf/nan: texto fiel, no celda vacía
                elif isinstance(valor, float):
                    valor = _numero_limpio(valor)
                if isinstance(valor, str):
                    valor = _texto_xml_valido(valor)
                if isinstance(valor, bool):
                    valor = "sí" if valor else "no"
                numero_tipado = _numero_tipado(valor, tipos.get(columna, ""))
                if numero_tipado is not None:
                    valor = numero_tipado
                # _fecha_excel solo puede
                # dar fecha en columnas fecha/hora; en el resto
                # devolvía None tras intentarlo por celda.
                fecha_excel = (
                    _fecha_excel(valor, tipos.get(columna, ""))
                    if tipos.get(columna)
                    in ("fecha", "fecha_hora", "hora") else None)
                if fecha_excel is not None:
                    celda = WriteOnlyCell(hoja_grande, value=fecha_excel[0])
                    celda.number_format = fecha_excel[1]
                    celdas.append(celda)
                elif (
                    tipos.get(columna) == "duracion"
                    and isinstance(valor, int | float)
                    and not isinstance(valor, bool)
                ):
                    celda = WriteOnlyCell(hoja_grande, value=float(valor) / 1440)
                    celda.number_format = "[h]:mm"
                    celdas.append(celda)
                elif (
                    tipos.get(columna) == "porcentaje"
                    and isinstance(valor, int | float)
                    and not isinstance(valor, bool)
                ):
                    # Porcentaje de verdad en Excel: fracción guardada
                    # (0,285) con formato %, se lee 28,50 %.
                    celda = WriteOnlyCell(hoja_grande, value=float(valor) / 100)
                    celda.number_format = "0.00%"
                    celdas.append(celda)
                elif isinstance(valor, str) and valor.startswith("="):
                    celda = WriteOnlyCell(hoja_grande, value=valor)
                    celda.data_type = "s"  # texto, no fórmula ejecutable
                    celdas.append(celda)
                else:
                    celdas.append(valor)
            hoja_grande.append(celdas)
        if lineas_procedencia:
            hoja_proc = libro_grande.create_sheet("Procedencia")
            for linea in lineas_procedencia:
                texto = _texto_xml_valido(str(linea))
                if texto.startswith("="):
                    celda_proc = WriteOnlyCell(
                        hoja_proc, value=texto)
                    celda_proc.data_type = "s"
                    hoja_proc.append([celda_proc])
                else:
                    hoja_proc.append([texto])
        destino_grande = io.BytesIO()
        libro_grande.save(destino_grande)
        datos_grande = destino_grande.getvalue()
        return _xlsx_con_cr_preservado(datos_grande) if hay_cr else datos_grande
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Datos"
    hoja.append([_texto_xml_valido(columna) for columna in columnas])
    for celda in hoja[1]:
        celda.font = Font(bold=True)
    hoja.freeze_panes = "A2"
    for fila in tabla.filas:
        hoja.append(
            [
                ("sí" if valor else "no")
                if isinstance(valor, bool)
                else str(valor)
                if isinstance(valor, float) and not math.isfinite(valor)
                else _texto_xml_valido(valor)
                if isinstance(valor, str)
                else float(valor) / 1440
                if tipos.get(columna) == "duracion" and isinstance(valor, int | float)
                else float(valor) / 100
                if tipos.get(columna) == "porcentaje" and isinstance(valor, int | float)
                else _numero_limpio(valor)
                if isinstance(valor, float)
                else valor
                for columna, valor in ((c, fila.get(c)) for c in columnas)
            ]
        )
    # Fecha/fecha-hora/hora como celda real, no texto: en Excel se
    # puede filtrar y operar con ellas; el texto ISO no lo permite.
    for indice, columna in enumerate(columnas, start=1):
        if tipos.get(columna) in ("fecha", "fecha_hora", "hora"):
            for fila_hoja in hoja.iter_rows(min_row=2, min_col=indice, max_col=indice):
                for celda in fila_hoja:
                    fecha_excel = _fecha_excel(celda.value, tipos[columna])
                    if fecha_excel is not None:
                        celda.value, celda.number_format = fecha_excel
    # Número/porcentaje/duración escritos en español en columna
    # tipada: celda numérica operable, no texto.
    for indice, columna in enumerate(columnas, start=1):
        if tipos.get(columna) in ("entero", "numero", "porcentaje", "duracion"):
            for fila_hoja in hoja.iter_rows(min_row=2, min_col=indice, max_col=indice):
                for celda in fila_hoja:
                    numero_tipado = _numero_tipado(celda.value, tipos[columna])
                    if numero_tipado is not None and isinstance(celda.value, str):
                        celda.value = (
                            float(numero_tipado) / 1440
                            if tipos[columna] == "duracion"
                            else float(numero_tipado) / 100
                            if tipos[columna] == "porcentaje"
                            else _numero_limpio(numero_tipado)
                            if isinstance(numero_tipado, float)
                            else numero_tipado
                        )
    # Formato porcentaje en las celdas de columnas porcentaje.
    for indice, columna in enumerate(columnas, start=1):
        if tipos.get(columna) in ("porcentaje", "duracion"):
            for fila_hoja in hoja.iter_rows(min_row=2, min_col=indice, max_col=indice):
                for celda in fila_hoja:
                    if isinstance(celda.value, int | float):
                        celda.number_format = (
                            "[h]:mm" if tipos.get(columna) == "duracion" else "0.00%"
                        )
    # Un texto que empieza por «=» es dato, no fórmula: openpyxl lo marcaría
    # como fórmula ejecutable al abrirlo en Excel.
    for fila_hoja in hoja.iter_rows(min_row=1):
        for celda in fila_hoja:
            if isinstance(celda.value, str) and celda.value.startswith("="):
                celda.data_type = "s"
    for indice, columna in enumerate(columnas, start=1):
        hoja.column_dimensions[hoja.cell(row=1, column=indice).column_letter].width = min(
            max(len(columna) + 2, 12), 40
        )
    if lineas_procedencia:
        hoja_proc = libro.create_sheet("Procedencia")
        for linea in lineas_procedencia:
            hoja_proc.append([_texto_xml_valido(str(linea))])
        for fila_proc in hoja_proc.iter_rows(min_row=1):
            for celda_proc in fila_proc:
                if isinstance(celda_proc.value, str) \
                        and celda_proc.value.startswith("="):
                    celda_proc.data_type = "s"
        hoja_proc.column_dimensions["A"].width = 92
        for fila_proc in hoja_proc.iter_rows(min_row=1):
            for celda_proc in fila_proc:
                celda_proc.alignment = Alignment(
                    wrap_text=True, vertical="top")
    destino = io.BytesIO()
    libro.save(destino)
    datos = destino.getvalue()
    return _xlsx_con_cr_preservado(datos) if hay_cr else datos


def escribir_ods(tabla: "Tabla") -> bytes:
    """Escribe una tabla como ODS (OpenDocument, para LibreOffice Calc).

    Los valores salen fieles: el texto tal cual (un importe guardado como
    texto «20.00» sale como texto «20.00», sin convertirlo a número), los
    números como número, los booleanos como «sí»/«no» y None como celda
    vacía. El XML se genera directamente y se comprime con zipfile:
    construir el documento con odfpy tardaba ~33 s con 100.000 filas.

    Args:
        tabla: tabla a exportar.

    Returns:
        Bytes del libro ODS con una hoja «Datos» y la cabecera en la
        primera fila.
    """
    _exigir_sin_controles(tabla, "ODS", "xml")
    _exigir_entero_cabe_en_doble(tabla, "ODS")

    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    partes = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<office:document-content"
        ' xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"'
        ' xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        ' xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"'
        ' xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
        ' xmlns:number="urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0"'
        ' office:version="1.2">'
        # Estilo de duración: sin recortar a 24 h, para que Calc la
        # sume como tiempo y al releerla siga siendo duración y no
        # hora del día ni texto.
        "<office:automatic-styles>"
        '<number:time-style style:name="duracion-etlmaster"'
        ' number:truncate-on-overflow="false">'
        '<number:hours number:style="long"/><number:text>:</number:text>'
        '<number:minutes number:style="long"/></number:time-style>'
        '<style:style style:name="celda-duracion-etlmaster"'
        ' style:family="table-cell" style:data-style-name="duracion-etlmaster"/>'
        '<number:date-style style:name="fecha-etlmaster">'
        '<number:year number:style="long"/><number:text>-</number:text>'
        '<number:month number:style="long"/><number:text>-</number:text>'
        '<number:day number:style="long"/></number:date-style>'
        '<style:style style:name="celda-fecha-etlmaster"'
        ' style:family="table-cell" style:data-style-name="fecha-etlmaster"/>'
        '<number:date-style style:name="fecha-hora-etlmaster">'
        '<number:year number:style="long"/><number:text>-</number:text>'
        '<number:month number:style="long"/><number:text>-</number:text>'
        '<number:day number:style="long"/><number:text> </number:text>'
        '<number:hours number:style="long"/><number:text>:</number:text>'
        '<number:minutes number:style="long"/><number:text>:</number:text>'
        '<number:seconds number:style="long"/></number:date-style>'
        '<style:style style:name="celda-fecha-hora-etlmaster"'
        ' style:family="table-cell" style:data-style-name="fecha-hora-etlmaster"/>'
        '<number:time-style style:name="hora-etlmaster">'
        '<number:hours number:style="long"/><number:text>:</number:text>'
        '<number:minutes number:style="long"/><number:text>:</number:text>'
        '<number:seconds number:style="long"/></number:time-style>'
        '<style:style style:name="celda-hora-etlmaster"'
        ' style:family="table-cell" style:data-style-name="hora-etlmaster"/>'
        "</office:automatic-styles>"
        "<office:body><office:spreadsheet>"
        '<table:table table:name="Datos">',
        "<table:table-row>",
    ]
    for columna in columnas:
        partes.append(
            '<table:table-cell office:value-type="string"><text:p>'
            + _escape_texto_xml(_texto_xml_valido(columna))
            + "</text:p></table:table-cell>"
        )
    partes.append("</table:table-row>")
    for fila in tabla.filas:
        partes.append("<table:table-row>")
        for columna in columnas:
            valor = fila.get(columna)
            numero_tipado = _numero_tipado(valor, tipos.get(columna, ""))
            if numero_tipado is not None and isinstance(valor, str):
                valor = numero_tipado
            if valor is None:
                partes.append("<table:table-cell/>")
            elif isinstance(valor, bool):
                partes.append(
                    '<table:table-cell office:value-type="string"><text:p>'
                    + ("sí" if valor else "no")
                    + "</text:p></table:table-cell>"
                )
            elif isinstance(valor, int) or (isinstance(valor, float) and math.isfinite(valor)):
                # Número de verdad: Calc puede sumar y ordenar por él. Un
                # float no finito (inf/nan) no es un número ODS válido y
                # sale como texto fiel, sin inventar un valor. El
                # porcentaje guarda la fracción (0,285) como porcentaje
                # de Calc y se lee «28,5 %».
                limpio = _numero_limpio(valor)
                if tipos.get(columna) == "duracion":
                    # Tiempo de Calc de verdad (sumable), no texto:
                    # «PT7H30M00S» con el estilo de duración de arriba.
                    visible = _valor_visible_tipo(valor, "duracion")
                    # Exacto también con duraciones enormes: por
                    # float se inventaban cifras o desbordaba.
                    from etlmaster.dominio.tipos import partes_duracion

                    signo, horas, minutos_resto, segundos = partes_duracion(valor)
                    if segundos == int(segundos):
                        texto_segundos = f"{int(segundos):02d}"
                    else:
                        texto_segundos = f"{segundos:09.6f}".rstrip("0").rstrip(".")
                    tiempo = f"{signo}PT{horas}H{minutos_resto:02d}M{texto_segundos}S"
                    partes.append(
                        '<table:table-cell table:style-name="celda-duracion-etlmaster"'
                        f' office:value-type="time" office:time-value="{tiempo}">'
                        f"<text:p>{visible}</text:p></table:table-cell>"
                    )
                elif tipos.get(columna) == "porcentaje":
                    fraccion = repr(float(limpio) / 100)
                    visible = _valor_visible_tipo(valor, "porcentaje")
                    partes.append(
                        '<table:table-cell office:value-type="percentage" '
                        f'office:value="{fraccion}">'
                        f"<text:p>{visible}</text:p></table:table-cell>"
                    )
                else:
                    partes.append(
                        f'<table:table-cell office:value-type="float" office:value="{limpio}">'
                        f"<text:p>{limpio}</text:p></table:table-cell>"
                    )
            elif (fecha_excel := _fecha_excel(valor, tipos.get(columna, ""))) is not None:
                objeto, _formato = fecha_excel
                if tipos[columna] == "hora":
                    tiempo = f"PT{objeto.hour}H{objeto.minute:02d}M{objeto.second:02d}S"
                    partes.append(
                        '<table:table-cell table:style-name="celda-hora-etlmaster"'
                        f' office:value-type="time" office:time-value="{tiempo}">'
                        f"<text:p>{objeto.isoformat()}</text:p></table:table-cell>"
                    )
                else:
                    estilo = (
                        "celda-fecha-etlmaster"
                        if tipos[columna] == "fecha"
                        else "celda-fecha-hora-etlmaster"
                    )
                    partes.append(
                        f'<table:table-cell table:style-name="{estilo}"'
                        f' office:value-type="date" office:date-value="{objeto.isoformat()}">'
                        f"<text:p>{objeto.isoformat()}</text:p></table:table-cell>"
                    )
            else:
                partes.append(
                    '<table:table-cell office:value-type="string"><text:p>'
                    + _escape_texto_xml(_texto_xml_valido(_valor_texto(valor)))
                    + "</text:p></table:table-cell>"
                )
        partes.append("</table:table-row>")
    partes.append("</table:table></office:spreadsheet></office:body></office:document-content>")
    contenido = "".join(partes).encode("utf-8")
    manifiesto = (
        b'<?xml version="1.0" encoding="UTF-8"?>'
        b"<manifest:manifest"
        b' xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
        b'<manifest:file-entry manifest:full-path="/"'
        b' manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/>'
        b'<manifest:file-entry manifest:full-path="content.xml"'
        b' manifest:media-type="text/xml"/>'
        b"</manifest:manifest>"
    )
    destino = io.BytesIO()
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as libro:
        # El mimetype va primero y sin comprimir, como manda el formato.
        libro.writestr(
            zipfile.ZipInfo("mimetype"),
            "application/vnd.oasis.opendocument.spreadsheet",
            compress_type=zipfile.ZIP_STORED,
        )
        libro.writestr("content.xml", contenido)
        libro.writestr("META-INF/manifest.xml", manifiesto)
    return destino.getvalue()


def escribir_xml(tabla: "Tabla") -> bytes:
    """Escribe una tabla como XML UTF-8 con los nombres de columna exactos.

    Cada fila es un elemento ``fila`` y cada celda un elemento ``columna``
    con el nombre exacto en el atributo ``nombre`` (con espacios, acentos o
    lo que lleve, sin convertirlo en nombre de etiqueta). Los valores salen
    como texto fiel: un importe guardado como texto «20.00» sale «20.00»,
    los booleanos como «sí»/«no» y None como celda vacía. Los caracteres
    especiales (&, <, >, comillas) se escapan como manda XML.

    Args:
        tabla: tabla a exportar.

    Returns:
        Bytes del XML en UTF-8, con declaración y sangría de 2 espacios:
        ``<tabla><fila><columna nombre="...">valor</columna>…</fila></tabla>``.
    """
    _exigir_filas_para_descargar(tabla, "XML")
    _exigir_sin_controles(tabla, "XML", "xml")
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    raiz = ET.Element("tabla")
    for fila in tabla.filas:
        elemento_fila = ET.SubElement(raiz, "fila")
        for columna in columnas:
            celda = ET.SubElement(elemento_fila, "columna", {"nombre": _texto_xml_valido(columna)})
            # None (y el texto vacío) salen como celda vacía, sin texto.
            celda.text = (
                _texto_xml_valido(_valor_visible_tipo(fila.get(columna), tipos.get(columna, "")))
                or None
            )
    ET.indent(raiz, space="  ")
    # Un \r literal en el texto lo normaliza el lector XML a \n; como
    # referencia &#xD; se conserva (en atributos ElementTree ya lo
    # escapa). Solo puede venir del dato: la sangría usa \n.
    return ET.tostring(raiz, encoding="utf-8", xml_declaration=True).replace(b"\r", b"&#xD;")


def escribir_tsv(tabla: "Tabla") -> bytes:
    """Escribe una tabla como TSV UTF-8: tabulador como separador.

    Los valores salen fieles: un importe guardado como texto «20.00» sale
    «20.00», los booleanos como «sí»/«no» y None como campo vacío. Solo se
    entrecomilla el campo que lo necesita (comillas mínimas de ``csv``):
    por ejemplo, un valor que lleva un tabulador dentro va entre comillas
    para no partirse en dos columnas.

    Args:
        tabla: tabla a exportar.

    Returns:
        Bytes del TSV en UTF-8 (sin BOM), con cabecera y una fila por
        registro.
    """
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    _exigir_sin_controles(tabla, "TSV", "delimitado")
    salida = io.StringIO(newline="")
    escribir_fila = _escritor_delimitado(salida, "\t")
    escribir_fila([_texto_seguro_hoja(columna) for columna in columnas])
    for fila in tabla.filas:
        escribir_fila(
            [
                _texto_seguro_hoja(_valor_visible_tipo(fila.get(columna), tipos.get(columna, "")))
                for columna in columnas
            ]
        )
    return salida.getvalue().encode("utf-8")


def escribir_jsonl(tabla: "Tabla") -> bytes:
    """Escribe una tabla como JSONL: un objeto JSON por línea, tal cual.

    Mismo criterio que JSON: un importe guardado como texto «20.00» sale
    como texto y un número sale como número; None sale ``null``.
    """
    _exigir_filas_para_descargar(tabla, "JSONL")
    _exigir_sin_controles(tabla, "JSONL", "surrogado")
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    lineas = [
        json.dumps(
            {columna: _valor_salida_maquina(fila.get(columna), tipos.get(columna, ""))
             for columna in columnas},
            ensure_ascii=False,
            allow_nan=False,
        )
        for fila in tabla.filas
    ]
    return ("\n".join(lineas) + ("\n" if lineas else "")).encode("utf-8")


def escribir_yaml(tabla: "Tabla") -> bytes:
    """Escribe una tabla como YAML con ``safe_dump``: lista de objetos.

    Valores tal cual (texto como texto, número como número, None como
    ``null``); al releerlo con ETLMaster llega igual.
    """
    import yaml

    _exigir_filas_para_descargar(tabla, "YAML")
    _exigir_sin_controles(tabla, "YAML", "surrogado")
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    datos = [
        {columna: _valor_salida_maquina(fila.get(columna), tipos.get(columna, ""))
         for columna in columnas}
        for fila in tabla.filas
    ]

    class _VolcadorYaml(yaml.SafeDumper):
        """SafeDumper que escapa los saltos Unicode en doble comilla.

        U+0085 (NEL), U+2028 y U+2029 son saltos de línea para YAML:
        escritos literales, al releer el NEL se pliega a un espacio
        y el dato cambia. En doble comilla salen escapados
        (``\\N``, ``\\L``, ``\\P``) y vuelven exactos. El resto de
        textos sale con el estilo de siempre.
        """

        def represent_str(self, data: str):  # type: ignore[override]
            if any(caracter in data for caracter in "\x85\u2028\u2029"):
                return self.represent_scalar("tag:yaml.org,2002:str", data, style='"')
            return super().represent_str(data)

    # La tabla de representers de PyYAML guarda la función, no el
    # método: sin registrarla, el override no se usa.
    _VolcadorYaml.add_representer(str, _VolcadorYaml.represent_str)

    return yaml.dump(
        datos,
        Dumper=_VolcadorYaml,
        allow_unicode=True,
        sort_keys=False,
    ).encode("utf-8")


def escribir_html(
        tabla: "Tabla", titulo: str | None = None,
        procedencia: tuple[str, ...] | list[str] = ()) -> bytes:
    """Escribe una tabla como página HTML con una tabla, todo escapado.

    Los valores salen como texto fiel (booleanos «sí»/«no», None vacío)
    y cualquier ``<``, ``&`` o comilla del dato se escapa: el archivo se
    puede compartir y abrir en el navegador sin ejecutar nada del dato.

    Con ``titulo`` y ``procedencia`` el
    archivo dice dentro qué salida es, cuándo se dejó y de qué
    fuentes viene (foto fija autónoma, sin JavaScript ni red). Sin ellos sale como
    siempre la tabla genérica «Datos» de la descarga de una salida.
    Título y procedencia se escapan igual que los datos y sin
    caracteres de control.
    """
    _exigir_sin_controles(tabla, "HTML", "html")
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}

    def _texto(valor: object) -> str:
        limpio = "".join(
            caracter for caracter in str(valor or "")
            if caracter in "\n\t" or ord(caracter) >= 0x20
            and ord(caracter) != 0x7F)
        return html_modulo.escape(limpio.strip(), quote=True)

    titulo_limpio = _texto(titulo) if titulo else ""
    lineas = [_texto(linea) for linea in procedencia if str(linea).strip()]
    partes = [
        "<!DOCTYPE html>",
        '<html lang="es">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{titulo_limpio or 'Datos'}</title>",
        "<style>body{font-family:sans-serif;color:#1c2b33}"
        "table{border-collapse:collapse}"
        "th,td{border:1px solid #999;padding:4px 8px;text-align:left;white-space:pre-wrap}</style>",
        "</head>",
        "<body>",
    ]
    if titulo_limpio:
        partes.append(f"<h1>{titulo_limpio}</h1>")
    if lineas:
        partes.append(
            '<section aria-label="Procedencia"><h2>Procedencia</h2><ul>'
            + "".join(f"<li>{linea}</li>" for linea in lineas)
            + "</ul></section>")
    partes.extend([
        "<table>",
        "<thead><tr>"
        + "".join(
            f'<th scope="col" style="white-space:pre-wrap">{html_modulo.escape(columna)}</th>'
            for columna in columnas
        )
        + "</tr></thead>",
        "<tbody>",
    ])
    for fila in tabla.filas:
        partes.append(
            "<tr>"
            + "".join(
                '<td style="white-space:pre-wrap">'
                # Decimal con coma, como en pantalla y en el CSV:
                # el mismo importe no sale «120.50» aqui y
                # «120,50» en el CSV.
                + html_modulo.escape(_valor_csv_espanol(fila.get(columna), tipos.get(columna, "")))
                + "</td>"
                for columna in columnas
            )
            + "</tr>"
        )
    partes.extend(["</tbody>", "</table>", "</body>", "</html>"])
    return ("\n".join(partes) + "\n").encode("utf-8")


