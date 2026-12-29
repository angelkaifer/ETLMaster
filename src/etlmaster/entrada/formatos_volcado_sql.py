"""Volcado de MySQL (.sql): leer definición y filas sin ejecutar nada.

Un volcado (mysqldump, phpMyAdmin o el script de un curso) es texto con
órdenes: aquí solo se interpreta como datos la definición de cada tabla
y las filas escritas literalmente. Ninguna orden se ejecuta ni se manda
a ninguna base de datos. Lo que no viene como filas escritas —filas
generadas con fórmulas, vistas, disparadores, procedimientos, cambios
sobre filas ya creadas— se declara en llano como parte no traída, y una
tabla con alguna fila ilegible no se carga a medias en silencio.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from .formatos_comun import (
    LIMITE_FILAS_LLEGADA,
    EleccionNecesariaError,
    _decodificar_texto_heredado,
    _error_eleccion_ausente,
    _error_lectura,
    _error_limite_filas,
    _nombres_unicos,
)

# Filas que se guardan en memoria mientras se lee: las de la tabla
# elegida hasta el tope de Llegada. Sin elección todavía se guardan
# hasta este total entre todas; elegir reenvía el archivo y entonces
# solo se guardan las de la elegida.
_MAX_FILAS_GUARDADAS_SIN_ELECCION = 1_000_000

_SIN_DEFECTO = object()
_DEFECTO_MOMENTO = object()
_VALOR_POR_DEFECTO = object()

_FECHA_CERO = re.compile(r"^0000-00-00(?:[ T]00:00:00(?:\.0+)?)?$")

# Órdenes de andamiaje de un volcado que no llevan datos: se pasan sin
# aviso, como el resto de formato del archivo.
_ANDAMIAJE = {
    "SET", "USE", "LOCK", "UNLOCK", "START", "BEGIN", "COMMIT",
    "ROLLBACK", "SAVEPOINT", "RELEASE", "SELECT",
}

# Cómo se nombra en llano cada parte que no son filas de una tabla.
_PARTE_POR_ORDEN = {
    "VIEW": "una vista",
    "TRIGGER": "un disparador",
    "PROCEDURE": "un procedimiento",
    "FUNCTION": "una función",
    "EVENT": "un evento programado",
}


@dataclass
class _Columna:
    nombre: str
    defecto: object = _SIN_DEFECTO
    automatica: bool = False
    generada: bool = False


@dataclass
class _Tabla:
    base: str
    nombre: str
    columnas: list[_Columna] = field(default_factory=list)
    definida: bool = False
    filas: list[list] = field(default_factory=list)
    total_filas: int = 0
    incompleta: str | None = None
    siguiente_automatico: int = 1
    contadores: dict = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)

    @property
    def clave(self) -> tuple[str, str]:
        return (self.base.casefold(), self.nombre.casefold())

    def mostrar(self, calificar: bool) -> str:
        if calificar and self.base:
            return f"{self.base}.{self.nombre}"
        return self.nombre

    def contar(self, clave: str) -> None:
        self.contadores[clave] = self.contadores.get(clave, 0) + 1


class _NoLiteral(Exception):
    """Un valor que no viene escrito literalmente (fórmula, función…)."""


class _OrdenIlegible(Exception):
    """Una orden de datos que no encaja con lo que dice traer."""


# --- Separación de órdenes -------------------------------------------
#
# Se recorre el texto respetando textos entre comillas, nombres entre
# acentos graves y comentarios. El interior de un comentario
# condicional de mysqldump (/*!40101 ... */) sí es orden de MySQL y se
# desenvuelve; el resto de comentarios se quita. «DELIMITER» cambia el
# terminador, como hacen los volcados con disparadores.

_DELIMITER = re.compile(
    r"[ \t\r\n]*DELIMITER[ \t]+(\S+)[ \t]*(?:\r?\n|$)", re.IGNORECASE)


def _patron_ordenes(terminador: str) -> re.Pattern:
    """Lo que corta una orden: comentarios, textos y el terminador."""
    return re.compile(
        r"/\*!\d*"
        r"|/\*.*?\*/"
        r"|--[ \t\r\n\f\v][^\n]*"
        r"|#[^\n]*"
        r"|'(?:\\.|''|[^'\\])*'"
        r'|"(?:\\.|""|[^"\\])*"'
        r"|`(?:``|[^`])*`"
        r"|\*/"
        + ("|" + re.escape(terminador) if terminador else ""),
        re.DOTALL,
    )


def _separar_ordenes(nombre: str, texto: str) -> list[str]:
    ordenes: list[str] = []
    trozos: list[str] = []
    terminador = ";"
    patron = _patron_ordenes(terminador)
    condicional = 0
    indice = 0
    total = len(texto)
    hay_contenido = False

    def error(motivo: str) -> ValueError:
        return _error_lectura(
            nombre,
            f"trae {motivo} y no se puede leer entero. Comprueba que "
            "es un volcado de MySQL completo y vuelve a subirlo. "
            "No se ha cargado nada.",
        )

    while indice < total:
        # DELIMITER solo manda al principio de una orden, en su línea:
        # tras la orden anterior, tras comentarios de andamiaje o al
        # abrir el archivo. Sin contenido pendiente, lo único que puede
        # precederlo en su línea son espacios; dentro de una orden ya
        # empezada es texto de esa orden y no cambia nada.
        if not hay_contenido:
            coincidencia = _DELIMITER.match(texto, indice)
            if coincidencia:
                terminador = coincidencia.group(1)
                patron = _patron_ordenes(terminador)
                indice = coincidencia.end()
                trozos = []
                hay_contenido = False
                continue
        coincidencia = patron.search(texto, indice)
        fin_tramo = coincidencia.start() if coincidencia else total
        tramo = texto[indice:fin_tramo]
        if "/*" in tramo:
            raise error("un comentario sin cerrar")
        if "'" in tramo or '"' in tramo or "`" in tramo:
            raise error("un texto sin cerrar")
        trozos.append(tramo)
        if tramo.strip():
            hay_contenido = True
        if coincidencia is None:
            indice = total
            break
        pieza = coincidencia.group(0)
        indice = coincidencia.end()
        if pieza.startswith("/*!"):
            condicional += 1
            trozos.append(" ")
        elif pieza.startswith("/*") or pieza.startswith("--") \
                or pieza.startswith("#"):
            trozos.append(" ")
        elif pieza == "*/" and condicional:
            condicional -= 1
            trozos.append(" ")
        elif terminador and pieza == terminador:
            orden = "".join(trozos).strip()
            if orden:
                ordenes.append(orden)
            trozos = []
            hay_contenido = False
        else:
            # Texto entre comillas o nombre entre acentos graves, tal
            # cual: dentro puede venir cualquier terminador.
            trozos.append(pieza)
            hay_contenido = True
    if condicional:
        raise error("un comentario sin cerrar")
    resto = "".join(trozos).strip()
    if resto:
        # Última orden sin terminador: se lee igual y, si venía a
        # medias, su propio análisis lo declara.
        ordenes.append(resto)
    return ordenes


def _fin_de_citado(texto: str, inicio: int, comilla: str) -> int:
    """Índice tras la comilla de cierre, o -1 si no cierra."""
    indice = inicio + 1
    total = len(texto)
    while indice < total:
        caracter = texto[indice]
        if caracter == "\\" and comilla != "`":
            indice += 2
            continue
        if caracter == comilla:
            if indice + 1 < total and texto[indice + 1] == comilla:
                indice += 2
                continue
            return indice + 1
        indice += 1
    return -1


# --- Piezas de una orden ---------------------------------------------
#
# Cada orden se parte en piezas: palabras, nombres entre acentos
# graves, textos ya desescapados, números tal cual vienen escritos y
# signos. Con eso basta para leer definición y filas literales; todo
# lo demás se reconoce como expresión y se declara.


@dataclass
class _Pieza:
    tipo: str  # palabra, nombre, texto, numero, binario, signo
    valor: object

    def es_palabra(self, *palabras: str) -> bool:
        return self.tipo == "palabra" and str(self.valor).upper() in palabras

    def es_signo(self, *signos: str) -> bool:
        return self.tipo == "signo" and self.valor in signos


_ESCAPES = {
    "0": "\0", "b": "\b", "n": "\n", "r": "\r", "t": "\t", "Z": "\x1a",
    "\\": "\\", "'": "'", '"': '"',
}


def _desescapar(crudo: str, comilla: str) -> str:
    salida: list[str] = []
    indice = 0
    while indice < len(crudo):
        caracter = crudo[indice]
        if caracter == "\\" and indice + 1 < len(crudo):
            siguiente = crudo[indice + 1]
            if siguiente in ("%", "_"):
                # En MySQL \% y \_ conservan la barra: son escapes
                # para buscar con LIKE, no el carácter a secas.
                salida.append("\\" + siguiente)
            else:
                salida.append(_ESCAPES.get(siguiente, siguiente))
            indice += 2
        elif caracter == comilla and crudo[indice + 1:indice + 2] == comilla:
            salida.append(comilla)
            indice += 2
        else:
            salida.append(caracter)
            indice += 1
    return "".join(salida)


_NUMERO = re.compile(
    r"0[xX][0-9a-fA-F]+|0[bB][01]+|(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?"
)
_PALABRA = re.compile(r"[A-Za-z_À-￿][A-Za-z0-9_$À-￿]*")


def _piezas(orden: str) -> list[_Pieza]:
    piezas: list[_Pieza] = []
    indice = 0
    total = len(orden)
    while indice < total:
        caracter = orden[indice]
        if caracter.isspace():
            indice += 1
            continue
        if caracter == "`":
            cierre = _fin_de_citado(orden, indice, "`")
            crudo = orden[indice + 1:cierre - 1] if cierre > 0 else orden[indice + 1:]
            piezas.append(_Pieza("nombre", crudo.replace("``", "`")))
            indice = cierre if cierre > 0 else total
            continue
        if caracter in "'\"":
            cierre = _fin_de_citado(orden, indice, caracter)
            crudo = orden[indice + 1:cierre - 1] if cierre > 0 else orden[indice + 1:]
            piezas.append(_Pieza("texto", _desescapar(crudo, caracter)))
            indice = cierre if cierre > 0 else total
            continue
        numero = _NUMERO.match(orden, indice)
        if numero and (
            caracter.isdigit()
            or (caracter == "." and indice + 1 < total and orden[indice + 1].isdigit())
        ):
            piezas.append(_Pieza("numero", numero.group(0)))
            indice = numero.end()
            continue
        palabra = _PALABRA.match(orden, indice)
        if palabra:
            texto_palabra = palabra.group(0)
            siguiente = palabra.end()
            # Prefijos pegados al texto: _utf8mb4'...', N'...',
            # X'...' y b'...' (binario y bits).
            if siguiente < total and orden[siguiente] in "'\"" and (
                texto_palabra.startswith("_")
                or texto_palabra.upper() in ("N", "X", "B")
            ):
                comilla = orden[siguiente]
                cierre = _fin_de_citado(orden, siguiente, comilla)
                crudo = (
                    orden[siguiente + 1:cierre - 1]
                    if cierre > 0 else orden[siguiente + 1:]
                )
                if texto_palabra.upper() == "X":
                    piezas.append(_Pieza("binario", ("hex", crudo)))
                elif texto_palabra.upper() == "B":
                    piezas.append(_Pieza("binario", ("bits", crudo)))
                else:
                    piezas.append(_Pieza("texto", _desescapar(crudo, comilla)))
                indice = cierre if cierre > 0 else total
                continue
            piezas.append(_Pieza("palabra", texto_palabra))
            indice = siguiente
            continue
        piezas.append(_Pieza("signo", caracter))
        indice += 1
    return piezas


class _Cursor:
    """Recorre las piezas de una orden sin salirse."""

    def __init__(self, piezas: list[_Pieza]) -> None:
        self.piezas = piezas
        self.indice = 0

    def mira(self, adelante: int = 0) -> _Pieza | None:
        posicion = self.indice + adelante
        return self.piezas[posicion] if posicion < len(self.piezas) else None

    def toma(self) -> _Pieza | None:
        pieza = self.mira()
        if pieza is not None:
            self.indice += 1
        return pieza

    def palabra(self, *palabras: str) -> bool:
        pieza = self.mira()
        if pieza is not None and pieza.es_palabra(*palabras):
            self.indice += 1
            return True
        return False

    def signo(self, *signos: str) -> bool:
        pieza = self.mira()
        if pieza is not None and pieza.es_signo(*signos):
            self.indice += 1
            return True
        return False

    def nombre(self) -> str | None:
        pieza = self.mira()
        if pieza is not None and pieza.tipo in ("nombre", "palabra"):
            self.indice += 1
            return str(pieza.valor)
        return None

    def nombre_calificado(self) -> tuple[str, str] | None:
        """(base, tabla); base vacía si no viene calificado."""
        primero = self.nombre()
        if primero is None:
            return None
        if self.signo("."):
            segundo = self.nombre()
            if segundo is None:
                return None
            return primero, segundo
        return "", primero


def _grupos_entre_parentesis(cursor: _Cursor) -> list[list[_Pieza]] | None:
    """Grupos separados por comas dentro del paréntesis que sigue.

    Devuelve None si no hay paréntesis o no cierra. El cursor queda
    tras el cierre.
    """
    if not cursor.signo("("):
        return None
    grupos: list[list[_Pieza]] = [[]]
    profundidad = 1
    while True:
        pieza = cursor.toma()
        if pieza is None:
            return None
        if pieza.es_signo("("):
            profundidad += 1
        elif pieza.es_signo(")"):
            profundidad -= 1
            if profundidad == 0:
                return grupos
        if profundidad == 1 and pieza.es_signo(","):
            grupos.append([])
        else:
            grupos[-1].append(pieza)


# --- Valores literales ------------------------------------------------


def _numero_literal(literal: str, tabla: _Tabla) -> object:
    bajo = literal.lower()
    if bajo.startswith("0x"):
        return _binario_literal(bytes.fromhex(
            literal[2:] if len(literal[2:]) % 2 == 0 else "0" + literal[2:]), tabla)
    if bajo.startswith("0b"):
        return int(literal[2:], 2)
    if re.fullmatch(r"\d+", literal):
        return int(literal)
    try:
        exacto = Decimal(literal)
    except InvalidOperation:
        raise _NoLiteral(literal) from None
    numero = float(exacto)
    if numero != numero or numero in (float("inf"), float("-inf")):
        tabla.contar("precision")
        return literal
    # Más precisión de la que cabe en un número: llega como texto tal
    # cual, sin redondearlo en silencio, como ya se hace en JSON.
    if Decimal(str(numero)) != exacto and len(exacto.as_tuple().digits) > 15:
        tabla.contar("precision")
        return literal
    return numero


def _binario_literal(crudo: bytes, tabla: _Tabla) -> str:
    try:
        texto = crudo.decode("utf-8")
    except UnicodeDecodeError:
        tabla.contar("binario")
        return "0x" + crudo.hex()
    tabla.contar("binario_texto")
    return texto


def _texto_guardable(texto: str, tabla: _Tabla) -> str:
    """Texto tal cual, salvo controles que no se pueden guardar."""
    limpio = "".join(
        caracter
        if caracter in "\t\n\r" or (caracter.isprintable() and caracter != "\x7f")
        else "�"
        for caracter in texto
    )
    if limpio != texto:
        tabla.contar("controles")
    if _FECHA_CERO.match(texto):
        tabla.contar("fecha_cero")
    return limpio


def _valor_literal(cursor: _Cursor, tabla: _Tabla) -> object:
    """Valor escrito literalmente o _NoLiteral si es una expresión."""
    pieza = cursor.mira()
    if pieza is None:
        raise _NoLiteral("fin de la orden")
    if pieza.es_signo("-", "+"):
        cursor.toma()
        siguiente = cursor.mira()
        if siguiente is not None and siguiente.tipo == "numero":
            cursor.toma()
            valor = _numero_literal(str(siguiente.valor), tabla)
            if isinstance(valor, str):
                return ("-" if pieza.valor == "-" else "") + valor
            return -valor if pieza.valor == "-" else valor
        raise _NoLiteral("signo sin número")
    if pieza.es_signo("("):
        cursor.toma()
        valor = _valor_literal(cursor, tabla)
        if not cursor.signo(")"):
            raise _NoLiteral("paréntesis con una expresión")
        return valor
    cursor.toma()
    if pieza.tipo == "texto":
        texto = str(pieza.valor)
        # Textos seguidos se unen en MySQL: 'a' 'b' es «ab».
        while True:
            siguiente = cursor.mira()
            if siguiente is not None and siguiente.tipo == "texto":
                cursor.toma()
                texto += str(siguiente.valor)
            else:
                break
        return _texto_guardable(texto, tabla)
    if pieza.tipo == "numero":
        return _numero_literal(str(pieza.valor), tabla)
    if pieza.tipo == "binario":
        clase, crudo = pieza.valor  # type: ignore[misc]
        if clase == "bits":
            if not re.fullmatch(r"[01]*", crudo):
                raise _NoLiteral("bits que no son ceros y unos")
            return int(crudo or "0", 2)
        if not re.fullmatch(r"[0-9a-fA-F]*", crudo):
            raise _NoLiteral("hexadecimal que no vale")
        return _binario_literal(bytes.fromhex(
            crudo if len(crudo) % 2 == 0 else "0" + crudo), tabla)
    if pieza.tipo == "palabra":
        palabra = str(pieza.valor).upper()
        if palabra == "NULL":
            return None
        if palabra == "TRUE":
            return True
        if palabra == "FALSE":
            return False
        if palabra == "DEFAULT":
            return _VALOR_POR_DEFECTO
        if palabra in ("DATE", "TIME", "TIMESTAMP", "DATETIME"):
            siguiente = cursor.mira()
            if siguiente is not None and siguiente.tipo == "texto":
                cursor.toma()
                return _texto_guardable(str(siguiente.valor), tabla)
        raise _NoLiteral(palabra)
    raise _NoLiteral(str(pieza.valor))


# --- Definición de tabla ----------------------------------------------

_NO_ES_COLUMNA = {
    "PRIMARY", "KEY", "INDEX", "UNIQUE", "CONSTRAINT", "FOREIGN",
    "CHECK", "FULLTEXT", "SPATIAL",
}


def _defecto_de_columna(piezas: list[_Pieza], tabla: _Tabla) -> object:
    """Valor por defecto literal de la definición, si lo trae."""
    for indice, pieza in enumerate(piezas):
        if not pieza.es_palabra("DEFAULT"):
            continue
        resto = _Cursor(piezas[indice + 1:])
        primera = resto.mira()
        if primera is not None and primera.es_palabra(
            "CURRENT_TIMESTAMP", "CURRENT_DATE", "CURRENT_TIME",
            "NOW", "UUID", "LOCALTIME", "LOCALTIMESTAMP",
        ):
            return _DEFECTO_MOMENTO
        try:
            valor = _valor_literal(resto, tabla)
        except _NoLiteral:
            return _DEFECTO_MOMENTO
        if valor is _VALOR_POR_DEFECTO:
            return _SIN_DEFECTO
        return valor
    return _SIN_DEFECTO


def _leer_definicion(
    cursor: _Cursor, tabla: _Tabla
) -> None:
    """Columnas de un CREATE TABLE; el cursor va tras el nombre."""
    if cursor.palabra("AS") or cursor.palabra("LIKE") or cursor.palabra("SELECT"):
        tabla.incompleta = (
            "su definición se copia o se calcula de otra tabla dentro "
            "del archivo, no viene escrita columna a columna"
        )
        return
    grupos = _grupos_entre_parentesis(cursor)
    if grupos is None:
        raise _OrdenIlegible("la definición de la tabla no cierra")
    columnas: list[_Columna] = []
    for grupo in grupos:
        if not grupo:
            continue
        primera = grupo[0]
        if primera.tipo == "palabra" and str(primera.valor).upper() in _NO_ES_COLUMNA:
            continue
        if primera.tipo not in ("nombre", "palabra"):
            continue
        columna = _Columna(
            nombre=str(primera.valor),
            defecto=_defecto_de_columna(grupo[1:], tabla),
            automatica=any(p.es_palabra("AUTO_INCREMENT") for p in grupo),
            generada=any(p.es_palabra("GENERATED") for p in grupo),
        )
        columnas.append(columna)
    if not columnas:
        raise _OrdenIlegible("la definición no trae ninguna columna")
    tabla.columnas = columnas
    tabla.definida = True
    # Opciones de tabla tras el paréntesis: AUTO_INCREMENT=n dice por
    # qué número sigue la columna automática.
    resto = cursor.piezas[cursor.indice:]
    for indice, pieza in enumerate(resto):
        if pieza.es_palabra("AUTO_INCREMENT") and indice + 2 < len(resto) \
                and resto[indice + 1].es_signo("=") \
                and resto[indice + 2].tipo == "numero":
            tabla.siguiente_automatico = int(str(resto[indice + 2].valor))


# --- Filas -------------------------------------------------------------


def _valor_de_columna_sin_nombrar(tabla: _Tabla, columna: _Columna) -> object:
    if columna.automatica:
        valor = tabla.siguiente_automatico
        tabla.siguiente_automatico += 1
        return valor
    if columna.generada:
        tabla.contar("generada")
        return None
    if columna.defecto is _DEFECTO_MOMENTO:
        tabla.contar("defecto_momento")
        return None
    if columna.defecto is _SIN_DEFECTO:
        return None
    return columna.defecto


def _anotar_fila(
    tabla: _Tabla,
    valores: dict[int, object],
    guardar: bool,
    guardadas: list[int],
) -> None:
    fila: list = []
    for indice, columna in enumerate(tabla.columnas):
        if indice in valores and valores[indice] is not _VALOR_POR_DEFECTO:
            valor = valores[indice]
            if columna.automatica and (valor is None or valor == 0):
                valor = _valor_de_columna_sin_nombrar(tabla, columna)
            elif columna.automatica and isinstance(valor, int):
                tabla.siguiente_automatico = max(
                    tabla.siguiente_automatico, valor + 1)
            fila.append(valor)
        else:
            fila.append(_valor_de_columna_sin_nombrar(tabla, columna))
    tabla.total_filas += 1
    if guardar and len(tabla.filas) < LIMITE_FILAS_LLEGADA:
        tabla.filas.append(fila)
        guardadas[0] += 1


def _indices_de_columnas(
    tabla: _Tabla, nombres: list[str] | None
) -> list[int]:
    """Índice de cada columna nombrada; añade las que no estaban."""
    if nombres is None:
        return list(range(len(tabla.columnas)))
    indices: list[int] = []
    vistos: set[int] = set()
    for nombre in nombres:
        indice = next(
            (i for i, c in enumerate(tabla.columnas)
             if c.nombre.casefold() == nombre.casefold()),
            None,
        )
        if indice is None:
            indice = len(tabla.columnas)
            tabla.columnas.append(_Columna(nombre=nombre))
            for fila in tabla.filas:
                fila.append(None)
            aviso = (
                f"La columna «{nombre}» no estaba en la definición de "
                f"«{tabla.nombre}» y se ha añadido al final, vacía en "
                "las filas anteriores."
            )
            if aviso not in tabla.avisos:
                tabla.avisos.append(aviso)
        if indice in vistos:
            raise _OrdenIlegible(
                f"la columna «{nombre}» viene nombrada dos veces en "
                "las mismas filas"
            )
        vistos.add(indice)
        indices.append(indice)
    return indices


def _leer_filas(
    cursor: _Cursor,
    tabla: _Tabla,
    nombres: list[str] | None,
    guardar: bool,
    guardadas: list[int],
) -> None:
    """Filas VALUES (...), (...) o SET columna = valor."""
    if cursor.palabra("SET"):
        valores: dict[int, object] = {}
        nombres_set: list[str] = []
        crudos: list[object] = []
        while True:
            nombre = cursor.nombre()
            if nombre is None or not cursor.signo("="):
                raise _OrdenIlegible("una asignación de fila no encaja")
            nombres_set.append(nombre)
            crudos.append(_valor_literal(cursor, tabla))
            if not cursor.signo(","):
                break
        indices = _indices_de_columnas(tabla, nombres_set)
        valores = dict(zip(indices, crudos, strict=True))
        _anotar_fila(tabla, valores, guardar, guardadas)
        _resto_de_filas(cursor, tabla)
        return
    if not cursor.palabra("VALUES", "VALUE"):
        if cursor.palabra("SELECT", "WITH", "TABLE"):
            tabla.incompleta = (
                "sus filas no vienen escritas en el archivo, se "
                "generan con fórmulas al ejecutarlo en MySQL, y aquí "
                "no se ejecuta nada del archivo"
            )
            return
        raise _OrdenIlegible("las filas no vienen escritas tras VALUES")
    if nombres is None and not tabla.definida:
        tabla.incompleta = (
            "vienen filas sin la definición de la tabla ni los "
            "nombres de sus columnas, y no se pueden inventar"
        )
        return
    indices = _indices_de_columnas(tabla, nombres)
    while True:
        if not cursor.signo("("):
            raise _OrdenIlegible("una fila no empieza con paréntesis")
        crudos = []
        if not cursor.signo(")"):
            while True:
                crudos.append(_valor_literal(cursor, tabla))
                if cursor.signo(","):
                    continue
                if cursor.signo(")"):
                    break
                raise _OrdenIlegible("una fila trae algo que no encaja")
        if nombres is not None and len(crudos) != len(indices):
            raise _OrdenIlegible(
                f"una fila trae {len(crudos)} valores para "
                f"{len(indices)} columnas nombradas"
            )
        if nombres is None and len(crudos) != len(tabla.columnas):
            # Sin lista de columnas la fila ha de traer un valor por
            # columna, como en MySQL: una fila corta no se rellena
            # con vacío ni con el valor por defecto en silencio.
            valores_texto = (
                "1 valor" if len(crudos) == 1
                else f"{len(crudos)} valores"
            )
            columnas_texto = (
                "1 columna" if len(tabla.columnas) == 1
                else f"{len(tabla.columnas)} columnas"
            )
            raise _OrdenIlegible(
                f"una fila trae {valores_texto} y la tabla tiene {columnas_texto}"
            )
        valores = dict(zip(indices, crudos, strict=False))
        _anotar_fila(tabla, valores, guardar, guardadas)
        if cursor.signo(","):
            continue
        break
    _resto_de_filas(cursor, tabla)


def _resto_de_filas(cursor: _Cursor, tabla: _Tabla) -> None:
    """Lo que sigue a las filas: ON DUPLICATE KEY UPDATE y similares."""
    resto = cursor.piezas[cursor.indice:]
    if not resto:
        return
    palabras = [
        str(p.valor).upper() for p in resto if p.tipo == "palabra"
    ]
    if "DUPLICATE" in palabras:
        tabla.contar("duplicada")
        return
    raise _OrdenIlegible("tras las filas viene algo que no se entiende")


# --- El volcado entero -------------------------------------------------


class _Volcado:
    def __init__(self, nombre: str, elegida: str | None) -> None:
        self.nombre = nombre
        self.elegida = elegida
        self.tablas: dict[tuple[str, str], _Tabla] = {}
        self.orden: list[_Tabla] = []
        self.base_actual = ""
        self.partes: list[str] = []
        self.guardadas = [0]

    def tabla(self, base: str, nombre: str) -> _Tabla:
        base = base or self.base_actual
        clave = (base.casefold(), nombre.casefold())
        tabla = self.tablas.get(clave)
        if tabla is None:
            tabla = _Tabla(base=base, nombre=nombre)
            self.tablas[clave] = tabla
            self.orden.append(tabla)
        return tabla

    def guardar_filas(self, tabla: _Tabla) -> bool:
        if self.elegida is not None:
            # La elegida puede venir calificada con su base aunque al
            # leer sus filas aún no se sepa si hará falta calificarla
            # (la tabla repetida puede venir después en el archivo).
            return self.elegida in (
                tabla.nombre, f"{tabla.base}.{tabla.nombre}")
        return self.guardadas[0] < _MAX_FILAS_GUARDADAS_SIN_ELECCION

    def _calificar(self) -> bool:
        nombres = [t.nombre.casefold() for t in self.orden]
        return len(nombres) != len(set(nombres)) or any(
            t.base and t.base.casefold() != self.base_actual.casefold()
            for t in self.orden
        )

    def _mostrar(self, tabla: _Tabla) -> str:
        return tabla.mostrar(self._calificar())

    def parte(self, texto: str) -> None:
        if texto not in self.partes:
            self.partes.append(texto)

    def procesar(self, orden: str) -> None:
        piezas = _piezas(orden)
        if not piezas:
            return
        cursor = _Cursor(piezas)
        primera = piezas[0]
        if primera.tipo != "palabra":
            self.parte("una orden que no se entiende")
            return
        palabra = str(primera.valor).upper()
        if palabra in _ANDAMIAJE:
            if palabra == "USE":
                cursor.toma()
                base = cursor.nombre()
                if base:
                    self.base_actual = base
            return
        if palabra == "WITH":
            # Consulta de comprobación con WITH: no lleva datos. Un
            # WITH que alimenta un INSERT empieza por INSERT.
            return
        if palabra == "CREATE":
            self._crear(cursor)
        elif palabra == "DROP":
            self._borrar(cursor)
        elif palabra == "TRUNCATE":
            cursor.toma()
            cursor.palabra("TABLE")
            calificado = cursor.nombre_calificado()
            if calificado:
                tabla = self.tabla(*calificado)
                self.guardadas[0] -= len(tabla.filas)
                tabla.filas = []
                tabla.total_filas = 0
        elif palabra in ("INSERT", "REPLACE"):
            self._insertar(cursor, reemplaza=palabra == "REPLACE")
        elif palabra == "ALTER":
            self._alterar(cursor)
        elif palabra in ("UPDATE", "DELETE"):
            self.parte("órdenes de cambiar o borrar filas ya creadas")
        elif palabra == "CALL":
            self.parte("una llamada a un procedimiento")
        elif palabra in ("GRANT", "REVOKE"):
            self.parte("órdenes de usuarios y permisos")
        else:
            self.parte(f"una orden que no se entiende («{palabra}…»)")

    def _crear(self, cursor: _Cursor) -> None:
        cursor.toma()  # CREATE
        cursor.palabra("OR")
        cursor.palabra("REPLACE")
        cursor.palabra("TEMPORARY")
        if cursor.palabra("ALGORITHM"):
            # CREATE ALGORITHM=... DEFINER=... VIEW nombre AS ...:
            # lo que no se trae es la vista, y se nombra como tal.
            while cursor.mira() is not None and not cursor.mira().es_palabra(
                "VIEW", "TRIGGER", "PROCEDURE", "FUNCTION", "EVENT",
            ):
                cursor.toma()
        cursor.palabra("DEFINER")
        if cursor.signo("="):
            # DEFINER=`usuario`@`equipo`: se salta hasta lo que crea.
            while cursor.mira() is not None and not cursor.mira().es_palabra(
                "TABLE", "VIEW", "TRIGGER", "PROCEDURE", "FUNCTION", "EVENT",
            ):
                cursor.toma()
        siguiente = cursor.mira()
        if siguiente is None:
            self.parte("una orden que no se entiende («CREATE…»)")
            return
        if siguiente.es_palabra("DATABASE", "SCHEMA"):
            return
        if siguiente.es_palabra("TABLE"):
            cursor.toma()
            si_no_existe = False
            if cursor.palabra("IF"):
                cursor.palabra("NOT")
                cursor.palabra("EXISTS")
                si_no_existe = True
            calificado = cursor.nombre_calificado()
            if calificado is None:
                self.parte("una tabla sin nombre que no se entiende")
                return
            tabla = self.tabla(*calificado)
            if tabla.definida and si_no_existe:
                return
            if tabla.definida or tabla.total_filas:
                self.parte(
                    f"una segunda definición de la tabla «{tabla.nombre}» "
                    "sin borrar la primera"
                )
                return
            try:
                _leer_definicion(cursor, tabla)
            except _OrdenIlegible as error:
                tabla.incompleta = str(error)
            return
        if siguiente.tipo == "palabra" and str(siguiente.valor).upper() in _PARTE_POR_ORDEN:
            clase = str(siguiente.valor).upper()
            cursor.toma()
            cursor.palabra("IF")
            cursor.palabra("NOT")
            cursor.palabra("EXISTS")
            calificado = cursor.nombre_calificado()
            nombre = calificado[1] if calificado else ""
            self.parte(
                f"{_PARTE_POR_ORDEN[clase]} «{nombre}»" if nombre
                else _PARTE_POR_ORDEN[clase]
            )
            return
        if siguiente.es_palabra("USER", "ROLE"):
            self.parte("órdenes de usuarios y permisos")
            return
        if siguiente.es_palabra("INDEX", "UNIQUE", "FULLTEXT", "SPATIAL"):
            return  # Un índice no lleva filas: andamiaje.
        self.parte(
            f"una orden que no se entiende («CREATE "
            f"{str(siguiente.valor).upper()}…»)"
        )

    def _borrar(self, cursor: _Cursor) -> None:
        cursor.toma()  # DROP
        siguiente = cursor.mira()
        if siguiente is not None and siguiente.es_palabra("DATABASE", "SCHEMA"):
            cursor.toma()
            if cursor.palabra("IF"):
                cursor.palabra("EXISTS")
            base = cursor.nombre() or ""
            for tabla in list(self.orden):
                if not base or tabla.base.casefold() == base.casefold():
                    self.guardadas[0] -= len(tabla.filas)
                    self.orden.remove(tabla)
                    self.tablas.pop(tabla.clave, None)
            if base.casefold() == self.base_actual.casefold():
                self.base_actual = ""
            return
        if siguiente is not None and siguiente.es_palabra("TABLE"):
            cursor.toma()
            if cursor.palabra("IF"):
                cursor.palabra("EXISTS")
            while True:
                calificado = cursor.nombre_calificado()
                if calificado is None:
                    break
                base, nombre = calificado
                clave = ((base or self.base_actual).casefold(), nombre.casefold())
                tabla = self.tablas.pop(clave, None)
                if tabla is not None:
                    self.guardadas[0] -= len(tabla.filas)
                    self.orden.remove(tabla)
                if not cursor.signo(","):
                    break
            return
        # DROP VIEW/TRIGGER/... de andamiaje: lo que no se trae es lo
        # que se crea después, y eso ya se nombra al crearlo.

    def _alterar(self, cursor: _Cursor) -> None:
        cursor.toma()  # ALTER
        if not cursor.palabra("TABLE"):
            self.parte("un cambio que no se entiende («ALTER…»)")
            return
        calificado = cursor.nombre_calificado()
        resto = " ".join(
            str(p.valor).upper() for p in cursor.piezas[cursor.indice:]
            if p.tipo == "palabra"
        )
        andamiaje = (
            "DISABLE KEYS", "ENABLE KEYS", "ADD PRIMARY KEY", "ADD KEY",
            "ADD INDEX", "ADD UNIQUE", "ADD CONSTRAINT", "ADD FOREIGN",
            "ADD FULLTEXT", "ADD SPATIAL", "AUTO_INCREMENT",
        )
        if any(marca in resto for marca in andamiaje) and not any(
            marca in resto
            for marca in ("ADD COLUMN", "DROP COLUMN", "CHANGE", "RENAME")
        ):
            # AUTO_INCREMENT=n tras las filas dice por dónde sigue la
            # columna automática si el volcado continúa.
            if calificado and "AUTO_INCREMENT" in resto:
                tabla = self.tabla(*calificado)
                piezas_resto = cursor.piezas[cursor.indice:]
                for indice, pieza in enumerate(piezas_resto):
                    if pieza.es_palabra("AUTO_INCREMENT") \
                            and indice + 2 < len(piezas_resto) \
                            and piezas_resto[indice + 1].es_signo("=") \
                            and piezas_resto[indice + 2].tipo == "numero":
                        tabla.siguiente_automatico = max(
                            tabla.siguiente_automatico,
                            int(str(piezas_resto[indice + 2].valor)))
            return
        nombre = calificado[1] if calificado else ""
        self.parte(
            f"un cambio de definición de la tabla «{nombre}»" if nombre
            else "un cambio de definición de una tabla"
        )

    def _insertar(self, cursor: _Cursor, *, reemplaza: bool) -> None:
        cursor.toma()  # INSERT o REPLACE
        cursor.palabra("LOW_PRIORITY", "DELAYED", "HIGH_PRIORITY")
        ignora = cursor.palabra("IGNORE")
        cursor.palabra("INTO")
        calificado = cursor.nombre_calificado()
        if calificado is None:
            self.parte("unas filas sin tabla que no se entienden")
            return
        tabla = self.tabla(*calificado)
        if reemplaza:
            tabla.contar("reemplaza")
        if ignora:
            tabla.contar("ignora")
        nombres: list[str] | None = None
        if cursor.mira() is not None and cursor.mira().es_signo("("):
            grupos = _grupos_entre_parentesis(cursor)
            if grupos is None:
                tabla.incompleta = "la lista de columnas de sus filas no cierra"
                return
            nombres = []
            for grupo in grupos:
                if len(grupo) == 1 and grupo[0].tipo in ("nombre", "palabra"):
                    nombres.append(str(grupo[0].valor))
                else:
                    tabla.incompleta = (
                        "la lista de columnas de sus filas trae algo "
                        "que no es un nombre de columna"
                    )
                    return
        if tabla.incompleta:
            return
        try:
            _leer_filas(
                cursor, tabla, nombres,
                self.guardar_filas(tabla), self.guardadas,
            )
        except _NoLiteral:
            tabla.incompleta = (
                "trae valores que son fórmulas o funciones, no valores "
                "escritos tal cual"
            )
        except _OrdenIlegible as error:
            tabla.incompleta = str(error)


def _miles(numero: int) -> str:
    return f"{numero:,}".replace(",", ".")


def _avisos_de_tabla(tabla: _Tabla, mostrar: str) -> list[str]:
    avisos: list[str] = []
    if tabla.total_filas == 0:
        avisos.append(
            f"Se ha cargado la tabla «{mostrar}» del volcado, que venía "
            "sin filas: llegan solo sus columnas."
        )
    elif tabla.total_filas == 1:
        avisos.append(
            f"Se ha cargado la tabla «{mostrar}» del volcado, con 1 fila "
            "tal cual venía escrita."
        )
    else:
        avisos.append(
            f"Se ha cargado la tabla «{mostrar}» del volcado, con "
            f"{_miles(tabla.total_filas)} filas tal cual venían escritas."
        )
    avisos.extend(tabla.avisos)
    contadores = tabla.contadores
    if contadores.get("fecha_cero"):
        cantidad = contadores["fecha_cero"]
        avisos.append(
            "Hay 1 fecha a cero de MySQL («0000-00-00»): ha llegado "
            "como ese texto, sin convertirla en vacío ni en una fecha "
            "inventada; revísala en Trabajo."
            if cantidad == 1 else
            f"Hay {cantidad} fechas a cero de MySQL («0000-00-00»): han "
            "llegado como ese texto, sin convertirlas en vacío ni en "
            "fechas inventadas; revísalas en Trabajo."
        )
    if contadores.get("precision"):
        cantidad = contadores["precision"]
        avisos.append(
            "Hay 1 número con más precisión de la que cabe en un "
            "número: ha llegado como texto, tal cual venía, para no "
            "redondearlo en silencio."
            if cantidad == 1 else
            f"Hay {cantidad} números con más precisión de la que cabe "
            "en un número: han llegado como texto, tal cual venían, "
            "para no redondearlos en silencio."
        )
    if contadores.get("binario"):
        cantidad = contadores["binario"]
        avisos.append(
            "Hay 1 valor binario que no es texto: ha llegado en "
            "hexadecimal (empieza por «0x») para no perderlo."
            if cantidad == 1 else
            f"Hay {cantidad} valores binarios que no son texto: han "
            "llegado en hexadecimal (empiezan por «0x») para no perderlos."
        )
    if contadores.get("binario_texto"):
        cantidad = contadores["binario_texto"]
        avisos.append(
            "Hay 1 valor binario que era texto: ha llegado como texto, "
            "tal cual se leía."
            if cantidad == 1 else
            f"Hay {cantidad} valores binarios que eran texto: han "
            "llegado como texto, tal cual se leían."
        )
    if contadores.get("controles"):
        avisos.append(
            "Hay textos con caracteres de control que no se pueden "
            "guardar (como el carácter nulo): han llegado con «�» en "
            "su sitio; revísalos en Trabajo."
        )
    if contadores.get("defecto_momento"):
        avisos.append(
            "Hay columnas cuyo valor por defecto depende del momento "
            "de cargarlas en MySQL (como la hora actual): han llegado "
            "vacías, sin inventar esa hora."
        )
    if contadores.get("generada"):
        avisos.append(
            "Hay columnas que MySQL calcula con una fórmula: han "
            "llegado vacías, porque aquí no se ejecuta nada del archivo."
        )
    if contadores.get("ignora") or contadores.get("reemplaza") \
            or contadores.get("duplicada"):
        avisos.append(
            "Algunas filas venían con orden de descartar o sustituir "
            "las que repitieran clave en MySQL: aquí han llegado tal "
            "cual vienen escritas, sin descartar ni sustituir ninguna; "
            "revísalas en Trabajo si alguna se repite."
        )
    return avisos


def _motivo_no_traida(tabla: _Tabla, mostrar: str) -> str:
    motivo = tabla.incompleta or "no se puede leer tal cual"
    if motivo.startswith("sus filas no vienen escritas"):
        return (
            f"La tabla «{mostrar}» no se ha traído: {motivo}. Si la "
            "necesitas, pide esa tabla ya hecha, en un volcado o en CSV."
        )
    return (
        f"La tabla «{mostrar}» no se ha traído entera: {motivo}, y no "
        "se carga media tabla en silencio."
    )


def _leer_volcado_sql(
    nombre: str, contenido: bytes, opciones: dict | None
) -> tuple[list[str], list[dict], list[str]]:
    """Lee una tabla de un volcado de MySQL, en bruto y sin ejecutar.

    Con varias tablas se pide elegir (tipo ``volcado_sql``; respuesta en
    ``opciones["tabla_volcado"]``). La tabla elegida llega con sus
    columnas de la definición y sus filas tal cual vienen escritas;
    las partes que no son filas escritas se nombran en los avisos.
    """
    try:
        texto, aviso_codificacion = _decodificar_texto_heredado(
            nombre, contenido, "volcado de MySQL")
    except ValueError:
        # Ni UTF-8 ni el ANSI de Windows lo leen como texto: no es un
        # problema de codificación que se arregle re-guardando, es un
        # binario renombrado a .sql (una imagen, otro formato) o un
        # archivo corrupto, y se dice así, sin cargar nada.
        raise _error_lectura(
            nombre,
            "no parece un volcado de MySQL en texto: puede ser un "
            "archivo binario (como una imagen u otro formato) "
            "renombrado a .sql, o venir corrupto. Comprueba que es un "
            "volcado de MySQL completo y vuelve a subirlo. "
            "No se ha cargado nada.",
        ) from None
    elegida = (opciones or {}).get("tabla_volcado")
    volcado = _Volcado(nombre, elegida)
    for orden in _separar_ordenes(nombre, texto):
        volcado.procesar(orden)
    tablas = volcado.orden
    if not tablas:
        motivo = (
            "solo trae consultas u órdenes sueltas, ninguna tabla"
            if texto.strip() else "está vacío"
        )
        raise _error_lectura(
            nombre,
            f"no trae ninguna tabla con filas que cargar: {motivo}. Un "
            "volcado de MySQL trae la definición de cada tabla y sus "
            "filas escritas. No se ha cargado nada.",
        )
    mostrar = {id(tabla): volcado._mostrar(tabla) for tabla in tablas}
    if elegida is not None and elegida not in mostrar.values():
        raise _error_eleccion_ausente(
            nombre,
            f"el volcado no trae una tabla llamada «{elegida}»; las que "
            f"trae son: {', '.join('«' + m + '»' for m in mostrar.values())}. "
            "No se ha cargado nada.",
        )
    if elegida is None and len(tablas) > 1:
        detalle = "; ".join(
            f"«{mostrar[id(tabla)]}», "
            + ("sin filas" if tabla.total_filas == 0
               else "1 fila" if tabla.total_filas == 1
               else f"{_miles(tabla.total_filas)} filas")
            + (" (no se puede traer: se genera con fórmulas)"
               if tabla.incompleta
               and tabla.incompleta.startswith("sus filas no vienen")
               else " (no se puede traer entera)" if tabla.incompleta else "")
            for tabla in tablas
        )
        raise EleccionNecesariaError(
            f"No se ha podido leer el archivo «{nombre}»: el volcado "
            f"trae {len(tablas)} tablas y hay que elegir cuáles cargar "
            f"({detalle}). No se ha cargado nada.",
            {
                "tipo": "volcado_sql",
                "titulo": "El volcado trae varias tablas: elige cuáles cargar",
                "opciones": [mostrar[id(tabla)] for tabla in tablas],
            },
        )
    tabla = (
        next(t for t in tablas if mostrar[id(t)] == elegida)
        if elegida is not None else tablas[0]
    )
    nombre_tabla = mostrar[id(tabla)]
    if tabla.incompleta:
        raise _error_lectura(
            nombre, _motivo_no_traida(tabla, nombre_tabla) + " No se ha cargado nada."
        )
    if not tabla.columnas:
        raise _error_lectura(
            nombre,
            f"la tabla «{nombre_tabla}» no trae ninguna columna que "
            "cargar. No se ha cargado nada.",
        )
    if tabla.total_filas > LIMITE_FILAS_LLEGADA:
        raise _error_limite_filas(nombre)
    avisos = _avisos_de_tabla(tabla, nombre_tabla)
    for otra in tablas:
        if otra is not tabla and otra.incompleta:
            avisos.append(_motivo_no_traida(otra, mostrar[id(otra)]))
    if volcado.partes:
        cantidad = len(volcado.partes)
        avisos.append(
            f"El archivo trae además {cantidad} "
            + ("parte que no es" if cantidad == 1 else "partes que no son")
            + " filas de una tabla y no se "
            + ("ha traído" if cantidad == 1 else "han traído")
            + f": {'; '.join(volcado.partes)}. Solo se cargan las filas "
            "escritas de la tabla elegida."
        )
    if aviso_codificacion:
        avisos.append(aviso_codificacion)
    avisos_renombre: list[str] = []
    columnas = _nombres_unicos(
        [columna.nombre for columna in tabla.columnas], avisos_renombre)
    avisos.extend(avisos_renombre)
    filas = [
        {
            columna: fila[indice] if indice < len(fila) else None
            for indice, columna in enumerate(columnas)
        }
        for fila in tabla.filas
    ]
    return columnas, filas, avisos
