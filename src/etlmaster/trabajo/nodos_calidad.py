"""Comprobar calidad: reglas por columna y patrones seguros."""

import re
from datetime import datetime
from decimal import Decimal

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    convertir,
    encaja,
    es_correo_valido,
    es_vacio,
    nombre_visible_tipo,
)

from .nodos_ayudas import (
    _TIPOS_TEXTO,
    _columna_existente,
    _es_si,
    _nombre_nueva_columna,
    particionar,
)
from .nodos_comprobar_datos import (
    _es_cif,
    _es_codigo_postal,
    _es_dni,
    _es_ean13,
    _es_iban,
    _es_ip,
    _es_isbn13,
    _es_matricula,
    _es_nie,
    _es_nif,
    _es_telefono,
    _es_url,
    _es_uuid,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)


def _es_telefono_amplio(texto: str) -> bool:
    """Teléfono español o internacional con prefijo de país.

    Sin prefijo manda la regla española (9 cifras
    empezando por 6, 7, 8 o 9). Con «+» o «00» se acepta la forma
    internacional habitual: prefijo de país y número, de 7 a 15 cifras
    en total y sin empezar por cero. Es una comprobación de forma, no
    de que el número exista.
    """
    limpio = re.sub(r"[\s.()-]", "", texto.strip())
    if limpio.startswith("+"):
        return re.fullmatch(r"\+[1-9]\d{6,14}", limpio) is not None
    if limpio.startswith("00"):
        return re.fullmatch(r"00[1-9]\d{6,14}", limpio) is not None
    return _es_telefono(texto)


# Formatos de «Comprobar calidad»: etiqueta llana y comprobación real.
_FORMATOS_CALIDAD = {
    "dni": ("un DNI válido (8 cifras y letra, como 12345678Z)", _es_dni),
    "nif": ("un NIF válido", _es_nif),
    "nie": ("un NIE válido", _es_nie),
    "cif": ("un CIF válido", _es_cif),
    "iban": ("un IBAN válido", _es_iban),
    "correo": ("un correo válido", lambda texto: es_correo_valido(texto.strip())),
    "telefono": ("un teléfono válido con prefijo, como +34 612 345 678", _es_telefono_amplio),
    "telefono_es": ("un teléfono español válido, como 612 345 678", _es_telefono),
    "codigo_postal": ("un código postal válido", _es_codigo_postal),
    "matricula": ("una matrícula válida", _es_matricula),
    "ean13": ("un código de barras EAN-13 válido", _es_ean13),
    "isbn13": ("un ISBN-13 válido", _es_isbn13),
    "uuid": ("un UUID válido", _es_uuid),
    "url": ("una dirección web válida", _es_url),
    "ip": ("una dirección IP válida", _es_ip),
}

# Reglas por tipo/naturaleza (estilo Data Validator): el editor ofrece
# solo las que encajan con el tipo de la columna elegida, y aquí se
# comprueban de verdad. «valor» guarda el formato elegido en las
# reglas de formato y el mínimo en longitud; «valor2», el máximo.
_REGLAS_CALIDAD = (
    "obligatorio",
    "rango",
    "lista",
    "patron",
    "longitud",
    "decimales",
    "unico",
    "positivo",
    "no_negativo",
    "distinto_cero",
    "comparar_columna",
    "obligatorio_si",
)
# Reglas de la antigua fusión: ya no se aceptan en calidad; el tipo,
# el formato y los documentos viven en «Comprobar datos».
_REGLAS_FUSIONADAS = (
    "tipo_correcto",
    "formato_fecha",
    "formato_numero",
    "formato_texto",
    "formato_bool",
    "formato_hora",
    *_FORMATOS_CALIDAD,
)

_FORMATOS_FECHA = {
    "dd/mm/aaaa": ("%d/%m/%Y", "día/mes/año, como 31/12/2026"),
    "dd-mm-aaaa": ("%d-%m-%Y", "día-mes-año, como 31-12-2026"),
    "aaaa-mm-dd": ("%Y-%m-%d", "año-mes-día, como 2026-12-31"),
    "dd.mm.aaaa": ("%d.%m.%Y", "día.mes.año, como 31.12.2026"),
    "dd/mm/aa": ("%d/%m/%y", "día/mes/año corto, como 31/12/26"),
    "con_hora": ("%d/%m/%Y %H:%M", "fecha y hora, como 31/12/2026 09:30"),
    "iso_hora": ("%Y-%m-%dT%H:%M:%S", "fecha y hora ISO, como 2026-12-31T09:30:00"),
}
_FORMATOS_NUMERO = {
    "es": "español, como 1.234,56",
    "en": "inglés, como 1,234.56",
    "entero": "sin decimales, como 1234",
    "porcentaje": "con signo %, como 28,5 %",
    "moneda": "con euro, como 1.234,56 €",
}
_FORMATOS_TEXTO = {
    "mayusculas": "todo en mayúsculas",
    "minusculas": "todo en minúsculas",
    "titulo": "cada palabra con mayúscula inicial",
    "sin_espacios_extremos": "sin espacios al principio ni al final",
    "solo_letras": "solo letras y espacios",
    "alfanumerico": "solo letras, cifras y espacios",
}
_FORMATOS_HORA = {
    "hh:mm": "hora con dos cifras, como 09:30",
    "h:mm": "hora como 9:30",
    "hh:mm:ss": "hora con segundos, como 09:30:05",
}
_FORMATOS_BOOL = {
    "si_no": "sí o no",
    "true_false": "true o false",
    "1_0": "1 o 0",
    "s_n": "S o N",
}


def _valor_rango(columna: Columna, crudo: object, papel: str) -> object:
    """Límite de rango convertido al tipo de la columna, o error llano."""
    if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
        return None
    try:
        convertido = convertir(crudo, columna.tipo)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        raise ValueError(
            f"El {papel} del rango de «{columna.nombre}» no es "
            f"{nombre_visible_tipo(columna.tipo)}: escribe un valor de ese tipo."
        ) from None
    if isinstance(convertido, int | float) and not isinstance(convertido, bool):
        return Decimal(str(convertido))
    return convertido


def _comparable_rango(columna: Columna, valor: object) -> object:
    """Valor de la fila comparable con los límites, o ``None`` si no encaja."""
    try:
        convertido = convertir(valor, columna.tipo)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return None
    if isinstance(convertido, int | float) and not isinstance(convertido, bool):
        return Decimal(str(convertido))
    return convertido


# Descriptor de un átomo de un carácter para el análisis ReDoS:
# (negado, rangos, categorías, ignorar_caso, solo_ascii). «negado» es
# [^...], [^a] o el punto sin DOTALL (todo menos el salto de línea).
_Descriptor = tuple[bool, tuple, tuple, bool, bool]

# Representantes de cada combinación de propiedades que distingue
# ``re`` (cifra/palabra/espacio/salto, ASCII o no): con ellos se decide
# si dos categorías se solapan y si una cubre a otra.
_REPRESENTANTES = tuple(ord(caracter) for caracter in "05aAzZ_éÉ \t\n\r\xa0!€٥")


def _categoria_coincide(nombre: str, codigo: int, solo_ascii: bool) -> bool:
    """Si un carácter cae en una categoría de ``re`` (``\\d``, ``\\W``…)."""
    negada = nombre.startswith("NOT_")
    base = nombre[4:] if negada else nombre
    caracter = chr(codigo)
    if base == "DIGIT":
        dentro = 48 <= codigo <= 57 if solo_ascii else caracter.isdecimal()
    elif base == "WORD":
        dentro = (
            codigo < 128 and (caracter.isalnum() or caracter == "_")
            if solo_ascii
            else caracter == "_" or caracter.isalnum()
        )
    elif base == "SPACE":
        dentro = caracter in " \t\n\r\f\v" if solo_ascii else caracter.isspace()
    else:  # LINEBREAK
        dentro = codigo == 10
    return not dentro if negada else dentro


# Equivalencias especiales de IGNORECASE que lower/upper no dan.
_VARIANTES_CASO = {
    0x130: (0x69, 0x49, 0x131),
    0x131: (0x69, 0x49, 0x130),
    0x69: (0x130, 0x131),
    0x49: (0x130, 0x131),
    0x17F: (0x73, 0x53),
    0x73: (0x17F,),
    0x53: (0x17F,),
    0x212A: (0x6B, 0x4B),
    0x6B: (0x212A,),
    0x4B: (0x212A,),
}


def _descriptor_coincide(descriptor: _Descriptor, codigo: int) -> bool:
    """Si el átomo descrito acepta ese carácter."""
    negado, rangos, categorias, ignorar_caso, solo_ascii = descriptor
    variantes = {codigo}
    if ignorar_caso:
        caracter = chr(codigo)
        for variante in (caracter.lower(), caracter.upper(), caracter.casefold()):
            if len(variante) == 1:
                variantes.add(ord(variante))
        variantes.update(_VARIANTES_CASO.get(codigo, ()))
    dentro = any(
        any(inicio <= variante <= fin for inicio, fin in rangos)
        or any(_categoria_coincide(nombre, variante, solo_ascii) for nombre in categorias)
        for variante in variantes
    )
    return not dentro if negado else dentro


def _solapan_descriptores(uno: _Descriptor, otro: _Descriptor) -> bool:
    """Si dos átomos de un carácter pueden aceptar el mismo carácter.

    Ante la duda se dice que sí (se rechaza el patrón): solo se afirma
    que no se solapan cuando queda demostrado, para no romper patrones
    legítimos como ``[A-Z]+[a-z]+``, ``\\w+\\s+`` o ``[^a]+a+``.
    """
    candidatos = set(_REPRESENTANTES)
    for descriptor in (uno, otro):
        for inicio, fin in descriptor[1]:
            for codigo in (inicio - 1, inicio, inicio + 1, fin - 1, fin, fin + 1):
                if 0 <= codigo <= 0x10FFFF:
                    candidatos.add(codigo)
            # Fronteras ASCII dentro del rango (cifras, letras, espacio).
            for codigo in (9, 10, 32, 48, 57, 65, 90, 95, 97, 122):
                if inicio <= codigo <= fin:
                    candidatos.add(codigo)
    if any(
        _descriptor_coincide(uno, codigo) and _descriptor_coincide(otro, codigo)
        for codigo in candidatos
    ):
        return True
    # Sin candidato común: demostrar que no puede haberlo.
    if not uno[0] and not otro[0]:
        # Se recorren los rangos de cada uno contra el otro (las
        # categorías entre sí ya las decidieron los representantes).
        # Un rango enorme no se recorre entero: ante la duda, solapan.
        recorridos = 0
        for descriptor, contrario in ((uno, otro), (otro, uno)):
            for inicio, fin in descriptor[1]:
                recorridos += fin - inicio + 1
                if recorridos > 60_000:
                    return True
                if any(
                    _descriptor_coincide(contrario, codigo) for codigo in range(inicio, fin + 1)
                ):
                    return True
        return False
    if uno[0] and otro[0]:
        # [^A] y [^B] solo son disjuntos si A ∪ B es todo carácter.
        # Las categorías se deciden con los representantes; los rangos
        # solo pueden tapar el hueco del salto de línea (un carácter).
        positivo_uno = (False, (), uno[2], uno[3], uno[4])
        positivo_otro = (False, (), otro[2], otro[3], otro[4])
        for codigo in _REPRESENTANTES:
            if _descriptor_coincide(positivo_uno, codigo) or _descriptor_coincide(
                positivo_otro, codigo
            ):
                continue
            if codigo == 10 and (
                _descriptor_coincide((False, uno[1], (), uno[3], uno[4]), codigo)
                or _descriptor_coincide((False, otro[1], (), otro[3], otro[4]), codigo)
            ):
                continue
            return True
        return False
    # Uno negado y otro no: disjuntos solo si el positivo entero cabe
    # en lo que el negado excluye.
    negado, positivo = (uno, otro) if uno[0] else (otro, uno)
    excluido = (False, negado[1], negado[2], negado[3], negado[4])
    recorridos = 0
    for inicio, fin in positivo[1]:
        if any(
            inicio_negado <= inicio and fin <= fin_negado for inicio_negado, fin_negado in negado[1]
        ):
            continue
        recorridos += fin - inicio + 1
        if recorridos > 60_000:
            return True
        if any(not _descriptor_coincide(excluido, codigo) for codigo in range(inicio, fin + 1)):
            return True
    solo_categorias = (False, (), negado[2], negado[3], negado[4])
    for nombre in positivo[2]:
        if positivo[4] and not nombre.startswith("NOT_"):
            # Categoría ASCII positiva: conjunto finito, se enumera.
            if any(
                _categoria_coincide(nombre, codigo, True)
                and not _descriptor_coincide(excluido, codigo)
                for codigo in range(128)
            ):
                return True
            continue
        # La categoría entera debe caber en las categorías excluidas
        # (los rangos finitos no tapan una categoría infinita).
        if any(
            _categoria_coincide(nombre, codigo, positivo[4])
            and not _descriptor_coincide(solo_categorias, codigo)
            for codigo in _REPRESENTANTES
        ):
            return True
    return False


def _nombre_op(op: object) -> str:
    return getattr(op, "name", "") or ""


def _descriptor_atomo(op: object, arg: object, flags: int) -> _Descriptor | None:
    """Descriptor de un átomo de un carácter, o None si no lo es."""
    ignorar_caso = bool(flags & re.IGNORECASE)
    solo_ascii = bool(flags & re.ASCII)
    nombre = _nombre_op(op)
    if nombre == "LITERAL":
        return (False, ((arg, arg),), (), ignorar_caso, solo_ascii)  # type: ignore[arg-type]
    if nombre == "NOT_LITERAL":
        return (True, ((arg, arg),), (), ignorar_caso, solo_ascii)  # type: ignore[arg-type]
    if nombre in ("ANY", "ANY_ALL"):
        if nombre == "ANY_ALL" or flags & re.DOTALL:
            return (True, (), (), ignorar_caso, solo_ascii)
        return (True, ((10, 10),), (), ignorar_caso, solo_ascii)
    if nombre == "IN":
        negado = False
        rangos: list[tuple[int, int]] = []
        categorias: list[str] = []
        for op_item, arg_item in arg:  # type: ignore[union-attr]
            item = _nombre_op(op_item)
            if item == "NEGATE":
                negado = True
            elif item == "LITERAL":
                rangos.append((arg_item, arg_item))
            elif item in ("RANGE", "RANGE_UNI_IGNORE"):
                rangos.append((arg_item[0], arg_item[1]))
            elif item == "CATEGORY":
                categoria = _nombre_op(arg_item).removeprefix("CATEGORY_")
                categoria = categoria.removeprefix("UNI_").removeprefix("LOC_")
                categorias.append(categoria)
            else:  # átomo que no se sabe describir: alfabeto universal
                return (True, (), (), ignorar_caso, solo_ascii)
        return (negado, tuple(rangos), tuple(categorias), ignorar_caso, solo_ascii)
    return None


def _flags_subpatron(flags: int, arg: tuple) -> int:
    return (flags | (arg[1] or 0)) & ~(arg[2] or 0)


def _puede_vacio(elementos: object, flags: int) -> bool:
    """Si la secuencia puede casar sin consumir ningún carácter."""
    return all(_elemento_puede_vacio(op, arg, flags) for op, arg in elementos)  # type: ignore[union-attr]


def _elemento_puede_vacio(op: object, arg: object, flags: int) -> bool:
    nombre = _nombre_op(op)
    if nombre in ("AT", "ASSERT", "ASSERT_NOT"):
        return True
    if nombre in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"):
        return arg[0] == 0 or _puede_vacio(arg[2], flags)  # type: ignore[index]
    if nombre == "SUBPATTERN":
        return _puede_vacio(arg[3], _flags_subpatron(flags, arg))  # type: ignore[index,arg-type]
    if nombre == "BRANCH":
        return any(_puede_vacio(alternativa, flags) for alternativa in arg[1])  # type: ignore[index]
    if nombre == "ATOMIC_GROUP":
        return _puede_vacio(arg, flags)
    return False


def _alfabetos_primero(elementos: object, flags: int) -> list:
    """Alfabetos del primer carácter que la secuencia puede consumir.

    ``None`` en la lista es alfabeto desconocido: se trata como si
    solapara con todo. Una secuencia que no consume nada da ``[None]``.
    """
    alfabetos: list = []
    for op, arg in elementos:  # type: ignore[union-attr]
        nombre = _nombre_op(op)
        descriptor = _descriptor_atomo(op, arg, flags)
        if descriptor is not None:
            alfabetos.append(descriptor)
        elif nombre in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"):
            alfabetos.extend(_alfabetos_primero(arg[2], flags))  # type: ignore[index]
        elif nombre == "SUBPATTERN":
            alfabetos.extend(_alfabetos_primero(arg[3], _flags_subpatron(flags, arg)))  # type: ignore[index,arg-type]
        elif nombre == "BRANCH":
            for alternativa in arg[1]:  # type: ignore[index]
                alfabetos.extend(_alfabetos_primero(alternativa, flags))
        elif nombre == "ATOMIC_GROUP":
            alfabetos.extend(_alfabetos_primero(arg, flags))
        elif nombre in ("AT", "ASSERT", "ASSERT_NOT"):
            pass
        else:
            alfabetos.append(None)
        if not _elemento_puede_vacio(op, arg, flags):
            break
    return alfabetos or [None]


# Información de una repetición en un borde de secuencia:
# (variable, comprometida, alfabetos). Variable es que puede consumir
# distinto número de caracteres (``a+``, ``a?``, ``a{2,3}``); la exacta
# (``a{3}``) fija la frontera y no crea ambigüedad. Comprometida es la
# posesiva o la de un grupo atómico: no devuelve caracteres.
_InfoRepeticion = tuple[bool, bool, tuple]


def _info_repeticion(op: object, arg: tuple, flags: int) -> _InfoRepeticion:
    minimo, maximo, hijo = arg
    return (
        maximo != minimo,
        _nombre_op(op) == "POSSESSIVE_REPEAT",
        tuple(_alfabetos_primero(hijo, flags)),
    )


def _repeticiones_borde_secuencia(elementos: object, flags: int, desde_final: bool) -> list:
    """Repeticiones que pueden quedar pegadas al borde de la secuencia."""
    infos: list = []
    orden = list(reversed(list(elementos))) if desde_final else list(elementos)  # type: ignore[arg-type]
    for op, arg in orden:
        infos.extend(_repeticiones_borde(op, arg, flags, desde_final))
        if not _elemento_puede_vacio(op, arg, flags):
            break
    return infos


def _repeticiones_borde(op: object, arg: object, flags: int, desde_final: bool) -> list:
    nombre = _nombre_op(op)
    if nombre in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"):
        return [_info_repeticion(op, arg, flags)]  # type: ignore[arg-type]
    if nombre == "SUBPATTERN":
        return _repeticiones_borde_secuencia(
            arg[3],
            _flags_subpatron(flags, arg),
            desde_final,  # type: ignore[index,arg-type]
        )
    if nombre == "BRANCH":
        infos: list = []
        for alternativa in arg[1]:  # type: ignore[index]
            infos.extend(_repeticiones_borde_secuencia(alternativa, flags, desde_final))
        return infos
    if nombre == "ATOMIC_GROUP":
        infos = _repeticiones_borde_secuencia(arg, flags, desde_final)
        if desde_final:
            # El grupo atómico entero se compromete: su repetición del
            # final no devuelve caracteres a la siguiente.
            infos = [(variable, True, alfabetos) for variable, _c, alfabetos in infos]
        return infos
    return []


def _adyacentes_ambiguas(elementos: object, flags: int) -> bool:
    """Repeticiones seguidas que pueden repartirse los mismos caracteres.

    ``a+a+``, ``.*.*``, ``\\d+\\d+``, ``(a+)(a+)`` o ``\\w+\\s*\\w+``
    (con un separador que puede faltar en medio) hacen que un valor
    que no casa pruebe todos los repartos: con tres o más seguidas el
    tiempo se dispara. La primera posesiva o atómica no devuelve
    caracteres y rompe el reparto, y dos alfabetos que no se tocan
    (``[A-Z]+[a-z]+``) tampoco se reparten nada.
    """
    lista = list(elementos)  # type: ignore[arg-type]
    for op, arg in lista:
        nombre = _nombre_op(op)
        if nombre in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"):
            if _adyacentes_ambiguas(arg[2], flags):  # type: ignore[index]
                return True
        elif nombre == "SUBPATTERN":
            if _adyacentes_ambiguas(arg[3], _flags_subpatron(flags, arg)):  # type: ignore[index,arg-type]
                return True
        elif nombre == "BRANCH":
            if any(_adyacentes_ambiguas(alternativa, flags) for alternativa in arg[1]):  # type: ignore[index]
                return True
        elif nombre == "ATOMIC_GROUP":
            if _adyacentes_ambiguas(arg, flags):
                return True
        elif nombre in ("ASSERT", "ASSERT_NOT") and _adyacentes_ambiguas(arg[1], flags):  # type: ignore[index]
            return True
    for indice, (op, arg) in enumerate(lista):
        primeras = _repeticiones_borde(op, arg, flags, desde_final=True)
        if not primeras:
            continue
        for op_siguiente, arg_siguiente in lista[indice + 1 :]:
            segundas = _repeticiones_borde(op_siguiente, arg_siguiente, flags, desde_final=False)
            for variable, comprometida, alfabetos in primeras:
                if not variable or comprometida:
                    continue
                for variable2, _comprometida2, alfabetos2 in segundas:
                    if not variable2:
                        continue
                    if any(
                        uno is None or otro is None or _solapan_descriptores(uno, otro)
                        for uno in alfabetos
                        for otro in alfabetos2
                    ):
                        return True
            if not _elemento_puede_vacio(op_siguiente, arg_siguiente, flags):
                break
    return False


def _patron_peligroso(patron: str) -> bool:
    """Si un patrón puede tardar una eternidad con un valor hostil.

    El motor ``re`` no tiene límite de tiempo: ``(a+)+`` con 34 letras
    y una distinta cuelga la ejecución, y ``a+a+a+`` con un valor que
    no casa prueba todos los repartos entre repeticiones seguidas. Se
    rechazan cuantificadores anidados, alternancias dentro de una
    repetición, retro-referencias y repeticiones adyacentes ambiguas;
    los patrones de formato habituales (``\\d{5}``, ``[A-Z]{3}-\\d+``)
    no se ven afectados.
    """
    try:
        from re import _parser as analizador
    except ImportError:  # pragma: no cover - Python sin re._parser
        import sre_parse as analizador  # type: ignore[no-redef]

    def _ops(nodo: object):
        if isinstance(nodo, list | tuple) or type(nodo).__name__ == "SubPattern":
            if len(nodo) == 2 and hasattr(nodo[0], "name") and isinstance(nodo[0].name, str):
                yield nodo
            for parte in nodo:
                yield from _ops(parte)

    def _es_repeticion(op: object, arg: object) -> bool:
        return getattr(op, "name", "") in ("MAX_REPEAT", "MIN_REPEAT") and isinstance(arg, tuple)

    try:
        arbol = analizador.parse(patron)
    except Exception:
        return False  # re.compile dará el error llano de patrón
    for op, arg in _ops(arbol):
        if getattr(op, "name", "") in ("GROUPREF", "GROUPREF_EXISTS"):
            return True
        if _es_repeticion(op, arg) or (
            getattr(op, "name", "") == "POSSESSIVE_REPEAT" and isinstance(arg, tuple)
        ):
            minimo, maximo, hijo = arg  # type: ignore[misc]
            if maximo == 1:
                continue
            for op_hijo, arg_hijo in _ops(hijo):
                if getattr(op_hijo, "name", "") == "BRANCH":
                    return True
                if _es_repeticion(op_hijo, arg_hijo) and arg_hijo[1] != 1:  # type: ignore[index]
                    return True
    flags = getattr(getattr(arbol, "state", None), "flags", 0) or 0
    return _adyacentes_ambiguas(arbol, flags)


def _limite_decimales(cruda: dict, columna: Columna) -> int:
    """Máximo de decimales de la regla, o error llano."""
    crudo = cruda.get("valor")
    if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
        raise ValueError(
            f"En los decimales de «{columna.nombre}» escribe cuántos "
            "decimales se admiten como máximo."
        )
    if isinstance(crudo, bool) or not re.fullmatch(r"[+-]?\d+", str(crudo).strip()):
        raise ValueError(
            f"El máximo de decimales de «{columna.nombre}» debe ser un "
            "número sin decimales, como 2."
        )
    numero = int(str(crudo).strip())
    if numero < 0:
        raise ValueError(f"El máximo de decimales de «{columna.nombre}» no puede ser negativo.")
    return numero


def _clave_calidad(columna: Columna, valor: object, tal_cual: bool = False) -> str:
    """Clave de igualdad según el tipo: 1, 1.0 y «01» son el mismo número.

    En texto, sin ``tal_cual`` no cuentan mayúsculas ni espacios de
    los extremos, como siempre; con ``tal_cual`` el texto va tal cual.
    Los acentos cuentan en los dos modos. En los demás tipos manda el
    valor y ``tal_cual`` no cambia nada.
    """
    if tal_cual and columna.tipo in _TIPOS_TEXTO:
        return "texto-exacto:" + str(valor)
    try:
        convertido = convertir(valor, columna.tipo)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return "texto:" + str(valor).strip().casefold()
    if isinstance(convertido, bool):
        return "si_no:" + ("sí" if convertido else "no")
    if isinstance(convertido, int | float):
        # -0 y 0 son el mismo número: normalize() conserva el signo.
        numero = Decimal(str(convertido))
        if numero == 0:
            numero = abs(numero)
        return "numero:" + format(numero.normalize(), "f")
    return "valor:" + str(convertido).strip().casefold()


def _preparar_regla_calidad(tabla: Tabla, cruda: object, indice: int) -> dict:
    """Valida una regla de calidad antes de tocar ninguna fila (lote atómico)."""
    if not isinstance(cruda, dict):
        raise ValueError(f"La regla de calidad {indice + 1} no está bien escrita.")
    columna = _columna_existente(tabla, cruda.get("columna"), "columna de la regla")
    regla = cruda.get("regla") or ""
    if regla in _REGLAS_FUSIONADAS or regla not in _REGLAS_CALIDAD:
        raise ValueError(
            f"En la regla de «{columna.nombre}» elige una regla de "
            "negocio: que no esté vacía, un rango, uno de los valores "
            "permitidos, un patrón, una longitud, unos decimales, que "
            "no se repita, que sea positiva o compararla con otra "
            "columna. El tipo, el formato y los documentos se "
            "comprueban en el paso «Comprobar datos»."
        )
    severidad = str(cruda.get("severidad") or "error").strip()
    if severidad not in ("error", "aviso"):
        raise ValueError(
            f"En la regla de «{columna.nombre}» la severidad debe ser "
            "«error» (aparta la fila) o «aviso» (solo avisa)."
        )
    preparada: dict = {
        "columna": columna,
        "regla": regla,
        "motivo": str(cruda.get("motivo") or "").strip(),
        "severidad": severidad,
        # Solo lista, obligatoria según otra columna y no se repite
        # ofrecen comparar tal cual; en el resto la clave no se usa.
        "comparar_tal_cual": _es_si(cruda.get("comparar_tal_cual"), "comparar tal cual"),
    }
    if regla == "rango":
        if columna.tipo not in (
            "entero",
            "numero",
            "porcentaje",
            "fecha",
            "fecha_hora",
            "hora",
            "duracion",
        ):
            raise ValueError(
                f"El rango de «{columna.nombre}» solo vale en columnas de "
                "número, fecha, hora o duración; para texto usa la lista de "
                "valores o "
                "el patrón."
            )
        minimo = _valor_rango(columna, cruda.get("valor"), "mínimo")
        maximo = _valor_rango(columna, cruda.get("valor2"), "máximo")
        if minimo is None and maximo is None:
            raise ValueError(
                f"En el rango de «{columna.nombre}» escribe el mínimo, el máximo o los dos."
            )
        if minimo is not None and maximo is not None and minimo > maximo:  # type: ignore[operator]
            raise ValueError(
                f"En el rango de «{columna.nombre}» el mínimo es mayor que el máximo: revísalos."
            )
        preparada.update(minimo=minimo, maximo=maximo)
    elif regla == "lista":
        crudo = cruda.get("valor")
        if isinstance(crudo, list | tuple):
            valores = [str(v).strip() for v in crudo if str(v).strip()]
        else:
            valores = [
                parte.strip() for parte in re.split(r"[;\n]", str(crudo or "")) if parte.strip()
            ]
        if not valores:
            raise ValueError(
                f"En la lista de «{columna.nombre}» escribe los valores "
                "permitidos separados con «;»."
            )
        if columna.tipo != "texto":
            # Un permitido que no encaja con el tipo («uno» en una
            # columna de número) hacía la regla imposible en silencio:
            # ninguna fila podía cumplirla y nadie decía por qué.
            for permitido in valores:
                try:
                    convertir(permitido, columna.tipo)
                except (ValueError, TypeError):
                    raise ValueError(
                        f"En la lista de «{columna.nombre}» el valor "
                        f"permitido «{permitido}» no encaja con el tipo "
                        f"«{nombre_visible_tipo(columna.tipo)}» de la "
                        "columna: ninguna fila podría cumplir la regla. "
                        "Escríbelo como un valor de ese tipo."
                    ) from None
        preparada["valores"] = valores
    elif regla == "patron":
        patron = str(cruda.get("valor") or "").strip()
        if not patron:
            raise ValueError(f"En el patrón de «{columna.nombre}» escribe el patrón.")
        if len(patron) > 200:
            raise ValueError(
                f"El patrón de «{columna.nombre}» es demasiado largo: "
                "déjalo en 200 caracteres o menos."
            )
        if _patron_peligroso(patron):
            raise ValueError(
                f"El patrón de «{columna.nombre}» puede tardar demasiado "
                "con algunos valores (repeticiones dentro de repeticiones "
                "o seguidas que pueden repartirse los mismos caracteres). "
                "Simplifícalo, por ejemplo «\\d{5}» para cinco cifras."
            )
        try:
            preparada["patron"] = re.compile(patron)
        except re.error:
            raise ValueError(
                f"El patrón de «{columna.nombre}» no se entiende: revísalo, "
                "por ejemplo «\\d{5}» para cinco cifras."
            ) from None
        preparada["patron_texto"] = patron
    elif regla in (
        "formato_fecha",
        "formato_numero",
        "formato_texto",
        "formato_bool",
        "formato_hora",
    ):
        formatos = {
            "formato_fecha": _FORMATOS_FECHA,
            "formato_numero": _FORMATOS_NUMERO,
            "formato_texto": _FORMATOS_TEXTO,
            "formato_bool": _FORMATOS_BOOL,
            "formato_hora": _FORMATOS_HORA,
        }[regla]
        elegido = str(cruda.get("valor") or "").strip()
        if elegido not in formatos:
            lista = ", ".join(f"«{clave}»" for clave in formatos)
            raise ValueError(f"En el formato de «{columna.nombre}» elige uno de estos: {lista}.")
        preparada["formato"] = elegido
    elif regla == "longitud":

        def _limite(clave: str, papel: str) -> int | None:
            crudo = cruda.get(clave)
            if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
                return None
            if isinstance(crudo, bool) or not re.fullmatch(r"[+-]?\d+", str(crudo).strip()):
                raise ValueError(
                    f"El {papel} de «{columna.nombre}» debe ser un número sin decimales, como 3."
                )
            numero = int(str(crudo).strip())
            if numero < 0:
                raise ValueError(f"El {papel} de «{columna.nombre}» no puede ser negativo.")
            return numero

        if regla == "longitud":
            minimo = _limite("valor", "mínimo de caracteres")
            maximo = _limite("valor2", "máximo de caracteres")
            if minimo is None and maximo is None:
                raise ValueError(
                    f"En la longitud de «{columna.nombre}» escribe el mínimo, el máximo o los dos."
                )
            if minimo is not None and maximo is not None and minimo > maximo:
                raise ValueError(
                    f"En la longitud de «{columna.nombre}» el mínimo es mayor "
                    "que el máximo: revísalos."
                )
            preparada.update(minimo=minimo, maximo=maximo)
        else:
            maximo = _limite("valor", "máximo de decimales")
            if maximo is None:
                raise ValueError(
                    f"En los decimales de «{columna.nombre}» escribe cuántos "
                    "decimales se admiten como máximo."
                )
            preparada["maximo"] = maximo
    elif regla in ("positivo", "no_negativo", "distinto_cero", "decimales"):
        if columna.tipo not in ("entero", "numero", "porcentaje", "duracion"):
            raise ValueError(
                f"La regla de «{columna.nombre}» solo vale en columnas de "
                f"número o duración y esa columna es de tipo "
                f"«{nombre_visible_tipo(columna.tipo)}»: elige otra regla "
                "para esa columna."
            )
        if regla == "decimales":
            maximo_dec = _limite_decimales(cruda, columna)
            preparada["maximo"] = maximo_dec
    elif regla in ("comparar_columna", "obligatorio_si"):
        otra = _columna_existente(tabla, cruda.get("valor"), "otra columna de la regla")
        if otra.nombre == columna.nombre:
            raise ValueError(
                f"En la regla de «{columna.nombre}» elige otra columna distinta para comparar."
            )
        preparada["otra_columna"] = otra
        if regla == "comparar_columna":
            operador = str(cruda.get("valor2") or "menor_igual").strip()
            if operador not in (
                "menor",
                "menor_igual",
                "igual",
                "distinto",
                "mayor_igual",
                "mayor",
            ):
                raise ValueError(
                    f"En la comparación de «{columna.nombre}» elige cómo "
                    "debe quedar frente a la otra columna: menor, menor o "
                    "igual, igual, distinto, mayor o igual o mayor."
                )
            preparada["operador"] = operador
        else:
            # Tal cual: el valor que dispara se guarda como se escribió,
            # espacios incluidos; sin marcar, como siempre.
            disparador = str(cruda.get("valor2") or "")
            preparada["valor_disparador"] = (
                disparador if preparada["comparar_tal_cual"] else disparador.strip()
            )
    elif regla == "unico":
        conteos: dict[str, int] = {}
        for fila in tabla.filas:
            valor = fila.get(columna.nombre)
            if es_vacio(valor):
                continue
            clave = _clave_calidad(columna, valor, preparada["comparar_tal_cual"])
            conteos[clave] = conteos.get(clave, 0) + 1
        preparada["conteos"] = conteos
    return preparada


def _decimales_de_texto(texto: str) -> int:
    """Decimales escritos, con miles español o inglés: 1.234,56 son 2.

    La notación científica cuenta lo que vale: 1e-05 tiene 5
    decimales (antes contaba 0 y pasaba cualquier máximo) y 1,5e3
    ninguno.
    """
    limpio = texto.replace(" ", "").lstrip("+-")
    cientifico = re.fullmatch(r"(.+)[eE]([+-]?\d+)", limpio)
    if cientifico:
        return max(0, _decimales_de_texto(cientifico.group(1)) - int(cientifico.group(2)))
    if "," in limpio and "." in limpio:
        separador = "," if limpio.rfind(",") > limpio.rfind(".") else "."
        parte = limpio.rsplit(separador, 1)[1]
        return len(parte) if parte.isdigit() else 0
    if "," in limpio:
        parte = limpio.rsplit(",", 1)[1]
        return len(parte) if parte.isdigit() else 0
    if "." in limpio:
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", limpio):
            return 0  # miles español: 1.234 es mil doscientos…
        parte = limpio.rsplit(".", 1)[1]
        return len(parte) if parte.isdigit() else 0
    return 0


def _incumple_calidad(regla: dict, valor: object, fila: dict | None = None) -> str | None:
    """Motivo llano si el valor incumple la regla; ``None`` si cumple.

    Una celda vacía solo incumple «obligatorio»: las demás reglas no la
    juzgan, para que «si viene, que venga bien» se pueda decir sin
    obligar a que venga.
    """
    columna: Columna = regla["columna"]
    nombre = columna.nombre
    tal_cual = bool(regla.get("comparar_tal_cual"))
    if regla["regla"] == "obligatorio_si":
        otra: Columna = regla["otra_columna"]
        disparador = (fila or {}).get(otra.nombre)
        esperado = regla.get("valor_disparador") or ""
        activa = (
            not es_vacio(disparador)
            if not esperado
            else _clave_calidad(otra, disparador, tal_cual)
            == _clave_calidad(otra, esperado, tal_cual)
        )
        if activa and es_vacio(valor):
            condicion = (
                f"«{otra.nombre}» vale «{esperado}»"
                if esperado
                else f"«{otra.nombre}» viene rellena"
            )
            return f"«{nombre}» está vacía y es obligatoria cuando {condicion}."
        return None
    if regla["regla"] == "comparar_columna":
        otra = regla["otra_columna"]
        otro_valor = (fila or {}).get(otra.nombre)
        if es_vacio(valor) or es_vacio(otro_valor):
            return None
        operador = regla["operador"]
        llanos = {
            "menor": "menor que",
            "menor_igual": "menor o igual que",
            "igual": "igual que",
            "distinto": "distinto de",
            "mayor_igual": "mayor o igual que",
            "mayor": "mayor que",
        }
        izq = _comparable_rango(columna, valor)
        der = _comparable_rango(otra, otro_valor)
        if izq is None or der is None:
            if operador in ("igual", "distinto"):
                iguales = _clave_calidad(columna, valor) == _clave_calidad(otra, otro_valor)
                if (operador == "igual") == iguales:
                    return None
            return (
                f"«{nombre}» vale «{valor}» y debe ser {llanos[operador]} "
                f"«{otra.nombre}» (vale «{otro_valor}»)."
            )
        cumple = {
            "menor": izq < der,
            "menor_igual": izq <= der,
            "igual": izq == der,
            "distinto": izq != der,
            "mayor_igual": izq >= der,
            "mayor": izq > der,
        }[operador]
        if cumple:
            return None
        return (
            f"«{nombre}» vale «{valor}» y debe ser {llanos[operador]} "
            f"«{otra.nombre}» (vale «{otro_valor}»)."
        )
    if es_vacio(valor):
        if regla["regla"] == "obligatorio":
            return f"«{nombre}» está vacía y es obligatoria."
        return None
    if regla["regla"] == "obligatorio":
        return None
    if regla["regla"] in _FORMATOS_CALIDAD:
        descripcion, es_valido = _FORMATOS_CALIDAD[regla["regla"]]
        if es_valido(str(valor)):
            return None
        return f"«{nombre}» vale «{valor}» y no es {descripcion}."
    if regla["regla"] == "lista":
        if any(
            _clave_calidad(columna, valor, tal_cual)
            == _clave_calidad(columna, permitido, tal_cual)
            for permitido in regla["valores"]
        ):
            return None
        permitidos = ", ".join(f"«{v}»" for v in regla["valores"])
        return f"«{nombre}» vale «{valor}» y debe ser uno de estos valores: {permitidos}."
    if regla["regla"] == "patron":
        if regla["patron"].fullmatch(str(valor).strip()):
            return None
        return f"«{nombre}» vale «{valor}» y no cumple el patrón «{regla['patron_texto']}»."
    if regla["regla"] == "tipo_correcto":
        # «Encaja» es encaja(), la misma vara que particiona la
        # salida: convertir() aceptaba una fecha-hora en una columna
        # de fecha (la recortaba) y rechazaba los minutos 450 en una
        # duración, así que la regla decía lo contrario que la salida.
        if encaja(valor, columna.tipo):  # type: ignore[arg-type]
            return None
        return (
            f"«{nombre}» vale «{valor}» y no encaja con el tipo de su "
            f"columna ({nombre_visible_tipo(columna.tipo)})."
        )
    if regla["regla"] == "unico":
        if regla["conteos"].get(_clave_calidad(columna, valor, tal_cual), 0) > 1:
            return f"«{nombre}» vale «{valor}» y se repite: debe ser único."
        return None
    if regla["regla"] in ("positivo", "no_negativo", "distinto_cero"):
        comparable = _comparable_rango(columna, valor)
        if comparable is None:
            return (
                f"«{nombre}» vale «{valor}» y no es un número, así que no "
                "puede cumplir la regla de signo."
            )
        if regla["regla"] == "positivo" and not comparable > 0:  # type: ignore[operator]
            return f"«{nombre}» vale «{valor}» y debe ser mayor que cero."
        if regla["regla"] == "no_negativo" and comparable < 0:  # type: ignore[operator]
            return f"«{nombre}» vale «{valor}» y no puede ser negativo."
        if regla["regla"] == "distinto_cero" and comparable == 0:
            return f"«{nombre}» vale cero y debe ser distinto de cero."
        return None
    if regla["regla"] == "formato_fecha":
        patron_fecha, descripcion = _FORMATOS_FECHA[regla["formato"]]
        try:
            datetime.strptime(str(valor).strip(), patron_fecha)
        except ValueError:
            return f"«{nombre}» vale «{valor}» y no es una fecha en formato {descripcion}."
        return None
    if regla["regla"] == "formato_numero":
        texto = str(valor).strip()
        patrones = {
            "es": r"[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d+)?",
            "en": r"[+-]?(\d{1,3}(,\d{3})*|\d+)(\.\d+)?",
            "entero": r"[+-]?\d+",
            "porcentaje": r"[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d+)?\s*%",
            "moneda": r"[+-]?(\d{1,3}(\.\d{3})*|\d+)(,\d{1,2})?\s*€",
        }
        if re.fullmatch(patrones[regla["formato"]], texto) is None:
            return (
                f"«{nombre}» vale «{valor}» y no es un número en formato "
                f"{_FORMATOS_NUMERO[regla['formato']]}."
            )
        return None
    if regla["regla"] == "formato_texto":
        texto = str(valor)
        cumple = {
            "mayusculas": texto == texto.upper() and any(c.isalpha() for c in texto),
            "minusculas": texto == texto.lower() and any(c.isalpha() for c in texto),
            "titulo": texto.strip() == texto.strip().title(),
            "sin_espacios_extremos": texto == texto.strip(),
            "solo_letras": re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+", texto.strip()) is not None,
            "alfanumerico": re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 ]+", texto.strip()) is not None,
        }[regla["formato"]]
        if not cumple:
            return f"«{nombre}» vale «{valor}» y debe estar {_FORMATOS_TEXTO[regla['formato']]}."
        return None
    if regla["regla"] == "formato_bool":
        texto = str(valor).strip().casefold()
        conjuntos = {
            "si_no": {"sí", "si", "no"},
            "true_false": {"true", "false"},
            "1_0": {"1", "0"},
            "s_n": {"s", "n"},
        }
        if isinstance(valor, bool):
            texto = "true" if valor else "false"
            if regla["formato"] == "si_no":
                texto = "sí" if valor else "no"
            elif regla["formato"] == "1_0":
                texto = "1" if valor else "0"
            elif regla["formato"] == "s_n":
                texto = "s" if valor else "n"
        if texto not in conjuntos[regla["formato"]]:
            return f"«{nombre}» vale «{valor}» y debe ser {_FORMATOS_BOOL[regla['formato']]}."
        return None
    if regla["regla"] == "longitud":
        # Lo que se ve: sí/no (2 caracteres), no True/False.
        if isinstance(valor, bool) or columna.tipo == "si_no":
            texto_visible = "sí" if valor in (True, "sí", "si", "s", 1) else "no"
            if isinstance(valor, str) and valor.strip().casefold() not in (
                "sí",
                "si",
                "no",
                "s",
                "n",
                "true",
                "false",
                "1",
                "0",
            ):
                texto_visible = valor
        else:
            texto_visible = str(valor)
        largo = len(texto_visible)
        if regla["minimo"] is not None and largo < regla["minimo"]:
            return (
                f"«{nombre}» vale «{texto_visible}» ({largo} caracteres) y debe "
                f"tener al menos {regla['minimo']}."
            )
        if regla["maximo"] is not None and largo > regla["maximo"]:
            return (
                f"«{nombre}» vale «{texto_visible}» ({largo} caracteres) y debe "
                f"tener como máximo {regla['maximo']}."
            )
        return None
    if regla["regla"] == "decimales":
        texto = str(valor).strip().replace("%", "").replace("€", "").strip()
        decimales = _decimales_de_texto(texto)
        if decimales > regla["maximo"]:
            return (
                f"«{nombre}» vale «{valor}» y tiene {decimales} decimales; "
                f"se admiten como máximo {regla['maximo']}."
            )
        return None
    if regla["regla"] == "formato_hora":
        texto = str(valor).strip()
        patrones_hora = {
            "hh:mm": r"([01]\d|2[0-3]):[0-5]\d",
            "h:mm": r"([0-9]|1\d|2[0-3]):[0-5]\d",
            "hh:mm:ss": r"([01]\d|2[0-3]):[0-5]\d:[0-5]\d",
        }
        if re.fullmatch(patrones_hora[regla["formato"]], texto) is None:
            return (
                f"«{nombre}» vale «{valor}» y no es una hora en formato "
                f"{_FORMATOS_HORA[regla['formato']]}."
            )
        return None
    # Rango: un valor que ni siquiera es del tipo no puede estar dentro.
    comparable = _comparable_rango(columna, valor)
    minimo, maximo = regla["minimo"], regla["maximo"]
    if comparable is None:
        return (
            f"«{nombre}» vale «{valor}» y no es "
            f"{nombre_visible_tipo(columna.tipo)}, así que no puede estar "
            "en el rango."
        )
    if minimo is not None and comparable < minimo:  # type: ignore[operator]
        return f"«{nombre}» vale «{valor}» y debe ser como mínimo {minimo}."
    if maximo is not None and comparable > maximo:  # type: ignore[operator]
        return f"«{nombre}» vale «{valor}» y debe ser como máximo {maximo}."
    return None


def _etiqueta_regla_calidad(regla: dict) -> str:
    """Nombre llano de una regla para el resumen de conteos."""
    nombre = regla["columna"].nombre
    if regla["regla"] == "obligatorio":
        return f"«{nombre}» obligatoria"
    if regla["regla"] == "rango":
        return f"«{nombre}» en rango"
    if regla["regla"] == "lista":
        return f"«{nombre}» en la lista"
    if regla["regla"] == "patron":
        return f"«{nombre}» con patrón"
    llanas = {
        "tipo_correcto": "con el tipo correcto",
        "longitud": "con la longitud pedida",
        "decimales": "con los decimales pedidos",
        "unico": "sin repetidos",
        "positivo": "en positivo",
        "no_negativo": "sin negativos",
        "distinto_cero": "distinta de cero",
        "formato_fecha": "con formato de fecha",
        "formato_numero": "con formato de número",
        "formato_texto": "con formato de texto",
        "formato_bool": "con formato de sí/no",
        "formato_hora": "con formato de hora",
        "comparar_columna": "comparada con otra columna",
        "obligatorio_si": "obligatoria según otra columna",
    }
    if regla["regla"] in llanas:
        return f"«{nombre}» {llanas[regla['regla']]}"
    if regla["regla"] not in _FORMATOS_CALIDAD:
        return f"«{nombre}» ({regla['regla'].replace('_', ' ')})"
    return f"«{nombre}» {_FORMATOS_CALIDAD[regla['regla']][0]}"


def _comprobar_calidad(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Comprobar calidad»: varias reglas, motivo por fila y por regla.

    Las filas que incumplen van a la salida de error con todos sus
    motivos juntos (o quedan marcadas con ellos, según el modo); las
    buenas siguen. Nada se borra en silencio y el aviso resume cuántas
    filas incumplen cada regla.
    """
    tabla = entradas[0]
    crudas = parametros.get("reglas_calidad")
    if not isinstance(crudas, list | tuple) or not crudas:
        raise ValueError("Añade al menos una regla de calidad.")
    # Lote atómico: todas las reglas validadas antes de juzgar filas.
    reglas = [_preparar_regla_calidad(tabla, cruda, i) for i, cruda in enumerate(crudas)]
    modo = parametros.get("modo") or "error"
    if modo not in ("error", "marcar"):
        raise ValueError(
            "Elige qué hacer con las filas que incumplen: mandarlas a la "
            "salida de error con su motivo o marcarlas con su motivo."
        )
    nombre_motivo = None
    columnas = tabla.columnas
    if modo == "marcar":
        crudo = parametros.get("nueva_columna")
        nombre_motivo = _nombre_nueva_columna(
            tabla,
            crudo.strip() if isinstance(crudo, str) and crudo.strip() else "motivo de calidad",
            "columna de motivo",
        )
        columnas = tabla.columnas + (Columna(nombre_motivo, "texto"),)
    filas: list[dict] = []
    errores: list[FilaError] = []
    conteos = [0] * len(reglas)
    con_problemas = 0
    filas_con_aviso = 0
    for fila in tabla.filas:
        motivos: list[str] = []
        motivos_aviso: list[str] = []
        malas: list[str] = []
        for indice, regla in enumerate(reglas):
            motivo = _incumple_calidad(regla, fila.get(regla["columna"].nombre), fila)
            if motivo is None:
                continue
            conteos[indice] += 1
            if regla["motivo"]:
                motivo = f"{regla['motivo']} ({motivo})"
            if regla.get("severidad") == "aviso":
                motivos_aviso.append(motivo)
                continue
            motivos.append(motivo)
            if regla["columna"].nombre not in malas:
                malas.append(regla["columna"].nombre)
        nueva = dict(fila)
        if motivos_aviso and not motivos:
            filas_con_aviso += 1
            if nombre_motivo is not None:
                nueva[nombre_motivo] = " ".join(motivos_aviso)
            filas.append(nueva)
            continue
        if motivos:
            con_problemas += 1
            if nombre_motivo is not None:
                nueva[nombre_motivo] = " ".join(motivos)
                filas.append(nueva)
            else:
                errores.append(FilaError(nueva, tuple(malas), " ".join(motivos)))
        else:
            if nombre_motivo is not None:
                nueva[nombre_motivo] = None
            filas.append(nueva)
    total = len(tabla.filas)
    buenas = total - con_problemas
    avisos = [
        f"Calidad: {buenas} {'fila buena' if buenas == 1 else 'filas buenas'} "
        f"y {con_problemas} con problemas de {total}."
    ]
    detalle = [
        f"{_etiqueta_regla_calidad(regla)}: {conteos[indice]}"
        for indice, regla in enumerate(reglas)
        if conteos[indice]
    ]
    if detalle:
        avisos.append("Por regla: " + "; ".join(detalle) + ".")
    if filas_con_aviso:
        avisos.append(
            f"{filas_con_aviso} "
            f"{'fila incumple' if filas_con_aviso == 1 else 'filas incumplen'} "
            "solo reglas de aviso: se quedan, no se apartan."
        )
    # Las columnas juzgadas no apartan por su tipo por la puerta de
    # atrás: ya las ha juzgado este paso, con su motivo.
    juzgadas = tuple(
        {regla["columna"].nombre for regla in reglas}
        | {regla["otra_columna"].nombre for regla in reglas if "otra_columna" in regla}
    )
    resultado = particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(errores),
        avisos=tuple(avisos),
        excluir_columnas=juzgadas,
    )
    # El aviso de cuentas manda sobre la salida final: otra columna
    # puede apartar filas por su tipo y las cifras deben cuadrar
    # (buenas + apartadas = total), no solo las de las reglas.
    apartadas_finales = len(resultado.filas_error)
    if nombre_motivo is not None:
        # Marcar: en la salida quedan buenas y marcadas, y otra
        # columna puede apartar de unas y de otras. Las tres cifras
        # salen de la salida final y suman el total; antes una
        # marcada apartada contaba como buena que quedaba.
        marcadas_quedan = sum(1 for fila in resultado.tabla.filas if fila.get(nombre_motivo))
        buenas_finales = len(resultado.tabla.filas) - marcadas_quedan
        if apartadas_finales:
            aviso_cuentas = (
                f"Calidad: {buenas_finales} "
                f"{'fila buena' if buenas_finales == 1 else 'filas buenas'} y "
                f"{marcadas_quedan} "
                f"{'marcada' if marcadas_quedan == 1 else 'marcadas'} con "
                f"problemas quedan, y {apartadas_finales} "
                f"{'apartada' if apartadas_finales == 1 else 'apartadas'} "
                f"de {total} ({con_problemas} "
                f"{'incumple' if con_problemas == 1 else 'incumplen'} alguna regla)."
            )
        else:
            aviso_cuentas = (
                f"Calidad: {buenas_finales} "
                f"{'fila buena' if buenas_finales == 1 else 'filas buenas'} y "
                f"{con_problemas} con problemas de {total}."
            )
    elif apartadas_finales == con_problemas:
        buenas_finales = len(resultado.tabla.filas)
        aviso_cuentas = (
            f"Calidad: {buenas_finales} "
            f"{'fila buena' if buenas_finales == 1 else 'filas buenas'} y "
            f"{con_problemas} con problemas de {total}."
        )
    else:
        buenas_finales = len(resultado.tabla.filas)
        aviso_cuentas = (
            f"Calidad: {buenas_finales} "
            f"{'fila buena' if buenas_finales == 1 else 'filas buenas'} y "
            f"{apartadas_finales} "
            f"{'apartada' if apartadas_finales == 1 else 'apartadas'} de {total} "
            f"({con_problemas} "
            f"{'incumple' if con_problemas == 1 else 'incumplen'} alguna regla)."
        )
    return ResultadoAccion(
        resultado.tabla,
        resultado.filas_error,
        (aviso_cuentas, *resultado.avisos[1:]),
        resultado.descartadas,
    )


