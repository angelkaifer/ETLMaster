"""Operaciones: mapear, calculadora, agrupar, resumir y ordenar."""

import ast
import math
import re
from decimal import Decimal, localcontext

from etlmaster.dominio.piezas_trasladadas import origen_de
from etlmaster.dashboard.informes import PERCENTILES, calcular_informe, media_ponderada, percentil
from etlmaster.dominio.tipos import (
    Columna,
    Tabla,
    Valor,
    clave_canonica,
    convertir,
    error_valores_que_no_encajan,
    es_ambiguo_miles,
    es_vacio,
)

from .nodos_ayudas import (
    _clave_orden,
    _columna_existente,
    _con_aviso_cuentas,
    _lista_columnas,
    _normalizar_numero,
    _texto_resultado,
    particionar,
)
from .nodos_resultado import (
    FilaError,
    ResultadoAccion,
)


def _mapear(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Volcar en otra tabla»: destino conserva y recibe las volcadas.

    La tabla de destino (segunda entrada) conserva sus filas tal cual
    y debajo se le añaden las filas importadas de la de origen
    (primera entrada), colocadas según la asignación de columnas:
    cada columna de destino sale de una de origen, de un valor fijo o
    queda vacía; las columnas de origen no especificadas se descartan
    y las de destino sin asignación quedan vacías en las filas
    importadas. El tipo de destino manda en las importadas: una cuyo
    valor no encaje va apartada a la salida de error y no pasa. Las
    filas que ya tenía el destino no se vuelven a juzgar: se
    conservan, aunque un valor suyo no encajara con su propio tipo
    (llegó así en bruto y no es este paso quien lo aparta).

    Compatibilidad: el id interno sigue siendo «mapear» y las
    asignaciones guardadas se leen igual; lo que cambia es la
    semántica declarada (antes solo salían las importadas, ahora
    también las que ya tenía el destino), sin migración destructiva.
    """
    origen, destino = entradas
    asignaciones = parametros.get("asignaciones") or []
    if not isinstance(asignaciones, list | tuple):
        raise ValueError("Revisa dónde va cada columna y vuelve a guardarlo.")
    por_destino: dict[str, dict] = {}
    usados_origen: set[str] = set()
    for asignacion in asignaciones:
        if not isinstance(asignacion, dict):
            raise ValueError("Revisa dónde va cada columna y vuelve a guardarlo.")
        campo_destino = asignacion.get("campo_receptor")
        if not isinstance(campo_destino, str) or destino.columna(campo_destino) is None:
            raise ValueError(
                f"La columna «{campo_destino}» ya no está en la tabla de destino. "
                "Elige otra; no se ha añadido nada."
            )
        if campo_destino in por_destino:
            raise ValueError(
                f"La columna de destino «{campo_destino}» está rellena dos veces. "
                "Deja una sola; no se ha añadido nada."
            )
        de_donde = asignacion.get("origen", "vacio")
        if de_donde not in ("campo", "fijo", "vacio"):
            raise ValueError(
                f"Elige de dónde sale «{campo_destino}»: de una columna de "
                "origen, un valor fijo o vacío."
            )
        if de_donde == "campo":
            campo_origen = asignacion.get("valor")
            if not isinstance(campo_origen, str) or origen.columna(campo_origen) is None:
                raise ValueError(
                    f"La columna «{campo_origen}» ya no está en la tabla de origen. "
                    "Elige otra; no se ha añadido nada."
                )
            usados_origen.add(campo_origen)
        por_destino[campo_destino] = asignacion
    importadas: list[dict] = []
    for fila in origen.filas:
        nueva: dict = {}
        for columna in destino.columnas:
            asignacion = por_destino.get(columna.nombre)
            if asignacion is None or asignacion.get("origen", "vacio") == "vacio":
                nueva[columna.nombre] = None
            elif asignacion["origen"] == "campo":
                nueva[columna.nombre] = fila.get(asignacion["valor"])
            else:
                nueva[columna.nombre] = asignacion.get("valor")
        importadas.append(nueva)
    # Solo las importadas se juzgan contra el tipo de destino; las que
    # ya tenía el destino se conservan tal cual, sin re-juzgarlas.
    juzgadas = particionar(Tabla(destino.columnas, importadas))
    resultado = ResultadoAccion(
        tabla=Tabla(
            destino.columnas,
            [dict(fila) for fila in destino.filas] + list(juzgadas.tabla.filas),
        ),
        filas_error=juzgadas.filas_error,
        avisos=juzgadas.avisos,
        descartadas=juzgadas.descartadas,
        detalle_descartadas=juzgadas.detalle_descartadas,
    )
    descartadas = [n for n in origen.nombres() if n not in usados_origen]
    desde_origen = sum(1 for a in por_destino.values() if a.get("origen", "vacio") == "campo")
    con_fijo = sum(1 for a in por_destino.values() if a.get("origen") == "fijo")
    vacias = len(destino.columnas) - desde_origen - con_fijo
    palabra_apartadas = "apartada" if len(resultado.filas_error) == 1 else "apartadas"
    palabra_usadas = "usada" if len(usados_origen) == 1 else "usadas"
    palabra_descartadas = "descartada" if len(descartadas) == 1 else "descartadas"
    palabra_vacias = "vacía" if vacias == 1 else "vacías"
    cuentas = (
        f"Filas: la tabla de destino tenía {len(destino.filas)} "
        f"{'fila' if len(destino.filas) == 1 else 'filas'}, que se "
        f"{'conserva' if len(destino.filas) == 1 else 'conservan'} "
        f"tal cual, y se le importan {len(origen.filas)} "
        f"{'fila' if len(origen.filas) == 1 else 'filas'} de origen: "
        f"{len(destino.filas)} + {len(origen.filas)} = "
        f"{len(destino.filas) + len(origen.filas)} en total, de las que "
        f"{len(resultado.tabla.filas)} salen en la salida correcta y "
        f"{len(resultado.filas_error)} {palabra_apartadas} por no encajar "
        "en el tipo de destino, que no pasan a la salida. "
        f"Columnas de origen: {len(usados_origen)} {palabra_usadas} y "
        f"{len(descartadas)} {palabra_descartadas} por no especificadas, de "
        f"{len(origen.columnas)}. Columnas de destino en las filas "
        f"importadas: {desde_origen} desde origen, {con_fijo} con valor "
        f"fijo y {vacias} {palabra_vacias}, de {len(destino.columnas)}."
    )
    if descartadas:
        lista = ", ".join(f"«{nombre}»" for nombre in descartadas)
        cuentas += f" Se descartan: {lista}."
    return _con_aviso_cuentas(resultado, cuentas)


def _eliminar_columna(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """«Eliminar columnas»: quita las marcadas (una o varias), filas intactas.

    Compatibilidad: un paso guardado con el parámetro antiguo de una
    sola columna («columna») sigue ejecutando igual; si viene la
    lista nueva («columnas»), manda la lista, aunque el parámetro
    antiguo siga guardado. Si alguna marcada no existe o se marcaran
    todas, error en llano antes de tocar nada.
    """
    tabla = entradas[0]
    if isinstance(parametros.get("columnas"), list | tuple):
        nombres = _lista_columnas(tabla, parametros.get("columnas"), "columnas que se eliminan")
    elif parametros.get("columna"):
        nombres = [
            _columna_existente(tabla, parametros.get("columna"), "columna que se elimina").nombre
        ]
    else:
        nombres = []
    if not nombres:
        raise ValueError("Marca al menos una columna para eliminar; no se ha cambiado nada.")
    if len(nombres) >= len(tabla.columnas):
        raise ValueError(
            "No se pueden eliminar todas las columnas: la tabla se "
            "quedaría sin columnas. Deja al menos una; no se ha "
            "cambiado nada."
        )
    eliminar = set(nombres)
    columnas = tuple(c for c in tabla.columnas if c.nombre not in eliminar)
    filas = [
        {nombre: fila.get(nombre) for nombre in (c.nombre for c in columnas)}
        for fila in tabla.filas
    ]
    resultado = particionar(Tabla(columnas, filas))
    lista = ", ".join(f"«{nombre}»" for nombre in nombres)
    cuentas = (
        f"Se {'ha eliminado la columna' if len(nombres) == 1 else 'han eliminado las columnas'} "
        f"{lista}. Columnas: {len(tabla.columnas)} - {len(nombres)} = "
        f"{len(columnas)}. Filas: {len(tabla.filas)} entraron y "
        f"{len(tabla.filas)} salen en total "
        f"({len(resultado.tabla.filas)} en la salida correcta y "
        f"{len(resultado.filas_error)} apartadas en la de error); eliminar "
        "columnas no quita ninguna fila."
    )
    return _con_aviso_cuentas(resultado, cuentas)


def _seleccionar_renombrar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    pedidas = parametros.get("columnas") or []
    if not isinstance(pedidas, list | tuple) or not pedidas:
        raise ValueError("Elige al menos una columna que se quede.")
    columnas: list[Columna] = []
    pares: list[tuple[str, str]] = []
    destinos: set[str] = set()
    for pedida in pedidas:
        if not isinstance(pedida, dict):
            raise ValueError("Cada columna elegida debe decir origen y destino.")
        origen = _columna_existente(tabla, pedida.get("origen"), "columna de origen")
        destino_crudo = pedida.get("destino")
        if not isinstance(destino_crudo, str) or not destino_crudo.strip():
            raise ValueError(f"La columna «{origen.nombre}» necesita un nombre nuevo no vacío.")
        destino = destino_crudo.strip()
        if destino in destinos:
            raise ValueError(f"El nombre nuevo «{destino}» está repetido.")
        destinos.add(destino)
        columnas.append(Columna(destino, origen.tipo))
        pares.append((origen.nombre, destino))
    filas = [{destino: fila.get(origen) for origen, destino in pares} for fila in tabla.filas]
    perdidas = [n for n in tabla.nombres() if n not in {o for o, _ in pares}]
    avisos: tuple[str, ...] = ()
    if perdidas:
        lista = ", ".join(f"«{nombre}»" for nombre in perdidas)
        avisos = (f"Estas columnas no se quedan y se perderán: {lista}.",)
    return particionar(Tabla(tuple(columnas), filas), avisos=avisos)


_COLUMNA_EN_EXPRESION_RE = re.compile(r"\[([^\]]+)\]")
_OPERADORES = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.Pow)


def _validar_expresion(nodo: ast.AST, variables: set[str]) -> None:
    """Solo números, columnas, + - * / % **, paréntesis y signo."""
    if isinstance(nodo, ast.Expression):
        _validar_expresion(nodo.body, variables)
    elif isinstance(nodo, ast.BinOp) and isinstance(nodo.op, _OPERADORES):
        _validar_expresion(nodo.left, variables)
        _validar_expresion(nodo.right, variables)
    elif isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.UAdd | ast.USub):
        _validar_expresion(nodo.operand, variables)
    elif (
        isinstance(nodo, ast.Call)
        and isinstance(nodo.func, ast.Name)
        and nodo.func.id == "abs"
        and len(nodo.args) == 1
        and not nodo.keywords
    ):
        _validar_expresion(nodo.args[0], variables)
    elif (
        isinstance(nodo, ast.Name)
        and nodo.id in variables
        or (
            isinstance(nodo, ast.Constant)
            and isinstance(nodo.value, int | float)
            and not isinstance(nodo.value, bool)
        )
    ):
        return
    else:
        raise ValueError(
            "La expresión solo admite números, columnas entre corchetes, "
            "+ - * / % **, paréntesis y abs(…)."
        )


def _resultado_acotado(resultado: int | float) -> int | float:
    """Rechaza resultados que no caben en un número normal.

    Args:
        resultado: valor calculado de una operación.

    Returns:
        El mismo valor si es finito y de magnitud razonable.

    Raises:
        OverflowError: si es infinito o supera 10**308 en valor absoluto.
    """
    if isinstance(resultado, float) and not math.isfinite(resultado):
        raise OverflowError("el resultado es demasiado grande")
    if abs(resultado) > 10**308:
        raise OverflowError("el resultado es demasiado grande")
    return resultado


def _evaluar(nodo: ast.AST, valores: dict[str, int | float]) -> int | float:
    """Evalúa la expresión ya validada con los valores de una fila."""
    if isinstance(nodo, ast.Expression):
        return _evaluar(nodo.body, valores)
    if isinstance(nodo, ast.Constant):
        return nodo.value  # type: ignore[return-value]
    if isinstance(nodo, ast.Name):
        return valores[nodo.id]
    if isinstance(nodo, ast.UnaryOp):
        operando = _evaluar(nodo.operand, valores)
        return operando if isinstance(nodo.op, ast.UAdd) else -operando
    if isinstance(nodo, ast.Call):  # solo abs(…), validado antes
        return abs(_evaluar(nodo.args[0], valores))
    if isinstance(nodo, ast.BinOp):
        izquierda = _evaluar(nodo.left, valores)
        derecha = _evaluar(nodo.right, valores)
        if isinstance(nodo.op, ast.Add):
            return _resultado_acotado(izquierda + derecha)
        if isinstance(nodo.op, ast.Sub):
            return _resultado_acotado(izquierda - derecha)
        if isinstance(nodo.op, ast.Mult):
            return _resultado_acotado(izquierda * derecha)
        if isinstance(nodo.op, ast.Div):
            if derecha == 0:
                raise ZeroDivisionError("división por cero")
            return izquierda / derecha
        if isinstance(nodo.op, ast.Mod):
            if derecha == 0:
                raise ZeroDivisionError("resto de dividir por cero")
            return izquierda % derecha
        if isinstance(nodo.op, ast.Pow):
            if abs(derecha) > 1000:
                raise OverflowError("exponente demasiado grande")
            # Potencias anidadas ((10**1000)**1000) crearían enteros con
            # millones de dígitos y colgarían la aplicación: se estima el
            # tamaño antes de calcular y se rechaza lo que no cabe en un
            # número normal.
            if abs(izquierda) > 1 and derecha > 0:
                digitos = derecha * math.log10(abs(izquierda))
                if digitos > 308:
                    raise OverflowError("el resultado es demasiado grande")
            resultado = izquierda**derecha
            if isinstance(resultado, complex):
                raise ValueError("el resultado no es un número real")
            return _resultado_acotado(resultado)
    raise ValueError("Expresión no admitida.")


def _calculadora(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    tabla = entradas[0]
    nombre_crudo = parametros.get("nombre_nueva") or "resultado"
    if not isinstance(nombre_crudo, str) or not nombre_crudo.strip():
        raise ValueError("Pon un nombre a la columna nueva.")
    nombre_nueva = nombre_crudo.strip()
    if tabla.columna(nombre_nueva) is not None:
        raise ValueError(
            f"Ya hay una columna llamada «{nombre_nueva}». Elige otro nombre "
            "para la columna calculada."
        )
    expresion = parametros.get("expresion")
    if not isinstance(expresion, str) or not expresion.strip():
        raise ValueError(
            "Escribe la expresión, con las columnas entre corchetes: [importe] * 1.21."
        )
    columnas_usadas: list[str] = []
    variables: dict[str, str] = {}

    def _sustituir(coincidencia: re.Match) -> str:
        nombre = coincidencia.group(1).strip()
        _columna_existente(tabla, nombre, "columna de la expresión")
        if nombre not in columnas_usadas:
            columnas_usadas.append(nombre)
            variables[f"col{len(columnas_usadas)}"] = nombre
        variable = next(v for v, n in variables.items() if n == nombre)
        return variable

    texto_python = _COLUMNA_EN_EXPRESION_RE.sub(_sustituir, expresion)
    # Coma decimal española: «[importe] * 1,21» vale igual que 1.21.
    texto_python = re.sub(r"(\d),(\d)", r"\1.\2", texto_python)
    if "[" in texto_python or "]" in texto_python:
        raise ValueError("Revisa los corchetes de la expresión: [columna].")
    try:
        arbol = ast.parse(texto_python, mode="eval")
    except SyntaxError as exc:
        raise ValueError("La expresión no se entiende. Ejemplo: [importe] * 1.21.") from exc
    _validar_expresion(arbol, set(variables))
    columnas = tabla.columnas + (Columna(nombre_nueva, "numero"),)
    filas: list[dict] = []
    errores: list[FilaError] = []
    for fila in tabla.filas:
        nueva = dict(fila)
        valores: dict[str, int | float] = {}
        vacio = False
        fallo: str | None = None
        columna_mala: str | None = None
        for variable, nombre in variables.items():
            valor = fila.get(nombre)
            if es_vacio(valor):
                vacio = True
                break
            try:
                convertido = convertir(valor, "numero")
            except ValueError:
                fallo = f"«{nombre}» vale «{valor}» y no es un número."
                columna_mala = nombre
                break
            assert isinstance(convertido, int | float)
            valores[variable] = convertido
        if fallo is not None:
            nueva[nombre_nueva] = None
            errores.append(FilaError(nueva, (columna_mala or nombre_nueva,), fallo))
            continue
        if vacio:
            # Vacío no es error: el resultado queda vacío.
            nueva[nombre_nueva] = None
            filas.append(nueva)
            continue
        try:
            resultado = _evaluar(arbol, valores)
        except (ZeroDivisionError, OverflowError, ValueError) as exc:
            nueva[nombre_nueva] = None
            errores.append(
                FilaError(
                    nueva,
                    (nombre_nueva,),
                    f"No se ha podido calcular «{nombre_nueva}»: {exc}.",
                )
            )
            continue
        nueva[nombre_nueva] = _normalizar_numero(resultado)
        filas.append(nueva)
    return particionar(Tabla(columnas, filas), errores_previos=tuple(errores))


_MEDIDAS = (
    "contar",
    "sumar",
    "media",
    "minimo",
    "maximo",
    "distintos",
    "juntar_textos",
    "primero",
    "ultimo",
    "mediana",
    "percentil_25",
    "percentil_75",
    "percentil_90",
    "media_ponderada",
    "porcentaje",
    "porcentaje_total",
)
_NOMBRE_MEDIDA = {
    "contar": "filas",
    "sumar": "suma de {campo}",
    "media": "media de {campo}",
    "minimo": "mínimo de {campo}",
    "maximo": "máximo de {campo}",
    "distintos": "distintos de {campo}",
    "juntar_textos": "textos de {campo}",
    "primero": "primero de {campo}",
    "ultimo": "último de {campo}",
    "porcentaje": "{campo} como % de {base}",
    "porcentaje_total": "{campo} (% del total)",
}


def _agrupar_resumir(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    # Excepción a la partición: agrega. Si un valor no vacío no encaja en
    # el tipo medido, el paso se bloquea con error en llano y sin cifra:
    # ningún resumen obvia valores presentando un total que no es el total.
    tabla = entradas[0]
    origen = origen_de(parametros)
    if origen is not None and origen.get("banco") == "r":
        # Definición migrada desde el banco R: se honra su semántica
        # (un solo grupo sin clave y sus nombres de columna) delegando
        # en el cálculo de la pieza R de siempre.
        originales = origen.get("parametros") or {}
        campos = originales.get("agrupar_campos")
        if not isinstance(campos, list) or not campos:
            unico = originales.get("agrupar")
            campos = [unico] if isinstance(unico, str) and unico.strip() else []
        for campo in campos:
            _columna_existente(tabla, campo, "columna de agrupación")
        medida = str(originales.get("medida") or "media").strip()
        medida = {"total": "sumar", "cuenta": "contar"}.get(medida, medida)
        campo_medida = str(originales.get("campo_medida") or "").strip() or None
        campo_base = str(originales.get("campo_base") or "").strip() or None
        if medida != "contar":
            _columna_existente(tabla, campo_medida, "campo de la medida")
        if medida in ("porcentaje", "media_ponderada"):
            _columna_existente(tabla, campo_base, "columna respecto a la que se calcula")
        tabla_resultado, avisos_calculo, _total = calcular_informe(
            tabla,
            tuple(campos),
            medida,
            None if medida == "contar" else campo_medida,
            campo_base if medida in ("porcentaje", "media_ponderada") else None,
        )
        return ResultadoAccion(tabla_resultado, (), tuple(avisos_calculo), 0)
    agrupar = _lista_columnas(tabla, parametros.get("agrupar"), "columnas de agrupación")
    medidas_crudas = parametros.get("medidas") or []
    if not isinstance(medidas_crudas, list | tuple) or not medidas_crudas:
        raise ValueError("Elige al menos una medida: contar, sumar, media…")
    medidas: list[dict] = []
    nombres_salida = list(agrupar)
    for cruda in medidas_crudas:
        if not isinstance(cruda, dict):
            raise ValueError("Cada medida debe decir campo, medida y nombre.")
        medida = cruda.get("medida")
        if medida not in _MEDIDAS:
            lista = ", ".join(_MEDIDAS)
            raise ValueError(f"La medida debe ser una de estas: {lista}.")
        campo = cruda.get("campo")
        if campo in (None, ""):
            if medida != "contar":
                raise ValueError(f"Para «{medida}» hay que elegir un campo.")
            campo = None
        else:
            _columna_existente(tabla, campo, "campo de la medida")
        campo_base = cruda.get("campo_base") or None
        if medida in ("porcentaje", "media_ponderada"):
            if not campo_base:
                raise ValueError(
                    "Para el porcentaje hay que elegir la columna "
                    "respecto a la que se calcula: por ejemplo, coste "
                    "como % de ventas."
                    if medida == "porcentaje"
                    else "Para la media ponderada hay que elegir la "
                    "columna que hace de peso: por ejemplo, precio "
                    "medio según las unidades vendidas."
                )
            _columna_existente(
                tabla,
                campo_base,
                "columna respecto a la que se calcula"
                if medida == "porcentaje"
                else "columna que hace de peso",
            )
        else:
            campo_base = None
        nombre_crudo = cruda.get("nombre")
        if isinstance(nombre_crudo, str) and nombre_crudo.strip():
            nombre = nombre_crudo.strip()
        else:
            nombre = _NOMBRE_MEDIDA[medida].format(campo=campo, base=campo_base)
        if nombre in nombres_salida:
            raise ValueError(f"El nombre de columna «{nombre}» está repetido.")
        nombres_salida.append(nombre)
        medidas.append(
            {"campo": campo, "medida": medida, "nombre": nombre, "campo_base": campo_base}
        )
    grupos: dict[tuple, list[dict]] = {}
    orden: list[tuple] = []
    sin_clave = 0
    for indice, fila in enumerate(tabla.filas):
        # Vacío no coincide con vacío: una fila con la clave vacía (en
        # alguna columna de agrupación) forma su propio grupo, para que
        # los clientes sin NIF no se conviertan en un falso tercero
        # gigante. Sin columnas de agrupación sí hay un solo grupo total.
        if agrupar and any(es_vacio(fila.get(nombre)) for nombre in agrupar):
            sin_clave += 1
            clave = (("sin_clave", indice),)
        else:
            # Grupo según el tipo de cada columna: en número «1» y
            # «1.0» son el mismo grupo; en texto «001» y «1» no.
            clave = tuple(
                clave_canonica(
                    fila.get(nombre),
                    (tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto"),
                )
                or ("vacio", None)
                for nombre in agrupar
            )
        if clave not in grupos:
            grupos[clave] = []
            orden.append(clave)
        grupos[clave].append(fila)
    if not agrupar and not orden:
        orden = [()]
        grupos[()] = []
    if agrupar and any(
        (tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto") != "texto"
        for nombre in agrupar
    ):
        # Grupos en orden según el tipo de cada columna (duración
        # «7:30» antes que «10:00», fechas por día), como en informes
        # y el banco; las filas sin clave quedan al final en su orden.
        # Agrupando solo por texto se conserva el orden de llegada,
        # que es el que la persona ve en su tabla.
        def _orden_grupo(clave: tuple) -> tuple:
            if clave and isinstance(clave[0], tuple) and clave[0][:1] == ("sin_clave",):
                return (1, ())
            primera = grupos[clave][0] if grupos[clave] else {}
            return (
                0,
                tuple(
                    _clave_orden(
                        primera.get(nombre),
                        tabla.columna(nombre).tipo if tabla.columna(nombre) else "texto",
                    )
                    for nombre in agrupar
                ),
            )

        orden.sort(key=_orden_grupo)
    for medida in medidas:
        _validar_medida_resumir(medida, tabla, [grupos[clave] for clave in orden])
    filas: list[dict] = []
    for clave in orden:
        filas_grupo = grupos[clave]
        nueva: dict = {}
        if filas_grupo:
            for nombre in agrupar:
                nueva[nombre] = filas_grupo[0].get(nombre)
        for medida in medidas:
            nueva[medida["nombre"]] = _calcular_medida(medida, filas_grupo, tabla)
        filas.append(nueva)
    columnas = tuple(
        tabla.columna(nombre) or Columna(nombre, "texto") for nombre in agrupar
    ) + tuple(
        Columna(
            medida["nombre"],
            _tipo_medida(tabla, medida),
        )
        for medida in medidas
    )
    lista_avisos: list[str] = []
    for medida in medidas:
        if (
            medida["medida"]
            not in (
                "contar",
                "distintos",
                "porcentaje",
                "porcentaje_total",
                "media_ponderada",
            )
            and medida["campo"]
        ):
            # Grupo sin valores: la medida queda vacía (nunca un cero
            # inventado) y se avisa, como en los informes; un grupo
            # que suma cero de verdad trae valores y no avisa. Contar
            # y distintos dan su cifra real (0) y porcentaje/ponderada
            # ya avisan abajo por su denominador/peso.
            sin_valores = sum(
                1
                for clave in orden
                if all(es_vacio(fila.get(medida["campo"])) for fila in grupos[clave])
            )
            if sin_valores:
                lista_avisos.append(
                    f"En {sin_valores} "
                    f"{'grupo' if sin_valores == 1 else 'grupos'} "
                    f"«{medida['campo']}» no tiene valores, así que "
                    f"«{medida['nombre']}» queda vacío en vez de enseñar "
                    "un cero que no es un resultado."
                )
        if medida["medida"] == "media_ponderada":
            vacios = sum(1 for fila in filas if fila.get(medida["nombre"]) is None)
            if vacios:
                lista_avisos.append(
                    f"En {vacios} {'grupo' if vacios == 1 else 'grupos'} "
                    f"«{medida.get('campo_base')}» suma cero o no tiene "
                    "valores, así que la media ponderada no se puede "
                    "calcular y queda vacía."
                )
        if medida["medida"] == "sumar":
            vacios = sum(
                1
                for clave, fila in zip(orden, filas, strict=True)
                if fila.get(medida["nombre"]) is None
                and any(not es_vacio(f.get(medida["campo"])) for f in grupos[clave])
            )
            if vacios:
                lista_avisos.append(
                    f"En {vacios} {'grupo' if vacios == 1 else 'grupos'} "
                    "la suma es demasiado grande para representarla y "
                    f"«{medida['nombre']}» queda vacío, no infinito."
                )
        if medida["medida"] in ("porcentaje", "porcentaje_total"):
            # Cada grupo vacío avisa por su motivo real: antes todo
            # era «la base suma cero» aunque faltara el numerador o
            # no hubiera ninguna fila con los dos valores.
            motivos: dict[str, int] = {}
            for clave, fila in zip(orden, filas, strict=True):
                if fila.get(medida["nombre"]) is not None:
                    continue
                filas_grupo = grupos[clave]
                con_campo = any(not es_vacio(f.get(medida["campo"])) for f in filas_grupo)
                if medida["medida"] == "porcentaje_total":
                    motivo = "sin_campo" if not con_campo else "total_cero"
                else:
                    base = medida["campo_base"]
                    con_base = any(not es_vacio(f.get(base)) for f in filas_grupo)
                    completas = [
                        f
                        for f in filas_grupo
                        if not es_vacio(f.get(medida["campo"])) and not es_vacio(f.get(base))
                    ]
                    if not completas:
                        if con_campo and con_base:
                            motivo = "sin_completas"
                        elif con_campo:
                            motivo = "sin_base"
                        else:
                            motivo = "sin_campo"
                    else:
                        motivo = "base_cero"
                motivos[motivo] = motivos.get(motivo, 0) + 1
            for motivo, vacios in motivos.items():
                grupos_texto = f"En {vacios} {'grupo' if vacios == 1 else 'grupos'}"
                if motivo == "sin_campo":
                    texto = (
                        f"{grupos_texto} «{medida['campo']}» no tiene valores, "
                        "así que el porcentaje no se puede calcular y queda vacío."
                    )
                elif motivo == "sin_base":
                    texto = (
                        f"{grupos_texto} «{medida['campo_base']}» no tiene valores, "
                        "así que el porcentaje no se puede calcular y queda vacío."
                    )
                elif motivo == "sin_completas":
                    texto = (
                        f"{grupos_texto} ninguna fila completa trae "
                        f"«{medida['campo']}» y «{medida['campo_base']}» a la vez, "
                        "así que el porcentaje no se puede calcular y queda vacío."
                    )
                elif motivo == "total_cero":
                    texto = (
                        f"{grupos_texto} «{medida['campo']}» suma cero en el "
                        "total, así que el porcentaje no se puede calcular "
                        "y queda vacío."
                    )
                else:
                    texto = (
                        f"{grupos_texto} «{medida['campo_base']}» suma cero "
                        "en las filas completas, así que el porcentaje no "
                        "se puede calcular y queda vacío."
                    )
                lista_avisos.append(texto)
            if medida["medida"] == "porcentaje":
                incompletas = sum(
                    1
                    for fila in tabla.filas
                    if es_vacio(fila.get(medida["campo"]))
                    != es_vacio(fila.get(medida["campo_base"]))
                )
                if incompletas:
                    entran = (
                        "fila incompleta no entra"
                        if incompletas == 1
                        else "filas incompletas no entran"
                    )
                    lista_avisos.append(
                        f"{incompletas} {entran} "
                        f"en el porcentaje «{medida['nombre']}»: solo cuentan "
                        "las filas con los dos valores, para que numerador "
                        "y denominador sean de las mismas filas."
                    )
            else:
                sin_valor = sum(1 for fila in tabla.filas if es_vacio(fila.get(medida["campo"])))
                if sin_valor:
                    lista_avisos.append(
                        f"{sin_valor} "
                        f"{'fila sin' if sin_valor == 1 else 'filas sin'} "
                        f"«{medida['campo']}» no "
                        f"{'entra' if sin_valor == 1 else 'entran'} en el "
                        "total del porcentaje: el reparto es sobre las "
                        "filas que sí traen valor."
                    )
    # Un «1.200» sin convertir sumaría 1,2 en silencio: el resumen
    # avisa antes de dar el total por bueno y manda a «Cambiar el
    # tipo», que lo lee en el contexto español de la columna.
    campos_medidos = {
        medida["campo"]
        for medida in medidas
        if medida["campo"]
        and medida["medida"]
        not in ("contar", "distintos", "juntar_textos", "primero", "ultimo")
    }
    for campo in sorted(campos_medidos):
        ambiguos = [
            str(fila.get(campo)).strip()
            for fila in tabla.filas
            if es_ambiguo_miles(fila.get(campo))
        ]
        if ambiguos:
            ejemplos = ", ".join(f"«{valor}»" for valor in ambiguos[:3])
            lista_avisos.append(
                f"Hay {len(ambiguos)} "
                f"{'valor ambiguo' if len(ambiguos) == 1 else 'valores ambiguos'} "
                f"({ejemplos}) en «{campo}» sin convertir: «1.200» puede "
                "ser mil doscientos en español o 1,20 con decimal de "
                "punto, y en este resumen se ha sumado como decimal. "
                "Pon «Cambiar el tipo» a número antes de agrupar para "
                "leerlo en el contexto de la columna."
            )
    if sin_clave:
        lista_avisos.append(
            f"{sin_clave} fila sin valor en la clave de agrupación no se ha "
            "agrupado con ninguna otra: cada una va por su lado."
            if sin_clave == 1
            else f"{sin_clave} filas sin valor en la clave de agrupación no se "
            "han agrupado entre sí: cada una va por su lado."
        )
    return ResultadoAccion(Tabla(columnas, filas), (), tuple(lista_avisos), 0)


def _tipo_medido_resumir(medida: dict, tabla: Tabla) -> str | None:
    """Tipo que una medida exige a sus valores, o ``None`` si no bloquea.

    Sumar y media miden número; mínimo/máximo y primero/último, el tipo
    declarado de la columna (en texto, correo y dirección web el
    mínimo/máximo ordena como texto y no bloquea). Contar, distintos y
    juntar textos no bloquean.
    """
    tipo_medida = medida["medida"]
    campo = medida["campo"]
    if tipo_medida in ("contar", "distintos", "juntar_textos") or not campo:
        return None
    if tipo_medida in ("sumar", "media", "mediana", "media_ponderada") or (
        tipo_medida in PERCENTILES
    ):
        columna = tabla.columna(campo)
        if columna is not None and columna.tipo == "duracion":
            return "duracion"
    if (
        tipo_medida
        in (
            "sumar",
            "media",
            "mediana",
            "media_ponderada",
            "porcentaje",
            "porcentaje_total",
        )
        or tipo_medida in PERCENTILES
    ):
        return "numero"
    columna = tabla.columna(campo)
    tipo_campo = columna.tipo if columna is not None else "texto"
    if tipo_medida in ("minimo", "maximo") and tipo_campo in ("texto", "email", "url"):
        return None
    return tipo_campo


def _validar_medida_resumir(medida: dict, tabla: Tabla, grupos: list[list[dict]]) -> None:
    """Bloquea el resumen si algún valor medido no encaja en su tipo.

    Primero/último solo miran el valor elegido de cada grupo; el resto
    de medidas, todos los valores no vacíos de la columna. Los vacíos
    quedan fuera: vacío no es un valor que no encaja.

    Raises:
        ValorQueNoEncajaError: con columna, cuántos y un ejemplo.
    """
    tipo = _tipo_medido_resumir(medida, tabla)
    if tipo is None:
        return
    campo = medida["campo"]
    if medida["medida"] in ("primero", "ultimo"):
        candidatos: list[Valor] = []
        for filas_grupo in grupos:
            valores = [fila.get(campo) for fila in filas_grupo if not es_vacio(fila.get(campo))]
            if valores:
                candidatos.append(valores[0] if medida["medida"] == "primero" else valores[-1])
    else:
        candidatos = [fila.get(campo) for fila in tabla.filas if not es_vacio(fila.get(campo))]
    malos: list[Valor] = []
    for valor in candidatos:
        try:
            # «28,5 %» vale sus puntos porcentuales al medir números.
            convertir(valor, "porcentaje" if tipo == "numero" else tipo)
        except ValueError:
            malos.append(valor)
    if malos:
        raise error_valores_que_no_encajan(campo, malos, tipo)
    if medida["medida"] in ("porcentaje", "media_ponderada") and medida.get("campo_base"):
        base = medida["campo_base"]
        malos_base: list[Valor] = []
        for valor in [f.get(base) for f in tabla.filas if not es_vacio(f.get(base))]:
            try:
                convertir(valor, "porcentaje")
            except ValueError:
                malos_base.append(valor)
        if malos_base:
            raise error_valores_que_no_encajan(base, malos_base, "numero")
        if medida["medida"] == "media_ponderada":
            # Peso negativo: error en llano antes de calcular nada.
            media_ponderada(_pares_ponderados_resumir(medida, list(tabla.filas), tabla))


def _tipo_medida(tabla: Tabla, medida: dict) -> str:
    """Tipo de la columna resultante de una medida."""
    if medida["medida"] in ("contar", "distintos"):
        return "entero"
    if medida["medida"] == "juntar_textos":
        return "texto"
    if medida["medida"] in ("porcentaje", "porcentaje_total"):
        return "porcentaje"
    if medida["campo"]:
        columna = tabla.columna(medida["campo"])
        if (
            columna is not None
            and columna.tipo == "duracion"
            and medida["medida"]
            in (
                "sumar",
                "media",
                "mediana",
                "percentil_25",
                "percentil_75",
                "percentil_90",
                "media_ponderada",
                "minimo",
                "maximo",
                "primero",
                "ultimo",
            )
        ):
            return "duracion"
    if medida["campo"] and medida["medida"] in (
        "media",
        "mediana",
        "percentil_25",
        "percentil_75",
        "percentil_90",
        "media_ponderada",
    ):
        columna = tabla.columna(medida["campo"])
        if columna is not None and columna.tipo == "porcentaje":
            return "porcentaje"
    if medida["medida"] in ("minimo", "maximo", "primero", "ultimo") and medida["campo"]:
        columna = tabla.columna(medida["campo"])
        if columna is not None and columna.tipo not in ("entero", "numero"):
            return columna.tipo
    return "numero"


def _pares_ponderados_resumir(
    medida: dict, filas: list[dict], tabla: Tabla
) -> list[tuple[int | float, int | float]]:
    """Pares (valor, peso) con ambos presentes; vacío no entra."""
    campo = medida["campo"]
    base = medida["campo_base"]
    columna = tabla.columna(campo) if campo else None
    pares: list[tuple[int | float, int | float]] = []
    for fila in filas:
        if es_vacio(fila.get(campo)) or es_vacio(fila.get(base)):
            continue
        valor = convertir(
            fila.get(campo),
            "duracion" if columna is not None and columna.tipo == "duracion" else "porcentaje",
        )
        peso = convertir(fila.get(base), "porcentaje")
        assert isinstance(valor, int | float) and isinstance(peso, int | float)
        pares.append((valor, peso))
    return pares


def _calcular_medida(medida: dict, filas: list[dict], tabla: Tabla) -> Valor:
    """Valor de una medida en un grupo; lo que no encaja bloqueó antes."""
    campo = medida["campo"]
    tipo_medida = medida["medida"]
    if tipo_medida == "contar":
        if campo is None:
            return len(filas)
        return sum(1 for fila in filas if not es_vacio(fila.get(campo)))
    valores = [fila.get(campo) for fila in filas if not es_vacio(fila.get(campo))]
    if tipo_medida == "distintos":
        columna_distintos = tabla.columna(campo) if campo else None
        tipo_distintos = columna_distintos.tipo if columna_distintos else "texto"
        return len({clave_canonica(valor, tipo_distintos) for valor in valores})
    if tipo_medida == "juntar_textos":
        # Todos los textos en orden, separados por coma; los vacíos no
        # dejan huecos en la lista.
        return ", ".join(_texto_resultado(valor) or "" for valor in valores) or None
    if tipo_medida in ("primero", "ultimo"):
        if not valores:
            return None
        return valores[0] if tipo_medida == "primero" else valores[-1]
    if tipo_medida in ("minimo", "maximo"):
        if not valores:
            return None
        columna = tabla.columna(campo) if campo else None
        tipo_campo = columna.tipo if columna is not None else "texto"
        if tipo_campo in ("entero", "numero", "porcentaje", "duracion"):
            numeros: list[int | float] = []
            for valor in valores:
                convertido = convertir(valor, tipo_campo)
                assert isinstance(convertido, int | float)
                numeros.append(convertido)
            elegido = min(numeros) if tipo_medida == "minimo" else max(numeros)
            return _normalizar_numero(elegido)
        if tipo_campo in ("fecha", "fecha_hora", "hora", "si_no"):
            # Se ordena por el valor convertido (fecha ISO, sí/no), pero
            # sale el valor original elegido, como hasta ahora.
            convertidos = [convertir(valor, tipo_campo) for valor in valores]
            claves = [str(convertido) for convertido in convertidos]
            if tipo_campo == "si_no":
                claves = ["1" if convertido else "0" for convertido in convertidos]
            elegida = min(claves) if tipo_medida == "minimo" else max(claves)
            return valores[claves.index(elegida)]
        # Textos, correos y direcciones web se ordenan como texto.
        textos = [str(valor) for valor in valores]
        elegido_texto = min(textos) if tipo_medida == "minimo" else max(textos)
        return valores[textos.index(elegido_texto)]

    # sumar, media y porcentaje («28,5 %» vale sus puntos)
    def _suma(filas_suma: list[dict], campo_suma: str) -> Decimal | None:
        numeros: list[int | float] = []
        for fila_suma in filas_suma:
            valor_suma = fila_suma.get(campo_suma)
            if es_vacio(valor_suma):
                continue
            columna_suma = tabla.columna(campo_suma)
            convertido_suma = convertir(
                valor_suma,
                "duracion"
                if columna_suma is not None and columna_suma.tipo == "duracion"
                else "porcentaje",
            )
            assert isinstance(convertido_suma, int | float)
            numeros.append(convertido_suma)
        if not numeros:
            return None
        decimales = [Decimal(str(n)) for n in numeros]
        with localcontext() as contexto:
            contexto.prec = max(
                50,
                sum(len(d.as_tuple().digits) + abs(d.as_tuple().exponent) for d in decimales) + 20,
            )
            return sum(decimales, Decimal(0))

    if tipo_medida == "media_ponderada":
        return media_ponderada(_pares_ponderados_resumir(medida, filas, tabla))
    if tipo_medida == "mediana" or tipo_medida in PERCENTILES:
        columna = tabla.columna(campo) if campo else None
        numeros: list[int | float] = []
        for valor in valores:
            convertido = convertir(
                valor,
                "duracion" if columna is not None and columna.tipo == "duracion" else "porcentaje",
            )
            assert isinstance(convertido, int | float)
            numeros.append(convertido)
        if tipo_medida == "mediana":
            return percentil(numeros, 50)
        return percentil(numeros, PERCENTILES[tipo_medida])
    total = _suma(filas, campo)
    if total is None:
        return None
    if tipo_medida == "porcentaje":
        # Numerador y denominador de las mismas filas: sumar cada
        # columna por su lado daba un 50 % con coste en una fila y
        # ventas en otra, sin ninguna fila completa que lo sostenga.
        completas = [
            fila
            for fila in filas
            if not es_vacio(fila.get(campo)) and not es_vacio(fila.get(medida["campo_base"]))
        ]
        total_pares = _suma(completas, campo)
        denominador = _suma(completas, medida["campo_base"])
        if total_pares is None or not denominador:
            return None
        try:
            with localcontext() as contexto:
                contexto.prec = 80
                return _normalizar_numero(float(total_pares / denominador * 100))
        except OverflowError:
            return None
    if tipo_medida == "porcentaje_total":
        denominador_total = _suma(list(tabla.filas), campo)
        if not denominador_total:
            return None
        try:
            with localcontext() as contexto:
                contexto.prec = 80
                return _normalizar_numero(float(total / denominador_total * 100))
        except OverflowError:
            return None
    if tipo_medida == "sumar":
        if total == total.to_integral_value() and all(
            isinstance(v, int) and not isinstance(v, bool) for v in valores
        ):
            return int(total)
        if abs(total) > Decimal("1.7976931348623157e308"):
            return None
        return _normalizar_numero(float(total))
    with localcontext() as contexto:
        contexto.prec = max(50, len(total.as_tuple().digits) + 20)
        media = total / len(valores)
    return int(media) if media == media.to_integral_value() else _normalizar_numero(float(media))


def _ordenar(parametros: dict, entradas: list[Tabla]) -> ResultadoAccion:
    """Ordena por una o varias columnas; los vacíos siempre al final.

    ``orden`` es la lista nueva de ``{"columna", "direccion"}`` en orden
    de importancia; sin ella vale la ``columna``/``direccion`` de siempre.
    """
    tabla = entradas[0]
    crudo = parametros.get("orden")
    claves: list[tuple[Columna, bool]] = []  # (columna, descendente)
    if isinstance(crudo, list | tuple) and crudo:
        for entrada in crudo:
            if not isinstance(entrada, dict):
                raise ValueError("Cada criterio de orden debe decir columna y dirección.")
            columna = _columna_existente(tabla, entrada.get("columna"), "columna de orden")
            direccion = entrada.get("direccion") or "ascendente"
            if direccion not in ("ascendente", "descendente", "asc", "desc"):
                raise ValueError(
                    f"Elige la dirección de «{columna.nombre}»: «ascendente» o «descendente»."
                )
            claves.append((columna, direccion in ("descendente", "desc")))
    elif crudo is not None and not isinstance(crudo, list | tuple):
        raise ValueError("El orden debe ser una lista de columnas con su dirección.")
    else:
        columna = _columna_existente(tabla, parametros.get("columna"))
        direccion = parametros.get("direccion", "ascendente")
        if direccion not in ("ascendente", "descendente"):
            raise ValueError("Elige la dirección: «ascendente» o «descendente».")
        claves.append((columna, direccion == "descendente"))
    # Ordenación estable de la clave menos importante a la más importante:
    # dentro de cada grupo de la clave principal queda el orden de las
    # secundarias, con sus vacíos al final del grupo.
    filas = list(tabla.filas)
    for columna, descendente in reversed(claves):
        con_valor = [f for f in filas if not es_vacio(f.get(columna.nombre))]
        vacias = [f for f in filas if es_vacio(f.get(columna.nombre))]
        # Claves heterogéneas (número frente a texto) se comparan por categoría.
        ordenadas = sorted(
            con_valor,
            key=lambda fila, c=columna: _clave_orden(fila.get(c.nombre), c.tipo),
            reverse=descendente,
        )
        filas = ordenadas + vacias
    return particionar(tabla.con_filas(filas))


