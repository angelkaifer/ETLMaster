"""Formatos: ODS, XLS y YAML."""


import io
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from decimal import Decimal
from typing import Any

from .formatos_comun import (
    MAX_COLUMNAS,
    MAX_FILAS,
    Valor,
    _aviso_columnas_vacias_finales,
    _aviso_filas_vacias_finales,
    _avisos_contador,
    _comprobar_paquete_zip,
    _decodificar_texto,
    _error_lectura,
    _es_celda_vacia,
    _filas_desde_objetos,
    _leer_entrada_zip,
    _nombre_local,
    _numero_limpio,
    _NumeroTexto,
    _tabla_desde_filas_crudas,
    _texto_guardable,
)
from .formatos_delimitado import _lista_de_objetos_elegida
from .formatos_hojas import _NS_ODS, _hoja_elegida
from .formatos_moneda import (
    _aviso_ocultas,
    _avisos_enlace_comentario_moneda,
    _clave_moneda,
    _con_enlace_y_comentario,
    _moneda_de_formato,
    _texto_duracion,
    _texto_importe_moneda,
    _valor_xlsx,
)


def _texto_celda_ods(celda: ET.Element) -> str:
    """Texto visible de una celda ODS: párrafos unidos con salto de línea.

    Los párrafos de una lista (``text:list``) no son hijos directos de
    la celda y se perdían enteros; se recogen en orden, también los
    de listas anidadas y títulos. La anotación no es texto de la
    celda (va como comentario) y una tabla anidada no se aplana aquí.
    """
    parrafos: list[str] = []
    es_anotacion = _nombre_local(celda.tag) == "annotation"

    def _texto_parrafo(parrafo: ET.Element) -> str:
        partes: list[str] = []

        def _recoger(elemento: ET.Element) -> None:
            if elemento.text:
                partes.append(elemento.text)
            for hijo in elemento:
                etiqueta = _nombre_local(hijo.tag)
                if etiqueta == "s":
                    try:
                        espacios = int(hijo.get(f"{{{_NS_ODS['text']}}}c", "1"))
                    except ValueError:
                        espacios = 1
                    partes.append(" " * min(max(espacios, 0), 10_000))
                elif etiqueta == "tab":
                    partes.append("\t")
                elif etiqueta == "line-break":
                    partes.append("\n")
                else:
                    _recoger(hijo)
                if hijo.tail:
                    partes.append(hijo.tail)

        _recoger(parrafo)
        return "".join(partes)

    def _visitar(elemento: ET.Element) -> None:
        for hijo in elemento:
            etiqueta = _nombre_local(hijo.tag)
            if etiqueta in ("p", "h"):
                parrafos.append(_texto_parrafo(hijo))
            elif (etiqueta == "annotation" and not es_anotacion) or etiqueta == "table":
                continue
            else:
                _visitar(hijo)

    _visitar(celda)
    return "\n".join(parrafos)


_TIEMPO_ODS_RE = re.compile(r"^(-)?P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$")


def _minutos_tiempo_ods(crudo: str) -> int | float | None:
    """Minutos de un ``office:time-value`` («PT07H30M00S»), o None.

    Entero exacto aunque las horas sean enormes: sumar por float
    cambiaba las últimas cifras o desbordaba al volver a leer una
    duración que la propia app escribió.
    """
    coincidencia = _TIEMPO_ODS_RE.match(crudo.strip())
    if not coincidencia or not any(coincidencia.groups()[1:]):
        return None
    signo, dias, horas, minutos, segundos = coincidencia.groups()
    segundos = segundos or "0"
    if "." not in segundos:
        segundos_total = (
            int(dias or 0) * 86400 + int(horas or 0) * 3600 + int(minutos or 0) * 60 + int(segundos)
        )
        if segundos_total % 60 == 0:
            total = segundos_total // 60
            return -total if signo else total
        if segundos_total > 2**53:
            return None
        total = segundos_total / 60
        return -total if signo else total
    if len((dias or "") + (horas or "")) > 15:
        return None
    total = int(dias or 0) * 1440 + int(horas or 0) * 60 + int(minutos or 0) + float(segundos) / 60
    return -total if signo else total


def _valor_celda_ods(celda: ET.Element, es_duracion: bool = False) -> Valor:
    """Valor en bruto de una celda ODS según su tipo declarado.

    Número como número, fecha como texto ISO, sí/no como booleano y
    texto tal cual (un «NO ES NUMERO» en celda de texto llega intacto).
    Una celda de tiempo llega como hora («7:30») o como duración
    («7h 30min») si su estilo es de duración o si no puede ser hora
    del día (30 h, negativa): antes llegaba el «PT07H30M00S» crudo y
    se detectaba como texto.
    """
    oficina = f"{{{_NS_ODS['office']}}}"
    tipo = celda.get(f"{oficina}value-type", "")
    if tipo in ("float", "percentage", "currency"):
        crudo = celda.get(f"{oficina}value", "")
        limpio = crudo.strip()
        if limpio.casefold() in ("inf", "+inf", "-inf", "infinity", "-infinity", "nan"):
            # Infinito/no-número como texto avisado, no como cifra.
            return _NumeroTexto(limpio, "no_finito")
        try:
            numero = float(crudo)
        except ValueError:
            return _texto_celda_ods(celda)
        if not math.isfinite(numero) or (numero == 0.0 and any(d in "123456789" for d in limpio)):
            return _NumeroTexto(limpio, "fuera_rango")
        if tipo == "float" and not re.fullmatch(r"[+-]?\d+", limpio):
            try:
                if Decimal(limpio) != Decimal(repr(numero)):
                    return _NumeroTexto(limpio, "precision")
            except Exception:
                pass
        if tipo == "percentage":
            # Calc guarda la fracción (0,285) y enseña 28,5 %: llega
            # como texto «28,5 %», igual que desde Excel.
            puntos = _numero_limpio(numero * 100)
            if isinstance(puntos, float) and puntos.is_integer():
                puntos = int(puntos)
            return repr(puntos).replace(".", ",") + " %"
        if tipo == "currency":
            # La moneda va en office:currency y se perdía: un importe
            # en dólares llegaba como número a secas. Llega escrita.
            codigo = (celda.get(f"{oficina}currency", "") or "").strip().upper()
            etiqueta = "€" if codigo == "EUR" else codigo
            if etiqueta:
                return _texto_importe_moneda(Decimal(crudo.strip()), etiqueta)
        if re.fullmatch(r"[+-]?\d+", crudo.strip()):
            # Entero tal cual viene en el XML: pasarlo por float
            # cambiaba la última cifra de los de más de 15 dígitos
            # (9007199254740993 llegaba …992) sin decir nada.
            return int(crudo)
        return numero
    if tipo == "date":
        return celda.get(f"{oficina}date-value", "") or _texto_celda_ods(celda)
    if tipo == "time":
        crudo = celda.get(f"{oficina}time-value", "")
        minutos = _minutos_tiempo_ods(crudo) if crudo else None
        if minutos is None:
            return _texto_celda_ods(celda) or crudo
        if es_duracion or minutos < 0 or minutos >= 24 * 60:
            return _texto_duracion(minutos)
        segundos_totales = minutos * 60
        horas = int(segundos_totales // 3600)
        resto = segundos_totales - horas * 3600
        minutos_resto = int(resto // 60)
        segundos = resto - minutos_resto * 60
        base = f"{horas}:{minutos_resto:02d}"
        if segundos:
            texto_seg = (
                f"{int(segundos):02d}"
                if float(segundos).is_integer()
                else f"{segundos:09.6f}".rstrip("0").rstrip(".")
            )
            base += f":{texto_seg}"
        return base
    if tipo == "boolean":
        return celda.get(f"{oficina}boolean-value", "") == "true"
    texto = _texto_celda_ods(celda)
    return texto if texto != "" or tipo == "string" else None


def _extras_celda_ods(celda: ET.Element) -> tuple[list[str], list[str]]:
    """Enlaces y comentarios de una celda ODS, sin perderlos.

    El enlace (``text:a``) llegaba solo con su texto visible y la
    anotación (``office:annotation``) desaparecía en silencio.
    """
    anotaciones = [elemento for elemento in celda.iter(f"{{{_NS_ODS['office']}}}annotation")]
    dentro_anotacion = {id(nodo) for anotacion in anotaciones for nodo in anotacion.iter()}
    enlaces = []
    for elemento in celda.iter(f"{{{_NS_ODS['text']}}}a"):
        if id(elemento) in dentro_anotacion:
            continue
        destino = elemento.get(f"{{{_NS_ODS['xlink']}}}href", "") or ""
        if destino and destino not in enlaces:
            enlaces.append(destino)
    comentarios = []
    for anotacion in anotaciones:
        texto = _texto_celda_ods(anotacion).strip()
        creador = ""
        for elemento in anotacion.iter(f"{{{_NS_ODS['dc']}}}creator"):
            creador = "".join(elemento.itertext()).strip()
            break
        comentario = f"{creador}: {texto}" if creador and texto else texto
        if comentario and comentario not in comentarios:
            comentarios.append(comentario)
    return enlaces, comentarios


def _leer_ods(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee la primera hoja de un ODS en bruto, como el XLSX.

    Lector propio sobre zip + XML con defusedxml (el escritor ODS ya era
    manual por rendimiento): primera hoja, aviso de hojas extra y de
    celdas con fórmula (llega su último valor calculado), topes de
    contenedor antes de descomprimir y de filas/columnas al leer.
    """
    from defusedxml.common import DefusedXmlException
    from defusedxml.ElementTree import fromstring as _desde_texto

    try:
        paquete = zipfile.ZipFile(io.BytesIO(contenido))
    except zipfile.BadZipFile:
        raise _error_lectura(
            nombre,
            "no parece un ODS válido. Ábrelo en LibreOffice Calc, guárdalo "
            "de nuevo como .ods y vuelve a subirlo.",
        ) from None
    with paquete:
        _comprobar_paquete_zip(nombre, paquete)
        try:
            entrada = paquete.getinfo("content.xml")
        except KeyError:
            raise _error_lectura(
                nombre,
                "no parece un ODS válido (le falta el contenido). Ábrelo en "
                "LibreOffice Calc, guárdalo de nuevo como .ods y vuelve a subirlo.",
            ) from None
        xml = _leer_entrada_zip(nombre, paquete, entrada)
    try:
        raiz = _desde_texto(xml)
    except (DefusedXmlException, ET.ParseError):
        raise _error_lectura(
            nombre,
            "no parece un ODS válido o lleva definiciones no aceptadas por "
            "seguridad. Guárdalo de nuevo como .ods y vuelve a subirlo.",
        ) from None
    tablas = raiz.findall(".//table:table", _NS_ODS)
    if not tablas:
        raise _error_lectura(nombre, "el ODS no trae ninguna hoja con datos.")
    avisos: list[str] = []
    tabla_ns = f"{{{_NS_ODS['table']}}}"
    indice_hoja, avisos_hoja = _hoja_elegida(
        nombre,
        [tabla.get(f"{tabla_ns}name", "sin nombre") for tabla in tablas],
        opciones,
    )
    avisos.extend(avisos_hoja)
    # Estilos de celda cuyo formato de tiempo es duración (sin recortar
    # a 24 h): distinguen «7h 30min» de la hora del día «7:30».
    estilo_ns = f"{{{_NS_ODS['style']}}}"
    numero_ns = f"{{{_NS_ODS['number']}}}"
    formatos_duracion = {
        elemento.get(f"{estilo_ns}name")
        for elemento in raiz.iter(f"{numero_ns}time-style")
        if elemento.get(f"{numero_ns}truncate-on-overflow") == "false"
    }
    estilos_duracion = {
        elemento.get(f"{estilo_ns}name")
        for elemento in raiz.iter(f"{estilo_ns}style")
        if elemento.get(f"{estilo_ns}data-style-name") in formatos_duracion
    }
    formulas = 0
    filas_ocultas_ods = 0
    columnas_ocultas_ods = 0
    hoja_oculta_ods = tablas[indice_hoja].get(f"{tabla_ns}visibility") == "collapse"
    for columna_xml in tablas[indice_hoja].iter(f"{tabla_ns}table-column"):
        if columna_xml.get(f"{tabla_ns}visibility") == "collapse":
            try:
                columnas_ocultas_ods += max(
                    1, int(columna_xml.get(f"{tabla_ns}number-columns-repeated", "1"))
                )
            except ValueError:
                columnas_ocultas_ods += 1
    enlaces_ods = comentarios_ods = 0
    monedas_ods: dict[str, int] = {}
    contador_ods: dict = {}
    filas_crudas: list[list] = []
    vacias_pendientes = 0
    # Ancho declarado (con celdas repetidas) frente a ancho con algo:
    # la diferencia son columnas vacías finales, que desaparecían
    # mudas al recortar cada fila por la derecha.
    ancho_declarado_ods = 0
    ancho_con_datos_ods = 0
    # Celdas cubiertas por una fusión: posición lógica -> valor que se
    # repite, como en XLSX y en el HTML con colspan/rowspan.
    pendientes_fusion: dict[tuple[int, int], Valor] = {}
    abarca_fusion = False
    fila_logica = 0
    for fila_xml in tablas[indice_hoja].iter(f"{tabla_ns}table-row"):
        # iter() también entra en tablas anidadas; las filas directas e
        # indirectas de la primera hoja se tratan igual, sin perder datos.
        try:
            repeticiones = max(1, int(fila_xml.get(f"{tabla_ns}number-rows-repeated", "1")))
        except ValueError:
            raise _error_lectura(
                nombre,
                "la primera hoja trae repeticiones de filas que no se "
                "entienden. Ábrelo en tu hoja de cálculo, guárdalo de nuevo "
                "y vuelve a subirlo. No se ha cargado nada.",
            ) from None
        fila_actual = fila_logica
        fila_logica += repeticiones
        celdas: list[Valor] = []
        posicion_declarada = 0
        # Cuentas de esta fila: solo se suman si la fila se carga, y
        # multiplicadas por repeticiones/columnas repetidas/fusión,
        # que es lo que de verdad llega a la salida.
        fila_formulas = fila_enlaces = fila_comentarios = 0
        fila_monedas: dict[str, int] = {}
        fila_contador: dict = {}
        for celda in fila_xml:
            if _nombre_local(celda.tag) not in ("table-cell", "covered-table-cell"):
                continue
            con_formula = bool(celda.get(f"{tabla_ns}formula"))
            try:
                repite = max(1, int(celda.get(f"{tabla_ns}number-columns-repeated", "1")))
                abarca_filas = max(1, int(celda.get(f"{tabla_ns}number-rows-spanned", "1")))
                abarca_columnas = max(1, int(celda.get(f"{tabla_ns}number-columns-spanned", "1")))
            except ValueError:
                raise _error_lectura(
                    nombre,
                    "la primera hoja trae repeticiones de columnas que "
                    "no se entienden. Ábrelo en tu hoja de cálculo, guárdalo "
                    "de nuevo y vuelve a subirlo. No se ha cargado nada.",
                ) from None
            posicion_declarada += repite
            valor = _valor_celda_ods(celda, celda.get(f"{tabla_ns}style-name") in estilos_duracion)
            enlaces_celda, comentarios_celda = _extras_celda_ods(celda)
            if enlaces_celda or comentarios_celda:
                valor = _con_enlace_y_comentario(valor, enlaces_celda, comentarios_celda)
            if len(celdas) + repite > MAX_COLUMNAS + 1:
                # Una celda perdida muy lejos no debe materializar la hoja.
                if valor is not None:
                    raise _error_lectura(
                        nombre,
                        "la primera hoja llega más allá de la columna 1000, "
                        "el máximo. Suele ser una celda perdida muy lejos: "
                        "bórrala, guarda y vuelve a subirlo.",
                    )
                repite = max(0, MAX_COLUMNAS + 1 - len(celdas))
            cubierta = _nombre_local(celda.tag) == "covered-table-cell"
            if not cubierta and repite:
                factor = repite * repeticiones
                if abarca_filas > 1 or abarca_columnas > 1:
                    factor *= abarca_filas * abarca_columnas
                if con_formula:
                    fila_formulas += factor
                fila_enlaces += len(enlaces_celda) * factor
                fila_comentarios += len(comentarios_celda) * factor
                if isinstance(valor, _NumeroTexto):
                    fila_contador[valor.motivo] = fila_contador.get(valor.motivo, 0) + factor
                    valor = str(valor)
                if celda.get(f"{{{_NS_ODS['office']}}}value-type") == "currency":
                    codigo_moneda = (
                        (celda.get(f"{{{_NS_ODS['office']}}}currency", "") or "").strip().upper()
                    )
                    if codigo_moneda:
                        fila_monedas[codigo_moneda] = fila_monedas.get(codigo_moneda, 0) + factor
            for _desplazamiento in range(repite):
                columna_actual = len(celdas)
                if cubierta:
                    # La cubierta llega vacía: vale lo que la fusión
                    # repite sobre ella, si lo hay.
                    celdas.append(pendientes_fusion.pop((fila_actual, columna_actual), valor))
                else:
                    celdas.append(valor)
                    if abarca_filas > 1 or abarca_columnas > 1:
                        abarca_fusion = True
                        for abajo in range(abarca_filas):
                            for derecha in range(abarca_columnas):
                                if abajo or derecha:
                                    pendientes_fusion[
                                        (fila_actual + abajo, columna_actual + derecha)
                                    ] = valor
        ancho_declarado_ods = max(ancho_declarado_ods, posicion_declarada)
        con_algo = len(celdas)
        while con_algo and _es_celda_vacia(celdas[con_algo - 1]):
            con_algo -= 1
        ancho_con_datos_ods = max(ancho_con_datos_ods, con_algo)
        while celdas and celdas[-1] is None:
            celdas.pop()
        if not celdas:
            if repeticiones == 1:
                # Fila vacía escrita tal cual: entra y, si queda al
                # final, se avisa de que no se carga.
                if vacias_pendientes:
                    filas_crudas.extend([[]] * vacias_pendientes)
                    vacias_pendientes = 0
                filas_crudas.append([])
                continue
            # Vacías repetidas (LibreOffice repite el resto de la hoja):
            # solo cuentan si después viene una fila con datos.
            vacias_pendientes += repeticiones
            continue
        if fila_xml.get(f"{tabla_ns}visibility") == "collapse":
            filas_ocultas_ods += repeticiones
        formulas += fila_formulas
        enlaces_ods += fila_enlaces
        comentarios_ods += fila_comentarios
        for clave_moneda, cuenta_moneda in fila_monedas.items():
            monedas_ods[clave_moneda] = monedas_ods.get(clave_moneda, 0) + cuenta_moneda
        for clave_contador, cuenta_contador in fila_contador.items():
            contador_ods[clave_contador] = contador_ods.get(clave_contador, 0) + cuenta_contador
        if vacias_pendientes:
            if len(filas_crudas) + vacias_pendientes > MAX_FILAS + 1:
                raise _error_lectura(
                    nombre,
                    "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada.",
                )
            filas_crudas.extend([[]] * vacias_pendientes)
            vacias_pendientes = 0
        if len(filas_crudas) + repeticiones > MAX_FILAS + 1:
            raise _error_lectura(
                nombre,
                "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada.",
            )
        filas_crudas.extend([list(celdas) for _ in range(repeticiones)])
    if formulas:
        avisos.append(
            f"Hay {formulas} {'celda' if formulas == 1 else 'celdas'} con "
            "fórmula: ha llegado su último valor calculado, o vacío si el "
            "archivo no se había calculado. La fórmula en sí no se carga."
        )
    if abarca_fusion:
        avisos.append(
            "Hay celdas que abarcan varias columnas o filas: su valor se "
            "ha repetido en las celdas que cubren."
        )
    _avisos_enlace_comentario_moneda(avisos, enlaces_ods, comentarios_ods, monedas_ods)
    aviso_ocultas = _aviso_ocultas(
        filas_ocultas_ods,
        min(columnas_ocultas_ods, max((len(f) for f in filas_crudas), default=0)),
        hoja=hoja_oculta_ods,
    )
    if aviso_ocultas:
        avisos.append(aviso_ocultas)
    _avisos_contador(contador_ods, avisos)
    # Filas y columnas vacías finales repetidas: cuentan en el aviso
    # como las escritas tal cual. El resto de la hoja que LibreOffice
    # repite siempre (un millón de filas, miles de columnas) es el
    # formato del ODS, no un aviso en cada archivo: por encima de
    # 10.000 se entiende resto de hoja y no se avisa.
    if 0 < vacias_pendientes <= 10_000 and filas_crudas:
        avisos.append(_aviso_filas_vacias_finales(vacias_pendientes))
    columnas_vacias_ods = ancho_declarado_ods - ancho_con_datos_ods
    if 0 < columnas_vacias_ods <= 10_000 and filas_crudas:
        avisos.append(_aviso_columnas_vacias_finales(columnas_vacias_ods))
    columnas, filas, avisos_tabla = _tabla_desde_filas_crudas(nombre, filas_crudas, "la hoja")
    return columnas, filas, avisos + avisos_tabla


def _leer_xls(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee la primera hoja de un Excel antiguo (.xls) en bruto con xlrd.

    Fechas como texto ISO, hora del día como hora, duración («[h]:mm»)
    como «7h 30min», porcentaje como «28,5 %» y sí/no como booleano,
    igual que en XLSX; una celda de error llega como su texto
    («#DIV/0!») y las celdas fusionadas repiten su valor en las que
    cubren, avisado. Sin leer los formatos, la duración llegaba como
    fecha de 1900, la hora como «1899-12-31T07:30:00», el porcentaje
    como la fracción 0,285 y la fusionada dejaba huecos en silencio.
    Nunca se escribe .xls: es formato heredado, solo entrada.
    """
    import xlrd

    avisos = [
        "Es un Excel antiguo (.xls): se ha leído la primera hoja y las "
        "fórmulas, si las hay, llegan con su último valor calculado."
    ]
    try:
        # formatting_info: sin él xlrd no expone ni el formato de cada
        # celda ni las celdas fusionadas.
        libro = xlrd.open_workbook(file_contents=contenido, formatting_info=True)
    except Exception:
        try:
            libro = xlrd.open_workbook(file_contents=contenido)
        except Exception:
            raise _error_lectura(
                nombre,
                "no parece un Excel antiguo (.xls) válido. Ábrelo en tu hoja de "
                "cálculo, guárdalo como .xlsx y vuelve a subirlo.",
            ) from None
        avisos.append(
            "No se han podido leer los formatos ni las celdas fusionadas de "
            "este .xls: los valores llegan, pero una duración, un porcentaje "
            "o una celda que abarca varias puede venir sin su forma. Si algo "
            "sale raro, guárdalo como .xlsx y vuelve a subirlo."
        )
    indice_hoja, avisos_hoja = _hoja_elegida(
        nombre, [libro.sheet_by_index(i).name for i in range(libro.nsheets)], opciones
    )
    avisos.extend(avisos_hoja)
    hoja = libro.sheet_by_index(indice_hoja)
    fusionadas = list(getattr(hoja, "merged_cells", []) or [])
    nfilas = max([hoja.nrows] + [rhi for _rlo, rhi, _clo, _chi in fusionadas])
    ncolumnas = max([hoja.ncols] + [chi for _rlo, _rhi, _clo, chi in fusionadas])
    if nfilas > MAX_FILAS + 1 or ncolumnas > MAX_COLUMNAS:
        raise _error_lectura(
            nombre,
            "la primera hoja pasa del máximo (2.000.000 de filas y 1000 "
            "columnas). No se ha cargado nada.",
        )

    def formato_de(fila: int, columna: int) -> str:
        try:
            xf = libro.xf_list[hoja.cell_xf_index(fila, columna)]
            formato = libro.format_map.get(xf.format_key)
            return formato.format_str if formato is not None else ""
        except Exception:
            return ""

    filas_crudas: list[list] = []
    monedas_xls: dict[str, int] = {}
    for indice_fila in range(nfilas):
        celdas: list[Valor] = []
        for indice_columna in range(ncolumnas):
            if indice_fila >= hoja.nrows or indice_columna >= hoja.ncols:
                celdas.append(None)
                continue
            tipo = hoja.cell_type(indice_fila, indice_columna)
            valor = hoja.cell_value(indice_fila, indice_columna)
            formato = formato_de(indice_fila, indice_columna)
            if tipo == xlrd.XL_CELL_EMPTY or tipo == xlrd.XL_CELL_BLANK:
                celdas.append(None)
            elif tipo == xlrd.XL_CELL_DATE and isinstance(valor, int | float):
                if (moneda := _moneda_de_formato(formato, valor)) is not None:
                    # Código de moneda sin comillas: xlrd también lo
                    # clasifica fecha por las letras del código.
                    clave_moneda = _clave_moneda(moneda[0])
                    monedas_xls[clave_moneda] = monedas_xls.get(clave_moneda, 0) + 1
                    celdas.append(_valor_xlsx(valor, formato))
                elif re.search(r"\[[hms]\]", formato.lower()):
                    # Duración transcurrida: fracción de día, también
                    # más de 24 h o negativa; no es una fecha de 1900.
                    celdas.append(_texto_duracion(float(valor) * 1440))
                elif 0 <= float(valor) < 1:
                    # Solo hora del día: xldate lo da como 1899-12-31
                    # con esa hora y se detectaba fecha-hora.
                    segundos = round(float(valor) * 86400)
                    horas, resto = divmod(segundos, 3600)
                    minutos, segundos_resto = divmod(resto, 60)
                    base = f"{horas}:{minutos:02d}"
                    celdas.append(base + (f":{segundos_resto:02d}" if segundos_resto else ""))
                else:
                    try:
                        momento = xlrd.xldate_as_datetime(valor, libro.datemode)
                    except Exception:
                        celdas.append(str(valor))
                    else:
                        celdas.append(_valor_xlsx(momento, formato))
            elif tipo == xlrd.XL_CELL_BOOLEAN:
                celdas.append(bool(valor))
            elif tipo == xlrd.XL_CELL_ERROR:
                celdas.append(xlrd.error_text_from_code.get(valor, "#ERROR"))
            elif isinstance(valor, float) and "%" in formato:
                # Porcentaje de Excel: guarda la fracción (0,285).
                celdas.append(_valor_xlsx(valor, formato))
            elif (
                isinstance(valor, float)
                and (moneda := _moneda_de_formato(formato, valor)) is not None
            ):
                # Moneda del .xls: como en XLSX, llega escrita y
                # avisada; como número a secas se sumaría con
                # cualquier moneda sin señal.
                clave_moneda = _clave_moneda(moneda[0])
                monedas_xls[clave_moneda] = monedas_xls.get(clave_moneda, 0) + 1
                celdas.append(_valor_xlsx(valor, formato))
            elif isinstance(valor, float) and valor.is_integer():
                celdas.append(int(valor))
            else:
                celdas.append(valor)
        filas_crudas.append(celdas)
    abarca_fusion = False
    for rlo, rhi, clo, chi in fusionadas:
        if rhi - rlo <= 1 and chi - clo <= 1:
            continue
        abarca_fusion = True
        valor = filas_crudas[rlo][clo]
        for fila in range(rlo, rhi):
            for columna in range(clo, chi):
                if filas_crudas[fila][columna] is None:
                    filas_crudas[fila][columna] = valor
    if abarca_fusion:
        avisos.append(
            "Hay celdas que abarcan varias columnas o filas: su valor se "
            "ha repetido en las celdas que cubren."
        )
    _avisos_enlace_comentario_moneda(avisos, 0, 0, monedas_xls)
    columnas, filas, avisos_tabla = _tabla_desde_filas_crudas(
        nombre, filas_crudas, "la primera hoja"
    )
    return columnas, filas, avisos + avisos_tabla


def _leer_yaml(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un YAML en bruto con ``safe_load`` (nunca código del archivo).

    Lista de objetos, o mapa con una lista de objetos dentro (avisando
    la clave; varias listas, elección ``clave_json``). YAML convierte
    algunos escalares al leer (``yes/no/on/off`` a sí/no, fechas a fecha,
    ``0123`` a número octal): llegan ya convertidos y se avisa en llano
    para que nada se transforme en silencio. Una etiqueta de Python
    (``!!python/object`` y similares) se rechaza: ejecutaría código.
    """
    import yaml

    texto = _decodificar_texto(nombre, contenido, "YAML")
    if not texto.strip():
        raise _error_lectura(nombre, "está vacío: no trae ninguna fila.")
    # Bomba de alias: el tamaño expandido se calcula sobre el grafo de
    # nodos (con memoria por nodo) antes de construir los objetos.
    try:
        nodo = yaml.compose(texto)
    except yaml.YAMLError:
        raise _error_lectura(
            nombre, "no es un YAML válido. Revisa el archivo y vuelve a subirlo."
        ) from None
    if nodo is None:
        raise _error_lectura(nombre, "está vacío: no trae ninguna fila.")
    tamanos: dict[int, int] = {}

    def _expandido(actual: Any, profundidad: int = 0) -> int:
        if profundidad > 200:
            raise _error_lectura(
                nombre,
                "está anidado demasiado profundo para leerlo. "
                "Simplifica el archivo y vuelve a subirlo.",
            )
        if id(actual) in tamanos:
            return tamanos[id(actual)]
        total = 1
        if isinstance(actual, yaml.MappingNode):
            for clave, valor in actual.value:
                total += _expandido(clave, profundidad + 1) + _expandido(valor, profundidad + 1)
                if total > 10_000_000:
                    break
        elif isinstance(actual, yaml.SequenceNode):
            for valor in actual.value:
                total += _expandido(valor, profundidad + 1)
                if total > 10_000_000:
                    break
        tamanos[id(actual)] = total
        return total

    # Claves repetidas en un mapa YAML: safe_load se quedaría con la
    # última y la otra se perdería en silencio. Se rechaza en llano.
    # La comparación es sobre la clave ya convertida, no sobre su
    # escritura: «yes» y «true» son la misma clave, y «true» y «1»
    # también (en Python True == 1), igual que «1» y «1.0».
    visitados: set[int] = set()
    constructor = yaml.SafeLoader("")
    constructores = {
        "tag:yaml.org,2002:bool": constructor.construct_yaml_bool,
        "tag:yaml.org,2002:int": constructor.construct_yaml_int,
        "tag:yaml.org,2002:float": constructor.construct_yaml_float,
        "tag:yaml.org,2002:null": constructor.construct_yaml_null,
        "tag:yaml.org,2002:str": constructor.construct_yaml_str,
        "tag:yaml.org,2002:timestamp": constructor.construct_yaml_timestamp,
    }

    def _marca_clave(clave: Any) -> tuple[str, Any]:
        construir = constructores.get(clave.tag)
        if construir is None:
            return (clave.tag, clave.value)
        try:
            convertida = construir(clave)
        except Exception:
            return (clave.tag, clave.value)
        if isinstance(convertida, bool | int | float):
            if isinstance(convertida, float) and math.isnan(convertida):
                return ("numero", "nan")
            return (
                "numero",
                Decimal(int(convertida))
                if isinstance(convertida, bool)
                else Decimal(str(convertida)),
            )
        return (type(convertida).__name__, convertida)

    def _sin_claves_repetidas(actual: Any) -> None:
        if id(actual) in visitados:
            return
        visitados.add(id(actual))
        if isinstance(actual, yaml.MappingNode):
            vistas: dict[tuple[str, Any], str] = {}
            for clave, valor in actual.value:
                if isinstance(clave, yaml.ScalarNode):
                    marca = _marca_clave(clave)
                    if marca in vistas:
                        antes = vistas[marca]
                        como = (
                            f"«{clave.value}» repetida"
                            if antes == clave.value
                            else f"las claves «{antes}» y «{clave.value}», "
                            "que al leerlas son la misma clave"
                        )
                        raise _error_lectura(
                            nombre,
                            f"trae {como} en un objeto YAML y un valor "
                            "taparía al otro. Deja una sola en el archivo "
                            "y vuelve a subirlo. No se ha cargado nada.",
                        )
                    vistas[marca] = clave.value
                _sin_claves_repetidas(clave)
                _sin_claves_repetidas(valor)
        elif isinstance(actual, yaml.SequenceNode):
            for valor in actual.value:
                _sin_claves_repetidas(valor)

    _sin_claves_repetidas(nodo)
    if _expandido(nodo) > 10_000_000:
        raise _error_lectura(
            nombre,
            "al expandir sus referencias internas crece demasiado y se ha "
            "rechazado por seguridad. No se ha cargado nada.",
        )

    class _CargadorYaml(yaml.SafeLoader):
        """SafeLoader que no redondea ni convierte .inf/.nan en silencio."""

    def _flotante_yaml(cargador, nodo):
        literal = nodo.value.replace("_", "")
        limpio = literal.strip().lower()
        if limpio in (".inf", "+.inf", "-.inf", ".nan"):
            return _NumeroTexto(nodo.value, "no_finito")
        if ":" in literal:  # sexagesimal (1:30.0): lo de siempre, avisado
            return yaml.SafeLoader.construct_yaml_float(cargador, nodo)
        try:
            numero = float(literal)
        except ValueError:
            return yaml.SafeLoader.construct_yaml_float(cargador, nodo)
        if not math.isfinite(numero) or (numero == 0.0 and any(d in "123456789" for d in literal)):
            return _NumeroTexto(nodo.value, "fuera_rango")
        try:
            if Decimal(literal) != Decimal(repr(numero)):
                return _NumeroTexto(nodo.value, "precision")
        except Exception:
            pass
        return numero

    _CargadorYaml.add_constructor("tag:yaml.org,2002:float", _flotante_yaml)
    try:
        datos = yaml.load(texto, Loader=_CargadorYaml)
    except yaml.constructor.ConstructorError as fallo:
        if "unhashable" in str(fallo):
            raise _error_lectura(
                nombre,
                "trae una clave que no se puede usar como nombre de "
                "columna (por ejemplo un conjunto «!!set» como clave). "
                "Cámbiala por un texto y vuelve a subirlo. "
                "No se ha cargado nada.",
            ) from None
        raise _error_lectura(
            nombre,
            "lleva etiquetas especiales que podrían ejecutar código y se "
            "ha rechazado por seguridad. Quítalas y vuelve a subirlo. "
            "No se ha cargado nada.",
        ) from None
    except (yaml.YAMLError, RecursionError):
        raise _error_lectura(
            nombre, "no es un YAML válido. Revisa el archivo y vuelve a subirlo."
        ) from None
    if not _texto_guardable(datos):
        raise _error_lectura(
            nombre,
            "lleva caracteres que no se pueden guardar como texto. "
            "Revisa el archivo y vuelve a subirlo.",
        )
    crudas, avisos, clave_elegida = _lista_de_objetos_elegida(nombre, datos, opciones, "YAML")
    # Conversiones propias de YAML: se avisan, no se esconden. Se miran
    # los nodos de lo cargado (claves incluidas, también en formato
    # «flow» {a: yes} y dentro de valores anidados), no el texto con
    # expresiones regulares: la regex solo veía «clave: valor» al final
    # de línea y se le escapaban flow, claves y anidados.
    subarbol = nodo
    clave_raiz_nodo = None
    if clave_elegida is not None and isinstance(nodo, yaml.MappingNode):
        if isinstance(clave_elegida, bool | int | float):
            marca_elegida: tuple[str, Any] = (
                "numero",
                Decimal(int(clave_elegida))
                if isinstance(clave_elegida, bool)
                else Decimal(str(clave_elegida)),
            )
        else:
            marca_elegida = (type(clave_elegida).__name__, clave_elegida)
        for clave_nodo, valor_nodo in nodo.value:
            if (
                isinstance(clave_nodo, yaml.ScalarNode)
                and _marca_clave(clave_nodo) == marca_elegida
            ):
                subarbol = valor_nodo
                clave_raiz_nodo = clave_nodo
                break

    def _convierte(actual: Any, vistos: set[int]) -> bool:
        if id(actual) in vistos:
            return False
        vistos.add(id(actual))
        if isinstance(actual, yaml.MappingNode):
            return any(
                (isinstance(clave, yaml.ScalarNode) and clave.tag.endswith(":merge"))
                or _convierte(clave, vistos)
                or _convierte(valor, vistos)
                for clave, valor in actual.value
            )
        if isinstance(actual, yaml.SequenceNode):
            return any(_convierte(valor, vistos) for valor in actual.value)
        if not isinstance(actual, yaml.ScalarNode):
            return False
        valor = actual.value
        if actual.tag == "tag:yaml.org,2002:bool":
            return valor.lower() in ("yes", "no", "on", "off")
        if actual.tag == "tag:yaml.org,2002:int":
            return bool(
                re.fullmatch(r"[-+]?0[0-7]+", valor)
                or re.fullmatch(r"[-+]?0[xX][0-9a-fA-F_]+", valor)
                or re.fullmatch(r"[-+]?0[bB][01_]+", valor)
                or re.fullmatch(r"[-+]?[0-9][0-9_]*(:[0-5]?[0-9])+", valor)
                or "_" in valor
            )
        if actual.tag == "tag:yaml.org,2002:float":
            if re.fullmatch(r"[-+]?\.(inf|Inf|INF|nan|NaN|NAN)", valor) or "_" in valor:
                return True
            if re.fullmatch(r"[-+]?[0-9][0-9_]*(:[0-5]?[0-9])+\.[0-9_]*", valor):
                return True
            try:
                numero = float(valor.replace("_", ""))
            except ValueError:
                return False
            # 1.0e+400 desborda a infinito y 1.0e-400 se hunde a cero:
            # el literal no llega tal cual y hay que decirlo.
            return math.isinf(numero) or (
                numero == 0.0 and any(digito in "123456789" for digito in valor)
            )
        if actual.tag == "tag:yaml.org,2002:timestamp":
            return True
        if actual.tag == "tag:yaml.org,2002:null":
            return valor == "~"
        return False

    convierte = _convierte(subarbol, set()) or (
        clave_raiz_nodo is not None and _convierte(clave_raiz_nodo, set())
    )
    if convierte:
        avisos.append(
            "YAML convierte algunos valores al leerlos (yes/no/on/off pasan "
            "a sí/no, también como clave; las fechas llegan como fecha; "
            "un número como 0123 se lee en octal y 0x10/0b101 en "
            "hexadecimal/binario; una hora como 7:30 llega como 450 "
            "minutos; .inf/.nan llegan como texto; un número fuera "
            "de rango como 1.0e+400 llega infinito; «~» llega vacío y "
            "«<<» mezcla las claves de otro objeto): han llegado ya "
            "convertidos. Si en el archivo eran texto, ponlos entre "
            "comillas y vuelve a subirlo."
        )
    contador: dict = {}
    columnas, filas = _filas_desde_objetos(crudas, contador)
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


