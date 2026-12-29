"""Formatos: Excel XLSX y XML."""


import io
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, time
from typing import Any

from .formatos_comun import (
    MAX_COLUMNAS,
    MAX_FILAS,
    EleccionNecesariaError,
    Valor,
    _aviso_columnas_vacias_finales,
    _aviso_filas_vacias_finales,
    _avisos_contador,
    _clave_atributo,
    _clave_libre,
    _claves_hijos_xml,
    _comprobar_paquete_zip,
    _detectar_cabecera,
    _dict_xml,
    _error_eleccion_ausente,
    _error_lectura,
    _filas_desde_objetos,
    _nombre_local,
    _nombres_unicos,
    _raiz_xml,
    _recortar_columnas_vacias_finales,
    _texto_xml,
)
from .formatos_moneda import (
    _aviso_ocultas,
    _avisos_enlace_comentario_moneda,
    _clave_moneda,
    _con_enlace_y_comentario,
    _moneda_de_formato,
    _valor_xlsx,
)
from .formatos_sectores import _leer_sepa, _tipo_sepa


def _hoja_elegida(nombre: str, hojas: list[str], opciones: dict | None) -> tuple[int, list[str]]:
    """Índice de hoja a cargar; varias hojas piden elegir, como promete la ayuda."""
    elegida = (opciones or {}).get("hoja_excel")
    if elegida is not None:
        if elegida not in hojas:
            raise _error_eleccion_ausente(
                nombre,
                f"el libro no trae una hoja llamada «{elegida}»; las que "
                f"trae son: {', '.join('«' + h + '»' for h in hojas)}. "
                "No se ha cargado nada.",
            )
        return hojas.index(elegida), [f"Se ha cargado la hoja «{elegida}» del libro."]
    if len(hojas) > 1:
        raise EleccionNecesariaError(
            f"No se ha podido leer el archivo «{nombre}»: el libro trae "
            f"{len(hojas)} hojas ({', '.join('«' + h + '»' for h in hojas)}) "
            "y hay que elegir cuáles cargar. No se ha cargado nada.",
            {
                "tipo": "hoja",
                "titulo": "El libro trae varias hojas: elige cuáles cargar",
                "opciones": hojas,
            },
        )
    return 0, []


def _xml_primera_hoja_xlsx(contenido: bytes, indice: int = 0) -> bytes | None:
    """XML de la primera hoja dentro del zip, o ``None`` si no se sabe.

    Se lee el XML directamente en vez de reabrir el libro entero con
    openpyxl: en un libro de 50.000 filas la segunda pasada costaba
    casi tanto como la lectura, y en modo solo-lectura openpyxl no
    expone las celdas fusionadas.
    """
    ruta = _ruta_hoja_xlsx(contenido, indice)
    if ruta is None:
        return None
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as paquete:
            return paquete.read(ruta)
    except Exception:
        return None


def _ruta_hoja_xlsx(contenido: bytes, indice: int = 0) -> str | None:
    """Ruta de la hoja elegida dentro del zip XLSX, o None si no se sabe."""
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as paquete:
            libro = ET.fromstring(paquete.read("xl/workbook.xml"))
            espacio = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            hojas_xml = libro.findall(".//m:sheets/m:sheet", espacio)
            hoja = hojas_xml[indice] if indice < len(hojas_xml) else None
            if hoja is None:
                return None
            relacion = hoja.get(
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            )
            relaciones = ET.fromstring(paquete.read("xl/_rels/workbook.xml.rels"))
            destino = None
            for entrada in relaciones:
                if entrada.get("Id") == relacion:
                    destino = entrada.get("Target") or ""
                    break
            if not destino:
                return None
            ruta = destino.lstrip("/")
            if not ruta.startswith("xl/"):
                ruta = "xl/" + ruta
            return ruta
    except Exception:
        return None


def _posicion_ref_xlsx(ref: str) -> list[tuple[int, int]]:
    """Posiciones (fila, columna) de una referencia «B3» o rango «B3:C4»."""
    posiciones = []
    partes = ref.replace("$", "").split(":")
    celdas = []
    for parte in partes[:2]:
        coincidencia = re.fullmatch(r"([A-Z]+)(\d+)", parte.strip().upper())
        if not coincidencia:
            return []
        columna = 0
        for letra in coincidencia.group(1):
            columna = columna * 26 + (ord(letra) - ord("A") + 1)
        celdas.append((int(coincidencia.group(2)) - 1, columna - 1))
    if len(celdas) == 1:
        return celdas
    (fila_desde, col_desde), (fila_hasta, col_hasta) = celdas
    if fila_hasta < fila_desde or col_hasta < col_desde:
        return []
    if (fila_hasta - fila_desde + 1) * (col_hasta - col_desde + 1) > 10_000:
        return [celdas[0]]
    for fila in range(fila_desde, fila_hasta + 1):
        for columna in range(col_desde, col_hasta + 1):
            posiciones.append((fila, columna))
    return posiciones


def _extras_xlsx(contenido: bytes, indice: int = 0) -> dict[tuple[int, int], dict]:
    """Enlaces y comentarios por celda de la hoja elegida de un XLSX.

    openpyxl en solo lectura no expone ni el hipervínculo ni el
    comentario, y sin esto se perdían en silencio: «Ver factura»
    llegaba sin su dirección y la nota de la celda desaparecía. Se
    leen del XML de la hoja, sus relaciones y la parte de comentarios
    (clásicos y de hilo), sin ejecutar nada.
    """
    extras: dict[tuple[int, int], dict] = {}

    def anotar(ref: str, clave: str, valor: str) -> None:
        if not valor.strip():
            return
        for posicion in _posicion_ref_xlsx(ref):
            entrada = extras.setdefault(posicion, {"enlaces": [], "comentarios": []})
            if valor not in entrada[clave]:
                entrada[clave].append(valor)

    ruta = _ruta_hoja_xlsx(contenido, indice)
    if ruta is None:
        return extras
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as paquete:
            nombres = set(paquete.namelist())
            hoja_xml = ET.fromstring(paquete.read(ruta))
            carpeta = ruta.rsplit("/", 1)[0] if "/" in ruta else ""
            nombre = ruta.rsplit("/", 1)[-1]
            ruta_rels = f"{carpeta}/_rels/{nombre}.rels"
            relaciones: dict[str, tuple[str, str]] = {}
            if ruta_rels in nombres:
                for entrada in ET.fromstring(paquete.read(ruta_rels)):
                    relaciones[entrada.get("Id") or ""] = (
                        entrada.get("Target") or "",
                        entrada.get("Type") or "",
                    )

            def resolver(destino: str) -> str:
                if destino.startswith("/"):
                    return destino.lstrip("/")
                partes: list[str] = []
                for parte in f"{carpeta}/{destino}".split("/"):
                    if parte in ("", "."):
                        continue
                    if parte == "..":
                        if partes:
                            partes.pop()
                    else:
                        partes.append(parte)
                return "/".join(partes)

            for elemento in hoja_xml.iter():
                etiqueta = _nombre_local(elemento.tag)
                if etiqueta == "hyperlink":
                    relacion = elemento.get(
                        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                    )
                    destino = relaciones.get(relacion or "", ("", ""))[0]
                    if not destino and elemento.get("location"):
                        destino = "#" + (elemento.get("location") or "")
                    anotar(elemento.get("ref") or "", "enlaces", destino)
                elif etiqueta == "c":
                    for hijo in elemento:
                        if _nombre_local(hijo.tag) != "f":
                            continue
                        formula = hijo.text or ""
                        coincidencia = re.match(
                            r'\s*(?:_xlfn\.)?HYPERLINK\s*\(\s*"((?:[^"]|"")*)"',
                            formula,
                            re.IGNORECASE,
                        )
                        if coincidencia:
                            anotar(
                                elemento.get("r") or "",
                                "enlaces",
                                coincidencia.group(1).replace('""', '"'),
                            )
            for destino, tipo in relaciones.values():
                ruta_parte = resolver(destino)
                if ruta_parte not in nombres:
                    continue
                if tipo.endswith("/comments"):
                    raiz = ET.fromstring(paquete.read(ruta_parte))
                    autores = [
                        "".join(autor.itertext())
                        for autor in raiz.iter()
                        if _nombre_local(autor.tag) == "author"
                    ]
                    for comentario in raiz.iter():
                        if _nombre_local(comentario.tag) != "comment":
                            continue
                        texto = "".join(
                            "".join(nodo.itertext())
                            for nodo in comentario.iter()
                            if _nombre_local(nodo.tag) == "t"
                        ).strip()
                        try:
                            autor = autores[int(comentario.get("authorId") or 0)]
                        except (ValueError, IndexError):
                            autor = ""
                        anotar(
                            comentario.get("ref") or "",
                            "comentarios",
                            f"{autor}: {texto}" if autor and texto else texto,
                        )
                elif tipo.endswith("/threadedComments"):
                    raiz = ET.fromstring(paquete.read(ruta_parte))
                    for comentario in raiz.iter():
                        if _nombre_local(comentario.tag) != "threadedComment":
                            continue
                        texto = "".join(
                            "".join(nodo.itertext())
                            for nodo in comentario.iter()
                            if _nombre_local(nodo.tag) == "t"
                        ).strip()
                        anotar(comentario.get("ref") or "", "comentarios", texto)
    except Exception:
        return extras
    return extras


def _contar_formulas_xlsx(contenido: bytes, indice: int = 0) -> int:
    """Cuenta las celdas con fórmula de la primera hoja de un XLSX.

    Ante cualquier duda devuelve 0 (sin aviso), como hacía la pasada
    anterior si fallaba.

    Args:
        contenido: bytes del XLSX tal cual se subió.

    Returns:
        Número de celdas con fórmula en la primera hoja.
    """
    xml_hoja = _xml_primera_hoja_xlsx(contenido, indice)
    if xml_hoja is None:
        return 0
    return len(re.findall(rb"<(?:[\w.-]+:)?f(?:>|\s)", xml_hoja))


def _repetir_fusionadas_xlsx(
    contenido: bytes, filas_crudas: list[list], indice: int = 0
) -> tuple[bool, list[tuple[int, int]]]:
    """Repite el valor de cada celda fusionada en las que cubre.

    Como en el HTML con colspan/rowspan: el valor solo viene en la
    esquina superior izquierda y las cubiertas llegan vacías, así que
    sin esto «Sevilla» fusionada sobre dos filas dejaba la segunda sin
    ciudad en silencio. Solo se rellenan celdas vacías dentro de la
    rejilla ya leída; un valor artesanal en una cubierta no se pisa.

    Returns:
        Si había fusión y el origen de cada celda rellenada, para que
        las cuentas (moneda, enlace, comentario) cuenten lo que de
        verdad llega repetido en la salida, no solo la esquina.
    """
    xml_hoja = _xml_primera_hoja_xlsx(contenido, indice)
    if xml_hoja is None or not filas_crudas:
        return False, []
    ancho = max(len(fila) for fila in filas_crudas)
    abarca = False
    rellenos: list[tuple[int, int]] = []
    for coincidencia in re.finditer(
        rb'<(?:[\w.-]+:)?mergeCell[^>]*\bref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', xml_hoja
    ):
        letras_desde, fila_desde, letras_hasta, fila_hasta = coincidencia.groups()

        def columna(letras: bytes) -> int:
            indice = 0
            for letra in letras:
                indice = indice * 26 + (letra - ord("A") + 1)
            return indice - 1

        col_desde, col_hasta = columna(letras_desde), columna(letras_hasta)
        fil_desde, fil_hasta = int(fila_desde) - 1, int(fila_hasta) - 1
        if col_hasta < col_desde or fil_hasta < fil_desde:
            continue
        if col_hasta == col_desde and fil_hasta == fil_desde:
            continue
        abarca = True
        if fil_desde >= len(filas_crudas) or col_desde >= ancho:
            continue
        origen = filas_crudas[fil_desde]
        valor = origen[col_desde] if col_desde < len(origen) else None
        if valor is None:
            continue
        for indice_fila in range(fil_desde, min(fil_hasta, len(filas_crudas) - 1) + 1):
            fila = filas_crudas[indice_fila]
            if len(fila) < min(col_hasta, ancho - 1) + 1:
                fila.extend([None] * (min(col_hasta, ancho - 1) + 1 - len(fila)))
            for indice_columna in range(col_desde, min(col_hasta, ancho - 1) + 1):
                if fila[indice_columna] is None:
                    fila[indice_columna] = valor
                    rellenos.append((fil_desde, col_desde))
    return abarca, rellenos


def _extension_real_xlsx(contenido: bytes, indice: int = 0) -> tuple[int, int, int, int] | None:
    """Filas/columnas reales según celdas y extensión declarada, o None.

    La etiqueta ``dimension`` del XML miente a veces (generadores que
    escriben A1:A1 con datos detrás, o el rango entero de Excel con
    tres filas): openpyxl en solo lectura se fía de ella y recortaba
    la hoja o la rechazaba por enorme. La extensión se mide sobre las
    referencias de celda y de fusión que de verdad vienen.
    """
    xml_hoja = _xml_primera_hoja_xlsx(contenido, indice)
    if xml_hoja is None:
        return None
    max_fila = max_columna = 0
    fila_declarada = 0
    columna_declarada = 0

    def anotar(letras: bytes, fila: bytes) -> None:
        nonlocal max_fila, max_columna
        columna = 0
        for letra in letras:
            columna = columna * 26 + (letra - ord("A") + 1)
        max_columna = max(max_columna, columna)
        max_fila = max(max_fila, int(fila))

    for letras, fila in re.findall(rb'<(?:[\w.-]+:)?c\s[^>]*\br="([A-Z]+)(\d+)"', xml_hoja):
        anotar(letras, fila)
    for _l1, _f1, letras, fila in re.findall(
        rb'<(?:[\w.-]+:)?mergeCell[^>]*\bref="([A-Z]+)(\d+):([A-Z]+)(\d+)"', xml_hoja
    ):
        anotar(letras, fila)
    # Filas finales vacías que solo existen como <row> sin celdas o en
    # la dimensión declarada: desaparecían mudas. Se anota hasta dónde
    # declara la hoja para avisar de las que no se cargan, sin cargar
    # una dimensión mentirosa enorme.
    for fila in re.findall(rb'<(?:[\w.-]+:)?row\s[^>]*\br="(\d+)"', xml_hoja):
        fila_declarada = max(fila_declarada, int(fila))
    dimension = re.search(
        rb'<(?:[\w.-]+:)?dimension[^>]*\bref="(?:[A-Z]+\d+:)?([A-Z]+)(\d+)"', xml_hoja
    )
    if dimension:
        fila_declarada = max(fila_declarada, int(dimension.group(2)))
        columna = 0
        for letra in dimension.group(1):
            columna = columna * 26 + (letra - ord("A") + 1)
        columna_declarada = max(columna_declarada, columna)
    if not max_fila or not max_columna:
        return None
    return max_fila, max_columna, fila_declarada, columna_declarada


def _ocultas_xlsx(
    contenido: bytes, indice: int, filas_cargadas: int, columnas_cargadas: int
) -> tuple[int, int, bool]:
    """Filas/columnas/hoja ocultas de la hoja elegida, dentro de lo cargado.

    openpyxl en solo lectura no lo dice y lo oculto llegaba como si
    fuera visible: una fila de ajuste escondida entraba en las sumas
    sin señal. Solo cuentan las que de verdad han llegado (dentro de
    la rejilla cargada).
    """
    filas_ocultas = columnas_ocultas = 0
    hoja_oculta = False
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as paquete:
            libro = ET.fromstring(paquete.read("xl/workbook.xml"))
            espacio = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            hojas_xml = libro.findall(".//m:sheets/m:sheet", espacio)
            if indice < len(hojas_xml):
                hoja_oculta = (hojas_xml[indice].get("state") or "visible") != "visible"
    except Exception:
        pass
    xml_hoja = _xml_primera_hoja_xlsx(contenido, indice)
    if xml_hoja is None:
        return filas_ocultas, columnas_ocultas, hoja_oculta
    try:
        raiz = ET.fromstring(xml_hoja)
    except Exception:
        return filas_ocultas, columnas_ocultas, hoja_oculta
    for elemento in raiz.iter():
        etiqueta = _nombre_local(elemento.tag)
        if etiqueta == "row" and elemento.get("hidden") in ("1", "true"):
            try:
                numero = int(elemento.get("r") or 0)
            except ValueError:
                continue
            if 1 <= numero <= filas_cargadas:
                filas_ocultas += 1
        elif etiqueta == "col" and elemento.get("hidden") in ("1", "true"):
            try:
                desde = int(elemento.get("min") or 0)
                hasta = int(elemento.get("max") or desde)
            except ValueError:
                continue
            columnas_ocultas += max(0, min(hasta, columnas_cargadas) - max(desde, 1) + 1)
    return filas_ocultas, columnas_ocultas, hoja_oculta


def _leer_xlsx(
    nombre: str,
    contenido: bytes,
    con_macros: bool = False,
    opciones: dict | None = None,
) -> tuple[list[str], list[dict], list[str]]:
    """Lee la primera hoja de un XLSX/XLSM en bruto, valores tal cual.

    Args:
        nombre: nombre del archivo, para los mensajes de error.
        contenido: bytes del archivo.
        con_macros: True si es .xlsm; las macros nunca se ejecutan ni se
            cargan, y se avisa de ello.

    Returns:
        Terna (columnas, filas, avisos); la primera fila es la cabecera y
        las fechas llegan como texto ISO.

    Raises:
        ValueError: si el archivo no es legible o la hoja está vacía.
    """
    from openpyxl import load_workbook

    # Topes del contenedor zip antes de que openpyxl descomprima nada.
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as paquete:
            _comprobar_paquete_zip(nombre, paquete)
    except zipfile.BadZipFile:
        raise _error_lectura(
            nombre,
            "no parece un Excel (.xlsx) válido. Ábrelo en tu hoja de cálculo, "
            "guárdalo de nuevo como .xlsx y vuelve a subirlo.",
        ) from None
    avisos: list[str] = []
    if con_macros:
        avisos.append(
            "Es un Excel con macros (.xlsm): se han leído los datos de la "
            "primera hoja, pero las macros no se han ejecutado ni cargado."
        )
    try:
        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        indice_hoja, avisos_hoja = _hoja_elegida(
            nombre, [hoja.title for hoja in libro.worksheets], opciones
        )
        avisos.extend(avisos_hoja)
        hoja = libro.worksheets[indice_hoja]
        # La dimensión declarada puede mentir en los dos sentidos:
        # manda la extensión real de las celdas y se resetea la de
        # openpyxl, que si no recortaba la hoja a A1:A1 o la
        # rechazaba por llegar a XFD1048576 con tres filas de datos.
        # Una celda de verdad en la esquina sí se rechaza en llano.
        extension = _extension_real_xlsx(contenido, indice_hoja)
        fila_declarada = 0
        columna_declarada = 0
        max_fila_celdas = 0
        max_columna_celdas = 0
        if extension is not None:
            max_fila, max_columna, fila_declarada, columna_declarada = extension
            max_fila_celdas = max_fila
            max_columna_celdas = max_columna
            if max_fila > 2_000_001 or max_columna > 1000:
                libro.close()
                raise _error_lectura(
                    nombre,
                    f"la hoja llega hasta la fila {max_fila} y la "
                    f"columna {max_columna}, más allá del máximo "
                    "(2.000.000 de filas y 1000 columnas). Suele ser una celda "
                    "perdida muy lejos: bórrala, guarda y vuelve a subirlo.",
                )
            hoja.reset_dimensions()
            iterador = hoja.iter_rows(min_row=1, max_row=max_fila, min_col=1, max_col=max_columna)
        elif (hoja.max_row or 0) > 2_000_001 or (hoja.max_column or 0) > 1000:
            libro.close()
            raise _error_lectura(
                nombre,
                f"la hoja llega hasta la fila {hoja.max_row} y la "
                f"columna {hoja.max_column}, más allá del máximo "
                "(2.000.000 de filas y 1000 columnas). Suele ser una celda "
                "perdida muy lejos: bórrala, guarda y vuelve a subirlo.",
            )
        else:
            iterador = hoja.iter_rows()
        filas_crudas = []
        monedas: dict[str, int] = {}
        monedas_pos: dict[tuple[int, int], str] = {}
        for indice_fila, fila in enumerate(iterador):
            valores = []
            for indice_columna, celda in enumerate(fila):
                if isinstance(celda.value, int | float | datetime | time) and not isinstance(
                    celda.value, bool
                ):
                    moneda = _moneda_de_formato(
                        celda.number_format or "",
                        celda.value if isinstance(celda.value, int | float) else None,
                    )
                    if moneda is not None:
                        clave = _clave_moneda(moneda[0])
                        monedas[clave] = monedas.get(clave, 0) + 1
                        monedas_pos[(indice_fila, indice_columna)] = clave
                valores.append(_valor_xlsx(celda.value, celda.number_format))
            filas_crudas.append(valores)
        libro.close()
    except ValueError:
        raise
    except Exception:
        raise _error_lectura(
            nombre,
            "no parece un Excel (.xlsx) válido. Ábrelo en tu hoja de cálculo, "
            "guárdalo de nuevo como .xlsx y vuelve a subirlo.",
        ) from None
    extras = _extras_xlsx(contenido, indice_hoja)
    enlaces = comentarios = 0
    enlaces_fuera = comentarios_fuera = 0
    for (indice_fila, indice_columna), extra in extras.items():
        if indice_fila >= len(filas_crudas) or indice_columna >= MAX_COLUMNAS:
            # Enlace/comentario apuntando fuera de la rejilla de
            # celdas: no hay celda que lo reciba y desaparecía.
            enlaces_fuera += len(extra["enlaces"])
            comentarios_fuera += len(extra["comentarios"])
            continue
        fila = filas_crudas[indice_fila]
        if indice_columna >= len(fila):
            fila.extend([None] * (indice_columna + 1 - len(fila)))
        fila[indice_columna] = _con_enlace_y_comentario(
            fila[indice_columna], extra["enlaces"], extra["comentarios"]
        )
        enlaces += len(extra["enlaces"])
        comentarios += len(extra["comentarios"])
    abarca_fusion, rellenos = _repetir_fusionadas_xlsx(contenido, filas_crudas, indice_hoja)
    for origen in rellenos:
        # Lo repetido por la fusión también llega: cuenta igual.
        if origen in monedas_pos:
            clave = monedas_pos[origen]
            monedas[clave] = monedas.get(clave, 0) + 1
        extra_origen = extras.get(origen)
        if extra_origen:
            enlaces += len(extra_origen["enlaces"])
            comentarios += len(extra_origen["comentarios"])
    _avisos_enlace_comentario_moneda(avisos, enlaces, comentarios, monedas)
    if enlaces_fuera or comentarios_fuera:
        partes_fuera = []
        if enlaces_fuera:
            partes_fuera.append(f"{enlaces_fuera} {'enlace' if enlaces_fuera == 1 else 'enlaces'}")
        if comentarios_fuera:
            partes_fuera.append(
                f"{comentarios_fuera} {'comentario' if comentarios_fuera == 1 else 'comentarios'}"
            )
        avisos.append(
            f"Hay {' y '.join(partes_fuera)} fuera de la tabla de celdas "
            "de la hoja: no se han cargado porque no hay celda que los "
            "reciba. Muévelos a una celda de la tabla y vuelve a subirlo "
            "si los necesitas."
        )
    if abarca_fusion:
        avisos.append(
            "Hay celdas que abarcan varias columnas o filas: su valor se "
            "ha repetido en las celdas que cubren."
        )
    # Las filas vacías del final son formato de la hoja, no datos, y se
    # avisa; una fila vacía entre datos se conserva tal cual.
    vacias_finales = 0
    while filas_crudas and all(valor is None for valor in filas_crudas[-1]):
        filas_crudas.pop()
        vacias_finales += 1
    # Vacías finales declaradas más allá de la última celda (solo en
    # <row> sin celdas o en la dimensión): cuentan igual en el aviso.
    # Una dimensión desbocada (XFD1048576 con dos filas) no se carga
    # ni se rechaza, pero se declara en el aviso, no se calla.
    declaradas_extra = max(0, fila_declarada - max_fila_celdas)
    if declaradas_extra > 10_000:
        hasta = f"{fila_declarada:,}".replace(",", ".")
        avisos.append(
            f"La hoja declara una dimensión hasta la fila {hasta}, muy "
            "más allá de sus celdas con contenido: se han cargado las "
            "celdas reales y las filas vacías declaradas no se han "
            "cargado. Si alguna importaba, ponle un valor en alguna "
            "columna y vuelve a subirlo."
        )
        declaradas_extra = 0
    vacias_finales += declaradas_extra
    if vacias_finales and filas_crudas:
        # También si solo queda la cabecera: la fila vacía existía.
        avisos.append(_aviso_filas_vacias_finales(vacias_finales))
    if not filas_crudas:
        raise _error_lectura(nombre, "la hoja está vacía, no tiene ni cabecera.")
    # Columnas vacías finales: las que solo traen formato (celda con
    # estilo sin valor) no se inventan como «columna N», y las que
    # solo existen en la dimensión declarada cuentan igual en el
    # aviso. Una dimensión desbocada en columnas se declara sin
    # cargarla, como en filas.
    columnas_vacias = _recortar_columnas_vacias_finales(filas_crudas)
    declaradas_extra_columna = max(0, columna_declarada - max_columna_celdas)
    if declaradas_extra_columna > 10_000:
        hasta = f"{columna_declarada:,}".replace(",", ".")
        avisos.append(
            f"La hoja declara una dimensión hasta la columna {hasta}, "
            "muy más allá de sus celdas con contenido: se han cargado "
            "las celdas reales y las columnas vacías declaradas no se "
            "han cargado. Si alguna importaba, ponle un nombre o un "
            "valor y vuelve a subirlo."
        )
        declaradas_extra_columna = 0
    columnas_vacias += declaradas_extra_columna
    if columnas_vacias:
        avisos.append(_aviso_columnas_vacias_finales(columnas_vacias))
    indice_cabecera, aviso_cabecera, sin_cabecera = _detectar_cabecera(
        filas_crudas
    )
    if aviso_cabecera:
        avisos.append(aviso_cabecera)
    if sin_cabecera:
        ancho = max(len(fila) for fila in filas_crudas)
        columnas = _nombres_unicos([None] * ancho)
        desde = 0
    else:
        columnas = _nombres_unicos(filas_crudas[indice_cabecera], avisos)
        desde = indice_cabecera + 1
    filas = [
        {
            columna: campos[indice] if indice < len(campos) else None
            for indice, columna in enumerate(columnas)
        }
        for campos in filas_crudas[desde:]
    ]
    ocultas = _ocultas_xlsx(
        contenido,
        indice_hoja,
        len(filas_crudas),
        max((len(fila) for fila in filas_crudas), default=0),
    )
    aviso_ocultas = _aviso_ocultas(ocultas[0], ocultas[1], hoja=ocultas[2])
    if aviso_ocultas:
        avisos.append(aviso_ocultas)
    # Celdas con fórmula: llega su último valor calculado o vacío si el
    # archivo nunca se calculó. Se avisa para que nada se pierda en silencio.
    formulas = _contar_formulas_xlsx(contenido, indice_hoja)
    if formulas:
        avisos.append(
            f"Hay {formulas} {'celda' if formulas == 1 else 'celdas'} con "
            "fórmula: ha llegado su último valor calculado, o vacío si el "
            "archivo no se había calculado. La fórmula en sí no se carga."
        )
    return columnas, filas, avisos


def _leer_xml(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee un XML en bruto con defusedxml: repetidos = filas.

    Mapeo: los elementos repetidos bajo la raíz son las filas (se carga
    la colección mayor y se avisa de las demás, que no se cargan); sin
    repetidos, la raíz es una sola fila. En cada fila, los hijos hoja y
    los atributos son columnas (un atributo que choca con un hijo sale
    como «nombre (atributo)»); un hijo repetido o con hijos dentro llega
    como texto JSON en su celda, avisado. El formato propio de salida
    ``<tabla><fila><columna nombre="…">`` se lee de vuelta con los
    nombres exactos (celda vacía llega como texto vacío).

    Entidades externas (XXE) y entidades que se expanden («billion
    laughs») se rechazan en llano: defusedxml no las resuelve nunca.
    """
    raiz = _raiz_xml(
        nombre, contenido, "no es un XML válido. Revisa el archivo y vuelve a subirlo."
    )
    # Un SEPA bancario llega casi siempre como .xml: se reconoce por su
    # cuerpo ISO 20022 y se lee como operaciones, no como XML genérico.
    if _tipo_sepa(raiz) is not None:
        return _leer_sepa(nombre, contenido)
    avisos: list[str] = []
    hijos_raiz = list(raiz)
    # Formato propio: ida y vuelta exacta de nombres de columna.
    # Solo es el formato propio si cada celda es «columna» con nombre;
    # un XML ajeno <tabla><fila><ciudad>… también se llama así y debe
    # leerse como XML genérico, no quedarse sin columnas.
    if (
        _nombre_local(raiz.tag) == "tabla"
        and hijos_raiz
        and all(_nombre_local(hijo.tag) == "fila" for hijo in hijos_raiz)
        and all(
            _nombre_local(celda.tag) == "columna" and "nombre" in celda.attrib
            for fila in hijos_raiz
            for celda in fila
        )
        and any(len(fila) for fila in hijos_raiz)
    ):
        # Extras fuera del formato propio (atributos o textos sueltos en
        # tabla/fila/columna, elementos dentro de una celda): se cargan
        # las celdas y se avisa de lo que no entra, nunca en silencio.
        extras: list[str] = []

        def _extra(descripcion: str) -> None:
            if descripcion not in extras:
                extras.append(descripcion)

        if raiz.attrib:
            _extra("atributos en la raíz «tabla»")
        if (raiz.text or "").strip():
            _extra("texto suelto en la raíz «tabla»")
        crudas: list[dict] = []
        for fila in hijos_raiz:
            if fila.attrib:
                _extra("atributos en elementos «fila»")
            if (fila.text or "").strip():
                _extra("texto suelto dentro de «fila»")
            if fila.tail and fila.tail.strip():
                _extra("texto suelto entre filas")
            registro: dict[str, Valor] = {}
            for celda in fila:
                if _nombre_local(celda.tag) == "columna" and "nombre" in celda.attrib:
                    if set(celda.attrib) - {"nombre"}:
                        _extra("atributos extra en «columna» además de nombre")
                    if len(celda):
                        _extra("elementos dentro de una celda «columna»")
                    if celda.tail and celda.tail.strip():
                        _extra("texto suelto tras una celda «columna»")
                    if celda.attrib["nombre"] in registro:
                        raise _error_lectura(
                            nombre,
                            f"una fila trae la columna "
                            f"«{celda.attrib['nombre']}» repetida y una "
                            "taparía a la otra. Renombra una y vuelve a "
                            "subirlo. No se ha cargado nada.",
                        )
                    registro[celda.attrib["nombre"]] = celda.text or ""
            crudas.append(registro)
        if not crudas:
            raise _error_lectura(nombre, "la tabla XML viene sin filas.")
        if extras:
            avisos.append(
                "El XML tiene la forma de una tabla exportada, pero trae "
                f"extras que no se han cargado: {', '.join(extras)}. "
                "Solo han entrado las celdas «columna» con su nombre."
            )
        contador: dict = {}
        columnas, filas = _filas_desde_objetos(crudas, contador)
        _avisos_contador(contador, avisos)
        return columnas, filas, avisos
    if not hijos_raiz and not raiz.attrib:
        raise _error_lectura(nombre, "el XML viene vacío: no trae ninguna fila.")
    # Colección repetida mayor = filas; el resto se avisa, no se carga.
    grupos: dict[str, list[ET.Element]] = {}
    for hijo in hijos_raiz:
        grupos.setdefault(hijo.tag, []).append(hijo)
    repetidos = {tag: grupo for tag, grupo in grupos.items() if len(grupo) > 1}
    if repetidos:
        tag_filas = max(repetidos, key=lambda tag: len(repetidos[tag]))
        elementos_fila = repetidos[tag_filas]
        no_cargados = [
            f"«{_nombre_local(tag)}» ({len(grupo)})"
            for tag, grupo in grupos.items()
            if tag != tag_filas
        ]
        if no_cargados:
            avisos.append(
                f"Se han cargado los {len(elementos_fila)} elementos "
                f"«{_nombre_local(tag_filas)}» como filas. Lo demás que trae el XML "
                f"({', '.join(no_cargados)}) no se ha cargado."
            )
    elif (
        len(hijos_raiz) == 1
        and (list(hijos_raiz[0]) or hijos_raiz[0].attrib)
        and not _texto_xml(raiz).strip()
        and not (hijos_raiz[0].tail and hijos_raiz[0].tail.strip())
        and not any(hijo.tail and hijo.tail.strip() for hijo in hijos_raiz[0])
    ):
        # Un solo registro envuelto («<datos><fila><nombre>…» o con
        # los datos en atributos «<datos><fila id="1" nombre="Ana"/>»):
        # la fila es el hijo y sus atributos son columnas; sin esto
        # llegaba una columna «fila» con JSON. Los atributos de la
        # raíz se repiten como contexto, igual que en la colección.
        elementos_fila = hijos_raiz
    else:
        elementos_fila = [raiz]
    contador: dict = {}
    crudas = []
    for elemento in elementos_fila:
        registro: dict[str, Any] = {}
        claves_hijos = _claves_hijos_xml(elemento)
        for hijo in elemento:
            clave = claves_hijos[hijo.tag]
            valor: Any = (
                _dict_xml(hijo, contador) if list(hijo) or hijo.attrib else _texto_xml(hijo)
            )
            if clave in registro:
                anterior = registro[clave]
                registro[clave] = (
                    anterior + [valor] if isinstance(anterior, list) else [anterior, valor]
                )
            else:
                registro[clave] = valor
            # El aviso de anidados lo cuenta _valor_celda al pasar la
            # celda a texto JSON; contarlo aquí también lo duplicaba
            # («Hay 2 valores…» por una sola celda).
        for clave_cruda, valor in elemento.attrib.items():
            # Tres atributos de namespaces distintos con el mismo nombre
            # local contra un hijo homónimo: cada uno con su columna.
            registro[_clave_atributo(registro, _nombre_local(clave_cruda))] = valor
        texto = _texto_xml(elemento)
        colas = [hijo.tail.strip() for hijo in elemento if hijo.tail and hijo.tail.strip()]
        if colas:
            texto = " ".join([texto.strip(), *colas]).strip()
        if texto.strip() and (list(elemento) or registro):
            # Fila hoja con atributos («<item id=\"1\">Ana</item>»): el
            # texto es el dato principal. Si un hijo ya se llama
            # «texto», va a la siguiente clave libre, no se pierde.
            registro[_clave_libre(registro, "texto")] = texto
        elif not registro:
            registro["valor"] = texto
        crudas.append(registro)
        if len(crudas) > MAX_FILAS:
            raise _error_lectura(
                nombre, "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada."
            )
    if repetidos or elementos_fila is hijos_raiz:
        # La raíz que envuelve la colección también trae datos: sus
        # atributos y su texto se repiten como columnas de cabecera y
        # el texto tras cada fila va en su fila. Antes se perdía todo
        # en silencio al cargar solo los elementos repetidos.
        claves_usadas = {clave for registro in crudas for clave in registro}
        nombre_raiz = _nombre_local(raiz.tag)
        contexto: dict[str, str] = {}
        for clave_cruda, valor in raiz.attrib.items():
            base = f"{nombre_raiz}@{_nombre_local(clave_cruda)}"
            contexto[_clave_libre({**dict.fromkeys(claves_usadas), **contexto}, base)] = valor
        if _texto_xml(raiz).strip():
            base = f"{nombre_raiz}.texto"
            contexto[_clave_libre({**dict.fromkeys(claves_usadas), **contexto}, base)] = _texto_xml(
                raiz
            ).strip()
        for registro in crudas:
            registro.update(contexto)
        if any(elemento.tail and elemento.tail.strip() for elemento in elementos_fila):
            clave_cola = _clave_libre(
                {clave for registro in crudas for clave in registro}, "texto tras la fila"
            )
            for registro, elemento in zip(crudas, elementos_fila, strict=True):
                if elemento.tail and elemento.tail.strip():
                    registro[clave_cola] = elemento.tail.strip()
    columnas, filas = _filas_desde_objetos(crudas, contador)
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


# Espacios de nombres OpenDocument que usa el lector ODS.
_NS_ODS = {
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "number": "urn:oasis:names:tc:opendocument:xmlns:datastyle:1.0",
    "xlink": "http://www.w3.org/1999/xlink",
    "dc": "http://purl.org/dc/elements/1.1/",
}


