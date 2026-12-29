"""Formatos: texto delimitado, JSON y JSONL."""


import json
import math
import re
from decimal import Decimal
from typing import Any

from etlmaster.dominio.validaciones import (
    TextoNoSanoError,
    validar_texto_sano_profundo,
)

from .formatos_comun import (
    _NOMBRE_SEPARADOR,
    LIMITE_FILAS_LLEGADA,
    MAX_FILAS,
    EleccionInvalidaError,
    EleccionNecesariaError,
    Valor,
    _avisos_contador,
    _contar,
    _decodificar_texto,
    _decodificar_texto_heredado,
    _detectar_cabecera,
    _error_eleccion_ausente,
    _error_lectura,
    _error_limite_filas,
    _es_nombre_columna,
    _filas_desde_objetos,
    _nombres_unicos,
    _NumeroTexto,
    _texto_clave,
    _texto_guardable,
)
from .formatos_moneda import _lineas_solo_salto


def _conteo_separadores(linea: str) -> dict[str, int]:
    """Cuántos separadores candidatos lleva una línea fuera de comillas."""
    conteo = {",": 0, ";": 0, "\t": 0, "|": 0}
    en_comillas = False
    for caracter in linea:
        if caracter == '"':
            en_comillas = not en_comillas
        elif not en_comillas and caracter in conteo:
            conteo[caracter] += 1
    return conteo


def _candidatos_separador(texto: str) -> list[str]:
    """Separadores que empatan a mejor candidato, en orden de siempre.

    Excel en español guarda el CSV con punto y coma (la coma es el decimal),
    así que contar solo comas rechazaría el archivo más común; los ERP y la
    banca exportan .txt con «|». Mirar solo la cabecera fallaba cuando un
    nombre de columna lleva coma («Apellidos, nombre;Importe»): en la
    cabecera empatan coma y punto y coma, pero en los datos el punto y
    coma se repite igual en cada fila y la coma varía (decimal, apellidos).
    Gana el candidato cuyo conteo por fila es más constante en las
    primeras filas y, a igualdad de constancia, el de más campos.

    Si dos candidatos empatan en todo («a;b,c» con «1;2,3»: el punto y
    coma separa y la coma es decimal, o al revés), no hay heurística que
    lo resuelva sin adivinar: se devuelven los empatados para que quien
    llama pida elección en vez de partir mal en silencio.

    Args:
        texto: contenido CSV ya decodificado.

    Returns:
        Lista con el separador detectado, o con los empatados si hay
        empate exacto entre varios.
    """
    lineas = [linea for linea in texto.splitlines() if linea.strip()][:21]
    if not lineas:
        return [","]
    conteos = [_conteo_separadores(linea) for linea in lineas]
    if not any(conteos[0].values()):
        # Título suelto en la primera línea y cabeceras en la segunda
        # («Listado de clientes» / «cliente,telefono,deuda» / datos):
        # el separador es el de la segunda línea si sus campos parecen
        # nombres y la tercera línea lo repite igual.
        if len(lineas) >= 3:
            for candidato in (",", ";", "\t", "|"):
                if not conteos[1][candidato]:
                    continue
                campos = lineas[1].split(candidato)
                if (
                    len(campos) >= 2
                    and all(_es_nombre_columna(campo) for campo in campos)
                    and conteos[2][candidato] == conteos[1][candidato]
                ):
                    return [candidato]
        # Cabecera de una sola columna: sin separador a la vista
        # manda el punto y coma español, o la coma decimal de los
        # datos («28,5 %») se partiría en dos campos al releer el
        # CSV que la propia app exporta.
        return [";"]
    # El separador tiene que estar en la cabecera: si solo hay un
    # candidato en ella, es ese aunque otro aparezca en los datos
    # («a,b» con «1;2» es coma y el punto y coma es dato). Con varios
    # en la cabecera, deciden los datos entre esos.
    presentes = [candidato for candidato in (",", ";", "\t", "|") if conteos[0][candidato]]
    if len(presentes) == 1:
        return presentes
    puntos_por_candidato: dict[str, tuple[int, int, int]] = {}
    for candidato in presentes:
        por_fila = [conteo[candidato] for conteo in conteos]
        # Conteo típico (moda; a igualdad, el mayor): las filas que lo
        # repiten y cuánto se desvían las demás dicen si es separador
        # de verdad o un carácter que aparece dentro de los datos.
        moda = max(set(por_fila), key=lambda valor: (por_fila.count(valor), valor))
        if moda == 0:
            continue
        puntos_por_candidato[candidato] = (
            por_fila.count(moda),
            -sum(abs(valor - moda) for valor in por_fila),
            moda,
        )
    if not puntos_por_candidato:
        return [","]
    mejores = max(puntos_por_candidato.values())
    return [candidato for candidato in presentes if puntos_por_candidato.get(candidato) == mejores]


def _delimitador_csv(texto: str) -> str:
    """Separador detectado; si hay empate, el primero de siempre.

    Solo para quien no puede pedir elección (detectar si un .txt lleva
    separador claro); la lectura de verdad usa
    ``_candidatos_separador`` y pide elección si hay empate.
    """
    return _candidatos_separador(texto)[0]


def _separador_elegido(nombre: str, opciones: dict | None) -> str | None:
    """Separador ya elegido por la persona (``opciones["separador_csv"]``).

    Acepta el separador tal cual (``";"``) o su nombre llano
    (``"punto y coma (;)"``), que es lo que enseña el diálogo de
    elección. Una elección que no es ningún candidato es error llano,
    no una detección a escondidas.
    """
    elegido = (opciones or {}).get("separador_csv")
    if elegido is None:
        return None
    for separador, nombre_llano in _NOMBRE_SEPARADOR.items():
        if elegido in (separador, nombre_llano):
            return separador
    raise EleccionInvalidaError(
        f"No se ha podido leer el archivo «{nombre}»: el separador "
        "elegido no vale: debe ser coma, punto y coma, tabulador o "
        "barra vertical. No se ha cargado nada."
    )


def _delimitador_claro(texto: str) -> str | None:
    """Separador evidente en la primera línea con contenido, o None.

    Para un .txt: si la cabecera no lleva coma, punto y coma, tabulador
    ni «|» fuera de comillas, no se adivina: puede ser ancho fijo y se
    pide definir las columnas. Si lleva alguno, cuál es se decide
    mirando también las filas de datos (ver ``_delimitador_csv``).
    """
    for linea in texto.splitlines():
        if not linea.strip():
            continue
        sep = re.fullmatch(r"sep=([^\r\n])", linea.strip(), re.IGNORECASE)
        if sep and sep.group(1) in ",;|\t":
            return sep.group(1)
        if not any(_conteo_separadores(linea).values()):
            return None
        return _delimitador_csv(texto)
    return None


def _filas_csv(
    nombre: str, texto: str, delimitador: str = ",", contador: dict | None = None
) -> list[list[str]]:
    """Parte el texto CSV en filas de campos tal cual vienen.

    Solo se quita un espacio tras cada coma, que es formato; el resto de
    espacios (al principio de la primera columna, dobles, al final o dentro
    de comillas) se conserva tal cual, porque la llegada es en bruto y
    recortarlos es trabajo del lienzo. No se usa ``skipinitialspace`` del
    módulo csv porque también recorta el espacio inicial de la primera
    columna, que sí es dato. Texto tras la comilla de cierre de un campo
    («"x"basura») se conserva pegado al valor y se cuenta en
    ``contador["tras_comilla"]`` para avisarlo: es un CSV mal formado y
    pegarlo en silencio esconde el defecto.

    Args:
        nombre: nombre del archivo, para los mensajes de error.
        texto: contenido CSV ya decodificado.
        delimitador: separador de campos ya decidido.
        contador: donde contar el texto tras comilla de cierre.

    Returns:
        Filas de campos; una línea en blanco sale como lista vacía.

    Raises:
        ValueError: si una comilla queda sin cerrar.
    """
    filas: list[list[str]] = []
    indice = 0
    total = len(texto)
    while indice < total:
        if texto[indice] in "\r\n":
            # Línea en blanco: no es una fila de datos.
            indice += 2 if texto[indice : indice + 2] == "\r\n" else 1
            filas.append([])
            continue
        campos: list[str] = []
        while True:
            if campos and indice < total and texto[indice] == " ":
                indice += 1  # el espacio tras la coma es formato
            if indice < total and texto[indice] == '"':
                indice += 1
                partes: list[str] = []
                while True:
                    if indice >= total:
                        raise _error_lectura(
                            nombre,
                            "el CSV está mal formado (una comilla queda sin cerrar). "
                            "Corrige el archivo y vuelve a subirlo.",
                        )
                    if texto[indice] == '"':
                        if texto[indice + 1 : indice + 2] == '"':
                            partes.append('"')
                            indice += 2
                        else:
                            indice += 1
                            break
                    else:
                        partes.append(texto[indice])
                        indice += 1
                campo = "".join(partes)
                # Lo que siga tras la comilla de cierre se conserva tal
                # cual, pero contado: «"x"basura» no es un campo válido
                # y pegarlo sin decirlo esconde un CSV mal formado.
                inicio = indice
                while indice < total and texto[indice] not in delimitador + "\r\n":
                    indice += 1
                if indice > inicio:
                    _contar(contador, "tras_comilla")
                campo += texto[inicio:indice]
            else:
                inicio = indice
                while indice < total and texto[indice] not in delimitador + "\r\n":
                    indice += 1
                campo = texto[inicio:indice]
            campos.append(campo)
            if indice < total and texto[indice] == delimitador:
                indice += 1
                if indice >= total or texto[indice] in "\r\n":
                    campos.append("")
                    break
                continue
            break
        if texto[indice : indice + 2] == "\r\n":
            indice += 2
        elif indice < total and texto[indice] in "\r\n":
            indice += 1
        filas.append(campos)
    return filas


def _leer_delimitado(
    nombre: str,
    contenido: bytes,
    delimitador: str | None = None,
    que: str = "CSV",
    opciones: dict | None = None,
) -> tuple[list[str], list[dict], list[str]]:
    """Lee texto delimitado en bruto: valores tal cual, sin limpiar nada.

    Sirve para CSV (separador detectado entre coma, punto y coma,
    tabulador y «|»), TSV (tabulador fijo) y .txt delimitado. Si dos
    separadores empatan como candidatos se pide elegir
    (``EleccionNecesariaError`` tipo ``separador_csv``; la respuesta
    llega en ``opciones["separador_csv"]``) en vez de partir mal en
    silencio. Las líneas en blanco no se cargan como filas y se avisa
    de cuántas había; una fila de campos vacíos (,,,,,,) sí se
    conserva tal cual.

    Args:
        nombre: nombre del archivo, para los mensajes de error.
        contenido: bytes del archivo.
        delimitador: separador fijo, o None para detectarlo.
        que: nombre llano del formato para los errores.
        opciones: puede llevar ``separador_csv`` ya elegido.

    Returns:
        Terna (columnas, filas, avisos); cada fila es un dict con todas
        las columnas (None en los campos que faltan) y los avisos dicen
        los renombres de cabecera repetida o vacía.

    Raises:
        ValueError: si el archivo está vacío, no es texto UTF-8, está mal
            formado o una fila tiene más campos que la cabecera.
        EleccionNecesariaError: si el separador empata entre varios.
    """
    # Excel guarda «Texto Unicode» en UTF-16 con tabuladores: se acepta
    # por su marca de orden de bytes, sin tocar los valores. Y el CSV
    # ANSI de Excel en español (cp1252) se lee avisando, no se rechaza.
    texto, aviso_codificacion = _decodificar_texto_heredado(nombre, contenido, que)
    aviso_sep = None
    # Excel escribe «sep=;» como primera línea para fijar el separador:
    # es directiva de formato, no cabecera; sin consumirla la cabecera
    # real entraba como dato y todo salía desplazado.
    coincidencia_sep = re.match(r"\ufeff?sep=([^\r\n])\r?\n", texto, re.IGNORECASE)
    if coincidencia_sep and coincidencia_sep.group(1) in ",;|\t":
        delimitador = coincidencia_sep.group(1)
        texto = texto[coincidencia_sep.end() :]
        aviso_sep = (
            "El archivo traía la directiva de Excel «sep="
            + ("tabulador" if delimitador == "\t" else delimitador)
            + "» para fijar el separador: se ha usado ese separador y "
            "la directiva no se ha cargado como fila."
        )
    if delimitador is None:
        delimitador = _separador_elegido(nombre, opciones)
    if delimitador is None:
        candidatos = _candidatos_separador(texto)
        if len(candidatos) > 1:
            nombres = [_NOMBRE_SEPARADOR[candidato] for candidato in candidatos]
            raise EleccionNecesariaError(
                f"No se ha podido leer el archivo «{nombre}»: no se sabe "
                f"qué separa las columnas, porque {' y '.join(nombres)} "
                "aparecen igual de seguido en cada fila (por ejemplo, el "
                "punto y coma separa y la coma es el decimal, o al "
                "revés). Elige el separador y vuelve a intentarlo. "
                "No se ha cargado nada.",
                {
                    "tipo": "separador_csv",
                    "titulo": "Elige qué separa las columnas",
                    "opciones": nombres,
                },
            )
        delimitador = candidatos[0]
    # Las líneas en blanco no son filas de datos; una fila de campos vacíos
    # (,,,,,,) sí se conserva tal cual. Las blancas se cuentan y se
    # avisan: una línea en blanco entre datos podía ser una fila vacía
    # y desaparecer sin señal es perderla en silencio.
    contador: dict = {}
    todas = _filas_csv(nombre, texto, delimitador, contador)
    lineas_blanco = sum(1 for fila in todas if fila == [])
    filas_crudas = [fila for fila in todas if fila != []]
    # Parada temprana: título y cabecera son 2 líneas como mucho; si
    # aun así se pasa el límite, no se construyen las filas.
    if len(filas_crudas) > LIMITE_FILAS_LLEGADA + 3:
        raise _error_limite_filas(nombre)
    if not filas_crudas:
        raise _error_lectura(nombre, "está vacío, no tiene ni cabecera.")
    avisos: list[str] = [a for a in (aviso_codificacion, aviso_sep) if a]
    if lineas_blanco:
        avisos.append(
            "El archivo trae 1 línea en blanco que no se ha cargado "
            "como fila. Si era una fila vacía de verdad, escríbela con "
            "sus separadores (por ejemplo «,,») y vuelve a subirlo."
            if lineas_blanco == 1
            else f"El archivo trae {lineas_blanco} líneas en blanco que "
            "no se han cargado como filas. Si alguna era una fila vacía "
            "de verdad, escríbela con sus separadores (por ejemplo "
            "«,,») y vuelve a subirlo."
        )
    if contador.get("tras_comilla"):
        cantidad = contador["tras_comilla"]
        avisos.append(
            "Hay 1 campo con texto tras la comilla de cierre (como "
            '«"x"basura»): ese texto se ha conservado pegado al '
            "valor. Revisa el archivo si no era parte del dato."
            if cantidad == 1
            else f"Hay {cantidad} campos con texto tras la comilla de "
            'cierre (como «"x"basura»): ese texto se ha conservado '
            "pegado al valor. Revisa el archivo si no era parte del dato."
        )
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
        columnas = _nombres_unicos(list(filas_crudas[indice_cabecera]), avisos)
        desde = indice_cabecera + 1
    filas: list[dict] = []
    for numero, campos in enumerate(filas_crudas[desde:], start=desde + 1):
        if len(campos) > len(columnas):
            raise _error_lectura(
                nombre,
                f"la fila {numero} tiene {len(campos)} campos y la cabecera "
                f"solo {len(columnas)}. Revisa esa fila y vuelve a subirlo.",
            )
        completos: list[Valor] = list(campos) + [None] * (len(columnas) - len(campos))
        filas.append(dict(zip(columnas, completos, strict=True)))
    return columnas, filas, avisos


def _lista_de_objetos_elegida(
    nombre: str, datos: Any, opciones: dict | None, que: str
) -> tuple[list[dict], list[str], Any]:
    """Saca la lista de filas de una raíz lista u objeto con listas dentro.

    Lista de objetos tal cual. Objeto (``{"datos": [...]}``): si lleva una
    sola lista de objetos se carga avisando de la clave; si lleva varias
    se pide elegir con ``EleccionNecesariaError`` tipo ``clave_json`` (la
    respuesta llega en ``opciones["clave_json"]``). El resto de claves
    de la raíz (un total, una moneda, otra lista no elegida) no se carga
    y se avisa nombrándolas: desaparecer en silencio es perder datos.
    La clave puede no ser texto en YAML («yes: [...]»): se busca por su
    valor original, no por su texto, o la lectura explotaba con un
    KeyError sin traducir.

    Returns:
        Terna (filas crudas, avisos, clave original elegida o None si la
        raíz ya era la lista).
    """
    avisos: list[str] = []
    if isinstance(datos, list):
        if any(not isinstance(fila, dict) for fila in datos):
            raise _error_lectura(
                nombre,
                'debe ser una lista de objetos, por ejemplo [{"nombre": "Ana", '
                '"importe": 10}], o un objeto con una lista de objetos dentro.',
            )
        if not datos:
            raise _error_lectura(nombre, "la lista viene vacía: no trae ninguna fila.")
        return datos, avisos, None
    if isinstance(datos, dict):
        candidatas = [
            (clave, _texto_clave(clave))
            for clave, valor in datos.items()
            if isinstance(valor, list) and valor and all(isinstance(fila, dict) for fila in valor)
        ]
        textos = [texto for _clave, texto in candidatas]

        def nombre_lista(texto: str) -> str:
            # La lista sin nombre se nombra como tal en todo aviso
            # que enumera listas, nunca ««»».
            return f"«{texto}»" if texto else "«lista sin nombre»"

        elegida = (opciones or {}).get("clave_json")
        clave_elegida: Any = None
        if elegida is not None:
            coincidencias = [clave for clave, texto in candidatas if texto == elegida]
            if not coincidencias:
                raise _error_eleccion_ausente(
                    nombre,
                    f"no trae una lista de filas llamada {nombre_lista(elegida)}"
                    + (
                        "; las que trae son: "
                        f"{', '.join(nombre_lista(c) for c in textos)}."
                        if textos
                        else "."
                    )
                    + " No se ha cargado nada.",
                )
            if len(coincidencias) > 1:
                raise _error_eleccion_ausente(
                    nombre,
                    f"trae dos listas de filas que se llaman igual como "
                    f"texto ({nombre_lista(elegida)}) y no se sabe cuál cargar. "
                    "Renombra una en el archivo y vuelve a subirlo. "
                    "No se ha cargado nada.",
                )
            clave_elegida = coincidencias[0]
            # La lista sin nombre se dice como tal, nunca «lista «»».
            avisos.append(
                f"Se ha cargado la lista «{elegida}» del archivo {que}."
                if elegida
                else f"Se ha cargado la lista sin nombre del archivo {que}."
            )
        elif len(candidatas) == 1:
            clave_elegida, texto_elegida = candidatas[0]
            avisos.append(
                f"El archivo {que} traía las filas dentro de "
                f"{nombre_lista(texto_elegida)} y se ha cargado esa lista."
            )
        elif len(candidatas) > 1:
            raise EleccionNecesariaError(
                f"No se ha podido leer el archivo «{nombre}»: trae varias "
                "listas de filas "
                f"({', '.join(nombre_lista(c) for c in textos)}) "
                "y hay que elegir cuáles cargar. No se ha cargado nada.",
                {
                    "tipo": "clave_json",
                    "titulo": "El archivo trae varias listas: elige cuáles cargar",
                    "opciones": textos,
                },
            )
        if clave_elegida is not None or candidatas:
            # Por identidad, no por igualdad: en YAML «true» y «1» son
            # claves distintas aunque True == 1, y una no debe tapar a
            # la otra en el aviso del resto.
            resto = [_texto_clave(clave) for clave in datos if clave is not clave_elegida]
            if resto:
                avisos.append(
                    "El resto de claves de la raíz ("
                    + ", ".join(
                        f"«{clave}»" if clave else "«sin nombre»"
                        for clave in resto
                    )
                    + ") no se ha cargado: solo se carga la lista de filas."
                )
            return datos[clave_elegida], avisos, clave_elegida
    raise _error_lectura(
        nombre,
        'debe ser una lista de objetos, por ejemplo [{"nombre": "Ana", '
        '"importe": 10}], o un objeto con una lista de objetos dentro.',
    )


class ClaveJsonDuplicadaError(ValueError):
    """Clave repetida en un objeto JSON: una taparía a la otra."""

    def __init__(self, clave: str) -> None:
        super().__init__(clave)
        self.clave = clave


def _objeto_json_sin_duplicadas(pares: list) -> dict:
    """Objeto JSON rechazando claves repetidas en vez de perder una."""
    objeto: dict = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ClaveJsonDuplicadaError(clave)
        objeto[clave] = valor
    return objeto


def _float_json(texto: str, contador: dict | None = None, rechazar: bool = False) -> Any:
    """Decimal JSON sin desbordar a infinito ni hundirse a cero en silencio.

    ``1e400`` es JSON válido pero no cabe en un número usable: con
    ``json.loads`` a secas llegaba ``inf`` y, anidado, se reescribía
    como ``Infinity``, que ya no es JSON válido; ``1e-400`` llegaba
    ``0.0`` y el valor se perdía. En la llegada se conserva el literal
    tal cual como texto y se cuenta para avisar; en el JSON de control
    (opciones, manifiestos) se rechaza, porque ahí un número fuera de
    rango no es un dato en bruto que conservar.
    """
    valor = float(texto)
    mantisa = texto.lower().split("e")[0]
    fuera = math.isinf(valor) or (valor == 0.0 and any(digito in "123456789" for digito in mantisa))
    if not fuera:
        if Decimal(texto) != Decimal(repr(valor)):
            # 1.123456789012345678 no cabe en un float: llegaba
            # redondeado a …457 sin decir nada. Llega el literal
            # tal cual como texto, avisado, como el fuera de rango.
            # El contador se suma al cargar, no al parsear: lo de una
            # lista no elegida no ha llegado y no se cuenta.
            return _NumeroTexto(texto, "precision")
        return valor
    if rechazar:
        raise ValueError(texto)
    return _NumeroTexto(texto, "fuera_rango")


def cargar_json_sin_duplicadas(texto: str) -> Any:
    """Lee un JSON de entrada externa sin perder claves repetidas.

    Es el mismo control de la llegada para el resto de JSON
    que entra de fuera: importar un proyecto ``.etlmaster``, el
    manifiesto de una copia de cuenta, las opciones de lectura de una
    subida y los parámetros estructurados de un nodo. Con
    ``json.loads`` a secas, ``{"a": 1, "a": 2}`` se quedaba con el
    último valor y el otro se perdía sin aviso. Las constantes
    ``NaN``/``Infinity`` tampoco son JSON y se rechazan igual, y un
    decimal fuera de rango (``1e400``) también: llegaría infinito.
    Y todo su texto, claves incluidas, debe ser sano: un surrogate
    suelto escapado (``"Datos\\ud800"``), un nulo o un control no se
    pueden guardar y antes caían al persistir con el error crudo
    del códec; aquí se rechaza entero, antes de tocar nada y sin
    sanear en silencio ningún nombre ni elección (un par surrogate
    válido ya llega combinado en su carácter y pasa).

    Args:
        texto: JSON tal cual llegó.

    Returns:
        El valor leído (dict, list, texto, número, bool o None).

    Raises:
        ClaveJsonDuplicadaError: con la clave repetida en ``.clave``,
            para que quien llama lo diga en llano sin crear nada.
        TextoNoSanoError: con la ruta del campo cuyo texto no se
            puede guardar, para el aviso en llano de quien llama.
        ValueError: si no es JSON válido.
    """

    def _constante_no_valida(constante: str) -> None:
        raise ValueError(constante)

    datos = json.loads(
        texto,
        parse_constant=_constante_no_valida,
        parse_float=lambda literal: _float_json(literal, rechazar=True),
        object_pairs_hook=_objeto_json_sin_duplicadas,
    )
    return validar_texto_sano_profundo(datos)


def _error_clave_duplicada(nombre: str, clave: str, que: str) -> ValueError:
    return _error_lectura(
        nombre,
        f"trae la clave «{clave}» repetida en un objeto {que} y un "
        "valor taparía al otro. Deja una sola en el archivo y vuelve "
        "a subirlo. No se ha cargado nada.",
    )


def _leer_json(
    nombre: str, contenido: bytes, opciones: dict | None = None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee un JSON en bruto: lista de objetos u objeto con la lista dentro.

    Args:
        nombre: nombre del archivo, para los mensajes de error.
        contenido: bytes del archivo.
        opciones: puede llevar ``clave_json`` si el objeto raíz trae
            varias listas de objetos.

    Returns:
        Terna (columnas, filas, avisos); las columnas son la unión de
        claves en orden de aparición y cada fila lleva todas las
        columnas (None si falta). Anidados como texto JSON, avisado.

    Raises:
        ValueError: si no es JSON válido o no trae filas que cargar.
        EleccionNecesariaError: si trae varias listas y hay que elegir.
    """

    def _constante_no_valida(constante: str) -> None:
        raise ValueError(constante)

    contador: dict = {}
    try:
        datos = json.loads(
            _decodificar_texto(nombre, contenido, "JSON"),
            parse_constant=_constante_no_valida,
            parse_float=lambda literal: _float_json(literal, contador),
            object_pairs_hook=_objeto_json_sin_duplicadas,
        )
    except ClaveJsonDuplicadaError as fallo:
        raise _error_clave_duplicada(nombre, fallo.clave, "JSON") from None
    except RecursionError:
        raise _error_lectura(
            nombre,
            "está anidado demasiado profundo para leerlo. "
            "Simplifica el archivo y vuelve a subirlo.",
        ) from None
    except ValueError:
        raise _error_lectura(
            nombre, "no es un JSON válido. Revisa el archivo y vuelve a subirlo."
        ) from None
    # Caracteres que no se pueden guardar como texto (surrogates sueltos):
    # error llano de fuente, no el mensaje técnico de la codificación.
    if not _texto_guardable(datos):
        raise _error_lectura(
            nombre,
            "lleva caracteres que no se pueden guardar como texto. "
            "Revisa el archivo y vuelve a subirlo.",
        )
    crudas, avisos, _clave = _lista_de_objetos_elegida(nombre, datos, opciones, "JSON")
    columnas, filas = _filas_desde_objetos(crudas, contador)
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


def _leer_jsonl(nombre: str, contenido: bytes) -> tuple[list[str], list[dict], list[str]]:
    """Lee JSONL/NDJSON en bruto: un objeto JSON por línea.

    Las líneas en blanco se saltan (son formato); una línea que no sea un
    objeto JSON válido es error con su número, sin descartar nada en
    silencio.
    """

    def _constante_no_valida(constante: str) -> None:
        raise ValueError(constante)

    texto = _decodificar_texto(nombre, contenido, "JSONL")
    contador: dict = {}
    crudas: list[dict] = []
    blancas = 0
    for numero, linea in enumerate(_lineas_solo_salto(texto), start=1):
        if not linea.strip():
            blancas += 1
            continue
        try:
            fila = json.loads(
                linea,
                parse_constant=_constante_no_valida,
                parse_float=lambda literal: _float_json(literal, contador),
                object_pairs_hook=_objeto_json_sin_duplicadas,
            )
        except ClaveJsonDuplicadaError as fallo:
            raise _error_clave_duplicada(nombre, fallo.clave, "JSONL") from None
        except (ValueError, RecursionError):
            raise _error_lectura(
                nombre,
                f"la línea {numero} no es un objeto JSON válido. "
                "Revisa esa línea y vuelve a subirlo. No se ha cargado nada.",
            ) from None
        if not isinstance(fila, dict):
            raise _error_lectura(
                nombre,
                f"la línea {numero} no es un objeto JSON válido. "
                "Revisa esa línea y vuelve a subirlo. No se ha cargado nada.",
            )
        try:
            validar_texto_sano_profundo(fila)
        except TextoNoSanoError as fallo:
            raise _error_lectura(
                nombre,
                f"la línea {numero} trae en «{fallo.ruta}» un texto con "
                "caracteres que no se pueden guardar (un carácter "
                "suelto o de control). Revisa esa línea y vuelve a "
                "subirlo. No se ha cargado nada.",
            ) from None
        crudas.append(fila)
        if len(crudas) > LIMITE_FILAS_LLEGADA:
            raise _error_limite_filas(nombre)
        if len(crudas) > MAX_FILAS:
            raise _error_lectura(
                nombre,
                "tiene más de 2.000.000 de filas, el máximo. No se ha cargado nada.",
            )
    if not crudas:
        raise _error_lectura(nombre, "está vacío: no trae ninguna línea con datos.")
    columnas, filas = _filas_desde_objetos(crudas, contador)
    avisos: list[str] = []
    if blancas:
        avisos.append(
            f"Había {blancas} {'línea en blanco' if blancas == 1 else 'líneas en blanco'} "
            "entre los objetos JSON: no son filas y no se han cargado."
        )
    _avisos_contador(contador, avisos)
    return columnas, filas, avisos


