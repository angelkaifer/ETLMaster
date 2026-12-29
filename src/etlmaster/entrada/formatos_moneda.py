"""Formatos: moneda, enlaces, comentarios y valores de hoja."""


import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any

from .formatos_comun import Valor, _numero_limpio, _valor_celda


def _valor_json(valor: Any) -> Valor:
    """Deja un valor JSON como valor de celda en bruto.

    Args:
        valor: valor leído de un objeto JSON.

    Returns:
        El valor tal cual si es escalar; un objeto o lista anidados se
        conservan como texto JSON para no perder la información.
    """
    return _valor_celda(valor)


def _lineas_solo_salto(texto: str) -> list[str]:
    """Líneas partidas solo por ``\\n`` y ``\\r\\n``, como manda el formato.

    ``str.splitlines`` también parte por U+2028, U+2029 y U+0085
    (y por un ``\\r`` suelto): en JSONL y en ancho fijo esos
    caracteres pueden ser dato dentro del valor o del campo, y
    partir por ellos rompía la fila o inventaba otra. Un salto
    final no crea una línea en blanco extra, igual que splitlines.
    """
    if not texto:
        return []
    lineas = re.split(r"\r\n|\n", texto)
    if texto.endswith("\n"):
        lineas.pop()
    return lineas


def _texto_duracion(minutos: int | float) -> str:
    """Duración en minutos como «7h 30min», que se detecta duración.

    «7:30» a secas se detectaría como hora del día y la duración se
    perdería al releer el archivo; con «h/min» (y «s» si hay segundos)
    llega como duración, igual que el porcentaje llega «28,5 %».
    La descomposición es exacta (``partes_duracion``): una duración
    enorme sale con sus cifras, no con las que inventaba el float.
    """
    from etlmaster.dominio.tipos import partes_duracion

    signo, horas, minutos_resto, segundos = partes_duracion(minutos)
    base = f"{signo}{horas}h {minutos_resto}min"
    if segundos:
        texto_segundos = f"{segundos:.6f}".rstrip("0").rstrip(".")
        base += f" {texto_segundos}s"
    return base


_SIMBOLOS_MONEDA_LLEGADA = {"€": "EUR", "$": "USD", "£": "GBP", "¥": "JPY", "₹": "INR", "₽": "RUB"}
_CODIGOS_MONEDA_LLEGADA = frozenset(
    [
        "EUR",
        "USD",
        "GBP",
        "JPY",
        "CHF",
        "MXN",
        "ARS",
        "COP",
        "CLP",
        "PEN",
        "BRL",
        "CAD",
        "AUD",
        "CNY",
        "INR",
        "RUB",
        "KRW",
        "TRY",
        "ZAR",
        "PLN",
        "SEK",
        "NOK",
        "DKK",
        "CZK",
        "HUF",
        "RON",
        "BGN",
        "ILS",
        "AED",
        "SAR",
        "QAR",
        "KWD",
    ]
)


def _clave_moneda(etiqueta: str) -> str:
    """Clave comparable de una moneda («€» y «EUR» son la misma)."""
    return _SIMBOLOS_MONEDA_LLEGADA.get(etiqueta, etiqueta.upper())


def _texto_importe_moneda(
    valor: int | float | Decimal,
    etiqueta: str,
    decimales: int = 2,
    decimales_minimos: int | None = None,
) -> str:
    """Importe con su moneda escrita en español («1.234,56 €»).

    Así la moneda no se pierde al llegar (antes un importe en dólares
    llegaba como número a secas y se sumaba con euros sin señal) y el
    tipo número lo sigue entendiendo, adorno incluido. Los decimales
    del formato mandan como mínimo, pero la precisión real del valor
    no se redondea en silencio: un importe ODS de 1,234 € o un XLSX
    «#,##0.## €» de 1,234 llega con sus tres decimales, no 1,23.
    """
    numero = Decimal(str(valor))
    necesarios = max(0, -numero.as_tuple().exponent) if numero.is_finite() else 0
    finales = max(decimales, necesarios)
    minimos = decimales if decimales_minimos is None else decimales_minimos
    texto = f"{numero:,.{finales}f}"
    if "." in texto and finales > minimos:
        entero, fraccion = texto.split(".")
        fraccion = fraccion.rstrip("0")
        if len(fraccion) < minimos:
            fraccion = fraccion.ljust(minimos, "0")
        texto = entero + ("." + fraccion if fraccion else "")
    texto = texto.replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return f"{texto} {etiqueta}"


def _secciones_formato(formato: str) -> list[str]:
    """Secciones de un formato Excel separadas por «;» de verdad.

    Un «;» dentro de comillas, escapado o en un corchete es literal,
    no separa la sección de positivos de la de negativos.
    """
    secciones: list[str] = []
    actual: list[str] = []
    en_comillas = False
    en_corchete = False
    indice = 0
    while indice < len(formato):
        caracter = formato[indice]
        if caracter == "\\" and indice + 1 < len(formato):
            actual.append(formato[indice : indice + 2])
            indice += 2
            continue
        if caracter == '"':
            en_comillas = not en_comillas
        elif not en_comillas and caracter == "[":
            en_corchete = True
        elif not en_comillas and caracter == "]":
            en_corchete = False
        if caracter == ";" and not en_comillas and not en_corchete:
            secciones.append("".join(actual))
            actual = []
        else:
            actual.append(caracter)
        indice += 1
    secciones.append("".join(actual))
    return secciones


def _moneda_en_seccion(seccion: str) -> tuple[str, int, int] | None:
    """Moneda y decimales (máximo, mínimo) de una sección, o None.

    «#,##0.##» admite hasta dos decimales y ninguno obligatorio;
    «#,##0.0#», uno obligatorio y otro opcional. Contar solo los
    ceros tras el punto convertía 1,2 € en «1 €».
    """
    sin_corchetes = re.sub(r"\[[^\]]*\]", "", seccion)
    patron = re.sub(r'"[^"]*"|\\.', "", sin_corchetes)
    decimales_max = decimales_min = 0
    coincidencia = re.search(r"\.(0+[#?]*|[#?]+)", patron)
    if coincidencia:
        decimales_max = len(coincidencia.group(1))
        decimales_min = coincidencia.group(1).count("0")
    elif not re.search(r"[0#?]", patron):
        return None
    corchete = re.search(r"\[\$([^\]\-]*)?(?:-[^\]]*)?\]", seccion)
    if corchete:
        dentro = (corchete.group(1) or "").strip()
        if dentro in _SIMBOLOS_MONEDA_LLEGADA:
            return dentro, decimales_max, decimales_min
        if dentro.upper() in _CODIGOS_MONEDA_LLEGADA:
            return (
                ("€" if dentro.upper() == "EUR" else dentro.upper()),
                decimales_max,
                decimales_min,
            )
        if not dentro:
            return "$", decimales_max, decimales_min
    for simbolo in _SIMBOLOS_MONEDA_LLEGADA:
        if simbolo in seccion:
            return simbolo, decimales_max, decimales_min
    codigo = re.search(
        r"\b(" + "|".join(sorted(_CODIGOS_MONEDA_LLEGADA)) + r")\b", seccion, re.IGNORECASE
    )
    if codigo:
        etiqueta = codigo.group(1).upper()
        return ("€" if etiqueta == "EUR" else etiqueta), decimales_max, decimales_min
    return None


def _decimales_seccion(seccion: str) -> tuple[int, int]:
    """Decimales (máximo, mínimo) que declara una sección numérica."""
    patron = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", seccion)
    coincidencia = re.search(r"\.(0+[#?]*|[#?]+)", patron)
    if not coincidencia:
        return 0, 0
    return len(coincidencia.group(1)), coincidencia.group(1).count("0")


def _moneda_de_formato(
    formato: str, valor: int | float | Decimal | None = None
) -> tuple[str, int, int] | None:
    """Moneda y decimales de un formato numérico de Excel, o None.

    Reconoce «#,##0.00 €», «#,##0.## €», «[$$-409]#,##0.00»,
    «[$€-x-euro]», contable «_($* #,##0.00_)» y códigos
    («#,##0.00 USD»). Con secciones («positivo;negativo;cero») manda
    la que toca según el signo del valor: antes un negativo con
    formato «… €;-… $» llegaba en euros y con los decimales del
    positivo. Si la moneda solo está en otra sección (contable que
    la escribe solo en negativos), se toma de ahí sin perderla.
    """
    if not formato:
        return None
    secciones = _secciones_formato(formato)
    monedas = [_moneda_en_seccion(seccion) for seccion in secciones]
    if not any(monedas):
        return None
    # Secciones con condición («[>=1000]…;[<0]…;resto»): la primera
    # cuya condición cumple el valor; sin valor, la primera moneda.
    condiciones = [
        re.match(r"\s*\[(>=|<=|<>|>|<|=)\s*(-?[\d.,]+)\]", seccion) for seccion in secciones
    ]
    elegida: int | None = None
    if any(condiciones):
        if valor is not None:
            numero = float(valor)
            for indice, condicion in enumerate(condiciones):
                if condicion is None:
                    elegida = indice
                    break
                operador, limite = condicion.groups()
                limite_numero = float(limite.replace(",", "."))
                cumple = {
                    ">=": numero >= limite_numero,
                    "<=": numero <= limite_numero,
                    "<>": numero != limite_numero,
                    ">": numero > limite_numero,
                    "<": numero < limite_numero,
                    "=": numero == limite_numero,
                }[operador]
                if cumple:
                    elegida = indice
                    break
        if elegida is None:
            elegida = next(i for i, moneda in enumerate(monedas) if moneda)
    elif valor is None or len(secciones) == 1:
        elegida = 0
    elif float(valor) < 0:
        elegida = 1 if len(secciones) > 1 else 0
    elif float(valor) == 0 and len(secciones) > 2:
        elegida = 2
    else:
        elegida = 0
    moneda = monedas[elegida]
    if moneda is not None:
        return moneda
    # La sección que toca no nombra moneda, pero otra sí: la moneda
    # es del formato entero y los decimales, de la sección que toca.
    otra = next(moneda for moneda in monedas if moneda)
    decimales_max, decimales_min = _decimales_seccion(secciones[elegida])
    return otra[0], decimales_max, decimales_min


def _con_enlace_y_comentario(valor: Valor, enlaces: list[str], comentarios: list[str]) -> Valor:
    """Valor con su enlace y su comentario escritos, sin perderlos.

    El enlace llega junto al texto («Ver factura (https://…)») o solo
    si la celda estaba vacía; el comentario, al final como
    «[Comentario: Ana: Revisar IVA]». Sin enlace ni comentario, el
    valor llega tal cual, con su tipo.
    """
    if not enlaces and not comentarios:
        return valor
    if valor is None:
        texto = ""
    elif isinstance(valor, bool):
        texto = "sí" if valor else "no"
    else:
        texto = str(valor)
    if enlaces and texto.strip():
        # Sangría del XML alrededor del enlace no es dato.
        texto = texto.strip()
    for enlace in enlaces:
        if enlace and enlace != texto.strip() and enlace not in texto:
            texto = f"{texto} ({enlace})" if texto.strip() else enlace
    for comentario in comentarios:
        if comentario.strip():
            texto = (
                f"{texto}\n[Comentario: {comentario.strip()}]"
                if texto.strip()
                else (f"[Comentario: {comentario.strip()}]")
            )
    return texto


def _aviso_ocultas(
    filas: int = 0, columnas: int = 0, celdas: int = 0, hoja: bool = False
) -> str | None:
    """Aviso en llano de lo oculto que ha llegado igual, con cuentas."""
    partes = []
    if hoja:
        partes.append("la hoja entera oculta")
    if filas:
        partes.append(f"{filas} {'fila oculta' if filas == 1 else 'filas ocultas'}")
    if columnas:
        partes.append(f"{columnas} {'columna oculta' if columnas == 1 else 'columnas ocultas'}")
    if celdas:
        partes.append(f"{celdas} {'celda oculta' if celdas == 1 else 'celdas ocultas'}")
    if not partes:
        return None
    return (
        "Hay " + ", ".join(partes) + " en el archivo: han llegado igual "
        "que lo visible, porque en bruto no se descarta nada por estar "
        "oculto. Si era información que no debía contar, quítala antes "
        "de sumar."
    )


def _avisos_enlace_comentario_moneda(
    avisos: list[str], enlaces: int, comentarios: int, monedas: dict[str, int]
) -> None:
    """Avisos en llano de enlace/comentario/moneda que han llegado."""
    if enlaces:
        avisos.append(
            f"Hay {enlaces} {'enlace' if enlaces == 1 else 'enlaces'} en las "
            "celdas: la dirección ha llegado junto al texto de la celda, "
            "entre paréntesis, para no perderla."
        )
    if comentarios:
        avisos.append(
            f"Hay {comentarios} {'comentario' if comentarios == 1 else 'comentarios'} "
            "en las celdas: ha llegado al final del texto de su celda, "
            "como «[Comentario: …]», para no perderlo."
            if comentarios == 1
            else f"Hay {comentarios} comentarios en las celdas: han llegado "
            "al final del texto de su celda, como «[Comentario: …]», "
            "para no perderlos."
        )
    if monedas:
        total = sum(monedas.values())
        etiquetas = ", ".join(sorted(monedas))
        if len(monedas) == 1:
            avisos.append(
                f"Hay {total} {'importe' if total == 1 else 'importes'} con "
                f"moneda ({etiquetas}): "
                + (
                    "ha llegado escrito con su moneda, para que no se "
                    "confunda con un número a secas."
                    if total == 1
                    else "han llegado escritos con su moneda, para que no se "
                    "confundan con un número a secas."
                )
            )
        else:
            avisos.append(
                f"Hay {total} importes con monedas distintas ({etiquetas}): "
                "cada importe lleva su moneda escrita; no los sumes entre "
                "sí sin convertirlos antes a una misma moneda."
            )


def _valor_xlsx(valor: Any, formato: str = "") -> Valor:
    """Deja un valor de celda XLSX como valor en bruto.

    Args:
        valor: valor leído con openpyxl.
        formato: formato numérico de la celda; distingue una fecha sin hora
            (que Excel guarda como medianoche) de una fecha con hora, y
            una duración («[h]:mm», que openpyxl entrega como
            ``timedelta``) de una hora del día.

    Returns:
        Fechas y horas como texto ISO, duraciones como «7h 30min»; el
        resto, tal cual.
    """
    if isinstance(valor, timedelta):
        # Duración de Excel: str(timedelta) daba «1 day, 1:00:00» y se
        # detectaba como texto, perdiendo las horas.
        return _texto_duracion(valor.total_seconds() / 60)
    if (
        isinstance(valor, datetime | time)
        and (moneda := _moneda_de_formato(formato or "")) is not None
    ):
        # Moneda con código sin comillas («#,##0.00 USD»): las letras
        # del código (d, h, y, s) hacen que openpyxl crea que es una
        # fecha y entregue un datetime de 1903. El importe es el
        # número de serie de Excel de ese momento, no una fecha.
        if isinstance(valor, datetime):
            from openpyxl.utils.datetime import to_excel

            numero = float(to_excel(valor))
        else:
            numero = (
                valor.hour * 3600 + valor.minute * 60 + valor.second + valor.microsecond / 1e6
            ) / 86400
        return _texto_importe_moneda(numero, moneda[0], moneda[1], moneda[2])
    if (
        isinstance(valor, int | float)
        and not isinstance(valor, bool)
        and re.search(r"\[[hms]\]", re.sub(r'"[^"]*"|\\.[^\\]]', "", formato or "").lower())
    ):
        # Formato transcurrido [h]/[m]/[s] con el valor como fracción
        # de día, sin convertir a timedelta por openpyxl.
        return _texto_duracion(float(valor) * 1440)
    if isinstance(valor, datetime):
        formato_limpio = re.sub(r'"[^"]*"|\[[^\]]*\]', "", formato or "").lower()
        sin_hora = valor.time() == time(0, 0) and not re.search(r"[hs]", formato_limpio)
        return valor.date().isoformat() if sin_hora else valor.isoformat()
    if isinstance(valor, (date, time)):
        return valor.isoformat()
    if (
        isinstance(valor, int | float)
        and not isinstance(valor, bool)
        and "%" in re.sub(r'"[^"]*"|\\.', "", formato or "")
    ):
        # Celda porcentaje de Excel: guarda la fracción (0,285) y enseña
        # 28,5 %. Llega como texto «28,5 %» para que se detecte como
        # porcentaje y no como el número 0,285.
        puntos = _numero_limpio(float(valor) * 100)
        if isinstance(puntos, float) and puntos.is_integer():
            puntos = int(puntos)
        return repr(puntos).replace(".", ",") + " %"
    if (
        isinstance(valor, int | float)
        and not isinstance(valor, bool)
        and (moneda := _moneda_de_formato(formato or "", valor)) is not None
    ):
        # Importe con moneda de Excel: llega escrito con su moneda
        # («1.234,56 €», «20,00 $»), como el porcentaje llega «28,5 %».
        return _texto_importe_moneda(valor, moneda[0], moneda[1], moneda[2])
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    return str(valor)


