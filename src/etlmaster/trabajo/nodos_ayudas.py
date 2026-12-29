"""Ayudas comunes de ejecución de las acciones del lienzo."""

import math
import unicodedata
from datetime import UTC, date, datetime, time
from decimal import ROUND_HALF_UP, Decimal, localcontext

from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    clave_canonica,
    convertir,
    encaja,
    es_vacio,
    nombre_visible_tipo,
)

from .nodos_resultado import (
    ZONA_NEGOCIO,
    FilaApartada,
    FilaError,
    ResultadoAccion,
)


def _columna_existente(tabla: Tabla, nombre: object, papel: str = "columna") -> Columna:
    """Columna pedida en los parámetros, o error llano si no está."""
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValueError(f"Elige la {papel} en los parámetros del nodo.")
    columna = tabla.columna(nombre)
    if columna is None:
        disponibles = ", ".join(f"«{n}»" for n in tabla.nombres()) or "ninguna"
        raise ValueError(
            f"La {papel} «{nombre}» no existe en la tabla. Columnas disponibles: {disponibles}."
        )
    return columna


def _lista_columnas(tabla: Tabla, nombres: object, papel: str) -> list[str]:
    """Lista de nombres de columna validados contra la tabla."""
    if nombres is None:
        return []
    if not isinstance(nombres, list | tuple):
        raise ValueError(f"«{papel}» debe ser una lista de columnas.")
    resultado: list[str] = []
    for nombre in nombres:
        _columna_existente(tabla, nombre, papel)
        if nombre not in resultado:
            resultado.append(nombre)  # type: ignore[arg-type]
    return resultado


def _columnas_malas(tabla: Tabla, fila: dict) -> tuple[str, ...]:
    """Columnas cuyo valor no encaja con el tipo de la columna."""
    return tuple(
        columna.nombre
        for columna in tabla.columnas
        if not encaja(fila.get(columna.nombre), columna.tipo)
    )


def _motivo_tipo(tabla: Tabla, malas: tuple[str, ...]) -> str:
    """Motivo llano para una fila con valores que no encajan."""
    partes = []
    for nombre in malas:
        columna = tabla.columna(nombre)
        tipo = columna.tipo if columna else "texto"
        partes.append(f"«{nombre}» debería ser {nombre_visible_tipo(tipo)}")
    return "Hay valores que no encajan: " + ", ".join(partes) + "."


def particionar(
    tabla: Tabla,
    *,
    errores_previos: tuple[FilaError, ...] = (),
    avisos: tuple[str, ...] = (),
    descartadas: int = 0,
    excluir_columnas: tuple[str, ...] = (),
    detalle_descartadas: tuple[FilaApartada, ...] = (),
) -> ResultadoAccion:
    """Reparte las filas entre salida correcta y salida de error por tipo.

    Args:
        tabla: tabla candidata con todas las filas.
        errores_previos: fallos propios de la acción, ya apartados.
        avisos: avisos de la acción.
        descartadas: filas descartadas a propósito por la acción.
        excluir_columnas: columnas que no apartan la fila aunque su valor
            no encaje con su tipo, porque la propia acción ya las ha
            juzgado (por ejemplo «Comprobar datos» marcando un NIF malo:
            marcarlo no debe mandar la fila a error por la puerta de atrás).
        detalle_descartadas: apartadas a propósito con su motivo.

    Returns:
        Resultado con las filas buenas en la tabla y las malas en
        ``filas_error`` con sus columnas malas marcadas.
    """
    buenas: list[dict] = []
    errores: list[FilaError] = list(errores_previos)
    # Solo las columnas con tipo distinto de texto pueden apartar una
    # fila; precalcularlas evita juzgar cada celda de texto.
    juzgadas = [
        columna
        for columna in tabla.columnas
        if columna.tipo != "texto" and columna.nombre not in excluir_columnas
    ]
    for fila in tabla.filas:
        malas = tuple(
            columna.nombre
            for columna in juzgadas
            if not encaja(fila.get(columna.nombre), columna.tipo)
        )
        if malas:
            errores.append(FilaError(fila, malas, _motivo_tipo(tabla, malas)))
        else:
            buenas.append(fila)
    avisos_finales = list(avisos)
    por_tipo = len(errores) - len(errores_previos)
    if por_tipo:
        avisos_finales.append(
            f"{por_tipo} fila ha ido a la salida de error porque hay "
            "valores que no encajan con el tipo de su columna."
            if por_tipo == 1
            else f"{por_tipo} filas han ido a la salida de error porque hay "
            "valores que no encajan con el tipo de su columna."
        )
    return ResultadoAccion(
        tabla.con_filas(buenas),
        tuple(errores),
        tuple(avisos_finales),
        descartadas,
        detalle_descartadas,
    )


def _con_aviso_cuentas(resultado: ResultadoAccion, aviso: str) -> ResultadoAccion:
    """Antepone el aviso de cuentas y retira el genérico de partición.

    El aviso de cuentas ya dice cuántas filas van apartadas y por qué;
    el genérico de ``particionar`` repetiría la misma cifra.
    """
    avisos = list(resultado.avisos)
    if resultado.filas_error and avisos and "salida de error porque" in avisos[-1]:
        avisos.pop()
    return ResultadoAccion(
        resultado.tabla,
        resultado.filas_error,
        (aviso, *avisos),
        resultado.descartadas,
        resultado.detalle_descartadas,
    )


def _clave_valor(valor: Valor) -> tuple[str, object]:
    """Clave comparable que distingue 1 de True y de «1»."""
    if isinstance(valor, bool):
        return ("si_no", valor)
    if isinstance(valor, int | float):
        return ("numero", Decimal(str(valor)))
    if valor is None:
        return ("vacio", None)
    return ("texto", valor)


def _clave_union(valor: Valor) -> tuple[str, object] | None:
    """Clave de unión: vacío no coincide con nada; 123 y «123» sí coinciden."""
    if es_vacio(valor):
        return None
    if isinstance(valor, bool):
        return ("si_no", valor)
    if isinstance(valor, int | float):
        return ("numero", Decimal(str(valor)))
    texto = str(valor).strip()
    try:
        numero = convertir(texto, "numero")
    except ValueError:
        return ("texto", texto)
    return ("numero", Decimal(str(numero)))


def _tipo_efectivo_union(tipo_principal: str, tipo_secundaria: str) -> str:
    """Tipo con el que se comparan dos claves de unión.

    Manda el tipo declarado: si un lado es texto y el otro fecha, se
    compara como fecha («05/02/2026» empareja con «2026-02-05»); las
    familias numéricas y de momento se funden en su tipo general.
    """
    if tipo_principal == tipo_secundaria:
        return tipo_principal
    numericos = {"entero", "numero", "porcentaje"}
    if tipo_principal in numericos and tipo_secundaria in numericos:
        # Con porcentaje manda porcentaje: «50 %» no es número para
        # convertir y fundirlo a numero perdía la pareja con 50.
        return "porcentaje" if "porcentaje" in (tipo_principal, tipo_secundaria) else "numero"
    if {tipo_principal, tipo_secundaria} == {"fecha", "fecha_hora"}:
        return "fecha_hora"
    if tipo_principal == "texto":
        return tipo_secundaria
    if tipo_secundaria == "texto":
        return tipo_principal
    # Familias distintas sin texto (sí/no contra entero, fecha contra
    # número): mandar el tipo principal hacía el emparejamiento
    # asimétrico (True encontraba 1, pero 1 no encontraba True).
    # Como texto no emparejan en ningún sentido.
    return "texto"


def _clave_union_tipo(valor: Valor, tipo: str) -> tuple[str, object] | None:
    """Clave de unión según el tipo de la columna; vacío no empareja.

    En texto manda el texto («001» y «1» son códigos distintos, aunque
    123 guardado como número sí empareja con «123»); en el resto manda
    el valor convertido (mismo instante con otra zona, misma fecha en
    otro formato, correo sin importar mayúsculas).
    """
    if es_vacio(valor):
        return None
    if tipo == "texto":
        if isinstance(valor, bool):
            return ("si_no", valor)
        if isinstance(valor, int | float):
            texto_numero = (
                str(int(valor)) if isinstance(valor, float) and valor.is_integer() else str(valor)
            )
            return ("texto", texto_numero)
        return ("texto", str(valor).strip())
    return clave_canonica(valor, tipo)


def clave_grupo_repetir(valor: Valor) -> tuple[str, object]:
    """Clave de reparto de la caja «Repetir por cada…».

    La misma regla que conciliar por grupo (``_clave_union``): vacío no
    empareja con nada —aquí forma su propio grupo visible «(sin valor)»,
    nunca desaparece en silencio—, 123 y «123» son el mismo valor y el
    texto va sin espacios extremos pero sensible a mayúsculas.

    Args:
        valor: valor de la columna de repetición en una fila.

    Returns:
        Clave comparable; ``("sin_valor", None)`` para el vacío.
    """
    clave = _clave_union(valor)
    return clave if clave is not None else ("sin_valor", None)


def _nombre_libre(nombre: str, usados: set[str]) -> str:
    """Nombre sin colisión: añade « (2)», « (3)»… si hace falta."""
    if nombre not in usados:
        return nombre
    contador = 2
    while f"{nombre} ({contador})" in usados:
        contador += 1
    return f"{nombre} ({contador})"


def _columnas_objetivo(tabla: Tabla, parametros: dict) -> list[str]:
    """Columnas sobre las que actúa un diálogo de varias columnas.

    Args:
        tabla: tabla de entrada.
        parametros: ``columnas`` (lista, manda si trae alguna) o la
            ``columna`` única de los diálogos antiguos. Una lista vacía no
            manda: es «ninguna marcada todavía» y se cae a ``columna``.

    Returns:
        Nombres validados contra la tabla.

    Raises:
        ValueError: si no hay ninguna columna elegida o alguna no existe.
    """
    columnas = parametros.get("columnas")
    if isinstance(columnas, list | tuple) and columnas:
        return _lista_columnas(tabla, columnas, "columnas")
    if columnas is not None and not isinstance(columnas, list | tuple):
        return _lista_columnas(tabla, columnas, "columnas")
    return [_columna_existente(tabla, parametros.get("columna")).nombre]


def _es_si(valor: object, papel: str) -> bool:
    """Parámetro sí/no: acepta booleano, «sí»/«no» y 1/0.

    Args:
        valor: valor del parámetro; ``None`` y vacío cuentan como no.
        papel: nombre del parámetro para el mensaje de error.

    Returns:
        ``True`` si es sí.

    Raises:
        ValueError: si el valor no es un sí ni un no, en lenguaje llano.
    """
    if valor is None or valor == "":
        return False
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, int) and valor in (0, 1):
        return bool(valor)
    if isinstance(valor, str):
        texto = valor.strip().casefold()
        if texto in ("sí", "si", "true"):
            return True
        if texto in ("no", "false"):
            return False
    raise ValueError(f"«{papel}» debe ser sí o no.")


def _nombre_derivado(parametros: dict, clave: str, derivado: str) -> str:
    """Nombre pedido para una columna nueva o el derivado por defecto.

    Raises:
        ValueError: si el nombre pedido no es texto.
    """
    crudo = parametros.get(clave)
    if crudo is None or (isinstance(crudo, str) and not crudo.strip()):
        return derivado
    if not isinstance(crudo, str):
        raise ValueError("El nombre de la columna nueva debe ser texto.")
    return crudo.strip()


def _hoy() -> date:
    """Fecha de hoy en la zona de negocio (Europe/Madrid)."""
    return datetime.now(ZONA_NEGOCIO).date()


def _momento_de_valor(valor: Valor) -> tuple[date | datetime, bool]:
    """Fecha o fecha con hora de una celda, y si trae hora.

    Raises:
        ValueError: si el valor no es una fecha válida.
    """
    momento: date | datetime = _fecha_de_valor(valor)
    texto = str(valor).strip()
    if "T" in texto or (" " in texto and ":" in texto):
        convertido = convertir(valor, "fecha_hora")
        return datetime.fromisoformat(str(convertido)), True
    return momento, False


def _momento_comparable(valor: Valor) -> datetime:
    """Instante comparable de una fecha con hora, en UTC sin zona.

    Con zona se pasa a UTC (10:00+02:00 y 08:00Z son el mismo
    instante); sin zona se queda la hora de pared escrita, igual que
    en las uniones y en el panel de datos. Comparar el texto ISO tal
    cual ordenaba por la hora escrita, no por el instante.

    Raises:
        ValueError: si el valor no es una fecha con hora válida.
    """
    convertido = convertir(valor, "fecha_hora")
    momento = datetime.fromisoformat(str(convertido))
    if momento.tzinfo is not None:
        momento = momento.astimezone(UTC).replace(tzinfo=None)
    return momento


def _fecha_de_valor(valor: Valor) -> date:
    """Fecha de un valor de celda, o error llano si no es una fecha.

    Args:
        valor: valor no vacío de la celda.

    Returns:
        La fecha.

    Raises:
        ValueError: si el valor no es una fecha válida, con el motivo.
    """
    convertido = convertir(valor, "fecha")
    assert isinstance(convertido, str)
    return date.fromisoformat(convertido)


def _indice_secundaria(
    tabla: Tabla, clave: str, tipo: str | None = None
) -> dict[tuple[str, object], list[dict]]:
    """Índice de la tabla secundaria por su clave de unión.

    Con ``tipo`` la clave se compara según ese tipo (ver
    ``_clave_union_tipo``); sin él, la regla antigua sin tipo.
    """
    indice: dict[tuple[str, object], list[dict]] = {}
    for fila in tabla.filas:
        clave_union = (
            _clave_union_tipo(fila.get(clave), tipo)
            if tipo is not None
            else _clave_union(fila.get(clave))
        )
        if clave_union is not None:
            indice.setdefault(clave_union, []).append(fila)
    return indice


def _numero_o_none(valor: Valor, columna: str) -> Decimal | None:
    """Importe como Decimal; vacío es None y lo que no es número, error llano."""
    if es_vacio(valor):
        return None
    try:
        convertido = convertir(valor, "numero")
    except ValueError as exc:
        raise ValueError(f"«{columna}» vale «{valor}» y no es un número.") from exc
    assert isinstance(convertido, int | float)
    return Decimal(str(convertido))


def _dinero_texto(cantidad: Decimal) -> str:
    """Importe en llano con coma decimal: «1.234,50»."""
    texto = f"{abs(cantidad):,.2f}"
    entero, _, decimales = texto.partition(".")
    return f"{'-' if cantidad < 0 else ''}{entero.replace(',', '.')},{decimales}"


def _normalizar_numero(numero: int | float) -> int | float:
    """Sin ruido binario y entero si no hay fracción (5.0 → 5).

    Sumar importes en binario dejaba artefactos tipo
    89719.660000000000406 en la salida (entornos tienda/restaurante):
    se redondea a 10 decimales, la misma regla que informes, sin
    tocar una precisión legítima de hasta 10 decimales.
    """
    if isinstance(numero, float) and math.isfinite(numero):
        redondeado = round(numero, 10)
        return int(redondeado) if redondeado.is_integer() else redondeado
    return numero


def _clave_orden(valor: Valor, tipo: str) -> tuple[int, Decimal, str]:
    """Clave de ordenación comparable según el tipo de la columna."""
    cero = Decimal(0)
    if tipo in ("entero", "numero", "porcentaje", "duracion"):
        try:
            convertido = convertir(valor, "duracion" if tipo == "duracion" else "porcentaje")
        except ValueError:
            return (1, cero, str(valor).casefold())
        assert isinstance(convertido, int | float)
        return (0, Decimal(str(convertido)), "")
    if tipo in ("fecha", "fecha_hora", "hora"):
        try:
            if tipo == "fecha_hora":
                # Por instante en UTC, no por la hora escrita con su zona.
                return (0, cero, _momento_comparable(valor).isoformat(timespec="microseconds"))
            if tipo == "hora":
                # Forma completa: «09:30:01» va antes que «09:31» también
                # como texto, y la fracción de segundo no se pierde.
                hora = time.fromisoformat(str(convertir(valor, "hora")))
                return (0, cero, hora.isoformat(timespec="microseconds"))
            convertido_texto = convertir(valor, tipo)
        except ValueError:
            return (1, cero, str(valor).casefold())
        return (0, cero, str(convertido_texto))
    if isinstance(valor, bool):
        return (0, Decimal(int(valor)), "")
    if isinstance(valor, int | float):
        try:
            return (0, Decimal(str(valor)), "")
        except Exception:
            return (1, cero, str(valor).casefold())
    return (1, cero, str(valor).casefold())


def _transformar_columnas(
    nombres: list[str], entradas: list[Tabla], funcion, *, tipo_resultado=None
) -> ResultadoAccion:
    """Aplica una función valor→valor a varias columnas y particiona.

    Si en una fila falla alguna columna, la fila entera va a la salida de
    error con las columnas malas marcadas y sin tocar: nada a medias.
    """
    tabla = entradas[0]
    columnas = tuple(
        Columna(c.nombre, tipo_resultado or c.tipo) if c.nombre in nombres else c
        for c in tabla.columnas
    )
    filas = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        malas: list[str] = []
        motivos: list[str] = []
        for nombre in nombres:
            valor = fila.get(nombre)
            if es_vacio(valor):
                continue
            try:
                nueva[nombre] = funcion(valor)
            except ValueError as exc:
                malas.append(nombre)
                motivos.append(str(exc))
        if malas:
            errores.append(FilaError(fila, tuple(malas), " ".join(motivos)))
        else:
            filas.append(nueva)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores))


def _transformar_columna(parametros, entradas, funcion, *, tipo_resultado=None):
    """Aplica una función valor→valor a una columna y particiona por tipo."""
    tabla = entradas[0]
    columna = _columna_existente(tabla, parametros.get("columna"))
    return _transformar_columnas([columna.nombre], entradas, funcion, tipo_resultado=tipo_resultado)


def _sin_acentos(texto: str) -> str:
    """Quita acentos y diéresis conservando la ñ como letra distinta."""
    protegido = texto.replace("ñ", "\ue000").replace("Ñ", "\ue001")
    descompuesto = unicodedata.normalize("NFD", protegido)
    limpio = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return limpio.replace("\ue000", "ñ").replace("\ue001", "Ñ")


# Tipos que se comparan como texto: en ellos, y solo en ellos,
# «comparar tal cual» hace que mayúsculas y espacios extremos cuenten.
_TIPOS_TEXTO = ("texto", "email", "url")


def _comparable(valor: Valor, tipo: str, tal_cual: bool = False) -> object:
    """Valor comparable según el tipo de columna, o ValueError llano.

    En texto, sin ``tal_cual`` se compara sin distinguir mayúsculas ni
    espacios de los extremos, como siempre; con ``tal_cual`` el texto
    se compara tal cual viene. Los acentos cuentan en los dos modos.
    En los demás tipos manda el valor (01 y 1 son el mismo número) y
    ``tal_cual`` no cambia nada.
    """
    if tipo in ("entero", "numero", "porcentaje"):
        return convertir(valor, "porcentaje")
    if tipo == "fecha_hora":
        return _momento_comparable(valor)
    if tipo == "fecha":
        return _fecha_de_valor(valor)
    if tipo == "hora":
        return time.fromisoformat(str(convertir(valor, "hora")))
    if tipo == "si_no":
        return convertir(valor, "si_no")
    if tal_cual and tipo in _TIPOS_TEXTO:
        return str(valor)
    return str(valor).strip().casefold()


def _numero_parametro(parametros: dict, clave: str, por_defecto: int) -> int:
    """Entero de un parámetro numérico, con error llano si no encaja."""
    crudo = parametros.get(clave, por_defecto)
    try:
        numero = convertir(crudo, "entero")
    except ValueError as exc:
        raise ValueError(f"«{clave}» debe ser un número entero.") from exc
    assert isinstance(numero, int)
    return numero


def _nombre_nueva_columna(tabla: Tabla, crudo: object, papel: str) -> str:
    """Nombre válido y libre para una columna nueva."""
    if not isinstance(crudo, str) or not crudo.strip():
        raise ValueError(f"Pon un nombre a la {papel}.")
    nombre = crudo.strip()
    if tabla.columna(nombre) is not None:
        raise ValueError(f"Ya hay una columna llamada «{nombre}». Elige otro nombre.")
    return nombre


def _texto_resultado(valor: object) -> str | None:
    """Resultado de una regla como texto; vacío es ``None``, no «»."""
    if valor is None or (isinstance(valor, str) and valor == ""):
        return None
    if isinstance(valor, bool):
        return "sí" if valor else "no"
    return str(valor)


def _clave_historico(valor: Valor, tipo: str = "texto") -> tuple[str, object]:
    """Identidad de un valor en el histórico según el tipo de su columna.

    La misma clave escrita de otra manera es la misma persona: en
    número 1, «1.0» y «01»; en fecha dos formatos del mismo día; en
    correo otra capitalización. En texto «001» y «1» siguen siendo
    códigos distintos.
    """
    if es_vacio(valor):
        return ("vacio", None)
    clave = clave_canonica(valor, tipo)
    return clave if clave is not None else ("vacio", None)


def _decimal_llano(valor: object, papel: str) -> Decimal:
    """Número escrito por el usuario («1.234,56») como Decimal exacto."""
    if isinstance(valor, bool) or valor is None or (isinstance(valor, str) and not valor.strip()):
        raise ValueError(f"Escribe {papel}, por ejemplo 1.234,56.")
    try:
        convertido = convertir(valor, "numero")  # type: ignore[arg-type]
    except ValueError as exc:
        raise ValueError(f"«{valor}» no es un importe válido para {papel}.") from exc
    assert isinstance(convertido, int | float)
    return Decimal(str(convertido))


def _peso_decimal(valor: object, tipo: str) -> Decimal:
    """Peso de una fila como Decimal; la duración cuenta en minutos."""
    convertido = convertir(valor, "duracion" if tipo == "duracion" else "numero")  # type: ignore[arg-type]
    assert isinstance(convertido, int | float)
    return Decimal(str(convertido))


def _numero_sin_ceros(cantidad: Decimal) -> str:
    """Decimal en llano sin ceros de más: «1.234,5», «3»."""
    texto = format(cantidad.normalize(), "f")
    entero, _, decimales = texto.partition(".")
    signo = "-" if entero.startswith("-") else ""
    entero = entero.lstrip("-")
    agrupado = f"{int(entero):,}".replace(",", ".") if entero else "0"
    return f"{signo}{agrupado}" + (f",{decimales}" if decimales else "")


def _decimal_serie(valor: object, tipo: str) -> Decimal:
    """Valor de la serie como Decimal exacto; duración en minutos."""
    convertido = convertir(valor, "duracion" if tipo == "duracion" else "numero")  # type: ignore[arg-type]
    assert isinstance(convertido, int | float)
    return Decimal(str(convertido))


def _salida_serie(cantidad: Decimal, *, redondear: bool = False) -> int | float:
    """Decimal como número de celda, sin ruido binario de más."""
    if redondear:
        with localcontext() as contexto:
            contexto.prec = max(60, len(cantidad.as_tuple().digits) + 20)
            cantidad = cantidad.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if cantidad == cantidad.to_integral_value():
        return int(cantidad)
    return float(cantidad.normalize())


