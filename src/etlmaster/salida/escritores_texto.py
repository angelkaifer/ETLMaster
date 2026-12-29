"""Escritores: CSV, JSON y valores de salida en texto."""


import csv
import io
import json
import math
import re
import zipfile
from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from etlmaster.dominio.tipos import Tabla


from etlmaster.entrada.formatos_comun import Valor, _numero_limpio
from etlmaster.entrada.formatos_moneda import _texto_duracion


def _nombres_tabla(tabla: "Tabla") -> list[str]:
    """Devuelve los nombres de columna de una tabla del dominio.

    Args:
        tabla: tabla a exportar.

    Returns:
        Nombres de columna en orden.
    """
    nombres = getattr(tabla, "nombres", None)
    if callable(nombres):
        return list(nombres())
    return [columna.nombre for columna in tabla.columnas]


def _valor_texto(valor: Valor) -> str:
    """Convierte un valor de celda a texto para CSV, TSV y XML.

    Args:
        valor: valor de la celda.

    Returns:
        Texto tal cual; None como vacío y booleanos como «sí»/«no».
    """
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    if isinstance(valor, float):
        return str(_numero_limpio(valor))
    return str(valor)


def _es_control_no_guardable(caracter: str, modo: str) -> bool:
    """True si ``caracter`` no cabe tal cual en el formato de salida.

    ``xml``: lo que XML 1.0 no admite (controles salvo tabulador y
    saltos, surrogados sueltos, U+FFFE y U+FFFF). ``html``: eso más
    DEL y los controles C1, que el navegador descarta o cambia.
    ``surrogado``: solo surrogados sueltos, que ningún archivo de
    texto UTF-8 puede guardar. ``pdf``: controles salvo saltos.
    ``delimitado`` (CSV/TSV): controles salvo tabulador y saltos,
    que al releer se rechazan o rompen el campo.
    """
    codigo = ord(caracter)
    if modo == "surrogado":
        return 0xD800 <= codigo <= 0xDFFF
    if modo == "delimitado":
        return caracter not in "\t\n\r" and (
            codigo < 0x20 or codigo == 0x7F or 0xD800 <= codigo <= 0xDFFF
        )
    if caracter in "\t\n\r":
        return False
    if modo == "pdf":
        return codigo < 0x20 or 0x7F <= codigo <= 0x9F or 0xD800 <= codigo <= 0xDFFF
    if codigo < 0x20 or 0xD800 <= codigo <= 0xDFFF or codigo in (0xFFFE, 0xFFFF):
        return True
    return modo == "html" and 0x7F <= codigo <= 0x9F


def _exigir_sin_controles(
    tabla: "Tabla", formato: str, modo: str, textos_extra: tuple[str, ...] = ()
) -> None:
    """Rechaza en llano una salida con controles que el formato no guarda.

    Antes se sustituían por «�» en XML/ODS/XLSX (pérdida silenciosa),
    el navegador los cambiaba en HTML, SQLite/Avro reventaban con un
    error técnico ante un surrogado y el PDF los pintaba «?». Ahora
    no se descarga nada a medias y se dice dónde sí llega entero.
    """
    columnas = _nombres_tabla(tabla)
    candidatos: list[tuple[str, str]] = [(columna, columna) for columna in columnas]
    candidatos.extend(("el título o el origen", texto) for texto in textos_extra)
    for fila in tabla.filas:
        for columna in columnas:
            valor = fila.get(columna)
            if isinstance(valor, str):
                candidatos.append((columna, valor))
    for columna, texto in candidatos:
        for caracter in texto:
            if _es_control_no_guardable(caracter, modo):
                if modo == "surrogado" or 0xD800 <= ord(caracter) <= 0xDFFF:
                    consejo = (
                        "Corrige ese valor en el lienzo: ningún archivo "
                        "de texto puede guardarlo tal cual."
                    )
                elif formato in ("CSV", "TSV", "JSON", "JSONL", "YAML"):
                    consejo = "Corrige ese valor en el lienzo."
                else:
                    consejo = (
                        "Descarga la salida en JSON, donde llega escapado "
                        "y entero, o corrige ese valor en el lienzo."
                    )
                raise ValueError(
                    f"La columna «{columna}» trae un carácter de control "
                    f"(U+{ord(caracter):04X}) que {formato} no puede guardar "
                    f"tal cual: descargarlo lo cambiaría o lo perdería. "
                    f"{consejo} No se ha descargado nada a medias."
                )


def _texto_xml_valido(texto: str) -> str:
    """Texto tal cual si XML 1.0 lo admite; si no, error en llano.

    Red de seguridad de los escritores XML/ODS/XLSX, que ya revisan
    la tabla entera con ``_exigir_sin_controles`` para decir la
    columna: aquí nunca se sustituye por «�» en silencio.
    """
    for caracter in texto:
        if _es_control_no_guardable(caracter, "xml"):
            raise ValueError(
                f"Hay un carácter de control (U+{ord(caracter):04X}) que "
                "este formato no puede guardar tal cual: descargarlo lo "
                "cambiaría o lo perdería. Descarga la salida en JSON, "
                "donde llega escapado y entero, o corrige ese valor en "
                "el lienzo. No se ha descargado nada a medias."
            )
    return texto


def _escape_texto_xml(texto: str) -> str:
    """Escapa texto para XML conservando el retorno de carro.

    Un ``\\r`` literal (solo o en ``\\r\\n``) lo normaliza cualquier
    lector XML a ``\\n``: el dato volvía cambiado. Como referencia
    ``&#xD;`` sí se conserva tal cual al releer.
    """
    return (
        texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\r", "&#xD;")
    )


_DESPOJO_TEXTO_SEGURO = (
    " \t\r\n\v\f\u00a0\ufeff"
    + "".join(chr(c) for c in range(0x20))
    + "".join(chr(c) for c in range(0x7F, 0xA0))
    + "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)
_INICIOS_FORMULA_O_DESPOJO = frozenset(
    _DESPOJO_TEXTO_SEGURO + "=+-@|%")


def _texto_seguro_hoja(texto: str) -> str:
    """Neutraliza un texto que Excel/LibreOffice ejecutarían como fórmula.

    Una celda de texto que empieza por =, +, - o @ (o por tabulador o
    retorno) se ejecuta al abrir el CSV/TSV en una hoja de cálculo; con
    HYPERLINK o comandos externos es la inyección clásica al compartir el
    archivo. Se antepone un apóstrofo, que la hoja muestra como texto.

    Args:
        texto: valor de celda ya convertido a texto.

    Returns:
        El texto tal cual, o con apóstrofo inicial si parecía fórmula.
    """
    # La cadena de despojo es constante (no
    # se reconstruye por celda) y un texto cuyo primer carácter
    # no es de fórmula ni despojable sale tal cual sin regex:
    # el despojado empezaría por ese mismo carácter.
    if texto and texto[0] not in _INICIOS_FORMULA_O_DESPOJO:
        return texto
    despojado = texto.lstrip(_DESPOJO_TEXTO_SEGURO)
    # Un número negativo legítimo («-123,45») no es una fórmula: sale
    # sin apóstrofo, que era el artefacto visto en los entornos.
    # También con miles en español («-1.500,00», «-1.234.567,89»):
    # sin admitirlos, el negativo grande salía como texto con
    # apóstrofo y en la hoja dejaba de sumar. El texto que sí puede
    # ejecutarse («-2+3», «=HYPERLINK…») se sigue neutralizando igual.
    if re.fullmatch(
        r"-?(\d{1,3}(\.\d{3})+(,\d+)?|\d+([.,]\d+)?)(\s*%)?", despojado
    ):
        return texto
    # Una duración negativa («-1h 30min», «-1:30») tampoco es una
    # fórmula: con apóstrofo dejaba de encajar como duración al releer.
    if re.fullmatch(r"-\d+h \d+min( \d+s)?|-\d+:\d{2}(:\d{2})?", despojado):
        return texto
    if despojado[:1] in ("=", "+", "-", "@", "|", "%"):
        return "'" + texto
    return texto


def _valor_visible_tipo(valor: Valor, tipo: str = "") -> str:
    """Texto visible según el tipo: porcentaje lleva su signo.

    Una columna porcentaje guarda puntos porcentuales (28,5) y en
    pantalla, CSV, HTML, XML y PDF se lee «28,5 %», con coma decimal
    y el valor exacto guardado. El resto sale fiel como siempre.
    """
    if tipo == "porcentaje" and isinstance(valor, int | float) and not isinstance(valor, bool):
        if isinstance(valor, float) and not math.isfinite(valor):
            return _valor_texto(valor)
        return repr(_numero_limpio(valor)).replace(".", ",") + " %"
    if tipo == "duracion" and isinstance(valor, int | float) and not isinstance(valor, bool):
        if isinstance(valor, float) and not math.isfinite(valor):
            return _valor_texto(valor)
        # «7h 30min», no «7:30»: en CSV/TSV/XML/HTML no hay tipo de
        # celda y «7:30» se redetectaba como hora del día al volver a
        # subir el archivo.
        return _texto_duracion(valor)
    return _valor_texto(valor)


def _texto_numero_csv(texto: str, decimal: str) -> str | None:
    """Texto número reescrito con el decimal elegido, o ``None``.

    Solo para texto guardado en columna número/entero/porcentaje:
    «1.234,56» sale «1234.56» con punto (sin miles y sin comillas
    que lo vuelvan texto fuera) y «20.00» sale «20,00» con coma,
    conservando su escala. Con más de 10 decimales se presenta sin
    la cola binaria, como el número guardado como tal.
    """
    from etlmaster.dominio.tipos import decimal_desde_texto

    limpio = texto.strip()
    if not re.fullmatch(r"[+-]?[\d., ]+", limpio):
        return None
    exacto = decimal_desde_texto(limpio)
    if exacto is None:
        return None
    if -exacto.as_tuple().exponent > 10:
        texto_numero = repr(_numero_limpio(float(exacto)))
    else:
        texto_numero = format(exacto, "f")
    return texto_numero.replace(".", ",") if decimal == "coma" else texto_numero


def _valor_csv(valor: Valor, tipo: str = "", decimal: str = "coma") -> str:
    """Valor de celda para el CSV con el decimal elegido.

    Con coma, como guarda Excel en español (columnas con punto y
    coma): 140.75 → «140,75». Con punto, como esperan los
    programas que leen decimales con punto (columnas con coma):
    140.75 → «140.75». Sin separador de miles en ninguno, para
    que ningún signo haga dos trabajos al reabrir. Un texto en
    columna de texto sale tal cual en los dos, porque no se
    limpia nada al escribir.

    Args:
        valor: valor de la celda.
        tipo: tipo de la columna en el esquema guardado.
        decimal: «coma» o «punto».

    Returns:
        Texto listo para el CSV de esa elección.
    """
    signo = "," if decimal == "coma" else "."
    if tipo == "duracion":
        return _valor_visible_tipo(valor, tipo)
    if tipo == "porcentaje":
        if isinstance(valor, str):
            sin_signo = valor.strip().removesuffix("%").strip()
            numero = _texto_numero_csv(sin_signo, decimal)
            if numero is not None and "%" in valor:
                return numero + " %"
            return _valor_visible_tipo(valor, tipo)
        if isinstance(valor, Decimal) and valor.is_finite():
            return format(valor, "f").replace(".", signo) + " %"
        if isinstance(valor, int | float) and not isinstance(valor, bool):
            if isinstance(valor, float) and not math.isfinite(valor):
                return _valor_texto(valor)
            return repr(_numero_limpio(valor)).replace(".", signo) + " %"
        return _valor_visible_tipo(valor, tipo)
    if isinstance(valor, bool) or valor is None:
        return _valor_texto(valor)
    if isinstance(valor, float) and math.isfinite(valor):
        return repr(_numero_limpio(valor)).replace(".", signo)
    if isinstance(valor, Decimal) and valor.is_finite():
        return format(valor, "f").replace(".", signo)
    if isinstance(valor, str) and tipo in ("entero", "numero"):
        if decimal == "coma" and not re.fullmatch(
                r"-?\d+\.\d+", valor.strip()):
            # Con coma, el texto ya español («45,99», «1.234,56»)
            # sale tal cual, como siempre: Excel en español lo
            # lee como número y no se toca lo guardado.
            return _valor_texto(valor)
        numero = _texto_numero_csv(valor, decimal)
        if numero is not None:
            return numero
    return _valor_texto(valor)


def _valor_csv_espanol(valor: Valor, tipo: str = "") -> str:
    """Valor de celda para el CSV español: decimal con coma.

    Lo usan la tabla HTML y el CSV con coma de siempre; ver
    ``_valor_csv``.
    """
    return _valor_csv(valor, tipo, "coma")


def _escritor_delimitado(salida: io.StringIO, delimitador: str):
    """Escritor CSV/TSV que entrecomilla campos con espacio inicial.

    Al leer, un espacio tras el separador se toma como formato y se
    quita; si el dato empieza de verdad por espacio y sale sin
    comillas, al volver a subir el archivo se pierde ese espacio.
    Entrecomillar solo las filas afectadas conserva el dato y deja
    el resto del archivo como siempre.

    La cabecera, si la línea entera es «sep=;» (o «sep=,», «sep=|»,
    «sep=<tabulador>»), también va entrecomillada: sin comillas, al
    releerla se tomaría por la directiva de Excel que fija el
    separador y la columna desaparecería. Con más columnas la línea
    ya no es la directiva y no se entrecomilla de más.
    """
    normal = csv.writer(salida, delimiter=delimitador, lineterminator="\r\n")
    todo = csv.writer(salida, delimiter=delimitador, lineterminator="\r\n", quoting=csv.QUOTE_ALL)
    primera = True

    def escribir_fila(campos: list[str]) -> None:
        nonlocal primera
        es_cabecera_sep = primera and bool(
            re.fullmatch(r"sep=[,;|\t]", delimitador.join(campos), re.IGNORECASE)
        )
        primera = False
        if es_cabecera_sep or any(campo.startswith(" ") for campo in campos[1:]):
            todo.writerow(campos)
        else:
            normal.writerow(campos)

    return escribir_fila


def escribir_csv(tabla: "Tabla", decimal: str = "coma") -> bytes:
    """Escribe una tabla como CSV UTF-8 con BOM, con el decimal elegido.

    Con coma (como siempre): separador punto y coma y coma
    decimal, como guarda Excel en español, para abrirse en
    columnas sin asistente. Con punto: separador coma y punto
    decimal, como esperan los programas que leen decimales con
    punto. Solo esas dos combinaciones se generan: columnas y
    decimal nunca comparten la coma. La lectura de ETLMaster
    detecta el separador, así que los dos archivos se pueden
    volver a subir tal cual.

    Args:
        tabla: tabla a exportar.
        decimal: «coma» o «punto».

    Returns:
        Bytes del CSV con cabecera y una fila por registro.

    Raises:
        ValueError: si el decimal no es coma ni punto, en llano.
    """
    if decimal not in ("coma", "punto"):
        raise ValueError(
            "Los decimales del CSV tienen que ir con coma o con "
            "punto: elige una de las dos. No se ha descargado nada.")
    _exigir_sin_controles(tabla, "CSV", "delimitado")
    columnas = _nombres_tabla(tabla)
    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    salida = io.StringIO(newline="")
    escribir_fila = _escritor_delimitado(
        salida, ";" if decimal == "coma" else ",")
    escribir_fila([_texto_seguro_hoja(columna) for columna in columnas])
    for fila in tabla.filas:
        escribir_fila(
            [
                _texto_seguro_hoja(
                    _valor_csv(fila.get(columna), tipos.get(columna, ""), decimal))
                for columna in columnas
            ]
        )
    return salida.getvalue().encode("utf-8-sig")


def _exigir_filas_para_descargar(tabla: "Tabla", formato: str) -> None:
    """Rechaza descargar sin filas en formatos que perderían columnas.

    JSON/JSONL/YAML/XML sin filas salen ``[]``/vacíos: las columnas se
    pierden y al releer el archivo se rechaza por no traer filas. Mejor
    decirlo en llano al descargar y ofrecer formatos que sí conservan
    la cabecera (CSV, HTML, Excel).
    """
    if not tabla.filas:
        raise ValueError(
            f"La tabla está sin filas y en {formato} se perderían las "
            "columnas: el archivo saldría vacío y no se podría volver "
            "a cargar. Descárgala en CSV, HTML o Excel, que conservan "
            "la cabecera aunque no haya filas."
        )


def escribir_json(tabla: "Tabla") -> bytes:
    """Escribe una tabla como JSON: lista de objetos, valores tal cual.

    En columna tipada numero, «265.5» guardado como texto sale número
    JSON, igual que en Excel: si no, quien lo lee recibe texto donde la
    columna dice número. En columna texto sale tal cual.

    Args:
        tabla: tabla a exportar.

    Returns:
        Bytes del JSON en UTF-8, con sangría de 2 espacios.
    """
    _exigir_filas_para_descargar(tabla, "JSON")
    _exigir_sin_controles(tabla, "JSON", "surrogado")
    columnas = _nombres_tabla(tabla)

    tipos = {columna.nombre: columna.tipo for columna in tabla.columnas}
    datos = [
        {columna: _valor_salida_maquina(fila.get(columna), tipos.get(columna, ""))
         for columna in columnas}
        for fila in tabla.filas
    ]
    return json.dumps(datos, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


def _numero_tipado(valor: Valor, tipo: str) -> int | float | None:
    """Número de un valor según el tipo declarado, o None si no encaja.

    En una columna tipada «1.234,56», «28,5 %» o «7:30» (duración)
    son el valor, no texto: al salir a XLSX/ODS van como celda
    operable. En columna texto no se toca nada (fiel tal cual).
    """
    if tipo not in ("entero", "numero", "porcentaje", "duracion"):
        return None
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, int | float):
        # Un entero enorme es finito tal cual: math.isfinite lo pasaba
        # por float y desbordaba con un error técnico en inglés.
        return valor if isinstance(valor, int) or math.isfinite(valor) else None
    if isinstance(valor, str):
        # El texto con marca española («1.234,56», «28,5 %»,
        # «7:30») se vuelve celda operable. En columna numero
        # también el decimal llano («120.50», «85»): si no, la
        # misma columna salía mezclada en Excel —«45,99» número
        # y «120.50» texto— y la suma se dejaba fuera casi todo.
        # En columna texto no se toca nada.
        texto = valor.strip()
        if tipo == "duracion":
            marcado = ":" in texto
        elif tipo == "porcentaje":
            marcado = "," in texto or "%" in texto
        elif tipo == "entero":
            marcado = texto.lstrip("+-").isdigit() and not (
                len(texto.lstrip("+-")) > 1 and texto.lstrip("+-").startswith("0")
            )
        else:  # numero
            marcado = (
                "," in texto
                or texto.count(".") > 1
                or re.fullmatch(r"[+-]?\d+(?:\.\d+)?", texto) is not None
            )
        if not marcado:
            return None
    from etlmaster.dominio.tipos import convertir

    try:
        convertido = convertir(valor, tipo)
    except ValueError:
        return None
    return convertido if isinstance(convertido, int | float) else None


def _exigir_entero_cabe_en_doble(tabla: "Tabla", formato: str) -> None:
    """Rechaza un entero >2^53 en numero/porcentaje/duracion.

    Esas columnas salen como número de doble precisión (double en
    Avro, celda numérica en ODS): 9007199254740993 se guardaría
    cambiado en la última cifra (…992) sin decir nada. En columna
    entero sí cabe exacto (long en Avro, entero escrito en ODS).
    """
    for columna in tabla.columnas:
        if columna.tipo not in ("numero", "porcentaje", "duracion"):
            continue
        for fila in tabla.filas:
            valor = fila.get(columna.nombre)
            numero = _numero_tipado(valor, columna.tipo)
            if isinstance(numero, int) and abs(numero) > 2**53:
                raise ValueError(
                    f"La columna «{columna.nombre}» trae un número entero "
                    f"demasiado grande para {formato} (más de 15 dígitos): "
                    "en una columna de número, porcentaje o duración se "
                    "guardaría cambiado en la última cifra sin avisar. "
                    "Descarga la salida en CSV o JSON, donde sale entero, "
                    "o pasa la columna a entero si es un conteo o un "
                    "código; no se ha descargado nada a medias."
                )


def _fecha_excel(valor: Valor, tipo: str) -> tuple[Any, str] | None:
    """Valor fecha/hora real para Excel/Calc según tipo, o None si no encaja."""
    if isinstance(valor, str) and tipo in ("fecha", "fecha_hora", "hora"):
        # «05/02/2026» o «7:30» en columna tipada son la fecha/hora,
        # no texto: se interpretan como en el resto de la app.
        from etlmaster.dominio.tipos import convertir

        try:
            valor = convertir(valor, tipo)  # type: ignore[assignment]
        except ValueError:
            return None
    try:
        if tipo == "fecha":
            fecha = (
                valor
                if isinstance(valor, date) and not isinstance(valor, datetime)
                else date.fromisoformat(str(valor))
            )
            return fecha, "yyyy-mm-dd"
        if tipo == "fecha_hora":
            momento = (
                valor
                if isinstance(valor, datetime)
                else datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
            )
            if momento.tzinfo is not None:
                # Excel/Calc no guardan zona en la celda: quitarla
                # cambiaba el instante en silencio. Sale como texto
                # ISO entero, con su zona, y al releerlo se reconoce.
                return None
            return momento, "yyyy-mm-dd hh:mm:ss"
        if tipo == "hora":
            hora = valor if isinstance(valor, time) else time.fromisoformat(str(valor))
            if hora.tzinfo is not None:
                return None
            return hora, "hh:mm:ss"
    except (ValueError, TypeError):
        return None
    return None


def _xlsx_con_cr_preservado(datos: bytes) -> bytes:
    """Reescribe el XLSX escapando ``\\r`` como ``&#xD;`` en su XML.

    openpyxl deja el retorno de carro literal en el texto de la
    celda y cualquier lector XML lo normaliza a ``\\n``: el dato
    volvía cambiado. Como referencia de carácter se conserva.
    Sin ningún ``\\r`` en el XML, el libro sale tal cual lo generó
    openpyxl, sin reempaquetar.
    """
    with zipfile.ZipFile(io.BytesIO(datos)) as libro:
        entradas = [(info, libro.read(info.filename)) for info in libro.infolist()]
    if not any(
        info.filename.endswith((".xml", ".rels")) and b"\r" in contenido
        for info, contenido in entradas
    ):
        return datos
    destino = io.BytesIO()
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as libro:
        for info, contenido in entradas:
            if info.filename.endswith((".xml", ".rels")):
                contenido = contenido.replace(b"\r", b"&#xD;")
            nueva = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            nueva.compress_type = info.compress_type
            nueva.external_attr = info.external_attr
            nueva.internal_attr = info.internal_attr
            nueva.create_system = info.create_system
            libro.writestr(nueva, contenido)
    return destino.getvalue()


def _valor_salida_maquina(valor: Valor, tipo: str = "") -> Valor:
    """Valor para JSON/JSONL/YAML; no finito como texto fiel.

    Los float se presentan sin ruido binario (ver ``_numero_limpio``).
    En columna tipada numero/entero, el texto decimal sale número,
    como en Excel; en columna texto, tal cual.
    """
    if isinstance(valor, float) and not math.isfinite(valor):
        return str(valor)
    if isinstance(valor, float):
        return _numero_limpio(valor)
    numero = _numero_tipado(valor, tipo)
    return numero if numero is not None else valor
