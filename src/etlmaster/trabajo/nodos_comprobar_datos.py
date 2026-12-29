"""Comprobar datos: formatos exactos de documento, cuenta y contacto."""

import re

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    encaja,
    es_correo_valido,
    es_vacio,
)

from .nodos_ayudas import (
    _columna_existente,
    _nombre_nueva_columna,
    particionar,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)

_LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def _es_cif(texto: str) -> bool:
    """CIF válido: letra de entidad, 7 cifras y carácter de control."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    if re.fullmatch(r"[ABCDEFGHJKLMNPQRSUVW]\d{7}[0-9A-Z]", limpio):
        digitos = limpio[1:8]
        suma = sum(int(digitos[i]) for i in (1, 3, 5))
        for i in (0, 2, 4, 6):
            doble = int(digitos[i]) * 2
            suma += doble // 10 + doble % 10
        control = (10 - suma % 10) % 10
        letra_control = "JABCDEFGHI"[control]
        inicial = limpio[0]
        if inicial in "KPQRSW":
            return limpio[8] == letra_control
        if inicial in "ABEH":
            return limpio[8] == str(control)
        return limpio[8] in (str(control), letra_control)
    return False


def _es_nif(texto: str) -> bool:
    """NIF válido: DNI (8 cifras y letra) o de empresa (el CIF)."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    if re.fullmatch(r"\d{8}[A-Z]", limpio):
        return limpio[8] == _LETRAS_DNI[int(limpio[:8]) % 23]
    return _es_cif(texto)


def _es_nie(texto: str) -> bool:
    """NIE válido: X, Y o Z, 7 cifras y la letra de control."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    if not re.fullmatch(r"[XYZ]\d{7}[A-Z]", limpio):
        return False
    numero = int(str("XYZ".index(limpio[0])) + limpio[1:8])
    return limpio[8] == _LETRAS_DNI[numero % 23]


def _es_iban(texto: str) -> bool:
    """IBAN válido por su dígito de control (módulo 97); el español, 24 caracteres."""
    limpio = re.sub(r"\s", "", texto).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", limpio):
        return False
    if limpio.startswith("ES") and len(limpio) != 24:
        return False
    reordenado = limpio[4:] + limpio[:4]
    numero = "".join(str(int(c, 36)) if c.isalpha() else c for c in reordenado)
    return int(numero) % 97 == 1


def _es_telefono(texto: str) -> bool:
    """Teléfono español: 9 cifras empezando por 6, 7, 8 o 9, con +34 opcional."""
    limpio = re.sub(r"[\s.-]", "", texto)
    if limpio.startswith("+34"):
        limpio = limpio[3:]
    elif limpio.startswith("0034"):
        limpio = limpio[4:]
    return re.fullmatch(r"[6789]\d{8}", limpio) is not None


def _es_codigo_postal(texto: str) -> bool:
    """Código postal español: 5 cifras con provincia del 01 al 52."""
    limpio = texto.strip()
    return re.fullmatch(r"\d{5}", limpio) is not None and 1 <= int(limpio[:2]) <= 52


def _es_matricula(texto: str) -> bool:
    """Matrícula española actual: 4 cifras y 3 letras sin vocales ni Ñ/Q."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    return re.fullmatch(r"\d{4}[BCDFGHJKLMNPRSTVWXYZ]{3}", limpio) is not None


def _es_ean13(texto: str) -> bool:
    """Código de barras EAN-13 con su dígito de control."""
    limpio = re.sub(r"\s", "", texto)
    if not re.fullmatch(r"\d{13}", limpio):
        return False
    suma = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(limpio[:12]))
    return (10 - suma % 10) % 10 == int(limpio[12])


def _es_isbn13(texto: str) -> bool:
    """ISBN-13 (prefijo 978/979) con su dígito de control."""
    limpio = re.sub(r"[\s-]", "", texto)
    return limpio[:3] in ("978", "979") and _es_ean13(limpio)


def _es_uuid(texto: str) -> bool:
    """Identificador UUID en su forma habitual con guiones."""
    return (
        re.fullmatch(
            r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
            texto.strip(),
        )
        is not None
    )


def _es_ip(texto: str) -> bool:
    """Dirección IP (IPv4 o IPv6) bien formada."""
    import ipaddress

    try:
        ipaddress.ip_address(texto.strip())
    except ValueError:
        return False
    return True


def _es_url(texto: str) -> bool:
    """Dirección web http/https bien formada."""
    return re.fullmatch(r"https?://[^\s/$.?#][^\s]*", texto.strip(), re.I) is not None


def _es_dni(texto: str) -> bool:
    """DNI: 8 cifras y su letra de control, como 12345678Z."""
    limpio = re.sub(r"[\s-]", "", texto).upper()
    return (
        re.fullmatch(r"\d{8}[A-Z]", limpio) is not None
        and limpio[8] == _LETRAS_DNI[int(limpio[:8]) % 23]
    )


def _es_tipo(tipo: str):
    """Validador de tipo: el valor encaja con el tipo elegido."""

    def validar(texto: str) -> bool:
        return encaja(texto.strip(), tipo)

    return validar


_COMPROBACIONES = {
    "texto": ("un texto", _es_tipo("texto")),
    "entero": ("un entero, como 1234", _es_tipo("entero")),
    "numero": ("un número, como 1.234,56", _es_tipo("numero")),
    "porcentaje": ("un porcentaje, como 12,5 %", _es_tipo("porcentaje")),
    "fecha": ("una fecha, como 31/12/2026", _es_tipo("fecha")),
    "fecha_hora": ("una fecha y hora, como 31/12/2026 09:30", _es_tipo("fecha_hora")),
    "hora": ("una hora, como 09:30", _es_tipo("hora")),
    "duracion": ("una duración, como 02:30", _es_tipo("duracion")),
    "si_no": ("un sí o un no", _es_tipo("si_no")),
    "dni": ("un DNI válido (8 cifras y letra, como 12345678Z)", _es_dni),
    "nif": ("un NIF válido", _es_nif),
    "nie": ("un NIE válido", _es_nie),
    "cif": ("un CIF válido", _es_cif),
    "iban": ("un IBAN válido", _es_iban),
    "correo": (
        "un correo válido (nombre@dominio.es)",
        lambda texto: es_correo_valido(texto.strip()),
    ),
    "telefono": (
        "un teléfono válido con prefijo de país, como +34 612 345 678",
        None,  # se resuelve abajo: _es_telefono_amplio nace después
    ),
    "telefono_es": (
        "un teléfono español válido (9 cifras desde 6, 7, 8 o 9, como 612 345 678)",
        _es_telefono,
    ),
    "codigo_postal": ("un código postal válido (5 cifras, como 41001)", _es_codigo_postal),
    "matricula": ("una matrícula válida (como 1234BCD)", _es_matricula),
    "ean13": ("un código de barras EAN-13 válido", _es_ean13),
    "isbn13": ("un ISBN-13 válido", _es_isbn13),
    "uuid": ("un UUID válido", _es_uuid),
    "url": ("una dirección web válida (https://ejemplo.es)", _es_url),
    "ip": ("una dirección IP válida (como 192.168.0.15)", _es_ip),
}


# Formatos exactos de «Comprobar datos»: cada uno vive en el cajón de
# su tipo, junto a la opción general de ese tipo (la general acepta
# varias formas; la exacta, solo la suya). Valor interno →
# (regla de formato, formato, descripción llana para motivos y avisos).
_FORMATOS_EXACTOS_DATOS = {
    "texto_mayusculas": (
        "formato_texto",
        "mayusculas",
        "un texto todo en mayúsculas, como «SEVILLA»",
    ),
    "texto_minusculas": (
        "formato_texto",
        "minusculas",
        "un texto todo en minúsculas, como «sevilla»",
    ),
    "texto_titulo": (
        "formato_texto",
        "titulo",
        "un texto con mayúscula inicial en cada palabra, como «Sevilla Norte»",
    ),
    "numero_es": (
        "formato_numero",
        "es",
        "un número español exacto, como 1.234,56",
    ),
    "numero_en": (
        "formato_numero",
        "en",
        "un número inglés exacto, como 1,234.56",
    ),
    "numero_porcentaje": (
        "formato_numero",
        "porcentaje",
        "un porcentaje exacto con signo %, como 28,5 %",
    ),
    "numero_moneda": (
        "formato_numero",
        "moneda",
        "una moneda exacta en euros, como 1.234,56 €",
    ),
    "fecha_dd_mm_aaaa": (
        "formato_fecha",
        "dd/mm/aaaa",
        "una fecha exacta día/mes/año, como 31/12/2026",
    ),
    "fecha_aaaa_mm_dd": (
        "formato_fecha",
        "aaaa-mm-dd",
        "una fecha exacta año-mes-día ISO, como 2026-12-31",
    ),
    "fecha_con_hora": (
        "formato_fecha",
        "con_hora",
        "una fecha y hora exacta día/mes/año, como 31/12/2026 09:30",
    ),
    "hora_hh_mm": (
        "formato_hora",
        "hh:mm",
        "una hora exacta con dos cifras, como 09:30",
    ),
    "hora_hh_mm_ss": (
        "formato_hora",
        "hh:mm:ss",
        "una hora exacta con segundos, como 09:30:05",
    ),
    "bool_si_no": (
        "formato_bool",
        "si_no",
        "un sí o un no exacto (solo esas dos palabras)",
    ),
    "bool_true_false": (
        "formato_bool",
        "true_false",
        "un true o un false exacto (solo esas dos palabras)",
    ),
    "bool_1_0": ("formato_bool", "1_0", "un 1 o un 0 exacto (solo esas dos cifras)"),
}

# Guardados con la antigua casilla «elegir formato concreto»: cada
# valor de «formato_elegido» pasa a su comprobación exacta, que juzga
# con la misma vara que juzgaba la casilla.
_MIGRACION_FORMATO_ELEGIDO = {
    "fecha_dd/mm/aaaa": "fecha_dd_mm_aaaa",
    "fecha_aaaa-mm-dd": "fecha_aaaa_mm_dd",
    "fecha_con_hora": "fecha_con_hora",
    "numero_es": "numero_es",
    "numero_en": "numero_en",
    "numero_porcentaje": "numero_porcentaje",
    "numero_moneda": "numero_moneda",
    "texto_mayusculas": "texto_mayusculas",
    "texto_minusculas": "texto_minusculas",
    "texto_titulo": "texto_titulo",
    "hora_hh:mm": "hora_hh_mm",
    "hora_hh:mm:ss": "hora_hh_mm_ss",
    "bool_si_no": "bool_si_no",
    "bool_true_false": "bool_true_false",
    "bool_1_0": "bool_1_0",
}


def _comprobaciones_datos_crudas(parametros: dict) -> list:
    """Lista de comprobaciones pedidas, migrando el guardado singular.

    Forma actual: ``comprobaciones=[{columna, comprobacion,
    patron_libre, nueva_columna}, …]``. Un proyecto guardado con una
    sola comprobación (``columna``/``comprobacion``/``patron_libre``/
    ``formato_elegido``/``nueva_columna``) se lee como una lista de
    una, con la antigua casilla de formato concreto convertida a su
    comprobación exacta. Si vienen las dos formas, manda la lista.
    """
    crudas = parametros.get("comprobaciones")
    if crudas is not None:
        if not isinstance(crudas, list | tuple) or not crudas:
            raise ValueError(
                "Añade al menos una comprobación: elige una columna y qué debe ser cada valor."
            )
        return list(crudas)
    comprobacion = parametros.get("comprobacion") or "dni"
    patron = parametros.get("patron_libre") or ""
    if comprobacion == "formato_concreto":
        elegido = str(parametros.get("formato_elegido") or "fecha_dd/mm/aaaa")
        comprobacion = _MIGRACION_FORMATO_ELEGIDO.get(elegido, "")
        if not comprobacion:
            raise ValueError(
                f"El formato concreto guardado «{elegido}» ya no existe: "
                "abre el paso y elige el formato exacto en su tipo."
            )
    return [
        {
            "columna": parametros.get("columna"),
            "comprobacion": comprobacion,
            "patron_libre": patron,
            "nueva_columna": parametros.get("nueva_columna") or "",
        }
    ]


def _preparar_comprobacion_datos(tabla: Tabla, cruda: object, indice: int) -> dict:
    """Una comprobación validada y lista para juzgar, o error llano."""
    # Perezosa: calidad usa los formatos de este módulo al cargarse.
    from .nodos_calidad import _es_telefono_amplio, _incumple_calidad, _patron_peligroso

    papel = f"comprobación {indice + 1}"
    if not isinstance(cruda, dict):
        raise ValueError(
            f"La {papel} debe decir su columna y qué comprobar; ábrela en el paso y complétala."
        )
    columna = _columna_existente(tabla, cruda.get("columna"), f"columna de la {papel}")
    comprobacion = cruda.get("comprobacion") or "dni"
    if comprobacion == "formato_concreto":
        # Lista escrita a mano con la antigua casilla: se migra igual
        # que el guardado singular.
        elegido = str(cruda.get("formato_elegido") or "fecha_dd/mm/aaaa")
        comprobacion = _MIGRACION_FORMATO_ELEGIDO.get(elegido, "")
        if not comprobacion:
            raise ValueError(
                f"En la {papel} el formato concreto «{elegido}» ya no "
                "existe: elige el formato exacto en su tipo."
            )
    patron = cruda.get("patron_libre") or ""
    if comprobacion == "formato_libre":
        if not isinstance(patron, str) or not patron.strip():
            raise ValueError(
                f"En la {papel} («{columna.nombre}») escribe el patrón "
                "de tu formato libre como expresión regular, por "
                "ejemplo \\d{5} para cinco cifras. La guía completa "
                "está en Ajustes y ayuda."
            )
        patron = patron.strip()
        if len(patron) > 200:
            raise ValueError(
                f"El patrón de la {papel} («{columna.nombre}») es "
                "demasiado largo: déjalo en 200 caracteres o menos."
            )
        if _patron_peligroso(patron):
            raise ValueError(
                f"El patrón de la {papel} («{columna.nombre}») puede "
                "tardar demasiado con algunos valores (repeticiones "
                "dentro de repeticiones o seguidas que pueden "
                "repartirse los mismos caracteres). Simplifícalo, por "
                "ejemplo «\\d{5}» para cinco cifras."
            )
        try:
            compilado = re.compile(patron)
        except re.error:
            # Sin el mensaje técnico de Python (en inglés): todo en
            # llano, con qué revisar y remisión a la guía.
            raise ValueError(
                f"El patrón «{patron}» de la {papel} («{columna.nombre}») "
                "no se entiende como expresión regular: revisa que los "
                "corchetes [ ], las llaves { } y los paréntesis ( ) "
                "estén cerrados y que cada símbolo vaya en su sitio. "
                "Escríbelo como patrón completo del valor, por ejemplo "
                "\\d{5} para cinco cifras; en Ajustes y ayuda, «Cómo se "
                "anota un formato libre», tienes la guía completa."
            ) from None
        descripcion = f"el formato libre «{patron}»"

        def es_valido(texto: str) -> bool:
            return compilado.fullmatch(texto.strip()) is not None
    elif comprobacion in _FORMATOS_EXACTOS_DATOS:
        regla, formato, descripcion = _FORMATOS_EXACTOS_DATOS[comprobacion]
        regla_falsa = {"columna": columna, "regla": regla, "formato": formato}

        def es_valido(texto: str) -> bool:
            return _incumple_calidad(regla_falsa, texto) is None
    elif comprobacion in _COMPROBACIONES:
        descripcion, es_valido = _COMPROBACIONES[comprobacion]
        if es_valido is None:  # teléfono con prefijo de país
            es_valido = _es_telefono_amplio
    else:
        raise ValueError(
            f"Elige qué comprobar en la {papel} («{columna.nombre}»): "
            "un tipo (texto, entero, número, fecha, hora o sí/no), un "
            "formato exacto de ese tipo, un documento o formato (DNI, "
            "NIF, NIE, CIF, IBAN, correo, teléfono, teléfono español, "
            "código postal, matrícula, EAN-13, ISBN-13, UUID, "
            "dirección web o IP) o tu formato libre."
        )
    return {
        "columna": columna,
        "comprobacion": comprobacion,
        "patron_libre": patron if comprobacion == "formato_libre" else "",
        "descripcion": descripcion,
        "es_valido": es_valido,
        "nueva_columna": cruda.get("nueva_columna") or "",
    }


def _comprobar_datos(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Comprobar datos»: una o más comprobaciones, nunca borra.

    Cada comprobación juzga su columna: al marcar, cada una deja su
    columna de marca (sí/no, vacía si la celda estaba vacía); al
    mandar a error, la fila apartada lleva el motivo de cada
    comprobación que no pasa. Una celda vacía no es un error en
    ninguna comprobación. Los avisos dan, por comprobación, cuántos
    valores valen, cuántos no y cuántos están vacíos, sobre el total
    de filas que llegan: las tres cifras suman ese total.
    """
    tabla = entradas[0]
    modo = parametros.get("modo") or "marcar"
    if modo not in ("marcar", "error"):
        raise ValueError(
            "Elige qué hacer con los que no valen: marcarlos en una "
            "columna nueva por comprobación o mandarlos a la salida "
            "de error."
        )
    crudas = _comprobaciones_datos_crudas(parametros)
    preparadas = [
        _preparar_comprobacion_datos(tabla, cruda, indice) for indice, cruda in enumerate(crudas)
    ]
    vistas: set[tuple] = set()
    for indice, preparada in enumerate(preparadas):
        clave = (
            preparada["columna"].nombre,
            preparada["comprobacion"],
            preparada["patron_libre"],
        )
        if clave in vistas:
            raise ValueError(
                f"La comprobación {indice + 1} repite otra igual sobre "
                f"«{preparada['columna'].nombre}»: quita la repetida."
            )
        vistas.add(clave)
    columnas = tabla.columnas
    if modo == "marcar":
        # Nombre global antiguo: solo tiene sentido con una sola
        # comprobación; con varias, cada una lleva el suyo.
        global_marca = parametros.get("nueva_columna")
        if (
            isinstance(global_marca, str)
            and global_marca.strip()
            and len(preparadas) > 1
            and "comprobaciones" in parametros
        ):
            raise ValueError(
                "Con varias comprobaciones pon el nombre de la columna "
                "de marca en cada comprobación, no uno solo para todas."
            )
        ocupados = set(tabla.nombres())
        nuevas: list[Columna] = []
        for preparada in preparadas:
            pedida = preparada["nueva_columna"]
            if not (isinstance(pedida, str) and pedida.strip()):
                pedida = global_marca if len(preparadas) == 1 else ""
            if isinstance(pedida, str) and pedida.strip():
                nombre_marca = _nombre_nueva_columna(tabla, pedida.strip(), "columna de marca")
                if nombre_marca in ocupados:
                    raise ValueError(
                        f"Dos comprobaciones piden la misma columna de "
                        f"marca «{nombre_marca}»: ponle un nombre "
                        "distinto a cada una."
                    )
            else:
                base = f"{preparada['columna'].nombre} es válido"
                nombre_marca = _nombre_nueva_columna(tabla, base, "columna de marca")
                contador = 2
                while nombre_marca in ocupados:
                    nombre_marca = f"{base} ({contador})"
                    contador += 1
            ocupados.add(nombre_marca)
            preparada["nombre_marca"] = nombre_marca
            nuevas.append(Columna(nombre_marca, "si_no"))
        columnas = tabla.columnas + tuple(nuevas)
    cuentas = [{"buenos": 0, "malos": 0, "vacios": 0} for _ in preparadas]
    filas: list[dict] = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        motivos: list[str] = []
        malas: list[str] = []
        for preparada, cuenta in zip(preparadas, cuentas, strict=True):
            columna = preparada["columna"]
            valor = fila.get(columna.nombre)
            if es_vacio(valor):
                cuenta["vacios"] += 1
                if modo == "marcar":
                    nueva[preparada["nombre_marca"]] = None
            elif preparada["es_valido"](str(valor)):
                cuenta["buenos"] += 1
                if modo == "marcar":
                    nueva[preparada["nombre_marca"]] = True
            else:
                cuenta["malos"] += 1
                if modo == "marcar":
                    nueva[preparada["nombre_marca"]] = False
                else:
                    motivos.append(
                        f"«{columna.nombre}» vale «{valor}» y no es {preparada['descripcion']}."
                    )
                    if columna.nombre not in malas:
                        malas.append(columna.nombre)
        if motivos:
            errores.append(FilaError(nueva, tuple(malas), " ".join(motivos)))
        else:
            filas.append(nueva)
    total = len(tabla.filas)
    avisos: list[str] = []
    for indice, (preparada, cuenta) in enumerate(zip(preparadas, cuentas, strict=True)):
        if not cuenta["malos"] and not cuenta["vacios"]:
            continue
        avisos.append(
            f"Comprobación {indice + 1}, «{preparada['columna'].nombre}» "
            f"como {preparada['descripcion']}: de {total} "
            f"{'fila' if total == 1 else 'filas'}, {cuenta['buenos']} "
            f"{'vale' if cuenta['buenos'] == 1 else 'valen'}, "
            f"{cuenta['malos']} no "
            f"{'vale' if cuenta['malos'] == 1 else 'valen'} y "
            f"{cuenta['vacios']} "
            f"{'está vacía' if cuenta['vacios'] == 1 else 'están vacías'} "
            "(las vacías no cuentan como error)."
        )
    if modo == "error" and errores:
        avisos.append(
            f"{len(errores)} de {total} "
            f"{'fila' if total == 1 else 'filas'} "
            f"{'ha ido' if len(errores) == 1 else 'han ido'} "
            "a la salida de error por estas comprobaciones."
        )
    # Las columnas comprobadas no apartan la fila por su tipo: ya las
    # ha juzgado esta acción (marcar un correo malo no es mandarlo a
    # error por la puerta de atrás).
    return particionar(
        Tabla(columnas, filas),
        errores_previos=tuple(errores),
        avisos=tuple(avisos),
        excluir_columnas=tuple(dict.fromkeys(p["columna"].nombre for p in preparadas)),
    )


