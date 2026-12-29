"""Filtrar filas y partir o unir columnas."""

from decimal import ROUND_HALF_UP, Decimal, localcontext

from etlmaster.dominio.piezas_trasladadas import origen_de
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    convertir,
    encaja,
    es_vacio,
    formatear_duracion,
    nombre_visible_tipo,
)

from .asistencia import aplicar_deduccion, deducir_desde_ejemplos
from .nodos_ayudas import (
    _TIPOS_TEXTO,
    _columna_existente,
    _columnas_objetivo,
    _comparable,
    _es_si,
    _fecha_de_valor,
    _hoy,
    _lista_columnas,
    _nombre_nueva_columna,
    _normalizar_numero,
    _numero_parametro,
    _transformar_columna,
    _transformar_columnas,
    particionar,
)
from .nodos_resultado import (
    LIMITE_DETALLE_DESCARTADAS,
    FilaApartada,
    FilaError,
    ResultadoAccion,
)


def _eliminar_filas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    crudas = parametros.get("filas")
    numeros: list[int] = []
    if isinstance(crudas, str):
        partes = [parte.strip() for parte in crudas.split(",") if parte.strip()]
    elif isinstance(crudas, list | tuple):
        partes = list(crudas)
    else:
        partes = []
    for parte in partes:
        try:
            numero = convertir(parte, "entero")
        except ValueError as exc:
            raise ValueError(
                f"«{parte}» no es un número de fila. Escribe números separados por comas."
            ) from exc
        assert isinstance(numero, int)
        if numero < 1 or numero > len(tabla.filas):
            raise ValueError(
                f"La fila {numero} no existe: la tabla tiene {len(tabla.filas)} filas."
            )
        if numero not in numeros:
            numeros.append(numero)
    if not numeros:
        raise ValueError("Escribe al menos un número de fila para eliminar.")
    quitar = set(numeros)
    filas = [fila for i, fila in enumerate(tabla.filas, 1) if i not in quitar]
    detalle = tuple(
        FilaApartada(
            tabla.filas[numero - 1],
            "Eliminada porque marcaste este número de fila para eliminar.",
            numero,
        )
        for numero in sorted(numeros)[:LIMITE_DETALLE_DESCARTADAS]
    )
    avisos = (f"Se han eliminado {len(numeros)} filas marcadas.",)
    return particionar(
        tabla.con_filas(filas),
        avisos=avisos,
        descartadas=len(numeros),
        detalle_descartadas=detalle,
    )


_OPERADORES_CONDICION = {
    "igual",
    "distinto",
    "contiene",
    "no_contiene",
    "empieza",
    "termina",
    "mayor",
    "menor",
    "mayor_igual",
    "menor_igual",
    "vacio",
    "no_vacio",
}


class _ErrorCondicion(Exception):
    """La fila no se puede juzgar: valor que no encaja con el tipo."""

    def __init__(self, columna: str, motivo: str) -> None:
        super().__init__(motivo)
        self.columna = columna
        self.motivo = motivo


def _validar_condicion(
    tabla: Tabla, cruda: object, papel: str = "condición", *, permitir_tal_cual: bool = False
) -> dict:
    """Condición de filtrar/regla validada contra la tabla.

    Args:
        tabla: tabla de entrada.
        cruda: ``{"columna", "operador", "valor", "comparar_con",
            "columna_comparar", "comparar_tal_cual"}``. ``comparar_con``
            es ``valor`` (lo de siempre), ``columna`` (otra columna),
            ``hoy`` o ``vacio``. ``comparar_tal_cual``, si viene y el
            nodo lo permite, hace que en texto cuenten mayúsculas y
            espacios extremos; sin él se compara como siempre.
        papel: cómo llamar a la condición en los errores.
        permitir_tal_cual: solo «Filtrar filas» ofrece comparar tal
            cual; las reglas de «Columna según condición» comparten
            esta validación y se quedan como siempre.

    Returns:
        La condición normalizada, con el valor esperado ya convertido al
        tipo de la columna cuando se compara contra un valor escrito.

    Raises:
        ValueError: si la condición está incompleta o el valor escrito no
            encaja con el tipo de la columna, en lenguaje llano.
    """
    if not isinstance(cruda, dict):
        raise ValueError(f"Cada {papel} debe decir columna, condición y con qué comparar.")
    columna = _columna_existente(tabla, cruda.get("columna"), f"columna de la {papel}")
    operador = cruda.get("operador") or "igual"
    if operador not in _OPERADORES_CONDICION:
        raise ValueError(f"Elige una {papel} válida para «{columna.nombre}».")
    comparar_con = cruda.get("comparar_con") or "valor"
    if comparar_con not in ("valor", "columna", "hoy", "vacio"):
        raise ValueError(
            f"Elige con qué comparar «{columna.nombre}»: un valor escrito, "
            "otra columna, hoy o vacío."
        )
    condicion: dict = {
        "columna": columna,
        "operador": operador,
        "comparar_con": comparar_con,
        "valor": cruda.get("valor"),
        "columna_comparar": None,
        "esperado": None,
        "comparar_tal_cual": (
            _es_si(cruda.get("comparar_tal_cual"), "comparar tal cual")
            if permitir_tal_cual
            else False
        ),
    }
    if operador in ("vacio", "no_vacio") or comparar_con == "vacio":
        return condicion
    if comparar_con == "columna":
        condicion["columna_comparar"] = _columna_existente(
            tabla, cruda.get("columna_comparar"), "columna con la que comparar"
        )
        return condicion
    if comparar_con == "hoy":
        if operador in ("contiene", "no_contiene", "empieza", "termina"):
            raise ValueError(
                f"«{columna.nombre}» no se puede buscar dentro de la fecha "
                "de hoy: compara si es antes, después o el mismo día."
            )
        return condicion
    valor_crudo = cruda.get("valor")
    if es_vacio(valor_crudo):
        raise ValueError(
            f"Escribe el valor con el que comparar «{columna.nombre}», "
            "o elige comparar contra otra columna, hoy o vacío."
        )
    if operador not in ("contiene", "no_contiene", "empieza", "termina"):
        try:
            condicion["esperado"] = _comparable(
                valor_crudo, columna.tipo, condicion["comparar_tal_cual"]
            )
        except ValueError as exc:
            raise ValueError(
                f"El valor «{valor_crudo}» no encaja con el tipo "
                f"«{nombre_visible_tipo(columna.tipo)}» de la columna «{columna.nombre}»."
            ) from exc
    return condicion


def _cumple_condicion(condicion: dict, fila: dict) -> bool:
    """Dice si una fila cumple una condición ya validada.

    Vacío nunca cumple salvo «está vacío» o comparar contra vacío con
    «es igual a»: en particular «es distinto de» excluye los vacíos, y
    dos vacíos no son iguales entre sí.

    Raises:
        _ErrorCondicion: si el valor de la fila (o el de la columna con
            la que se compara) no encaja con el tipo esperado: la fila va
            a la salida de error, no se inventa un resultado.
    """
    columna: Columna = condicion["columna"]
    operador = condicion["operador"]
    # Tal cual solo en texto: en número, fecha o sí/no manda el valor.
    tal_cual = bool(condicion.get("comparar_tal_cual")) and columna.tipo in _TIPOS_TEXTO
    valor = fila.get(columna.nombre)
    if operador == "vacio":
        return es_vacio(valor)
    if operador == "no_vacio":
        return not es_vacio(valor)
    if condicion["comparar_con"] == "vacio":
        if operador == "igual":
            return es_vacio(valor)
        if operador == "distinto":
            return not es_vacio(valor)
        return False
    if es_vacio(valor):
        return False
    if not encaja(valor, columna.tipo):
        raise _ErrorCondicion(
            columna.nombre,
            f"«{columna.nombre}» vale «{valor}» y debería ser "
            f"{nombre_visible_tipo(columna.tipo)}: no se puede comparar.",
        )
    # El otro lado de la comparación, en crudo y ya comparable.
    if condicion["comparar_con"] == "columna":
        otra: Columna = condicion["columna_comparar"]
        otro_valor = fila.get(otra.nombre)
        if es_vacio(otro_valor):
            return False
        if operador in ("contiene", "no_contiene", "empieza", "termina"):
            buscado = str(otro_valor) if tal_cual else str(otro_valor).strip().casefold()
            esperado = None
        else:
            try:
                esperado = _comparable(otro_valor, columna.tipo, tal_cual)
            except ValueError as exc:
                raise _ErrorCondicion(
                    otra.nombre,
                    f"«{otra.nombre}» vale «{otro_valor}» y no se puede "
                    f"comparar con «{columna.nombre}».",
                ) from exc
            buscado = ""
    elif condicion["comparar_con"] == "hoy":
        if operador in ("contiene", "no_contiene", "empieza", "termina"):
            raise _ErrorCondicion(
                columna.nombre,
                f"«{columna.nombre}» no se puede buscar dentro de la fecha de hoy.",
            )
        esperado = _hoy().isoformat()
        buscado = ""
        # Contra hoy se compara como fecha aunque la columna sea texto:
        # «05/02/2026» y «2026-02-05» son el mismo día.
        try:
            actual_hoy: object = _fecha_de_valor(valor).isoformat()
        except ValueError as exc:
            raise _ErrorCondicion(
                columna.nombre,
                f"«{columna.nombre}» vale «{valor}» y no es una fecha: "
                "no se puede comparar con hoy.",
            ) from exc
        return {
            "igual": actual_hoy == esperado,
            "distinto": actual_hoy != esperado,
            "mayor": actual_hoy > esperado,
            "menor": actual_hoy < esperado,
            "mayor_igual": actual_hoy >= esperado,
            "menor_igual": actual_hoy <= esperado,
        }[operador]
    else:
        esperado = condicion["esperado"]
        buscado = (
            str(condicion["valor"])
            if tal_cual
            else str(condicion["valor"]).strip().casefold()
        )
    if operador in ("contiene", "no_contiene", "empieza", "termina"):
        texto = str(valor) if tal_cual else str(valor).casefold()
        return {
            "contiene": buscado in texto,
            "no_contiene": buscado not in texto,
            "empieza": texto.startswith(buscado),
            "termina": texto.endswith(buscado),
        }[operador]
    actual = _comparable(valor, columna.tipo, tal_cual)
    return {
        "igual": actual == esperado,
        "distinto": actual != esperado,
        "mayor": actual > esperado,  # type: ignore[operator]
        "menor": actual < esperado,  # type: ignore[operator]
        "mayor_igual": actual >= esperado,  # type: ignore[operator]
        "menor_igual": actual <= esperado,  # type: ignore[operator]
    }[operador]


def _filtrar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Filtrar filas»: una condición de siempre o varias con y/o.

    Sin ``condiciones`` el comportamiento es exactamente el de antes
    (``columna``/``operador``/``valor``). Con ``condiciones`` manda la
    lista y ``conjuncion`` dice si deben cumplirse todas o alguna.
    """
    tabla = entradas[0]
    origen = origen_de(parametros)
    if origen is not None and origen.get("banco") == "r":
        # Definición migrada desde el banco R: un valor que no encaja
        # con el tipo de su columna bloqueaba la pieza entera, sin
        # cifra; se honra esa semántica en vez de mandar la fila a la
        # salida de error como hace el filtro de Trabajo.
        originales = origen.get("parametros") or {}
        columna_r = _columna_existente(tabla, originales.get("columna"))
        operador_r = str(originales.get("operador") or "igual")
        if operador_r not in ("vacio", "no_vacio", "contiene"):
            no_encajan = [
                fila.get(columna_r.nombre)
                for fila in tabla.filas
                if not es_vacio(fila.get(columna_r.nombre))
                and not encaja(fila.get(columna_r.nombre), columna_r.tipo)
            ]
            if no_encajan:
                raise ValueError(
                    f"Hay {len(no_encajan)} "
                    f"{'valor' if len(no_encajan) == 1 else 'valores'} en "
                    f"«{columna_r.nombre}» que no encaja"
                    f"{'' if len(no_encajan) == 1 else 'n'} con su tipo "
                    f"(por ejemplo «{no_encajan[0]}»): no se puede comparar sin "
                    "inventar si entra o sale. Corrige esos valores o el tipo "
                    "de la columna y vuelve a filtrar."
                )
    crudas = parametros.get("condiciones")
    if isinstance(crudas, list | tuple) and crudas:
        condiciones = [
            _validar_condicion(tabla, cruda, permitir_tal_cual=True) for cruda in crudas
        ]
        conjuncion = parametros.get("conjuncion") or "todas"
        if conjuncion not in ("todas", "alguna"):
            raise ValueError("Elige si deben cumplirse todas las condiciones o alguna.")
    elif crudas is not None and not isinstance(crudas, list | tuple):
        raise ValueError("Las condiciones deben ser una lista de condiciones.")
    else:
        condiciones = [_validar_condicion(tabla, parametros, permitir_tal_cual=True)]
        conjuncion = "todas"
    filas: list[dict] = []
    errores: list[FilaError] = []
    descartadas = 0
    detalle: list[FilaApartada] = []
    for numero, fila in enumerate(tabla.filas, 1):
        try:
            resultados = [_cumple_condicion(condicion, fila) for condicion in condiciones]
        except _ErrorCondicion as exc:
            errores.append(FilaError(fila, (exc.columna,), exc.motivo))
            continue
        cumple = all(resultados) if conjuncion == "todas" else any(resultados)
        if cumple:
            filas.append(fila)
        else:
            descartadas += 1
            # Lo que no pasa el filtro sale por la salida
            # incorrecta: no se pierde.
            errores.append(FilaError(
                fila,
                tuple(c["columna"].nombre for c in condiciones),
                "No pasa el filtro: no cumple "
                + ("todas las condiciones del filtro."
                   if conjuncion == "todas" and len(condiciones) > 1
                   else "ninguna condición del filtro."
                   if conjuncion == "alguna" and len(condiciones) > 1
                   else "la condición del filtro."),
                descartada=True))
            if len(detalle) < LIMITE_DETALLE_DESCARTADAS:
                detalle.append(
                    FilaApartada(
                        fila,
                        "El filtro la ha dejado fuera: no cumple "
                        + (
                            "todas las condiciones del filtro."
                            if conjuncion == "todas" and len(condiciones) > 1
                            else "ninguna condición del filtro."
                            if conjuncion == "alguna" and len(condiciones) > 1
                            else "la condición del filtro."
                        ),
                        numero,
                    )
                )
    avisos = (
        (f"El filtro ha dejado fuera {descartadas} "
         f"{'fila' if descartadas == 1 else 'filas'}, descartada"
         f"{'' if descartadas == 1 else 's'} a propósito.",)
        if descartadas else ()
    )
    # Lo que no pasa viaja por la salida incorrecta para no perderse,
    # marcado como descartado: se cuenta una sola vez, como
    # descartada, nunca «en error».
    return particionar(
        tabla.con_filas(filas),
        errores_previos=tuple(errores),
        avisos=avisos,
        descartadas=descartadas,
        detalle_descartadas=tuple(detalle),
    )


def _extraer_parte_fecha(parametros: dict, entradas: list[Tabla], parte: str) -> ResultadoAccion:
    def extraer(valor: Valor) -> int:
        convertido = convertir(valor, "fecha")
        assert isinstance(convertido, str)
        anio, mes, dia = (int(trozo) for trozo in convertido.split("-"))
        return {"anno": anio, "mes": mes, "dia": dia}[parte]

    return _transformar_columna(parametros, entradas, extraer, tipo_resultado="entero")


def _redondear(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    decimales = _numero_parametro(parametros, "decimales", 2)
    if decimales < 0 or decimales > 10:
        raise ValueError("Los decimales deben estar entre 0 y 10.")

    def redondear(valor: Valor) -> int | float:
        numero = convertir(valor, "numero")
        assert isinstance(numero, int | float)
        # Redondeo comercial, como en el reparto: la mitad sube
        # (2,675 con 2 decimales es 2,68 y 2,5 sin decimales es 3),
        # no el redondeo bancario de round() sobre el binario.
        if isinstance(numero, int):
            return numero
        cantidad = Decimal(str(numero))
        with localcontext() as contexto:
            contexto.prec = (
                max(28, len(cantidad.as_tuple().digits), cantidad.adjusted() + 1) + decimales + 2
            )
            redondeado = cantidad.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
        return _normalizar_numero(float(redondeado))

    return _transformar_columnas(
        _columnas_objetivo(entradas[0], parametros),
        entradas,
        redondear,
        tipo_resultado="numero",
    )


def _absoluto(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    def absoluto(valor: Valor) -> int | float:
        numero = convertir(valor, "numero")
        assert isinstance(numero, int | float)
        return _normalizar_numero(abs(numero))

    return _transformar_columna(parametros, entradas, absoluto, tipo_resultado="numero")


def _invertir(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    def invertir(valor: Valor) -> bool:
        convertido = convertir(valor, "si_no")
        assert isinstance(convertido, bool)
        return not convertido

    return _transformar_columna(parametros, entradas, invertir, tipo_resultado="si_no")


def _dividir_columna(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"))
    separador = parametros.get("separador")
    if separador is None:
        separador = " "
    if not isinstance(separador, str) or separador == "":
        raise ValueError("Escribe el separador por el que partir la columna.")
    primera = _nombre_nueva_columna(
        tabla, parametros.get("nueva_columna_1"), "primera columna nueva"
    )
    segunda = _nombre_nueva_columna(
        tabla, parametros.get("nueva_columna_2"), "segunda columna nueva"
    )
    if primera == segunda:
        raise ValueError("Las dos columnas nuevas deben llamarse distinto.")
    columnas = tabla.columnas + (Columna(primera, "texto"), Columna(segunda, "texto"))
    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        valor = fila.get(columna.nombre)
        if es_vacio(valor):
            nueva[primera] = None
            nueva[segunda] = None
        else:
            texto = str(valor)
            if separador in texto:
                parte1, parte2 = texto.split(separador, 1)
            else:
                parte1, parte2 = texto, None
            nueva[primera] = parte1
            nueva[segunda] = parte2
        filas.append(nueva)
    return particionar(Tabla(columnas, filas))


def _unir_columnas(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombres = _lista_columnas(tabla, parametros.get("columnas"), "columnas a unir")
    if len(nombres) < 2:
        raise ValueError("Elige al menos dos columnas para unir.")
    separador = parametros.get("separador")
    if separador is None:
        separador = " "
    if not isinstance(separador, str):
        raise ValueError("El separador debe ser texto.")
    ignorar_vacios = _es_si(parametros.get("ignorar_vacios"), "ignorar las celdas vacías")
    nueva_nombre = _nombre_nueva_columna(tabla, parametros.get("nueva_columna"), "columna nueva")
    columnas = tabla.columnas + (Columna(nueva_nombre, "texto"),)

    def parte_en_llano(nombre: str, fila: dict) -> str:
        valor = fila.get(nombre)
        if es_vacio(valor):
            return ""
        columna = tabla.columna(nombre)
        if columna is not None and columna.tipo == "duracion":
            try:
                minutos = convertir(valor, "duracion")
            except ValueError:
                return str(valor)
            assert isinstance(minutos, int | float)
            return formatear_duracion(minutos)
        # Como se lee en la tabla: «sí», no «True»; 45, no «45.0».
        texto = convertir(valor, "texto")
        return "" if texto is None else str(texto)

    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        partes = [parte_en_llano(nombre, fila) for nombre in nombres]
        if ignorar_vacios:
            partes = [parte for parte in partes if parte != ""]
        nueva[nueva_nombre] = separador.join(partes) if any(partes) else None
        filas.append(nueva)
    return particionar(Tabla(columnas, filas))


def _columna_por_ejemplos(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nueva_nombre = _nombre_nueva_columna(tabla, parametros.get("nueva_columna"), "columna nueva")
    ejemplos = parametros.get("ejemplos") or []
    if not isinstance(ejemplos, list | tuple) or not ejemplos:
        raise ValueError("Escribe 2 o 3 ejemplos de cómo quieres la columna nueva.")
    deduccion = deducir_desde_ejemplos(tabla.nombres(), list(tabla.filas), list(ejemplos))
    if deduccion is None:
        raise ValueError(
            "Con esos ejemplos no he podido deducir la transformación: prueba con "
            "otros ejemplos, por ejemplo escribiendo el valor completo de otra columna."
        )
    tipo = "entero" if deduccion["accion"] in ("anno", "mes", "dia") else "texto"
    columnas = tabla.columnas + (Columna(nueva_nombre, tipo),)
    filas = []
    for fila in tabla.filas:
        nueva = dict(fila)
        nueva[nueva_nombre] = aplicar_deduccion(deduccion, fila)
        filas.append(nueva)
    avisos = (f"Columna deducida de los ejemplos: {deduccion['descripcion']}.",)
    return particionar(Tabla(columnas, filas), avisos=avisos)


