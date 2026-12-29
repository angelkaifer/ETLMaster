"""Acciones de limpieza: espacios, caso, duplicados, tipos y vacíos."""

import re

from etlmaster.dominio.tipos import (
    TIPOS,
    Columna,
    Tabla,
    Valor,
    contexto_numerico_espanol,
    convertir,
    es_ambiguo_miles,
    es_vacio,
    formatear_duracion,
    valor_ambiguo_miles,
)

from .nodos_ayudas import (
    _clave_union_tipo,
    _columna_existente,
    _columnas_malas,
    _columnas_objetivo,
    _lista_columnas,
    _motivo_tipo,
    _normalizar_numero,
    particionar,
)
from .nodos_resultado import (
    LIMITE_DETALLE_DESCARTADAS,
    FilaApartada,
    FilaError,
    ResultadoAccion,
)


def _recortar_espacios(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Limpiar espacios»: extremos, dobles o ambos, en varias columnas.

    El modo por defecto es «extremos», el comportamiento de siempre; el
    modo «dobles» reproduce exactamente el paso retirado «Quitar
    espacios dobles» (cada racha de espacios pasa a uno solo).
    """
    tabla = entradas[0]
    modo = parametros.get("modo") or "extremos"
    if modo not in ("extremos", "dobles", "ambos"):
        raise ValueError(
            "Elige qué espacios limpiar: los de los extremos, los dobles entre palabras o los dos."
        )
    columnas = parametros.get("columnas")
    if columnas:
        nombres = _lista_columnas(tabla, columnas, "columnas")
    else:
        pedida = parametros.get("columna", "todas")
        if pedida in (None, "", "todas"):
            nombres = tabla.nombres()
        else:
            nombres = [_columna_existente(tabla, pedida).nombre]
    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        for nombre in nombres:
            valor = nueva.get(nombre)
            if isinstance(valor, str):
                if modo in ("dobles", "ambos"):
                    valor = re.sub(r"\s+", " ", valor)
                if modo in ("extremos", "ambos"):
                    valor = valor.strip()
                nueva[nombre] = valor
        filas.append(nueva)
    return particionar(tabla.con_filas(filas))


# Partículas que al capitalizar quedan en minúscula salvo al principio:
# «Lucía de la Cruz», no «Lucía De La Cruz».
_PARTICULAS = {
    "de",
    "del",
    "la",
    "las",
    "el",
    "los",
    "y",
    "e",
    "en",
    "a",
    "al",
    "con",
    "por",
    "para",
    "un",
    "una",
    "unos",
    "unas",
    "o",
    "u",
    "da",
    "das",
    "do",
    "dos",
    "di",
    "van",
    "von",
    "der",
    "den",
    "ten",
}
# Formas societarias que se respetan en mayúsculas: S.L., S.A., S.L.U.…
_SOCIEDAD_RE = re.compile(r"^(?:[a-záéíóúñ]\.)+[a-záéíóúñ]\.?$", re.IGNORECASE)


def _capitalizar(texto: str) -> str:
    """Primera letra de cada palabra en mayúscula, con partículas en minúscula.

    Args:
        texto: texto a capitalizar.

    Returns:
        El texto capitalizado. La primera palabra siempre va en
        mayúscula, «S.L.»/«S.A.» se respetan y los guiones capitalizan
        cada parte («Ana-María»).
    """
    palabras = texto.split(" ")
    resultado: list[str] = []
    primera_con_letra = True
    for palabra in palabras:
        if not palabra:
            resultado.append(palabra)
            continue
        nucleo = palabra.strip('.,;:()«»"')
        if _SOCIEDAD_RE.match(nucleo):
            resultado.append(palabra.upper())
        elif not primera_con_letra and nucleo.casefold() in _PARTICULAS:
            resultado.append(palabra.lower())
        else:
            partes = re.split(r"([-'])", palabra)
            resultado.append(
                "".join(
                    parte if parte in ("-", "'") else parte[:1].upper() + parte[1:].lower()
                    for parte in partes
                )
            )
        if any(c.isalpha() for c in palabra):
            primera_con_letra = False
    return " ".join(resultado)


def _poner_caso(
    parametros: dict, entradas: list[Tabla], *, modo_forzado: str | None = None
) -> ResultadoAccion:
    """«Poner mayúsculas o minúsculas» en varias columnas.

    ``modo_forzado`` es para el paso retirado «Pasar a minúsculas», que
    sigue ejecutándose tal cual.
    """
    tabla = entradas[0]
    modo = modo_forzado or parametros.get("modo") or "mayusculas"
    if modo not in ("mayusculas", "minusculas", "capitalizar"):
        raise ValueError(
            "Elige cómo ponerlas: todo en mayúsculas, todo en minúsculas "
            "o la primera letra de cada palabra en mayúscula."
        )
    nombres = _columnas_objetivo(tabla, parametros)
    transformar = {
        "mayusculas": str.upper,
        "minusculas": str.lower,
        "capitalizar": _capitalizar,
    }[modo]
    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        for nombre in nombres:
            valor = nueva.get(nombre)
            if isinstance(valor, str):
                nueva[nombre] = transformar(valor)
        filas.append(nueva)
    return particionar(tabla.con_filas(filas))


def _cambiar_caso(parametros: dict, entradas: list[Tabla], *, mayusculas: bool) -> ResultadoAccion:
    return _poner_caso(
        parametros, entradas, modo_forzado="mayusculas" if mayusculas else "minusculas"
    )


def _quitar_duplicados(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombres = _lista_columnas(tabla, parametros.get("columnas"), "columnas")
    if not nombres:
        nombres = tabla.nombres()
    vistas: dict[tuple, int] = {}
    filas: list[dict] = []
    errores: list[FilaError] = []
    descartadas = 0
    detalle: list[FilaApartada] = []
    todas = nombres == tabla.nombres()
    tipos = {c.nombre: c.tipo for c in tabla.columnas}
    for numero, fila in enumerate(tabla.filas, 1):
        # Vacío no coincide con vacío: una fila con la clave vacía (en
        # alguna de sus columnas) nunca es repetida de otra.
        if any(es_vacio(fila.get(nombre)) for nombre in nombres):
            filas.append(fila)
            continue
        clave = tuple(
            _clave_union_tipo(fila.get(nombre), tipos.get(nombre, "texto")) for nombre in nombres
        )
        if clave in vistas:
            descartadas += 1
            motivo = (
                f"Duplicada exacta de la fila {vistas[clave]}: todos sus "
                "valores coinciden con los de esa fila, que se queda."
                if todas
                else f"Repetida de la fila {vistas[clave]} en "
                + ", ".join(f"«{nombre}»" for nombre in nombres)
                + ": esa fila se queda y esta se aparta."
            )
            # La que sobra sale por la salida incorrecta, marcada
            # descartada: se puede guardar en un archivo de
            # rechazadas o seguir trabajando con ella, y se cuenta
            # una sola vez, como descartada, nunca «en error». El
            # corte a 100 es solo del detalle del panel; el cable
            # lleva todas.
            errores.append(FilaError(fila, tuple(nombres), motivo, descartada=True))
            if len(detalle) < LIMITE_DETALLE_DESCARTADAS:
                detalle.append(FilaApartada(fila, motivo, numero))
        else:
            vistas[clave] = numero
            filas.append(fila)
    avisos = (
        (
            f"Se han quitado {descartadas} fila repetida."
            if descartadas == 1
            else f"Se han quitado {descartadas} filas repetidas.",
        )
        if descartadas
        else ()
    )
    return particionar(
        tabla.con_filas(filas),
        errores_previos=tuple(errores),
        avisos=avisos,
        descartadas=descartadas,
        detalle_descartadas=tuple(detalle),
    )


def _quitar_filas_vacias(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombres = tabla.nombres()
    filas = []
    detalle = []
    for numero, fila in enumerate(tabla.filas, 1):
        if any(not es_vacio(fila.get(nombre)) for nombre in nombres):
            filas.append(fila)
        elif len(detalle) < LIMITE_DETALLE_DESCARTADAS:
            detalle.append(
                FilaApartada(fila, "Fila vacía: todas sus celdas están vacías.", numero)
            )
    descartadas = len(tabla.filas) - len(filas)
    avisos = (
        (
            f"Se ha quitado {descartadas} fila vacía."
            if descartadas == 1
            else f"Se han quitado {descartadas} filas vacías.",
        )
        if descartadas
        else ()
    )
    return particionar(
        tabla.con_filas(filas),
        avisos=avisos,
        descartadas=descartadas,
        detalle_descartadas=tuple(detalle),
    )


def _quitar_filas_con_celdas_vacias(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """Quita las filas con alguna celda vacía en las columnas marcadas.

    Args:
        parametros: ``columnas`` con las columnas que no pueden estar
            vacías. Sin ninguna marcada no se quita nada y se avisa:
            nunca destructivo por defecto.
        entradas: lista con la única tabla de entrada.

    Returns:
        Resultado con las filas completas particionadas por tipo, sin
        filas de error propias y con las eliminadas contadas en
        ``descartadas`` y avisadas en lenguaje llano.

    Raises:
        ValueError: si alguna columna pedida no existe en la tabla.
    """
    tabla = entradas[0]
    nombres = _lista_columnas(tabla, parametros.get("columnas"), "columnas a comprobar")
    if not nombres:
        return particionar(
            tabla.con_filas(list(tabla.filas)),
            avisos=(
                "No has marcado ninguna columna que no pueda estar vacía, "
                "así que no se ha quitado ninguna fila.",
            ),
        )
    filas = []
    detalle = []
    for numero, fila in enumerate(tabla.filas, 1):
        vacias = [nombre for nombre in nombres if es_vacio(fila.get(nombre))]
        if not vacias:
            filas.append(fila)
        elif len(detalle) < LIMITE_DETALLE_DESCARTADAS:
            detalle.append(
                FilaApartada(
                    fila,
                    "Celda vacía en "
                    + ", ".join(f"«{nombre}»" for nombre in vacias)
                    + ", marcada como que no puede estar vacía.",
                    numero,
                )
            )
    descartadas = len(tabla.filas) - len(filas)
    avisos = (
        (
            f"Se ha quitado {descartadas} fila con celdas vacías."
            if descartadas == 1
            else f"Se han quitado {descartadas} filas con celdas vacías.",
        )
        if descartadas
        else ()
    )
    return particionar(
        tabla.con_filas(filas),
        avisos=avisos,
        descartadas=descartadas,
        detalle_descartadas=tuple(detalle),
    )


def _quitar_filas_con_errores(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    # Excepción a la partición: las filas malas se descartan y se cuentan.
    tabla = entradas[0]
    filas = []
    detalle = []
    for numero, fila in enumerate(tabla.filas, 1):
        malas = _columnas_malas(tabla, fila)
        if not malas:
            filas.append(fila)
        elif len(detalle) < LIMITE_DETALLE_DESCARTADAS:
            detalle.append(
                FilaApartada(
                    fila,
                    _motivo_tipo(tabla, tuple(malas))
                    + " Se descarta porque este paso quita las filas con errores.",
                    numero,
                )
            )
    descartadas = len(tabla.filas) - len(filas)
    avisos = (
        (
            f"Se han descartado {descartadas} filas con valores que no "
            "encajan con el tipo de su columna.",
        )
        if descartadas
        else ()
    )
    return ResultadoAccion(tabla.con_filas(filas), (), avisos, descartadas, tuple(detalle))


def _aviso_ambiguos_miles(
    nombre: str, ambiguos: list[str], como_miles: bool
) -> str:
    """Aviso llano de valores «1.200» y cómo se han leído."""
    ejemplos = ", ".join(f"«{valor}»" for valor in ambiguos[:3])
    resto = f" y {len(ambiguos) - 3} más" if len(ambiguos) > 3 else ""
    cantidad = (
        f"Hay {len(ambiguos)} valor ambiguo ({ejemplos}{resto})"
        if len(ambiguos) == 1
        else f"Hay {len(ambiguos)} valores ambiguos ({ejemplos}{resto})"
    )
    if como_miles:
        return (
            f"{cantidad} en «{nombre}»: un punto seguido de tres dígitos "
            "puede ser miles en español («1.200» es mil doscientos) o un "
            "decimal con punto («1.200» es 1,20). El resto de la columna "
            "usa formato español (coma decimal), así que se han leído "
            "como miles. Si alguno era un decimal, escríbelo con coma "
            "(«1,20») y vuelve a ejecutar."
        )
    return (
        f"{cantidad} en «{nombre}»: un punto seguido de tres dígitos "
        "puede ser miles en español («1.200» es mil doscientos) o un "
        "decimal con punto («1.200» es 1,20). La columna no usa formato "
        "español de forma clara, así que se han leído como decimales. "
        "Si eran miles, escríbelos con coma decimal («1.200,00») y "
        "vuelve a ejecutar."
    )


def _convertir_filas_tipo(
    filas: list[dict],
    nombres: list[str],
    tipo_nuevo: str,
    tabla: Tabla | None = None,
    filas_contexto: list[dict] | None = None,
    avisar_ambiguos: bool = True,
) -> tuple[list[dict], list[FilaError], list[str]]:
    """Convierte las columnas objetivo de cada fila al tipo nuevo.

    Args:
        filas: filas tal cual, en orden.
        nombres: columnas a convertir.
        tipo_nuevo: tipo destino, ya validado.

    Returns:
        Terna (filas convertidas, filas que no se pudieron convertir
        con sus columnas malas y el motivo, avisos), cada lista en
        orden estable. Un «1.200» ambiguo nunca se convierte en
        silencio: en columna con formato español se lee como miles
        (1200) y sin ese contexto como decimal, avisando en ambos casos.
    """
    convertidas: list[dict] = []
    errores: list[FilaError] = []
    avisos: list[str] = []
    contexto_espanol: dict[str, bool] = {}
    if tipo_nuevo in ("numero", "entero", "porcentaje"):
        for nombre in nombres:
            valores = [fila.get(nombre) for fila in filas]
            if any(es_ambiguo_miles(valor) for valor in valores):
                contexto = valores + [
                    fila.get(nombre) for fila in (filas_contexto or [])
                ]
                contexto_espanol[nombre] = contexto_numerico_espanol(contexto)
                if avisar_ambiguos:
                    ambiguos = [
                        str(valor).strip()
                        for valor in valores
                        if es_ambiguo_miles(valor)
                    ]
                    avisos.append(
                        _aviso_ambiguos_miles(
                            nombre, ambiguos, contexto_espanol[nombre]
                        )
                    )
    for fila in filas:
        convertida = dict(fila)
        malas: list[str] = []
        motivos: list[str] = []
        for nombre in nombres:
            try:
                valor = fila.get(nombre)
                columna = tabla.columna(nombre) if tabla is not None else None
                if tipo_nuevo in ("horas_decimales", "minutos"):
                    minutos = convertir(valor, "duracion")
                    if minutos is None:
                        convertida[nombre] = None
                    elif tipo_nuevo == "minutos":
                        convertida[nombre] = minutos
                    else:
                        assert isinstance(minutos, int | float)
                        convertida[nombre] = _normalizar_numero(minutos / 60)
                elif columna is not None and columna.tipo == "duracion" and tipo_nuevo == "texto":
                    minutos = convertir(valor, "duracion")
                    convertida[nombre] = (
                        None if minutos is None else formatear_duracion(minutos)  # type: ignore[arg-type]
                    )
                elif contexto_espanol.get(nombre) and es_ambiguo_miles(valor):
                    convertida[nombre] = valor_ambiguo_miles(str(valor))
                else:
                    convertida[nombre] = convertir(valor, tipo_nuevo)
            except ValueError as exc:
                malas.append(nombre)
                motivos.append(str(exc))
        if malas:
            errores.append(FilaError(fila, tuple(malas), " ".join(motivos)))
        else:
            convertidas.append(convertida)
    return convertidas, errores, avisos


def _columnas_con_tipo(tabla: Tabla, nombres: list[str], tipo_nuevo: str) -> tuple[Columna, ...]:
    """Columnas de la tabla con el tipo nuevo en las objetivo."""
    return tuple(
        Columna(c.nombre, tipo_nuevo if c.nombre in nombres else c.tipo) for c in tabla.columnas
    )


def _cambiar_tipo(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombres = _columnas_objetivo(tabla, parametros)
    tipo_nuevo = parametros.get("tipo_nuevo")
    if tipo_nuevo not in (*TIPOS, "horas_decimales", "minutos"):
        lista = ", ".join(TIPOS)
        raise ValueError(f"Elige el tipo nuevo entre: {lista}.")
    filas, errores, avisos = _convertir_filas_tipo(
        list(tabla.filas), nombres, tipo_nuevo, tabla
    )
    tipo_real = "numero" if tipo_nuevo in ("horas_decimales", "minutos") else tipo_nuevo
    return particionar(
        Tabla(_columnas_con_tipo(tabla, nombres, tipo_real), filas),
        errores_previos=tuple(errores),
        avisos=tuple(avisos),
    )


def cambiar_tipo_con_rescate(
    parametros: dict, tabla: Tabla, apartadas: tuple[FilaError, ...]
) -> ResultadoAccion:
    """«Cambiar el tipo» sobre la rama buena rescatando las apartadas.

    Las filas que el paso anterior apartó solo porque un valor no
    encajaba en una de las columnas que aquí cambian de tipo vuelven a
    la rama buena si con el tipo nuevo ya encajan: seguir el consejo
    «cambia la columna a Texto» nunca pierde filas. Las apartadas por
    otro motivo, o por una columna que aquí no cambia, no se resucitan:
    siguen en la salida de error de este paso con su motivo. Las
    recuperadas van tras las buenas, en el orden en que se apartaron.

    Args:
        parametros: parámetros de «Cambiar el tipo» (columnas y
            ``tipo_nuevo``).
        tabla: tabla buena que entra por la salida correcta anterior.
        apartadas: filas de la salida de error del paso anterior.

    Returns:
        Resultado con buenas y recuperadas en la tabla, las que siguen
        sin encajar en ``filas_error`` y un aviso llano con cuántas se
        han recuperado.

    Raises:
        ValueError: si los parámetros no encajan, en lenguaje llano.
    """
    resultado = _cambiar_tipo(parametros, [tabla])
    if not apartadas:
        return resultado
    nombres = _columnas_objetivo(tabla, parametros)
    tipo_nuevo = parametros["tipo_nuevo"]
    candidatas: list[dict] = []
    quedan: list[FilaError] = []
    for apartada in apartadas:
        malas = _columnas_malas(tabla, apartada.fila)
        # Solo apartadas puras por tipo en las columnas que cambian: una
        # fila apartada por la acción anterior (conciliar, comprobar…)
        # no vuelve por la puerta de atrás aunque sus tipos encajen.
        if malas and set(malas) <= set(apartada.columnas_malas) and set(malas) <= set(nombres):
            candidatas.append(apartada.fila)
        else:
            # Sigue apartada, pero atraviesa el paso: se le convierte la
            # columna objetivo si se puede, para que un «Cambiar el
            # tipo» posterior sobre su otra columna mala la rescate
            # entera y no a medias.
            convertidas, errores_conversion, _avisos = _convertir_filas_tipo(
                [apartada.fila],
                nombres,
                tipo_nuevo,
                tabla,
                filas_contexto=list(tabla.filas),
                avisar_ambiguos=False,
            )
            if convertidas:
                quedan.append(
                    FilaError(
                        convertidas[0],
                        apartada.columnas_malas,
                        apartada.motivo,
                        apartada.descartada,
                    )
                )
            else:
                fallo = errores_conversion[0]
                quedan.append(
                    FilaError(
                        apartada.fila,
                        tuple(dict.fromkeys(apartada.columnas_malas + fallo.columnas_malas)),
                        f"{apartada.motivo} {fallo.motivo}",
                        apartada.descartada,
                    )
                )
    convertidas, errores, avisos_candidatas = _convertir_filas_tipo(
        candidatas,
        nombres,
        tipo_nuevo,
        tabla,
        filas_contexto=list(tabla.filas),
    )
    tipo_real = "numero" if tipo_nuevo in ("horas_decimales", "minutos") else tipo_nuevo
    columnas = _columnas_con_tipo(tabla, nombres, tipo_real)
    tabla_nueva = Tabla(columnas, convertidas)
    recuperadas: list[dict] = []
    for fila in tabla_nueva.filas:
        malas = _columnas_malas(tabla_nueva, fila)
        if malas:
            errores.append(FilaError(fila, malas, _motivo_tipo(tabla_nueva, malas)))
        else:
            recuperadas.append(fila)
    avisos = list(resultado.avisos)
    for aviso in avisos_candidatas:
        if aviso not in avisos:
            avisos.append(aviso)
    if recuperadas:
        lista = ", ".join(f"«{nombre}»" for nombre in nombres)
        avisos.append(
            f"Ha recuperado {len(recuperadas)} fila que no encajaba en {lista} "
            "y ahora va con las buenas."
            if len(recuperadas) == 1
            else f"Ha recuperado {len(recuperadas)} filas que no encajaban en "
            f"{lista} y ahora van con las buenas."
        )
    return ResultadoAccion(
        Tabla(columnas, list(resultado.tabla.filas) + recuperadas),
        tuple(resultado.filas_error) + tuple(errores) + tuple(quedan),
        tuple(avisos),
        resultado.descartadas,
    )


def _rellenar_vacios(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombres = _columnas_objetivo(tabla, parametros)
    modo = parametros.get("modo", "valor_fijo")
    if modo not in ("valor_fijo", "anterior", "siguiente"):
        raise ValueError(
            "Elige cómo rellenar los huecos: con un valor fijo, "
            "con el valor anterior o con el siguiente."
        )
    filas = tabla.filas
    for nombre in nombres:
        columna = tabla.columna(nombre)
        assert columna is not None  # ya validada en _columnas_objetivo
        if modo == "valor_fijo":
            valor_crudo = parametros.get("valor", "")
            try:
                relleno: Valor = convertir(valor_crudo, columna.tipo)
            except ValueError as exc:
                raise ValueError(
                    f"El valor fijo no encaja con la columna «{columna.nombre}»: {exc}"
                ) from exc
            for fila in filas:
                if es_vacio(fila.get(columna.nombre)):
                    fila[columna.nombre] = relleno
        elif modo == "anterior":
            ultimo: Valor = None
            for fila in filas:
                if es_vacio(fila.get(columna.nombre)):
                    if ultimo is not None:
                        fila[columna.nombre] = ultimo
                else:
                    ultimo = fila.get(columna.nombre)
        else:
            siguiente: Valor = None
            for fila in reversed(filas):
                if es_vacio(fila.get(columna.nombre)):
                    if siguiente is not None:
                        fila[columna.nombre] = siguiente
                else:
                    siguiente = fila.get(columna.nombre)
    return particionar(tabla.con_filas(list(filas)))


